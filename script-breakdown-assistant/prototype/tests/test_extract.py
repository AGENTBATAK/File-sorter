import unittest

from breakdown.model import Category
from breakdown.pipeline import run


def breakdown_of(action: str, heading: str = "INT. DINER - NIGHT"):
    return run(f"{heading}\n\n{action}\n")


def categories_for(action: str, surface_contains: str) -> set[str]:
    result = breakdown_of(action)
    return {
        m.category
        for scene in result.scenes
        for m in scene.mentions
        if surface_contains.lower() in m.surface.lower()
    }


def mention_for(action: str, surface_contains: str):
    result = breakdown_of(action)
    for scene in result.scenes:
        for mention in scene.mentions:
            if surface_contains.lower() in mention.surface.lower():
                return mention
    return None


class TestElementCategories(unittest.TestCase):
    def test_handled_object_is_a_prop(self):
        self.assertIn(Category.PROPS, categories_for("Maya grabs a revolver.", "revolver"))

    def test_garment_is_wardrobe_not_a_prop(self):
        self.assertEqual(
            categories_for("He buttons his leather jacket.", "jacket"), {Category.WARDROBE}
        )

    def test_untouched_furniture_is_set_dressing(self):
        self.assertIn(
            Category.SET_DRESSING, categories_for("A jukebox glows in the corner.", "jukebox")
        )

    def test_handled_furniture_is_promoted_to_a_prop(self):
        self.assertIn(
            Category.PROPS, categories_for("Maya throws a chair through the window.", "chair")
        )

    def test_vehicle_detected(self):
        self.assertIn(Category.VEHICLES, categories_for("A black sedan idles.", "sedan"))

    def test_animal_detected(self):
        self.assertIn(Category.ANIMALS, categories_for("A dog barks behind the fence.", "dog"))


class TestConfidence(unittest.TestCase):
    def test_handling_raises_confidence_above_mere_presence(self):
        handled = mention_for("Maya grabs the revolver.", "revolver")
        present = mention_for("A revolver lies on the counter.", "revolver")
        self.assertGreater(handled.confidence, present.confidence)

    def test_dialogue_mentions_are_discounted_and_marked(self):
        result = run(
            "INT. DINER - NIGHT\n\nMaya waits.\n\nMAYA\nBring me the revolver.\n"
        )
        mentions = [
            m for s in result.scenes for m in s.mentions if "revolver" in m.surface.lower()
        ]
        self.assertTrue(mentions)
        self.assertLess(mentions[0].confidence, 0.5)
        self.assertEqual(mentions[0].note, "mentioned in dialogue")

    def test_low_confidence_tags_are_reported_for_review(self):
        result = breakdown_of("A jukebox glows in the corner.")
        self.assertTrue(result.low_confidence_mentions())


class TestPrecisionGuards(unittest.TestCase):
    def test_verb_homograph_is_not_an_element(self):
        self.assertEqual(categories_for("Rain hammers the windows.", "hammer"), set())

    def test_same_word_as_a_noun_phrase_is_an_element(self):
        self.assertIn(Category.PROPS, categories_for("Maya lifts a hammer.", "hammer"))

    def test_modifiers_are_folded_into_the_surface_form(self):
        mention = mention_for("Maya turns a chipped enamel mug in her hands.", "mug")
        self.assertEqual(mention.surface, "chipped enamel mug")

    def test_modifier_expansion_stops_at_a_preposition(self):
        mention = mention_for("The road runs between the cornfields.", "cornfield")
        self.assertEqual(mention.surface, "cornfields")

    def test_nested_spans_are_suppressed(self):
        result = breakdown_of("Smith wears a grey trench coat.")
        surfaces = [
            m.surface for s in result.scenes for m in s.mentions if m.category == Category.WARDROBE
        ]
        self.assertEqual(surfaces, ["grey trench coat"])

    def test_signage_in_caps_is_not_a_cast_member(self):
        result = breakdown_of("She turns the sign from CLOSED to OPEN.")
        cast = [e.name for e in result.elements_of(Category.CAST)]
        self.assertNotIn("CLOSED", cast)
        self.assertNotIn("OPEN", cast)

    def test_camera_direction_in_caps_is_not_a_cast_member(self):
        result = breakdown_of("ANGLE ON the door as it swings open.")
        self.assertEqual([e.name for e in result.elements_of(Category.CAST)], [])


class TestSceneFlags(unittest.TestCase):
    def test_stunt_flag(self):
        self.assertIn(Category.STUNTS, categories_for("Maya tackles Smith to the floor.", "tackle"))

    def test_effects_flag(self):
        self.assertIn(
            Category.SPECIAL_EFFECTS, categories_for("The car explodes in a ball of fire.", "explod")
        )

    def test_vfx_flag(self):
        self.assertIn(
            Category.VISUAL_EFFECTS, categories_for("A hologram flickers above the table.", "hologram")
        )

    def test_makeup_flag(self):
        self.assertIn(
            Category.MAKEUP_HAIR, categories_for("A bruise darkens his cheekbone.", "bruise")
        )


class TestEvidence(unittest.TestCase):
    def test_every_mention_points_at_the_text_that_produced_it(self):
        result = run(
            "INT. DINER - NIGHT\n\nMaya grabs a chipped enamel mug from the counter.\n"
        )
        scene = result.scenes[0]
        for mention in scene.mentions:
            if mention.span == (0, 0):
                continue  # cue-derived cast mentions reference the cue, not a span
            start, end = mention.span
            self.assertEqual(scene.body[start:end], mention.surface)

    def test_handled_props_record_the_verb_as_evidence(self):
        mention = mention_for("Maya grabs a revolver.", "revolver")
        self.assertEqual(mention.note, "handled (grabs)")

    def test_props_are_attributed_to_the_character_handling_them(self):
        result = run(
            "INT. DINER - NIGHT\n\nMAYA grabs a revolver from the counter.\n"
        )
        mention = next(
            m for s in result.scenes for m in s.mentions if "revolver" in m.surface
        )
        self.assertEqual(mention.attributed_to, "MAYA")


if __name__ == "__main__":
    unittest.main()
