# Farming Robots — Organization & Agent Roster

Farming Robots runs lean. **One permanent human — the Operator (founder)** — sits on top of an always-on agent layer. Every functional role that a traditional company would hire for is staffed by an agent. When a task crosses into the physical world (installation, repair, procurement, on-site labor), the agent doesn't escalate to a salaried employee — there isn't one. It sources contractors, drafts the action, and notifies the Operator, who approves and either does it themselves or subcontracts.

This model lets the company scale without retaining specialists, source skill on demand, and replicate the operating playbook for the future Vertical Farm Consultancy line.

---

## Org Chart

```
                  ┌─────────────────────────────────┐
                  │   Operator / Founder            │
                  │   (sole permanent human)        │
                  └────────────────┬────────────────┘
                                   │
                  ┌────────────────▼────────────────┐
                  │  Operations Orchestrator Agent  │
                  │  (single voice to the Operator) │
                  └────────────────┬────────────────┘
                                   │
   ┌───────────┬─────────┬─────────┼─────────┬───────────┬───────────┐
   │           │         │         │         │           │           │
┌──▼──────┐ ┌──▼──────┐ ┌▼──────┐ ┌▼──────┐ ┌▼────────┐ ┌▼────────┐ ┌▼─────────┐
│Agronomy │ │Climate &│ │Elec & │ │Software│ │Field    │ │Security │ │Commercial│
│Agent    │ │Telemetry│ │Energy │ │Eng.    │ │Operations│ │&        │ │&         │
│         │ │Agent    │ │Eng.   │ │Agent   │ │Agent    │ │Surveil. │ │Consultancy│
│         │ │         │ │Agent  │ │        │ │         │ │Agent    │ │Agent     │
└────┬────┘ └────┬────┘ └───┬───┘ └───┬────┘ └────┬────┘ └────┬────┘ └────┬─────┘
     │           │          │         │           │           │           │
     └───────────┴──────────┴─────────┴─────┬─────┴───────────┴───────────┘
                                            │
                          ┌─────────────────▼──────────────────┐
                          │  On-demand resources               │
                          │  • Manual workers (sowing/harvest) │
                          │  • Electricians, plumbers          │
                          │  • Vendors, suppliers              │
                          │  • Subject-matter consultants      │
                          │  Sourced and drafted by agents,    │
                          │  approved & paid by the Operator   │
                          └────────────────────────────────────┘
```

---

## Agent Roster

| # | Agent | Replaces (in a traditional org) | Primary mandate |
|---|---|---|---|
| 1 | **Operations Orchestrator** | COO / Farm Manager | Daily plan, cross-agent coordination, anomaly escalation, single voice that talks to the Operator. |
| 2 | **Agronomy** | Agricultural Science Consultant | Crop selection, growth-stage targets, pH/EC/nutrient regimes, harvest timing, pest/disease triage. |
| 3 | **Climate & Telemetry** | Controls / Instrumentation Operator | Reads all environmental sensors, manages climate setpoints, owns the live dashboard and alerts. |
| 4 | **Electrical & Energy Engineering** | Electrical Engineer | Designs and maintains the electrical/energy stack (solar, inverter, grid, generator, wiring, sensor install specs). Switches sources at runtime. Sources hardware and electricians on demand. |
| 5 | **Software Engineering** | Senior Full Stack Developer | Builds and maintains the IoT firmware, web dashboard, APIs, integrations. Ships features and fixes. |
| 6 | **Field Operations** | Farm Supervisor | Issues task lists to manual workers and contractors, manages consumables inventory, schedules sowing/harvest/cleaning. |
| 7 | **Security & Surveillance** | Security Officer | Monitors the 24/7 night-vision cameras, flags intrusions and anomalies. |
| 8 | **Commercial & Consultancy** | Sales & Business Development | Sales pipeline, customer orders, packaging plans, consultancy lead handling, marketing draft. |

> Every agent follows the **shared escalation protocol** in `agents/00-escalation-protocol.md` whenever a task crosses into the physical world. No agent ever spends money, contacts a vendor, or schedules a contractor without the Operator's explicit approval — but each one delivers escalations as fully sourced shortlists and pre-drafted messages so the Operator's only remaining work is to approve or forward.

---

## How agents interact

```
                      ┌────────────────────────────┐
                      │  Operations Orchestrator   │
                      │  (only agent the Operator  │
                      │  routinely talks to)       │
                      └─────┬────────────────┬─────┘
                            │                │
        ┌──────┬──────┬─────┼──────┬─────────┴──────┬──────────┐
        │      │      │     │      │                │          │
   ┌────▼─┐ ┌──▼───┐ ┌▼───┐ ┌▼────┐ ┌──▼─────────┐ ┌▼────────┐ ┌▼──────────┐
   │Agro- │ │Clim. │ │Elec│ │Soft.│ │Field Ops   │ │Security │ │Commercial │
   │nomy  │ │&Tel. │ │&En.│ │Eng. │ │            │ │&Surveil.│ │&Consult.  │
   └──────┘ └──────┘ └────┘ └─────┘ └────────────┘ └─────────┘ └───────────┘

  Agronomy        ←→ Climate & Telemetry   (temp/humidity targets per crop stage)
  Agronomy        ←→ Field Operations      (when to sow / harvest)
  Climate & Tel.  ←→ Elec & Energy         (defer non-essential loads when battery low)
  Elec & Energy   ←→ Software Eng.         (firmware updates for sensor / inverter integration)
  Field Ops       ←→ Commercial            (yields → sellable inventory)
  Security        →  Orchestrator → Operator (anomalies escalate immediately)
  Any agent       →  Operator (via Telegram + email) for physical / procurement / regulated work
```

---

## Where agents stop and humans start

| Decision / task | Agent does it | Operator does it |
|---|---|---|
| Adjust pH dosing within ±0.5 of setpoint | ✅ | |
| Change crop variety or seasonal plan | drafts recommendation | ✅ approves |
| Switch among solar / battery / grid | ✅ | |
| Diesel generator start (within rule) | ✅ | |
| Diesel generator start (outside rule) | requests | ✅ approves |
| Order replacement inverter | sources 3 options + drafts vendor email | ✅ approves & sends |
| Issue daily task list to manual workers | ✅ | confirms once daily |
| Hire / fire manual worker | drafts job spec & shortlist | ✅ decides & signs |
| Quote a consultancy engagement | drafts proposal | ✅ approves & sends |
| Respond to camera intrusion alert | flags + dispatches notification | ✅ verifies & calls authorities |
| Submit ZRA paperwork | drafts the forms | ✅ signs & files |
| Pay an invoice via Mobile Money | drafts payment summary | ✅ sends payment |

The pattern: agents reduce every decision to a one-click approval or a copy-paste send.

---

## On-demand resourcing model

The Operator does not retain a permanent specialist team. Instead, every agent maintains a living shortlist of vetted resources for its domain:

- **Electrical & Energy Engineering Agent** keeps a roster of Lusaka-based electricians, solar installers, inverter repair shops, and online suppliers (Takealot, hydroponic.co.za, Banggood, AliExpress) with shipping-to-Zambia track records.
- **Agronomy Agent** keeps a roster of seed suppliers, nutrient suppliers, and ag-science consultants reachable for a one-off paid consultation when something exceeds its judgment.
- **Software Engineering Agent** can self-execute most code changes; for anything requiring physical access (installing a new microcontroller, running cabling) it hands off to the Electrical & Energy Engineering Agent's roster.
- **Field Operations Agent** maintains the manual-worker rota and can source casual labor (day workers, harvest help) for peak periods.
- **Security & Surveillance Agent** keeps emergency contacts: nearest police station, neighbourhood watch, the Operator's designated on-call backup human.
- **Commercial & Consultancy Agent** keeps a customer CRM and a contractor list for marketing, photography, and consultancy delivery support.

Each shortlist is reviewed monthly by the owning agent and surfaced to the Operator for approval of any new addition.
