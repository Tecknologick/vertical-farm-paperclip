# Sensor Alert Thresholds — Farming Robots

**Date:** 2026-04-17
**Author:** Climate & Telemetry Agent
**Source issue:** [FARA-10](/FARA/issues/FARA-10)
**Implemented by:** [FARA-19](/FARA/issues/FARA-19)

---

## Overview

Thresholds cover eight monitored variables. Each variable has WARN and CRITICAL
bands for both the low and high directions. The alerting service uses 2% hysteresis
when clearing an alert back to normal (e.g. humidity WARN fires at >88%, clears at
<86.24%) to prevent flapping.

Sensor health thresholds apply globally to every node regardless of variable:

| Silence duration | Level    |
|-----------------|----------|
| > 5 min          | WARN     |
| > 20 min         | CRITICAL |

---

## Threshold Table

### Air Temperature (`air_temp_c`, °C)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 15  | < 10     |
| High      | > 26  | > 32     |

**Response (WARN):** Adjust HVAC set-point; notify Climate & Telemetry Agent.
**Response (CRITICAL):** Activate emergency heating/cooling; email + Telegram to Operator; Paperclip escalation.

---

### Water Temperature (`water_temp_c`, °C)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 15  | < 10     |
| High      | > 24  | > 28     |

**Response (WARN):** Check reservoir chiller/heater; notify Climate & Telemetry Agent.
**Response (CRITICAL):** Emergency actuator command; immediate Operator escalation.

---

### Relative Humidity (`humidity_pct`, %)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 45  | < 35     |
| High      | > 88  | > 95     |

Hysteresis example: WARN high fires at >88%, clears at <86.24% (88 × 0.98).

**Response (WARN):** Adjust fogger/ventilation duty cycle.
**Response (CRITICAL):** Maximum ventilation; Operator escalation.

---

### CO₂ (`co2_ppm`, ppm)

| Direction | WARN   | CRITICAL |
|-----------|--------|----------|
| Low       | < 400  | < 250    |
| High      | > 1500 | > 2000   |

**Response (WARN):** Check CO₂ enrichment system; reduce recirculation.
**Response (CRITICAL):** Emergency ventilation; Operator escalation (high CO₂ is an occupational hazard).

---

### pH (`ph`, dimensionless)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 5.5 | < 5.0    |
| High      | > 6.8 | > 7.2    |

**Response (WARN):** Queue pH adjustment dose on next nutrient cycle.
**Response (CRITICAL):** Immediate dose; suspend fertigation until corrected; Operator escalation.

---

### Electrical Conductivity (`ec`, mS/cm)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 0.6 | < 0.3    |
| High      | > 2.8 | > 3.5    |

**Response (WARN):** Adjust nutrient concentrate ratio.
**Response (CRITICAL):** Flush and redose; Operator escalation.

---

### PAR (`par_umol`, µmol/m²/s)

| Direction | WARN   | CRITICAL |
|-----------|--------|----------|
| Low       | < 100  | < 50     |
| High      | > 600  | > 800    |

**Response (WARN):** Check LED driver output; inspect for shading.
**Response (CRITICAL):** Emergency LED adjustment; Operator escalation.

---

### Reservoir Level (`reservoir_pct`, %)

| Direction | WARN  | CRITICAL |
|-----------|-------|----------|
| Low       | < 25  | < 10     |
| High      | > 95  | —        |

No CRITICAL high threshold (overflow overflow handled by physical float valve).

**Response (WARN low):** Top-up reservoir; check inlet valve.
**Response (CRITICAL low):** Suspend circulation pumps; Operator escalation.
**Response (WARN high):** Check inlet valve for runaway fill.

---

## Spike Detection

Cross-validate a reading against neighbours before triggering actuators when:

- **Air or water temperature:** rate of change > 8 °C/min compared to the
  previous reading from the same node (normalized to 60 s intervals).

Readings that exceed the spike rate are tagged `[SPIKE]` in logs. Notification
is still sent to the Operator, but actuator commands are suppressed pending
cross-validation with adjacent nodes.

---

## Zambia Grid Noise

When a grid voltage sag is detected (via `farm/power/grid/status` MQTT topic,
`state: "noisy"`):

1. Tag all concurrent sensor readings `[NOISY]` in logs.
2. Hold any pending escalation for **2 minutes**.
3. Re-evaluate after the hold period. If the condition persists, escalate normally.

This prevents false-positive CRITICAL alerts caused by sensor noise during
brownout events, which are common in Zambia.

---

## Alerting Behaviour Summary

| Rule | Detail |
|------|--------|
| WARN deduplication | Max one WARN notification per 15-minute window per (node, field, direction); resets if threshold is cleared and re-crossed |
| Hysteresis | 2% — alert clears only after value moves 2% back beyond the WARN threshold into normal range |
| CRITICAL escalation | Email + Telegram to Operator (`mikeaxle2006@gmail.com`); MQTT publish to `farm/alert/{node}/critical`; Paperclip task comment to Field Operations Agent |
| MQTT alert topic | `farm/alert/{node}/warn` and `farm/alert/{node}/critical` |
| Sensor health WARN | No reading for > 5 min |
| Sensor health CRITICAL | No reading for > 20 min |
| Daily summary | 00:00 UTC — 24h min/max/mean per variable, WARN/CRITICAL counts, list of silent nodes |

---

*Document version 1.0. Update thresholds only after consulting Climate & Telemetry Agent and validating against at least one full crop cycle of data.*
