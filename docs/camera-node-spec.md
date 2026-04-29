# Camera Node Specification — Raspberry Pi 4 + Arducam OV5647

**Status:** Spec — ready to implement  
**Date:** 2026-04-21  
**Issue:** FARA-21  
**Author:** Software Engineering Agent  
**Coordination:** Security & Surveillance Agent (camera placement, alert integration)

---

## 1. Overview

The camera node captures plant images at regular intervals, runs an on-device computer-vision pipeline to detect plant health issues (yellowing, wilting), and publishes structured inference results to MQTT. It is a self-contained Python process running on a Raspberry Pi 4.

```
[Arducam OV5647] ──CSI──> [Pi 4: picamera2 + OpenCV] ──WiFi/MQTT──> [Broker] ──> [Backend API]
                                       │
                              [Local JPEG archive]
                              [SQLite offline buffer]
```

**Phase 1 detectors (implemented now):**
- Yellowing — HSV colour analysis; no ML model required
- Wilting — baseline coverage comparison; no ML model required

**Phase 2 detectors (future, after ~2 weeks of captured images):**
- TFLite custom model trained on actual farm images (leaf-level disease classification)

---

## 2. Hardware

| Component | Spec | Owned |
|---|---|---|
| Raspberry Pi 4 | BCM2711 quad-core A72 1.5 GHz, ≥2 GB RAM, CSI ×1, WiFi, BT5 | ✓ ×1 |
| Arducam OV5647 5MP Night Vision | CSI ribbon, day/night IR-cut, 1080p@30fps | ✓ ×3 |
| Raspberry Pi Zero 2W (Plan A) | For hosting cameras 2 and 3 when Pi 4 is at capacity | ✗ ×2 needed |

**Phase 1 (Plan B):** One Pi 4 hosts one OV5647 via CSI. The remaining two cameras will be idle until Pi Zero 2W units are procured.

**Phase 1 node ID:** `camera-node-01`  
**Zone mapping:** `grow-rack-a` (update in config when physical placement is confirmed with Security & Surveillance Agent)

---

## 3. Software Stack

| Layer | Package | Version |
|---|---|---|
| OS | Raspberry Pi OS Bookworm (64-bit, Lite) | 2024-11-19 or later |
| Camera capture | `picamera2` | ≥0.3.19 |
| Computer vision | `opencv-python-headless` | ≥4.9 |
| NumPy | `numpy` | ≥1.26 |
| MQTT client | `paho-mqtt` | ≥2.0 |
| Offline buffer | `sqlite3` | stdlib |
| NTP sync | `ntpdate` / systemd-timesyncd | OS default |

---

## 4. Setup Procedure

### 4.1 OS and camera

```bash
# Enable the CSI camera (legacy stack not needed on Bookworm — libcamera is default)
sudo raspi-config nonint do_camera 0

# Verify camera is detected
libcamera-hello --list-cameras

# Install Python packages
sudo apt update
sudo apt install -y python3-pip python3-picamera2 python3-opencv python3-numpy
pip3 install paho-mqtt --break-system-packages
```

> `picamera2` is pre-installed on Pi OS Bookworm; do not pip-install it (conflicts with system packages).

### 4.2 Node config

Copy `firmware/camera_node/config.example.json` → `firmware/camera_node/config.json` and fill in:

```json
{
  "node_id": "camera-node-01",
  "zone": "grow-rack-a",
  "mqtt_host": "192.168.1.10",
  "mqtt_port": 1883,
  "mqtt_user": "cam01",
  "mqtt_pass": "...",
  "capture_interval_s": 300,
  "frame_archive_dir": "/data/frames",
  "thumbnail_width_px": 640,
  "detection": {
    "yellowing_warning_ratio": 0.15,
    "yellowing_alert_ratio": 0.30,
    "wilt_warning_coverage_drop_pct": 15,
    "wilt_alert_coverage_drop_pct": 30,
    "baseline_update_interval_h": 24
  }
}
```

Never commit `config.json` — it is in `.gitignore`.

### 4.3 systemd service

```ini
# /etc/systemd/system/camera-node.service
[Unit]
Description=Farming Robots Camera Node
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 /opt/farming-robots/camera_node/camera_node.py
WorkingDirectory=/opt/farming-robots/camera_node
Restart=always
RestartSec=15
User=pi
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable camera-node
sudo systemctl start camera-node
journalctl -u camera-node -f   # watch logs
```

### 4.4 Frame archive directory

```bash
sudo mkdir -p /data/frames
sudo chown pi:pi /data/frames
```

Frames accumulate; a daily cron job prunes files older than 7 days:

```bash
# crontab -e (as pi)
0 3 * * * find /data/frames -name "*.jpg" -mtime +7 -delete
```

---

## 5. CV Pipeline Specification

### 5.1 Pipeline overview

```
capture_frame()
      │
      ▼
preprocess()          # resize to 1280×720, convert BGR→HSV, mask background
      │
      ├──► detect_yellowing()   # HSV hue analysis
      │
      └──► detect_wilt()        # coverage delta vs baseline
                │
                ▼
        build_inference_payload()
                │
                ▼
        publish_to_mqtt()  /  buffer_to_sqlite()
```

### 5.2 Preprocessing

1. Capture full-resolution JPEG (2592×1944) and save to archive.
2. Resize to **1280×720** for CV processing (speed vs accuracy tradeoff for Phase 1).
3. Convert to HSV colour space.
4. **Background mask:** exclude pixels with very low saturation (S < 30) and very low value (V < 30) — these are shadows, containers, and grow-media surfaces. Operate only on the remaining "leaf candidate" pixels.

### 5.3 Yellowing detection (Phase 1)

Healthy lettuce and strawberry leaves are green (HSV hue 70°–140°). Yellowing shifts hue toward 20°–70° and desaturates.

```python
# Hue ranges in OpenCV (0–179 scale, half of 0–360°)
YELLOW_LOW  = (10, 60, 60)   # HSV lower bound for yellow/light-yellow
YELLOW_HIGH = (35, 255, 255) # HSV upper bound

leaf_mask   = background_mask(hsv_frame)
yellow_mask = cv2.inRange(hsv_frame, YELLOW_LOW, YELLOW_HIGH) & leaf_mask

leaf_pixels   = cv2.countNonZero(leaf_mask)
yellow_pixels = cv2.countNonZero(yellow_mask)

yellow_ratio = yellow_pixels / max(leaf_pixels, 1)
```

| yellow_ratio | severity |
|---|---|
| < 0.15 | `none` |
| 0.15 – 0.30 | `warning` |
| ≥ 0.30 | `alert` |

### 5.4 Wilting detection (Phase 1)

Wilting causes leaves to droop and reduce the visible canopy area. We compare current green coverage against a rolling baseline.

```python
GREEN_LOW  = (35, 40, 40)
GREEN_HIGH = (90, 255, 255)

green_mask    = cv2.inRange(hsv_frame, GREEN_LOW, GREEN_HIGH) & leaf_mask
green_pixels  = cv2.countNonZero(green_mask)
frame_pixels  = hsv_frame.shape[0] * hsv_frame.shape[1]

coverage_pct  = green_pixels / frame_pixels * 100   # 0–100

# baseline_coverage_pct is loaded from SQLite (rolling 24-h average of healthy readings)
coverage_delta_pct = coverage_pct - baseline_coverage_pct
```

| coverage_delta_pct | severity |
|---|---|
| > −15 % | `none` |
| −15 % to −30 % | `warning` |
| < −30 % | `alert` |

**Baseline update rule:** Every 24 hours, if the previous 24-hour average severity is `none`, update the stored baseline to the new 24-hour average coverage. This prevents a slowly-wilting plant from updating its own baseline and masking the problem.

### 5.5 Confidence scoring (Phase 1)

Phase 1 does not use a probabilistic model; confidence is a simple function of sample quality:

| Condition | confidence |
|---|---|
| Leaf pixels > 10 % of frame and lighting adequate (mean V > 80) | 0.90 |
| Leaf pixels 5–10 % or low light (mean V 50–80) | 0.65 |
| Leaf pixels < 5 % or very low light (mean V < 50) | 0.30 — result discarded, not published |

Results with confidence < 0.30 are not published (frame may be dark or camera obstructed).

### 5.6 Phase 2: TFLite inference

After ~2 weeks of captured images with ground-truth labels (provided by Agronomy Agent review):

1. Fine-tune MobileNetV2 on the `healthy / yellowing / wilting` classes using the captured archive.
2. Export to TFLite FP16 model (~8 MB; fits in Pi 4 RAM with headroom).
3. Run `tflite_runtime` interpreter alongside the HSV detector; take the maximum severity from both.
4. The HSV detector remains as a fallback if the TFLite model file is absent.

---

## 6. MQTT Output Schema

Extends the base topic structure in `docs/iot-architecture-v1.md`.

### 6.1 Topics

| Topic | Direction | QoS | Retained | Description |
|---|---|---|---|---|
| `farm/camera/{nodeId}/inference` | Pi → broker | 1 | no | CV result per capture interval |
| `farm/camera/{nodeId}/status` | Pi → broker | 1 | yes | `"online"` / `"offline"` (LWT) |
| `farm/camera/{nodeId}/alert` | Pi → broker | 2 | no | Emitted only when severity ≥ `warning` |

`{nodeId}` = `camera-node-01` (and `camera-node-02`, `camera-node-03` when additional Pi units are deployed).

### 6.2 Inference payload

```json
{
  "node": "camera-node-01",
  "zone": "grow-rack-a",
  "ts": 1745236800,
  "frame_id": "cam01-1745236800",
  "thumbnail_path": "/data/frames/cam01-1745236800-thumb.jpg",
  "lighting_ok": true,
  "inference": {
    "yellowing": {
      "detected": false,
      "severity": "none",
      "yellow_ratio": 0.07,
      "confidence": 0.90
    },
    "wilt": {
      "detected": false,
      "severity": "none",
      "coverage_pct": 54.3,
      "coverage_delta_pct": -2.1,
      "confidence": 0.90
    }
  },
  "pipeline_version": "1.0.0"
}
```

### 6.3 Alert payload

Emitted to `farm/camera/{nodeId}/alert` whenever any detector returns severity `warning` or `alert`. Idempotent: a new alert is not published for the same detector + severity until severity drops to `none` and rises again (hysteresis guard).

```json
{
  "node": "camera-node-01",
  "zone": "grow-rack-a",
  "ts": 1745236900,
  "alert_type": "plant_health",
  "detector": "yellowing",
  "severity": "warning",
  "detail": {
    "yellow_ratio": 0.22,
    "confidence": 0.90
  },
  "frame_id": "cam01-1745236900"
}
```

### 6.4 Status / LWT

```
Topic:   farm/camera/camera-node-01/status
Payload: "online"   (published on connect)
LWT:     "offline"  (broker publishes on unexpected disconnect)
QoS:     1, retained
```

### 6.5 QoS rationale

- `inference`: QoS 1 (at-least-once). Duplicate inference messages are safe; backend deduplicates on `(node, ts)`.
- `alert`: QoS 2 (exactly-once). Prevent duplicate alert notifications to Telegram/email.
- `status`: QoS 1 retained. Dashboard shows last-known camera state immediately on subscribe.

---

## 7. Offline Buffering

If MQTT is unavailable, inference results are written to a local SQLite database and replayed on reconnect.

```sql
CREATE TABLE IF NOT EXISTS inference_buffer (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts       INTEGER NOT NULL,
    topic    TEXT NOT NULL,
    payload  TEXT NOT NULL,
    replayed INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_ts ON inference_buffer(ts);
```

**Write path:** On MQTT publish failure, insert row with `replayed=0`.  
**Flush path:** On reconnect, select rows with `replayed=0` ORDER BY `ts` ASC, publish each, set `replayed=1`. Purge rows older than 7 days (inference data has limited retrospective value beyond that).

---

## 8. Security Baseline

| Concern | Measure |
|---|---|
| MQTT credentials | Stored in `config.json` (not in code); never committed |
| Frame archive | Local filesystem only; not exposed via HTTP without auth |
| SSH access to Pi | Key-based only; disable password SSH (`PasswordAuthentication no`) |
| OS updates | `unattended-upgrades` for security patches |
| Camera stream | Not exposed as RTSP; images are processed locally only |

> Camera frames that include security-relevant views (entry points, perimeter) are shared with the Security & Surveillance Agent's pipeline. See Section 10 for coordination details.

---

## 9. Failure Modes

| Failure | Detection | Response |
|---|---|---|
| Camera not detected | `picamera2` raises `RuntimeError` on init | Log, set status `"offline"`, retry every 60 s |
| Low-light frame (mean V < 50) | Computed in preprocessing | Discard frame, do not publish, log `"low_light"` |
| MQTT disconnect | `paho-mqtt` on_disconnect callback | Buffer to SQLite, exponential backoff reconnect |
| CV exception (unexpected frame data) | try/except around detector | Log traceback, skip current frame, continue |
| Disk full (frame archive) | OSError on frame write | Delete oldest 100 frames, retry, alert via MQTT if possible |

---

## 10. Coordination with Security & Surveillance Agent

The following items require active coordination. A comment will be posted on FARA-21 to tag the Security & Surveillance Agent.

### Items needed from Security & Surveillance Agent

1. **Camera placement map** — exact mounting position and angle for each OV5647 unit so the CV pipeline's zone labels (`zone` field in payload) reflect the actual grow rack.
2. **Shared frame access** — if Security needs access to raw frames (for motion detection or intrusion monitoring), they should read from the same `/data/frames/` archive directory on the Pi (or subscribe to a dedicated RTSP stream if one is added in future). No separate camera process should run concurrently (CSI port is exclusive).
3. **Alert routing** — Security's alert system should subscribe to `farm/camera/+/alert` alongside the plant-health alert consumer. Payloads include a `detector` field to distinguish plant-health alerts (`yellowing`, `wilt`) from any future security-related detectors.
4. **Lighting schedule** — the OV5647 IR-cut switches automatically, but if Security uses the camera at night, confirm that IR illuminators are present at the mounting location, or the night-vision frames will be too dark for plant CV (mean V < 50, frame discarded).

### What this node provides to Security

- `farm/camera/{nodeId}/status` — camera online/offline state (retained)
- `farm/camera/{nodeId}/inference` — timestamped, zone-tagged frame records (with `frame_id` pointer to archive)
- Alert hysteresis guard prevents notification spam shared across both alert consumers

---

## 11. Deliverables for Electrical & Energy Engineering

1. **Mounting hardware:** Camera mount (CSI ribbon extension if distance > 15 cm from Pi), anti-vibration foam pad.
2. **Power:** Pi 4 requires 5V/3A USB-C. Confirm PSU is in place at mounting location.
3. **Network:** Pi 4 should connect via WiFi to `FarmNet` 2.4 GHz (or Ethernet if a drop is available at mounting location — preferred for reliability).
4. **Ribbon cable length:** Standard CSI ribbon is 15 cm. If the camera must mount >15 cm from the Pi, a longer FPC ribbon (50 cm or 1 m) must be procured.

---

## 12. File Layout

```
firmware/camera_node/
├── camera_node.py          # main entry point (capture → detect → publish)
├── plant_cv.py             # yellowing and wilt detector functions
├── mqtt_client.py          # MQTT wrapper with offline buffer
├── config.example.json     # template (commit this)
├── config.json             # filled-in secrets (do NOT commit)
├── requirements.txt        # pip deps
└── install.sh              # one-shot setup script for Pi OS Bookworm
```

---

*Document version 1.0 — initial camera node specification. Update on every significant hardware or protocol change.*
