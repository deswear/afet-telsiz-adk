from __future__ import annotations

import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import ai_triage
from agent import triage_emergency_report
from eval_ai import estimate, score
from eval_ai_reports import REPORTS
from server import _run_traced_pipeline

ON = {"AI_TRIAGE": "on", "GOOGLE_CLOUD_PROJECT": "test-project", "AI_TRIAGE_DAILY_LIMIT": "50"}
UNCLEAR = "kardeşim gidiyor elimden, Kartal"


class FakeClient:
    def __init__(self, answer):
        self.answer, self.calls = answer, []
        self.models = self

    def generate_content(self, **request):
        self.calls.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        if callable(self.answer):
            return self.answer()
        return SimpleNamespace(text=self.answer, usage_metadata=None)


def says(verdict):
    return FakeClient('{"verdict": "%s"}' % verdict)


class AiTriageTests(unittest.TestCase):
    def setUp(self):
        ai_triage._day.update(date="", calls=0)

    def read(self, report, client, env=ON):
        with patch.dict(os.environ, env, clear=True), patch("builtins.print"):
            before = triage_emergency_report(report)
            return before, ai_triage.second_reading(before, report, client)

    def test_off_by_default_and_changes_nothing(self):
        for env in ({}, {"GOOGLE_CLOUD_PROJECT": "p"}, {"AI_TRIAGE": "on"}, {"AI_TRIAGE": "off", "GOOGLE_CLOUD_PROJECT": "p"}):
            with self.subTest(env=env):
                client = says("life_threat")
                before, after = self.read(UNCLEAR, client, env)
                self.assertEqual(before, after)
                self.assertEqual(client.calls, [])

    def test_model_raises_an_unclear_report_to_life_threat(self):
        before, after = self.read(UNCLEAR, says("life_threat"))
        self.assertEqual(before["priority"], "P3_GENERAL_EVAC")
        self.assertEqual(after["priority"], "P1_LIFE_THREAT")
        self.assertFalse(after["confirm_no_danger"])
        self.assertTrue(after["ai_raised"])

    def test_model_raises_to_accessible_transport_and_still_asks(self):
        _, after = self.read(UNCLEAR, says("needs_accessible_transport"))
        self.assertEqual(after["priority"], "P2_VULNERABLE_EVAC")
        self.assertTrue(after["requires_accessible_shelter"])
        self.assertTrue(after["confirm_no_danger"])

    def test_model_never_lowers_or_clears(self):
        for verdict in ("no_danger", "unsure"):
            with self.subTest(verdict=verdict):
                before, after = self.read(UNCLEAR, says(verdict))
                self.assertEqual(after, {**before, "ai_check": verdict})
                self.assertTrue(after["confirm_no_danger"])
        client = says("no_danger")
        before, after = self.read("Kartal'da yangın var", client)
        self.assertEqual((before, client.calls), (after, []))

    def test_model_sees_text_past_the_stored_excerpt(self):
        client = says("unsure")
        self.read("Kartal parkındayız " * 30 + "kardeşim gidiyor elimden", client)
        self.assertIn("gidiyor elimden", client.calls[0]["contents"])

    def test_any_failure_leaves_the_word_list_result(self):
        for answer in (RuntimeError("down"), "", None, "not json", '{"verdict": "safe"}', "[]", '{"verdict": ["unsure"]}'):
            with self.subTest(answer=answer):
                before, after = self.read(UNCLEAR, FakeClient(answer))
                self.assertEqual(after, {**before, "ai_check": "unavailable"})

    def test_slow_model_is_not_waited_for(self):
        with patch.object(ai_triage, "TIMEOUT_S", 0.05):
            started = time.monotonic()
            _, after = self.read(UNCLEAR, FakeClient(lambda: time.sleep(0.5)))
        self.assertLess(time.monotonic() - started, 0.4)
        self.assertEqual(after["ai_check"], "unavailable")

    def test_quick_answer_does_not_call_the_model(self):
        client = says("life_threat")
        with patch.dict(os.environ, ON, clear=True), patch.object(ai_triage, "_get_client", return_value=client):
            quick = _run_traced_pipeline(UNCLEAR, wait_for_ai=False)["triage"]
            self.assertEqual((quick["ai_check"], quick["priority"], client.calls), ("pending", "P3_GENERAL_EVAC", []))
            self.assertNotIn("ai_check", _run_traced_pipeline("Kartal'da yangın var", wait_for_ai=False)["triage"])
        with patch.dict(os.environ, {}, clear=True):
            self.assertNotIn("ai_check", _run_traced_pipeline(UNCLEAR, wait_for_ai=False)["triage"])

    def test_daily_limit_stops_the_calls(self):
        client = says("life_threat")
        env = {**ON, "AI_TRIAGE_DAILY_LIMIT": "1"}
        self.read(UNCLEAR, client, env)
        before, after = self.read(UNCLEAR, client, env)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(after, {**before, "ai_check": "limit_reached"})
        self.assertEqual(self.read(UNCLEAR, client, {**ON, "AI_TRIAGE_DAILY_LIMIT": "many"})[1]["ai_check"], "limit_reached")

    def test_raised_report_goes_to_a_rescue_team(self):
        with patch.dict(os.environ, ON, clear=True), patch.object(ai_triage, "_get_client", return_value=says("life_threat")):
            result = _run_traced_pipeline(UNCLEAR)
        self.assertEqual(result["dispatch"]["team"], "rescue")
        self.assertTrue(result["dispatch"]["call_112"])
        self.assertEqual(result["drill_request"]["priority"], "P1_LIFE_THREAT")

    def test_measurement_counts_and_estimate(self):
        rows = REPORTS
        self.assertEqual(estimate(rows)["calls"], 60)
        unchanged = score(rows, ["unavailable"] * 60)
        self.assertEqual(unchanged["together_caught"], unchanged["word_list_caught"])
        self.assertEqual(unchanged["failed"], 60)
        everything = score(rows, ["life_threat"] * 60)
        self.assertEqual(everything["together_caught"], everything["life_threats"])
        self.assertEqual(everything["together_false"], everything["others"])
        self.assertEqual(score(rows, ["no_danger"] * 60)["wrong_all_clear"], 30)


if __name__ == "__main__":
    unittest.main()
