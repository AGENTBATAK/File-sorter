"""Ingest and structural parsing: raw script text to classified lines to scenes.

This is the deterministic half of the pipeline. Screenplay structure is explicit enough that
rules get very high accuracy here, and rules are debuggable in a way a sequence model is not.
The production system keeps these rules and adds a learned line tagger only as the fallback
for scripts whose layout has been destroyed by OCR or reformatting.
"""

from __future__ import annotations

import re

from .lexicons import NON_CHARACTER_CAPS, TIME_OF_DAY, TRANSITIONS
from .model import LineType, Scene

LINES_PER_PAGE = 55

HEADING_RE = re.compile(
    r"""^
    (?:(?P<num>\d{1,4}[A-Za-z]?)[.)]?\s+)?
    (?P<ie>INT\.?/EXT\.?|EXT\.?/INT\.?|INT/EXT|EXT/INT|I/E\.?|INTERIOR|EXTERIOR|INT\.|EXT\.|INT|EXT)
    (?P<sep>[\s:.\-\u2013\u2014]+)
    (?P<rest>\S.*)$""",
    re.VERBOSE,
)

TRAILING_NUMBER_RE = re.compile(r"\s{2,}(\d{1,4}[A-Za-z]?)\s*$")
CUE_EXTENSION_RE = re.compile(r"\s*\((?:[^)]*)\)\s*$")
SEPARATOR_RE = re.compile(r"\s+[-\u2013\u2014]+\s+")

INT_EXT_NORMAL = {
    "INT": "INT",
    "INT.": "INT",
    "INTERIOR": "INT",
    "EXT": "EXT",
    "EXT.": "EXT",
    "EXTERIOR": "EXT",
    "INT./EXT.": "INT/EXT",
    "INT/EXT": "INT/EXT",
    "EXT./INT.": "INT/EXT",
    "EXT/INT": "INT/EXT",
    "I/E": "INT/EXT",
    "I/E.": "INT/EXT",
}


def normalize_text(text: str) -> list[str]:
    """Strip the artifacts a PDF extractor leaves behind, and return clean lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')

    out: list[str] = []
    for raw in text.split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if re.fullmatch(r"\(?(MORE|CONTINUED|CONT'D)\)?[.:]?", stripped, re.IGNORECASE):
            continue
        if re.fullmatch(r"(Page\s+)?\d{1,4}\.?", stripped) and len(out) and not out[-1].strip():
            continue  # page number sitting alone between blank lines
        out.append(line)
    return out


def is_scene_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith(".") and not stripped.startswith(".."):
        return True  # Fountain forced heading
    if is_transition(stripped):
        return False
    return HEADING_RE.match(stripped) is not None


def is_transition(line: str) -> bool:
    stripped = line.strip().upper()
    if stripped in TRANSITIONS:
        return True
    return bool(re.fullmatch(r"[A-Z][A-Z\s]{2,20}TO:", stripped))


def is_parenthetical(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("(") and stripped.endswith(")")


def is_character_cue(line: str) -> bool:
    stripped = line.strip()
    if not stripped or is_scene_heading(stripped) or is_transition(stripped):
        return False
    if stripped.startswith("@"):
        return True  # Fountain forced character cue
    name = CUE_EXTENSION_RE.sub("", stripped).strip().rstrip("^").strip()
    if not name or len(name) > 45 or name.endswith((":", ".", ",", "?", "!")):
        return False
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9 .'\-&/]*", name):
        return False
    if not re.search(r"[A-Z]{2}", name):
        return False
    if name.upper() in NON_CHARACTER_CAPS:
        return False
    if any(name.upper().startswith(prefix + " ") for prefix in NON_CHARACTER_CAPS):
        return False
    return len(name.split()) <= 5


def classify_lines(lines: list[str]) -> list[str]:
    """Assign a LineType to every line, using the previous line's type as context."""
    types: list[str] = []
    prev = LineType.BLANK
    for i, line in enumerate(lines):
        stripped = line.strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""

        if not stripped:
            kind = LineType.BLANK
        elif is_scene_heading(stripped):
            kind = LineType.SCENE_HEADING
        elif is_transition(stripped):
            kind = LineType.TRANSITION
        elif is_parenthetical(stripped) and prev in (LineType.CHARACTER, LineType.DIALOGUE):
            kind = LineType.PARENTHETICAL
        elif prev in (LineType.CHARACTER, LineType.PARENTHETICAL, LineType.DIALOGUE):
            kind = LineType.DIALOGUE
        elif is_character_cue(stripped) and nxt:
            kind = LineType.CHARACTER
        else:
            kind = LineType.ACTION

        types.append(kind)
        prev = kind
    return types


def cue_name(line: str) -> str:
    name = line.strip().lstrip("@")
    name = CUE_EXTENSION_RE.sub("", name).strip().rstrip("^").strip()
    return name.upper()


def parse_heading(line: str) -> dict:
    """Split a slugline into INT/EXT, set name, time of day, and a parse confidence."""
    stripped = line.strip()
    confidence = 1.0
    number = None

    if stripped.startswith(".") and not stripped.startswith(".."):
        rest, int_ext, confidence = stripped[1:].strip(), "UNKNOWN", 0.8
    else:
        match = HEADING_RE.match(stripped)
        if not match:
            return {
                "int_ext": "UNKNOWN",
                "set_name": stripped.upper(),
                "time_of_day": "UNKNOWN",
                "number": None,
                "confidence": 0.3,
            }
        number = match.group("num")
        int_ext = INT_EXT_NORMAL.get(match.group("ie").upper(), "UNKNOWN")
        rest = match.group("rest").strip()

    trailing = TRAILING_NUMBER_RE.search(rest)
    if trailing:
        number = number or trailing.group(1)
        rest = rest[: trailing.start()].strip()

    parts = [p.strip() for p in SEPARATOR_RE.split(rest) if p.strip()]
    time_of_day = "UNKNOWN"
    if len(parts) > 1:
        tail = parts[-1].upper().strip(" .")
        head_word = tail.split("(")[0].strip()
        if head_word in TIME_OF_DAY or tail in TIME_OF_DAY:
            time_of_day = head_word if head_word in TIME_OF_DAY else tail
            parts = parts[:-1]

    if time_of_day == "UNKNOWN":
        confidence = min(confidence, 0.65)  # surfaced for review rather than guessed
    if int_ext == "UNKNOWN":
        confidence = min(confidence, 0.6)

    return {
        "int_ext": int_ext,
        "set_name": " - ".join(parts).upper() or "UNKNOWN",
        "time_of_day": time_of_day,
        "number": number,
        "confidence": confidence,
    }


def page_eighths(line_count: int) -> int:
    """Scene length in eighths of a page, the unit the stripboard runs on."""
    return max(1, int(round(line_count / LINES_PER_PAGE * 8)))


def parse_script(text: str, title: str | None = None, revision: str = "Draft") -> tuple[str, str, list[Scene]]:
    lines = normalize_text(text)

    # Fountain-style title page keys, if present, before the first scene.
    parsed_title = title
    for line in lines[:15]:
        match = re.match(r"^(Title|Draft date|Revision):\s*(.+)$", line.strip(), re.IGNORECASE)
        if match:
            if match.group(1).lower() == "title" and not parsed_title:
                parsed_title = match.group(2).strip()
            elif match.group(1).lower() != "title":
                revision = match.group(2).strip()

    types = classify_lines(lines)
    scenes: list[Scene] = []
    current: Scene | None = None
    body_parts: list[str] = []
    offset = 0
    sequence = 0

    def close_scene() -> None:
        nonlocal current, body_parts
        if current is None:
            return
        current.body = "\n".join(body_parts)
        current.line_count = len(body_parts)
        current.page_eighths = page_eighths(current.line_count)
        scenes.append(current)
        current = None
        body_parts = []

    for line, kind in zip(lines, types):
        if kind == LineType.SCENE_HEADING:
            close_scene()
            sequence += 1
            parsed = parse_heading(line)
            current = Scene(
                number=parsed["number"] or str(sequence),
                sequence=sequence,
                int_ext=parsed["int_ext"],
                set_name=parsed["set_name"],
                time_of_day=parsed["time_of_day"],
                raw_heading=line.strip(),
                confidence=parsed["confidence"],
            )
            body_parts = []
            offset = 0
            continue

        if current is None:
            continue  # front matter before the first slugline

        start = offset
        body_parts.append(line)
        offset += len(line) + 1

        stripped = line.strip()
        if kind == LineType.ACTION:
            current.action_spans.append((start + (len(line) - len(line.lstrip())), stripped))
            if not current.synopsis and stripped:
                current.synopsis = stripped[:120]
        elif kind == LineType.CHARACTER:
            name = cue_name(line)
            if name and name not in current.speaking_characters:
                current.speaking_characters.append(name)
        elif kind == LineType.DIALOGUE:
            speaker = current.speaking_characters[-1] if current.speaking_characters else ""
            current.dialogue_spans.append((start + (len(line) - len(line.lstrip())), speaker, stripped))

    close_scene()

    # Inherit time of day for CONTINUOUS / SAME headings, which is what a human reader does.
    for index, scene in enumerate(scenes):
        if scene.time_of_day in ("CONTINUOUS", "SAME", "LATER", "MOMENTS LATER") and index > 0:
            scene.time_of_day = scenes[index - 1].time_of_day

    return parsed_title or "Untitled Script", revision, scenes
