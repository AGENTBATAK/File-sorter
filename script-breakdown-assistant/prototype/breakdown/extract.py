"""Element extraction: find the production elements implied by each scene's text.

Two strategies run side by side, mirroring section 5.3 of the solution document:

* Head-noun matching against category lexicons, with the surrounding modifiers pulled into the
  surface form so the tag reads the way a department would write it.
* Trigger-phrase matching for the categories that are *events* rather than objects — stunts,
  effects, and makeup are properties of an action, not nouns you can point at.

Confidence is calibrated so that the interaction signal matters: an object a character handles
is a prop with high confidence, the same object sitting in the room is set dressing with low
confidence. Nothing is dropped, things are only demoted, because a false negative costs a shoot
day and a false positive costs one click.
"""

from __future__ import annotations

import re

from .lexicons import (
    AMBIGUOUS_NOUN_VERBS,
    BACKGROUND_NOUNS,
    DETERMINERS,
    MANIPULATION_VERBS,
    PHRASE_BOUNDARIES,
    STOP_MODIFIERS,
    category_lexicons,
    trigger_sets,
)
from .lexicons import NON_CHARACTER_CAPS
from .model import Category, Mention, Scene, Source

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
CAPS_NAME_RE = re.compile(r"\b([A-Z][A-Z'\-]{2,}(?:\s+[A-Z][A-Z'\-]{1,})*)\b")

BASE_CONFIDENCE = {
    Category.WARDROBE: 0.72,
    Category.VEHICLES: 0.80,
    Category.ANIMALS: 0.82,
    Category.PROPS: 0.62,
    Category.SPECIAL_EQUIPMENT: 0.70,
    Category.GREENERY: 0.50,
    Category.BACKGROUND: 0.70,
    Category.SET_DRESSING: 0.55,
}

INTERACTED_CONFIDENCE = {
    Category.WARDROBE: 0.88,
    Category.VEHICLES: 0.86,
    Category.ANIMALS: 0.86,
    Category.PROPS: 0.88,
    Category.SPECIAL_EQUIPMENT: 0.78,
    Category.GREENERY: 0.55,
    Category.BACKGROUND: 0.72,
    # Set dressing that a character handles is a prop, so this entry is the promoted value.
    Category.SET_DRESSING: 0.75,
}

DIALOGUE_DISCOUNT = 0.55


def singularize(word: str) -> str:
    lower = word.lower()
    if lower.endswith("ies") and len(lower) > 4:
        return lower[:-3] + "y"
    for suffix in ("ses", "xes", "zes", "ches", "shes"):
        if lower.endswith(suffix) and len(lower) > len(suffix) + 1:
            return lower[: -len("es")]
    if lower.endswith("s") and not lower.endswith("ss") and len(lower) > 3:
        return lower[:-1]
    return lower


def _lookup(word: str) -> tuple[str, str] | None:
    """Return (category, normalized head noun) for a token, honouring lexicon precedence."""
    lower = word.lower()
    singular = singularize(word)
    for category, lexicon in category_lexicons().items():
        if lower in lexicon:
            return category, singular
        if singular in lexicon:
            return category, singular
    return None


def _tokens(text: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), m.group(0)) for m in TOKEN_RE.finditer(text)]


def _same_sentence(text: str, left_end: int, right_start: int) -> bool:
    return not any(ch in text[left_end:right_start] for ch in ".!?;")


def _interaction_verb(text: str, tokens: list[tuple[int, int, str]], index: int) -> str | None:
    """Look back a short window for a verb implying the object is handled."""
    for j in range(max(0, index - 6), index):
        _, end, word = tokens[j]
        if word.lower() in MANIPULATION_VERBS and _same_sentence(text, end, tokens[index][0]):
            return word.lower()
    return None


def _is_noun_phrase(text: str, tokens: list[tuple[int, int, str]], index: int) -> bool:
    """Guard for words that are as often verbs as nouns; require a determiner to accept them."""
    if singularize(tokens[index][2]) not in AMBIGUOUS_NOUN_VERBS:
        return True
    for j in range(max(0, index - 3), index):
        _, end, word = tokens[j]
        if word.lower() in DETERMINERS and _same_sentence(text, end, tokens[index][0]):
            return True
    return False


def _expand_modifiers(text: str, tokens: list[tuple[int, int, str]], index: int) -> int:
    """Walk left over adjectives so 'mug' becomes 'chipped enamel mug'."""
    start = tokens[index][0]
    taken = 0
    j = index - 1
    while j >= 0 and taken < 3:
        tok_start, tok_end, word = tokens[j]
        if not _same_sentence(text, tok_end, start):
            break
        lower = word.lower()
        if (
            lower in STOP_MODIFIERS
            or lower in PHRASE_BOUNDARIES
            or lower in MANIPULATION_VERBS
            or word[0].isupper()
        ):
            break
        if text[tok_end:start].strip() not in ("", "-"):
            break
        start = tok_start
        taken += 1
        j -= 1
    return start


def _caps_characters(text: str, known: set[str]) -> list[tuple[int, int, str, float]]:
    """All-caps names in action lines, which is how screenplays introduce characters."""
    found = []
    for match in CAPS_NAME_RE.finditer(text):
        name = match.group(1).strip()
        upper = name.upper()
        if upper in NON_CHARACTER_CAPS or any(
            upper.startswith(prefix + " ") for prefix in NON_CHARACTER_CAPS
        ):
            continue
        preceding = text[: match.start()].rstrip().split()
        if preceding and preceding[-1].lower() in PHRASE_BOUNDARIES and upper not in known:
            continue  # "from CLOSED to OPEN" is signage, not a cast member
        if _lookup(name.split()[-1]) and upper not in known:
            continue  # e.g. MUSTANG is a vehicle, not a character
        if upper in BACKGROUND_NOUNS or singularize(upper).upper() in {
            n.upper() for n in BACKGROUND_NOUNS
        }:
            continue
        confidence = 0.96 if upper in known else 0.80
        found.append((match.start(), match.end(), upper, confidence))
    return found


def extract_scene(scene: Scene, known_characters: set[str]) -> list[Mention]:
    mentions: list[Mention] = []

    for name in scene.speaking_characters:
        mentions.append(
            Mention(
                surface=name,
                category=Category.CAST,
                scene_number=scene.number,
                span=(0, 0),
                confidence=0.99,
                source=Source.RULE,
                element_key=f"{Category.CAST}:{name}",
                note="speaking",
            )
        )

    last_character: str | None = scene.speaking_characters[0] if scene.speaking_characters else None

    for offset, text in scene.action_spans:
        for start, end, name, confidence in _caps_characters(text, known_characters):
            last_character = name
            mentions.append(
                Mention(
                    surface=name,
                    category=Category.CAST,
                    scene_number=scene.number,
                    span=(offset + start, offset + end),
                    confidence=confidence,
                    source=Source.RULE,
                    element_key=f"{Category.CAST}:{name}",
                )
            )

        mentions.extend(
            _extract_from_text(
                scene, text, offset, last_character, known_characters, in_dialogue=False
            )
        )

    for offset, speaker, text in scene.dialogue_spans:
        mentions.extend(
            _extract_from_text(
                scene, text, offset, speaker or None, known_characters, in_dialogue=True
            )
        )

    return mentions


def _extract_from_text(
    scene: Scene,
    text: str,
    offset: int,
    attributed_to: str | None,
    known_characters: set[str],
    in_dialogue: bool,
) -> list[Mention]:
    mentions: list[Mention] = []
    tokens = _tokens(text)

    for index, (_start, end, word) in enumerate(tokens):
        if word.upper() in known_characters:
            continue
        hit = _lookup(word)
        if not hit or not _is_noun_phrase(text, tokens, index):
            continue
        category, head = hit

        verb = _interaction_verb(text, tokens, index)
        if verb and category == Category.SET_DRESSING:
            category, note = Category.PROPS, f"handled ({verb})"
        elif verb:
            note = f"handled ({verb})"
        else:
            note = None

        confidence = (INTERACTED_CONFIDENCE if verb else BASE_CONFIDENCE)[category]
        if in_dialogue:
            confidence *= DIALOGUE_DISCOUNT
            note = "mentioned in dialogue"

        surface_start = _expand_modifiers(text, tokens, index)
        surface = text[surface_start:end]

        mentions.append(
            Mention(
                surface=surface,
                category=category,
                scene_number=scene.number,
                span=(offset + surface_start, offset + end),
                confidence=confidence,
                source=Source.LEXICON,
                element_key=f"{category}:{head}",
                attributed_to=None if in_dialogue else attributed_to,
                note=note,
            )
        )

    mentions = _suppress_nested(mentions)
    if not in_dialogue:
        mentions.extend(_extract_triggers(scene, text, offset))
    return mentions


def _suppress_nested(mentions: list[Mention]) -> list[Mention]:
    """Drop a mention whose span sits inside a longer one: 'grey trench coat', not 'trench'."""
    kept: list[Mention] = []
    for mention in mentions:
        start, end = mention.span
        if any(
            other is not mention
            and other.span[0] <= start
            and end <= other.span[1]
            and (other.span[1] - other.span[0]) > (end - start)
            for other in mentions
        ):
            continue
        kept.append(mention)
    return kept


def _extract_triggers(scene: Scene, text: str, offset: int) -> list[Mention]:
    mentions: list[Mention] = []
    lowered = text.lower()
    for category, triggers, confidence in trigger_sets():
        for phrase in triggers:
            for match in re.finditer(r"\b" + re.escape(phrase) + r"\b", lowered):
                mentions.append(
                    Mention(
                        surface=text[match.start() : match.end()],
                        category=category,
                        scene_number=scene.number,
                        span=(offset + match.start(), offset + match.end()),
                        confidence=confidence,
                        source=Source.RULE,
                        element_key=f"{category}:{phrase}",
                        note="scene flag",
                    )
                )
                break  # one flag per trigger per line is enough evidence
    return mentions
