from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from agent import (
    _CHECKED_PARKS,
    SAMPLE_SHELTERS,
    _bosphorus_side,
    _detect_people,
    build_bigquery_shelter_query,
    dispatch_evacuation,
    load_offline_shelters,
    query_nearest_shelters,
    run_evacuation_pipeline,
    triage_emergency_report,
)
from build_shelter_catalog import build_catalog
from eval_hard import run_hard_benchmark
from eval_benchmark import run_benchmark
from server import create_http_server


class AfetTelsizAdkTests(unittest.TestCase):
    def test_triage_p1_life_threat(self) -> None:
        result = triage_emergency_report("Kadikoy 40.9901, 29.0292 enkaz altinda 3 yarali var acil yardim")
        self.assertEqual(result["priority"], "P1_LIFE_THREAT")
        self.assertEqual(result["people_count"], 3)
        self.assertAlmostEqual(result["lat"], 40.9901, places=4)
        self.assertAlmostEqual(result["lng"], 29.0292, places=4)
        self.assertFalse(result["coords_estimated"])

    def test_triage_p2_vulnerable_evac(self) -> None:
        result = triage_emergency_report("Besiktas bolgesinde 2 engelli ve yasli vatandas tahliye bekliyor")
        self.assertEqual(result["priority"], "P2_VULNERABLE_EVAC")
        self.assertEqual(result["people_count"], 2)
        self.assertTrue(result["requires_accessible_shelter"])
        self.assertEqual(result["district"], "besiktas")

    def test_triage_p3_general_evac(self) -> None:
        result = triage_emergency_report("Taksim meydaninda toplanma alani bilgisi ve 4 kisi tahliye")
        self.assertEqual(result["priority"], "P3_GENERAL_EVAC")
        self.assertEqual(result["people_count"], 4)
        self.assertFalse(result["requires_accessible_shelter"])

    def test_triage_recognises_inflected_and_uppercase_life_threat_words(self) -> None:
        reports = [
            "Kadıköy'de binada enkazın altında kalanlar var",
            "Kartal'da yaralılar var, bina çöktü",
            "Pendik'te göçükte 3 kişiyiz",
            "Beşiktaş'ta yangında mahsur kaldık",
            "Bina coktu, Maltepe",
            "KARTAL'DA YANGIN VAR",
            "People are buried under rubble in Kartal",
            "Several wounded after the collapse in Pendik",
            "Ambulans yok, enkaz altındayız, Fatih",
            "No ambulance yet, two people injured in Sisli",
            "No fire truck has arrived, Kartal",
        ]
        for text in reports:
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["priority"], "P1_LIFE_THREAT")

    def test_triage_ignores_only_explicitly_negated_threats(self) -> None:
        self.assertEqual(
            triage_emergency_report("No fire here, 2 adults near Taksim need directions")["priority"], "P3_GENERAL_EVAC"
        )
        self.assertEqual(
            triage_emergency_report("Üsküdar'da yaralı yok, 2 kişi toplanma alanı soruyor")["priority"], "P3_GENERAL_EVAC"
        )
        self.assertEqual(
            triage_emergency_report("Yangın yok ama enkaz altında 2 kişi var, Kartal")["priority"], "P1_LIFE_THREAT"
        )

    def test_triage_does_not_treat_lookalike_words_as_threats(self) -> None:
        for text in ("Taksim'de kalabalık çoktu, 2 kişi yön soruyor", "Kadıköy'de kazan dairesi önünde 2 kişi bekliyor"):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["priority"], "P3_GENERAL_EVAC")

    def test_common_life_threat_wording_is_p1(self) -> None:
        for text in (
            "He is not breathing, Sisli",
            "She can't breathe, Fatih",
            "My uncle is unresponsive in Kartal",
            "He passed out, Pendik",
            "The corridor is full of smoke, Tuzla",
            "I think there is a gas leak, Maltepe",
            "We can't get out, Besiktas",
            "Her arm is broken, Kadikoy",
            "He has chest pain, Fatih",
            "The ceiling fell on us, Sisli",
            "İmdat, Kartal",
            "Amcamın bilinci yok, Fatih",
            "Teyzem bayıldı, Şişli",
            "Kardeşim cevap vermiyor, Tuzla",
            "Koridor duman dolu, Pendik",
            "Gaz kaçağı var, Maltepe",
            "Dışarı çıkamıyoruz, Kadıköy",
            "Bacağı kırıldı, Beykoz",
            "Başından kan akıyor, Avcılar",
            "Üzerimize dolap düştü, Esenler",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["priority"], "P1_LIFE_THREAT")

    def test_ended_or_absent_threats_are_not_p1(self) -> None:
        for text in (
            "Yangın söndü, Tuzla'da 2 kişiyiz",
            "Kimse yaralanmadı, Kartal'da 4 kişiyiz",
            "Yaralımız yok, Pendik",
            "Duman yok, Fatih",
            "Yangın merdiveninin yanındayız, Şişli",
            "Nobody is hurt, 2 adults in Kadikoy",
            "We are next to the fire station, Sisli",
            "We are all breathing fine, Fatih",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["priority"], "P3_GENERAL_EVAC")
        self.assertEqual(triage_emergency_report("Yangın söndürülemedi, Tuzla")["priority"], "P1_LIFE_THREAT")

    def test_people_who_cannot_walk_or_need_medicine_are_p2(self) -> None:
        for text in (
            "Dedem yürüyemiyor, Fatih",
            "Yatalak hastamız var, Tuzla",
            "He can't walk, Sisli",
            "She is bedridden, Kartal",
            "İnsülini bitti, Pendik",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["priority"], "P2_VULNERABLE_EVAC")

    def test_one_letter_typos_are_read_and_reported(self) -> None:
        cases = {
            "yarlı var Fatih": ("P1_LIFE_THREAT", "fatih"),
            "enakz altında Sisli": ("P1_LIFE_THREAT", "sisli"),
            "traped in Kartal": ("P1_LIFE_THREAT", "kartal"),
            "2 kişi zeytinbrunu": ("P3_GENERAL_EVAC", "zeytinburnu"),
            "2 kişi gaziosmnpasada": ("P3_GENERAL_EVAC", "gaziosmanpasa"),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                got = triage_emergency_report(text)
                self.assertEqual((got["priority"], got["district"]), expected)
                self.assertTrue(got["spelling_fixes"])
                self.assertIn("spelling", got["summary"].lower())

    def test_real_words_are_not_changed_into_threats_or_districts(self) -> None:
        for text in (
            "Yararlı bilgi lazım, Fatih",
            "Nefis bir yemek, Fatih",
            "Yaygın bir soru, Fatih",
            "He tapped on the door, Fatih",
            "Dog breeding farm, Fatih",
            "Tuzlu su, Fatih",
            "Kartel haberi, Fatih",
            "Burada yemek çoktur, Fatih",
        ):
            with self.subTest(text=text):
                got = triage_emergency_report(text)
                self.assertEqual((got["priority"], got["district"], got["spelling_fixes"]), ("P3_GENERAL_EVAC", "fatih", []))

    def test_district_endings_without_an_apostrophe_are_read(self) -> None:
        for text, district in (
            ("Beylikdüzünde 2 kişi", "beylikduzu"),
            ("Kartaldayız", "kartal"),
            ("Pendikteyim", "pendik"),
            ("Zeytinburnundayız", "zeytinburnu"),
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["district"], district)

    def test_hard_reports_do_not_get_worse(self) -> None:
        lower_is_better = {"false_p1_rate", "asked_without_danger"}
        hard = run_hard_benchmark()
        for score, first in hard["fresh"]["first_run"].items():
            with self.subTest(score=score):
                check = self.assertLessEqual if score in lower_is_better else self.assertGreaterEqual
                check(hard["fresh"][score], first)
        self.assertGreaterEqual(hard["seen"]["p1_recall"], 0.96)
        self.assertEqual(hard["seen"]["p1_caught_or_asked"], 1.0)

    def test_people_count_accepts_turkish_suffixes(self) -> None:
        self.assertEqual(triage_emergency_report("Pendik'te göçükte 3 kişiyiz")["people_count"], 3)

    def test_people_count_reads_common_words_for_people(self) -> None:
        for text, expected in (
            ("Uskudar disabled 2 elderly need wheelchair evacuation", 2),
            ("2 yaşlı tahliye bekliyor, Kartal", 2),
            ("3 children trapped in Kartal", 3),
            ("4 kids and their teacher, Kartal", 4),
            ("2 babies in Kartal", 2),
            ("2 disabled/elderly in Kartal", 2),
            ("2 pregnant women in Kartal", 2),
            ("2 wheelchair users in Kartal", 2),
            ("3 injured in Kartal", 3),
            ("3 trapped in Kartal", 3),
            ("4 victims in Kartal", 4),
            ("6 family members in Kartal", 6),
            ("3 old people in Kartal", 3),
            ("5 more people in Kartal", 5),
            ("10 students in Kartal", 10),
            ("3 kadın mahsur, Kartal", 3),
            ("4 erkek mahsur, Kartal", 4),
            ("10 öğrenci mahsur, Kartal", 10),
            ("3 ağır yaralı, Kartal", 3),
            ("2 küçük çocuk, Kartal", 2),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], [expected])
                self.assertEqual(result["people_count"], expected)

    def test_people_count_reads_numbers_written_as_words(self) -> None:
        for text, expected in (
            ("iki yaşlı tahliye bekliyor, Kartal", 2),
            ("Üç kişi mahsur, Kartal", 3),
            ("ALTI ÇOCUK VAR, KARTAL", 6),
            ("on kişi mahsur, Kartal", 10),
            ("on iki kişiyiz, Kartal", 12),
            ("yirmi bir öğrenci mahsur, Kartal", 21),
            ("yüz elli kişi bekliyor, Kartal", 150),
            ("iki yüz kişi bekliyor, Kartal", 200),
            ("dört ağır yaralı, Kartal", 4),
            ("two elderly in Kartal", 2),
            ("Three people trapped in Kartal", 3),
            ("twelve students in Kartal", 12),
            ("twenty-five people in Kartal", 25),
            ("a hundred and five people in Kartal", 105),
            ("five more people in Kartal", 5),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], [expected])
                self.assertEqual(result["people_count"], expected)

    def test_a_spoken_range_uses_its_upper_end(self) -> None:
        for text, expected in (
            ("iki üç kişi mahsur, Kartal", 3),
            ("beş altı kişi mahsur, Kartal", 6),
            ("bir iki kişi mahsur, Kartal", 2),
            ("yirmi otuz kişi mahsur, Kartal", 30),
            ("on on beş kişi mahsur, Kartal", 15),
            ("two or three people in Kartal", 3),
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["people_counts_mentioned"], [expected])

    def test_bir_and_one_do_not_add_a_people_count(self) -> None:
        for text, counts in (
            ("Kartal'da bir kadın mahsur", []),
            ("Bir çocuk aradı, 5 kişi mahsur, Kartal", [5]),
            ("Bir yaralı var, birkaç kişi bekliyor, Kartal", []),
            ("Bir an önce gelin, üç kişiyiz, Kartal", [3]),
            ("No one injured, one person called from Kartal", []),
            ("One person says four people are trapped in Kartal", [4]),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], counts)
                self.assertEqual(result["people_count"], max(counts, default=1))
                self.assertNotIn("More than one number", result["summary"])

    def test_number_words_with_another_meaning_are_not_people_counts(self) -> None:
        for text in (
            "A wall fell on people in Kartal",
            "Fire spreading on residents in Kartal",
            "Enkazın altında yaralı var, Kartal",
            "on iki yaşında çocuk mahsur, Kartal",
            "iki katlı bina çöktü, Kartal",
            "İkinci çocuk da çıkarıldı, Kartal",
            "two year old child in Kartal",
            "two old buildings collapsed in Kartal",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["people_counts_mentioned"], [])

    def test_separate_groups_joined_by_and_are_added_up(self) -> None:
        for text, expected in (
            ("2 adults and 3 children in Kartal", 5),
            ("2 yaşlı ve 3 çocuk mahsur, Kartal", 5),
            ("2 adults and 2 children in Kartal", 4),
            ("one woman and two kids in Kartal", 3),
            ("bir kadın ve iki çocuk mahsur, Kartal", 3),
            ("2 men, 1 woman and 3 children in Kartal", 6),
            ("2 yetişkin, 1 bebek ve 3 çocuk, Kartal", 6),
            ("5 people in Kartal, 2 women and 3 children", 5),
            ("toplam 10 kişi, 2 kadın ve 3 çocuk, Kartal", 10),
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["people_count"], expected)
        self.assertIn("added up to 5", triage_emergency_report("2 adults and 3 children in Kartal")["summary"])

    def test_groups_that_may_overlap_are_not_added_up(self) -> None:
        for text, expected, flagged in (
            ("5 kişi, 2'si çocuk, Kartal", 5, False),
            ("5 kişi var, 2 çocuk, Kartal", 5, True),
            ("5 people including 2 children in Kartal", 5, True),
            ("5 people and 2 children in Kartal", 5, True),
            ("3 women and 2 injured in Kartal", 3, True),
            ("5 adults, 2 men and 3 women in Kartal", 5, True),
            ("3 children, 2 kids in Kartal", 3, True),
            ("2 children and 3 kids in Kartal", 3, True),
            ("4 women, 2 children in Kartal", 4, True),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_count"], expected)
                self.assertNotIn("added up", result["summary"])
                self.assertEqual("More than one number" in result["summary"], flagged)

    def test_corrected_number_without_a_noun_is_read(self) -> None:
        for text, counts in (
            ("3 people, no, 5", [3, 5]),
            ("3 people trapped in Kartal, no, 5.", [3, 5]),
            ("3 people, sorry five, Kartal", [3, 5]),
            ("3 people, no wait, 5, Kartal", [3, 5]),
            ("Kartal'da 3 kişi, hayır 5", [3, 5]),
            ("3 kişi mahsur, pardon beş, Kartal", [3, 5]),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], counts)
                self.assertEqual(result["people_count"], 5)
                self.assertIn("More than one number", result["summary"])

    def test_other_numbers_after_a_people_count_are_not_corrections(self) -> None:
        for text in (
            "3 people, No 5, Kartal",
            "3 kişi, No: 5, Kartal",
            "3 kişi mahsur, hayır 5 katlı bina, Kartal",
            "3 people, sorry 5 minutes ago, Kartal",
            "3 kişi, hayır 41.0082, 28.9784",
            "3 people in Kartal, 5",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["people_counts_mentioned"], [3])

    def test_long_runs_of_number_words_stay_fast(self) -> None:
        for text in ("iki " * 5000, "two and " * 5000, "2 kisi " * 5000, "2 kisi hayir " * 3000):
            with self.subTest(text=text[:20]):
                started = time.perf_counter()
                _detect_people(text)
                self.assertLess(time.perf_counter() - started, 1.0)

    def test_ages_floors_and_distances_are_not_people_counts(self) -> None:
        for text in (
            "5 years old child in Kartal",
            "70 yaşında yaşlı kadın, Kartal",
            "12 yaşında çocuk mahsur, Kartal",
            "2 old buildings collapsed in Kartal",
            "2 katlı bina çöktü, Kartal",
            "100 metre ileride yangın, Kartal",
            "2 mental health clinics in Kartal",
        ):
            with self.subTest(text=text):
                self.assertEqual(triage_emergency_report(text)["people_counts_mentioned"], [])

    def test_several_people_counts_use_the_highest_and_are_flagged(self) -> None:
        for text, counts, expected in (
            ("Kartal'da 2 kişi, hayır 5 kişi mahsur", [2, 5], 5),
            ("2 people trapped in Kartal, sorry, 5 people", [2, 5], 5),
            ("3 yaralı var, toplam 10 kişiyiz, Kartal", [3, 10], 10),
            ("Kartal'da 5 kişi, pardon 2 kişi", [5, 2], 5),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], counts)
                self.assertEqual(result["people_count"], expected)
                self.assertIn("More than one number of people mentioned", result["summary"])

    def test_one_or_no_people_count_is_not_flagged(self) -> None:
        for text, counts, expected in (
            ("Kartal'da 3 kişiyiz, 3 kişi de mahsur", [3], 3),
            ("Kartal'da enkaz altındayız", [], 1),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["people_counts_mentioned"], counts)
                self.assertEqual(result["people_count"], expected)
                self.assertNotIn("More than one number", result["summary"])

    def test_corrected_people_count_sets_the_shelter_capacity(self) -> None:
        with patch("agent.query_nearest_shelters", wraps=query_nearest_shelters) as query:
            run_evacuation_pipeline("Kartal'da 2 kişi, hayır 5 kişi mahsur", dry_run=True)
        self.assertEqual(query.call_args_list[0].kwargs["min_capacity"], 5)

    def test_all_39_districts_are_recognised_on_the_correct_side(self) -> None:
        anatolia = [
            "Adalar", "Ataşehir", "Beykoz", "Çekmeköy", "Kadıköy", "Kartal", "Maltepe", "Pendik", "Sancaktepe",
            "Sultanbeyli", "Şile", "Tuzla", "Ümraniye", "Üsküdar",
        ]
        europe = [
            "Arnavutköy", "Avcılar", "Bağcılar", "Bahçelievler", "Bakırköy", "Başakşehir", "Bayrampaşa", "Beşiktaş",
            "Beylikdüzü", "Beyoğlu", "Büyükçekmece", "Çatalca", "Esenler", "Esenyurt", "Eyüpsultan", "Fatih",
            "Gaziosmanpaşa", "Güngören", "Kağıthane", "Küçükçekmece", "Sarıyer", "Silivri", "Sultangazi", "Şişli",
            "Zeytinburnu",
        ]
        self.assertEqual(len(anatolia) + len(europe), 39)
        seen = set()
        for side, names in (("anatolia", anatolia), ("europe", europe)):
            for name in names:
                for text in (f"{name}'de 2 kişi toplanma alanı arıyor", f"2 people waiting in {name.upper()}"):
                    with self.subTest(text=text):
                        result = triage_emergency_report(text)
                        self.assertTrue(result["location_recognized"])
                        self.assertEqual(_bosphorus_side(result["lat"], result["lng"]), side)
                seen.add(result["district"])
        self.assertEqual(len(seen), 39)

    def test_unknown_location_is_flagged_instead_of_silently_assumed(self) -> None:
        for text in ("2 kişi enkaz altında yardım edin", "Arabanın sileceği kırıldı, 2 kişi bekliyoruz"):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertFalse(result["location_recognized"])
                self.assertEqual(result["district"], "unknown")
                self.assertIn("Location not recognised", result["summary"])
        located = triage_emergency_report("2 kişi enkaz altında", lat=40.9, lng=29.2)
        self.assertTrue(located["location_recognized"])
        self.assertNotIn("Location not recognised", located["summary"])

    def test_two_districts_in_one_report_are_flagged_instead_of_picking_the_first(self) -> None:
        for text, places in (
            ("Beşiktaş'ta değilim, Kadıköy'deyim, enkaz altında 2 kişi", ["besiktas", "kadikoy"]),
            ("Trapped, we were in Kadikoy, now my mother is in Besiktas", ["kadikoy", "besiktas"]),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertEqual(result["priority"], "P1_LIFE_THREAT")
                self.assertFalse(result["location_recognized"])
                self.assertEqual(result["district"], "unknown")
                self.assertEqual(result["places_mentioned"], places)
                self.assertIn("More than one place mentioned", result["summary"])
        located = triage_emergency_report("Beşiktaş'ta değilim, Kadıköy'deyim", lat=40.99, lng=29.03)
        self.assertTrue(located["location_recognized"])
        self.assertEqual((located["lat"], located["lng"]), (40.99, 29.03))

    def test_repeated_district_or_its_own_neighbourhood_is_one_place(self) -> None:
        for text, district in (
            ("Kadıköy'deyiz, KADIKÖY'de enkaz var", "kadikoy"),
            ("Beyoğlu Taksim'de 2 kişi", "beyoglu"),
            ("Maçka, Şişli'de yangın", "macka"),
        ):
            with self.subTest(text=text):
                result = triage_emergency_report(text)
                self.assertTrue(result["location_recognized"])
                self.assertEqual(result["district"], district)

    def test_dispatch_is_held_when_location_is_a_placeholder(self) -> None:
        for text in ("2 kişi enkaz altında yardım edin", "Beşiktaş'ta değilim, Kadıköy'deyim, enkaz altında 2 kişi"):
            with self.subTest(text=text), patch("agent._post_json") as post:
                result = run_evacuation_pipeline(text, dry_run=False, dispatch_base_url="http://dispatch.invalid")
                post.assert_not_called()
                self.assertEqual(result["dispatch"]["held"], "location_not_recognised")
                self.assertIsNone(result["dispatch"]["job_payload"])
                self.assertIsNone(result["dispatch"]["rescue_payload"])

    def test_bigquery_sql_is_parameterized(self) -> None:
        sql = build_bigquery_shelter_query("demo.evac_dispatch.evac_shelters")
        self.assertIn("ST_DISTANCE", sql)
        self.assertIn("ST_GEOGPOINT(@lng, @lat)", sql)
        self.assertIn("@incident_side", sql)
        self.assertIn("@min_capacity", sql)
        self.assertIn("@require_accessible", sql)
        self.assertIn("@limit", sql)

    def test_bigquery_live_client_path_returns_bigquery_source(self) -> None:
        import os
        import sys
        import types
        from unittest.mock import patch

        class _FakeJob:
            def __init__(self, rows):
                self._rows = rows

            def result(self):
                return self._rows

        class _FakeBqClient:
            def __init__(self):
                self.last_sql = ""

            def query(self, sql, job_config=None):
                if "COUNT(*)" in sql:
                    return _FakeJob([{"cnt": 3136}])
                self.last_sql = sql
                return _FakeJob([{
                    "shelter_id": "SH-IST-006",
                    "name": "Üsküdar Fethi Paşa Korusu Toplanma Alanı",
                    "district": "Üsküdar",
                    "side": "anatolia",
                    "same_side": True,
                    "lat": 41.0312,
                    "lng": 29.0248,
                    "capacity": 2400,
                    "accessible": True,
                    "distance_km": 0.96,
                }])

        fake_bq_mod = types.SimpleNamespace(
            QueryJobConfig=lambda query_parameters=None: {"params": query_parameters},
            ScalarQueryParameter=lambda name, ptype, val: (name, ptype, val),
        )
        fake_google_cloud = types.SimpleNamespace(bigquery=fake_bq_mod)
        fake_google = types.SimpleNamespace(cloud=fake_google_cloud)
        fake_client = _FakeBqClient()
        with patch.dict(os.environ, {"BQ_PROJECT_ID": "test-project"}):
            with patch.dict(sys.modules, {"google": fake_google, "google.cloud": fake_google_cloud, "google.cloud.bigquery": fake_bq_mod}):
                res = query_nearest_shelters(41.0265, 29.0152, min_capacity=2, require_accessible=True, limit=3, bq_client=fake_client)
        self.assertEqual(res["source"], "bigquery")
        self.assertEqual(res["catalog_count"], 3136)
        self.assertEqual(res["shelters"][0]["shelter_id"], "SH-IST-006")
        self.assertIn("@incident_side", fake_client.last_sql)

    def test_expanded_bosphorus_side_outer_districts(self) -> None:
        self.assertEqual(_bosphorus_side(41.1669, 29.0574, "Sarıyer"), "europe")
        self.assertEqual(_bosphorus_side(41.1325, 29.0922, "Beykoz"), "anatolia")
        self.assertEqual(_bosphorus_side(40.8889, 29.1856, "Kartal"), "anatolia")
        self.assertEqual(_bosphorus_side(40.9819, 28.8772, "Bakırköy"), "europe")

    def test_offline_haversine_shelter_ranking_respects_accessibility(self) -> None:
        # Coordinates right on Uskudar non-accessible shelter
        res_all = query_nearest_shelters(41.0260, 29.0155, min_capacity=1, require_accessible=False, limit=2)
        self.assertEqual(res_all["source"], "offline-fallback")
        self.assertEqual(res_all["shelters"][0]["shelter_id"], "SH-IST-005")

        res_acc = query_nearest_shelters(41.0260, 29.0155, min_capacity=1, require_accessible=True, limit=2)
        self.assertTrue(all(s["accessible"] for s in res_acc["shelters"]))
        self.assertNotEqual(res_acc["shelters"][0]["shelter_id"], "SH-IST-005")

    def test_uskudar_p2_never_routes_across_bosphorus(self) -> None:
        p2 = run_evacuation_pipeline("Üsküdar meydanında 2 engelli ve yaşlı vatandaş tahliye bekliyor", dry_run=True)
        self.assertEqual(p2["triage"]["priority"], "P2_VULNERABLE_EVAC")
        self.assertEqual(p2["selected_shelter"]["shelter_id"], "SH-IST-006")
        self.assertEqual(p2["selected_shelter"]["side"], "anatolia")
        self.assertTrue(p2["selected_shelter"]["accessible"])
        self.assertTrue(p2["selected_shelter"]["same_side"])

    def test_life_threat_goes_to_a_rescue_team_and_never_to_a_taxi(self) -> None:
        with patch("agent._post_json") as post:
            for dry_run in (True, False):
                got = run_evacuation_pipeline(
                    "Kadikoy enkaz altinda 2 yarali var", dry_run=dry_run, dispatch_base_url="http://dispatch.invalid"
                )["dispatch"]
                self.assertEqual(got["team"], "rescue")
                self.assertTrue(got["call_112"])
                self.assertIsNone(got["job_payload"])
                self.assertEqual(got["rescue_payload"]["people_count"], 2)
            self.assertEqual(got["held"], "needs_rescue_team")
            post.assert_not_called()

    def test_people_without_a_life_threat_get_an_evacuation_vehicle(self) -> None:
        for text in ("Taksim 2 kisi genel tahliye talebi", "Üsküdar'da 2 yaşlı tahliye bekliyor"):
            with self.subTest(text=text):
                got = run_evacuation_pipeline(text, dry_run=True)["dispatch"]
                self.assertTrue(got["dry_run"])
                self.assertEqual(got["team"], "vehicle")
                self.assertFalse(got["call_112"])
                self.assertEqual(got["job_payload"]["selectionMode"], "nearest")
                self.assertIsNone(got["rescue_payload"])

    def test_no_danger_word_is_not_treated_as_proof_of_no_danger(self) -> None:
        quiet = triage_emergency_report("Taksim 2 kisi genel tahliye talebi")
        self.assertTrue(quiet["confirm_no_danger"])
        self.assertIn("Ask whether anyone is hurt or trapped", quiet["summary"])
        self.assertFalse(triage_emergency_report("Taksim yangin var")["confirm_no_danger"])

    def test_drill_request_carries_no_report_text(self) -> None:
        got = run_evacuation_pipeline("Taksim'de Ayşe ve 2 yaşlı bekliyor", dry_run=True)
        self.assertEqual(
            sorted(got["drill_request"]), ["accessible", "lat", "lng", "people_count", "priority", "shelter_id"]
        )
        self.assertNotIn("Ayşe", json.dumps(got["drill_request"], ensure_ascii=False))
        self.assertIsNone(run_evacuation_pipeline("2 yaşlı bekliyor", dry_run=True)["drill_request"])

    def test_distant_verified_shelter_loses_to_a_near_one_with_unknown_access(self) -> None:
        near = {
            "shelter_id": "AFAD-34-1", "name": "Silivri Parkı", "district": "Silivri", "side": "europe",
            "lat": 41.075, "lng": 28.249, "capacity": 900, "accessible": False,
        }
        text = "Silivri'de 2 yasli tahliye bekliyor"
        with patch("agent.SAMPLE_SHELTERS", _CHECKED_PARKS):
            far = run_evacuation_pipeline(text)
        self.assertGreater(far["selected_shelter"]["distance_km"], 50)
        with patch("agent.SAMPLE_SHELTERS", _CHECKED_PARKS + [near]):
            got = run_evacuation_pipeline(text)
            self.assertEqual(got["selected_shelter"]["shelter_id"], "AFAD-34-1")
            self.assertEqual(got["selected_shelter"]["accessibility"], "unknown")
            self.assertTrue(got["accessibility_unverified"])
            # A place known to have steps is never offered, however near it is.
            uskudar = run_evacuation_pipeline("Üsküdar meydanında 2 yaşlı bekliyor")
            self.assertEqual(uskudar["selected_shelter"]["shelter_id"], "SH-IST-006")
            self.assertEqual(uskudar["selected_shelter"]["accessibility"], "verified")
            self.assertFalse(uskudar["accessibility_unverified"])

    def test_offline_catalog_file_is_used_when_present(self) -> None:
        row = {
            "shelter_id": "AFAD-34-7", "name": "Test Parkı", "district": "Tuzla", "side": "anatolia",
            "lat": 40.816, "lng": 29.303, "capacity": 100, "accessible": False,
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shelters.json"
            path.write_text(json.dumps({"shelters": [row]}), encoding="utf-8")
            self.assertEqual(len(load_offline_shelters(path)), 13)
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(len(load_offline_shelters(path)), 12)
            self.assertEqual(len(load_offline_shelters(Path(folder) / "missing.json")), 12)

    def test_catalog_builder_keeps_istanbul_rows_and_marks_access_unverified(self) -> None:
        def feature(city: str, area: int, number: int) -> dict:
            return {
                "geometry": {"type": "Point", "coordinates": [29.303, 40.816]},
                "properties": {
                    "id": f"afad-34-{number}", "name": " Park ", "city": city, "district": "ÇEKMEKÖY", "areaSqM": area,
                },
            }

        rows = build_catalog({"features": [feature("İstanbul", 501, 9), feature("Konya", 501, 8), feature("İstanbul", 2, 7)]})
        self.assertEqual(
            rows,
            [{
                "shelter_id": "AFAD-34-9", "name": "Park", "district": "Çekmeköy", "side": "anatolia",
                "lat": 40.816, "lng": 29.303, "capacity": 200, "accessible": False,
            }],
        )

    def test_eval_benchmark_hits_p1_recall_and_accessibility_targets(self) -> None:
        report = run_benchmark()
        self.assertEqual(report["total"], 24)
        self.assertEqual(report["p1_recall"], 1.0)
        self.assertGreaterEqual(report["priority_accuracy"], 0.93)
        self.assertEqual(report["accessibility_compliance_rate"], 1.0)
        self.assertGreaterEqual(report["p95_latency_ms"], 0.0)

    def test_http_server_health_evacuate_and_eval_endpoints(self) -> None:
        srv = create_http_server("127.0.0.1", 0)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(health["ok"])
                self.assertEqual(health["service"], "afet-telsiz-adk")
                self.assertIn("distanceEngine", health)
                self.assertEqual(health["shelterCatalogCount"], len(SAMPLE_SHELTERS))
                self.assertTrue(health["drillDeskUrl"].startswith("https://taksi-telsiz-"))
                self.assertIn("datasetAttribution", health)
                self.assertFalse(health["liveDispatchEnabled"])

            # Read-only GET triage (prevents pre-consent POST warning in Stage-1 P4 check)
            from urllib.parse import quote
            get_q = quote("Üsküdar meydanında 2 engelli ve yaşlı vatandaş tahliye bekliyor")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/evacuate?report_text={get_q}", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                evac_get = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(evac_get["triage"]["priority"], "P2_VULNERABLE_EVAC")
                self.assertEqual(evac_get["selected_shelter"]["shelter_id"], "SH-IST-006")
                self.assertTrue(evac_get["dispatch"]["dry_run"])

            # Fail-closed lock on dry_run=false without operator token -> 403
            locked_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/evacuate",
                data=json.dumps({"report_text": "Kadikoy enkaz altinda 2 yarali var", "dry_run": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(locked_req, timeout=5)
            self.assertEqual(ctx.exception.code, 403)

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/evacuate",
                data=json.dumps(
                    {
                        "report_text": "Kadikoy enkaz altinda 2 yarali var acil yardim",
                        "dry_run": True,
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                evac = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(evac["triage"]["priority"], "P1_LIFE_THREAT")
                self.assertIn("triage_ms", evac["trace"])
                self.assertIn("ST_DISTANCE", evac["bigquery_sql"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/eval", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                eval_data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(eval_data["total"], 24)
                self.assertEqual(eval_data["p1_recall"], 1.0)
                self.assertEqual(eval_data["hard"]["fresh"]["total"], 60)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/agent-manifest.json", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
                manifest = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(manifest["networks"][0]["name"], "afet_telsiz_evac")
                self.assertEqual(manifest["networks"][0]["front_man"], "evac_triage_agent")
                self.assertEqual(manifest["networks"][0]["hocon"], "./afet_telsiz_evac.network.json")
                self.assertEqual(manifest["llm_router"]["base_url"], "https://api.otari.ai/api/v1")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/afet_telsiz_evac.network.json", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
                net = json.loads(resp.read().decode("utf-8"))
                self.assertGreaterEqual(len(net["tools"]), 3)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/runtime/index.js", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=3)

    def test_health_returns_fast_when_bigquery_count_blocks(self) -> None:
        import os
        import time
        from unittest.mock import patch
        import server as srv_mod

        with srv_mod._HEALTH_CATALOG_LOCK:
            srv_mod._HEALTH_CATALOG_CACHE.update({"count": None, "fetched_at": 0.0, "refreshing": False})

        def _slow_count(_client=None):
            time.sleep(5.0)
            return 3136

        srv = create_http_server("127.0.0.1", 0)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            with patch.dict(os.environ, {"BQ_PROJECT_ID": "test-project"}):
                with patch.object(srv_mod, "get_bigquery_client", return_value=object()):
                    with patch.object(srv_mod, "get_shelter_catalog_count", side_effect=_slow_count):
                        t0 = time.monotonic()
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=4) as resp:
                            elapsed = time.monotonic() - t0
                            self.assertEqual(resp.status, 200)
                            health = json.loads(resp.read().decode("utf-8"))
                            self.assertTrue(health["ok"])
                            self.assertTrue(health.get("catalogCountPending"))
                            self.assertLess(elapsed, 2.5)
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=3)


class ThreatByKindTests(unittest.TestCase):
    """Danger described without the plain words "trapped", "injured" or "fire"."""

    def assert_priority(self, priority, reports):
        for report in reports:
            with self.subTest(report=report):
                self.assertEqual(triage_emergency_report(report)["priority"], priority)

    def test_danger_in_other_words_is_a_life_threat(self):
        self.assert_priority("P1_LIFE_THREAT", [
            # Fire
            "Alt katta alevler var, Kartal", "perdeler yanıyor yetişin", "the kitchen is on fire", "flames in the stairwell",
            # Heart, stroke, seizure
            "babam felç geçiriyor galiba", "sara nöbeti geçiriyor", "her face is drooping and speech is slurred",
            "hart atack please come", "oksijen tüpü bitti", "nabzı yok", "his chest feels tight",
            # Breathing
            "hava alamıyor morardı", "her throat is closing up", "çocuğun boğazına lokma kaçtı", "he turned blue",
            # Wounds, falls
            "kafası yarıldı", "kanlar içinde", "blood everywhere", "parmağı koptu", "balkondan düştü", "she fell from the roof",
            "bıçaklandı", "somebody got shot", "elini yaktı kötü yanık var",
            # Water, electricity, blast
            "sel sularına kapıldılar", "arabanın çatısındayız su çok hızlı", "the water keeps rising", "two men are drowning",
            "cereyana kapıldı", "he was electrocuted", "tüp patladı", "there was an explosion",
            # Caught inside
            "asansörde kaldık", "ayağı kolonun altında sıkıştı", "sesler geliyor betonun altından", "someone is screaming below the slab",
            "my arm is pinned", "door is jammed we can't leave",
            # Birth, poisoning, not responding
            "doğum başladı", "suyu geldi sancısı var", "my wife is in labor", "the baby is coming now", "bir kutu ilaç içti",
            "he took too many pills", "yerde hareketsiz yatıyor", "kendine gelmiyor", "he is not responding", "babam ölüyor",
            "please send an ambulance",
        ])

    def test_harmless_uses_of_danger_words_are_not_life_threats(self):
        self.assert_priority("P3_GENERAL_EVAC", [
            "Ambulansa gerek yok, sadece çadır lazım", "we don't need an ambulance, just a ride", "ışıklar yanıyor, evdeyiz",
            "trafik sıkıştı, yürüyoruz", "alev yok, duman yok, dışarıdayız", "no flames, no blood, we are all fine",
            "lastik patladı, yolda bekliyoruz", "my phone is dying, where is the park", "durum kontrol altında, park nerede",
            "ağacın altında bekliyoruz", "geri dönüyoruz, yol açık mı", "çok kişi vardı, park doluydu", "köyde hava iyi oluyor",
            "patlama olmadı, iyiyiz", "the shelter fell short of blankets", "we are out of the water bottles",
        ])

    def test_more_people_who_need_accessible_transport(self):
        self.assert_priority("P2_VULNERABLE_EVAC", [
            "babaannem demans", "my wife is 8 months along", "need diapers and baby formula", "my father is blind",
            "yenidoğanımız var", "annem kemoterapi görüyor", "she uses a walker", "eşim felçli, taşınması lazım",
        ])

    def test_unclear_report_is_held_until_someone_asks_about_danger(self):
        for report in ("gelin buraya, Kartal", "we are fine but the man next door is silent, Kartal", "babam yürüyemiyor, Kartal"):
            with self.subTest(report=report):
                triage = triage_emergency_report(report)
                self.assertTrue(triage["confirm_no_danger"])
                sent = dispatch_evacuation(triage, {"name": "Park"}, dispatch_base_url="http://127.0.0.1:9", dry_run=False)
                self.assertEqual(sent["held"], "ask_about_danger")
                self.assertIsNone(sent["job_response"])

    def test_calm_report_needs_no_question(self):
        for report in ("iyiyiz, 3 kişiyiz, Kartal", "everyone is safe, need a ride, Sisli", "Pendik'te toplanma alanı nerede"):
            with self.subTest(report=report):
                self.assertFalse(triage_emergency_report(report)["confirm_no_danger"])

    def test_people_count_without_a_noun(self):
        self.assertEqual(triage_emergency_report("we are 7, at the park")["people_count"], 7)
        self.assertEqual(triage_emergency_report("there are 4 of us")["people_count"], 4)
        self.assertEqual(triage_emergency_report("we are 5 minutes away")["people_count"], 1)

    def test_place_left_behind_is_not_the_location(self):
        self.assertEqual(triage_emergency_report("Kartal'dan Pendik'e yürüdük")["district"], "pendik")
        self.assertEqual(triage_emergency_report("we walked from Fatih to Sisli")["district"], "sisli")
        # Still on the way or not said: ask.
        self.assertFalse(triage_emergency_report("Kartal'dan Pendik'e gitmek istiyoruz")["location_recognized"])


if __name__ == "__main__":
    unittest.main()
