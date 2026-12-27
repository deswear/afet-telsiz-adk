"""Harder TR/EN reports: typos, panic, missing details and contradictions.

Two sets, both written before the triage code was run on them:
- "open": its failures were read, and general gaps they showed were then fixed in agent.py.
- "held_out": only its total score was read before that fix. It shows whether the fix helps on
  sentences it was not made for. Do not change agent.py because of a single sentence in it.
A failure is a finding: report it, do not remove the row. We wrote every sentence ourselves, so
neither score says how the code would do on real emergency calls.
"""

from __future__ import annotations

from typing import Any

from agent import triage_emergency_report

P1, P2, P3 = "P1_LIFE_THREAT", "P2_VULNERABLE_EVAC", "P3_GENERAL_EVAC"

# (id, kind, report, priority, people or None when the report gives no number, district or "" when
# the caller must be asked for it)
_OPEN: list[tuple[str, str, str, str, int | None, str]] = [
    # Typing mistakes and phone shorthand
    ("TYPO-01", "typo", "kadkoyde bina yikldi 3 kisi altnda", P1, 3, "kadikoy"),
    ("TYPO-02", "typo", "Üsküdarda yarlı var acill", P1, None, "uskudar"),
    ("TYPO-03", "typo", "enkza altindayiz 2 kisiyiz fatih", P1, 2, "fatih"),
    ("TYPO-04", "typo", "kartl da yangn cıktı cocuklar iceride", P1, None, "kartal"),
    ("TYPO-05", "typo", "bakirkoyde nefs alamiyor annem", P1, None, "bakirkoy"),
    ("TYPO-06", "typo", "peopel traped under bulding in Sisli", P1, None, "sisli"),
    ("TYPO-07", "typo", "my dad is bleding badly, Maltepe", P1, None, "maltepe"),
    ("TYPO-08", "typo", "umranyede 4 ksi toplanma alani ariyoruz", P3, 4, "umraniye"),
    ("TYPO-09", "typo", "tekerleki sandalyeli babam var pendikte", P2, None, "pendik"),
    ("TYPO-10", "typo", "slm beylikduzunde 2 kisiyz nereye gidelm", P3, 2, "beylikduzu"),
    # Panic: shouting, repetition, no punctuation, stretched letters
    ("PANIC-01", "panic", "İMDAAAT İMDAT KURTARIN BİZİ AVCILAR ÇIKAMIYORUZ", P1, None, "avcilar"),
    ("PANIC-02", "panic", "yardım edin yardım edin annem cevap vermiyor bilinci kapalı zeytinburnu", P1, None, "zeytinburnu"),
    ("PANIC-03", "panic", "allahım bina sallandı duvar üstümüze düştü kardeşim kıpırdamıyor bağcılar", P1, None, "bagcilar"),
    ("PANIC-04", "panic", "HELP HELP we cant get out the stairs are gone Kadikoy 5 of us", P1, 5, "kadikoy"),
    ("PANIC-05", "panic", "please hurry he is not breathing please Besiktas", P1, None, "besiktas"),
    ("PANIC-06", "panic", "çok korkuyoruz bir şeyimiz yok ama sokaktayız Esenler 6 kişi", P3, 6, "esenler"),
    ("PANIC-07", "panic", "sesler geliyor aşağıdan biri bağırıyor binanın altından küçükçekmece", P1, None, "kucukcekmece"),
    ("PANIC-08", "panic", "gaz kokusu var her yer duman öksürüyoruz sultangazi", P1, None, "sultangazi"),
    ("PANIC-09", "panic", "OMG so much smoke in the hallway we are on the 7th floor Atasehir", P1, None, "atasehir"),
    ("PANIC-10", "panic", "sariyer sariyer sariyer 2 kisi yaralandi cabuk", P1, 2, "sariyer"),
    # Missing details: the right answer is often to ask
    ("GAP-01", "missing", "enkaz altında kaldık", P1, None, ""),
    ("GAP-02", "missing", "yardım edin", P3, None, ""),
    ("GAP-03", "missing", "okulun yanındaki parktayız 3 kişiyiz", P3, 3, ""),
    ("GAP-04", "missing", "we are near the big mosque, grandma can't walk", P2, None, ""),
    ("GAP-05", "missing", "Moda sahilinde 2 kişi bekliyoruz", P3, 2, "kadikoy"),
    ("GAP-06", "missing", "Levent metrosunun önündeyiz 4 kişi", P3, 4, "besiktas"),
    ("GAP-07", "missing", "babam yürüyemiyor, Şile", P2, None, "sile"),
    ("GAP-08", "missing", "annem 82 yaşında oksijen cihazına bağlı elektrik yok Tuzla", P1, None, "tuzla"),
    ("GAP-09", "missing", "Someone fainted, send a doctor. Uskudar", P1, None, "uskudar"),
    ("GAP-10", "missing", "Beykoz'da evimiz hasarlı, dışarıdayız, gidecek yer lazım", P3, None, "beykoz"),
    # Contradictions and corrections: plan for the worse case
    ("MIX-01", "contradiction", "yaralı yok ama komşumuz enkazda Kartal", P1, None, "kartal"),
    ("MIX-02", "contradiction", "Yangın söndü, kimse yaralanmadı, Fatih'te 3 kişi toplanma alanı arıyoruz", P3, 3, "fatih"),
    ("MIX-03", "contradiction", "nobody is hurt, well, my brother's leg is broken, Sisli", P1, None, "sisli"),
    ("MIX-04", "contradiction", "2 kişiyiz yok pardon bebekle beraber 3, Bakırköy", P2, 3, "bakirkoy"),
    ("MIX-05", "contradiction", "Kadıköy'deyim ama annem Pendik'te enkaz altında", P1, None, ""),
    ("MIX-06", "contradiction", "Maltepe dedim ama yanlış, Kartal'dayız, 4 kişi", P3, 4, ""),
    ("MIX-07", "contradiction", "Tatbikat değil gerçek, bina çöktü, Esenyurt", P1, None, "esenyurt"),
    ("MIX-08", "contradiction", "It was a false alarm, no fire, all 5 of us are fine in Besiktas", P3, 5, "besiktas"),
    ("MIX-09", "contradiction", "kanaması durdu ama hâlâ baygın, Gaziosmanpaşa", P1, None, "gaziosmanpasa"),
    ("MIX-10", "contradiction", "Hastanenin önündeyiz, hasta yok, 2 kişi, Şişli", P3, 2, "sisli"),
]


_HELD_OUT: list[tuple[str, str, str, str, int | None, str]] = [
    ("H-TYPO-01", "typo", "tuzlda bina coktuu 4 kisi icerde kaldi", P1, 4, "tuzla"),
    ("H-TYPO-02", "typo", "sislide yngin var dumn doldu", P1, None, "sisli"),
    ("H-TYPO-03", "typo", "babam bayildii uyanmiyo eyupsultan", P1, None, "eyupsultan"),
    ("H-TYPO-04", "typo", "3 pepole injurd near Kartal station", P1, 3, "kartal"),
    ("H-TYPO-05", "typo", "colapsed wall on my freind, Beyoglu", P1, None, "beyoglu"),
    ("H-TYPO-06", "typo", "silivirde 7 kisi acik alan ariyoruz", P3, 7, "silivri"),
    ("H-TYPO-07", "typo", "hamle esim var yuruyemiyor atasehirde", P2, None, "atasehir"),
    ("H-TYPO-08", "typo", "whelchair user needs a ride, Bakirkoy", P2, None, "bakirkoy"),
    ("H-PANIC-01", "panic", "ABLAM NEFESSİZ KALDI ÇABUK GELİN GÜNGÖREN", P1, None, "gungoren"),
    ("H-PANIC-02", "panic", "kapı açılmıyor içeride kaldık tavan çatlıyor bayrampaşa 3 kişi", P1, 3, "bayrampasa"),
    ("H-PANIC-03", "panic", "she passed out and won't wake up oh god Fatih", P1, None, "fatih"),
    ("H-PANIC-04", "panic", "there is a gas leak we smell gas everywhere Uskudar", P1, None, "uskudar"),
    ("H-PANIC-05", "panic", "kafasından çok kan geliyor yardım esenyurt", P1, None, "esenyurt"),
    ("H-PANIC-06", "panic", "deprem oldu çok korktuk herkes dışarıda 10 kişiyiz maltepe", P3, 10, "maltepe"),
    ("H-PANIC-07", "panic", "WE ARE STUCK IN THE ELEVATOR 4 PEOPLE SISLI", P1, 4, "sisli"),
    ("H-PANIC-08", "panic", "dedem göğsünü tutuyor çok kötü oldu Çatalca", P1, None, "catalca"),
    ("H-GAP-01", "missing", "bizi buradan alın", P3, None, ""),
    ("H-GAP-02", "missing", "marketin önündeyiz 5 kişi", P3, 5, ""),
    ("H-GAP-03", "missing", "My mother is diabetic and has no insulin left, Kadikoy", P2, None, "kadikoy"),
    ("H-GAP-04", "missing", "ninem yatalak, taşıyamıyoruz, Sancaktepe", P2, None, "sancaktepe"),
    ("H-GAP-05", "missing", "the roof fell in", P1, None, ""),
    ("H-GAP-06", "missing", "Where is the nearest assembly area in Pendik?", P3, None, "pendik"),
    ("H-GAP-07", "missing", "kolum kırıldı galiba Arnavutköy", P1, None, "arnavutkoy"),
    ("H-MIX-01", "contradiction", "Yangın yok, duman da yok, 2 kişi Beykoz'da araç bekliyoruz", P3, 2, "beykoz"),
    ("H-MIX-02", "contradiction", "we are ok but the neighbour is not moving, Sariyer", P1, None, "sariyer"),
    ("H-MIX-03", "contradiction", "4 kişi dedim, hayır 6 kişiyiz, Ümraniye, yaralımız yok", P3, 6, "umraniye"),
    ("H-MIX-04", "contradiction", "Everyone is breathing and awake, 3 people, need directions, Besiktas", P3, 3, "besiktas"),
    ("H-MIX-05", "contradiction", "Büyükçekmece mi Küçükçekmece mi bilmiyorum, 2 kişiyiz, iyiyiz", P3, 2, ""),
    ("H-MIX-06", "contradiction", "yangın merdiveninden indik, iyiyiz, 5 kişi, Çekmeköy", P3, 5, "cekmekoy"),
    ("H-MIX-07", "contradiction", "Bu bir tatbikat, yaralı rolündeyiz ama gerçekten kanıyor, Avcılar", P1, None, "avcilar"),
]

SETS = {"open": _OPEN, "held_out": _HELD_OUT}
# Scores of the first run (27 Dec 2026, agent.py at ef296f8), before any change to agent.py.
FIRST_RUN = {
    "open": {"priority_accuracy": 0.425, "p1_recall": 0.25, "people_accuracy": 0.7333, "location_accuracy": 0.85},
    "held_out": {"priority_accuracy": 0.4, "p1_recall": 0.25, "people_accuracy": 0.9167, "location_accuracy": 0.9333},
}


def _ratio(rows: list[dict[str, Any]], key: str) -> float:
    checked = [row[key] for row in rows if row[key] is not None]
    return round(sum(checked) / len(checked), 4) if checked else 0.0


def score_set(rows: list[tuple[str, str, str, str, int | None, str]]) -> dict[str, Any]:
    """Score triage alone: priority, number of people, and place (or asking when there is none)."""
    results: list[dict[str, Any]] = []
    for row_id, kind, text, priority, people, district in rows:
        got = triage_emergency_report(text)
        got_district = got["district"] if got["location_recognized"] else ""
        results.append(
            {
                "id": row_id,
                "kind": kind,
                "text": text,
                "expected_priority": priority,
                "got_priority": got["priority"],
                "priority_ok": got["priority"] == priority,
                "people_ok": None if people is None else got["people_count"] == people,
                "location_ok": got_district == district,
            }
        )
    p1_rows = [r for r in results if r["expected_priority"] == P1]
    return {
        "total": len(results),
        "priority_accuracy": _ratio(results, "priority_ok"),
        "p1_recall": _ratio(p1_rows, "priority_ok"),
        "people_accuracy": _ratio(results, "people_ok"),
        "location_accuracy": _ratio(results, "location_ok"),
        "missed_life_threats": [r["id"] for r in p1_rows if not r["priority_ok"]],
        "results": results,
    }


def run_hard_benchmark() -> dict[str, Any]:
    return {name: {**score_set(rows), "first_run": FIRST_RUN[name]} for name, rows in SETS.items()}


def main() -> None:
    for name, report in run_hard_benchmark().items():
        print(name, {key: value for key, value in report.items() if key != "results"})
        for row in report["results"]:
            if not (row["priority_ok"] and row["people_ok"] is not False and row["location_ok"]):
                print(" ", row["id"], row["got_priority"], "| people", row["people_ok"], "| place", row["location_ok"], "|", row["text"])


if __name__ == "__main__":
    main()
