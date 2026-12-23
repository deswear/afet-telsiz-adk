// AfetTelsiz / EvacDispatch ADK page module.
// Exports EvacApp.page so both the manual UI and Open Agentic Web site actions share one state & logic.

const SHELTER_CATALOG = [
  { shelter_id: "SH-IST-001", name: "Taksim Gezi Parki Toplanma Alani", district: "Beyoglu", lat: 41.0383, lng: 28.9870, capacity: 3500, accessible: true },
  { shelter_id: "SH-IST-002", name: "Kadikoy Yogurtcu Parki Toplanma Alani", district: "Kadikoy", lat: 40.9855, lng: 29.0372, capacity: 2800, accessible: true },
  { shelter_id: "SH-IST-003", name: "Besiktas Abbasaga Parki Toplanma Alani", district: "Besiktas", lat: 41.0468, lng: 29.0079, capacity: 1900, accessible: true },
  { shelter_id: "SH-IST-004", name: "Macka Demokrasi Parki Toplanma Alani", district: "Sisli", lat: 41.0445, lng: 28.9942, capacity: 4200, accessible: true },
  { shelter_id: "SH-IST-005", name: "Uskudar Meydani Acik Alan", district: "Uskudar", lat: 41.0260, lng: 29.0155, capacity: 2200, accessible: false },
];

const I18N = {
  en: {
    secScenarios: "1. One-Click Emergency Scenarios",
    secReport: "2. Incident Report",
    btnRun: "Run 3-Agent Pipeline",
    btnEval: "Run 15-Scenario Eval",
    secAlternatives: "Ranked Assembly Shelters",
    tabMap: "Map",
    tabEval: "Eval (15)",
    tabTrace: "Technical Trace",
    legIncident: "Incident",
    legSelected: "Selected shelter",
    legAlt: "Alternative",
    evalPending: 'Not run yet. Click "Run 15-Scenario Eval".',
    thExp: "Expected",
    thGot: "Actual",
    thShelter: "Shelter",
    thAcc: "Access",
    thStatus: "Status",
    sqlTitle: "BigQuery GIS Query (ST_DISTANCE)",
    jsonTitle: "Dispatch Payload (dry-run JSON)",
    ready: "Ready",
    running: "Running...",
  },
  tr: {
    secScenarios: "1. Tek Tık Afet Senaryoları",
    secReport: "2. İhbar Metni",
    btnRun: "3-Ajan Hattını Çalıştır",
    btnEval: "15 Senaryo Eval Çalıştır",
    secAlternatives: "Sıralanan Toplanma Alanları",
    tabMap: "Harita",
    tabEval: "Eval (15)",
    tabTrace: "Teknik İz",
    legIncident: "Olay",
    legSelected: "Seçilen sığınak",
    legAlt: "Alternatif",
    evalPending: 'Henüz çalıştırılmadı. "15 Senaryo Eval Çalıştır" düğmesine basın.',
    thExp: "Beklenen",
    thGot: "Çıktı",
    thShelter: "Sığınak",
    thAcc: "Eriş.",
    thStatus: "Durum",
    sqlTitle: "BigQuery GIS Sorgusu (ST_DISTANCE)",
    jsonTitle: "Sevk Çıktısı (dry-run JSON)",
    ready: "Hazır",
    running: "Çalıştırılıyor...",
  },
};

function shelterIds() {
  return SHELTER_CATALOG.map((s) => s.shelter_id);
}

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

  async runEvacuationTriage(reportText) {
    const cleaned = String(reportText || "").trim();
    if (!cleaned) {
      return { ok: false, reason: "report_text must not be empty", field: "report_text" };
    }
    const input = this._el("reportInput");
    const statusText = this._el("statusText");
    if (input) input.value = cleaned;
    if (statusText) statusText.textContent = I18N[this.lang].running;

    try {
      const res = await fetch("/api/evacuate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report_text: cleaned, dry_run: true }),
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
      if (statusText) statusText.textContent = `${data.trace.total_ms} ms`;
      return {
        ok: true,
        version: this.version,
        triage: data.triage,
        selected_shelter: data.selected_shelter,
        alternative_shelters: data.alternative_shelters,
        shelter_source: data.shelter_source,
        trace: data.trace,
      };
    } catch (err) {
      const msg = err && err.message ? err.message : "Network error";
      if (statusText) statusText.textContent = "Error: " + msg;
      return { ok: false, reason: msg };
    }
  }

  async runEvalBenchmark() {
    this.switchTab("eval");
    const evalSummary = this._el("evalSummary");
    if (evalSummary) {
      evalSummary.textContent = this.lang === "tr" ? "15 senaryo değerlendiriliyor..." : "Running 15 scenarios...";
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
    const shelter = SHELTER_CATALOG.find((s) => s.shelter_id === shelterId);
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
    return receipt;
  }

  updateModeMeta() {
    const modeMetaLine = this._el("modeMetaLine");
    if (!modeMetaLine) return;
    const bq = Boolean(this.healthInfo && this.healthInfo.bigqueryConfigured);
    const live = Boolean(this.healthInfo && this.healthInfo.liveDispatchEnabled);
    if (this.lang === "tr") {
      modeMetaLine.textContent =
        "Mod: " + (live ? "Canlı sevk yetkili" : "Dry-run simülasyon (canlı sevk kilitli)") +
        " · Mesafe: " + (bq ? "BigQuery ST_DISTANCE" : "Çevrimdışı Haversine yedek");
    } else {
      modeMetaLine.textContent =
        "Mode: " + (live ? "Live dispatch enabled" : "Dry-run simulation (live dispatch locked)") +
        " · Distance: " + (bq ? "BigQuery ST_DISTANCE" : "Offline Haversine fallback");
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
    const padLat = Math.max(0.012, (maxLat - minLat) * 0.25);
    const padLng = Math.max(0.018, (maxLng - minLng) * 0.25);
    minLat -= padLat;
    maxLat += padLat;
    minLng -= padLng;
    maxLng += padLng;

    const W = 360;
    const H = 220;
    const project = (lat, lng) => ({
      x: Math.round((28 + ((lng - minLng) / Math.max(0.001, maxLng - minLng)) * (W - 56)) * 10) / 10,
      y: Math.round((H - 24 - ((lat - minLat) / Math.max(0.001, maxLat - minLat)) * (H - 48)) * 10) / 10,
    });

    for (let i = 1; i <= 3; i += 1) {
      evacMap.appendChild(this._svgEl("line", { x1: (W / 4) * i, y1: 0, x2: (W / 4) * i, y2: H, stroke: "#eef0f3", "stroke-width": 1 }));
      evacMap.appendChild(this._svgEl("line", { x1: 0, y1: (H / 4) * i, x2: W, y2: (H / 4) * i, stroke: "#eef0f3", "stroke-width": 1 }));
    }

    const inc = project(triage.lat, triage.lng);
    const incColor = triage.priority === "P1_LIFE_THREAT" ? "#b91c1c" : triage.priority === "P2_VULNERABLE_EVAC" ? "#b45309" : "#111827";

    alternatives.forEach((s) => {
      const sp = project(s.lat, s.lng);
      evacMap.appendChild(this._svgEl("line", { x1: inc.x, y1: inc.y, x2: sp.x, y2: sp.y, stroke: "#cbd5e1", "stroke-width": 1, "stroke-dasharray": "3 3" }));
      evacMap.appendChild(this._svgEl("circle", { cx: sp.x, cy: sp.y, r: 4.5, fill: "#6b7280" }));
      const lbl = this._svgEl("text", { x: sp.x + 7, y: sp.y + 3, fill: "#5b6472", "font-size": 8.5, "font-family": "ui-monospace, monospace" });
      lbl.textContent = s.shelter_id.replace("SH-IST-", "#") + " " + s.distance_km + "km" + (s.accessible ? " [A]" : "");
      evacMap.appendChild(lbl);
    });

    if (selected) {
      const sel = project(selected.lat, selected.lng);
      evacMap.appendChild(this._svgEl("line", { x1: inc.x, y1: inc.y, x2: sel.x, y2: sel.y, stroke: "#15803d", "stroke-width": 2.2 }));
      evacMap.appendChild(this._svgEl("circle", { cx: sel.x, cy: sel.y, r: 9.5, fill: "rgba(21,128,61,0.14)", stroke: "#15803d", "stroke-width": 1.5 }));
      evacMap.appendChild(this._svgEl("circle", { cx: sel.x, cy: sel.y, r: 5, fill: "#15803d" }));
      const distTxt = this._svgEl("text", { x: (inc.x + sel.x) / 2, y: (inc.y + sel.y) / 2 - 5, fill: "#15803d", "font-size": 9.5, "font-weight": 700, "text-anchor": "middle", "font-family": "ui-monospace, monospace" });
      distTxt.textContent = selected.distance_km + " km";
      evacMap.appendChild(distTxt);
      const sLbl = this._svgEl("text", { x: sel.x + 11, y: sel.y + 3, fill: "#111827", "font-size": 9, "font-weight": 700, "font-family": "ui-monospace, monospace" });
      sLbl.textContent = selected.shelter_id.replace("SH-IST-", "#") + (selected.accessible ? " [A]" : "");
      evacMap.appendChild(sLbl);
    }

    evacMap.appendChild(this._svgEl("circle", { cx: inc.x, cy: inc.y, r: 10, fill: "rgba(185,28,28,0.12)", stroke: incColor, "stroke-width": 1.5 }));
    evacMap.appendChild(this._svgEl("circle", { cx: inc.x, cy: inc.y, r: 4.5, fill: incColor }));
    const incLbl = this._svgEl("text", { x: inc.x + 12, y: inc.y + 3, fill: incColor, "font-size": 9, "font-weight": 700, "font-family": "ui-monospace, monospace" });
    incLbl.textContent = triage.priority.split("_")[0] + " (" + triage.people_count + ")";
    evacMap.appendChild(incLbl);

    if (distanceMethodLine) {
      const methodText = data.shelter_source === "bigquery" ? "BigQuery ST_DISTANCE" : "Offline Haversine fallback";
      distanceMethodLine.textContent = (this.lang === "tr" ? "Yöntem: " : "Method: ") + methodText;
    }
  }

  renderEvacResult(data) {
    const traceBox = this._el("traceBox");
    if (!traceBox) return;
    traceBox.hidden = false;
    const p = data.triage.priority;
    const banner = this._el("decisionBanner");
    if (banner) {
      banner.className = p === "P1_LIFE_THREAT" ? "decision-banner p1" : p === "P2_VULNERABLE_EVAC" ? "decision-banner p2" : "decision-banner";
      const method = data.shelter_source === "bigquery" ? "BigQuery ST_DISTANCE" : "offline-haversine";
      const accLabel = data.selected_shelter.accessible ? (this.lang === "tr" ? "erişilebilir" : "accessible") : this.lang === "tr" ? "standart" : "standard";
      banner.textContent =
        this.lang === "tr"
          ? `${p.split("_")[0]} → ${data.triage.people_count} kişiyi ${data.selected_shelter.name} (${data.selected_shelter.distance_km} km, ${accLabel}) alanına yönlendir · ${method}`
          : `${p.split("_")[0]} → Route ${data.triage.people_count} people to ${data.selected_shelter.name} (${data.selected_shelter.distance_km} km, ${accLabel}) · ${method}`;
    }

    const setTxt = (id, v) => {
      const el = this._el(id);
      if (el) el.textContent = v;
    };
    setTxt("triageOut", p.split("_")[0] + " · " + data.triage.people_count + "p");
    setTxt("triageMs", " (" + data.trace.triage_ms + " ms)");
    setTxt("shelterOut", data.selected_shelter.shelter_id + " · " + data.selected_shelter.distance_km + " km");
    setTxt("shelterMs", " (" + data.trace.shelter_ms + " ms)");
    setTxt("dispatchOut", data.dispatch.sos_payload ? "SOS + nearest" : "nearest");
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
    this.renderMap(data);
  }

  renderEvalResult(data) {
    const evalSummary = this._el("evalSummary");
    const evalTable = this._el("evalTable");
    const evalBody = evalTable ? evalTable.querySelector("tbody") : null;
    if (!evalSummary || !evalTable || !evalBody) return;
    const passed = data.results.filter((r) => r.priority_ok && r.accessible_ok).length;
    evalSummary.textContent =
      `${passed}/${data.total} passed · P1 recall ${(data.p1_recall * 100).toFixed(0)}% · ` +
      `accessible ${(data.accessibility_compliance_rate * 100).toFixed(0)}% · ` +
      `avg ${data.avg_latency_ms} ms / p95 ${data.p95_latency_ms} ms`;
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

    document.querySelectorAll(".preset").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = this._el("reportInput");
        if (input) input.value = btn.getAttribute("data-text") || "";
        this.switchTab("map");
        this.runEvacuationTriage(input ? input.value : "");
      });
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => this.applyLang(btn.getAttribute("data-lang")));
    });
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => this.switchTab(btn.getAttribute("data-tab")));
    });
    this._el("runBtn")?.addEventListener("click", () => {
      this.runEvacuationTriage(this._el("reportInput")?.value || "");
    });
    this._el("evalBtn")?.addEventListener("click", () => {
      this.runEvalBenchmark();
    });

    fetch("/health")
      .then((r) => r.json())
      .then((h) => {
        this.healthInfo = h;
        this.updateModeMeta();
      })
      .catch(() => {});

    this.runEvacuationTriage(this._el("reportInput")?.value || "");
  }
}

export const EvacApp = {
  SHELTERS: SHELTER_CATALOG,
  shelterIds,
  page: new EvacPageController(),
};

if (typeof document !== "undefined") {
  EvacApp.page.mount();
}
