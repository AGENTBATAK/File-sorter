import unittest

from breakdown.link import resolve_character_aliases
from breakdown.model import Category
from breakdown.pipeline import run


class TestAliasResolution(unittest.TestCase):
    def test_title_variant_folds_into_the_full_name(self):
        canonical = resolve_character_aliases(["SMITH", "AGENT SMITH"], {})
        self.assertEqual(canonical["SMITH"], "AGENT SMITH")
        self.assertEqual(canonical["AGENT SMITH"], "AGENT SMITH")

    def test_surname_folds_into_full_name(self):
        canonical = resolve_character_aliases(["BRODY", "SHERIFF BRODY"], {})
        self.assertEqual(canonical["BRODY"], "SHERIFF BRODY")

    def test_characters_who_speak_together_are_never_merged(self):
        canonical = resolve_character_aliases(
            ["SMITH", "AGENT SMITH"], {"AGENT SMITH": {"SMITH"}}
        )
        self.assertEqual(canonical["SMITH"], "SMITH")

    def test_unrelated_names_are_left_alone(self):
        canonical = resolve_character_aliases(["MAYA", "DOC"], {})
        self.assertEqual(canonical["MAYA"], "MAYA")
        self.assertEqual(canonical["DOC"], "DOC")

    def test_aliases_are_merged_end_to_end(self):
        script = (
            "EXT. LOT - NIGHT\n\n"
            "AGENT SMITH steps out of the car.\n\n"
            "INT. DINER - NIGHT\n\n"
            "Smith sits down.\n\n"
            "SMITH\nCoffee.\n"
        )
        result = run(script)
        cast = [e.name for e in result.elements_of(Category.CAST)]
        self.assertEqual(cast, ["AGENT SMITH"])
        self.assertEqual(result.elements_of(Category.CAST)[0].scene_numbers, ["1", "2"])


class TestElementIdentity(unittest.TestCase):
    def test_one_element_spans_the_scenes_it_appears_in(self):
        script = (
            "INT. DINER - NIGHT\n\nMaya grabs the revolver.\n\n"
            "EXT. HIGHWAY - DAY\n\nShe reloads the revolver.\n"
        )
        result = run(script)
        props = [e for e in result.elements_of(Category.PROPS) if "revolver" in e.name]
        self.assertEqual(len(props), 1)
        self.assertEqual(props[0].scene_numbers, ["1", "2"])

    def test_plural_and_singular_forms_are_one_element(self):
        script = (
            "INT. HALL - DAY\n\nHe drops the keys.\n\n"
            "INT. CAR - DAY\n\nHe turns the key.\n"
        )
        result = run(script)
        keys = [e for e in result.elements_of(Category.PROPS) if "key" in e.name]
        self.assertEqual(len(keys), 1)

    def test_handled_once_means_prop_everywhere(self):
        script = (
            "INT. DINER - NIGHT\n\nA counter runs the length of the room.\n\n"
            "INT. DINER - DAY\n\nDoc wipes the counter.\n"
        )
        result = run(script)
        categories = {
            m.category
            for s in result.scenes
            for m in s.mentions
            if "counter" in m.surface.lower()
        }
        self.assertEqual(categories, {Category.PROPS})

    def test_element_carries_department_and_evidence_count(self):
        result = run("INT. DINER - NIGHT\n\nMaya grabs the revolver.\n")
        element = result.elements_of(Category.PROPS)[0]
        self.assertEqual(element.department, "Props")
        self.assertEqual(element.mention_count, 1)
        self.assertTrue(element.attributes.get("hero"))

    def test_scene_shows_one_tag_per_element(self):
        result = run(
            "INT. DINER - NIGHT\n\nMaya grabs the revolver. She holsters the revolver.\n"
        )
        revolvers = [
            m for s in result.scenes for m in s.mentions if "revolver" in m.surface.lower()
        ]
        self.assertEqual(len(revolvers), 1)


if __name__ == "__main__":
    unittest.main()
