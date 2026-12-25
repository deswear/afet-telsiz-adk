from __future__ import annotations

import json
import math
import time
from typing import Any

from agent import run_evacuation_pipeline

BENCHMARK_SCENARIOS: list[dict[str, Any]] = [
    # 5 x P1_LIFE_THREAT (TR + EN)
    {
        "id": "P1-01",
        "text": "Kadikoy Iskele onunde enkaz altinda 3 yarali var acil yardim",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "P1-02",
        "text": "Taksim Istiklal Caddesi trafik kazasi, 2 kisi kanamali ambulans lazim",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "P1-03",
        "text": "Besiktas apartmaninda yangin cikti 4 kisi mahsur kaldi",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "P1-04",
        "text": "Collapsed building in Uskudar, 2 people trapped and injured, send help",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "P1-05",
        "text": "Macka 41.0445, 28.9942 kalp krizi geciren hasta var hayati tehlike",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    # 5 x P2_VULNERABLE_EVAC (TR + EN)
    {
        "id": "P2-01",
        "text": "Uskudar meydaninda 2 engelli ve yasli vatandas tahliye bekliyor",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
    {
        "id": "P2-02",
        "text": "Besiktas bolgesinde tekerlekli sandalyeli 1 kisi guvenli alana gitmek istiyor",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
    {
        "id": "P2-03",
        "text": "Kadikoy 40.9901, 29.0292 hamile yolcu ve 2 cocuk icin tahliye araci",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
    {
        "id": "P2-04",
        "text": "Elderly resident with mobility needs in Uskudar needs evacuation transport",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
    {
        "id": "P2-05",
        "text": "Sisli cevresinde 3 bebek ve aile icin erisilebilir toplanma alani lazim",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
    # 5 x P3_GENERAL_EVAC (TR + EN)
    {
        "id": "P3-01",
        "text": "Taksim meydaninda 4 kisi toplanma alanina ulasmak istiyor",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "P3-02",
        "text": "Galata bolgesinde 2 kisi icin genel tahliye yonlendirmesi",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "P3-03",
        "text": "Kadikoy tarafinda 5 kisi acik alana gitmek istiyor",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "P3-04",
        "text": "Requesting standard evacuation pickup for 3 adults near Macka park",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "P3-05",
        "text": "Uskudar bolgesinde 2 kisi icin en yakin toplanma noktasi",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    # 9 x regressions: Turkish suffixes, missing English words, negation, outer districts
    {
        "id": "REG-01",
        "text": "Kadıköy'de binada enkazın altında kalanlar var",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-02",
        "text": "Kartal'da yaralılar var, bina çöktü",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-03",
        "text": "Pendik'te göçükte 3 kişiyiz",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-04",
        "text": "People are buried under rubble in Kartal",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-05",
        "text": "Tuzla'da 2 kişi enkaz altında",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-06",
        "text": "No fire truck has arrived, building burning in Esenyurt",
        "expected_priority": "P1_LIFE_THREAT",
        "expect_accessible": False,
    },
    {
        "id": "REG-07",
        "text": "No fire here, 2 adults near Taksim need directions",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "REG-08",
        "text": "Silivri'de 5 kişi toplanma alanı arıyor",
        "expected_priority": "P3_GENERAL_EVAC",
        "expect_accessible": False,
    },
    {
        "id": "REG-09",
        "text": "My grandmother uses a wheelchair, we are in Kadikoy",
        "expected_priority": "P2_VULNERABLE_EVAC",
        "expect_accessible": True,
    },
]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(len(ordered) * pct) - 1))
    return round(ordered[idx], 3)


def run_benchmark() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    correct_priority = 0
    p1_total = 0
    p1_recalled = 0
    acc_total = 0
    acc_compliant = 0

    for sc in BENCHMARK_SCENARIOS:
        t0 = time.perf_counter()
        out = run_evacuation_pipeline(sc["text"], dry_run=True)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        latencies.append(elapsed_ms)

        got_priority = out["triage"]["priority"]
        shelter = out["selected_shelter"]
        priority_ok = got_priority == sc["expected_priority"]
        if priority_ok:
            correct_priority += 1

        if sc["expected_priority"] == "P1_LIFE_THREAT":
            p1_total += 1
            if got_priority == "P1_LIFE_THREAT" and out["dispatch"]["sos_payload"] is not None:
                p1_recalled += 1

        acc_ok = True
        if sc["expect_accessible"]:
            acc_total += 1
            acc_ok = bool(shelter.get("accessible"))
            if acc_ok:
                acc_compliant += 1

        results.append(
            {
                "id": sc["id"],
                "expected_priority": sc["expected_priority"],
                "got_priority": got_priority,
                "priority_ok": priority_ok,
                "accessible_ok": acc_ok,
                "selected_shelter": shelter["shelter_id"],
                "distance_km": shelter["distance_km"],
                "latency_ms": elapsed_ms,
            }
        )

    total = len(BENCHMARK_SCENARIOS)
    return {
        "total": total,
        "priority_accuracy": round(correct_priority / total, 4) if total else 0.0,
        "p1_recall": round(p1_recalled / p1_total, 4) if p1_total else 0.0,
        "accessibility_compliance_rate": round(acc_compliant / acc_total, 4) if acc_total else 1.0,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 3) if latencies else 0.0,
        "p95_latency_ms": _percentile(latencies, 0.95),
        "results": results,
    }


def main() -> None:
    report = run_benchmark()
    print(
        f"AfetTelsiz Eval ({report['total']} scenarios) | "
        f"accuracy={report['priority_accuracy'] * 100:.1f}% | "
        f"p1_recall={report['p1_recall'] * 100:.1f}% | "
        f"accessible={report['accessibility_compliance_rate'] * 100:.1f}% | "
        f"avg={report['avg_latency_ms']:.3f}ms | p95={report['p95_latency_ms']:.3f}ms"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
