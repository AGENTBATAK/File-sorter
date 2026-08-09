import json
import unittest
from datetime import date
from pathlib import Path

from breakdown.model import Category
from breakdown.pipeline import run, run_file
from breakdown.reports import render_call_sheet, render_csv, render_dood, render_stripboard
from breakdown.schedule import build_schedule, cast_day_counts, day_out_of_days

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "the_last_diner.fountain"

MULTI_LOCATION = """INT. DINER - NIGHT

Maya waits.

MAYA
Coffee.

EXT. HIGHWAY - DAY

The pickup speeds away.

INT. DINER - DAY

Doc opens up.

DOC
Morning.
"""


class TestStripboard(unittest.TestCase):
    def test_scenes_at_the_same_location_are_grouped(self):
        schedule = build_schedule(run(MULTI_LOCATION), start_date=date(2026, 9, 7))
        sets = [strip.scene.set_name for day in schedule.days for strip in day.strips]
        self.assertEqual(sets, ["DINER", "DINER", "HIGHWAY"])

    def test_every_scene_is_scheduled_exactly_once(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, start_date=date(2026, 9, 7))
        scheduled = [s.scene.number for day in schedule.days for s in day.strips]
        self.assertEqual(sorted(scheduled), sorted(s.number for s in breakdown.scenes))

    def test_day_respects_the_page_target(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, eighths_per_day=8, start_date=date(2026, 9, 7))
        for day in schedule.days:
            self.assertTrue(day.eighths <= 8 or len(day.strips) == 1)

    def test_shoot_days_skip_the_weekend(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, eighths_per_day=4, start_date=date(2026, 9, 11))
        for day in schedule.days:
            self.assertLess(day.shoot_date.weekday(), 5)


class TestDayOutOfDays(unittest.TestCase):
    def test_single_day_actor_is_start_work_finish(self):
        breakdown = run(MULTI_LOCATION)
        schedule = build_schedule(breakdown, eighths_per_day=1, start_date=date(2026, 9, 7))
        dood = day_out_of_days(breakdown, schedule)
        self.assertIn("SWF", dood["MAYA"])

    def test_gap_between_work_days_becomes_a_hold(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, eighths_per_day=12, start_date=date(2026, 9, 7))
        dood = day_out_of_days(breakdown, schedule)
        counts = cast_day_counts(dood)
        self.assertTrue(any(c["hold"] > 0 for c in counts.values()))

    def test_paid_days_equal_work_plus_hold(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, eighths_per_day=12, start_date=date(2026, 9, 7))
        counts = cast_day_counts(day_out_of_days(breakdown, schedule))
        for totals in counts.values():
            self.assertEqual(totals["paid"], totals["work"] + totals["hold"])

    def test_row_length_matches_the_number_of_shoot_days(self):
        breakdown = run_file(SAMPLE)
        schedule = build_schedule(breakdown, eighths_per_day=12, start_date=date(2026, 9, 7))
        dood = day_out_of_days(breakdown, schedule)
        for row in dood.values():
            self.assertEqual(len(row), len(schedule.days))


class TestReports(unittest.TestCase):
    def setUp(self):
        self.breakdown = run_file(SAMPLE)
        self.schedule = build_schedule(
            self.breakdown, eighths_per_day=12, start_date=date(2026, 9, 7)
        )

    def test_json_is_serializable_and_complete(self):
        payload = json.loads(json.dumps(self.breakdown.to_dict()))
        self.assertEqual(payload["stats"]["scenes"], len(self.breakdown.scenes))
        self.assertTrue(payload["elements"])
        self.assertIn("mentions", payload["scenes"][0])

    def test_csv_has_one_row_per_mention(self):
        rows = render_csv(self.breakdown).strip().splitlines()
        expected = sum(len(s.mentions) for s in self.breakdown.scenes)
        self.assertEqual(len(rows) - 1, expected)
        self.assertTrue(rows[0].startswith("scene,int_ext,set,time_of_day"))

    def test_stripboard_lists_every_day(self):
        text = render_stripboard(self.breakdown, self.schedule)
        for day in self.schedule.days:
            self.assertIn(f"DAY {day.index}", text)

    def test_call_sheet_names_the_days_cast_and_location(self):
        text = render_call_sheet(self.breakdown, self.schedule, 1)
        day = self.schedule.days[0]
        self.assertIn(day.sets[0], text)
        for name in day.cast:
            self.assertIn(name, text)

    def test_dood_legend_is_present(self):
        self.assertIn("SW start work", render_dood(self.breakdown, self.schedule))


class TestSampleScript(unittest.TestCase):
    def test_sample_parses_into_the_expected_shape(self):
        breakdown = run_file(SAMPLE)
        self.assertEqual(len(breakdown.scenes), 15)
        self.assertEqual(breakdown.title, "The Last Diner")
        names = {e.name for e in breakdown.elements_of(Category.CAST)}
        self.assertEqual(names, {"MAYA", "DOC", "AGENT SMITH", "SHERIFF BRODY"})

    def test_key_props_are_found(self):
        breakdown = run_file(SAMPLE)
        props = " ".join(e.name for e in breakdown.elements_of(Category.PROPS))
        for expected in ("revolver", "briefcase", "ledger", "photograph", "mug"):
            self.assertIn(expected, props)

    def test_stunts_and_effects_are_flagged(self):
        breakdown = run_file(SAMPLE)
        self.assertTrue(breakdown.elements_of(Category.STUNTS))
        self.assertTrue(breakdown.elements_of(Category.SPECIAL_EFFECTS))


if __name__ == "__main__":
    unittest.main()
