// AfetTelsiz / EvacDispatch ADK page module.
// Exports EvacApp.page so both the manual UI and Open Agentic Web site actions share one state & logic.

import { DrillPanel } from "./drill-panel.js";

const SHELTER_CATALOG = [
  { shelter_id: "SH-IST-001", name: "Taksim Gezi Parkı Toplanma Alanı", district: "Beyoğlu", side: "europe", lat: 41.0383, lng: 28.9870, capacity: 3500, accessible: true },
  { shelter_id: "SH-IST-002", name: "Kadıköy Yoğurtçu Parkı Toplanma Alanı", district: "Kadıköy", side: "anatolia", lat: 40.9855, lng: 29.0372, capacity: 2800, accessible: true },
  { shelter_id: "SH-IST-003", name: "Beşiktaş Abbasağa Parkı Toplanma Alanı", district: "Beşiktaş", side: "europe", lat: 41.0468, lng: 29.0079, capacity: 1900, accessible: true },
  { shelter_id: "SH-IST-004", name: "Maçka Demokrasi Parkı Toplanma Alanı", district: "Şişli", side: "europe", lat: 41.0445, lng: 28.9942, capacity: 4200, accessible: true },
  { shelter_id: "SH-IST-005", name: "Üsküdar Meydanı Açık Alan", district: "Üsküdar", side: "anatolia", lat: 41.0260, lng: 29.0155, capacity: 2200, accessible: false },
  { shelter_id: "SH-IST-006", name: "Üsküdar Fethi Paşa Korusu Toplanma Alanı", district: "Üsküdar", side: "anatolia", lat: 41.0312, lng: 29.0248, capacity: 2400, accessible: true },
  { shelter_id: "SH-IST-007", name: "Gülhane Parkı Toplanma Alanı", district: "Fatih", side: "europe", lat: 41.0128, lng: 28.9815, capacity: 5200, accessible: true },
  { shelter_id: "SH-IST-008", name: "Yıldız Parkı Toplanma Alanı", district: "Beşiktaş", side: "europe", lat: 41.0489, lng: 29.0150, capacity: 6500, accessible: true },
  { shelter_id: "SH-IST-009", name: "Bebek Parkı Toplanma Alanı", district: "Beşiktaş", side: "europe", lat: 41.0764, lng: 29.0439, capacity: 1600, accessible: true },
  { shelter_id: "SH-IST-010", name: "Göztepe 60. Yıl Parkı Toplanma Alanı", district: "Kadıköy", side: "anatolia", lat: 40.9682, lng: 29.0598, capacity: 4800, accessible: true },
  { shelter_id: "SH-IST-011", name: "Fenerbahçe Parkı Toplanma Alanı", district: "Kadıköy", side: "anatolia", lat: 40.9680, lng: 29.0358, capacity: 4100, accessible: true },
  { shelter_id: "SH-IST-012", name: "Nakkaştepe Millet Bahçesi Toplanma Alanı", district: "Üsküdar", side: "anatolia", lat: 41.0332, lng: 29.0422, capacity: 3600, accessible: true },
];

const I18N = {
  en: {
    secScenarios: "1. One-Click Emergency Scenarios",
    secReport: "2. Incident Report",
    btnRun: "Run 3-Agent Pipeline",
    btnEval: "Run 24-Scenario Eval",
    secAlternatives: "Ranked Assembly Shelters",
    secDrill: "Try the hand-over with TaksiTelsiz",
    call112: "Life threat: call 112 now. This page cannot send help.",
    aiNotice: "If the word list finds no life threat, your text is also sent to Google Gemini for a second reading. Do not write names or phone numbers.",
    aiPending: "Gemini is still reading this report. The priority may go up.",
    aiFailed: "Gemini did not answer, so only the word list has read this.",
    aiRaised: "An AI model read this as more serious than the word list did. A person must check.",
    noDanger: "No danger word was found. Ask whether anyone is hurt or trapped.",
    accessUnverified: "Nobody has checked wheelchair access at this area. Ask before sending anyone.",
    access: { verified: "accessible", unknown: "access unknown", not_accessible: "not accessible" },
    dispatch: { rescue: "rescue team", vehicle: "vehicle" },
    tabMap: "Map",
    tabEval: "Eval (24)",
    tabTrace: "Technical Trace",
    legIncident: "Incident",
    legSelected: "Selected shelter",
    legAlt: "Alternative",
    evalPending: 'Not run yet. Click "Run 24-Scenario Eval".',
    thExp: "Expected",
    thGot: "Actual",
    thShelter: "Shelter",
    thAcc: "Access",
    thStatus: "Status",
    sqlTitle: "Reference BigQuery GIS SQL (live path: Offline Haversine fallback)",
    jsonTitle: "Dispatch Payload (dry-run JSON)",
    ready: "Ready",
    running: "Running...",
  },
  tr: {
    secScenarios: "1. Tek Tık Afet Senaryoları",
    secReport: "2. İhbar Metni",
    btnRun: "3-Ajan Hattını Çalıştır",
    btnEval: "24 Senaryo Eval Çalıştır",
    secAlternatives: "Sıralanan Toplanma Alanları",
    secDrill: "TaksiTelsiz'e devri deneyin",
    call112: "Hayati tehlike: hemen 112'yi arayın. Bu sayfa yardım gönderemez.",
    aiNotice: "Kelime listesi hayati tehlike bulamazsa metniniz ikinci bir okuma için Google Gemini'ye de gönderilir. İsim ya da telefon yazmayın.",
    aiPending: "Gemini bu ihbarı hâlâ okuyor. Öncelik yükselebilir.",
    aiFailed: "Gemini yanıt vermedi, ihbarı yalnız kelime listesi okudu.",
    aiRaised: "Yapay zekâ bu ihbarı kelime listesinden daha ciddi buldu. Bir görevli kontrol etmeli.",
    noDanger: "Tehlike belirten bir söz bulunamadı. Yaralı ya da mahsur kalan var mı diye sorun.",
    accessUnverified: "Bu alanın tekerlekli sandalye erişimi kontrol edilmedi. Yönlendirmeden önce sorun.",
    access: { verified: "erişilebilir", unknown: "erişim bilinmiyor", not_accessible: "erişilebilir değil" },
    dispatch: { rescue: "kurtarma ekibi", vehicle: "araç" },
    tabMap: "Harita",
    tabEval: "Eval (24)",
    tabTrace: "Teknik İz",
    legIncident: "Olay",
    legSelected: "Seçilen sığınak",
    legAlt: "Alternatif",
    evalPending: 'Henüz çalıştırılmadı. "24 Senaryo Eval Çalıştır" düğmesine basın.',
    thExp: "Beklenen",
    thGot: "Çıktı",
    thShelter: "Sığınak",
    thAcc: "Eriş.",
    thStatus: "Durum",
    sqlTitle: "Referans BigQuery GIS SQL (canlı yol: Çevrimdışı Haversine yedek)",
    jsonTitle: "Sevk Çıktısı (dry-run JSON)",
    ready: "Hazır",
    running: "Çalıştırılıyor...",
  },
};

class EvacPageController {
  constructor() {
    this.lang = "en";
    this.version = 0;
    this.lastResult = null;
    this.lastEval = null;
    this.healthInfo = null;
    this.confirmedDispatches = [];
    this.mounted = false;
  }

  getState() {
    const bq = Boolean(this.healthInfo && this.healthInfo.bigqueryConfigured);
    const live = Boolean(this.healthInfo && this.healthInfo.liveDispatchEnabled);
    return {
      mode: live ? "live-authorized" : "dry-run-simulation",
      distanceEngine: bq ? "bigquery-st-distance" : "offline-haversine-fallback",
      version: this.version,
      shelters: SHELTER_CATALOG.map((s) => ({ ...s })),
      currentReport: this._el("reportInput")?.value?.trim() || "",
      lastResult: this.lastResult
        ? {
            triage: this.lastResult.triage,
            selected_shelter: this.lastResult.selected_shelter,
            alternative_shelters: this.lastResult.alternative_shelters,
            shelter_source: this.lastResult.shelter_source,
            dispatch: { team: this.lastResult.dispatch.team, call_112: this.lastResult.dispatch.call_112 },
            drill_request: this.lastResult.drill_request,
            trace: this.lastResult.trace,
          }
        : null,
      lastEval: this.lastEval
        ? {
            total: this.lastEval.total,
            priority_accuracy: this.lastEval.priority_accuracy,
            p1_recall: this.lastEval.p1_recall,
            accessibility_compliance_rate: this.lastEval.accessibility_compliance_rate,
            avg_latency_ms: this.lastEval.avg_latency_ms,
            p95_latency_ms: this.lastEval.p95_latency_ms,
          }
        : null,
      confirmedDispatches: this.confirmedDispatches.slice(-5),
    };
  }

  _el(id) {
    return typeof document !== "undefined" ? document.getElementById(id) : null;
  }

  // byPerson: a visitor ran this report, so a life threat may start the countdown to the drill desk.
  async runEvacuationTriage(reportText, byPerson = false) {
    const cleaned = String(reportText || "").trim();
    if (!cleaned) {
      return { ok: false, reason: "report_text must not be empty", field: "report_text" };
    }
    const input = this._el("reportInput");
    const statusText = this._el("statusText");
    if (input) input.value = cleaned;
    if (statusText) statusText.textContent = I18N[this.lang].running;
    // The plan on screen is about to be replaced, so it must not be sent meanwhile.
    this.drillPanel?.hold();

    try {
      const res = await fetch(`/api/evacuate?report_text=${encodeURIComponent(cleaned)}`, {
        method: "GET",
      });
      const data = await res.json();
      if (!res.ok) {
        const msg = data.error || `HTTP ${res.status}`;
        if (statusText) statusText.textContent = "Error: " + msg;
        return { ok: false, reason: msg };
      }
      this.version += 1;
      this.lastResult = data;
      this.renderEvacResult(data);
      this.drillPanel?.reset(data.drill_request, byPerson);
      if (statusText) statusText.textContent = `${data.trace.total_ms} ms`;
      if (data.triage.ai_check === "pending") this.waitForSecondReading(cleaned, data, byPerson);
      return {
        ok: true,
        version: this.version,
        triage: data.triage,
        selected_shelter: data.selected_shelter,
        alternative_shelters: data.alternative_shelters,
        shelter_source: data.shelter_source,
        dispatch: { team: data.dispatch.team, call_112: data.dispatch.call_112 },
        drill_request: data.drill_request,
        trace: data.trace,
      };
    } catch (err) {
      const msg = err && err.message ? err.message : "Network error";
      if (statusText) statusText.textContent = "Error: " + msg;
      return { ok: false, reason: msg };
    }
  }

  // The word-list result is already on screen. Replace it only if it is still the current one.
  async waitForSecondReading(reportText, first, byPerson) {
    let data = null;
    try {
      const res = await fetch(`/api/evacuate?second_reading=1&report_text=${encodeURIComponent(reportText)}`);
      if (res.ok) data = await res.json();
    } catch {
      // Handled below, like any other missing answer.
    }
    if (this.lastResult !== first) return;
    if (data && data.triage.ai_raised) {
      this.version += 1;
      this.lastResult = data;
      this.drillPanel?.reset(data.drill_request, byPerson);
    } else {
      this.lastResult = { ...first, triage: { ...first.triage, ...(data?.triage || { ai_check: "unavailable" }) } };
    }
    this.renderEvacResult(this.lastResult);
  }

  async runEvalBenchmark() {
    this.switchTab("eval");
    const evalSummary = this._el("evalSummary");
    if (evalSummary) {
      evalSummary.textContent = this.lang === "tr" ? "24 senaryo değerlendiriliyor..." : "Running 24 scenarios...";
    }
    try {
      const res = await fetch("/api/eval");
      const data = await res.json();
      if (!res.ok) {
        return { ok: false, reason: data.error || `HTTP ${res.status}` };
      }
      this.lastEval = data;
      this.renderEvalResult(data);
      return {
        ok: true,
        total: data.total,
        priority_accuracy: data.priority_accuracy,
        p1_recall: data.p1_recall,
        accessibility_compliance_rate: data.accessibility_compliance_rate,
        avg_latency_ms: data.avg_latency_ms,
        p95_latency_ms: data.p95_latency_ms,
        harder_reports_first_run: { total: data.hard.fresh.total, ...data.hard.fresh.first_run },
      };
    } catch (err) {
      const msg = err && err.message ? err.message : "Eval error";
      if (evalSummary) evalSummary.textContent = "Eval error: " + msg;
      return { ok: false, reason: msg };
    }
  }

  checkDispatchPlan(shelterId, expectedVersion) {
    if (!this.lastResult) {
      return { ok: false, reason: "No triage result yet. Run website_run_evacuation_triage first." };
    }
    if (typeof expectedVersion === "number" && expectedVersion !== this.version) {
      return { ok: false, reason: `Stale state version (expected ${expectedVersion}, current ${this.version}). Call website_get_evac_state again.` };
    }
    const { selected_shelter: selected, alternative_shelters: alternatives } = this.lastResult;
    const shelter = [selected, ...alternatives, ...SHELTER_CATALOG].find((s) => s.shelter_id === shelterId);
    if (!shelter) {
      return { ok: false, reason: `Unknown shelter_id: ${shelterId}` };
    }
    return {
      ok: true,
      shelter,
      priority: this.lastResult.triage.priority,
      people_count: this.lastResult.triage.people_count,
      distance_km:
        this.lastResult.selected_shelter?.shelter_id === shelterId
          ? this.lastResult.selected_shelter.distance_km
          : (this.lastResult.alternative_shelters || []).find((a) => a.shelter_id === shelterId)?.distance_km ?? "n/a",
      mode: "dry-run-simulation",
    };
  }

  confirmDispatchPlan(args) {
    const check = this.checkDispatchPlan(args.shelter_id, args.expected_version);
    if (!check.ok) {
      return { ok: false, reason: check.reason };
    }
    this.version += 1;
    const receipt = {
      ok: true,
      receiptId: `DRY-${String(this.confirmedDispatches.length + 1).padStart(4, "0")}`,
      shelter_id: args.shelter_id,
      shelter_name: check.shelter.name,
      passenger_count: args.passenger_count,
      priority: args.priority,
      mode: "dry-run-confirmed",
      version: this.version,
      note: "Recorded in simulation mode (no live emergency vehicle was dispatched).",
    };
    this.confirmedDispatches.push(receipt);
    const statusText = this._el("statusText");
    if (statusText) {
      statusText.textContent = `Confirmed ${receipt.receiptId} → ${receipt.shelter_id} (dry-run)`;
    }
    const receiptBanner = this._el("receiptBanner");
    if (receiptBanner) {
      receiptBanner.hidden = false;
      const ts = new Date().toISOString().replace("T", " ").slice(0, 19) + " UTC";
      receiptBanner.textContent =
        this.lang === "tr"
          ? `Onaylı makbuz ${receipt.receiptId} · ${receipt.shelter_name} (${receipt.shelter_id}) · ${receipt.passenger_count} kişi · dry-run · ${ts}`
          : `Confirmed receipt ${receipt.receiptId} · ${receipt.shelter_name} (${receipt.shelter_id}) · ${receipt.passenger_count} pax · dry-run · ${ts}`;
    }
    return receipt;
  }

  updateModeMeta() {
    const modeMetaLine = this._el("modeMetaLine");
    const bq = Boolean(this.healthInfo && this.healthInfo.bigqueryConfigured);
    const live = Boolean(this.healthInfo && this.healthInfo.liveDispatchEnabled);
    const catalogCount =
      (this.lastResult && this.lastResult.shelter_catalog_count) ||
      (this.healthInfo && this.healthInfo.shelterCatalogCount) ||
      SHELTER_CATALOG.length;
    const countLabel = Number(catalogCount).toLocaleString(this.lang === "tr" ? "tr-TR" : "en-US");
    if (modeMetaLine) {
      if (this.lang === "tr") {
        modeMetaLine.textContent =
          "Mod: " + (live ? "Canlı sevk yetkili" : "Dry-run simülasyon (canlı sevk kilitli)") +
          " · Mesafe: " + (bq ? `BigQuery ST_DISTANCE (${countLabel} AFAD İstanbul alanı)` : "Çevrimdışı Haversine yedek");
      } else {
        modeMetaLine.textContent =
          "Mode: " + (live ? "Live dispatch enabled" : "Dry-run simulation (live dispatch locked)") +
          " · Distance: " + (bq ? `BigQuery ST_DISTANCE (${countLabel} AFAD Istanbul sites)` : "Offline Haversine fallback");
      }
    }
    const sqlTitleEl = typeof document !== "undefined" ? document.querySelector('[data-i18n="sqlTitle"]') : null;
    if (sqlTitleEl) {
      const liveBq = bq || (this.lastResult && this.lastResult.shelter_source === "bigquery");
      if (this.lang === "tr") {
        sqlTitleEl.textContent = liveBq
          ? `Aktif BigQuery GIS SQL (ST_DISTANCE · EU canlı · ${countLabel} satır)`
          : "Referans BigQuery GIS SQL (canlı yol: Çevrimdışı Haversine yedek)";
      } else {
        sqlTitleEl.textContent = liveBq
          ? `Active BigQuery GIS SQL (ST_DISTANCE · EU live · ${countLabel} rows)`
          : "Reference BigQuery GIS SQL (live path: Offline Haversine fallback)";
      }
    }
  }

  applyLang(next) {
    this.lang = next === "tr" ? "tr" : "en";
    if (typeof document === "undefined") return;
    document.documentElement.lang = this.lang;
    document.querySelectorAll(".lang-btn").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-lang") === this.lang);
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (k && I18N[this.lang][k]) el.textContent = I18N[this.lang][k];
    });
    this.updateModeMeta();
    this.drillPanel?.setLang(this.lang);
    if (this.lastEval) this.renderEvalResult(this.lastEval);
    if (this.lastResult) this.renderEvacResult(this.lastResult);
  }

  switchTab(name) {
    if (typeof document === "undefined") return;
    document.querySelectorAll(".tab-btn").forEach((b) => {
      const active = b.getAttribute("data-tab") === name;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", active ? "true" : "false");
    });
    const mapPanel = this._el("panelMap");
    const evalPanel = this._el("panelEval");
    const tracePanel = this._el("panelTrace");
    if (mapPanel) mapPanel.hidden = name !== "map";
    if (evalPanel) evalPanel.hidden = name !== "eval";
    if (tracePanel) tracePanel.hidden = name !== "trace";
  }

  _svgEl(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
    return el;
  }

  _haloText(x, y, text, opts = {}) {
    const attrs = {
      x: Math.round(x * 10) / 10,
      y: Math.round(y * 10) / 10,
      fill: opts.fill || "#111827",
      "font-size": opts.size || 9,
      "font-weight": opts.weight || 600,
      "font-family": opts.family || "ui-monospace, SFMono-Regular, Menlo, monospace",
      "text-anchor": opts.anchor || "start",
      style: "paint-order: stroke; stroke: #ffffff; stroke-width: 3.5px; stroke-linejoin: round;",
    };
    if (opts.letterSpacing) attrs["letter-spacing"] = opts.letterSpacing;
    if (opts.transform) attrs.transform = opts.transform;
    const el = this._svgEl("text", attrs);
    el.textContent = text;
    return el;
  }

  _polyPath(coords, project) {
    return coords
      .map((pt, i) => {
        const p = project(pt[0], pt[1]);
        return `${i === 0 ? "M" : "L"}${p.x} ${p.y}`;
      })
      .join(" ") + " Z";
  }

  renderMap(data) {
    const evacMap = this._el("evacMap");
    const distanceMethodLine = this._el("distanceMethodLine");
    if (!evacMap) return;
    while (evacMap.firstChild) evacMap.removeChild(evacMap.firstChild);

    const triage = data.triage;
    const selected = data.selected_shelter;
    const alternatives = Array.isArray(data.alternative_shelters) ? data.alternative_shelters : [];
    const allShelters = [selected].concat(alternatives).filter(Boolean);

    const pts = [{ lat: triage.lat, lng: triage.lng }].concat(allShelters.map((s) => ({ lat: s.lat, lng: s.lng })));
    let minLat = Math.min(...pts.map((p) => p.lat));
    let maxLat = Math.max(...pts.map((p) => p.lat));
    let minLng = Math.min(...pts.map((p) => p.lng));
    let maxLng = Math.max(...pts.map((p) => p.lng));
    const padLat = Math.max(0.015, (maxLat - minLat) * 0.30);
    const padLng = Math.max(0.022, (maxLng - minLng) * 0.32);
    minLat -= padLat;
    maxLat += padLat;
    minLng -= padLng;
    maxLng += padLng;

    const W = 360;
    const H = 220;
    const project = (lat, lng) => ({
      x: Math.round((32 + ((lng - minLng) / Math.max(0.001, maxLng - minLng)) * (W - 64)) * 10) / 10,
      y: Math.round((H - 28 - ((lat - minLat) / Math.max(0.001, maxLat - minLat)) * (H - 56)) * 10) / 10,
    });

    // Clip path keeping coastline polygons & grid inside viewport
    const defs = this._svgEl("defs", {});
    const clip = this._svgEl("clipPath", { id: "mapClip" });
    clip.appendChild(this._svgEl("rect", { x: 0, y: 0, width: W, height: H }));
    defs.appendChild(clip);
    evacMap.appendChild(defs);

    const baseLayer = this._svgEl("g", { "clip-path": "url(#mapClip)" });
    // The coastline below is drawn only for the centre. Elsewhere a plain backdrop avoids showing land as sea.
    const hasCoastline = pts.every((p) => p.lat > 40.94 && p.lat < 41.12 && p.lng > 28.9 && p.lng < 29.18);
    baseLayer.appendChild(this._svgEl("rect", { x: 0, y: 0, width: W, height: H, fill: hasCoastline ? "#eef4f9" : "#ffffff" }));

    // Simplified accurate Istanbul European & Anatolian side coastlines
    const EUROPEAN_SHORE = [
      [41.12, 28.90], [41.12, 29.065], [41.095, 29.055], [41.077, 29.043],
      [41.068, 29.042], [41.057, 29.035], [41.047, 29.026], [41.041, 29.007],
      [41.033, 28.995], [41.024, 28.983], [41.021, 28.972], [41.028, 28.958],
      [41.039, 28.940], [41.035, 28.90],
    ];
    const ANATOLIAN_SHORE = [
      [41.12, 29.082], [41.12, 29.18], [40.94, 29.18], [40.960, 29.060],
      [40.972, 29.036], [40.980, 29.022], [40.991, 29.021], [40.999, 29.019],
      [41.010, 29.011], [41.021, 29.010], [41.027, 29.014], [41.035, 29.029],
      [41.046, 29.040], [41.059, 29.049], [41.073, 29.054], [41.094, 29.066],
    ];
    const HISTORIC_PENINSULA = [
      [41.023, 28.90], [41.023, 28.955], [41.016, 28.973], [41.013, 28.985],
      [41.003, 28.980], [40.995, 28.950], [40.985, 28.90],
    ];

    (hasCoastline ? [EUROPEAN_SHORE, ANATOLIAN_SHORE, HISTORIC_PENINSULA] : []).forEach((poly) => {
      baseLayer.appendChild(this._svgEl("path", {
        d: this._polyPath(poly, project),
        fill: "#ffffff",
        stroke: "#cbd5e1",
        "stroke-width": 1.1,
        "stroke-linejoin": "round",
      }));
    });

    // Light coordinate grid
    for (let i = 1; i <= 3; i += 1) {
      baseLayer.appendChild(this._svgEl("line", { x1: (W / 4) * i, y1: 0, x2: (W / 4) * i, y2: H, stroke: "#e2e8f0", "stroke-width": 0.6, opacity: 0.55 }));
      baseLayer.appendChild(this._svgEl("line", { x1: 0, y1: (H / 4) * i, x2: W, y2: (H / 4) * i, stroke: "#e2e8f0", "stroke-width": 0.6, opacity: 0.55 }));
    }

    // Subtle district & waterway captions (filtered dynamically to prevent overlap with pins or labels)
    const landmarks = [
      { lat: 41.0369, lng: 28.9850, en: "Taksim", tr: "Taksim", water: false },
      { lat: 41.0445, lng: 29.0040, en: "Beşiktaş", tr: "Beşiktaş", water: false },
      { lat: 41.0235, lng: 29.0260, en: "Üsküdar", tr: "Üsküdar", water: false },
      { lat: 40.9920, lng: 29.0370, en: "Kadıköy", tr: "Kadıköy", water: false },
      { lat: 41.0345, lng: 29.0145, en: "BOSPHORUS", tr: "BOĞAZ", water: true },
    ];
    evacMap.appendChild(baseLayer);

    const inc = project(triage.lat, triage.lng);
    const incColor = triage.priority === "P1_LIFE_THREAT" ? "#b91c1c" : triage.priority === "P2_VULNERABLE_EVAC" ? "#b45309" : "#111827";
    const occupied = [{ x: inc.x, y: inc.y }];

    const clampY = (y) => Math.max(15, Math.min(H - 12, y));
    const clampX = (x, anchor) => {
      if (anchor === "end") return Math.max(58, Math.min(W - 8, x));
      if (anchor === "middle") return Math.max(38, Math.min(W - 38, x));
      return Math.max(8, Math.min(W - 62, x));
    };

    const routesLayer = this._svgEl("g", {});
    const labelsLayer = this._svgEl("g", {});
    const shortShelterId = (id) => {
      const s = String(id || "");
      if (s.startsWith("AFAD-34-")) return `AFAD-${s.slice(-4)}`;
      return s.replace("SH-IST-", "#");
    };

    // Alternative shelters (lines + markers + collision-aware labels)
    alternatives.forEach((s, idx) => {
      const sp = project(s.lat, s.lng);
      occupied.push({ x: sp.x, y: sp.y });
      routesLayer.appendChild(this._svgEl("line", { x1: inc.x, y1: inc.y, x2: sp.x, y2: sp.y, stroke: "#94a3b8", "stroke-width": 1, "stroke-dasharray": "3 3" }));
      routesLayer.appendChild(this._svgEl("circle", { cx: sp.x, cy: sp.y, r: 4.2, fill: "#64748b", stroke: "#ffffff", "stroke-width": 1.2 }));

      const anchor = sp.x > W - 102 ? "end" : "start";
      let lx = clampX(anchor === "end" ? sp.x - 8 : sp.x + 8, anchor);
      let ly = clampY(sp.y + (idx === 0 ? 12 : -7));
      for (const o of occupied) {
        if (Math.abs(o.x - lx) < 70 && Math.abs(o.y - ly) < 14) {
          ly = clampY(sp.y < H / 2 ? ly + 15 : ly - 15);
        }
      }
      occupied.push({ x: lx, y: ly });
      const shortTxt = shortShelterId(s.shelter_id) + " " + s.distance_km + " km" + (s.accessible ? " [A]" : "");
      labelsLayer.appendChild(this._haloText(lx, ly, shortTxt, { fill: "#475569", size: 8.1, weight: 500, anchor }));
    });

    // Selected route + collision-free incident/shelter labels
    if (selected) {
      const sel = project(selected.lat, selected.lng);
      occupied.push({ x: sel.x, y: sel.y });
      const dPx = Math.hypot(sel.x - inc.x, sel.y - inc.y);
      routesLayer.appendChild(this._svgEl("line", { x1: inc.x, y1: inc.y, x2: sel.x, y2: sel.y, stroke: "#15803d", "stroke-width": 2.4 }));
      routesLayer.appendChild(this._svgEl("circle", { cx: sel.x, cy: sel.y, r: 9.5, fill: "rgba(21,128,61,0.16)", stroke: "#15803d", "stroke-width": 1.5 }));
      routesLayer.appendChild(this._svgEl("circle", { cx: sel.x, cy: sel.y, r: 4.8, fill: "#15803d", stroke: "#ffffff", "stroke-width": 1.2 }));

      const selText = shortShelterId(selected.shelter_id) + (selected.accessible ? " [A]" : "");
      const incText = triage.priority.split("_")[0] + " (" + triage.people_count + ")";
      const distText = selected.distance_km + " km";

      if (dPx < 40) {
        // Adjacent pins (e.g., Üsküdar -> SH-IST-005 at 0.061 km): fan labels cleanly into 3 quadrants
        const incAnchor = inc.x < 82 ? "start" : "end";
        const incX = clampX(incAnchor === "end" ? inc.x - 13 : inc.x + 13, incAnchor);
        const incY = clampY(inc.y - 6);
        const selAnchor = sel.x > W - 82 ? "end" : "start";
        let selX = clampX(selAnchor === "end" ? sel.x - 13 : sel.x + 13, selAnchor);
        let selY = clampY(sel.y + 18);
        if (occupied.some((o) => Math.abs(o.x - selX) < 58 && Math.abs(o.y - selY) < 13)) {
          selX = clampX(sel.x - 12, "end");
          selY = clampY(sel.y + 17);
        }
        const midX = clampX((inc.x + sel.x) / 2, "middle");
        const midY = clampY(Math.min(inc.y, sel.y) - 18);

        occupied.push({ x: midX, y: midY }, { x: selX, y: selY }, { x: incX, y: incY });
        labelsLayer.appendChild(this._haloText(midX, midY, distText, { fill: "#15803d", size: 9.2, weight: 700, anchor: "middle" }));
        labelsLayer.appendChild(this._haloText(selX, selY, selText, { fill: "#111827", size: 8.8, weight: 700, anchor: selX < sel.x ? "end" : selAnchor }));
        labelsLayer.appendChild(this._haloText(incX, incY, incText, { fill: incColor, size: 8.8, weight: 700, anchor: incAnchor }));
      } else {
        // Separated pins: edge-safe anchors + perpendicular midpoint distance label
        const midX = (inc.x + sel.x) / 2;
        const midY = (inc.y + sel.y) / 2;
        const nx = -(sel.y - inc.y) / dPx;
        const ny = (sel.x - inc.x) / dPx;
        const offSign = ny > 0 ? -1 : 1;
        const dLx = clampX(midX + nx * offSign * 12, "middle");
        const dLy = clampY(midY + ny * offSign * 12);

        const selAnchor = sel.x > W - 88 ? "end" : "start";
        const selX = clampX(selAnchor === "end" ? sel.x - 12 : sel.x + 12, selAnchor);
        const selY = clampY(sel.y + 3);
        const incAnchor = inc.x > W - 88 ? "end" : "start";
        const incX = clampX(incAnchor === "end" ? inc.x - 12 : inc.x + 12, incAnchor);
        const incY = clampY(inc.y + 3);

        occupied.push({ x: dLx, y: dLy }, { x: selX, y: selY }, { x: incX, y: incY });
        labelsLayer.appendChild(this._haloText(dLx, dLy, distText, { fill: "#15803d", size: 9.2, weight: 700, anchor: "middle" }));
        labelsLayer.appendChild(this._haloText(selX, selY, selText, { fill: "#111827", size: 8.8, weight: 700, anchor: selAnchor }));
        labelsLayer.appendChild(this._haloText(incX, incY, incText, { fill: incColor, size: 8.8, weight: 700, anchor: incAnchor }));
      }
    }

    // Draw only landmarks that have clear breathing room from every pin & pin label
    landmarks.forEach((lm) => {
      const lp = project(lm.lat, lm.lng);
      if (lp.x < 30 || lp.x > W - 30 || lp.y < 22 || lp.y > H - 22) return;
      const collides = occupied.some((o) => Math.abs(o.x - lp.x) < 52 && Math.abs(o.y - lp.y) < 19);
      if (collides) return;
      const el = this._svgEl("text", {
        x: lp.x,
        y: lp.y,
        fill: lm.water ? "#64748b" : "#94a3b8",
        "font-size": lm.water ? 7.2 : 8,
        "font-weight": lm.water ? 600 : 500,
        "font-family": "system-ui, -apple-system, sans-serif",
        "text-anchor": "middle",
        "letter-spacing": lm.water ? "0.14em" : "0.02em",
        opacity: lm.water ? 0.72 : 0.85,
      });
      el.textContent = this.lang === "tr" ? lm.tr : lm.en;
      baseLayer.appendChild(el);
    });

    // Incident marker drawn on top of routes
    routesLayer.appendChild(this._svgEl("circle", { cx: inc.x, cy: inc.y, r: 10, fill: "rgba(185,28,28,0.14)", stroke: incColor, "stroke-width": 1.6 }));
    routesLayer.appendChild(this._svgEl("circle", { cx: inc.x, cy: inc.y, r: 4.5, fill: incColor, stroke: "#ffffff", "stroke-width": 1.2 }));

    // Accurate 1 km metric scale bar (bottom-left)
    const midLat = (minLat + maxLat) / 2;
    const kmPerDegLng = 111.32 * Math.cos((midLat * Math.PI) / 180);
    const p0 = project(midLat, minLng);
    const p1 = project(midLat, minLng + 1 / Math.max(1, kmPerDegLng));
    const px1km = Math.max(18, Math.min(84, Math.abs(p1.x - p0.x)));
    const sx = 12;
    const sy = H - 10;
    const hud = this._svgEl("g", {});
    hud.appendChild(this._svgEl("line", { x1: sx, y1: sy, x2: sx + px1km, y2: sy, stroke: "#475569", "stroke-width": 1.5 }));
    hud.appendChild(this._svgEl("line", { x1: sx, y1: sy - 3, x2: sx, y2: sy + 2, stroke: "#475569", "stroke-width": 1.5 }));
    hud.appendChild(this._svgEl("line", { x1: sx + px1km, y1: sy - 3, x2: sx + px1km, y2: sy + 2, stroke: "#475569", "stroke-width": 1.5 }));
    hud.appendChild(this._haloText(sx + px1km + 5, sy + 2.5, "1 km", { fill: "#475569", size: 7.5, weight: 600, anchor: "start" }));

    // Minimal N ↑ compass (top-right)
    hud.appendChild(this._haloText(W - 14, 15, "N", { fill: "#475569", size: 8, weight: 700, anchor: "middle" }));
    hud.appendChild(this._svgEl("line", { x1: W - 14, y1: 18, x2: W - 14, y2: 29, stroke: "#475569", "stroke-width": 1.3 }));
    hud.appendChild(this._svgEl("path", { d: `M${W - 17} 21 L${W - 14} 17 L${W - 11} 21`, fill: "none", stroke: "#475569", "stroke-width": 1.3 }));

    evacMap.appendChild(routesLayer);
    evacMap.appendChild(labelsLayer);
    evacMap.appendChild(hud);

    if (distanceMethodLine) {
      const catalogCount = data.shelter_catalog_count || (this.healthInfo && this.healthInfo.shelterCatalogCount) || SHELTER_CATALOG.length;
      const countLabel = Number(catalogCount).toLocaleString(this.lang === "tr" ? "tr-TR" : "en-US");
      const methodText = data.shelter_source === "bigquery" ? `BigQuery ST_DISTANCE · ${countLabel} sites` : "Offline Haversine fallback";
      distanceMethodLine.textContent = (this.lang === "tr" ? "Yöntem: " : "Method: ") + methodText;
    }
  }

  renderEvacResult(data) {
    const traceBox = this._el("traceBox");
    if (!traceBox) return;
    traceBox.hidden = false;
    const p = data.triage.priority;
    const callLine = this._el("callLine");
    if (callLine) {
      callLine.hidden = !data.dispatch.call_112;
      callLine.textContent = data.dispatch.call_112 ? I18N[this.lang].call112 : "";
    }
    const banner = this._el("decisionBanner");
    if (banner) {
      banner.className = p === "P1_LIFE_THREAT" ? "decision-banner p1" : p === "P2_VULNERABLE_EVAC" ? "decision-banner p2" : "decision-banner";
      const method = data.shelter_source === "bigquery" ? "BigQuery ST_DISTANCE" : "offline-haversine";
      const text = I18N[this.lang];
      const accLabel = text.access[data.selected_shelter.accessibility];
      banner.textContent =
        this.lang === "tr"
          ? `${p.split("_")[0]} → ${data.triage.people_count} kişiyi ${data.selected_shelter.name} (${data.selected_shelter.distance_km} km, ${accLabel}) alanına yönlendir · ${method}`
          : `${p.split("_")[0]} → Route ${data.triage.people_count} people to ${data.selected_shelter.name} (${data.selected_shelter.distance_km} km, ${accLabel}) · ${method}`;
      if (data.dispatch.call_112) {
        const area = `${data.selected_shelter.name} (${data.selected_shelter.distance_km} km, ${accLabel})`;
        banner.textContent =
          this.lang === "tr"
            ? `P1 → ${data.triage.people_count} kişi için kurtarma ekibi gerekli. Yürüyebilenler için en yakın alan: ${area} · ${method}`
            : `P1 → Rescue team needed for ${data.triage.people_count} people. Nearest area for anyone who can walk: ${area} · ${method}`;
      }
      const places = data.triage.places_mentioned || [];
      if (data.triage.location_recognized === false && places.length > 1) {
        const names = places.join(", ");
        banner.textContent =
          this.lang === "tr"
            ? `${p.split("_")[0]} → Birden fazla yer adı geçiyor (${names}). Hangisinde olduğunuzu yazın ya da koordinat ekleyin. Haritadaki Taksim yalnız yer tutucudur, yönlendirme için kullanmayın.`
            : `${p.split("_")[0]} → More than one place mentioned (${names}). Say which one you are in or add coordinates. Taksim on the map is only a placeholder, do not route to it.`;
      } else if (data.triage.location_recognized === false) {
        banner.textContent =
          this.lang === "tr"
            ? `${p.split("_")[0]} → Konum anlaşılamadı. İlçe adı ya da koordinat ekleyin. Haritadaki Taksim yalnız yer tutucudur, yönlendirme için kullanmayın.`
            : `${p.split("_")[0]} → Location not recognised. Add a district or coordinates. Taksim on the map is only a placeholder, do not route to it.`;
      }
      const counts = data.triage.people_counts_mentioned || [];
      if (data.triage.people_count > Math.max(1, ...counts)) {
        banner.textContent +=
          this.lang === "tr"
            ? ` · Birden fazla grup geçiyor, toplam ${data.triage.people_count} kişi sayıldı. Toplamı teyit edin.`
            : ` · Several groups of people mentioned, added up to ${data.triage.people_count}. Confirm the total.`;
      } else if (counts.length > 1) {
        banner.textContent +=
          this.lang === "tr"
            ? ` · Birden fazla kişi sayısı geçiyor (${counts.join(", ")}), en yükseği alındı. Toplamı teyit edin.`
            : ` · More than one number of people mentioned (${counts.join(", ")}), the highest is used. Confirm the total.`;
      }
      if (data.accessibility_unverified && data.triage.location_recognized) banner.textContent += ` · ${text.accessUnverified}`;
      const ai = data.triage.ai_check;
      if (data.triage.ai_raised) banner.textContent += ` · ${text.aiRaised}`;
      if (ai === "pending") banner.textContent += ` · ${text.aiPending}`;
      if (ai === "unavailable" || ai === "limit_reached") banner.textContent += ` · ${text.aiFailed}`;
      if (data.triage.confirm_no_danger) banner.textContent += ` · ${text.noDanger}`;
    }

    const setTxt = (id, v) => {
      const el = this._el(id);
      if (el) el.textContent = v;
    };
    setTxt("triageOut", p.split("_")[0] + " · " + data.triage.people_count + "p");
    setTxt("triageMs", " (" + data.trace.triage_ms + " ms)");
    setTxt("shelterOut", data.selected_shelter.shelter_id + " · " + data.selected_shelter.distance_km + " km");
    setTxt("shelterMs", " (" + data.trace.shelter_ms + " ms)");
    setTxt("dispatchOut", data.dispatch.held ? (this.lang === "tr" ? "bekletildi" : "held") : I18N[this.lang].dispatch[data.dispatch.team]);
    setTxt("dispatchMs", " (" + data.trace.dispatch_ms + " ms)");

    const altList = this._el("altList");
    if (altList) {
      altList.replaceChildren();
      [data.selected_shelter].concat(data.alternative_shelters || []).forEach((s, idx) => {
        if (!s) return;
        const li = document.createElement("li");
        const left = document.createElement("span");
        left.textContent = (idx === 0 ? "★ " : "") + s.name + (s.accessible ? " [A]" : "");
        const right = document.createElement("span");
        right.className = "muted";
        right.textContent = `${s.distance_km} km · cap ${s.capacity}`;
        li.appendChild(left);
        li.appendChild(right);
        altList.appendChild(li);
      });
    }

    setTxt("sqlOut", data.bigquery_sql);
    setTxt("payloadOut", JSON.stringify({ triage: data.triage, selected_shelter: data.selected_shelter, dispatch: data.dispatch }, null, 2));
    this.updateModeMeta();
    this.renderMap(data);
  }

  renderEvalResult(data) {
    const evalSummary = this._el("evalSummary");
    const evalTable = this._el("evalTable");
    const evalBody = evalTable ? evalTable.querySelector("tbody") : null;
    if (!evalSummary || !evalTable || !evalBody) return;
    const passed = data.results.filter((r) => r.priority_ok && r.accessible_ok).length;
    evalSummary.textContent =
      this.lang === "tr"
        ? `Deterministik test seti: ${passed}/${data.total} geçti · P1 yakalama %${(data.p1_recall * 100).toFixed(0)} · erişilebilir %${(data.accessibility_compliance_rate * 100).toFixed(0)} · ort ${data.avg_latency_ms}ms (p95 ${data.p95_latency_ms}ms)`
        : `Deterministic fixture: ${passed}/${data.total} passed · P1 recall ${(data.p1_recall * 100).toFixed(0)}% · accessible ${(data.accessibility_compliance_rate * 100).toFixed(0)}% · avg ${data.avg_latency_ms}ms (p95 ${data.p95_latency_ms}ms)`;
    const evalHard = this._el("evalHard");
    if (evalHard && data.hard) {
      const percent = (value) => (value * 100).toFixed(0);
      const { fresh } = data.hard;
      evalHard.hidden = false;
      evalHard.textContent =
        this.lang === "tr"
          ? `Kod bittikten sonra yazılan ${fresh.total} zor ihbarda ilk deneme: öncelik doğru %${percent(fresh.first_run.priority_accuracy)}, hayati tehlikeyi tanıma %${percent(fresh.first_run.p1_recall)}. Tanımadığı tehlikelerin hepsini görevliye sordurdu; tehlike olmayan ihbarların %${percent(fresh.first_run.asked_without_danger)} kadarını da sordurdu. Aşağıdaki kolay set gerçek başarıyı göstermez.`
          : `First run on ${fresh.total} harder reports written after the code was finished: priority right ${percent(fresh.first_run.priority_accuracy)}%, life threats recognised ${percent(fresh.first_run.p1_recall)}%. It asked a person to check every one it missed, and also ${percent(fresh.first_run.asked_without_danger)}% of the reports with no danger. The easy set below does not show real-world accuracy.`;
    }
    evalBody.replaceChildren();
    data.results.forEach((r) => {
      const tr = document.createElement("tr");
      const okAll = r.priority_ok && r.accessible_ok;
      const cells = [
        r.id,
        r.expected_priority.replace("_LIFE_THREAT", "").replace("_VULNERABLE_EVAC", "").replace("_GENERAL_EVAC", ""),
        r.got_priority.replace("_LIFE_THREAT", "").replace("_VULNERABLE_EVAC", "").replace("_GENERAL_EVAC", ""),
        r.selected_shelter.replace("SH-IST-", "#"),
        r.accessible_ok ? "OK" : "FAIL",
        String(r.latency_ms),
        okAll ? "PASS" : "FAIL",
      ];
      cells.forEach((val, idx) => {
        const td = document.createElement("td");
        td.textContent = val;
        if (idx === 2) td.className = r.priority_ok ? "ok" : "err";
        if (idx === 4) td.className = r.accessible_ok ? "ok" : "err";
        if (idx === 6) td.className = okAll ? "ok" : "err";
        tr.appendChild(td);
      });
      evalBody.appendChild(tr);
    });
    evalTable.hidden = false;
  }

  mount() {
    if (this.mounted || typeof document === "undefined") return;
    this.mounted = true;
    const drillRoot = this._el("drillPanel");
    if (drillRoot) this.drillPanel = new DrillPanel(drillRoot);

    document.querySelectorAll(".preset").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = this._el("reportInput");
        if (input) input.value = btn.getAttribute("data-text") || "";
        this.switchTab("map");
        this.runEvacuationTriage(input ? input.value : "", true);
      });
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => this.applyLang(btn.getAttribute("data-lang")));
    });
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => this.switchTab(btn.getAttribute("data-tab")));
    });
    this._el("runBtn")?.addEventListener("click", () => {
      this.runEvacuationTriage(this._el("reportInput")?.value || "", true);
    });
    this._el("evalBtn")?.addEventListener("click", () => {
      this.runEvalBenchmark();
    });

    fetch("/health")
      .then((r) => r.json())
      .then((h) => {
        this.healthInfo = h;
        const aiNotice = this._el("aiNotice");
        if (aiNotice) aiNotice.hidden = !h.aiTriage;
        this.drillPanel?.setDesk(h.drillDeskUrl);
        this.updateModeMeta();
      })
      .catch(() => {});

    this.runEvacuationTriage(this._el("reportInput")?.value || "");
  }
}

export const EvacApp = {
  SHELTERS: SHELTER_CATALOG,
  page: new EvacPageController(),
};

if (typeof document !== "undefined") {
  EvacApp.page.mount();
}
