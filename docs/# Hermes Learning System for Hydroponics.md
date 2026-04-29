# Hermes Learning System for Hydroponics (Zambia Deployment)

## Purpose

This document defines a **learning schema and feedback system** for integrating a self-improving intelligence layer (Hermes) into the Farming Robots hydroponics platform.

The goal is to enable:

- Continuous improvement of crop performance
- Adaptation to **local Zambian constraints** (power instability, water variability, input scarcity)
- Retention of operational knowledge (what works, what fails, and why)

---

## Core Principle

Every learning unit must answer:

> **Under THESE conditions, THIS action led to THIS result.**

This creates a closed-loop intelligence system:

```
Conditions → Action → Outcome → Insight → Next Action
```

---

## Hydroponics Domain Context (Ground Truth)

To anchor learning in reality, Hermes must operate within known biological constraints:

- Optimal pH range for most hydroponic crops: **5.5–6.5** ([Gardyn][1])
- Lettuce (primary crop):
  - pH: **5.5–6.0**
  - EC: **0.8–1.2 mS/cm** ([Urban Harvest Lab][2])

- High EC → nutrient burn / osmotic stress
- Incorrect pH → nutrient lockout (nutrients present but unusable) ([Gardyn][1])

⚠️ Hermes must treat these as **soft constraints**, not fixed rules.

---

## 1. Core Learning Object (Atomic Unit)

```json
{
  "timestamp": "ISO8601",
  "crop": "lettuce",
  "system_type": "NFT",
  "growth_stage": "seedling | vegetative | harvest",

  "conditions": {
    "ph": 6.2,
    "ec": 1.5,
    "water_temp": 25.0,
    "air_temp": 30.5,
    "humidity": 45,
    "light_hours": 12,

    "power_stability": "stable | unstable | outage",
    "water_source": "municipal | borehole",
    "reservoir_age_days": 5,
    "flow_rate": "normal | low | high",

    "data_quality": "high | medium | low"
  },

  "action": {
    "type": "nutrient_adjustment | ph_adjustment | irrigation_change",
    "details": {
      "ec_target": 1.8,
      "ph_down_ml": 10,
      "pump_duration_sec": 60
    }
  },

  "outcome": {
    "time_horizon_hours": 48,
    "ph_result": 5.9,
    "ec_result": 1.6,
    "plant_response": "healthy | stressed | improved",
    "issues": ["tip_burn", "slow_growth"],
    "yield_delta_percent": 5
  },

  "evaluation": {
    "health_score": 0.0,
    "yield_score": 0.0,
    "confidence": 0.0
  },

  "tags": ["high_temp", "dry_season"]
}
```

---

## 2. Learning Loop

Hermes operates on a continuous cycle:

```
Observe → Compare → Act → Evaluate → Store → Generalize
```

### Observe

- Pull sensor data (InfluxDB)
- Pull task outcomes (Paperclip reports)

### Compare

- Detect anomalies
- Match against historical patterns

### Act (Indirect)

- Generate recommendations (NOT direct control)

### Evaluate

- Measure impact over defined time horizon

### Store

- Save structured learning object

### Generalize

- Extract reusable patterns

---

## 3. Key Variable Groups

### A. Chemistry

- pH
- EC
- Water temperature
- Dissolved oxygen (optional)

### B. Environment

- Air temperature
- Humidity
- Light (hours or intensity)

### C. System State

- Reservoir age
- Flow rate
- Pump uptime
- Power stability ⚠️ (critical for Zambia)

### D. Crop Context

- Crop type
- Growth stage
- Variety (optional)

### E. Outcomes

- Growth rate
- Leaf quality
- Disease presence
- Yield
- Time to harvest

---

## 4. Outcome Scoring System

Standardize evaluation:

```json
{
  "health_score": 0.0 - 1.0,
  "yield_score": 0.0 - 1.0,
  "stress_flags": ["tip_burn", "chlorosis"]
}
```

This enables:

- Comparisons across time
- Pattern recognition
- Confidence building

---

## 5. Pattern Extraction Layer

Hermes should periodically generate:

### A. Rules

```
IF air_temp > 30°C AND humidity < 50%
THEN increase EC by 0.2–0.4
```

---

### B. Anti-patterns

```
IF reservoir_age > 7 days
THEN high risk of pH instability
```

---

### C. Zambia-Specific Intelligence

```
IF power_outage > 2 hours
THEN reduce EC to prevent root stress
```

---

## 6. Time Horizons (Critical)

| Action Type    | Evaluation Window |
| -------------- | ----------------- |
| pH adjustment  | 6–24 hours        |
| EC / nutrients | 24–72 hours       |
| Growth impact  | 3–7 days          |
| Yield          | 14–30 days        |

---

## 7. Noise & Data Reliability

Real-world constraints must be modeled:

```json
{
  "data_quality": "low",
  "notes": "sensor drift during outage"
}
```

Sources of noise:

- Power instability
- Sensor calibration drift
- Manual interventions

---

## 8. Confidence System

Start low and increase over time:

- New pattern: 0.3–0.5
- Repeated success: 0.6–0.8
- Stable rule: 0.8–0.95

---

## 9. Integration with Paperclip

Hermes does NOT execute actions.

It feeds the system via:

### A. Task Creation

```json
{
  "title": "Hermes Insight: Adjust EC for heat conditions",
  "description": "Pattern detected across 4 cycles...",
  "assigned_to": "CEO",
  "priority": "high"
}
```

---

### B. Knowledge Updates

- Suggest updates to:
  - `nutrient-baselines.md`
  - `sensor-thresholds.md`

---

### C. Alerts

- Predictive warnings:
  - “Yield drop likely in 72 hours”

---

## 10. System Architecture

```
Sensors (ESP32) → MQTT → InfluxDB
                         ↓
                   Paperclip Agents
                         ↓
                      Hermes
                         ↓
        Insights / Patterns / Recommendations
                         ↓
                Paperclip API (Issues)
                         ↓
                      CEO Agent
                         ↓
                   Task Execution
```

---

## 11. Design Constraints

### Do NOT:

- Allow Hermes to control actuators directly
- Bypass Paperclip task system
- Replace existing agent hierarchy

### Do:

- Use Hermes as a **learning + intelligence layer**
- Keep Paperclip as the **execution layer**

---

## 12. Strategic Advantage

Over time, this system becomes:

- A **localized agronomy engine**
- A **failure memory system**
- A **Zambia-specific optimization layer**

Not generic advice, but:

> “What works in THIS system, under THESE exact conditions.”

---

## Next Steps (Implementation)

1. Create storage (Postgres / SQLite / vector DB)
2. Build ingestion pipeline (InfluxDB → Hermes)
3. Implement evaluation jobs (time-based)
4. Connect Hermes → Paperclip API
5. Begin collecting first learning cycles

---

## Final Note

The value of this system compounds over time.

The first 30 days = data
The next 90 days = patterns
After 6–12 months = **competitive advantage**
