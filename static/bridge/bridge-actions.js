// Public read-only actions shared by AfetTelsiz / EvacDispatch ADK with partner agent sites.
const PUBLIC_SHELTERS = [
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

class BridgeActions {
  static EVERY_SITE = ["*"];

  static registerActions(actions) {
    actions.register({
      name: "get_evac_state",
      description: "Read the public Istanbul assembly shelter catalog and live service health metadata. Changes nothing.",
      effect: "read",
      availability: "bridge",
      callerOrigins: BridgeActions.EVERY_SITE,
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: async () => {
        let health = null;
        try {
          const r = await fetch("/health");
          if (r.ok) health = await r.json();
        } catch (_) {}
        return {
          mode: "dry-run-simulation",
          distanceEngine: health?.distanceEngine || "offline-haversine-fallback",
          shelters: PUBLIC_SHELTERS,
        };
      },
    });

    actions.register({
      name: "run_eval_benchmark",
      description: "Read the live 24-scenario TR/EN evacuation safety evaluation metrics. Changes nothing.",
      effect: "read",
      availability: "bridge",
      callerOrigins: BridgeActions.EVERY_SITE,
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: async () => {
        const r = await fetch("/api/eval");
        if (!r.ok) return { ok: false, reason: `HTTP ${r.status}` };
        const data = await r.json();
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
      },
    });
  }
}

export const registerActions = BridgeActions.registerActions;
