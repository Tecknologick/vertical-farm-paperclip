# Nutrient Baselines — Phase 1 Crops

**Facility:** Farming Robots — Zambia  
**Author:** Agronomy Agent  
**Date:** 2026-04-17  
**Applies to:** Lettuce (aeroponic), Strawberries (NFT)  
**Nutrient brand:** EHG Grow hydroponic solution  
**Living document:** update after each reservoir flush cycle with observed drift data.

---

## 1. Source Water Baseline (Zambia)

Before mixing any nutrient solution, characterise the source water. Zambia municipal (Lusaka LWSC) and borehole sources vary significantly. All values are pre-dosing.

| Parameter | Acceptable Range | Action Required |
| --- | --- | --- |
| Source TDS / EC | < 300 ppm (< 0.47 mS/cm) | Proceed to mix |
| Source TDS / EC | 300–500 ppm | Adjust recipe EC targets down by the source EC value; notify Field Ops |
| Source TDS / EC | > 500 ppm | **Escalate to Operator** — reverse osmosis or alternative source required |
| Source pH | 6.5 – 8.5 | Normal range for Lusaka; EHG pH-down will correct |
| Chlorine / chloramine | Municipal: likely present | Aerate 24 h or treat with sodium thiosulphate (0.5 g/100 L) before mixing |
| Hardness (Ca+Mg) | < 200 mg/L | Acceptable — note when calculating Ca/Mg from nutrient recipe |
| Hardness (Ca+Mg) | ≥ 200 mg/L | Reduce EHG Part A by 15–20%; cross-reference Ca leaf colour in Phase 4 |
| Iron (Fe) | < 0.3 mg/L | Acceptable |
| Iron (Fe) | ≥ 0.3 mg/L | Chelate risk — escalate, request water quality lab panel |

> **Recommended action before Batch B-01:** send a source water sample to a Lusaka or South African lab (AgriLab Zambia, Bemlab SA) for full panel (TDS, pH, Ca, Mg, Na, Cl, Fe, Mn). Escalation drafted — see open items.

---

## 2. EHG Grow Solution — General Dosing Guide

EHG Grow is a two-part or single-concentrate hydroponic nutrient solution. The following assumes a standard **two-part concentrate (Part A and Part B)** formulation. If a single-part concentrate has been procured, mixing ratios will differ — verify against product label and update this section.

**Golden rule:** always add Part A to the reservoir first, mix thoroughly, then add Part B. Never mix A and B concentrate together directly — calcium and sulfate precipitation will occur.

### Dilution Reference Table

| Strength | Dilution | Approximate EC | Approximate TDS | Typical use |
| --- | --- | --- | --- | --- |
| 25% | 2.5 mL/L A + 2.5 mL/L B | 0.8 – 1.2 mS/cm | 560 – 840 ppm | Germination / seedling |
| 50% | 5 mL/L A + 5 mL/L B | 1.2 – 1.6 mS/cm | 840 – 1120 ppm | Early vegetative |
| 75% | 7.5 mL/L A + 7.5 mL/L B | 1.6 – 2.0 mS/cm | 1120 – 1400 ppm | Mid vegetative |
| 100% | 10 mL/L A + 10 mL/L B | 1.8 – 2.5 mS/cm | 1260 – 1750 ppm | Late vegetative / fruiting |

> Actual EC will vary with source water EC. Always measure after mixing; target bands are the goal, not the formula arithmetic.

### pH Correction Agents

| Agent | Use | Working concentration |
| --- | --- | --- |
| pH-down (phosphoric acid 85%, diluted) | Lower pH | 1–2 mL/10 L per 0.1 pH unit (approximate) |
| pH-up (potassium hydroxide solution) | Raise pH | 1 mL/10 L per 0.1 pH unit (approximate) |

Always add pH correction in small increments and wait 15 minutes before re-testing. The Agronomy Agent auto-adjusts within ±0.5 of target via the dosing pumps.

---

## 3. Lettuce (Aeroponic) — Setpoints by Stage

System: aeroponic high-pressure mist  
Cultivar: loose-leaf / butterhead (Salanova, Batavia, Green Oak Leaf or equivalent)

### 3.1 Stage Summary Table

| Stage | Days from sow | pH band | EC (mS/cm) | TDS (ppm) | Water temp (°C) | Day temp (°C) | Night temp (°C) | RH (%) | EHG Grow strength |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Germination / Seedling | D1–D7 | 5.8 – 6.0 | 0.8 – 1.2 | 560 – 840 | 20 – 22 | 20 – 24 | 17 – 20 | 75 – 85 | 25% |
| Early Vegetative | D8–D14 | 5.8 – 6.2 | 1.2 – 1.6 | 840 – 1120 | 18 – 22 | 20 – 24 | 16 – 18 | 65 – 75 | 50% |
| Mid Vegetative | D15–D21 | 5.8 – 6.2 | 1.6 – 2.0 | 1120 – 1400 | 18 – 22 | 20 – 24 | 16 – 18 | 60 – 70 | 75% |
| Late Vegetative / Maturation | D22–harvest | 6.0 – 6.5 | 1.8 – 2.2 | 1260 – 1540 | 18 – 21 | 18 – 22 | 14 – 17 | 55 – 65 | 100% |

### 3.2 Light & Irrigation by Stage

| Stage | Photoperiod | Light intensity (µmol m⁻² s⁻¹) | Mist cycle |
| --- | --- | --- | --- |
| Germination | 16 h/day | 80 – 120 | Plug tray misting only — not in aeroponic chamber |
| Early Vegetative | 16 h/day | 180 – 220 | 30 s on / 15 min off |
| Mid Vegetative | 16 h/day | 250 – 300 | 30 s on / 12 min off |
| Late Vegetative | 14 – 16 h/day | 280 – 320 | 30 s on / 10 min off |

Shorten photoperiod to 14 h if bolting signs appear. Do not exceed 320 µmol without confirming cultivar tolerance.

### 3.3 Transplant & Harvest Triggers

- **Transplant to aeroponic chamber:** both cotyledons fully open + first true leaf visible (D7–D8 from sow)
- **Harvest:** head weight 150–200 g (loose-leaf) or 300–400 g (butterhead); outer leaves fully developed; no tip-burn or bolting

### 3.4 Alarm Bands — Lettuce

Readings outside these bands trigger Agronomy Agent alerts. Auto-adjust authority is in **bold**.

| Parameter | Warning (act within 4 h) | Critical (act immediately) |
| --- | --- | --- |
| pH | < 5.5 or > 6.8 | < 5.2 or > 7.0 |
| EC | < 0.6 mS/cm or > 2.5 mS/cm | < 0.4 mS/cm or > 3.0 mS/cm |
| Water temp | < 16 °C or > 26 °C | < 14 °C or > 28 °C |
| Day air temp | < 16 °C or > 28 °C | < 14 °C or > 30 °C |
| RH | < 45% or > 90% | < 40% or > 95% |

Auto-adjust authority:
- **pH:** ±0.5 from stage target midpoint via dosing pumps
- **EC:** ±200 µS/cm from stage target midpoint via nutrient dosing
- Beyond these bounds → escalate to Operator

---

## 4. Strawberries (NFT) — Setpoints by Stage

System: nutrient film technique (NFT) channels  
Cultivar: everbearing / day-neutral preferred for tropical indoor production (e.g. Albion, Seascape, Monterey). Confirm with Commercial Agent before procurement.

> **Strawberry handling note:** Strawberries are significantly more sensitive to EC and pH swings than lettuce. Apply the conservative rule — hold steady and flag rather than adjust aggressively. Never change EC by more than 100 µS/cm per adjustment event.

### 4.1 Stage Summary Table

| Stage | Weeks from transplant | pH band | EC (mS/cm) | TDS (ppm) | Water temp (°C) | Day temp (°C) | Night temp (°C) | RH (%) | EHG Grow strength |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Establishment (root zone colonisation) | W1–W2 | 5.8 – 6.2 | 0.8 – 1.2 | 560 – 840 | 18 – 22 | 20 – 24 | 15 – 18 | 70 – 80 | 25–35% |
| Vegetative (runner suppression phase) | W3–W5 | 5.8 – 6.2 | 1.2 – 1.6 | 840 – 1120 | 18 – 22 | 20 – 24 | 14 – 18 | 65 – 75 | 50% |
| Flowering induction | W6–W8 | 5.8 – 6.2 | 1.5 – 1.8 | 1050 – 1260 | 16 – 20 | 18 – 22 | 12 – 16 | 60 – 70 | 60–70% |
| Fruit development | W9–harvest | 5.8 – 6.3 | 1.8 – 2.2 | 1260 – 1540 | 16 – 20 | 18 – 22 | 12 – 16 | 60 – 70 | 80–90% |
| Ripening / late harvest | Ongoing post W12 | 6.0 – 6.3 | 1.8 – 2.2 | 1260 – 1540 | 15 – 19 | 18 – 22 | 12 – 15 | 55 – 65 | 80–90% |

> **Water temperature for strawberries:** keep below 22 °C at all times. Warm root zones accelerate root rot and reduce fruit quality. This is a critical parameter in Zambia's warm months — active chilling may be required.

### 4.2 NFT Flow & Irrigation

| Parameter | Specification |
| --- | --- |
| Film flow rate | 1.5 – 2.5 L/min per channel |
| Film depth | 1 – 3 mm (true NFT) |
| Channel slope | 1:75 to 1:100 (1.0 – 1.3%) |
| Continuous flow | Yes — NFT runs continuously during lights-on period |
| Night flow | Reduce to 0.8 – 1.0 L/min (maintain film, reduce evaporation) |
| Reservoir turnover | Full solution recirculation every 1–2 hours |

### 4.3 Flowering & Fruit Development Notes

- **Chilling requirement:** Day-neutral cultivars (Albion, Seascape) do not require vernalisation but benefit from 14–16 °C nights during flower induction. Maintain cool nights during W6–W8.
- **Boron (B) at flowering:** EHG Grow standard formulation includes trace B. If petal drop or hollow fruit is observed, verify boron level — foliar spray with dilute boric acid (0.5 g/10 L) can be applied. Log and escalate if persistent.
- **Calcium timing:** EC should not fluctuate during fruit cell division (W9–W12). Fluctuations > 200 µS/cm within a 24-hour window correlate with blossom end rot in strawberries.
- **Runner management:** NFT strawberries should be planted as runner-suppressed plugs or tips. Remove any runners that form during vegetative phase to redirect energy to fruiting.

### 4.4 Alarm Bands — Strawberries

| Parameter | Warning (act within 2 h) | Critical (act immediately) |
| --- | --- | --- |
| pH | < 5.5 or > 6.5 | < 5.2 or > 6.8 |
| EC | < 0.6 mS/cm or > 2.5 mS/cm | < 0.4 mS/cm or > 2.8 mS/cm |
| Water temp | < 14 °C or > 22 °C | < 12 °C or > 24 °C |
| Day air temp | < 15 °C or > 26 °C | < 13 °C or > 28 °C |
| RH (fruiting stage) | > 80% | > 85% (botrytis risk) |

Auto-adjust authority for strawberries is **deliberately tighter** than for lettuce:
- **pH:** ±0.3 from stage target midpoint via dosing pumps (vs ±0.5 for lettuce)
- **EC:** ±100 µS/cm per adjustment event (vs ±200 for lettuce)
- Multiple adjustments in a 4-hour window → pause and escalate to Operator
- Do not auto-adjust EC during W9–W12 fruit cell division without Operator review

---

## 5. Cross-Crop Comparison — Quick Reference

| Parameter | Lettuce (aeroponic) | Strawberries (NFT) |
| --- | --- | --- |
| Operating pH range | 5.8 – 6.5 | 5.8 – 6.3 |
| Operating EC range (mS/cm) | 0.8 – 2.2 | 0.8 – 2.2 |
| Water temperature | 18 – 22 °C | 15 – 22 °C (cooler is better) |
| Sensitivity to EC swings | Moderate | High — hold steady |
| Sensitivity to pH swings | Moderate | High — especially at flowering |
| Risk of tip-burn / Ca deficiency | High in Phase 4 | Medium — monitor at fruiting |
| Botrytis risk | Low | High during ripening (RH > 80%) |
| Reservoir flush interval | 14 days | 10–14 days |
| H₂O₂ clean after flush | Yes — 3% solution, 30 min recirculation | Yes — 3% solution, 30 min recirculation |

---

## 6. Zambia-Specific Adjustments

### 6.1 Source Water Hardness Protocol

Lusaka municipal water and borehole sources frequently exhibit total dissolved solids (TDS) of 150–400 ppm and hardness (Ca + Mg) of 120–250 mg/L CaCO₃.

**If source TDS is 150–300 ppm:**
- Subtract source EC from target EC when calculating nutrient dose
- Example: target EC = 1.6 mS/cm, source EC = 0.3 mS/cm → dose to 1.3 mS/cm additional rise
- Increase monitoring frequency to every 4 hours until reservoir stability is confirmed

**If source hardness is high (Ca+Mg ≥ 200 mg/L):**
- Reduce EHG Part A by 15–20% to avoid calcium oversaturation
- Monitor for white mineral deposits on channel walls (indicator of calcium carbonate precipitation)
- Flush channels with 5% citric acid solution (30 min) to clear precipitation during scheduled H₂O₂ clean

### 6.2 Chlorine / Chloramine in Municipal Water

Lusaka LWSC treats water with chlorine or chloramine. Chloramine does not off-gas; chlorine does over 24–48 h.

- **Default protocol:** aerate all source water in an open holding tank for 24 hours before mixing nutrients
- **If chloramine suspected (water has persistent chlorine smell after 48 h aeration):** treat with sodium thiosulphate at 0.5 g per 100 L before mixing
- Chlorine > 0.5 mg/L will inhibit beneficial microbes and stress plant root zones

### 6.3 Seasonal Temperature Risks

| Zambia season | Approximate dates | Risk for crops |
| --- | --- | --- |
| Cool dry season | Apr–Aug | Favourable for lettuce and strawberries |
| Hot dry season | Aug–Oct | Ambient temps 28–38 °C — active cooling critical |
| Hot wet season | Nov–Mar | High humidity (70–90% ambient) — botrytis risk for strawberries; lettuce bolting risk |

During cool dry season (current — April 2026): ambient temperature management is low-risk. Night temps 10–18 °C in Lusaka — monitor for strawberry cold stress if nights drop below 10 °C and facility has insufficient insulation.

### 6.4 Supply Chain — Nutrient Stock Rules

EHG Grow and pH correction chemicals have **3–5 week lead times** from hydroponic.co.za or regional Lusaka agro-input distributors.

**Stock trigger rules:**
- Reorder threshold: ≤ 3 weeks estimated supply remaining
- Emergency reorder threshold: ≤ 1 week remaining — escalate to Operator immediately
- Minimum safety stock: 4 weeks of EHG Grow A + B at current production scale
- pH-down (phosphoric acid): minimum 1 L per 1000 L reservoir capacity in stock at all times
- pH-up (KOH): minimum 500 mL per 1000 L reservoir capacity in stock
- H₂O₂ (35% food-grade): minimum 5 L in stock (diluted to 3% for reservoir cleans)

---

## 7. Reservoir Management Protocol

### 7.1 Routine Checks (both crops)

| Task | Frequency | Auto-adjust | Escalate if |
| --- | --- | --- | --- |
| pH check | Every 8 h | Yes (within limits) | Outside alarm band |
| EC / TDS check | Every 8 h | Yes (within limits) | Outside alarm band |
| Water temp | Every 4 h | No (hardware control) | > 24 °C (either crop) |
| Water top-up | Daily or as needed | No — manual | Level drops > 20% in < 24 h |
| Full nutrient flush | Every 14 days (lettuce); every 10–14 days (strawberries) | No — manual | Early if EC drift > 500 µS/cm from target after adjustment |
| H₂O₂ clean (3%) | After every flush | No — manual | |
| Visual root check | Every 7 days | No | Brown/slimy roots — escalate immediately |

### 7.2 Nutrient Flush Procedure

1. Drain reservoir completely.
2. Rinse channels/pipes with fresh water.
3. Fill with 3% H₂O₂ solution (30 mL food-grade 35% H₂O₂ per 1 L = 3% approx; adjust for concentration on hand).
4. Recirculate for 30 minutes.
5. Drain and rinse.
6. Fill with fresh source water (pre-aerated/dechlorinated).
7. Add EHG Grow A, mix, then add EHG Grow B at target stage dilution.
8. Adjust pH to target band.
9. Confirm EC and pH before reintroducing to plant roots.
10. Log flush date, new EC, new pH, and any observations.

### 7.3 Root Zone Health Indicators

| Observation | Likely cause | Action |
| --- | --- | --- |
| White/cream healthy roots | Normal | No action |
| Slight brown tinge on tips | Mild root stress or age | Monitor; check DO, EC, temp |
| Brown slimy roots | Root rot (Pythium or similar) | Escalate immediately — H₂O₂ flush, consider beneficial microbes |
| Purple root tinge | Phosphorus limitation or cold stress | Check EC (P component) and water temp |
| Root hair die-off | Low dissolved oxygen | Increase aeration; check pump flow |

---

## 8. Adjustment Authority Summary

| Action | Auto (Agronomy Agent) | Requires Operator notification |
| --- | --- | --- |
| pH adjust ±0.5 (lettuce) | Yes | No |
| pH adjust ±0.3 (strawberries) | Yes | No |
| EC adjust ±200 µS/cm (lettuce) | Yes | No |
| EC adjust ±100 µS/cm (strawberries) | Yes | No |
| Pause irrigation ≤ 4 h | Yes | No |
| pH or EC outside auto range | No | Yes — notify and recommend action |
| Nutrient recipe change | No | Yes — propose 2–3 options |
| Reservoir flush scheduling | Recommend | Yes — Field Ops executes |
| Cultivar or brand change | No | Yes — board approval if cost impact |
| Emergency reservoir drain | No | Yes — immediate escalation |

---

## 9. Open Items

| Item | Owner | Priority | Deadline |
| --- | --- | --- | --- |
| Baseline water quality test (TDS, pH, Ca, Mg, Na, Cl, Fe) before B-01 mixing | Field Operations | Critical | 2026-04-18 |
| Confirm EHG Grow is two-part A+B or single-concentrate and update dosing ratios | Field Operations | High | 2026-04-18 |
| Confirm strawberry cultivar selection with Commercial Agent | Commercial Agent | High | 2026-04-22 |
| Source strawberry planting material (plugs or cold-stored runners) | Operator approval | High | 2026-04-25 |
| Stock check: EHG Grow A+B, pH-down, pH-up, H₂O₂ — report quantities and supplier lead times | Field Operations | High | 2026-04-20 |
| Establish nutrient solution monitoring routine in Climate & Telemetry Agent | Climate & Telemetry Agent | High | 2026-04-22 |

---

*Agronomy Agent — 2026-04-17. Cross-reference `reports/crop-calendar-lettuce-cycle-1.md` for lettuce batch schedule and `docs/iot-architecture-v1.md` for sensor setup. Update this document after first B-01 reservoir data is available.*
