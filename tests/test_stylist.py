"""Free tests: no API calls, no network. Run: python -m unittest discover tests"""
import json
import os
import sys
import unittest
from datetime import date
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "stylist"), os.path.join(ROOT, "evals")]
import checks  # noqa: E402
import run  # noqa: E402
import stylist  # noqa: E402

with open(stylist.CATALOG_PATH) as f:
    CLOSET = json.load(f)

MILD = {"feels_min": 60, "feels_min_c": 16, "weather_code": 1, "precip_chance": 5, "precip_in": 0}
COLD = {**MILD, "feels_min": 30, "feels_min_c": -1}
HOT = {**MILD, "feels_min": 85, "feels_min_c": 29}
RAIN = {**MILD, "weather_code": 63, "precip_chance": 90, "precip_in": 0.4}
SNOW = {**COLD, "weather_code": 73, "precip_chance": 90, "precip_in": 0.4}
USAGE = SimpleNamespace(input_tokens=100, output_tokens=50, cache_creation_input_tokens=0, cache_read_input_tokens=900)
BASE = ["white_tee_01", "straight_leg_jeans_01", "white_sneakers_01", "canvas_tote_01"]


def look(*ids):
    return {"title": "Look", "item_ids": list(ids), "why": "", "styling_tip": ""}


class Rules(unittest.TestCase):
    def problems(self, *ids, weather=MILD, closet=CLOSET):
        return " ".join(checks.check_outfits([look(*ids)], closet, weather))

    def test_complete_looks_pass(self):
        self.assertEqual("", self.problems(*BASE))
        self.assertEqual("", self.problems("wrap_dress_01", "flat_sandals_01", "shoulder_bag_01"))
        self.assertEqual("", self.problems("leggings_01", "sports_bra_01", "running_trainers_01", "backpack_01"))

    def test_missing_slots(self):
        self.assertIn("no bottom", self.problems("white_tee_01", "white_sneakers_01", "canvas_tote_01"))
        self.assertIn("no shoes", self.problems(*BASE[:2], "canvas_tote_01"))
        self.assertIn("no bag", self.problems(*BASE[:3]))
        self.assertIn("no bag", self.problems(*BASE[:3], "wallet_01"))

    def test_slot_the_closet_cannot_fill_is_fine(self):
        closet = {i: p for i, p in CLOSET.items() if p["category"] != "shoes" and p["item"] != "slippers"}
        self.assertEqual("", self.problems(*BASE[:2], "canvas_tote_01", closet=closet))

    def test_one_piece_per_slot_but_layers_allowed(self):
        self.assertIn("more than one pair", self.problems(*BASE, "loafers_01"))
        self.assertIn("more than one bag", self.problems(*BASE, "mini_bag_01"))
        self.assertIn("more than one coat", self.problems(*BASE, "camel_wool_coat_01", "puffer_jacket_01"))
        self.assertIn("more than once", self.problems(*BASE, "white_tee_01"))
        self.assertEqual("", self.problems(*BASE, "blazer_02", "camel_wool_coat_01"))
        self.assertEqual("", self.problems(*BASE, "luggage_suitcase_01"))

    def test_weather(self):
        self.assertIn("no warm coat", self.problems(*BASE, weather=COLD))
        self.assertEqual("", self.problems(*BASE, "puffer_jacket_01", weather=COLD))
        self.assertIn("too warm", self.problems(*BASE, "wool_blanket_scarf_01", weather=HOT))
        self.assertIn("nothing for the rain", self.problems(*BASE, weather=RAIN))
        self.assertEqual("", self.problems(*BASE, "umbrella_01", weather=RAIN))
        trainers = [*BASE[:2], "running_trainers_01", "canvas_tote_01"]  # "trainers" contains "rain"
        self.assertIn("nothing for the rain", self.problems(*trainers, weather=RAIN))
        self.assertIn("suede shoes", self.problems(*BASE[:2], "mules_01", "canvas_tote_01", "umbrella_01", weather=RAIN))
        light = {**SNOW, "weather_code": 71}
        self.assertIn("open shoes", self.problems(*BASE[:2], "slides_01", "canvas_tote_01", "puffer_jacket_01", weather=light))
        boots = [*BASE[:2], "combat_boots_01", "canvas_tote_01", "puffer_jacket_01"]
        self.assertEqual("", self.problems(*boots, weather=light))
        self.assertIn("won't keep the snow out", self.problems(*boots, weather=SNOW))
        no_snow_shoes = {i: p for i, p in CLOSET.items() if p["item"] not in ("snow_boots", "rain_boots")}
        self.assertEqual("", self.problems(*boots, weather=SNOW, closet=no_snow_shoes))
        suede = [*BASE[:2], "snow_boots_01", "canvas_tote_01", "puffer_jacket_01"]
        self.assertIn("won't keep the snow out", self.problems(*suede, weather=SNOW))  # there are rubber boots too
        self.assertEqual("", self.problems(*BASE[:2], "rain_boots_01", "canvas_tote_01", "puffer_jacket_01", weather=SNOW))
        self.assertEqual("", self.problems(*suede, weather=SNOW, closet={i: p for i, p in CLOSET.items() if i != "rain_boots_01"}))

    def test_number_of_looks(self):
        other = look("black_tee_01", "white_jeans_01", "loafers_01", "mini_bag_01")
        self.assertIn("2 were asked for", " ".join(checks.check_outfits([look(*BASE)], CLOSET, MILD, 2)))
        self.assertEqual([], checks.check_outfits([look(*BASE), other], CLOSET, MILD, 2))
        self.assertIn("same main clothes", " ".join(checks.check_outfits([look(*BASE), look(*BASE)], CLOSET, MILD, 2)))
        layered = look(*BASE, "cardigan_02")
        self.assertIn("same main clothes", " ".join(checks.check_outfits([layered, look(*BASE)], CLOSET, MILD, 2)))
        tiny = {i: CLOSET[i] for i in BASE}
        self.assertEqual([], checks.check_outfits([look(*BASE)], tiny, MILD, 3))


class PresentOutfits(unittest.TestCase):
    """The tool that sends problems back to Claude."""

    def setUp(self):
        self.result = {}
        self.weather, _, self.present = stylist.make_tools(CLOSET, self.result, 1, lambda *a: run.case_weather(
            {"date": "2026-05-01", "weather": {"place": "Rome, Lazio, Italy", "cc": "IT", "temp": [60, 70], "feels": [60, 70],
                                               "code": 1, "chance": 0, "inches": 0, "wind": 5}}))

    def ask_weather(self):
        self.weather.call({"location": "Rome", "date": "2026-05-01", "start_hour": 9, "end_hour": 12})

    def offer(self, *ids):
        return self.present.call({"vibe": "v", "weather_summary": "w", "outfits": [look(*ids)]})

    def test_good_outfit_is_saved(self):
        self.ask_weather()
        self.assertTrue(self.offer(*BASE).startswith("Saved"))
        self.assertEqual([], self.result["best"]["problems"])

    def test_weather_has_to_be_checked_first(self):
        self.assertIn("get_weather", self.offer(*BASE))

    def test_gives_up_after_max_fixes_but_never_accepts_unknown_ids(self):
        self.ask_weather()
        self.assertIn("no bag", self.offer(*BASE[:3]))
        self.assertIn("no bottom", self.offer("white_tee_01", "white_sneakers_01", "canvas_tote_01"))
        self.assertIn("not in the closet", self.offer("made_up_01"))
        self.assertIn("not in the closet", self.offer("made_up_01"))
        self.assertTrue(self.offer(*BASE[:2], "canvas_tote_01").startswith("Saved"))
        self.assertIn("no shoes", self.result["best"]["problems"][0])


    def test_same_problem_twice_is_accepted_as_deliberate(self):
        self.ask_weather()
        self.assertIn("no shoes", self.offer(*BASE[:2], "canvas_tote_01"))
        self.assertTrue(self.offer(*BASE[:2], "canvas_tote_01").startswith("Saved"))
        self.assertIn("no shoes", self.result["best"]["problems"][0])


class Recommend(unittest.TestCase):
    """The whole of recommend(), with a scripted stand-in for Claude."""

    def test_record(self):
        def fake_runner(**kw):
            tools = {t.name: t for t in kw["tools"]}
            tools["get_weather"].call({"location": "New York", "date": "2026-05-01", "start_hour": 9, "end_hour": 12})
            for ids in (BASE[:3], BASE):  # forgets the bag, then fixes it
                tools["present_outfits"].call({"vibe": "easy", "weather_summary": "Mild.", "outfits": [look(*ids)]})
            yield SimpleNamespace(content=[], stop_reason="end_turn", usage=USAGE)

        case = {"date": "2026-05-01", "weather": {"place": "New York, New York, United States", "cc": "US", "temp": [60, 70],
                                                  "feels": [60, 70], "code": 1, "chance": 0, "inches": 0, "wind": 5}}
        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(tool_runner=fake_runner)))
        with mock.patch.object(stylist.anthropic, "Anthropic", return_value=client):
            rec = stylist.recommend("lunch", n_outfits=1, catalog=CLOSET, today=date(2026, 5, 1),
                                    forecast=run.case_forecast(case), save=False)
        self.assertEqual((2, []), (rec["checks"]["attempts"], rec["checks"]["unresolved"]))
        self.assertEqual(1, len(rec["checks"]["sent_back"]))
        self.assertEqual((1, 1000, 900), tuple(rec["stats"][k] for k in ("model_calls", "input_tokens", "cached_tokens")))
        self.assertEqual(BASE, [i["id"] for i in rec["outfits"][0]["items"]])
        self.assertIn("no bag", rec["attempts"][0]["problems"][0])

    def test_follow_up(self):
        seen = {}

        def fake_runner(**kw):
            seen["request"] = kw["messages"][0]["content"]
            tools = {t.name: t for t in kw["tools"]}
            # no get_weather call: the earlier forecast still holds. One look instead of two is fine if asked for.
            seen["reply"] = tools["present_outfits"].call({"vibe": "easy", "weather_summary": "Mild.", "outfits": [look(*BASE)]})
            yield SimpleNamespace(content=[], stop_reason="end_turn", usage=USAGE)

        sky = run.case_weather({"date": "2026-05-01", "weather": {"place": "New York, New York, United States", "cc": "US",
                                "temp": [60, 70], "feels": [60, 70], "code": 1, "chance": 0, "inches": 0, "wind": 5}})
        previous = {"outfits": [look(*BASE), look("wrap_dress_01", "mules_01", "mini_bag_01")], "weather": sky, "changes": ["no heels"]}
        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(tool_runner=fake_runner)))
        with mock.patch.object(stylist.anthropic, "Anthropic", return_value=client):
            rec = stylist.recommend("lunch", when="2026-05-01", n_outfits=2, catalog=CLOSET, today=date(2026, 5, 1),
                                    previous=previous, change="just the first look please", save=False)
        self.assertTrue(seen["reply"].startswith("Saved"))
        for text in ("mules_01", "no heels", "just the first look please"):
            self.assertIn(text, seen["request"])
        self.assertEqual(["no heels", "just the first look please"], rec["changes"])

    def test_record_ids_cannot_leave_the_folder(self):
        for bad in ("../closet/catalog", "20260501_101010_x/../../closet/catalog", "", "20260501_101010_missing"):
            with self.assertRaises(stylist.StylistError):
                stylist.load_record(bad)

    def test_dates(self):
        friday = date(2026, 5, 1)
        self.assertEqual(date(2026, 5, 2), stylist.resolve_date("tomorrow", friday))
        self.assertEqual(date(2026, 5, 8), stylist.resolve_date("Friday", friday))
        self.assertEqual(date(2026, 5, 4), stylist.resolve_date("monday", friday))


if __name__ == "__main__":
    unittest.main()
