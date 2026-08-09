"""Linking: collapse mentions into elements.

Two jobs, both of which are the difference between a breakdown that is usable and one that is
merely impressive in a demo:

* Alias resolution — AGENT SMITH, SMITH and MR. SMITH are one cast member. Get this wrong and
  the cast count, the DOOD and therefore the budget are all wrong.
* Element identity — the revolver in scene 1 and the revolver in scene 40 are one prop, so the
  props master pulls one revolver and the schedule knows both scenes need it.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from .model import Breakdown, Category, Element, Scene, Status

TITLES = {"MR", "MRS", "MS", "DR", "OFFICER", "DETECTIVE", "AGENT", "SGT", "SERGEANT",
          "CAPTAIN", "CAPT", "LT", "LIEUTENANT", "PROFESSOR", "PROF", "FATHER", "SISTER",
          "SHERIFF", "DEPUTY", "JUDGE", "MAYOR", "COLONEL", "MAJOR", "CHIEF", "INSPECTOR",
          "CONSTABLE", "DOCTOR", "NURSE", "PRESIDENT", "GENERAL", "ADMIRAL", "REVEREND",
          "YOUNG", "OLD"}


def _strip_titles(name: str) -> str:
    tokens = [t.strip(".") for t in name.replace("'S", "").split()]
    core = [t for t in tokens if t.upper() not in TITLES]
    return " ".join(core or tokens)


def resolve_character_aliases(
    names: list[str], co_occurrence: dict[str, set[str]]
) -> dict[str, str]:
    """Map every observed character name to a canonical name.

    A shorter name folds into a longer one when the shorter is a token-subset of the longer
    (SMITH into AGENT SMITH). The co-occurrence check is the guard: if two names ever appear in
    the same scene as distinct speakers, they are different people and must not be merged.
    """
    canonical: dict[str, str] = {}
    ordered = sorted(set(names), key=lambda n: (-len(n.split()), -len(n), n))

    for name in ordered:
        core = set(_strip_titles(name).split())
        target = None
        for candidate in ordered:
            if candidate == name:
                continue
            candidate_core = set(_strip_titles(candidate).split())
            if not core:
                continue
            subset = core < candidate_core
            # SMITH and AGENT SMITH share a core; the titled form is the canonical one.
            titled_variant = core == candidate_core and len(candidate) > len(name)
            if not subset and not titled_variant:
                continue
            if name in co_occurrence.get(candidate, set()):
                continue  # both speak in the same scene, so they are different people
            if target is None or len(candidate) < len(target):
                target = candidate
        canonical[name] = target or name

    # Collapse chains (SMITH -> AGENT SMITH -> SPECIAL AGENT SMITH).
    for name in list(canonical):
        seen = {name}
        while canonical[name] != name and canonical[name] not in seen:
            seen.add(canonical[name])
            canonical[name] = canonical[canonical[name]]
    return canonical


def build_elements(scenes: list[Scene], title: str, revision: str) -> Breakdown:
    cast_names = [m.surface for s in scenes for m in s.mentions if m.category == Category.CAST]

    # Only speaking cues count as evidence that two names are different people. An action
    # mention of SHERIFF BRODY alongside the cue BRODY is the same person being introduced.
    co_occurrence: dict[str, set[str]] = defaultdict(set)
    for scene in scenes:
        speaking = set(scene.speaking_characters)
        for name in speaking:
            co_occurrence[name] |= speaking - {name}

    canonical = resolve_character_aliases(cast_names, co_occurrence)

    for scene in scenes:
        for mention in scene.mentions:
            if mention.category == Category.CAST:
                mention.surface = canonical.get(mention.surface, mention.surface)
                mention.element_key = f"{Category.CAST}:{mention.surface}"
            if mention.attributed_to:
                mention.attributed_to = canonical.get(mention.attributed_to, mention.attributed_to)

    _reconcile_props_and_set_dressing(scenes)

    grouped: dict[str, list] = defaultdict(list)
    scene_index: dict[str, list[str]] = defaultdict(list)
    for scene in scenes:
        for mention in scene.mentions:
            key = mention.element_key or f"{mention.category}:{mention.surface.lower()}"
            grouped[key].append(mention)
            if scene.number not in scene_index[key]:
                scene_index[key].append(scene.number)

    elements: list[Element] = []
    for key, mentions in grouped.items():
        category = mentions[0].category
        surfaces = Counter(m.surface.strip() for m in mentions if m.surface.strip())
        name = surfaces.most_common(1)[0][0] if surfaces else key.split(":", 1)[1]
        name = name.upper() if category == Category.CAST else _display_name(name)
        confidence = max(m.confidence for m in mentions)
        elements.append(
            Element(
                key=key,
                category=category,
                name=name,
                aliases=sorted({m.surface.strip() for m in mentions if m.surface.strip()}),
                scene_numbers=scene_index[key],
                mention_count=len(mentions),
                confidence=confidence,
                status=Status.SUGGESTED,
                attributes=_attributes(category, mentions),
            )
        )

    elements.sort(key=lambda e: (Category.ALL.index(e.category), -len(e.scene_numbers), e.name))

    # Deduplicate mentions inside a scene so the review UI shows one tag per element per scene.
    for scene in scenes:
        seen: set[tuple[str, str]] = set()
        deduped = []
        for mention in sorted(scene.mentions, key=lambda m: -m.confidence):
            signature = (mention.category, mention.element_key or mention.surface.lower())
            if signature in seen:
                continue
            seen.add(signature)
            deduped.append(mention)
        scene.mentions = sorted(deduped, key=lambda m: (Category.ALL.index(m.category), m.span[0]))

    return Breakdown(title=title, revision=revision, scenes=scenes, elements=elements)


def _display_name(surface: str) -> str:
    """Sentence capitalization is an artifact of where the mention fell, not part of the name."""
    if surface.isupper():
        return surface.lower()
    if surface[:1].isupper() and not surface[1:2].isupper():
        return surface[0].lower() + surface[1:]
    return surface


def _reconcile_props_and_set_dressing(scenes: list[Scene]) -> None:
    """A thing handled once anywhere in the script is a prop everywhere.

    Otherwise the same counter is set dressing in scene 1 and a prop in scene 3, and two
    departments each assume the other one owns it.
    """
    promoted = {
        m.element_key.split(":", 1)[1]
        for s in scenes
        for m in s.mentions
        if m.category == Category.PROPS and m.element_key
    }
    for scene in scenes:
        for mention in scene.mentions:
            if mention.category != Category.SET_DRESSING or not mention.element_key:
                continue
            head = mention.element_key.split(":", 1)[1]
            if head in promoted:
                mention.category = Category.PROPS
                mention.element_key = f"{Category.PROPS}:{head}"
                mention.confidence = max(mention.confidence, 0.7)
                mention.note = "promoted: handled elsewhere in script"


def _attributes(category: str, mentions: list) -> dict:
    attributes: dict = {}
    handlers = sorted({m.attributed_to for m in mentions if m.attributed_to})
    if handlers:
        attributes["used_by"] = handlers
    if category in (Category.PROPS, Category.WARDROBE):
        attributes["hero"] = any((m.note or "").startswith("handled") for m in mentions)
    if any((m.note or "") == "mentioned in dialogue" for m in mentions):
        attributes["dialogue_only"] = all(
            (m.note or "") == "mentioned in dialogue" for m in mentions
        )
    return attributes
