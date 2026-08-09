"""End-to-end orchestration of the breakdown stages."""

from __future__ import annotations

from pathlib import Path

from .extract import extract_scene
from .link import build_elements
from .model import Breakdown
from .segment import parse_script


def run(text: str, title: str | None = None, revision: str = "Draft") -> Breakdown:
    title, revision, scenes = parse_script(text, title=title, revision=revision)

    # The full cue vocabulary is needed before extraction so a character introduced in scene 40
    # is still recognized in the action of scene 1.
    known_characters = {name for scene in scenes for name in scene.speaking_characters}

    for scene in scenes:
        scene.mentions = extract_scene(scene, known_characters)

    return build_elements(scenes, title, revision)


def run_file(path: str | Path, title: str | None = None, revision: str = "Draft") -> Breakdown:
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    return run(text, title=title or path.stem.replace("_", " ").title(), revision=revision)
