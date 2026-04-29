"""
Farming Robots — Camera Node
Issue: FARA-21
Hardware: Raspberry Pi 4 + Arducam OV5647 (CSI)

Entry point. Captures frames at configured interval, runs plant health
detectors, publishes results to MQTT. Survives MQTT outages via SQLite buffer.

See docs/camera-node-spec.md for full specification.
"""
import json
import logging
import os
import sqlite3
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
log = logging.getLogger("camera_node")

# Config is loaded from config.json at startup (never hard-coded)
_CONFIG_PATH = Path(__file__).parent / "config.json"

_PIPELINE_VERSION = "1.0.0"
_BASELINE_DB_PATH = "/data/camera_node_baseline.db"


def load_config() -> dict:
    with open(_CONFIG_PATH) as f:
        return json.load(f)


# --- Baseline storage (SQLite) ---

def _baseline_db() -> sqlite3.Connection:
    Path(_BASELINE_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_BASELINE_DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS coverage_baseline (
            id            INTEGER PRIMARY KEY,
            updated_ts    INTEGER,
            coverage_pct  REAL
        )
    """)
    conn.commit()
    return conn


def load_baseline(conn: sqlite3.Connection) -> float:
    row = conn.execute(
        "SELECT coverage_pct FROM coverage_baseline ORDER BY id DESC LIMIT 1"
    ).fetchone()
    # Default: 40% green coverage — a conservative starting assumption.
    # Will be calibrated after the first 24 h of healthy readings.
    return row[0] if row else 40.0


def save_baseline(conn: sqlite3.Connection, coverage_pct: float):
    conn.execute(
        "INSERT OR REPLACE INTO coverage_baseline (id, updated_ts, coverage_pct) VALUES (1, ?, ?)",
        (int(time.time()), coverage_pct),
    )
    conn.commit()
    log.info("Baseline updated to %.2f%%", coverage_pct)


# --- Main loop ---

def run(cfg: dict):
    from mqtt_client import CameraMQTTClient
    import plant_cv

    node_id = cfg["node_id"]
    zone = cfg["zone"]
    interval_s = cfg["capture_interval_s"]
    archive_dir = Path(cfg["frame_archive_dir"])
    thumb_w = cfg.get("thumbnail_width_px", 640)
    det_cfg = cfg["detection"]

    archive_dir.mkdir(parents=True, exist_ok=True)

    mqtt = CameraMQTTClient(cfg)
    mqtt.connect()

    baseline_conn = _baseline_db()
    baseline_coverage_pct = load_baseline(baseline_conn)
    last_baseline_update_ts = 0
    recent_coverage_readings: list[float] = []

    # picamera2 import deferred — not available on dev machine, only on Pi
    try:
        from picamera2 import Picamera2
        import cv2

        picam2 = Picamera2()
        cam_cfg = picam2.create_still_configuration(
            main={"size": (2592, 1944)},
            lores={"size": (1280, 720)},
        )
        picam2.configure(cam_cfg)
        picam2.start()
        log.info("Camera initialised")
    except Exception as exc:
        log.error("Camera init failed: %s — retrying in 60 s", exc)
        time.sleep(60)
        sys.exit(1)

    while True:
        cycle_start = time.time()
        ts = int(cycle_start)
        frame_id = f"{node_id}-{ts}"

        try:
            import cv2
            import numpy as np

            # Capture
            bgr = picam2.capture_array("main")
            bgr = cv2.cvtColor(bgr, cv2.COLOR_RGB2BGR)

            # Archive full-res JPEG
            full_path = archive_dir / f"{frame_id}.jpg"
            cv2.imwrite(str(full_path), bgr)

            # Thumbnail
            thumb_h = int(bgr.shape[0] * thumb_w / bgr.shape[1])
            thumb = cv2.resize(bgr, (thumb_w, thumb_h))
            thumb_path = archive_dir / f"{frame_id}-thumb.jpg"
            cv2.imwrite(str(thumb_path), thumb, [cv2.IMWRITE_JPEG_QUALITY, 80])

            # CV pipeline
            hsv, leaf_mask, confidence = plant_cv.preprocess(bgr)

            if confidence < 0.30:
                log.info("Frame %s discarded: low confidence %.2f", frame_id, confidence)
                _sleep_until(cycle_start + interval_s)
                continue

            lighting_ok = confidence >= 0.65

            yellowing = plant_cv.detect_yellowing(
                hsv, leaf_mask, confidence,
                warning_ratio=det_cfg["yellowing_warning_ratio"],
                alert_ratio=det_cfg["yellowing_alert_ratio"],
            )
            wilt = plant_cv.detect_wilt(
                hsv, leaf_mask, confidence, baseline_coverage_pct,
                warning_drop_pct=det_cfg["wilt_warning_coverage_drop_pct"],
                alert_drop_pct=det_cfg["wilt_alert_coverage_drop_pct"],
            )

            # Build and publish inference payload
            payload = {
                "node": node_id,
                "zone": zone,
                "ts": ts,
                "frame_id": frame_id,
                "thumbnail_path": str(thumb_path),
                "lighting_ok": lighting_ok,
                "inference": {
                    "yellowing": {
                        "detected": yellowing.detected,
                        "severity": yellowing.severity.value,
                        "yellow_ratio": yellowing.metrics["yellow_ratio"],
                        "confidence": yellowing.confidence,
                    },
                    "wilt": {
                        "detected": wilt.detected,
                        "severity": wilt.severity.value,
                        "coverage_pct": wilt.metrics["coverage_pct"],
                        "coverage_delta_pct": wilt.metrics["coverage_delta_pct"],
                        "confidence": wilt.confidence,
                    },
                },
                "pipeline_version": _PIPELINE_VERSION,
            }
            mqtt.publish_inference(payload)

            # Publish alerts if severity warrants
            for detector_name, result in [("yellowing", yellowing), ("wilt", wilt)]:
                if result.severity.value != "none":
                    alert_payload = {
                        "node": node_id,
                        "zone": zone,
                        "ts": ts,
                        "alert_type": "plant_health",
                        "detector": detector_name,
                        "severity": result.severity.value,
                        "detail": result.metrics | {"confidence": result.confidence},
                        "frame_id": frame_id,
                    }
                    mqtt.publish_alert(alert_payload, detector_name, result.severity.value)

            # Accumulate coverage for baseline update
            if wilt.severity.value == "none":
                recent_coverage_readings.append(wilt.metrics["coverage_pct"])

            # Update baseline every configured interval if plant is healthy
            baseline_interval_s = det_cfg["baseline_update_interval_h"] * 3600
            if (ts - last_baseline_update_ts) >= baseline_interval_s:
                if recent_coverage_readings:
                    new_baseline = sum(recent_coverage_readings) / len(recent_coverage_readings)
                    save_baseline(baseline_conn, new_baseline)
                    baseline_coverage_pct = new_baseline
                recent_coverage_readings = []
                last_baseline_update_ts = ts

        except Exception as exc:
            log.exception("CV pipeline error on frame %s: %s", frame_id, exc)

        _sleep_until(cycle_start + interval_s)


def _sleep_until(target_ts: float):
    remaining = target_ts - time.time()
    if remaining > 0:
        time.sleep(remaining)


if __name__ == "__main__":
    cfg = load_config()
    run(cfg)
