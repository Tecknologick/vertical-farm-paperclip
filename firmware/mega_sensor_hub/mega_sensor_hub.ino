/*
 * mega_sensor_hub.ino — Farming Robots Plan B Sensor Hub
 * Hardware: Arduino Mega 2560
 *
 * Reads:
 *   A0  — Atlas Scientific Surveyor Analog pH (0–3.07V → pH 0–14)
 *   A1  — DFRobot Gravity TDS SEN0244 (analog)
 *   A2  — Photovoltaic sensor 1 (raw ADC, light intensity proxy)
 *   A3  — Photovoltaic sensor 2 (raw ADC)
 *   D2  — DS18B20 water temperature (OneWire, 4.7kΩ pull-up to 5V)
 *
 * Outputs:
 *   Serial1 / TX1 (pin 18) — newline-delimited JSON to ESP32-S3
 *   Serial (USB)           — debug mirror
 *
 * JSON frame sent every SAMPLE_INTERVAL_MS:
 *   {"ph":6.21,"tds":452.3,"pv1":612,"pv2":608,"wt":22.50}
 *
 * Libraries (install via Arduino Library Manager):
 *   OneWire          — Paul Stoffregen
 *   DallasTemperature — Miles Burton
 *   ArduinoJson v6   — Benoit Blanchon
 *
 * Wiring notes:
 *   DS18B20 data pin → D2 with 4.7kΩ resistor to 5V
 *   Mega TX1 (pin 18) → ESP32-S3 UART RX (see esp32_mqtt_relay.ino)
 *   Mega RX1 (pin 19) → ESP32-S3 UART TX (reserved, not used yet)
 *
 * Calibration:
 *   pH: run 2-point calibration with pH 4 + pH 7 buffers; adjust
 *       PH_CAL_SLOPE and PH_CAL_OFFSET constants below.
 *   TDS: temperature compensation applied automatically from DS18B20.
 *       Single-point verification with a 500 ppm reference solution is
 *       recommended but not required for Phase 1.
 */

#include <OneWire.h>
#include <DallasTemperature.h>
#include <ArduinoJson.h>

// ── Pin assignments ────────────────────────────────────────────────────────
#define PIN_PH_ANALOG   A0
#define PIN_TDS_ANALOG  A1
#define PIN_PV1_ANALOG  A2
#define PIN_PV2_ANALOG  A3
#define PIN_ONEWIRE     2   // DS18B20 data; 4.7kΩ pull-up to 5V required

// ── Timing ─────────────────────────────────────────────────────────────────
#define SAMPLE_INTERVAL_MS  30000UL   // publish every 30 s

// ── pH calibration ─────────────────────────────────────────────────────────
// Atlas Surveyor output: 0V = pH 0, 3.07V = pH 14 (linear)
// With 5V ADC reference: voltage = adc * (5.0 / 1023.0)
//                        pH = voltage * (14.0 / 3.07)
// After 2-point calibration with pH 4 + 7 buffers, adjust these:
#define PH_CAL_SLOPE    (14.0f / 3.07f)   // pH per volt
#define PH_CAL_OFFSET   0.0f              // add measured error at midpoint

// ── TDS oversampling ───────────────────────────────────────────────────────
#define TDS_OVERSAMPLE  10   // average this many reads to reduce ADC noise

// ── OneWire / DS18B20 ──────────────────────────────────────────────────────
OneWire oneWire(PIN_ONEWIRE);
DallasTemperature ds18b20(&oneWire);

// ── State ──────────────────────────────────────────────────────────────────
unsigned long lastSample = 0;


// ── Sensor read functions ──────────────────────────────────────────────────

float readPH() {
  int raw = analogRead(PIN_PH_ANALOG);
  float voltage = raw * (5.0f / 1023.0f);
  return (voltage * PH_CAL_SLOPE) + PH_CAL_OFFSET;
}

// DFRobot SEN0244 formula (from official wiki).
// waterTempC: water temperature for compensation; pass 25.0 if unknown.
float readTDS(float waterTempC) {
  long sum = 0;
  for (int i = 0; i < TDS_OVERSAMPLE; i++) {
    sum += analogRead(PIN_TDS_ANALOG);
    delay(10);
  }
  float rawAvg = (float)sum / TDS_OVERSAMPLE;

  // ADC → voltage (5V reference, 1024 per DFRobot convention)
  float voltage = rawAvg * (5.0f / 1024.0f);

  // Temperature compensation (DFRobot recommended)
  float compensationCoeff = 1.0f + 0.02f * (waterTempC - 25.0f);
  float compVoltage = voltage / compensationCoeff;

  // DFRobot cubic regression → TDS ppm
  float tds = (133.42f * compVoltage * compVoltage * compVoltage
             - 255.86f * compVoltage * compVoltage
             + 857.39f * compVoltage) * 0.5f;
  return max(tds, 0.0f);
}

int readPV(uint8_t pin) {
  // Raw ADC 0–1023. Phase 1 uses this for light on/off detection only.
  // A reading above ~100 indicates light is present.
  return analogRead(pin);
}

// Returns DEVICE_DISCONNECTED_C (-127.0) if probe is absent.
float readWaterTemp() {
  ds18b20.requestTemperatures();
  return ds18b20.getTempCByIndex(0);
}


// ── Setup / loop ───────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  Serial1.begin(9600);    // TX1 (pin 18) to ESP32-S3

  ds18b20.begin();
  ds18b20.setResolution(12);  // 0.0625°C resolution; 750 ms conversion

  Serial.println(F("Mega sensor hub — ready"));
}

void loop() {
  unsigned long now = millis();
  if (now - lastSample < SAMPLE_INTERVAL_MS) return;
  lastSample = now;

  float waterTemp = readWaterTemp();
  float ph        = readPH();
  float tds       = readTDS(waterTemp > -100.0f ? waterTemp : 25.0f);
  int   pv1       = readPV(PIN_PV1_ANALOG);
  int   pv2       = readPV(PIN_PV2_ANALOG);

  StaticJsonDocument<128> doc;
  doc["ph"]  = serialized(String(ph, 2));
  doc["tds"] = serialized(String(tds, 1));
  doc["pv1"] = pv1;
  doc["pv2"] = pv2;

  // -127 sentinel means probe disconnected; omit field rather than send garbage
  if (waterTemp > -100.0f) {
    doc["wt"] = serialized(String(waterTemp, 2));
  }

  serializeJson(doc, Serial1);
  Serial1.print('\n');

  serializeJson(doc, Serial);   // debug
  Serial.print('\n');
}
