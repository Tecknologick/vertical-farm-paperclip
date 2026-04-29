/*
 * esp32_mqtt_relay.ino — Farming Robots Plan B MQTT Relay
 * Hardware: Heltec WiFi Kit 32 V3 (ESP32-S3, 240 MHz, 8 MB flash)
 *
 * Reads:
 *   UART1 (GPIO4 RX / GPIO5 TX) — newline-delimited JSON from Mega 2560
 *   GPIO6                        — DHT22 air temperature + humidity
 *
 * Publishes (MQTT, QoS 1, retained):
 *   farm/sensor/{nodeId}/data    — aggregated JSON reading
 *   farm/sensor/{nodeId}/status  — "online" / LWT "offline"
 *
 * Local buffer (LittleFS):
 *   /buffer/readings.jsonl — append on MQTT failure, replay on reconnect
 *
 * Config loaded at boot from LittleFS /config.json — see config.example.json.
 * NEVER compile credentials into firmware.
 *
 * Wiring:
 *   Mega TX1 (pin 18)  →  ESP32-S3 GPIO4  (UART1 RX)
 *   Mega RX1 (pin 19)  →  ESP32-S3 GPIO5  (UART1 TX, reserved)
 *   DHT22 data         →  GPIO6 with 10kΩ pull-up to 3.3V
 *   DHT22 VCC          →  3.3V
 *   DHT22 GND          →  GND
 *
 * Libraries (install via Arduino Library Manager):
 *   PubSubClient       — Nick O'Leary      (MQTT)
 *   ArduinoJson v6     — Benoit Blanchon
 *   DHT sensor library — Adafruit
 *
 * Board manager: "Heltec ESP32 Series Dev-boards" or ESP32 Arduino core 2.x
 * Board target: "WiFi Kit 32(V3)"
 *
 * Flash /config.json via serial BEFORE first boot. See config.example.json.
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <LittleFS.h>
#include <time.h>

// ── Hardware pins ──────────────────────────────────────────────────────────
#define MEGA_UART_NUM   1
#define MEGA_RX_PIN     4    // GPIO4  ← Mega TX1 (pin 18)
#define MEGA_TX_PIN     5    // GPIO5  → Mega RX1 (pin 19, reserved)
#define MEGA_BAUD       9600

#define DHT_PIN         17   // GPIO6 is reserved (SPI flash); use GPIO17
#define DHT_TYPE        DHT22

// ── Buffer limits ──────────────────────────────────────────────────────────
#define BUFFER_FILE     "/buffer/readings.jsonl"
#define BUFFER_MAX_B    524288   // 512 KB ≈ 17 000 readings at 30 s interval

// ── Globals ────────────────────────────────────────────────────────────────
HardwareSerial MegaSerial(MEGA_UART_NUM);
DHT dht(DHT_PIN, DHT_TYPE);

struct Config {
  char wifi_ssid[33];
  char wifi_pass[65];
  char mqtt_host[65];
  uint16_t mqtt_port;
  char mqtt_user[33];
  char mqtt_pass[65];
  char node_id[33];
  uint32_t sample_interval_s;
} cfg;

WiFiClient    wifiClient;
PubSubClient  mqtt(wifiClient);

char topicData[80];    // farm/sensor/{nodeId}/data
char topicStatus[80];  // farm/sensor/{nodeId}/status

// Mega UART receive state (non-blocking line accumulator)
char  megaBuf[256];
int   megaBufLen      = 0;
bool  megaFrameReady  = false;
StaticJsonDocument<128> megaDoc;

unsigned long lastSample    = 0;
unsigned long lastWifiRetry = 0;
unsigned long lastMqttRetry = 0;


// ── Config ─────────────────────────────────────────────────────────────────

bool loadConfig() {
  if (!LittleFS.begin(true)) {
    Serial.println(F("LittleFS mount failed"));
    return false;
  }
  File f = LittleFS.open("/config.json", "r");
  if (!f) {
    Serial.println(F("config.json not found — flash it first"));
    return false;
  }
  StaticJsonDocument<512> doc;
  DeserializationError err = deserializeJson(doc, f);
  f.close();
  if (err) {
    Serial.print(F("config.json parse error: "));
    Serial.println(err.c_str());
    return false;
  }
  strlcpy(cfg.wifi_ssid,        doc["wifi_ssid"]          | "FarmNet",      sizeof(cfg.wifi_ssid));
  strlcpy(cfg.wifi_pass,        doc["wifi_pass"]          | "",             sizeof(cfg.wifi_pass));
  strlcpy(cfg.mqtt_host,        doc["mqtt_host"]          | "192.168.1.10", sizeof(cfg.mqtt_host));
  cfg.mqtt_port              =  doc["mqtt_port"]          | 1883;
  strlcpy(cfg.mqtt_user,        doc["mqtt_user"]          | "",             sizeof(cfg.mqtt_user));
  strlcpy(cfg.mqtt_pass,        doc["mqtt_pass"]          | "",             sizeof(cfg.mqtt_pass));
  strlcpy(cfg.node_id,          doc["node_id"]            | "mega-hub-01",  sizeof(cfg.node_id));
  cfg.sample_interval_s      =  doc["sample_interval_s"]  | 30;
  return true;
}


// ── WiFi ───────────────────────────────────────────────────────────────────

void wifiConnect() {
  if (WiFi.status() == WL_CONNECTED) return;
  unsigned long now = millis();
  if (now - lastWifiRetry < 30000UL) return;
  lastWifiRetry = now;

  Serial.printf("WiFi: connecting to %s...\n", cfg.wifi_ssid);
  WiFi.mode(WIFI_STA);
  WiFi.begin(cfg.wifi_ssid, cfg.wifi_pass);

  uint8_t tries = 0;
  while (WiFi.status() != WL_CONNECTED && tries++ < 20) {
    delay(500);
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("WiFi: connected, IP=%s\n", WiFi.localIP().toString().c_str());
    // Zambia is UTC+2 (CAT). NTP for accurate timestamps.
    configTime(2 * 3600, 0, "pool.ntp.org", "time.cloudflare.com");
  } else {
    Serial.println(F("WiFi: failed, will retry in 30 s"));
  }
}


// ── MQTT ───────────────────────────────────────────────────────────────────

bool mqttConnect() {
  if (mqtt.connected()) return true;
  if (WiFi.status() != WL_CONNECTED) return false;

  unsigned long now = millis();
  if (now - lastMqttRetry < 10000UL) return false;
  lastMqttRetry = now;

  Serial.printf("MQTT: connecting to %s:%d as %s...\n",
                cfg.mqtt_host, cfg.mqtt_port, cfg.node_id);

  // LWT publishes "offline" if we drop unexpectedly
  bool ok = mqtt.connect(cfg.node_id,
                         cfg.mqtt_user, cfg.mqtt_pass,
                         topicStatus, 1, true, "offline");
  if (ok) {
    mqtt.publish(topicStatus, "online", true);
    Serial.println(F("MQTT: connected"));
  } else {
    Serial.printf("MQTT: failed rc=%d, retry in 10 s\n", mqtt.state());
  }
  return ok;
}


// ── Local buffer ───────────────────────────────────────────────────────────

void bufferAppend(const char* payload) {
  // Evict oldest entry if at capacity (simple: truncate whole file if >BUFFER_MAX_B)
  // A proper FIFO would walk from the start; this is adequate for Phase 1.
  if (LittleFS.exists(BUFFER_FILE)) {
    File fcheck = LittleFS.open(BUFFER_FILE, "r");
    size_t sz = fcheck ? fcheck.size() : 0;
    if (fcheck) fcheck.close();
    if (sz >= BUFFER_MAX_B) {
      LittleFS.remove(BUFFER_FILE);
      Serial.println(F("Buffer full — oldest data evicted"));
    }
  }

  LittleFS.mkdir("/buffer");
  File f = LittleFS.open(BUFFER_FILE, "a");
  if (f) {
    f.println(payload);
    f.close();
  }
}

void bufferFlush() {
  if (!LittleFS.exists(BUFFER_FILE)) return;
  File f = LittleFS.open(BUFFER_FILE, "r");
  if (!f) return;

  int flushed = 0, failed = 0;
  while (f.available()) {
    String line = f.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) continue;
    if (mqtt.publish(topicData, line.c_str(), true)) {
      flushed++;
    } else {
      failed++;
      break;   // stop on first failure; try again next cycle
    }
  }
  f.close();

  if (failed == 0) {
    LittleFS.remove(BUFFER_FILE);
    if (flushed > 0) Serial.printf("Buffer: flushed %d readings\n", flushed);
  }
}


// ── Mega UART (non-blocking) ────────────────────────────────────────────────

// Accumulate bytes from MegaSerial until '\n', then parse JSON.
void pollMega() {
  while (MegaSerial.available()) {
    char c = (char)MegaSerial.read();
    if (c == '\n') {
      megaBuf[megaBufLen] = '\0';
      megaBufLen = 0;
      megaDoc.clear();
      DeserializationError err = deserializeJson(megaDoc, megaBuf);
      if (!err) {
        megaFrameReady = true;
      } else {
        Serial.print(F("Mega JSON parse error: "));
        Serial.println(err.c_str());
      }
    } else if (megaBufLen < (int)sizeof(megaBuf) - 1) {
      megaBuf[megaBufLen++] = c;
    }
    // silently drop bytes if line is unexpectedly long
  }
}


// ── Timestamp ──────────────────────────────────────────────────────────────

long getTimestamp() {
  time_t now;
  time(&now);
  // If NTP hasn't synced yet (epoch < 2020), use millis-based counter.
  // This won't be wall-clock accurate but preserves relative ordering
  // so the backend can order buffered replays correctly.
  if (now < 1577836800L) {
    return (long)(millis() / 1000UL);
  }
  return (long)now;
}


// ── Setup / loop ───────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  MegaSerial.begin(MEGA_BAUD, SERIAL_8N1, MEGA_RX_PIN, MEGA_TX_PIN);
  dht.begin();

  if (!loadConfig()) {
    Serial.println(F("FATAL: could not load config — halting"));
    while (true) delay(1000);
  }

  snprintf(topicData,   sizeof(topicData),   "farm/sensor/%s/data",   cfg.node_id);
  snprintf(topicStatus, sizeof(topicStatus), "farm/sensor/%s/status", cfg.node_id);

  mqtt.setServer(cfg.mqtt_host, cfg.mqtt_port);
  mqtt.setKeepAlive(60);
  mqtt.setBufferSize(512);

  wifiConnect();
  mqttConnect();

  Serial.printf("Plan B relay ready — node=%s, interval=%lus\n",
                cfg.node_id, cfg.sample_interval_s);
}

void loop() {
  wifiConnect();
  if (!mqtt.connected()) mqttConnect();
  mqtt.loop();

  pollMega();

  unsigned long now = millis();
  if (now - lastSample < cfg.sample_interval_s * 1000UL) return;
  lastSample = now;

  if (!megaFrameReady) {
    Serial.println(F("WARN: no Mega frame received yet — skipping publish"));
    return;
  }

  // ── Read DHT22 ────────────────────────────────────────────────────────
  float airTemp  = dht.readTemperature();
  float humidity = dht.readHumidity();

  // ── Build outbound payload ────────────────────────────────────────────
  StaticJsonDocument<256> out;
  out["node"] = cfg.node_id;
  out["ts"]   = getTimestamp();

  // Fields from Mega (only include if present in frame)
  if (megaDoc.containsKey("ph"))  out["ph"]          = megaDoc["ph"];
  if (megaDoc.containsKey("tds")) out["tds"]         = megaDoc["tds"];
  if (megaDoc.containsKey("pv1")) out["pv1_raw"]     = megaDoc["pv1"];
  if (megaDoc.containsKey("pv2")) out["pv2_raw"]     = megaDoc["pv2"];
  if (megaDoc.containsKey("wt"))  out["water_temp_c"]= megaDoc["wt"];

  // Fields from ESP32-S3
  if (!isnan(airTemp))  out["air_temp_c"]   = serialized(String(airTemp, 1));
  if (!isnan(humidity)) out["humidity_pct"] = serialized(String(humidity, 1));

  char payload[256];
  size_t len = serializeJson(out, payload, sizeof(payload));
  if (len >= sizeof(payload)) {
    Serial.println(F("ERROR: payload truncated — increase buffer"));
    return;
  }

  // ── Publish or buffer ─────────────────────────────────────────────────
  if (mqtt.connected() && mqtt.publish(topicData, payload, true)) {
    bufferFlush();   // replay any backlog now that we're connected
  } else {
    bufferAppend(payload);
    Serial.println(F("MQTT unavailable — reading buffered"));
  }

  megaFrameReady = false;  // consumed; wait for next Mega frame
}
