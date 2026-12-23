// Public read-only actions shared by AfetTelsiz / EvacDispatch ADK with partner agent sites.
const PUBLIC_SHELTERS = [
  { shelter_id: "SH-IST-001", name: "Taksim Gezi Parkı Toplanma Alanı", district: "Beyoğlu", side: "europe", lat: 41.0383, lng: 28.9870, capacity: 3500, accessible: true },
  { shelter_id: "SH-IST-002", name: "Kadıköy Yoğurtçu Parkı Toplanma Alanı", district: "Kadıköy", side: "anatolia", lat: 40.9855, lng: 29.0372, capacity: 2800, accessible: true },
  { shelter_id: "SH-IST-003", name: "Beşiktaş Abbasağa Parkı Toplanma Alanı", district: "Beşiktaş", side: "europe", lat: 41.0468, lng: 29.0079, capacity: 1900, accessible: true },
  { shelter_id: "SH-IST-004", name: "Maçka Demokrasi Parkı Toplanma Alanı", district: "Şişli", side: "europe", lat: 41.0445, lng: 28.9942, capacity: 4200, accessible: true },
  { shelter_id: "SH-IST-005", name: "Üsküdar Meydanı Açık Alan", district: "Üsküdar", side: "anatolia", lat: 41.0260, lng: 29.0155, capacity: 2200, accessible: false },
  { shelter_id: "SH-IST-006", name: "Üsküdar Fethi Paşa Korusu Toplanma Alanı", district: "Üsküdar", side: "anatolia", lat: 41.0312, lng: 29.0248, capacity: 2400, accessible: true },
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
      description: "Read the live 15-scenario TR/EN evacuation safety evaluation metrics. Changes nothing.",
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
        };
      },
    });
  }
}

export const registerActions = BridgeActions.registerActions;
