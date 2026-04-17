# Farming Robots — IoT Prototype Architecture v1

**Scope:** Phase 1 ESP32 prototype. Arduino IDE / MicroPython. Proven-in-field for 2+ weeks, then migrate to ESP-IDF for production.

**Date:** 2026-04-16  
**Author:** Software Engineering Agent  
**Goal:** Farm Infrastructure Live

---

## 1. System Overview

```
[Sensor Nodes] ──WiFi──> [Gateway Node] ──MQTT──> [Broker (Mosquitto, local)] ──> [Backend API]
[Actuator Nodes] <──WiFi── [Gateway Node]                                      ──> [Dashboard]
```

Three node classes:

| Class | Function | Prototype Platform |
| --- | --- | --- |
| Sensor Node | Read environmental/chemical data | ESP32 + Arduino IDE |
| Actuator Node | Drive pumps, LEDs, fans, valves | ESP32 + Arduino IDE |
| Gateway Node | Aggregate, relay, bridge to MQTT | ESP32 or Raspberry Pi |

All nodes: local SD-card or SPIFFS buffer → replay on reconnect. No reading is ever discarded.

---

## 2. Sensor Node Design

### 2.1 Sensors per node (Phase 1)

| Sensor | Measurement | Protocol | Library |
| --- | --- | --- | --- |
| Atlas Scientific EZO-pH | pH (0–14, ±0.002) | I²C or UART | `EZO_I2C` / serial |
| Atlas Scientific EZO-EC | EC / TDS (µS–mS/cm) | I²C or UART | `EZO_I2C` / serial |
| DS18B20 | Water temperature (°C) | OneWire | `OneWire` + `DallasTemperature` |
| DHT22 or SHT31 | Air temp + humidity | OneWire / I²C | `DHT.h` or `Adafruit_SHT31` |
| MH-Z19B or SCD30 | CO₂ (ppm) | UART or I²C | `MHZ19` or `SparkFun_SCD30` |
| AS7341 or BH1750 | PAR / lux | I²C | `Adafruit_AS7341` or `BH1750` |

Prefer I²C where possible to reduce pin count. Use 4.7 kΩ pull-ups on SDA/SCL.

### 2.2 ESP32 Pin Map (Sensor Node)

```
GPIO 21  → SDA (I²C bus: pH, EC, CO2, PAR)
GPIO 22  → SCL (I²C bus)
GPIO 4   → OneWire (DS18B20)
GPIO 16  → UART2 RX (MH-Z19B TX)
GPIO 17  → UART2 TX (MH-Z19B RX)
GPIO 5   → DHT22 data
GPIO 2   → Status LED
3V3/GND  → Sensor power rails
```

> Assign I²C addresses: pH=0x63, EC=0x64, SCD30=0x61, AS7341=0x39, SHT31=0x44

### 2.3 Sensor Node Firmware Flow (Arduino IDE)

```
setup():
  init WiFi (connect, with retry + backoff)
  init MQTT client (PubSubClient)
  init I²C, OneWire, UART sensors
  init SPIFFS / SD buffer
  set sample interval (default 60 s)

loop():
  if (millis() - lastSample >= sampleInterval):
    readings = readAllSensors()
    payload = buildJSON(readings, nodeId, timestamp)
    if (mqttConnected):
      publish(payload)
      flushBuffer()      // replay any buffered readings
    else:
      appendToBuffer(payload)
    lastSample = millis()
  mqttClient.loop()
  checkWiFi()
```

### 2.4 Reading Format

```json
{
  "node": "sensor-node-01",
  "ts": 1744840000,
  "ph": 6.2,
  "ec": 1450,
  "water_temp_c": 22.3,
  "air_temp_c": 24.1,
  "humidity_pct": 68.4,
  "co2_ppm": 820,
  "par_umol": 310
}
```

---

## 3. Actuator Node Design

### 3.1 Actuators per node (Phase 1)

| Actuator | Control Method | Notes |
| --- | --- | --- |
| Nutrient / dosing pumps (×3) | PWM or on/off via relay | 5 V peristaltic; relay board |
| Irrigation pump | Relay (on/off) | 12 V or 24 V submersible |
| Grow LED array | PWM dimming | MOSFET gate (e.g. IRLZ44N) |
| Ventilation fan | PWM speed control | 12 V brushless, MOSFET |
| Ball valve / solenoid | Relay (on/off) | 12 V; fly-back diode required |

### 3.2 ESP32 Pin Map (Actuator Node)

```
GPIO 25  → Relay 1 (nutrient pump A)
GPIO 26  → Relay 2 (nutrient pump B)
GPIO 27  → Relay 3 (pH-down dosing pump)
GPIO 14  → Relay 4 (irrigation pump / solenoid)
GPIO 32  → PWM channel 0 (LED array MOSFET gate)
GPIO 33  → PWM channel 1 (fan MOSFET gate)
GPIO 2   → Status LED
```

Use active-LOW relay boards: HIGH = OFF, LOW = ON. Add 1 kΩ series resistor on each relay GPIO.  
Fly-back diodes (1N4007) across all inductive loads.

### 3.3 Actuator Node Firmware Flow

```
setup():
  init WiFi + MQTT
  subscribe to: farm/actuator/{nodeId}/cmd
  init PWM channels (ledc)
  restore last-known state from SPIFFS (survives reboot)

loop():
  mqttClient.loop()   // dispatches incoming commands
  checkWiFi()
  heartbeatPublish()  // publish state every 30 s

onMessage(topic, payload):
  cmd = parseJSON(payload)
  switch (cmd.actuator):
    "pump_a": setRelay(GPIO25, cmd.state)
    "led":    setLEDPWM(cmd.duty_pct)
    "fan":    setFanPWM(cmd.duty_pct)
    ...
  publishAck(cmd.requestId, "ok")
  saveStateToSPIFS()
```

### 3.4 Command Format

```json
{
  "requestId": "req-abc123",
  "actuator": "pump_a",
  "state": true,
  "duty_pct": null
}
```

Ack format:

```json
{
  "requestId": "req-abc123",
  "node": "actuator-node-01",
  "ts": 1744840010,
  "result": "ok"
}
```

---

## 4. Gateway Node Design

The gateway aggregates sensor readings and forwards commands. In Phase 1 this can be a dedicated ESP32 with external WiFi or a Raspberry Pi Zero 2 W.

### 4.1 Responsibilities

- MQTT broker bridge: relay local MQTT → cloud MQTT (when internet is up)
- Retain last-known values for each sensor node (for dashboard offline mode)
- Health-check all nodes; alert if silent >5 min
- NTP sync; provide local time reference to nodes

### 4.2 Gateway Firmware / Software

**ESP32 option (prototype):** Use Arduino + PubSubClient. Subscribe to all `farm/#` topics, re-publish to cloud broker via TLS.

**Raspberry Pi option (preferred for Phase 1 gateway):** Run Mosquitto locally. Configure Mosquitto bridge to cloud broker. Advantages: persistent storage, Python scripting, no firmware flash cycle.

```ini
# Mosquitto bridge config snippet
connection cloud-bridge
address broker.farmingrobots.io:8883
topic farm/# both 0
bridge_cafile /etc/ssl/certs/ca-certificates.crt
bridge_tls_version tlsv1.3
remote_username ${MQTT_USER}
remote_password ${MQTT_PASS}
```

---

## 5. MQTT Topic Structure

```
farm/
  sensor/{nodeId}/data          # sensor readings (QoS 1, retained)
  sensor/{nodeId}/status        # online/offline heartbeat (QoS 1, retained)
  actuator/{nodeId}/cmd         # command to actuator node (QoS 1)
  actuator/{nodeId}/ack         # ack from actuator node (QoS 1)
  actuator/{nodeId}/state       # current actuator state (QoS 1, retained)
  gateway/status                # gateway heartbeat
  alert/{nodeId}/{alertType}    # threshold alerts (QoS 2)
```

**QoS policy:**
- Sensor data: QoS 1 (at-least-once). Duplicates are safe; timestamps deduplicate on ingest.
- Commands/acks: QoS 1.
- Alerts: QoS 2 (exactly-once) to prevent double-notification.
- Retained flag on `/data`, `/state`, `/status`: dashboard gets last-known value on subscribe.

**Node IDs:** kebab-case, e.g. `sensor-node-01`, `actuator-node-01`. Encode in firmware at flash time or read from SPIFFS config file.

---

## 6. Local Buffering Strategy

### Rationale
Zambia internet is unreliable. A node must never drop a reading. Reconnection may be minutes or hours later.

### Implementation (SPIFFS / LittleFS on ESP32)

```
/buffer/
  readings.jsonl      # append-only, one JSON object per line
  buffer_meta.json    # { "tail_offset": 1024, "count": 47 }
```

**Write path:**
1. Attempt MQTT publish.
2. On failure: `appendLine(readings.jsonl, payload)` + update `buffer_meta.json`.

**Flush path (on reconnect):**
1. Open `readings.jsonl`, seek to `tail_offset`.
2. Publish each line with QoS 1; wait for PUBACK before advancing offset.
3. On full flush: truncate file, reset meta.

**Limits:**
- Max buffer size: 512 KB (fits ~8,000 readings at 60-byte average).
- If buffer full: drop oldest line (FIFO eviction). Log dropped count.
- SPIFFS wear: write only on disconnect/reconnect events, not every reading when online.

### Replay ordering
Publish buffered readings in chronological order (file is naturally append-ordered). Include original `ts` timestamp so backend ingests correctly regardless of replay delay.

---

## 7. Security Baseline (Prototype)

| Concern | Measure |
| --- | --- |
| MQTT credentials | Stored in SPIFFS config file (not compiled into firmware) |
| TLS | Use `WiFiClientSecure` with CA certificate bundle on cloud connection |
| OTA updates | Password-protected ArduinoOTA; disable in production build |
| Default passwords | Never ship firmware with default MQTT/OTA passwords |
| Secrets in repo | `.gitignore` any `config.json` with credentials |

Config file schema (loaded at boot from SPIFFS `/config.json`):

```json
{
  "wifi_ssid": "FarmNet",
  "wifi_pass": "...",
  "mqtt_host": "192.168.1.10",
  "mqtt_port": 1883,
  "mqtt_user": "node01",
  "mqtt_pass": "...",
  "node_id": "sensor-node-01",
  "sample_interval_s": 60
}
```

Flash config separately from firmware binary. Never commit `config.json` to source control.

---

## 8. Libraries & Dependencies

| Library | Purpose | Source |
| --- | --- | --- |
| `PubSubClient` | MQTT client | Arduino Library Manager |
| `ArduinoJSON` | JSON encode/decode | Arduino Library Manager |
| `OneWire` + `DallasTemperature` | DS18B20 | Arduino Library Manager |
| `DHT sensor library` | DHT22 | Adafruit / Arduino Library Manager |
| `Adafruit SHT31` | SHT31 humidity | Arduino Library Manager |
| `MHZ19` | MH-Z19B CO2 | Arduino Library Manager |
| `SparkFun_SCD30` | SCD30 CO2 | Arduino Library Manager |
| `Adafruit AS7341` | PAR spectral sensor | Arduino Library Manager |
| `BH1750` | Lux sensor | Arduino Library Manager |
| `LittleFS` | Local file buffer | Built-in ESP32 Arduino core |
| `WiFiClientSecure` | TLS for cloud MQTT | Built-in ESP32 Arduino core |
| `ArduinoOTA` | OTA firmware updates | Built-in ESP32 Arduino core |
| `NTPClient` | Time sync | Arduino Library Manager |

---

## 9. Phase 1 → Production Migration Checklist

When a prototype node is stable for 2+ weeks in field conditions:

- [ ] Re-implement in ESP-IDF or FreeRTOS tasks (one task per sensor, one MQTT task)
- [ ] Replace `delay()` with `vTaskDelay()` throughout
- [ ] Add hardware watchdog (ESP-IDF `esp_task_wdt`)
- [ ] Use NVS (Non-Volatile Storage) instead of SPIFFS for config
- [ ] Enable secure boot + flash encryption
- [ ] Move OTA to HTTPS + code-signed images
- [ ] Add TLS mutual auth (client cert) for MQTT
- [ ] Write calibration procedure and save calibration constants to NVS
- [ ] Add unit tests for sensor parsing and buffer logic

---

## 10. Deliverables for Electrical & Energy Engineering

The following items require physical work and are escalated:

1. **Bill of Materials (BOM):** ESP32 dev boards (×4 minimum), sensor breakout boards, relay modules, MOSFET boards, DS18B20 probes, DHT22 modules, MH-Z19B sensor, Atlas EZO-pH + EZO-EC modules, power supply (5 V, 2 A per node).
2. **Wiring spec:** Full pin map per node (see sections 2.2 and 3.2). Provide as KiCad schematic or clearly annotated Fritzing diagram.
3. **Flash procedure:** Flash `config.json` via serial before deployment. Provide step-by-step flashing guide for technician.
4. **Network requirement:** WiFi AP covering grow area. Dedicated SSID `FarmNet` on 2.4 GHz. Gateway node requires Ethernet or stable WiFi backhaul to router.

---

*Document version 1.0 — initial prototype architecture. Update on every significant hardware or protocol change.*
