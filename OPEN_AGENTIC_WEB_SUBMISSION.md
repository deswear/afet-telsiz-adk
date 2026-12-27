# Open Agentic Web Challenge — Devpost Submission Kit

- **Hackathon:** Open Agentic Web Challenge (Cognizant AI Lab, Devpost)
- **Deadline:** January 11, 2027 (`$10,000` cash + `$2,750` Mozilla Otari credits)
- **Live Open Agentic Website:** https://afet-telsiz-adk-382722681382.europe-west1.run.app/
- **Open-Source Repository (MIT):** https://github.com/deswear/afet-telsiz-adk
- **Published Manifest:** https://afet-telsiz-adk-382722681382.europe-west1.run.app/agent-manifest.json
- **Network Definition:** https://afet-telsiz-adk-382722681382.europe-west1.run.app/afet_telsiz_evac.network.json
- **Action Bridge:** https://afet-telsiz-adk-382722681382.europe-west1.run.app/bridge/action-bridge.html

## Title
**AfetTelsiz / EvacDispatch ADK — Open Agentic Emergency Evacuation Console**

## Tagline
Browser-native 3-agent disaster triage, Istanbul GIS shelter routing, and human-confirmed dry-run dispatch built on the Open Agentic Web MVP 0.3 standard.

## What It Does
In urban emergencies, dispatchers and citizens juggle fragmented text/voice reports across Turkish and English while verifying wheelchair/elderly accessibility and shelter capacity under time pressure.

**AfetTelsiz / EvacDispatch ADK** turns an emergency evacuation console into a conforming **Open Agentic Website**:
- **3 specialized agents in the browser** (`evac_triage_agent` → `evac_shelter_agent` → `evac_dispatch_agent`) compiled with Cognizant's official `build_network.mjs` and executed directly inside the visitor's browser with the official Apache 2.0 runtime.
- **4 grounded site actions** (`get_evac_state`, `run_evacuation_triage`, `run_eval_benchmark`, and visitor-confirmed irreversible `confirm_dispatch_plan`) plus a **public cross-site read bridge** (`bridge/bridge-actions.js`) so other agent sites can query Istanbul assembly shelter capacity and live benchmark metrics.
- **Two linked sites:** the assistant finds TaksiTelsiz through its published manifest and, after the visitor agrees, asks its drill desk for a unit. TaksiTelsiz opens its own window to confirm, then offers the request to one simulated unit at a time (10 s each). Accept on a phone and the status on AfetTelsiz changes. A life threat goes to a rescue team, never a taxi, with a clear "call 112".
- **BYOK LLM routing** defaulting to hosted Otari (`https://api.otari.ai/api/v1`, model `alibaba/qwen3.8-flash`) with optional OpenAI, Gemini, Anthropic, or OpenRouter keys — visitor keys never leave the browser toward our backend (`P6 page.key: PASS`).
- **Deterministic GIS & safety guardrails:** Parameterized BigQuery GIS (`ST_DISTANCE`, `ST_GEOGPOINT`) with automatic offline Haversine fallback, an inline SVG evacuation route map, a 24-scenario TR/EN regression set (24/24), an honest harder test (60 unseen reports: `41%` of life threats recognised, every other one held until a person asks about danger, and `71%` of the harmless reports asked too), an optional second reading by Gemini that can only raise a priority (60 newer reports written by us for this test, run once: `30 of 30` life threats with it, `9 of 30` without, `8 of 30` false alarms either way), and a fail-closed **`HTTP 403`** lock on unauthorized `dry_run=false` live dispatch.

## Conformance Check Proof
Official Stage-1 check (`node conformance/check_site.mjs https://afet-telsiz-adk-382722681382.europe-west1.run.app/`): **`Result: PASS`** (all file checks `S1–F1` and headless Chrome page checks `P1, P3, P4, P5, P6` verified).

## Under-2-Minute Demo Video Script (Narrated by Salih Berkehan Budak)
- **0:00–0:20 (Problem & Live Site):** Open `https://afet-telsiz-adk-382722681382.europe-west1.run.app/`. Explain the dual-language TR/EN emergency evacuation problem and switch `EN | TR`.
- **0:20–0:50 (Live Console & Safety Eval):** Click the `P1` English collapsed-building scenario and `P2` accessible-required scenario to show the inline SVG shelter map updating live, then click **Eval (24)** to show both the 24-scenario set and the first-run score on harder reports.
- **0:50–1:25 (Open Agentic Web Browser Agent & Human Confirmation):** Scroll to **Ask AfetTelsiz Evacuation Agent**, show the published `agent-manifest.json`, `afet_telsiz_evac.network.json`, and 3-agent panel. Ask it to triage an incident and prepare a dry-run dispatch plan — highlight the explicit confirmation dialog (`Record this dry-run evacuation dispatch plan?`).
- **1:25–1:50 (Conformance Check & Impact):** Briefly show the terminal output of `node conformance/check_site.mjs` returning **`Result: PASS`** and close with the open-source MIT GitHub URL (`https://github.com/deswear/afet-telsiz-adk`).
