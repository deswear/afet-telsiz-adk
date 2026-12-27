"""Measure the Gemini reading on the reports in eval_ai_reports.py.

python eval_ai.py          shows the number of calls and the cost estimate, and calls nothing
python eval_ai.py --run    makes one paid call per report (needs AI_TRIAGE=on, a project and Vertex AI access)

The reports were written after the prompt was finished. Do not change it because of a sentence there.

First measurement, 27 Dec 2026, on the "fresh" set of eval_hard.py, run once: the word list caught 13 of 32
life threats, both together 32 of 32, with the same 5 false alarms out of 28. That prompt was written with
the set known and named two of its harmless situations (a TV picture, a barbecue), so it is optimistic. The
hint is gone and the new set replaces it.

Second measurement, 27 Dec 2026, on eval_ai_reports.py, run once: the word list 9 of 30, both together
30 of 30, the same 8 false alarms out of 30, 2 calls without an answer (both harmless reports), 0.0062 USD.
Median 8.4 seconds, slowest 28.6, which is why the page does not wait for the model.
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import ai_triage
from agent import triage_emergency_report
from eval_ai_reports import P1, REPORTS

# USD per million tokens, gemini-3.5-flash-lite, global endpoint, standard tier, read 27 Dec 2026:
# https://cloud.google.com/vertex-ai/generative-ai/pricing
PRICE_IN, PRICE_OUT = 0.30, 2.50


def cost(tokens_in: float, tokens_out: float) -> float:
    return (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1_000_000


def estimate(rows: list[Any]) -> dict[str, float]:
    # Three characters per token is a cautious guess for Turkish. The output limit is the worst case.
    tokens_in = sum(len(ai_triage.SYSTEM_PROMPT) + len(row[2]) + 200 for row in rows) / 3
    return {
        "calls": len(rows),
        "likely_usd": round(cost(tokens_in, 100 * len(rows)), 4),
        "worst_usd": round(cost(tokens_in, ai_triage.MAX_OUTPUT_TOKENS * len(rows)), 4),
    }


def score(rows: list[Any], verdicts: list[str]) -> dict[str, Any]:
    """Score the word list and model together, as the live site would use them."""
    counts = dict.fromkeys(("life_threats", "word_list_caught", "together_caught", "others", "word_list_false", "together_false", "wrong_all_clear", "failed"), 0)
    missed = []
    for (row_id, _, text, expected, *_), verdict in zip(rows, verdicts, strict=True):
        before = triage_emergency_report(text)
        after = ai_triage.apply_verdict(before, verdict)["priority"] == P1
        listed = before["priority"] == P1
        counts["failed"] += verdict == "unavailable"
        if expected == P1:
            counts["life_threats"] += 1
            counts["word_list_caught"] += listed
            counts["together_caught"] += after
            counts["wrong_all_clear"] += verdict == "no_danger"
            if not after:
                missed.append(row_id)
        else:
            counts["others"] += 1
            counts["word_list_false"] += listed
            counts["together_false"] += after
    return {**counts, "missed": missed}


def main() -> None:
    rows = REPORTS
    print("estimate", estimate(rows))
    if "--run" not in sys.argv:
        print("Nothing was called. Add --run to make the paid calls.")
        return
    if not ai_triage.is_enabled():
        raise SystemExit("Set AI_TRIAGE=on and GOOGLE_CLOUD_PROJECT first.")
    used = [0, 0]

    def ask(row: Any) -> str:
        try:
            verdict, usage = ai_triage.ask_model(row[2])
        except Exception as exc:  # noqa: BLE001 - a failed call is part of the result
            print(row[0], type(exc).__name__)
            return "unavailable"
        used[0] += getattr(usage, "prompt_token_count", 0) or 0
        used[1] += (getattr(usage, "candidates_token_count", 0) or 0) + (getattr(usage, "thoughts_token_count", 0) or 0)
        return verdict

    with ThreadPoolExecutor(max_workers=4) as pool:
        verdicts = list(pool.map(ask, rows))
    print("result", score(rows, verdicts))
    print("tokens", used, "usd", round(cost(*used), 4))


if __name__ == "__main__":
    main()
