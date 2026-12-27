# Google Cloud Next '27: Agents for Impact — Başvuru Paketi

**Theme:** Emergency Evacuation  
**Project Name:** AfetTelsiz (EvacDispatch ADK)  
**Target Window:** Phase III Digital Hackathon (January – March 2027)  
**Stack:** Google Agent Development Kit (ADK), Gemini (`gemini-2.5-flash`), BigQuery GIS (`ST_DISTANCE` / `ST_GEOGPOINT`), TaksiTelsiz Node.js SSE + PWA

---

## Architecture

```mermaid
flowchart LR
    Call["Caller / Field Report"] --> Triage["evac_triage_agent (Gemini / ADK)"]
    Triage --> BQ["evac_shelter_agent (BigQuery GIS)"]
    BQ --> Dispatch["evac_dispatch_agent (TaksiTelsiz API)"]
    Dispatch --> PWA["Driver & Dispatcher PWA (SSE + 10s Fallback)"]
```

---

## Copy-Paste Submission (EN)

### Problem Statement
During earthquakes and urban emergencies, residents call local dispatch desks with partial landmarks, injury reports, and mobility needs. Manual triage overwhelms operators, people are routed to full or inaccessible assembly points, and if a driver misses a radio call, nobody catches the drop.

### Solution
**AfetTelsiz (EvacDispatch ADK)** chains three focused Google ADK agents over Gemini and BigQuery GIS, connected directly to our working **TaksiTelsiz** real-time dispatch PWA:
1. **`evac_triage_agent`:** classifies incoming Turkish/English reports into `P1_LIFE_THREAT`, `P2_VULNERABLE_EVAC` (elderly, disabled, children, medical vulnerability), or `P3_GENERAL_EVAC`, extracting headcount and coordinates/district.
2. **`evac_shelter_agent`:** executes a parameterized BigQuery GIS query (`ST_DISTANCE` + `ST_GEOGPOINT`) against `evac_dispatch.evac_shelters` to rank the nearest assembly point matching passenger capacity and accessibility requirements.
3. **`evac_dispatch_agent`:** creates a `nearest`-mode evacuation job on `TaksiTelsiz` (`POST /api/jobs`) with a 10-second automatic offer handoff for P2 and P3. A `P1_LIFE_THREAT` report is prepared for a rescue team instead, never a taxi, and the page tells the caller to ring 112. No rescue service is connected.

### Reliability & Safety
- All BigQuery parameters use `ScalarQueryParameter` (zero string interpolation / SQL injection risk).
- When cloud credentials are absent or connectivity drops, the pipeline falls back cleanly to local deterministic triage and Haversine shelter ranking over a cached city dataset.

---

## Türkçe Özet

**AfetTelsiz (EvacDispatch ADK)**, deprem ve acil tahliye anında gelen ihbarları üç aşamalı Google ADK hattıyla işler:
1. `evac_triage_agent` ihbarı `P1_LIFE_THREAT`, `P2_VULNERABLE_EVAC` veya `P3_GENERAL_EVAC` olarak sınıflandırır, kişi sayısını ve konumu çıkarır.
2. `evac_shelter_agent` BigQuery `ST_DISTANCE(ST_GEOGPOINT(...))` ile kapasite ve erişilebilirliğe uyan en yakın toplanma alanını sıralar.
3. `evac_dispatch_agent` `TaksiTelsiz` motorunda P2 ve P3 için `nearest` modlu iş üretir. `P1` taksiye değil kurtarma ekibine hazırlanır ve ekranda 112 uyarısı çıkar. Şoför 10 saniye içinde yanıt vermezse çağrı otomatik sonraki araca devredilir.

> **Başvuru öncesi not:** Ocak–Mart 2027 çağrısı açıldığında `agents4impact.com` üzerindeki güncel ülke uygunluk listesini ve ADK v2 sürüm şartını teyit et.
