# Hardware Inventory — Farming Robots

**Status key:** ✓ Owned | ✗ Needed | ⚠ Owned but gap noted

Last updated: 2026-04-20

---

## Compute & Microcontrollers

| Item | Qty | Status | Docs | Notes |
| --- | --- | --- | --- | --- |
| Heltec WiFi Kit 32 V3 | 1 | ✓ | [Heltec](https://heltec.org/project/wifi-kit32-v3/) | ESP32-S3 240MHz dual-core, BT5, WiFi, 8MB flash, 0.96" OLED, 2×I2C, 3×UART. Primary IoT node platform. |
| HiLetgo ESP8266 NodeMCU CP2102 | 3 | ✓ | — | WiFi only, limited GPIO, no BT. Suitable for simple actuator nodes or WiFi relay only. Not a substitute for ESP32. |
| Arduino Mega 2560 | 1 | ✓ | [Arduino](https://docs.arduino.cc/hardware/mega-2560/) | ATmega2560, 16MHz, 54 digital I/O, 16 analog inputs, 4×UART. Ideal for multi-sensor analog prototyping (Plan B). |
| Arduino Uno R3 | 2 | ✓ | [Arduino](https://docs.arduino.cc/hardware/uno-rev3/) | ATmega328P, 16MHz, 14 digital I/O, 6 analog inputs. Good for simple actuator prototyping. |
| Raspberry Pi 4 | 1 | ✓ | [RPi](https://www.raspberrypi.com/products/raspberry-pi-4-model-b/) | BCM2711 quad-core A72 1.5GHz, up to 8GB RAM, 40 GPIO, 1×CSI, WiFi, BT5. Primary camera gateway + TF Lite inference host. |
| ESP32-S3 DevKitC | 0 | ✗ | — | Need ×3 more to reach 4 total sensor/actuator nodes (Plan A). |
| Raspberry Pi Zero 2W | 0 | ✗ | — | Need ×2 to host the 2 remaining Pi cameras. |

---

## Sensors

| Item | Qty | Status | Docs | Interface | Notes |
| --- | --- | --- | --- | --- | --- |
| Atlas Scientific Surveyor Analog pH Kit | 1 | ⚠ | [Atlas](https://atlas-scientific.com/kits/surveyor-analog-ph-kit/) | Analog | Includes pH probe. **Missing calibration solutions** (pH 4, 7, 10 pouches). Without calibration, readings will drift. Add to procurement. |
| DFRobot Gravity Analog TDS Sensor (SEN0244) | 1 | ✓ | [DFRobot](https://wiki.dfrobot.com/sen0244/) | Analog, 0–1000 ppm, ±10% | Adequate for Phase 1 lettuce (400–600 ppm) and strawberries (600–900 ppm). |
| DHT22 Temperature + Humidity | 2 | ✓ | — | Digital 1-Wire | Confirmed and tested. Covers air temp + humidity for sensor nodes. |
| Photovoltaic sensors | 2 | ⚠ | — | Analog | Gives light on/off + rough intensity. Not calibrated PAR. Adequate for Phase 1 light detection. |
| Arducam OV5647 5MP 1080P Night Vision | 3 | ✓ | — | CSI (Raspberry Pi) | Day/night with automatic IR-cut switching. Requires Pi host per camera. Used for Hermes plant health CV. |
| Atlas EZO-pH circuit | 0 | ✗ | — | I2C / UART | Plan A optimal sensor. Digital, ±0.002 accuracy. |
| Atlas EZO-EC circuit | 0 | ✗ | — | I2C / UART | Plan A optimal sensor. Replaces DFRobot TDS for precision EC measurement. |
| MH-Z19B or SCD30 CO₂ sensor | 0 | ✗ | — | UART / I2C | No CO₂ coverage in current inventory. Needed for both plans. |
| BH1750 or AS7341 PAR/lux sensor | 0 | ✗ | — | I2C | Plan A: AS7341 spectral. Plan B: BH1750 is low-cost and adequate. |
| DFRobot Waterproof DS18B20 Temperature Sensor | 1 | ✓ | [DFRobot](https://www.dfrobot.com/product-689.html) | OneWire | IP68, ±0.5°C (-10–85°C), 9–12-bit selectable, 3.0–5.5V, stainless 6mm×35mm probe, 95cm cable, unique 64-bit ID. Requires 4.7kΩ pull-up. |
| pH 4 / 7 / 10 calibration solutions | 0 | ✗ | — | — | Required to calibrate the Atlas Surveyor pH probe. Must procure before first use. |

---

## Actuators & Fluid System

| Item | Qty | Status | Docs | Notes |
| --- | --- | --- | --- | --- |
| Gikfun 12V DC Peristaltic Dosing Pump (AE1207) | ? | ✓ | [Gikfun](https://gikfun.com/products/gikfun-12v-dc-dosing-pump-peristaltic-dosing-head-with-connector-for-arduino-aquarium-lab-analytic-diy) | 12V, 0–100 ml/min, 2mm ID tubing, reversible, snap-in pump head for easy cleaning. For nutrient dosing. |
| Gikfun Mini DC 6V–12V R385 Diaphragm Pump (EK1856) | ? | ✓ | — | For irrigation / water circulation. |
| Aquarium 4-way dosing tube holder | 1 | ✓ | — | Tube routing for dosing lines. |
| Marinecolor 3-room acrylic dosing reservoir (4.5L) | 1 | ✓ | — | 3 separate compartments for nutrient A, B, and pH-down solutions. |
| MOSFET boards | 0 | ✗ | — | Needed for LED array dimming and fan PWM speed control. |

---

## Power & Electronics

| Item | Qty | Status | Notes |
| --- | --- | --- | --- |
| MELIFE MB102 3.3V/5V Breadboard Power Supply | 5 | ✓ | Prototyping only — not suitable for permanent deployment. |
| DGZZI 12V → 3.3/5/12V DC-DC Step-Down Converter | 2 | ✓ | Useful for powering mixed-voltage sensor circuits from a 12V supply. |
| Letool JST 1.25mm 2-pin connectors | 30 pairs | ✓ | Wiring between boards and sensors. |
| 16MHz Quartz Crystal Oscillators | 50 | ✓ | For bare ATmega chip builds. |
| Gikfun LED assortment 300 pcs | 1 | ✓ | Status indicators. |

---

## Component Kits

| Item | Status | Notes |
| --- | --- | --- |
| ELEGOO UNO R3 Super Starter Kit | ✓ | Includes UNO R3 board, LCD1602, relay module ×1, servo, stepper motor. Useful for actuator prototyping. |
| ELEGOO 37-in-1 Sensor Modules Kit | ✓ | Contains DHT11, photoresistor, tilt sensors, and misc modules. **Check for DS18B20 water temp probe** — confirm before ordering separately. |

---

## Unresolved Amazon ASINs

The following items from Amazon order history were not identified (Amazon blocked fetches). Please confirm what these are:

| ASIN | Link |
| --- | --- |
| B07X3S4B1W | ~~resolved~~ MELIFE MB102 3.3V/5V Breadboard Power Supply — already listed under Power & Electronics |
| B07SNGVH5T | https://www.amazon.com/dp/B07SNGVH5T |
| B010F5V0QC | https://www.amazon.com/dp/B010F5V0QC |
| B01LXVQ4YJ | https://www.amazon.com/dp/B01LXVQ4YJ |
| B005MN8FPW | https://www.amazon.com/dp/B005MN8FPW |
| B01D8KOZF4 | https://www.amazon.com/dp/B01D8KOZF4 |

---

## Procurement Gaps Summary

Items needed before prototyping can begin in earnest:

### Urgent (blocks prototyping)
- pH 4 / 7 / 10 calibration solutions — pH sensor unusable without these
- CO₂ sensor (MH-Z19B or SCD30) — no coverage at all

### Plan B (scaled-down, current hardware)
- BH1750 lux sensor — cheap I2C, adequate for Phase 1 light monitoring
- MOSFET boards — LED dimming + fan control

### Plan A (optimal, full build)
- ESP32-S3 DevKitC ×3 (to reach 4 nodes total)
- Atlas EZO-pH circuit
- Atlas EZO-EC circuit
- AS7341 spectral PAR sensor
- Raspberry Pi Zero 2W ×2 (for remaining cameras)
- Proper 5V/2A power supplies per node (replace breadboard modules)

---

## Two-Plan Architecture

This inventory supports two parallel build tracks. See `docs/iot-architecture-v1.md` for the full ESP32 node design.

### Plan B — Scaled-Down (build now with what you have)
- **Sensor hub:** Arduino Mega 2560 — 16 analog inputs handle analog pH + TDS + photovoltaic sensors simultaneously
- **WiFi/MQTT node:** Heltec ESP32-S3 — reads sensor data from Mega via UART, publishes to MQTT broker
- **Humidity:** DHT22 connected directly to ESP32-S3 digital pin
- **Actuators:** Arduino Uno R3 + relay board from starter kit for pump control
- **Camera gateway:** Raspberry Pi 4 + Arducam OV5647 (1 camera initially)
- **Limitation:** Analog sensors need careful ADC calibration; no CO₂ without additional purchase

### Plan A — Optimal (procure and build)
- **All nodes:** ESP32-S3 DevKitC (4× minimum) — WiFi + BT, enough GPIO for full sensor pin map
- **pH:** Atlas EZO-pH (I2C) — ±0.002 accuracy, no ADC noise
- **EC:** Atlas EZO-EC (I2C) — replaces DFRobot TDS
- **CO₂:** MH-Z19B (UART) or SCD30 (I2C)
- **Light:** AS7341 spectral PAR sensor
- **Humidity:** SHT31 (I2C, more stable than DHT22)
- **Camera gateway:** Raspberry Pi per camera (3× total)
- **All sensors digital:** eliminates ADC noise and calibration drift issues
