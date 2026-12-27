# AfetTelsiz / EvacDispatch ADK

Multi-agent emergency evacuation triage, BigQuery GIS shelter routing, and `TaksiTelsiz` dispatch bridge built for **Google Cloud Next '27: Agents for Impact**.

- **Live Demo (Google Cloud Run):** https://afet-telsiz-adk-382722681382.europe-west1.run.app/
- **Companion Voice Dispatch Service:** https://taksi-telsiz-382722681382.europe-west1.run.app/voice-demo.html
- **Health Endpoint:** `GET /health`
- **Live Eval Benchmark:** `GET /api/eval`

## Architecture

```mermaid
flowchart LR
    Report["Voice / Text Report (TR/EN)"] --> Triage["evac_triage_agent (P1 / P2 / P3)"]
    Triage --> Shelter["evac_shelter_agent (BigQuery ST_DISTANCE / Haversine)"]
    Shelter --> Dispatch["evac_dispatch_agent"]
    Dispatch -->|P1| Rescue["Rescue team + 'call 112'"]
    Dispatch -->|P2, P3| Vehicle["Evacuation vehicle (TaksiTelsiz)"]
```

1. **`evac_triage_agent`**: Parses TR/EN reports into structured priority (`P1_LIFE_THREAT`, `P2_VULNERABLE_EVAC`, `P3_GENERAL_EVAC`), passenger count, accessibility requirement, and coordinates.
2. **`evac_shelter_agent`**: Runs a parameterized BigQuery GIS query (`ST_DISTANCE`, `ST_GEOGPOINT`) filtering by capacity and accessibility, with an automatic offline Haversine fallback.
3. **`evac_dispatch_agent`**: Prepares a rescue-team request for P1 and a nearest-vehicle job at `TaksiTelsiz` for P2 and P3. A life threat never goes to a taxi. No rescue service is connected, so a P1 is only prepared and the page tells the visitor to call 112. Public demo mode locks `dry_run=false` behind `AFET_LIVE_DISPATCH_TOKEN` (`hmac.compare_digest` + per-IP rate limit: 5 requests / 10 min, returning HTTP `403` without a valid token).

## Drill desk (two linked sites)

The hand-over can be tried end to end without sending anyone:

1. Run a report, then press **Send to the drill desk**. Only the priority, number of people, wheelchair need, location and assembly area go to TaksiTelsiz, never the report text. A life threat in a report that a person ran is sent by itself after 10 seconds, unless they press **Stop**. A report run by the assistant is never sent this way: it still needs the visitor's consent on both sites. Drills sent from one browser tab share the simulated teams: a busy team is not asked again, and a request waits in a queue until a team is free. **All teams and the queue** shows the whole list.
2. Open the team screen in a second tab or on a phone (QR code) and press **Accept**. The status on this page changes.
3. If nobody accepts within 10 seconds, the request moves to the next unit. Every step is listed with its time.

The two sites and the offer queue are real, the units are simulated. The browser assistant can do the same through the published partner network: it calls `taksi_fleet` after a consent card, and TaksiTelsiz opens its own window where the visitor confirms.

## Verified Benchmark & Tests

- Unit tests: **66/66 passed** (`tests/`, including fail-closed `403` check on unauthorized `dry_run=false`)
- Harder reports (`eval_hard.py`: typos, slang, panic, negations, mixed languages), triage only:
  - 60 new reports, written after the code was finished and run once: life threats recognised **41%** (13 of 32), priority **52%**, people 100%, place 100%. The code before this change recognised 28% of the same life threats.
  - All 19 life threats it did not recognise were held with "ask whether anyone is hurt or trapped" instead of being treated as safe. The price: 71% of the 28 reports without a life threat get the same question, and 18% are wrongly marked P1.
  - 160 earlier reports in three rounds: 25%, 40% and 34% of life threats on each first run. The code was then improved against them, so their score today is not a measure of new reports.
  - Every new round scores low again, because a word list does not generalise. A person must check every report.
- 24-scenario TR/EN evaluation (`eval_benchmark.py`), a hand-written fixture run on the offline 12-park list, not a measure of real-world accuracy:
  - Priority accuracy: **100.0%** (24/24)
  - P1 life-threat recall: **100.0%**
  - Accessibility compliance: **100.0%**
  - Latency: **avg 0.104 ms / p95 0.211 ms** (offline Haversine path)

## Assembly area data

BigQuery holds 3,136 Istanbul areas: 12 checked parks and 3,124 AFAD records as shown on e-Devlet, taken from a community copy. It is not an official AFAD release, and AFAD publishes no open licence for it. Capacity is our estimate and wheelchair access is unknown, so the page says so. Without BigQuery the 12 parks are used, or all areas if you build the file in [data/README.md](data/README.md).

## Local Quickstart

```bash
python -B -m unittest discover -s tests -v
node --test tests/drill_panel.test.mjs
node --test tests/drill_queue.test.mjs
python -B eval_benchmark.py
python -B server.py
```

Open `http://127.0.0.1:8780` to use the bilingual (`EN | TR`) console with the live inline SVG shelter map, 24-scenario eval table, and technical trace.

## Optional: second reading by Gemini (off by default)

With `AI_TRIAGE=on`, a report in which the word list finds no life threat is also read by Gemini (`ai_triage.py`).

- The model can only raise a priority. It cannot lower one, and it cannot remove the "ask about danger" step.
- The page shows the word-list result at once and then waits up to 30 seconds for the model. If the model sees more danger, the result on screen changes.
- If it is unavailable, unsure or over its daily limit, the word-list result stands, and the page says when the model did not answer.
- The report text goes to Google, and the page says so while it is on. No key is stored: it uses the service account of the Cloud Run service, which needs the Vertex AI User role and `GOOGLE_CLOUD_PROJECT` (or `BQ_PROJECT_ID`).
- Second measurement (60 new reports in `eval_ai_reports.py`, written after the prompt was finished, run once): the word list caught 9 of 30 life threats, both together **30 of 30**. 8 of 30 other reports were wrongly marked P1, all by the word list. Two harmless reports got no answer. Speed varied a lot: median 8.4 seconds, slowest 28.6.
- First measurement (60 reports, run once): the word list caught 13 of 32 life threats, both together **32 of 32**, with the same 5 false alarms. The prompt had been written with that set known, so this is optimistic.
- `python eval_ai.py` shows the cost estimate without calling anything, `python eval_ai.py --run` makes 60 paid calls and prints the result.

## Environment Variables (Cloud Run)

- `BQ_PROJECT_ID` (optional): enables live BigQuery GIS execution; otherwise runs offline Haversine fallback. Internal project IDs are masked in the UI SQL preview.
- `AI_TRIAGE` (default: off): set to `on` for a second reading by Gemini on Vertex AI, see below. This makes paid calls.
- `AI_TRIAGE_MODEL` (default: `gemini-3.5-flash-lite`), `AI_TRIAGE_LOCATION` (default: `global`), `AI_TRIAGE_DAILY_LIMIT` (default: 300 calls a day for each server instance)
- `GEMINI_MODEL` (default: `gemini-2.5-flash`)
- `DRILL_DESK_URL` (default: the public TaksiTelsiz): where drill requests go.
- `TAKSI_TELSIZ_URL`: base URL of the companion `TaksiTelsiz` dispatch service.
- `AFET_LIVE_DISPATCH_TOKEN` (optional secret): enables authorized `dry_run=false` live dispatch.
