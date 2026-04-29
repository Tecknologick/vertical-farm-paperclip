# TDS Sensor + ESP32 Wiring & Setup Guide

**Hardware:** HiLetGo ESP32 (WROOM-32) · DFRobot Gravity TDS Sensor SEN0244 · Breadboard

---

## Parts Reference


| Part            | Model                   | Key Spec                                  |
| --------------- | ----------------------- | ----------------------------------------- |
| Microcontroller | HiLetGo ESP32 WROOM-32  | 3.3V logic, 12-bit ADC, dual-core 240MHz  |
| TDS Sensor      | DFRobot Gravity SEN0244 | 3.3–5.5V, analog out, 0–1000 ppm ±10%     |
| Breadboard      | Standard 830-point      | Used as a junction point for wires        |


---

## Wiring Overview

The ESP32's 3V3 pin powers the breadboard rails directly. The MB102 is not needed.

```
STEP 1 — HILETGO ESP32  (powers everything)
┌──────────────────────────────────────────────────────┐
│                                                      │
│  USB port    ───►  Mac or power bank                 │
│  3V3 pin     ───►  breadboard (+) rail               │
│  GND pin     ───►  breadboard (−) rail               │
│  GPIO36 (VP) ◄───  TDS SIG (blue wire)               │
│                                                      │
└──────────────────────────────────────────────────────┘

STEP 2 — DFROBOT TDS SENSOR SEN0244
┌──────────────────────────────────────────────────────┐
│                                                      │
│  VCC  (red wire)    ───►  breadboard (+) rail        │
│  GND  (black wire)  ───►  breadboard (−) rail        │
│  SIG  (blue wire)   ───►  ESP32 GPIO36  (VP pin)     │
│                                                      │
└──────────────────────────────────────────────────────┘
```

---

## Step-by-Step Connection Instructions

### Step 1 — Power the breadboard rails from the ESP32

Run two jumper wires from the ESP32 to the breadboard:

| ESP32 pin | Wire colour | Breadboard rail |
|-----------|-------------|-----------------|
| 3V3       | Red         | `+` rail        |
| GND       | Black       | `−` rail        |

The `3V3` pin outputs a regulated 3.3V. The TDS sensor draws under 10mA, which is well within its capacity.

### Step 2 — Wire the TDS sensor

The DFRobot SEN0244 has a 3-pin connector (red / black / blue):

| TDS wire | Colour | Connect to                                    |
| -------- | ------ | --------------------------------------------- |
| VCC      | Red    | Breadboard `+` rail                           |
| GND      | Black  | Breadboard `−` rail                           |
| SIG      | Blue   | ESP32 **GPIO36** (labelled `VP` on the board) |

### Step 3 — Power up

1. Plug the ESP32 into your Mac (or power bank) via USB.
2. The ESP32 boots and the 3V3 pin immediately goes live — the breadboard rails and TDS sensor are powered.
3. No switch to flip, no separate module needed.

---

## Why GPIO36?

GPIO36 (`VP`) is the recommended pin per DFRobot's own ESP32 sample code. It is part of **ADC1**, which is the safe ADC bank:


| ADC bank | GPIO pins                           | Safe with WiFi?                       |
| -------- | ----------------------------------- | ------------------------------------- |
| ADC1     | 32, 33, 34, 35, **36**, 39          | **Yes**                               |
| ADC2     | 0, 2, 4, 12, 13, 14, 15, 25, 26, 27 | **No** — disabled when WiFi is active |


GPIO36, 34, 35, and 39 are **input-only** pins with no internal pull-up or pull-down resistors — ideal for clean analog reads.

---

## Power Notes

- **The ESP32's 3V3 pin** outputs regulated 3.3V sourced from the board's onboard LDO regulator. The TDS sensor draws <10mA — well within its headroom.
- **Adding more sensors later:** the 3V3 pin can comfortably power several low-current sensors simultaneously (DHT22, DS18B20, photovoltaic sensors all draw under 5mA each). Watch the total — stay under ~150mA combined on the 3V3 pin.
- **The MB102 is not needed** for this setup. Keep it for later nodes where you need to power higher-draw actuators or multiple sensors at once.

---

## Software — What to Install on Your Mac

### Recommended: VS Code + pioarduino (best option)

The classic PlatformIO VS Code extension is **deprecated** as of 2025–2026. The community-maintained replacement is **pioarduino**, which supports the latest ESP32 Arduino core.

1. Install **[Visual Studio Code](https://code.visualstudio.com/)** (free, from Microsoft)
2. Open the Extensions panel (`Cmd+Shift+X`)
3. Search for **pioarduino** and install it
4. Create a new project → select board: `Espressif ESP32 Dev Module`
5. Framework: `Arduino`

**Why this over Arduino IDE:**

- Full project file management (not single-sketch files)
- Built-in serial monitor and plotter
- Dependency management (libraries auto-installed)
- Better suited for multi-file firmware like the Farming Robots sensor nodes

### Alternative: Arduino IDE 2.x (simpler, good for getting started)

1. Download **[Arduino IDE 2.x](https://www.arduino.cc/en/software)** for macOS
2. Open Preferences → add this URL to "Additional boards manager URLs":
  ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
  ```
3. Tools → Board → Boards Manager → search `esp32` → install **esp32 by Espressif Systems**
4. Select board: `ESP32 Dev Module`
5. Select port: the ESP32 will appear as `/dev/cu.usbserial-XXXX` or `/dev/cu.SLAB_USBtoUART`

**Use this if** you just want to get reading quickly and are not yet building the full firmware stack.

### Driver note for Mac

The HiLetGo ESP32 uses a **CP2102** USB-to-UART chip. macOS Sequoia (15.x) and later include this driver by default. If the board is not detected, download the driver from Silicon Labs: search "CP210x USB to UART Bridge VCP Drivers Silicon Labs".

---

## Test Sketch

Paste this into Arduino IDE or a PlatformIO `main.cpp` to verify the setup:

```cpp
#define TDS_PIN     36      // GPIO36 (VP) — ADC1_CH0
#define VREF        3.3f
#define ADC_RES     4096.0f
#define TEMP        25.0f   // °C — replace with DS18B20 reading later

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("TDS sensor ready");
}

void loop() {
  // Average 30 samples to reduce ADC noise
  float sum = 0;
  for (int i = 0; i < 30; i++) {
    sum += analogRead(TDS_PIN);
    delay(10);
  }
  float raw = sum / 30.0f;

  float voltage = raw * (VREF / ADC_RES);

  // Temperature-compensated TDS (DFRobot formula)
  float compensationCoeff = 1.0f + 0.02f * (TEMP - 25.0f);
  float compensatedV = voltage / compensationCoeff;

  float tds = (133.42f * compensatedV * compensatedV * compensatedV
             - 255.86f * compensatedV * compensatedV
             + 857.39f * compensatedV) * 0.5f;

  Serial.printf("Raw ADC: %.0f  Voltage: %.3f V  TDS: %.1f ppm\n",
                raw, voltage, tds);
  delay(1000);
}
```

Open **Tools → Serial Monitor** (or the PlatformIO serial monitor) at **115200 baud**.

---

## Expected Readings


| Water type                   | Expected TDS |
| ---------------------------- | ------------ |
| Distilled / RO water         | 0–50 ppm     |
| Tap water                    | 50–300 ppm   |
| Lettuce nutrient solution    | 400–600 ppm  |
| Strawberry nutrient solution | 600–900 ppm  |


If readings are near 0 with the probe in tap water, check that the GND wire between ESP32 and breadboard is connected.

---

## Known Limitations

- **ADC nonlinearity:** The ESP32 ADC is not perfectly linear, especially above ~3.1V. At 3.3V supply the TDS sensor output stays well below this ceiling, so error is minor for Phase 1 use.
- **No temperature compensation by default:** The formula above defaults to 25°C. For accurate readings, feed in live temperature from the DS18B20 waterproof sensor (already in inventory) into the `TEMP` variable.
- **±10% accuracy:** The SEN0244 is adequate for Phase 1 monitoring. The Atlas EZO-EC (Plan A) would provide lab-grade EC measurement if needed later.

---

## Sources

- [DFRobot SEN0244 Wiki — official wiring, specs, and sample code](https://wiki.dfrobot.com/Gravity__Analog_TDS_Sensor___Meter_For_Arduino_SKU__SEN0244)
- [DFRobot GravityTDS GitHub — ESP32 FreeRTOS example](https://github.com/DFRobot/GravityTDS)
- [Random Nerd Tutorials — ESP32 Pinout Reference (ADC1 vs ADC2)](https://randomnerdtutorials.com/esp32-pinout-reference-gpios/)
- [espboards.dev — HiLetGo ESP-WROOM-32 pinout](https://www.espboards.dev/esp32/hiletgo-esp-wroom-32/)
- [Espressif IDF docs — ADC2 / WiFi conflict](https://docs.espressif.com/projects/esp-idf/en/v4.2/esp32/api-reference/peripherals/adc.html)
- [Random Nerd Tutorials — VS Code + pioarduino for ESP32](https://randomnerdtutorials.com/vs-code-pioarduino-ide-esp32/)
- [MB102 Power Module datasheet](http://www.handsontec.com/dataspecs/mb102-ps.pdf)

