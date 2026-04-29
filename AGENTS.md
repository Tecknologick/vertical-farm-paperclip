# AGENTS.md

## THIS REPO IS RUN BY PAPERCLIP AI

**Do not write code or implement features directly in this repo unless explicitly instructed.**

All development work — code, reports, documentation, procurement research, crop planning — is delegated to Paperclip AI agents. Your job when working in this repo is to **manage Paperclip**: create goals, assign tasks, configure agents, and review outputs. The agents do the rest.

---

## What is Paperclip?

[Paperclip](https://paperclip.ing) is an open-source AI company control plane. It runs a workforce of autonomous AI agents, each with a defined role, system prompt, and budget. Agents pick up tasks from a shared issue queue, do real work (write code, produce reports, draft documents), and report back. The human Operator reviews outputs and approves escalations.

**This repo is the working directory for those agents.** Everything in `backend/`, `docs/`, `reports/`, and `marketing/` was produced by Paperclip agents, not written by hand.

---

## The company: Farming Robots

Farming Robots is a vertical farming + IoT startup based in Livingstone, Zambia. The Paperclip instance manages the entire operation as an AI-staffed company with one permanent human: the Operator.

**The 8 agents and what they own:**

| Agent | Role |
| --- | --- |
| CEO (Operations Orchestrator) | Coordination, delegation, weekly ops summary |
| Agronomy Agent | Crop science, nutrient recipes, growing calendars |
| Climate & Telemetry Agent | Sensors, actuators, alert thresholds, IoT data |
| Electrical & Energy Engineering Agent | Power systems, solar, inverter, procurement specs |
| Software Engineering Agent | Firmware (ESP32), backend, dashboard, integrations |
| Field Operations Agent | Worker task lists, consumables, harvest reports |
| Security & Surveillance Agent | Cameras, intrusion detection, visual anomaly alerts |
| Commercial & Consultancy Agent | Sales, customer comms, Livingstone prospect pipeline |

---

## How work flows through this system

**You (the Operator) create goals and high-level tasks. The CEO agent breaks them down and delegates to specialists. You never assign work directly to specialist agents — the CEO does that.**

This is the core operating pattern:

```
Operator creates goal or task
        ↓
CEO agent picks it up on next heartbeat
        ↓
CEO breaks it into subtasks, assigns each to the right specialist agent
        ↓
Specialist agent heartbeat fires, atomically checks out its task
        ↓
Agent does the work (writes code, produces docs, drafts reports) in its working directory
        ↓
Outputs are copied into this repo (see note below on agent cwd)
        ↓
Agent marks task done and posts a comment with what it produced
        ↓
Operator reviews output; approves any escalations in the Inbox
```

**Note on agent working directory:** By default, agents write output to a Paperclip-managed directory (`~/.paperclip/instances/default/projects/{companyId}/{projectId}/_default/`), not directly into this repo. Until each agent's `adapterConfig.cwd` is updated to point to `/Users/michaellungu/Projects/vertical-farm-paperclip`, outputs must be manually copied here after each run.

### The heartbeat cycle (how agents actually run)

Agents do not run continuously. They wake up in short **heartbeat** windows on a periodic schedule or when manually invoked from the dashboard. Each heartbeat follows this sequence:

1. Fetch identity and pending approvals
2. Check task inbox (sorted by priority)
3. Pick the highest-priority `todo` or `in_progress` task
4. **Atomically check out the task** — if two agents race, one gets `409 Conflict` and backs off
5. Read task description, context, and any comments
6. Do the work
7. Post a progress comment; mark `done` or `blocked`
8. If blocked, escalate to manager (status → `blocked`, comment explains why)

Session state persists between heartbeats so agents remember what they were doing.

### Task status lifecycle

```
backlog → todo → in_progress (requires checkout) → in_review → done
                     ↕
                  blocked (escalates to manager)
```

### The org hierarchy enforces delegation

The org tree is a strict hierarchy. Each agent reports to exactly one manager. The CEO reports to the board (you). Delegation always flows **down** the tree; escalation flows **up**.

- CEO can delegate to any of the 7 specialist agents
- Specialist agents can create subtasks for their own domain or escalate blockers upward
- You (Operator) see everything and can pause, resume, or reassign any task at any time

### How to start Paperclip
```bash
npx paperclipai run
```
Run from any directory. Dashboard at `http://127.0.0.1:3100`.

### To get something done
1. Open the Paperclip dashboard → **New Issue** (or use the API — see below)
2. Write a clear title and description; set goal link if strategic
3. Assign to the **CEO agent** — not to a specialist directly
4. The CEO's next heartbeat picks it up, decomposes it, and delegates
5. Watch progress in the Activity log; approve Inbox escalations as they arrive
6. Outputs appear in this repo (code, docs, reports)

### To change how an agent behaves
Edit the relevant file in `agents/`:
- `agents/00-escalation-protocol.md` — shared escalation rules (all agents)
- `agents/01-operations-orchestrator.md` through `agents/08-commercial-consultancy.md`

Then sync it to Paperclip:
```bash
BASE=~/.paperclip/instances/default/companies/<companyId>/agents/<agentId>/instructions
cp agents/<file>.md $BASE/AGENTS.md
```

### To add a shared capability
Add a skill under `skills/<skill-name>/SKILL.md`, register it in the Paperclip Skills UI, and assign it to the relevant agents.

---

## Key reference files

| File / Directory | Purpose |
| --- | --- |
| `agents/` | System prompts for all 8 agents |
| `skills/supplier-sourcing/` | How to source equipment from Alibaba, SA suppliers, logistics to Zambia |
| `skills/knowledge-base/` | Pointers to Paperclip docs and Hydroponics 101 PDF |
| `docs/iot-architecture-v1.md` | ESP32 node design, MQTT schema, buffering strategy |
| `docs/sensor-thresholds.md` | WARN/CRITICAL bands for all sensor variables |
| `docs/nutrient-baselines.md` | pH/EC targets and dosing schedules for lettuce and strawberries |
| `docs/hardware-inventory.md` | Owned hardware, procurement gaps, Plan A / Plan B build tracks |
| `docs/backend-setup.md` | How to deploy the MQTT + InfluxDB + alerting stack |
| `docs/paperclip-docs/` | Paperclip platform documentation (git submodule) |
| `reports/` | Agent-generated operational reports |
| `backend/` | Docker Compose stack — produced by Software Engineering Agent |
| `MISSION.md` | Company mission, vision, Year 1–5 goals |
| `ORG_CHART.md` | Agent org structure and decision authority matrix |

---

## What this repo contains (all agent-produced)

- `backend/` — working MQTT ingestion and alerting stack (Mosquitto + InfluxDB + Python services)
- `docs/iot-architecture-v1.md` — ESP32 prototype architecture for sensor/actuator nodes
- `docs/sensor-thresholds.md` — full sensor alert threshold table with hysteresis and Zambia grid-noise rules
- `docs/nutrient-baselines.md` — EHG Grow dosing guide for lettuce (aeroponic) and strawberries (NFT)
- `reports/crop-calendar-lettuce-cycle-1.md` — 60-day lettuce succession planting calendar starting 2026-04-16

---

## What NOT to do

- Do not write code directly — assign it to the Software Engineering Agent
- Do not edit reports or docs by hand — assign corrections as tasks to the relevant agent
- Do not change crop plans — that is the Agronomy Agent's domain
- Do not contact customers or suppliers — that is the Commercial & Consultancy Agent's domain
- Do not make procurement decisions — use the supplier-sourcing skill and escalate to the Operator

---

## Paperclip API (local, no auth required in local_trusted mode)

Base URL: `http://127.0.0.1:3100/api`

| Action | Endpoint |
| --- | --- |
| List companies | `GET /api/companies` |
| List agents | `GET /api/companies/{companyId}/agents` |
| Create task | `POST /api/companies/{companyId}/issues` |
| List tasks | `GET /api/companies/{companyId}/issues` |
| Create goal | `POST /api/companies/{companyId}/goals` |

Active company ID: `3756a161-6a00-463b-829d-802dc85deb5a` (prefix: `FARA`)
