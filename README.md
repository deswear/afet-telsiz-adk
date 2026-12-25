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
    Shelter --> Dispatch["evac_dispatch_agent (TaksiTelsiz /api/jobs + /api/sos)"]
```

1. **`evac_triage_agent`**: Parses TR/EN reports into structured priority (`P1_LIFE_THREAT`, `P2_VULNERABLE_EVAC`, `P3_GENERAL_EVAC`), passenger count, accessibility requirement, and coordinates.
2. **`evac_shelter_agent`**: Runs a parameterized BigQuery GIS query (`ST_DISTANCE`, `ST_GEOGPOINT`) filtering by capacity and accessibility, with an automatic offline Haversine fallback.
3. **`evac_dispatch_agent`**: Builds nearest-vehicle dispatch and SOS payloads for `TaksiTelsiz`. Public demo mode locks `dry_run=false` behind `AFET_LIVE_DISPATCH_TOKEN` (`hmac.compare_digest` + per-IP rate limit: 5 requests / 10 min, returning HTTP `403` without a valid token).

## Verified Benchmark & Tests

- Unit tests: **18/18 passed** (`tests/test_agent.py`, including fail-closed `403` check on unauthorized `dry_run=false`)
- 24-scenario TR/EN evaluation (`eval_benchmark.py`), a hand-written fixture run on the offline 12-park list, not a measure of real-world accuracy:
  - Priority accuracy: **100.0%** (24/24)
  - P1 life-threat recall: **100.0%**
  - Accessibility compliance: **100.0%**
  - Latency: **avg 0.104 ms / p95 0.211 ms** (offline Haversine path)

## Local Quickstart

```bash
python -B -m unittest discover -s tests -v
python -B eval_benchmark.py
python -B server.py
```

Open `http://127.0.0.1:8780` to use the bilingual (`EN | TR`) console with the live inline SVG shelter map, 24-scenario eval table, and technical trace.

## Environment Variables (Cloud Run)

- `BQ_PROJECT_ID` (optional): enables live BigQuery GIS execution; otherwise runs offline Haversine fallback. Internal project IDs are masked in the UI SQL preview.
- `GEMINI_MODEL` (default: `gemini-2.5-flash`)
- `TAKSI_TELSIZ_URL`: base URL of the companion `TaksiTelsiz` dispatch service.
- `AFET_LIVE_DISPATCH_TOKEN` (optional secret): enables authorized `dry_run=false` live dispatch.
