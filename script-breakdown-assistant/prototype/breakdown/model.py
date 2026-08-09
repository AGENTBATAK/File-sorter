"""Core data model for the breakdown pipeline.

The schemas here are the ones described in section 4 of docs/SOLUTION.md. Everything the
pipeline produces is expressible as plain dictionaries so it can be serialized to JSON and
handed to the scheduling, export, and integration layers without any coupling.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class Category:
    """The colour-coded breakdown categories used across the industry."""

    CAST = "CAST"
    BACKGROUND = "BACKGROUND"
    STUNTS = "STUNTS"
    VEHICLES = "VEHICLES"
    PROPS = "PROPS"
    SET_DRESSING = "SET_DRESSING"
    WARDROBE = "WARDROBE"
    MAKEUP_HAIR = "MAKEUP_HAIR"
    SPECIAL_EFFECTS = "SPECIAL_EFFECTS"
    VISUAL_EFFECTS = "VISUAL_EFFECTS"
    ANIMALS = "ANIMALS"
    MUSIC = "MUSIC"
    SOUND = "SOUND"
    SPECIAL_EQUIPMENT = "SPECIAL_EQUIPMENT"
    GREENERY = "GREENERY"
    MISC = "MISC"

    ALL = (
        CAST,
        BACKGROUND,
        STUNTS,
        VEHICLES,
        PROPS,
        SET_DRESSING,
        WARDROBE,
        MAKEUP_HAIR,
        SPECIAL_EFFECTS,
        VISUAL_EFFECTS,
        ANIMALS,
        MUSIC,
        SOUND,
        SPECIAL_EQUIPMENT,
        GREENERY,
        MISC,
    )


DEPARTMENT = {
    Category.CAST: "Production",
    Category.BACKGROUND: "Casting",
    Category.STUNTS: "Stunts",
    Category.VEHICLES: "Transportation",
    Category.PROPS: "Props",
    Category.SET_DRESSING: "Art",
    Category.WARDROBE: "Costume",
    Category.MAKEUP_HAIR: "Makeup & Hair",
    Category.SPECIAL_EFFECTS: "SFX",
    Category.VISUAL_EFFECTS: "VFX",
    Category.ANIMALS: "Animals",
    Category.MUSIC: "Music",
    Category.SOUND: "Sound",
    Category.SPECIAL_EQUIPMENT: "Grip & Electric",
    Category.GREENERY: "Art",
    Category.MISC: "Production",
}


class LineType:
    SCENE_HEADING = "scene_heading"
    ACTION = "action"
    CHARACTER = "character"
    DIALOGUE = "dialogue"
    PARENTHETICAL = "parenthetical"
    TRANSITION = "transition"
    BLANK = "blank"


class Source:
    RULE = "rule"
    LEXICON = "lexicon"
    MODEL = "model"
    HUMAN = "human"


class Status:
    SUGGESTED = "suggested"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    MANUAL = "manual"


@dataclass
class Mention:
    """A single piece of evidence: one span of script text that implies one element.

    Mentions are what make the breakdown auditable. Every tag an AD sees in the review UI
    resolves back to a mention, and therefore to an exact span of the script.
    """

    surface: str
    category: str
    scene_number: str
    span: tuple[int, int]
    confidence: float
    source: str = Source.LEXICON
    element_key: str | None = None
    attributed_to: str | None = None
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "surface": self.surface,
            "category": self.category,
            "scene_number": self.scene_number,
            "span": list(self.span),
            "confidence": round(self.confidence, 3),
            "source": self.source,
            "element_key": self.element_key,
            "attributed_to": self.attributed_to,
            "note": self.note,
        }


@dataclass
class Scene:
    number: str
    sequence: int
    int_ext: str
    set_name: str
    time_of_day: str
    raw_heading: str
    body: str = ""
    line_count: int = 0
    page_eighths: int = 1
    confidence: float = 1.0
    synopsis: str = ""
    mentions: list[Mention] = field(default_factory=list)
    speaking_characters: list[str] = field(default_factory=list)
    # (offset into body, text) for every action line, used to locate mentions precisely
    action_spans: list[tuple[int, str]] = field(default_factory=list)
    dialogue_spans: list[tuple[int, str, str]] = field(default_factory=list)

    @property
    def slug(self) -> str:
        return f"{self.int_ext}. {self.set_name} - {self.time_of_day}"

    @property
    def is_night(self) -> bool:
        return self.time_of_day in ("NIGHT", "DUSK")

    def elements_by_category(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for mention in self.mentions:
            names = out.setdefault(mention.category, [])
            name = mention.element_key or mention.surface
            if name not in names:
                names.append(name)
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "sequence": self.sequence,
            "int_ext": self.int_ext,
            "set_name": self.set_name,
            "time_of_day": self.time_of_day,
            "raw_heading": self.raw_heading,
            "page_eighths": self.page_eighths,
            "confidence": round(self.confidence, 3),
            "synopsis": self.synopsis,
            "elements": self.elements_by_category(),
            "mentions": [m.to_dict() for m in self.mentions],
        }


@dataclass
class Element:
    key: str
    category: str
    name: str
    aliases: list[str] = field(default_factory=list)
    scene_numbers: list[str] = field(default_factory=list)
    mention_count: int = 0
    confidence: float = 0.0
    status: str = Status.SUGGESTED
    attributes: dict[str, Any] = field(default_factory=dict)

    @property
    def department(self) -> str:
        return DEPARTMENT.get(self.category, "Production")

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "category": self.category,
            "department": self.department,
            "name": self.name,
            "aliases": sorted(self.aliases),
            "scene_numbers": self.scene_numbers,
            "mention_count": self.mention_count,
            "confidence": round(self.confidence, 3),
            "status": self.status,
            "attributes": self.attributes,
        }


@dataclass
class Breakdown:
    title: str
    revision: str
    scenes: list[Scene] = field(default_factory=list)
    elements: list[Element] = field(default_factory=list)

    def elements_of(self, category: str) -> list[Element]:
        return [e for e in self.elements if e.category == category]

    @property
    def total_eighths(self) -> int:
        return sum(s.page_eighths for s in self.scenes)

    @property
    def page_count(self) -> float:
        return round(self.total_eighths / 8.0, 1)

    def low_confidence_mentions(self, threshold: float = 0.6) -> list[Mention]:
        return [m for s in self.scenes for m in s.mentions if m.confidence < threshold]

    def to_dict(self) -> dict[str, Any]:
        return {
            "project": self.title,
            "revision": self.revision,
            "stats": {
                "scenes": len(self.scenes),
                "pages": self.page_count,
                "elements": len(self.elements),
                "mentions": sum(len(s.mentions) for s in self.scenes),
                "needs_review": len(self.low_confidence_mentions()),
            },
            "scenes": [s.to_dict() for s in self.scenes],
            "elements": [e.to_dict() for e in self.elements],
        }
