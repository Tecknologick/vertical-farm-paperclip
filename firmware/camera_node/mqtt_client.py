"""
MQTT wrapper with SQLite offline buffer and hysteresis guard.

Design notes:
- QoS 1 for inference payloads, QoS 2 for alerts (see camera-node-spec.md §6.4)
- Idempotent alerts: only emit a new alert when severity changes from none→warning/alert
- Buffer is replayed in ts order on reconnect
"""
import json
import logging
import sqlite3
import time
from pathlib import Path

import paho.mqtt.client as mqtt

log = logging.getLogger(__name__)

_DB_PATH = "/data/camera_node_buffer.db"
_PURGE_AGE_DAYS = 7

_SEVERITY_ORDER = {"none": 0, "warning": 1, "alert": 2}


class CameraMQTTClient:
    def __init__(self, cfg: dict):
        self._cfg = cfg
        self._node_id = cfg["node_id"]
        self._connected = False
        self._db = _init_db(_DB_PATH)

        # hysteresis: track last emitted severity per detector
        self._last_alert_severity: dict[str, str] = {}

        self._client = mqtt.Client(client_id=self._node_id, clean_session=False)
        self._client.username_pw_set(cfg["mqtt_user"], cfg["mqtt_pass"])
        self._client.will_set(
            f"farm/camera/{self._node_id}/status",
            payload="offline",
            qos=1,
            retain=True,
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect

    def connect(self):
        self._client.connect_async(self._cfg["mqtt_host"], self._cfg["mqtt_port"])
        self._client.loop_start()

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self._connected = True
            log.info("MQTT connected")
            client.publish(
                f"farm/camera/{self._node_id}/status", "online", qos=1, retain=True
            )
            self._flush_buffer()
        else:
            log.warning("MQTT connect failed rc=%d", rc)

    def _on_disconnect(self, client, userdata, rc):
        self._connected = False
        log.warning("MQTT disconnected rc=%d — buffering to SQLite", rc)

    def publish_inference(self, payload: dict):
        topic = f"farm/camera/{self._node_id}/inference"
        message = json.dumps(payload)
        if self._connected:
            self._client.publish(topic, message, qos=1)
            log.debug("Published inference ts=%d", payload["ts"])
        else:
            _buffer_write(self._db, payload["ts"], topic, message)

    def publish_alert(self, payload: dict, detector: str, severity: str):
        """
        Emit alert to QoS-2 topic only when severity has increased since last emit.
        Severity resets to 'none' when detection clears, re-arming future alerts.
        """
        prev = self._last_alert_severity.get(detector, "none")
        cur_lvl = _SEVERITY_ORDER.get(severity, 0)
        prev_lvl = _SEVERITY_ORDER.get(prev, 0)

        if cur_lvl > 0 and cur_lvl != prev_lvl:
            topic = f"farm/camera/{self._node_id}/alert"
            message = json.dumps(payload)
            if self._connected:
                self._client.publish(topic, message, qos=2)
                log.info("Alert published detector=%s severity=%s", detector, severity)
            else:
                _buffer_write(self._db, payload["ts"], topic, message)
            self._last_alert_severity[detector] = severity
        elif cur_lvl == 0:
            self._last_alert_severity[detector] = "none"

    def _flush_buffer(self):
        rows = _buffer_pending(self._db)
        if not rows:
            return
        log.info("Flushing %d buffered messages", len(rows))
        for row_id, ts, topic, payload in rows:
            qos = 2 if "/alert" in topic else 1
            self._client.publish(topic, payload, qos=qos)
            _buffer_mark_replayed(self._db, row_id)
        _buffer_purge_old(self._db, _PURGE_AGE_DAYS)
        log.info("Buffer flush complete")


# --- SQLite helpers ---

def _init_db(path: str) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS inference_buffer (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            ts       INTEGER NOT NULL,
            topic    TEXT NOT NULL,
            payload  TEXT NOT NULL,
            replayed INTEGER DEFAULT 0
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ts ON inference_buffer(ts)")
    conn.commit()
    return conn


def _buffer_write(conn: sqlite3.Connection, ts: int, topic: str, payload: str):
    conn.execute(
        "INSERT INTO inference_buffer (ts, topic, payload) VALUES (?, ?, ?)",
        (ts, topic, payload),
    )
    conn.commit()


def _buffer_pending(conn: sqlite3.Connection) -> list:
    return conn.execute(
        "SELECT id, ts, topic, payload FROM inference_buffer WHERE replayed=0 ORDER BY ts"
    ).fetchall()


def _buffer_mark_replayed(conn: sqlite3.Connection, row_id: int):
    conn.execute("UPDATE inference_buffer SET replayed=1 WHERE id=?", (row_id,))
    conn.commit()


def _buffer_purge_old(conn: sqlite3.Connection, days: int):
    cutoff = int(time.time()) - days * 86400
    conn.execute("DELETE FROM inference_buffer WHERE ts < ?", (cutoff,))
    conn.commit()
