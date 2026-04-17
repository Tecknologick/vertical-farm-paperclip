# Farming Robots — Backend Data Pipeline Setup

**Date:** 2026-04-17  
**Author:** Software Engineering Agent  
**Goal:** Farm Infrastructure Live — FARA-12

---

## 1. What this sets up

| Component | Role |
| --- | --- |
| **Mosquitto 2.x** | Local MQTT broker; receives telemetry from all IoT nodes |
| **InfluxDB 2.7** | Time-series database; stores sensor readings and node status |
| **Ingest service** | Python process; bridges MQTT → InfluxDB |

All three run as Docker containers on the farm server (Raspberry Pi or small VPS). Total idle RAM: ~400 MB.

---

## 2. Prerequisites

- Docker 24+ and Docker Compose v2 installed on the farm server
- At least 2 GB RAM and 20 GB free disk
- Ubuntu 22.04 LTS recommended (RPi or VPS)

```bash
# Install Docker on Ubuntu
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # log out and back in after this
```

---

## 3. First-time setup

### 3.1 Clone / copy files

Place the `backend/` directory from this repo onto the farm server. All paths below are relative to `backend/`.

```bash
scp -r backend/ farmserver:/opt/farming-robots/backend
ssh farmserver
cd /opt/farming-robots/backend
```

### 3.2 Create the `.env` file

```bash
cp .env.example .env
nano .env   # fill in real passwords
```

Required values:
- `MQTT_PASS` — password for the `broker` MQTT user (used by ingest service)
- `INFLUX_TOKEN` — InfluxDB API token (see step 3.3)
- `INFLUX_ADMIN_PASS` — InfluxDB admin UI password

### 3.3 Create MQTT password file

The password file must exist before Mosquitto starts:

```bash
# Start a temporary mosquitto container to generate the passwd file
docker run --rm -v mosquitto-passwd:/etc/mosquitto/passwd eclipse-mosquitto:2.0 \
  mosquitto_passwd -b /etc/mosquitto/passwd broker <your-mqtt-pass>

# Add additional users (sensor nodes, gateway, dashboard)
docker run --rm -v mosquitto-passwd:/etc/mosquitto/passwd eclipse-mosquitto:2.0 \
  mosquitto_passwd -b /etc/mosquitto/passwd gateway <gateway-pass>

docker run --rm -v mosquitto-passwd:/etc/mosquitto/passwd eclipse-mosquitto:2.0 \
  mosquitto_passwd -b /etc/mosquitto/passwd dashboard <dashboard-pass>

# Add one entry per sensor/actuator node
docker run --rm -v mosquitto-passwd:/etc/mosquitto/passwd eclipse-mosquitto:2.0 \
  mosquitto_passwd -b /etc/mosquitto/passwd sensor-node-01 <node-pass>
```

### 3.4 Set InfluxDB token

On first boot, InfluxDB auto-creates the org, bucket, and admin token from the environment variables in `docker-compose.yml`. Set `INFLUX_TOKEN` in `.env` to any secure random string (32+ chars):

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
# Copy output into INFLUX_TOKEN in .env
```

### 3.5 Start the stack

```bash
docker compose --env-file .env up -d
docker compose logs -f   # watch startup; Ctrl-C when ready
```

Expected output:
- Mosquitto: `mosquitto version 2.x.x starting`
- InfluxDB: `influxd service started`
- Ingest: `Connected to MQTT broker 127.0.0.1:1883`

---

## 4. MQTT Topic Schema

Defined in full in `docs/iot-architecture-v1.md §5`. Summary:

| Topic | Direction | QoS | Retained |
| --- | --- | --- | --- |
| `farm/sensor/{nodeId}/data` | Node → Broker → Ingest | 1 | yes |
| `farm/sensor/{nodeId}/status` | Node → Broker | 1 | yes |
| `farm/actuator/{nodeId}/cmd` | Dashboard → Broker → Node | 1 | no |
| `farm/actuator/{nodeId}/ack` | Node → Broker | 1 | no |
| `farm/actuator/{nodeId}/state` | Node → Broker | 1 | yes |
| `farm/gateway/status` | Gateway → Broker | 1 | yes |
| `farm/alert/{nodeId}/{alertType}` | Ingest → Broker | 2 | no |

**Node ID convention:** `sensor-node-01`, `actuator-node-01` — kebab-case, set at flash time in node `config.json`.

### Sensor reading payload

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

Fields are optional — a node that only has pH and EC sensors can omit the rest.

---

## 5. InfluxDB Schema

**Measurement:** `sensor_reading`  
**Tags:** `node` (string, e.g. `sensor-node-01`)  
**Fields:** `ph`, `ec`, `water_temp_c`, `air_temp_c`, `humidity_pct`, `co2_ppm`, `par_umol`  
**Precision:** seconds

**Measurement:** `node_status`  
**Tags:** `node`  
**Fields:** `state` (string: `"online"` | `"offline"`)

Access the InfluxDB UI at `http://<farm-server-ip>:8086` (local network only). Default org: `farming-robots`, bucket: `farm`.

### Example Flux query — last hour of pH readings

```flux
from(bucket: "farm")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "sensor_reading" and r._field == "ph")
  |> filter(fn: (r) => r.node == "sensor-node-01")
```

---

## 6. Verifying the pipeline

### 6.1 Publish a test reading

```bash
# Install mosquitto-clients on farm server
sudo apt install -y mosquitto-clients

# Publish a synthetic reading (replace password)
mosquitto_pub -h 127.0.0.1 -u broker -P <mqtt-pass> \
  -t farm/sensor/sensor-node-01/data -q 1 \
  -m '{"node":"sensor-node-01","ts":1744840000,"ph":6.2,"ec":1450,"water_temp_c":22.3}'
```

### 6.2 Check ingest logs

```bash
docker compose logs ingest | tail -20
# Expected: Stored reading from sensor-node-01 (ts=1744840000)
```

### 6.3 Query InfluxDB

```bash
# Using the CLI inside the container
docker exec -it backend-influxdb-1 influx query \
  --org farming-robots \
  --token <your-token> \
  'from(bucket:"farm") |> range(start:-1h) |> filter(fn:(r) => r._measurement == "sensor_reading")'
```

---

## 7. Firewall rules (ufw)

```bash
# Allow MQTT only from LAN subnet (adjust to your subnet)
sudo ufw allow from 192.168.1.0/24 to any port 1883
# Block external access to InfluxDB — served behind nginx/VPN in production
sudo ufw deny 8086
sudo ufw enable
```

---

## 8. Adding new nodes

1. Add a password entry for the new node (step 3.3).
2. Add ACL entries in `mosquitto/acl` matching the new node ID.
3. Restart Mosquitto: `docker compose restart mosquitto`
4. Flash `config.json` to the new ESP32 with the correct `node_id`, `mqtt_user`, and `mqtt_pass`.

No ingest service changes needed — it subscribes to `farm/sensor/+/data` (wildcard).

---

## 9. Cloud bridge (future)

When a VPS is provisioned, uncomment the bridge block in `mosquitto/mosquitto.conf` and add `MQTT_BRIDGE_USER` / `MQTT_BRIDGE_PASS` to `.env`. The bridge replicates all `farm/#` topics to the cloud broker automatically, with reconnect handling built into Mosquitto.

---

## 10. Troubleshooting

| Symptom | Check |
| --- | --- |
| Ingest can't connect to MQTT | `MQTT_USER` / `MQTT_PASS` in `.env`; ACL entry for `broker` user |
| InfluxDB write errors | `INFLUX_TOKEN` matches token in InfluxDB; bucket `farm` exists |
| Node offline after publish | Check `farm/sensor/{nodeId}/status` topic for retained message |
| No data in InfluxDB UI | Confirm time range in UI; check `docker compose logs ingest` |
| Mosquitto rejects connection | Check `mosquitto/passwd` volume; re-run step 3.3 |

---

*Document version 1.0. Update when cloud bridge is activated or new sensor types are added.*
