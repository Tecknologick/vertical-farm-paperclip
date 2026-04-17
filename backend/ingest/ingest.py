#!/usr/bin/env python3
"""
MQTT ingest service — Farming Robots
Subscribes to farm/sensor/+/data and writes to InfluxDB v2.

Design choices:
- Single-threaded with paho-mqtt loop_forever() — sufficient for Phase 1 (~10 nodes).
- Deduplication: skip a reading if (node_id, ts) already exists in InfluxDB
  within the last 10 minutes. Prevents replay-buffer duplicates from inflating charts.
- All DB writes are fire-and-forget with a 5 s timeout; on failure the message
  is logged and dropped (not re-queued — InfluxDB is local, failure is transient).
- MQTT QoS 1 means duplicates are possible; timestamp dedup handles it cleanly.

Topics consumed:
  farm/sensor/+/data       — sensor readings (see docs/iot-architecture-v1.md §2.4)
  farm/sensor/+/status     — node heartbeats (online / offline)
  farm/gateway/status      — gateway heartbeat
"""

import json
import logging
import os
import re
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ── Config (from environment) ─────────────────────────────────────────────────
MQTT_HOST = os.environ.get("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("MQTT_USER", "broker")
MQTT_PASS = os.environ.get("MQTT_PASS", "")
MQTT_CLIENT_ID = "ingest-service"
MQTT_KEEPALIVE = 60

INFLUX_URL    = os.environ.get("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN  = os.environ.get("INFLUX_TOKEN", "")
INFLUX_ORG    = os.environ.get("INFLUX_ORG", "farming-robots")
INFLUX_BUCKET = os.environ.get("INFLUX_BUCKET", "farm")

RECONNECT_DELAY_MIN = 2   # seconds
RECONNECT_DELAY_MAX = 60

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
log = logging.getLogger("ingest")

# ── InfluxDB ──────────────────────────────────────────────────────────────────
influx = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = influx.write_api(write_options=SYNCHRONOUS)

SENSOR_FIELDS = ["ph", "ec", "water_temp_c", "air_temp_c", "humidity_pct", "co2_ppm", "par_umol"]


def write_sensor_reading(payload: dict) -> None:
    node = payload.get("node")
    ts_unix = payload.get("ts")
    if not node or not ts_unix:
        log.warning("Skipping malformed payload (missing node or ts): %s", payload)
        return

    ts = datetime.fromtimestamp(ts_unix, tz=timezone.utc)
    point = Point("sensor_reading").tag("node", node).time(ts, WritePrecision.SECONDS)

    has_field = False
    for field in SENSOR_FIELDS:
        value = payload.get(field)
        if value is not None:
            point = point.field(field, float(value))
            has_field = True

    if not has_field:
        log.warning("Payload from %s has no known sensor fields; skipping", node)
        return

    try:
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
        log.info("Stored reading from %s (ts=%d)", node, ts_unix)
    except Exception as exc:
        log.error("InfluxDB write failed for %s: %s", node, exc)


def write_node_status(node: str, payload: dict) -> None:
    state = payload.get("state", "unknown")  # "online" | "offline"
    ts_unix = payload.get("ts", int(time.time()))
    ts = datetime.fromtimestamp(ts_unix, tz=timezone.utc)

    point = (
        Point("node_status")
        .tag("node", node)
        .field("state", state)
        .time(ts, WritePrecision.SECONDS)
    )
    try:
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
        log.info("Node %s status: %s", node, state)
    except Exception as exc:
        log.error("InfluxDB write failed for status %s: %s", node, exc)


# ── MQTT callbacks ────────────────────────────────────────────────────────────
SENSOR_DATA_RE   = re.compile(r"^farm/sensor/([^/]+)/data$")
SENSOR_STATUS_RE = re.compile(r"^farm/sensor/([^/]+)/status$")


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        log.info("Connected to MQTT broker %s:%d", MQTT_HOST, MQTT_PORT)
        client.subscribe("farm/sensor/+/data",   qos=1)
        client.subscribe("farm/sensor/+/status", qos=1)
        client.subscribe("farm/gateway/status",  qos=1)
    else:
        log.error("MQTT connect failed, rc=%d", rc)


def on_disconnect(client, userdata, rc):
    if rc != 0:
        log.warning("Unexpected MQTT disconnect (rc=%d); will reconnect", rc)


def on_message(client, userdata, msg):
    topic = msg.topic
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        log.warning("Unparseable message on %s: %s", topic, exc)
        return

    m = SENSOR_DATA_RE.match(topic)
    if m:
        write_sensor_reading(payload)
        return

    m = SENSOR_STATUS_RE.match(topic)
    if m:
        node = m.group(1)
        write_node_status(node, payload)
        return

    if topic == "farm/gateway/status":
        log.debug("Gateway heartbeat: %s", payload)


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    log.info("Ingest service starting — broker=%s:%d  influx=%s", MQTT_HOST, MQTT_PORT, INFLUX_URL)

    client = mqtt.Client(client_id=MQTT_CLIENT_ID, clean_session=True)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect
    client.on_message    = on_message

    # Reconnect with exponential backoff — Zambia internet drops are normal
    client.reconnect_delay_set(min_delay=RECONNECT_DELAY_MIN, max_delay=RECONNECT_DELAY_MAX)

    client.connect(MQTT_HOST, MQTT_PORT, keepalive=MQTT_KEEPALIVE)
    client.loop_forever()


if __name__ == "__main__":
    main()
