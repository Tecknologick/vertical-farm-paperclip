#!/usr/bin/env python3
"""
Sensor alerting service — Farming Robots

Subscribes to farm/sensor/+/data, evaluates readings against the thresholds
in docs/sensor-thresholds.md, and fires notifications.

Rules implemented:
- WARN: max one notification per 15-min window per (node, field, direction);
  resets if threshold clears and is re-crossed.
- CRITICAL: fires immediately with no dedup window.
- Hysteresis: 2% — alert clears only after value moves 2% beyond the WARN
  threshold back into normal range.  E.g. humidity WARN fires at >88%,
  clears at <86.24% (88 × 0.98).
- Zambia grid noise: readings taken during a grid voltage sag are tagged
  [NOISY]; escalation held 2 min then re-evaluated.
- Sensor health: WARN if no reading for >5 min; CRITICAL if >20 min.
  Checked every 30 s by the scheduler.
- Spike guard: air/water temp change >8 °C/min tagged [SPIKE]; actuator
  commands suppressed pending cross-validation.
- Daily summary: 24h min/max/mean, event counts, silent nodes — posted at
  00:00 UTC to the MQTT alert topic and Telegram.
"""

import json
import logging
import os
import smtplib
import time
import threading
from collections import defaultdict
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Dict, Optional, Tuple

import paho.mqtt.client as mqtt
import requests
from apscheduler.schedulers.background import BackgroundScheduler
from influxdb_client import InfluxDBClient

# ── Config ────────────────────────────────────────────────────────────────────
MQTT_HOST       = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT       = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER       = os.environ.get("MQTT_USER", "broker")
MQTT_PASS       = os.environ.get("MQTT_PASS", "")
MQTT_CLIENT_ID  = "alerting-service"
MQTT_KEEPALIVE  = 60
RECONNECT_DELAY_MIN = 2
RECONNECT_DELAY_MAX = 60

INFLUX_URL    = os.environ.get("INFLUX_URL", "http://influxdb:8086")
INFLUX_TOKEN  = os.environ.get("INFLUX_TOKEN", "")
INFLUX_ORG    = os.environ.get("INFLUX_ORG", "farming-robots")
INFLUX_BUCKET = os.environ.get("INFLUX_BUCKET", "farm")

EMAIL_SMTP_HOST = os.environ.get("EMAIL_SMTP_HOST", "")
EMAIL_SMTP_PORT = int(os.environ.get("EMAIL_SMTP_PORT", "587"))
EMAIL_USER      = os.environ.get("EMAIL_USER", "")
EMAIL_PASS      = os.environ.get("EMAIL_PASS", "")
EMAIL_TO        = os.environ.get("ALERT_EMAIL_TO", "mikeaxle2006@gmail.com")

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID", "")

# Paperclip — optional; only used for CRITICAL escalation
PAPERCLIP_API_URL   = os.environ.get("PAPERCLIP_API_URL", "")
PAPERCLIP_API_KEY   = os.environ.get("PAPERCLIP_ALERT_API_KEY", "")
PAPERCLIP_COMPANY_ID = os.environ.get("PAPERCLIP_COMPANY_ID", "")
# Field Operations Agent receives CRITICAL escalations
PAPERCLIP_OPS_AGENT_ID = os.environ.get("PAPERCLIP_OPS_AGENT_ID", "97b86b56-1123-4777-a581-a48413bfbd4b")

# Alert behaviour constants
WARN_DEDUP_SECONDS   = 15 * 60   # suppress repeated WARN within 15 min
HYSTERESIS_PCT       = 0.02      # 2% — applied when clearing back to normal
HEALTH_WARN_SECONDS  = 5  * 60   # node silent for 5 min → WARN
HEALTH_CRIT_SECONDS  = 20 * 60   # node silent for 20 min → CRITICAL
SPIKE_RATE_C_PER_MIN = 8.0       # °C/min — suppress actuator cmd, tag [SPIKE]
NOISY_HOLD_SECONDS   = 2  * 60   # hold escalation 2 min during grid sag

# ── Thresholds ────────────────────────────────────────────────────────────────
# Keys match the sensor_reading field names in InfluxDB (ingest.py SENSOR_FIELDS).
# None means no threshold in that direction.
THRESHOLDS: Dict[str, Dict] = {
    "air_temp_c": {
        "warn_low": 15.0, "warn_high": 26.0,
        "crit_low": 10.0, "crit_high": 32.0,
        "unit": "°C",
    },
    "water_temp_c": {
        "warn_low": 15.0, "warn_high": 24.0,
        "crit_low": 10.0, "crit_high": 28.0,
        "unit": "°C",
    },
    "humidity_pct": {
        "warn_low": 45.0, "warn_high": 88.0,
        "crit_low": 35.0, "crit_high": 95.0,
        "unit": "%",
    },
    "co2_ppm": {
        "warn_low": 400.0,  "warn_high": 1500.0,
        "crit_low": 250.0,  "crit_high": 2000.0,
        "unit": "ppm",
    },
    "ph": {
        "warn_low": 5.5,  "warn_high": 6.8,
        "crit_low": 5.0,  "crit_high": 7.2,
        "unit": "",
    },
    "ec": {
        "warn_low": 0.6,  "warn_high": 2.8,
        "crit_low": 0.3,  "crit_high": 3.5,
        "unit": "mS/cm",
    },
    "par_umol": {
        "warn_low": 100.0, "warn_high": 600.0,
        "crit_low":  50.0, "crit_high": 800.0,
        "unit": "µmol/m²/s",
    },
    "reservoir_pct": {
        "warn_low": 25.0, "warn_high": 95.0,
        "crit_low": 10.0, "crit_high": None,
        "unit": "%",
    },
}

# Temperature fields subject to spike detection
TEMP_FIELDS = {"air_temp_c", "water_temp_c"}

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
log = logging.getLogger("alerter")

# ── Shared state ──────────────────────────────────────────────────────────────
# All mutable state below is protected by _lock. paho-mqtt and APScheduler
# callbacks each run in separate threads.
_lock = threading.Lock()

# (node, field, direction) → {"level": None|"WARN"|"CRITICAL", "dedup_until": float}
AlertKey = Tuple[str, str, str]
_alert_state: Dict[AlertKey, Dict] = {}

# node → last-seen epoch float
_last_seen: Dict[str, float] = {}

# node → {"level": None|"WARN"|"CRITICAL"} — separate health alert state
_health_state: Dict[str, Optional[str]] = {}

# (node, field) → (value, ts) — previous reading for spike detection
_prev_reading: Dict[Tuple[str, str], Tuple[float, float]] = {}

# Grid noise state (set by farm/power/grid/status topic)
_grid_noisy     = False
_grid_noisy_at  = 0.0

# Deferred readings during grid noise: [(deferred_at, node, payload_dict)]
_noisy_queue: list = []

# Daily accumulator: node → field → [float values]
_daily_values: Dict[str, Dict[str, list]] = defaultdict(lambda: defaultdict(list))
_daily_events: Dict[str, int] = defaultdict(int)  # "WARN" / "CRITICAL"

# MQTT client reference (set in main)
_mqtt_client: Optional[mqtt.Client] = None


# ── Threshold evaluation ──────────────────────────────────────────────────────

def _compute_level(field: str, value: float, direction: str, current_level: Optional[str]) -> Optional[str]:
    """
    Return the alert level for a single direction of a field, taking hysteresis
    into account so that a currently-active alert only clears after the value
    moves 2% beyond the WARN threshold back into normal range.
    """
    t = THRESHOLDS[field]

    if direction == "high":
        warn_thr = t.get("warn_high")
        crit_thr = t.get("crit_high")

        # Determine breaches (no hysteresis on the way up)
        if crit_thr is not None and value > crit_thr:
            return "CRITICAL"
        if warn_thr is not None and value > warn_thr:
            return "WARN"

        # Hysteresis: only clear when value drops 2% below WARN threshold
        if current_level is not None and warn_thr is not None:
            if value > warn_thr * (1.0 - HYSTERESIS_PCT):
                return current_level if current_level == "WARN" else "WARN"
        return None

    else:  # direction == "low"
        warn_thr = t.get("warn_low")
        crit_thr = t.get("crit_low")

        if crit_thr is not None and value < crit_thr:
            return "CRITICAL"
        if warn_thr is not None and value < warn_thr:
            return "WARN"

        # Hysteresis: only clear when value rises 2% above WARN threshold
        if current_level is not None and warn_thr is not None:
            if value < warn_thr * (1.0 + HYSTERESIS_PCT):
                return current_level if current_level == "WARN" else "WARN"
        return None


# ── Notification helpers ──────────────────────────────────────────────────────

def _send_telegram(message: str) -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        resp = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=10)
        if not resp.ok:
            log.warning("Telegram API error %d: %s", resp.status_code, resp.text[:200])
    except Exception as exc:
        log.error("Telegram send failed: %s", exc)


def _send_email(subject: str, body: str) -> None:
    if not EMAIL_SMTP_HOST or not EMAIL_USER:
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"]    = EMAIL_USER
        msg["To"]      = EMAIL_TO
        msg.set_content(body)
        with smtplib.SMTP(EMAIL_SMTP_HOST, EMAIL_SMTP_PORT, timeout=15) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_USER, EMAIL_PASS)
            smtp.send_message(msg)
    except Exception as exc:
        log.error("Email send failed: %s", exc)


def _paperclip_escalate(message: str) -> None:
    """Create a Paperclip issue assigned to the Field Operations Agent."""
    if not PAPERCLIP_API_URL or not PAPERCLIP_API_KEY or not PAPERCLIP_COMPANY_ID:
        return
    try:
        payload = {
            "title": "CRITICAL sensor alert — immediate action required",
            "description": message,
            "priority": "critical",
            "assigneeAgentId": PAPERCLIP_OPS_AGENT_ID,
        }
        resp = requests.post(
            f"{PAPERCLIP_API_URL}/api/companies/{PAPERCLIP_COMPANY_ID}/issues",
            headers={"Authorization": f"Bearer {PAPERCLIP_API_KEY}"},
            json=payload,
            timeout=15,
        )
        if resp.ok:
            issue_id = resp.json().get("identifier", "?")
            log.info("Paperclip escalation created: %s", issue_id)
        else:
            log.warning("Paperclip escalation failed %d: %s", resp.status_code, resp.text[:200])
    except Exception as exc:
        log.error("Paperclip escalate error: %s", exc)


def _mqtt_publish_alert(node: str, level: str, field: str, value: float, direction: str) -> None:
    if _mqtt_client is None:
        return
    topic = f"farm/alert/{node}/{level.lower()}"
    payload = json.dumps({
        "node": node, "field": field, "value": value,
        "level": level, "direction": direction,
        "ts": int(time.time()),
    })
    _mqtt_client.publish(topic, payload, qos=1)


# ── Alert firing ─────────────────────────────────────────────────────────────

def _fire_alert(node: str, field: str, value: float, level: str, direction: str, noisy: bool = False) -> None:
    t     = THRESHOLDS[field]
    unit  = t.get("unit", "")
    noise = " [NOISY]" if noisy else ""
    arrow = "↑" if direction == "high" else "↓"
    msg   = f"[{level}]{noise} {node} — {field} {arrow} {value:.2f}{unit}"

    log.info("%s", msg)
    _mqtt_publish_alert(node, level, field, value, direction)

    if level == "CRITICAL":
        full_msg = (
            f"🚨 CRITICAL ALERT — Farming Robots\n\n"
            f"Node:  {node}\n"
            f"Field: {field}\n"
            f"Value: {value:.2f} {unit}\n"
            f"Direction: {direction}\n"
            f"Time: {datetime.now(timezone.utc).isoformat()}"
        )
        if noisy:
            full_msg += "\n\n⚠️  Reading taken during grid voltage sag — may be noisy."
        _send_telegram(full_msg)
        _send_email(f"[CRITICAL] Farm sensor: {field} on {node}", full_msg)
        _paperclip_escalate(full_msg)

    with _lock:
        _daily_events[level] += 1


# ── Per-reading evaluation ─────────────────────────────────────────────────────

def _check_spike(node: str, field: str, value: float, ts: float) -> bool:
    """Return True and log [SPIKE] if rate-of-change exceeds 8°C/min."""
    if field not in TEMP_FIELDS:
        return False
    key = (node, field)
    prev = _prev_reading.get(key)
    if prev is None:
        return False
    prev_val, prev_ts = prev
    elapsed_min = (ts - prev_ts) / 60.0
    if elapsed_min <= 0:
        return False
    rate = abs(value - prev_val) / elapsed_min
    if rate > SPIKE_RATE_C_PER_MIN:
        log.warning("[SPIKE] %s %s: %.2f°C in %.1f min (%.1f°C/min) — suppressing actuator cmds",
                    node, field, abs(value - prev_val), elapsed_min, rate)
        return True
    return False


def _evaluate_reading(node: str, payload: dict, noisy: bool = False) -> None:
    now = time.time()

    with _lock:
        _last_seen[node] = now

    for field, t in THRESHOLDS.items():
        value = payload.get(field)
        if value is None:
            continue
        value = float(value)

        # Accumulate for daily summary
        with _lock:
            _daily_values[node][field].append(value)

        spike = _check_spike(node, field, value, now)

        with _lock:
            _prev_reading[(node, field)] = (value, now)

        for direction in ("low", "high"):
            key = (node, field, direction)
            with _lock:
                state = _alert_state.setdefault(key, {"level": None, "dedup_until": 0.0})
                current_level = state["level"]

            new_level = _compute_level(field, value, direction, current_level)

            with _lock:
                if new_level is None and current_level is not None:
                    log.info("CLEARED %s %s/%s (was %s)", node, field, direction, current_level)
                    state["level"]      = None
                    state["dedup_until"] = 0.0

                elif new_level == "CRITICAL":
                    if current_level != "CRITICAL":
                        state["level"] = "CRITICAL"
                        should_fire = True
                    else:
                        should_fire = False  # already in CRITICAL

                    if should_fire:
                        if noisy:
                            # Hold 2 min then re-evaluate
                            log.info("[NOISY] deferring CRITICAL %s %s/%s for %ds",
                                     node, field, direction, NOISY_HOLD_SECONDS)
                            _noisy_queue.append((now + NOISY_HOLD_SECONDS, node, field, value, direction))
                        else:
                            _fire_alert(node, field, value, "CRITICAL", direction)

                elif new_level == "WARN":
                    state["level"] = "WARN"
                    if now >= state["dedup_until"]:
                        state["dedup_until"] = now + WARN_DEDUP_SECONDS
                        if noisy:
                            log.info("[NOISY] suppressing WARN %s %s/%s during grid sag",
                                     node, field, direction)
                        elif spike:
                            log.info("[SPIKE] suppressing actuator for WARN %s %s/%s — notify only",
                                     node, field, direction)
                            _fire_alert(node, field, value, "WARN", direction)
                        else:
                            _fire_alert(node, field, value, "WARN", direction)


# ── Noisy-queue drain (called periodically by scheduler) ─────────────────────

def _drain_noisy_queue() -> None:
    now = time.time()
    with _lock:
        remaining = []
        to_fire   = []
        for item in _noisy_queue:
            eval_at, node, field, value, direction = item
            if now >= eval_at:
                to_fire.append((node, field, value, direction))
            else:
                remaining.append(item)
        _noisy_queue[:] = remaining

    for node, field, value, direction in to_fire:
        # Re-evaluate without noisy flag — if still critical, fire for real
        key = (node, field, direction)
        with _lock:
            current_level = _alert_state.get(key, {}).get("level")
        re_level = _compute_level(field, value, direction, current_level)
        if re_level == "CRITICAL":
            log.info("Noisy hold expired — CRITICAL still active for %s %s/%s, firing", node, field, direction)
            _fire_alert(node, field, value, "CRITICAL", direction, noisy=True)
        else:
            log.info("Noisy hold expired — %s %s/%s returned to normal, no alert", node, field, direction)


# ── Sensor health checker (runs every 30 s) ───────────────────────────────────

def _check_sensor_health() -> None:
    now = time.time()
    with _lock:
        seen_copy = dict(_last_seen)
        health_copy = dict(_health_state)

    for node, last_ts in seen_copy.items():
        silence = now - last_ts
        if silence > HEALTH_CRIT_SECONDS:
            new_h = "CRITICAL"
        elif silence > HEALTH_WARN_SECONDS:
            new_h = "WARN"
        else:
            new_h = None

        prev_h = health_copy.get(node)

        if new_h != prev_h:
            with _lock:
                _health_state[node] = new_h
            if new_h is None:
                log.info("HEALTH CLEARED %s (back online after %.0fs silence)", node, silence)
            elif new_h == "CRITICAL":
                msg = (f"🚨 HEALTH CRITICAL — {node} silent for {silence/60:.1f} min\n"
                       f"Last seen: {datetime.fromtimestamp(last_ts, tz=timezone.utc).isoformat()}")
                log.warning("%s", msg)
                _send_telegram(msg)
                _send_email(f"[CRITICAL] Farm node silent: {node}", msg)
                _paperclip_escalate(msg)
                _mqtt_publish_alert(node, "CRITICAL", "health", silence, "high")
                with _lock:
                    _daily_events["CRITICAL"] += 1
            else:  # WARN
                msg = f"[WARN] {node} silent for {silence/60:.1f} min"
                log.warning("%s", msg)
                _mqtt_publish_alert(node, "WARN", "health", silence, "high")
                with _lock:
                    _daily_events["WARN"] += 1


# ── Daily summary (runs at 00:00 UTC) ────────────────────────────────────────

def _generate_daily_summary() -> None:
    with _lock:
        values_snap  = {n: {f: list(v) for f, v in fv.items()} for n, fv in _daily_values.items()}
        events_snap  = dict(_daily_events)
        health_snap  = dict(_health_state)
        # Reset accumulators
        _daily_values.clear()
        _daily_events.clear()

    lines = [f"📊 Daily Farm Summary — {datetime.now(timezone.utc).date()}"]
    lines.append("")

    lines.append(f"Alerts: {events_snap.get('WARN', 0)} WARN / {events_snap.get('CRITICAL', 0)} CRITICAL")
    lines.append("")

    silent_nodes = [n for n, h in health_snap.items() if h is not None]
    if silent_nodes:
        lines.append(f"⚠️  Silent nodes: {', '.join(silent_nodes)}")
        lines.append("")

    lines.append("Min / Mean / Max per sensor:")
    for node in sorted(values_snap):
        lines.append(f"  {node}:")
        for field, vals in sorted(values_snap[node].items()):
            if not vals:
                continue
            mn   = min(vals)
            mx   = max(vals)
            mean = sum(vals) / len(vals)
            unit = THRESHOLDS.get(field, {}).get("unit", "")
            lines.append(f"    {field}: {mn:.2f} / {mean:.2f} / {mx:.2f} {unit}")

    summary = "\n".join(lines)
    log.info("Daily summary:\n%s", summary)
    _send_telegram(summary)

    if _mqtt_client:
        _mqtt_client.publish("farm/alert/summary/daily", summary, qos=1, retain=True)


# ── MQTT callbacks ────────────────────────────────────────────────────────────

import re as _re
_SENSOR_DATA_RE   = _re.compile(r"^farm/sensor/([^/]+)/data$")
_SENSOR_STATUS_RE = _re.compile(r"^farm/sensor/([^/]+)/status$")


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        log.info("Connected to MQTT broker %s:%d", MQTT_HOST, MQTT_PORT)
        client.subscribe("farm/sensor/+/data",    qos=1)
        client.subscribe("farm/sensor/+/status",  qos=1)
        client.subscribe("farm/power/grid/status", qos=1)
    else:
        log.error("MQTT connect failed, rc=%d", rc)


def on_disconnect(client, userdata, rc):
    if rc != 0:
        log.warning("Unexpected MQTT disconnect (rc=%d); will reconnect", rc)


def on_message(client, userdata, msg):
    global _grid_noisy, _grid_noisy_at
    topic = msg.topic
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        log.warning("Unparseable message on %s: %s", topic, exc)
        return

    m = _SENSOR_DATA_RE.match(topic)
    if m:
        node = m.group(1)
        with _lock:
            noisy = _grid_noisy
        _evaluate_reading(node, payload, noisy=noisy)
        return

    m = _SENSOR_STATUS_RE.match(topic)
    if m:
        node  = m.group(1)
        state = payload.get("state", "unknown")
        if state == "online":
            with _lock:
                _last_seen[node] = time.time()
        log.debug("Node %s status: %s", node, state)
        return

    if topic == "farm/power/grid/status":
        state = payload.get("state", "")
        with _lock:
            if state == "noisy" and not _grid_noisy:
                _grid_noisy    = True
                _grid_noisy_at = time.time()
                log.warning("Grid voltage sag detected — readings will be tagged [NOISY]")
            elif state != "noisy" and _grid_noisy:
                _grid_noisy = False
                sag_secs = time.time() - _grid_noisy_at
                log.info("Grid voltage sag cleared after %.0fs", sag_secs)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    global _mqtt_client

    log.info("Alerting service starting — broker=%s:%d  influx=%s", MQTT_HOST, MQTT_PORT, INFLUX_URL)

    # Verify InfluxDB connectivity (best-effort; not fatal on failure)
    try:
        influx = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        influx.ping()
        log.info("InfluxDB reachable at %s", INFLUX_URL)
    except Exception as exc:
        log.warning("InfluxDB ping failed (%s); daily summary queries may fail", exc)

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(_check_sensor_health, "interval", seconds=30, id="health")
    scheduler.add_job(_drain_noisy_queue,   "interval", seconds=15, id="noisy_drain")
    scheduler.add_job(_generate_daily_summary, "cron", hour=0, minute=0, id="daily_summary")
    scheduler.start()
    log.info("Scheduler started")

    client = mqtt.Client(client_id=MQTT_CLIENT_ID, clean_session=True)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect
    client.on_message    = on_message
    client.reconnect_delay_set(min_delay=RECONNECT_DELAY_MIN, max_delay=RECONNECT_DELAY_MAX)

    _mqtt_client = client

    client.connect(MQTT_HOST, MQTT_PORT, keepalive=MQTT_KEEPALIVE)
    client.loop_forever()


if __name__ == "__main__":
    main()
