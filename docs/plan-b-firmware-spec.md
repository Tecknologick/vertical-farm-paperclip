# Plan B Firmware Specification

**Status:** Prototype — ready to flash  
**Date:** 2026-04-21  
**Issue:** FARA-20  
**Author:** Software Engineering Agent

---

## Overview

Plan B uses the hardware currently on hand:

| Role | Hardware | Firmware |
|---|---|---|
| Analog sensor hub | Arduino Mega 2560 | `firmware/mega_sensor_hub/` |
| WiFi / MQTT relay | Heltec WiFi Kit 32 V3 (ESP32-S3) | `firmware/esp32_mqtt_relay/` |

The Mega reads all analog sensors and the DS18B20. It outputs a JSON frame over UART once per sample interval. The ESP32-S3 ingests that frame, adds its own DHT22 reading, and publishes a combined payload to MQTT. If MQTT is unavailable the ESP32-S3 buffers readings to LittleFS and replays them on reconnect.

---

## Wiring Diagram

```
                  ┌─────────────────────────────────────────┐
                  │         Arduino Mega 2560               │
  Atlas pH ──A0──►│                                         │
  DFRobot TDS─A1─►│  reads sensors every 30 s              │
  PV sensor 1─A2─►│  sends JSON over Serial1 (TX1 pin 18)  │
  PV sensor 2─A3─►│                                         │
  DS18B20 ────D2─►│  (4.7kΩ pull-up to 5V)                 │
                  └──────────────┬──────────────────────────┘
                                 │ UART 9600 baud
                         TX1 (pin 18) → GPIO4 (RX1)
                         RX1 (pin 19) ← GPIO5 (TX1, reserved)
                                 │
                  ┌──────────────▼──────────────────────────┐
                  │   Heltec WiFi Kit 32 V3 (ESP32-S3)      │
  DHT22 ──GPIO6──►│                                         │
                  │  • reads Mega UART (non-blocking)       │
                  │  • reads DHT22 air temp + humidity      │
                  │  • publishes JSON to MQTT               │
                  │  • buffers to LittleFS if offline       │
                  └──────────────────────────────────────────┘
```

### Pin Reference

#### Arduino Mega 2560

| Pin | Function | Notes |
|---|---|---|
| A0 | Atlas Surveyor pH analog input | 0–3.07 V → pH 0–14 |
| A1 | DFRobot TDS analog input | 0–5 V |
| A2 | Photovoltaic sensor 1 | 0–5 V raw ADC |
| A3 | Photovoltaic sensor 2 | 0–5 V raw ADC |
| D2 | DS18B20 OneWire data | 4.7 kΩ pull-up to 5 V required |
| TX1 / D18 | UART to ESP32-S3 RX | 9600 baud |
| RX1 / D19 | UART from ESP32-S3 TX | reserved, not used in v1 |
| 5V | Power rail | — |
| GND | Ground | — |

> **Level shifter note:** The Mega runs at 5 V logic; the Heltec at 3.3 V. TX1 from the
> Mega into GPIO4 on the ESP32-S3 exceeds the 3.3 V input spec. Use a voltage divider
> (10 kΩ + 20 kΩ) or a proper 5 V→3.3 V logic level shifter on the TX1 line before
> Phase 1 hardware is considered permanent. For initial benchtop testing many ESP32
> GPIOs tolerate 5 V briefly, but this is not specified and may damage the device.

#### Heltec WiFi Kit 32 V3 (ESP32-S3)

| GPIO | Function | Notes |
|---|---|---|
| GPIO4 | UART1 RX ← Mega TX1 | needs level shifter (see above) |
| GPIO5 | UART1 TX → Mega RX1 | reserved for future commands |
| GPIO6 | DHT22 data | 10 kΩ pull-up to 3.3 V |
| GPIO17 | OLED SDA | used by built-in display — do not reassign |
| GPIO18 | OLED SCL | used by built-in display — do not reassign |
| GPIO35 | Built-in LED | active-HIGH |
| GPIO36 | Vext enable | HIGH = 3.3 V peripheral rail on |
| 3.3 V | Power | max 300 mA from Heltec on-board regulator |
| GND | Ground | — |

---

## UART Protocol (Mega → ESP32-S3)

- **Baud rate:** 9600 8N1
- **Framing:** newline-delimited JSON (`\n` terminated)
- **Interval:** every `SAMPLE_INTERVAL_MS` (default 30 000 ms)
- **Direction:** Mega → ESP32-S3 only in v1 (unidirectional)

### Frame format

```json
{"ph":6.21,"tds":452.3,"pv1":612,"pv2":608,"wt":22.50}
```

Field semantics:

| Field | Type | Unit | Notes |
|---|---|---|---|
| `ph` | float (2 dp) | pH | `null`/omitted if Atlas Surveyor disconnected |
| `tds` | float (1 dp) | ppm | temperature-compensated |
| `pv1` | int | ADC counts 0–1023 | raw light reading, sensor 1 |
| `pv2` | int | ADC counts 0–1023 | raw light reading, sensor 2 |
| `wt` | float (2 dp) | °C | omitted if DS18B20 disconnected |

---

## MQTT Topic Schema (Plan B)

Extends the base schema in `docs/iot-architecture-v1.md` with the Plan B node ID.

### Topics

| Topic | Direction | QoS | Retained | Description |
|---|---|---|---|---|
| `farm/sensor/mega-hub-01/data` | ESP32 → broker | 1 | yes | Full sensor reading (JSON) |
| `farm/sensor/mega-hub-01/status` | ESP32 → broker | 1 | yes | `"online"` / `"offline"` (LWT) |

### Sensor reading payload

```json
{
  "node": "mega-hub-01",
  "ts": 1745236800,
  "ph": 6.21,
  "tds": 452.3,
  "pv1_raw": 612,
  "pv2_raw": 608,
  "water_temp_c": 22.50,
  "air_temp_c": 26.1,
  "humidity_pct": 64.3
}
```

Field notes:
- `ts`: Unix epoch seconds (UTC). Set via NTP when WiFi is available; falls back to
  `millis()/1000` if NTP has not yet synced. Backend should treat sub-2020 timestamps
  as relative-only.
- `pv1_raw` / `pv2_raw`: raw ADC counts (0–1023). Phase 1 light detection threshold:
  counts > 100 → light present. Calibrated lux not available until BH1750 is procured.
- `water_temp_c`: omitted if DS18B20 is disconnected.
- `air_temp_c` / `humidity_pct`: omitted if DHT22 read fails (DHT22 can occasionally
  return NaN on the first read after boot).

### QoS rationale

Sensor data at QoS 1 (at-least-once): duplicate readings are safe — the backend
deduplicates on `(node, ts)`. Status at QoS 1 retained: dashboard shows
last-known online/offline state immediately on subscribe.

---

## Flash Instructions

### Step 1 — Flash Mega 2560 firmware

1. Open `firmware/mega_sensor_hub/mega_sensor_hub.ino` in Arduino IDE 2.x.
2. Board: **Arduino Mega or Mega 2560**, Processor: **ATmega2560**.
3. Install libraries: `OneWire`, `DallasTemperature`, `ArduinoJson` (v6).
4. Upload via USB.
5. Open Serial Monitor at 115200 baud. Confirm JSON frames appear every 30 s.

### Step 2 — Prepare ESP32-S3 config

1. Copy `firmware/esp32_mqtt_relay/config.example.json` → `config.json`.
2. Fill in `wifi_pass`, `mqtt_pass` (and `mqtt_user` if your broker requires auth).
3. Do **not** commit `config.json` to source control.

### Step 3 — Upload config.json to ESP32-S3 LittleFS

Using the **ESP32 LittleFS Data Upload** Arduino IDE plugin (or `esptool.py`):

```bash
# esptool.py method — adapt port as needed
python3 -m esptool --chip esp32s3 --port /dev/ttyUSB0 --baud 921600 \
  write_flash 0x290000 littlefs.bin
```

Or use the Arduino IDE plugin: place `config.json` in `data/`, then
**Tools → ESP32 LittleFS Data Upload**.

### Step 4 — Flash ESP32-S3 firmware

1. Open `firmware/esp32_mqtt_relay/esp32_mqtt_relay.ino` in Arduino IDE 2.x.
2. Board: **Heltec WiFi Kit 32(V3)** (from Heltec ESP32 Series board package).
3. Install libraries: `PubSubClient`, `ArduinoJson` (v6), `DHT sensor library` (Adafruit).
4. Upload via USB.
5. Open Serial Monitor at 115200 baud. Confirm WiFi connects, MQTT connects,
   and readings publish every 30 s.

### Step 5 — Verify on broker

```bash
mosquitto_sub -h 192.168.1.10 -t "farm/sensor/mega-hub-01/#" -v
```

Expect output like:
```
farm/sensor/mega-hub-01/status online
farm/sensor/mega-hub-01/data {"node":"mega-hub-01","ts":1745236800,"ph":6.21,...}
```

---

## pH Calibration Procedure

> **Blocker:** pH 4 / 7 calibration solutions must be procured first (see hardware-inventory.md).

1. Prepare pH 7 buffer. Rinse probe with distilled water. Submerge in pH 7.
2. Note ADC reading from Serial Monitor (`ph` field after `* (5/1023)` back-calculation).
3. Repeat with pH 4 buffer.
4. Compute actual `PH_CAL_SLOPE` and `PH_CAL_OFFSET` from the two data points.
5. Update constants in `mega_sensor_hub.ino`, reflash.
6. Verify with a third buffer (pH 10) if available.

---

## Known Limitations (Plan B vs Plan A)

| Aspect | Plan B | Plan A |
|---|---|---|
| pH accuracy | ±0.1–0.3 pH (ADC noise + analog drift) | ±0.002 (Atlas EZO-pH digital) |
| EC accuracy | ±10% (DFRobot TDS) | ±1% (Atlas EZO-EC) |
| Light measurement | Raw ADC, no lux calibration | Calibrated lux (BH1750) or PAR (AS7341) |
| CO₂ | Not available | MH-Z19B or SCD30 |
| Node count | 1 combined hub | 4 independent nodes |
| UART coupling | Mega failure disables all sensors | Independent per-node failure |

---

## Migration to Plan A

When procurement is complete:
1. Add BH1750 I²C to ESP32-S3 (GPIO17 SDA, GPIO18 SCL — already used by OLED; use
   second I²C bus on GPIO8/GPIO9 or replace OLED with standalone build).
2. Retire Mega when Atlas EZO-pH + EZO-EC arrive; wire EZO modules directly to ESP32-S3
   I²C bus. Remove UART coupling complexity.
3. Follow Phase 1 → Production migration checklist in `docs/iot-architecture-v1.md`.
