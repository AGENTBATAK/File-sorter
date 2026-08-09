import unittest

from breakdown.model import LineType
from breakdown.segment import (
    classify_lines,
    is_character_cue,
    is_scene_heading,
    page_eighths,
    parse_heading,
    parse_script,
)


class TestHeadings(unittest.TestCase):
    def test_standard_slugline(self):
        parsed = parse_heading("INT. ROADSIDE DINER - NIGHT")
        self.assertEqual(parsed["int_ext"], "INT")
        self.assertEqual(parsed["set_name"], "ROADSIDE DINER")
        self.assertEqual(parsed["time_of_day"], "NIGHT")
        self.assertEqual(parsed["confidence"], 1.0)

    def test_numbered_slugline_keeps_scene_number(self):
        parsed = parse_heading("12A  EXT. HIGHWAY - DAY")
        self.assertEqual(parsed["number"], "12A")
        self.assertEqual(parsed["int_ext"], "EXT")
        self.assertEqual(parsed["set_name"], "HIGHWAY")

    def test_trailing_scene_number_is_stripped(self):
        parsed = parse_heading("INT. KITCHEN - DAY   42")
        self.assertEqual(parsed["number"], "42")
        self.assertEqual(parsed["set_name"], "KITCHEN")
        self.assertEqual(parsed["time_of_day"], "DAY")

    def test_int_ext_variants_normalize(self):
        for raw in ("INT./EXT. CAR - DAY", "I/E CAR - DAY", "EXT./INT. CAR - DAY"):
            self.assertEqual(parse_heading(raw)["int_ext"], "INT/EXT", raw)

    def test_compound_set_name_survives(self):
        parsed = parse_heading("EXT. ROADSIDE DINER - PARKING LOT - NIGHT")
        self.assertEqual(parsed["set_name"], "ROADSIDE DINER - PARKING LOT")
        self.assertEqual(parsed["time_of_day"], "NIGHT")

    def test_missing_time_of_day_lowers_confidence_rather_than_guessing(self):
        parsed = parse_heading("INT. WAREHOUSE")
        self.assertEqual(parsed["time_of_day"], "UNKNOWN")
        self.assertLess(parsed["confidence"], 0.7)

    def test_interior_spelled_out(self):
        self.assertEqual(parse_heading("INTERIOR HOSPITAL - DAY")["int_ext"], "INT")

    def test_words_starting_with_int_are_not_headings(self):
        self.assertFalse(is_scene_heading("INTENSE silence fills the room."))
        self.assertFalse(is_scene_heading("CUT TO:"))

    def test_fountain_forced_heading(self):
        self.assertTrue(is_scene_heading(".THE VOID"))
        self.assertFalse(is_scene_heading("..not a heading"))


class TestCharacterCues(unittest.TestCase):
    def test_plain_cue(self):
        self.assertTrue(is_character_cue("MAYA"))

    def test_cue_with_extension(self):
        self.assertTrue(is_character_cue("MAYA (CONT'D)"))
        self.assertTrue(is_character_cue("SMITH (V.O.)"))

    def test_camera_direction_is_not_a_cue(self):
        for line in ("ANGLE ON THE DOOR", "CUT TO:", "INT. DINER - DAY", "FADE OUT."):
            self.assertFalse(is_character_cue(line), line)

    def test_sentence_case_action_is_not_a_cue(self):
        self.assertFalse(is_character_cue("Maya turns the mug in her hands."))


class TestClassification(unittest.TestCase):
    def test_dialogue_block(self):
        lines = [
            "INT. DINER - NIGHT",
            "",
            "Maya sits alone.",
            "",
            "MAYA",
            "(quietly)",
            "I'm waiting on someone.",
            "",
            "She stands.",
        ]
        types = classify_lines(lines)
        self.assertEqual(types[0], LineType.SCENE_HEADING)
        self.assertEqual(types[2], LineType.ACTION)
        self.assertEqual(types[4], LineType.CHARACTER)
        self.assertEqual(types[5], LineType.PARENTHETICAL)
        self.assertEqual(types[6], LineType.DIALOGUE)
        self.assertEqual(types[8], LineType.ACTION)


class TestSceneParsing(unittest.TestCase):
    SCRIPT = """Title: Test Script

INT. DINER - NIGHT

Maya sits alone.

MAYA
Coffee.

INT. DINER - KITCHEN - CONTINUOUS

Doc pours a cup.

EXT. HIGHWAY - DAY

The pickup speeds away.
"""

    def test_scene_count_and_order(self):
        title, _, scenes = parse_script(self.SCRIPT)
        self.assertEqual(title, "Test Script")
        self.assertEqual(len(scenes), 3)
        self.assertEqual([s.number for s in scenes], ["1", "2", "3"])

    def test_continuous_inherits_previous_time_of_day(self):
        _, _, scenes = parse_script(self.SCRIPT)
        self.assertEqual(scenes[1].time_of_day, "NIGHT")

    def test_speaking_characters_captured(self):
        _, _, scenes = parse_script(self.SCRIPT)
        self.assertEqual(scenes[0].speaking_characters, ["MAYA"])

    def test_front_matter_is_ignored(self):
        _, _, scenes = parse_script(self.SCRIPT)
        self.assertNotIn("Title:", scenes[0].body)

    def test_page_eighths_never_zero(self):
        self.assertEqual(page_eighths(0), 1)
        self.assertEqual(page_eighths(55), 8)
        self.assertEqual(page_eighths(28), 4)

    def test_continued_markers_are_stripped(self):
        _, _, scenes = parse_script(
            "INT. DINER - NIGHT\n\n(CONTINUED)\n\nMaya waits.\n"
        )
        self.assertNotIn("CONTINUED", scenes[0].body)


if __name__ == "__main__":
    unittest.main()
