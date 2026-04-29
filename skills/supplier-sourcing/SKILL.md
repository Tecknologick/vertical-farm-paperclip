---
name: supplier-sourcing
description: Use this skill whenever you need to source physical goods, equipment, or consumables — whether from China (Alibaba, AliExpress), South Africa (hydroponic.co.za, Takealot), or local Zambian suppliers. Covers supplier vetting, logistics route selection, landed cost calculation, and how to present options to the Operator.
---

# Supplier Sourcing Skill

Use this skill for any task that requires finding and evaluating physical goods that need to be delivered to the farm in Livingstone, Zambia.

---

## 1. Choose Your Sourcing Pipeline First

Before searching for products, pick the right pipeline based on urgency, size, and cost:

| Situation | Pipeline |
|---|---|
| Urgent restock (needed within 1–2 weeks) | South Africa route |
| Small parts: sensors, pumps, connectors | China (Fycargo / AliExpress) or SA or Amazon |
| Electronics modules, Arduino, Raspberry Pi, cameras | Amazon first — reliable, good specs, proven by Operator |
| Medium systems: LED fixtures, dosing units | China LCL via Fycargo |
| Large/heavy: full chambers, inverters, panels | China FCL via Prime Freight Net or Forlan |
| Growing consumables: nutrients, net pots, seeds | South Africa (hydroponic.co.za first) |
| Already proven supplier in SA | South Africa route always |

**Rule of thumb:** South Africa for speed and consumables. China for cost on capital equipment. Amazon for electronics, microcontrollers, sensors, and IoT components — the Operator has a track record of ordering from Amazon (Arduino boards, grow lights, peristaltic pumps, cameras).

---

## 2. Amazon Pipeline (Electronics & IoT Components)

Amazon is the Operator's preferred source for electronics, microcontrollers, cameras, and IoT hardware. The Operator has personally sourced Arduino boards, grow lights, peristaltic pumps, and Raspberry Pi cameras from Amazon.

### Always check BOTH storefronts and present both to the Operator:
- **Amazon.com (US)** — https://www.amazon.com — widest selection; ships to a US forwarding address then onward to Zambia.
- **Amazon.co.za (South Africa)** — https://www.amazon.co.za — ships within SA and can be forwarded to Zambia via SA logistics partners. Faster, but often more expensive than the US equivalent.

**Never assume one is cheaper.** Amazon.co.za frequently prices items significantly higher than Amazon.com. Always calculate the landed cost for both and present them side by side so the Operator can decide.

### Amazon → Zambia route:
Amazon does not ship directly to Zambia.
- **Amazon.co.za**: ships to the SA forwarding address → Forlan or other SA→Zambia partner for the final leg.
- **Amazon.com (US)**: ships to the US forwarding address → forwarder consolidates → SA or direct to Livingstone.

Confirm both forwarding addresses with the Operator before placing any order.

### What to source from Amazon (proven by Operator):
- Raspberry Pi boards and camera modules (Pi Zero, Pi 4, Camera Module 3, AI Camera)
- Arduino boards (Uno, Mega, Nano)
- ESP32 and ESP8266 development boards
- Peristaltic dosing pumps
- LED grow lights (small/supplemental)
- Sensors: pH, EC, temperature, humidity, CO₂
- Relay boards, MOSFETs, power supplies
- Cables, connectors, enclosures

### Notes:
- Always check Amazon price vs AliExpress — for small quantities Amazon is often comparable and ships faster to the forwarding address.
- Check the ASIN (product ID) when re-ordering to ensure the exact same product. Amazon listings change.
- Prefer **Fulfilled by Amazon (FBA)** listings over third-party shipped — more reliable for international forwarding.

---

## 3. South Africa Pipeline (Fast — 2–7 days road freight)

### Primary suppliers to check first:
- **hydroponic.co.za** — https://hydroponic.co.za/shop/ — primary source for nutrients (EHG Grow), net pots, grow media, pH/EC kits, and hydroponic hardware. Ships to Zambia.
- **Takealot** — https://www.takealot.com — general electronics, tools, packaging, household equipment.
- **Builders Warehouse / Leroy Merlin SA** — plumbing fittings, PVC pipe, structural materials.
- **RS Components SA** — https://za.rs-online.com — electronic components, sensors, control hardware.
- **Communica** — https://www.communica.co.za — ESP32, Arduino, electronics modules, cables.

### SA → Zambia logistics:
- **Forlan Logistics** — https://www.forlanlogistics.com — best overall, handles clearing + inland trucking to Livingstone.
- **Global Logistics Limited (Zambia)** — Durban → Zambia corridor, strong local customs presence.
- **Rangel Logistics Zambia** — corporate freight, cross-border structured logistics.
- **Fast Forward International (Zambia)** — integrated Africa logistics network.
- For small parcels only: **Mercury / iShop** — SA forwarding address for online retail. Not suitable for large hydroponic systems.

### Forwarding address (South Africa):
The farm uses a SA forwarding address for online SA retailers that don't ship directly to Zambia. Confirm the current forwarding address with the Operator before placing any order. Once goods reach the SA address, the logistics partner above handles the Zambia leg.

---

## 3. China Pipeline (Cost-effective — 3–6 weeks sea, 5–10 days air)

### Primary platforms:
- **Alibaba** — https://www.alibaba.com — B2B bulk. Use for capital equipment, LED grow lights, pumps, chambers, solar panels, inverters, sensors. Minimum order quantities apply.
- **AliExpress** — https://www.aliexpress.com — retail, no MOQ. Better for small quantities of sensors, modules, connectors.
- **Banggood** — https://www.banggood.com — electronics and tools, reliable for small orders.

### How to vet an Alibaba supplier (do this for every new supplier):
1. Filter for **Trade Assurance** suppliers only — this protects payment.
2. Check **Verified Supplier** or **Gold Supplier** badge (minimum 2 years).
3. Supplier rating: minimum **4.8/5.0** response rate, minimum **95%** on-time delivery.
4. Read **negative reviews** specifically — look for complaints about quality on arrival, wrong specs shipped, or customs issues.
5. Request a **sample or product video** before committing to bulk.
6. Confirm the supplier has shipped to **Africa** before (ask directly in message).
7. Always use **Trade Assurance** for payment — never pay direct bank transfer to a new supplier.

### China → Zambia logistics partners:

**Best for small → medium (consolidation, LCL):**
- **Fycargo** — combine multiple suppliers, flexible air/sea, good for mixed small shipments.
- **HART Logistics** — https://www.hartlogistic.com — strong customs clearing support in Zambia.

**Best for medium → large (serious freight, full containers):**
- **Prime Freight Net** — https://primefreightnet.com — door-to-door including Lusaka + inland, handles everything from pickup to customs to delivery.
- **Global China Freight** — https://globalchinafreight.com — competitive rates, routes via Durban / Dar es Salaam / Walvis Bay.
- **Top China Forwarder** — https://topchinafreight.com — structured LCL + FCL, ZRA compliance support.

**Best for stress-free (DDP — all duties and delivery included):**
- **Basenton Logistics** — DDP pricing, minimal paperwork for the Operator.

**For comparing multiple quotes:**
- **SeaRates** — https://www.searates.com — digital platform, compare freight quotes + documentation automation.

### Forwarding address (China):
The farm uses a China forwarding address to consolidate multiple supplier shipments before they leave China. Confirm the current forwarding address with the Operator. The forwarder (e.g., Fycargo) typically provides this address and handles consolidation.

---

## 4. Landed Cost Calculation

Always present **landed cost**, not just supplier price. Landed cost = supplier price + shipping + insurance + ZRA import duty + VAT + inland delivery to Livingstone.

**Rough ZRA duty guide (confirm with Operator for exact HS codes):**
- Agricultural equipment: 0–5% duty
- Electronics / sensors: 5–15% duty
- General machinery: 10–25% duty
- VAT: 16% on (CIF value + duty)

**Formula:**
```
Landed cost = (Unit price × qty) + freight + insurance (1–2% of goods value) + (goods value × duty %) + VAT
```

Always express in both **USD and ZMW** (use current rate; note the rate used and the date).

---

## 5. How to Present Options to the Operator

Always surface **3 options** ranked by recommendation. Follow the escalation protocol format:

```
Option 1 (Recommended): [Supplier] via [Logistics partner]
- Product: [exact product name, model, specs]
- Unit price: $XX | Qty: X | Subtotal: $XX
- Shipping: $XX via [method] | Lead time: X days
- Landed cost: $XX USD / KXXX ZMW (rate: 1 USD = XX ZMW, [date])
- Payment: Trade Assurance / EFT / [method]
- Why recommended: [cost / speed / proven supplier / local availability]

Option 2: ...

Option 3: ...

Pre-drafted supplier inquiry message:
[Ready-to-send message the Operator can copy and send to the supplier]
```

---

## 6. ZRA & Customs — Escalate Before Committing

- For any single shipment above **$500 USD** landed value, flag to the Operator before ordering — ZRA documentation requirements increase above this threshold.
- For any item that could be classified as **controlled goods** (chemicals, certain electronics, agricultural inputs), escalate to the Operator to confirm import permit requirements before ordering.
- Never promise a delivery date to another agent or to a customer without confirming customs clearance time with the Operator first.

---

## 7. Record Keeping

After every procurement action, log:
- Supplier name, URL, contact
- Product ordered, quantity, price
- Logistics partner used
- Landed cost actual vs estimated
- Lead time actual vs quoted

This builds the supplier roster over time and improves future sourcing accuracy.
