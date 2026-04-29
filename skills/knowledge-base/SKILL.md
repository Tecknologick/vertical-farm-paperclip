---
name: knowledge-base
description: Use this skill to find reference documentation for this project. Load it when you need to understand how Paperclip works, how to interact with the Paperclip API, when you need foundational knowledge about hydroponics, nutrient management, growing systems, or crop science, or when you need to know what hardware (microcontrollers, sensors, actuators) is available or still needed.
---

# Knowledge Base

Two reference documents are available to all agents. Read them when a task requires deeper background than your training provides.

---

## 1. Paperclip Documentation

**Path:** `/Users/michaellungu/Projects/vertical-farm-paperclip/docs/paperclip-docs`

**What it covers:** The complete Paperclip platform — core concepts, architecture, agent heartbeat protocol, task workflow, API reference, adapter configuration, approval flows, skills, cost reporting, and board operator guides.

**When to use it:**
- You are unsure how to claim a task, report status, or escalate via the Paperclip API
- You need to understand how heartbeats, approvals, or agent hiring work
- You are implementing a new integration with the Paperclip REST API
- You want to understand how another part of the system (adapters, plugins, routines) works

**How to read it:** The repo contains markdown files. Start with `start/core-concepts.md` for orientation, or navigate directly to the relevant section (e.g. `api/issues.md` for task endpoints, `guides/agent-developer/` for agent-side workflows).

---

## 2. Hydroponics 101 (2018 Edition)

**Path:** `/Users/michaellungu/Projects/vertical-farm-paperclip/docs/Hydroponics-101-2018-edition.pdf`

**What it covers:** Foundational hydroponics knowledge — nutrient film technique (NFT), aeroponics, deep water culture, growing media, nutrient solution chemistry, pH and EC management, light cycles, pest and disease basics, and harvest timing.

**When to use it:**
- You need to understand a growing system (NFT, aeroponics) referenced in a task
- You are setting nutrient recipes, pH targets, or EC ranges and want a reference baseline
- You are diagnosing a crop problem and need foundational guidance
- You are writing training materials or consultancy content and need accurate first-principles

**How to read it:** This is a PDF. Read specific pages or sections relevant to your task — you do not need to read it cover to cover. Key sections: nutrient solution management (pH, EC), NFT system design, light and photoperiod, common deficiencies.

---

## 3. Hardware Inventory

**Path:** `/Users/michaellungu/Projects/vertical-farm-paperclip/docs/hardware-inventory.md`

**What it covers:** Every piece of owned hardware (microcontrollers, sensors, actuators, power electronics), procurement gaps, and the two parallel build tracks — Plan A (optimal, full procurement) and Plan B (scaled-down, build with current stock).

**When to use it:**
- You are designing firmware or wiring and need to know which boards, sensors, or actuators are on hand
- You are writing a procurement spec and need to know what is already owned vs. still needed
- You need sensor interface details (analog vs. I2C/UART, voltage, accuracy) to plan a node design
- You are deciding between Plan A and Plan B for a given subsystem

**How to read it:** Scan the status column (✓ Owned / ✗ Needed / ⚠ Owned but gap noted) to quickly filter. The Procurement Gaps Summary at the bottom lists urgent blockers and plan-specific requirements.

---

## Notes

- Always cross-reference the hydroponics book against real data from the farm's own sensor history. The book provides baselines; actual conditions in Livingstone (temperature, humidity, water source) may require adjustment.
- The Paperclip docs repo is a git submodule. If it appears empty, run `git submodule update --init` from the project root.
