"""Build the Script Breakdown Assistant presentation.

Usage:
    pip install python-pptx
    python3 deck/build_deck.py [output.pptx]

The deck is generated rather than hand-built so it stays in sync with docs/SOLUTION.md: change
the content here, regenerate, and the numbers in the deck and the document cannot drift apart
silently.
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

# ---------------------------------------------------------------------------- palette

INK = RGBColor(0x0E, 0x14, 0x22)          # deep slate background
INK_SOFT = RGBColor(0x18, 0x21, 0x33)     # card background
INK_LINE = RGBColor(0x2A, 0x36, 0x4D)     # hairline
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xA9, 0xB6, 0xCC)
DIM = RGBColor(0x76, 0x85, 0x9E)
AMBER = RGBColor(0xF2, 0xA9, 0x3B)        # primary accent
TEAL = RGBColor(0x4E, 0xC9, 0xB0)         # positive / solution
CORAL = RGBColor(0xE8, 0x6C, 0x5D)        # problem / risk
VIOLET = RGBColor(0x9C, 0x8A, 0xF0)

FONT = "Segoe UI"
MONO = "Consolas"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN = Inches(0.72)
CONTENT_W = SLIDE_W - 2 * MARGIN


# ---------------------------------------------------------------------------- helpers


def _no_outline(shape):
    shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except (AttributeError, NotImplementedError):
        pass
    return shape


def _fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    return shape


def textbox(slide, left, top, width, height):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    return frame


def write(
    frame,
    text,
    size=16,
    color=WHITE,
    bold=False,
    italic=False,
    space_after=6,
    space_before=0,
    align=PP_ALIGN.LEFT,
    font=FONT,
    line_spacing=1.15,
    first=False,
):
    paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
    paragraph.alignment = align
    paragraph.space_after = Pt(space_after)
    paragraph.space_before = Pt(space_before)
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = font
    return paragraph


def rect(slide, left, top, width, height, color, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06):
    box = slide.shapes.add_shape(shape, left, top, width, height)
    _fill(box, color)
    _no_outline(box)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            box.adjustments[0] = radius
        except IndexError:
            pass
    box.text_frame.word_wrap = True
    box.text_frame.margin_left = Inches(0.22)
    box.text_frame.margin_right = Inches(0.22)
    box.text_frame.margin_top = Inches(0.16)
    box.text_frame.margin_bottom = Inches(0.16)
    return box


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = SLIDE_W
        self.prs.slide_height = SLIDE_H
        self.count = 0

    # -- chrome ------------------------------------------------------------

    def blank(self, dark=True):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        background = slide.background
        background.fill.solid()
        background.fill.fore_color.rgb = INK if dark else WHITE
        return slide

    def slide(self, kicker, title, subtitle=None):
        slide = self.blank()
        self.count += 1

        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN, Inches(0.52), Inches(0.055), Inches(0.42)),
            AMBER,
        ))

        frame = textbox(slide, MARGIN + Inches(0.18), Inches(0.48), CONTENT_W, Inches(0.32))
        write(frame, kicker.upper(), size=11, color=AMBER, bold=True, space_after=0, first=True)

        frame = textbox(slide, MARGIN, Inches(0.86), CONTENT_W, Inches(0.6))
        write(frame, title, size=30, color=WHITE, bold=True, space_after=0, first=True)

        top = Inches(1.62)
        if subtitle:
            frame = textbox(slide, MARGIN, Inches(1.5), CONTENT_W, Inches(0.4))
            write(frame, subtitle, size=14.5, color=MUTED, space_after=0, first=True)
            top = Inches(2.06)

        self._footer(slide)
        return slide, top

    def _footer(self, slide):
        frame = textbox(slide, MARGIN, SLIDE_H - Inches(0.52), Inches(6), Inches(0.28))
        write(frame, "Script Breakdown Assistant", size=9.5, color=DIM, space_after=0, first=True)
        frame = textbox(slide, SLIDE_W - MARGIN - Inches(1.2), SLIDE_H - Inches(0.52), Inches(1.2), Inches(0.28))
        write(frame, f"{self.count:02d}", size=9.5, color=DIM, space_after=0,
              align=PP_ALIGN.RIGHT, first=True)

    # -- content builders --------------------------------------------------

    def bullets(self, slide, top, items, width=None, left=None, size=15, gap=13, bullet_color=AMBER):
        left = MARGIN if left is None else left
        width = CONTENT_W if width is None else width
        y = top
        for item in items:
            head, body = (item if isinstance(item, tuple) else (item, None))
            dot = slide.shapes.add_shape(
                MSO_SHAPE.OVAL, left, y + Inches(0.09), Inches(0.09), Inches(0.09)
            )
            _no_outline(_fill(dot, bullet_color))
            frame = textbox(slide, left + Inches(0.26), y, width - Inches(0.26), Inches(0.4))
            write(frame, head, size=size, color=WHITE, bold=body is not None,
                  space_after=2 if body else 0, first=True)
            height = Inches(0.34)
            if body:
                write(frame, body, size=size - 2, color=MUTED, space_after=0, line_spacing=1.2)
                height = Inches(0.34) + Inches(0.24) * (1 + len(body) // 92)
            y = y + height + Pt(gap)
        return y

    def cards(self, slide, top, cards, height=Inches(1.62), gap=Inches(0.24), accent=AMBER):
        n = len(cards)
        width = int((CONTENT_W - gap * (n - 1)) / n)
        for i, (value, label, detail) in enumerate(cards):
            left = MARGIN + i * (width + gap)
            card = rect(slide, left, top, width, height, INK_SOFT)
            _no_outline(_fill(
                slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.045)),
                accent[i] if isinstance(accent, list) else accent,
            ))
            frame = card.text_frame
            write(frame, value, size=27, color=WHITE, bold=True, space_after=2, first=True)
            write(frame, label, size=12.5, color=accent[i] if isinstance(accent, list) else accent,
                  bold=True, space_after=5)
            write(frame, detail, size=11, color=MUTED, line_spacing=1.15, space_after=0)
        return top + height + Inches(0.3)

    def table(self, slide, top, headers, rows, widths=None, height=None, size=11.5, row_h=Inches(0.36)):
        cols = len(headers)
        height = height or (row_h * (len(rows) + 1))
        shape = slide.shapes.add_table(len(rows) + 1, cols, MARGIN, top, CONTENT_W, height)
        table = shape.table
        table.first_row = True

        if widths:
            total = sum(widths)
            for i, weight in enumerate(widths):
                table.columns[i].width = Emu(int(CONTENT_W * weight / total))

        for c, label in enumerate(headers):
            cell = table.cell(0, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = INK_LINE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.1)
            frame = cell.text_frame
            frame.word_wrap = True
            write(frame, label, size=size, color=AMBER, bold=True, space_after=0, first=True)

        for r, row in enumerate(rows, start=1):
            table.rows[r].height = row_h
            for c, value in enumerate(row):
                cell = table.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = INK_SOFT if r % 2 else INK
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(0.1)
                cell.margin_top = cell.margin_bottom = Inches(0.04)
                frame = cell.text_frame
                frame.word_wrap = True
                write(frame, str(value), size=size, color=WHITE if c == 0 else MUTED,
                      bold=c == 0, space_after=0, line_spacing=1.05, first=True)
        return top + height + Inches(0.2)

    def note(self, slide, top, text, color=TEAL):
        box = rect(slide, MARGIN, top, CONTENT_W, Inches(0.62), INK_SOFT)
        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN, top, Inches(0.05), Inches(0.62)),
            color,
        ))
        frame = box.text_frame
        frame.margin_left = Inches(0.3)
        write(frame, text, size=13, color=WHITE, space_after=0, line_spacing=1.15, first=True)
        return top + Inches(0.82)

    def code(self, slide, left, top, width, height, lines, size=9.5):
        box = rect(slide, left, top, width, height, RGBColor(0x0A, 0x0F, 0x1A))
        box.line.fill.solid()
        box.line.fill.fore_color.rgb = INK_LINE
        box.line.width = Pt(0.75)
        frame = box.text_frame
        frame.margin_left = Inches(0.2)
        frame.margin_top = Inches(0.14)
        for i, line in enumerate(lines):
            color = TEAL if line.startswith(("$", ">")) else (
                AMBER if line.isupper() and line.strip() else MUTED
            )
            write(frame, line or " ", size=size, color=color, font=MONO,
                  space_after=0, line_spacing=1.08, first=i == 0)
        return top + height + Inches(0.2)

    def save(self, path):
        self.prs.save(str(path))
        return path


# ---------------------------------------------------------------------------- slides


def title_slide(deck: Deck):
    slide = deck.blank()

    _no_outline(_fill(
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.16), SLIDE_H), AMBER
    ))
    for i, color in enumerate((AMBER, TEAL, VIOLET, CORAL)):
        _no_outline(_fill(
            slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(1.55) + Inches(0.13) * i,
                Inches(0.42), Inches(0.07),
            ),
            color,
        ))

    frame = textbox(slide, Inches(0.95), Inches(2.25), Inches(10.6), Inches(2.2))
    write(frame, "Script Breakdown Assistant", size=52, color=WHITE, bold=True,
          space_after=10, first=True)
    write(frame, "Turning a screenplay into a production plan in minutes, not days",
          size=21, color=AMBER, space_after=18)
    write(
        frame,
        "An NLP pipeline that extracts every production element from a script, links it to the "
        "line of text that proves it, and feeds the stripboard, the Day Out of Days and the "
        "call sheets that the crew runs on.",
        size=14.5, color=MUTED, line_spacing=1.35,
    )

    frame = textbox(slide, Inches(0.95), SLIDE_H - Inches(1.15), Inches(11), Inches(0.6))
    write(frame, "Problem analysis  ·  Solution design  ·  Working prototype",
          size=12.5, color=DIM, space_after=0, first=True)


def agenda_slide(deck: Deck):
    slide, top = deck.slide("Contents", "What this deck covers")
    items = [
        ("The problem", "Why manual breakdown is slow, and why the errors are expensive"),
        ("The solution", "A six-stage pipeline with a human in the loop by construction"),
        ("How it works", "Ingest, structure, extraction, linking, planning, review"),
        ("Proof", "A working prototype that produces a real breakdown, board and DOOD"),
        ("Delivery", "Evaluation, architecture, roadmap, team, cost and risk"),
    ]
    y = top + Inches(0.1)
    for i, (head, body) in enumerate(items, start=1):
        card = rect(slide, MARGIN, y, CONTENT_W, Inches(0.78), INK_SOFT)
        frame = card.text_frame
        frame.margin_left = Inches(0.95)
        write(frame, head, size=17, color=WHITE, bold=True, space_after=2, first=True)
        write(frame, body, size=12.5, color=MUTED, space_after=0)
        num = textbox(slide, MARGIN + Inches(0.3), y + Inches(0.17), Inches(0.6), Inches(0.5))
        write(num, f"0{i}", size=20, color=AMBER, bold=True, space_after=0, first=True)
        y += Inches(0.94)


def problem_slide(deck: Deck):
    slide, top = deck.slide(
        "The problem",
        "The breakdown is the backbone of the schedule, and it is still done by hand",
        "Everything downstream — the board, the budget, every department's pull list — inherits "
        "its errors.",
    )
    y = deck.cards(
        slide, top,
        [
            ("3–5 days", "PER FEATURE", "A 1st AD reading and tagging a 100-page script, by hand, during the busiest week of prep"),
            ("$200k+", "PER SHOOT DAY", "What the unit costs when it waits for an element nobody wrote down"),
            ("Every revision", "RE-BREAK REQUIRED", "So teams skip it, and the schedule silently stops matching the script"),
            ("30%", "OVERAGE THRESHOLD", "Productions past it are dramatically more likely to fail outright"),
        ],
        accent=[CORAL, CORAL, AMBER, CORAL],
    )
    deck.bullets(slide, y + Inches(0.1), [
        ("Errors compound rather than cancel",
         "A missed prop becomes a scheduling error, becomes a budget error, becomes an overage. The breakdown is upstream of everything."),
        ("The expensive failure is the escaped miss",
         "Not the hours of tagging — the one element discovered on the day, when the whole unit is standing there."),
        ("Element names drift across 120 pages",
         "AGENT SMITH, SMITH, THE AGENT. Three names, one actor, and a cast day count that no longer adds up."),
    ])


def personas_slide(deck: Deck):
    slide, top = deck.slide(
        "Users", "Seven people need the same document, for different reasons",
        "The AD owns correctness; everyone else consumes it. That asymmetry drives the whole design.",
    )
    deck.table(
        slide, top,
        ["Who", "What they need from it", "What success looks like"],
        [
            ("1st Assistant Director", "The master breakdown and the stripboard", "First pass reviewed in under an hour"),
            ("Line Producer / UPM", "Element counts, cast days, location days", "Budget assumptions traceable to a line of script"),
            ("2nd AD / Production Manager", "Day Out of Days, call times, call sheets", "Call sheets generated, never retyped"),
            ("Props Master", "Every prop, per scene, hero vs. background", "A pull list that matches the script"),
            ("Costume Designer", "Wardrobe per character, and every change", "Change list with continuity beats"),
            ("Location Manager", "Distinct locations, INT/EXT, day/night", "Scout list ranked by shoot days"),
            ("VFX / Stunt Coordinator", "Flagged scenes with the triggering line", "Early sight of the expensive scenes"),
        ],
        widths=[0.26, 0.38, 0.36], row_h=Inches(0.44),
    )


def pipeline_slide(deck: Deck):
    slide, top = deck.slide(
        "Solution", "Six narrow stages, each independently testable",
        "Deterministic rules where the format is explicit; learned models only where language is "
        "genuinely open-ended.",
    )
    stages = [
        ("Ingest", "PDF, OCR,\nFDX, Fountain", AMBER),
        ("Segment", "Lines, scenes,\nINT/EXT, eighths", AMBER),
        ("Extract", "Props, wardrobe,\ncast, VFX flags", TEAL),
        ("Link", "Aliases, coref,\nelement identity", TEAL),
        ("Plan", "Board, DOOD,\ncall sheets", VIOLET),
        ("Publish", "Exports, API,\nintegrations", VIOLET),
    ]
    gap = Inches(0.2)
    width = int((CONTENT_W - gap * (len(stages) - 1)) / len(stages))
    y = top + Inches(0.15)
    for i, (name, detail, color) in enumerate(stages):
        left = MARGIN + i * (width + gap)
        card = rect(slide, left, y, width, Inches(1.5), INK_SOFT)
        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, y, width, Inches(0.05)), color
        ))
        frame = card.text_frame
        write(frame, f"{i + 1}", size=11, color=color, bold=True, space_after=3, first=True)
        write(frame, name, size=16, color=WHITE, bold=True, space_after=4)
        for line in detail.split("\n"):
            write(frame, line, size=10.5, color=MUTED, space_after=0, line_spacing=1.1)
        if i < len(stages) - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW, left + width + Inches(0.03), y + Inches(0.63),
                Inches(0.14), Inches(0.18),
            )
            _no_outline(_fill(arrow, INK_LINE))

    band = rect(slide, MARGIN, y + Inches(1.72), CONTENT_W, Inches(0.6), INK_SOFT)
    _no_outline(_fill(
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN, y + Inches(1.72), CONTENT_W, Inches(0.05)),
        CORAL,
    ))
    frame = band.text_frame
    write(frame, "Human review sits across every stage — machine output is a draft, never a "
                 "finding. Corrections feed back as training signal and as per-project overrides.",
          size=13, color=WHITE, space_after=0, first=True)

    deck.bullets(slide, y + Inches(2.55), [
        ("Rules carry the structural 70%", "Sluglines, cues and page geometry are explicit, so rules give precision and explainability for free."),
        ("Models are reserved for open vocabulary", "Props, wardrobe and coreference are where language is genuinely unbounded — and only there."),
    ])


def extraction_slide(deck: Deck):
    slide, top = deck.slide(
        "How it works", "A prop is not 'a noun in the action'",
        "It is an object a character interacts with. That single distinction is most of the "
        "precision problem.",
    )
    left_w = int(CONTENT_W * 0.48)
    right_x = MARGIN + left_w + Inches(0.35)
    right_w = CONTENT_W - left_w - Inches(0.35)

    deck.code(slide, MARGIN, top, left_w, Inches(2.5), [
        "\"Maya grabs a chipped enamel mug.\"",
        "",
        "  grabs  -> manipulation verb",
        "  mug    -> object of the verb",
        "",
        "  => PROPS  'chipped enamel mug'  conf 0.88",
        "",
        "\"A jukebox glows in the corner.\"",
        "",
        "  no interaction, concrete noun",
        "",
        "  => SET_DRESSING  'jukebox'  conf 0.55",
    ], size=11)

    frame = textbox(slide, right_x, top, right_w, Inches(2.5))
    write(frame, "Why it matters", size=15, color=AMBER, bold=True, space_after=8, first=True)
    write(frame, "Tagging every concrete noun as a prop buries the props master in false "
                 "positives. Requiring interaction and demoting the rest to set dressing puts "
                 "each item in front of the department that actually owns it — and nothing is "
                 "ever discarded, only demoted.",
          size=13.5, color=MUTED, line_spacing=1.3, space_after=10)
    write(frame, "An object handled anywhere in the script is treated as a prop everywhere, so "
                 "two departments never each assume the other one owns it.",
          size=13.5, color=MUTED, line_spacing=1.3, space_after=0)

    y = top + Inches(2.7)
    deck.table(
        slide, y,
        ["Category", "Method", "Why"],
        [
            ("Cast", "Rule: character cues + all-caps in action", "Structurally explicit, near-perfect precision"),
            ("Props / wardrobe", "Learned NER + interaction heuristics", "Open vocabulary; needs syntactic context"),
            ("Vehicles / animals", "Lexicon + NER", "Mostly closed vocabulary with modifiers"),
            ("Stunts / SFX / VFX", "Trigger-phrase classifier, scene level", "These are events, not nouns you can point at"),
        ],
        widths=[0.22, 0.4, 0.38], row_h=Inches(0.4),
    )


def linking_slide(deck: Deck):
    slide, top = deck.slide(
        "How it works", "Three linking problems that are usually conflated",
        "Getting these wrong corrupts the cast count, and therefore the Day Out of Days, and "
        "therefore the budget.",
    )
    gap = Inches(0.28)
    width = int((CONTENT_W - gap * 2) / 3)
    blocks = [
        ("Alias resolution", "AGENT SMITH · SMITH · THE AGENT",
         "One character. Token-subset matching over the cue vocabulary with title stripping, "
         "guarded by a co-occurrence check: two names that speak in the same scene are two people.",
         AMBER),
        ("Pronominal coreference", "\"She loads the revolver\"",
         "Attribute the prop to the right character. Tractable here because the candidate set "
         "per scene is small and the most recent cue is a strong prior.",
         TEAL),
        ("Element identity", "revolver, sc. 1 · revolver, sc. 40",
         "One prop, pulled once, needed on two days. Normalized head noun plus modifier "
         "compatibility, with merge and split controls in the review UI.",
         VIOLET),
    ]
    for i, (title, example, body, color) in enumerate(blocks):
        left = MARGIN + i * (width + gap)
        card = rect(slide, left, top, width, Inches(2.75), INK_SOFT)
        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.05)), color
        ))
        frame = card.text_frame
        write(frame, title, size=16, color=WHITE, bold=True, space_after=6, first=True)
        write(frame, example, size=11.5, color=color, font=MONO, space_after=8)
        write(frame, body, size=12.5, color=MUTED, line_spacing=1.28, space_after=0)

    deck.note(
        slide, top + Inches(3.0),
        "Below a confidence floor a pronoun is left unattached rather than misattached. A missing "
        "attribution is a question; a wrong one is a prop delivered to the wrong actor.",
        color=TEAL,
    )


def confidence_slide(deck: Deck):
    slide, top = deck.slide(
        "Design principle", "Optimise for recall, because the costs are wildly asymmetric",
        "A false positive costs one click. A false negative costs a shoot day.",
    )
    y = deck.cards(slide, top, [
        ("High", "AUTO-ACCEPTED", "Structural tags: scene headings, character cues, speaking cast"),
        ("Medium", "ONE-CLICK SUGGESTION", "Shown inline in the script, confirmed or rejected with a keystroke"),
        ("Low", "POSSIBLE MISSES TRAY", "Collected per scene, never discarded, never silently auto-applied"),
    ], accent=[TEAL, AMBER, CORAL], height=Inches(1.5))

    deck.bullets(slide, y + Inches(0.05), [
        ("Every tag cites its evidence",
         "A mention stores the exact character offsets that produced it, so an AD can see the line of script behind any tag in one click. Trust comes from verifiability, not from accuracy claims."),
        ("Nothing auto-locks",
         "Locking a breakdown states how many low-confidence tags remain unreviewed. The tool cannot quietly decide it is finished."),
        ("Corrections are the product's most valuable data",
         "They become per-project overrides immediately and aggregate training signal on a retraining cadence — opt-in only."),
    ])


def revision_slide(deck: Deck):
    slide, top = deck.slide(
        "Differentiator", "Revisions are a diff, not a restart",
        "This is why breakdowns go stale in practice, and almost nobody solves it well.",
    )
    steps = [
        ("Align", "Match scenes across revisions by heading and fuzzy body similarity, robust to renumbering"),
        ("Classify", "Unchanged, modified, added, omitted"),
        ("Re-extract", "Only the modified and added scenes are touched"),
        ("Preserve", "Every human confirmation on unchanged scenes survives"),
        ("Report", "\"3 scenes changed, 2 new props, 1 character dropped from sc. 42\""),
    ]
    y = top
    for i, (name, body) in enumerate(steps):
        card = rect(slide, MARGIN, y, CONTENT_W, Inches(0.66), INK_SOFT)
        frame = card.text_frame
        frame.margin_left = Inches(1.55)
        write(frame, body, size=13, color=MUTED, space_after=0, first=True)
        label = textbox(slide, MARGIN + Inches(0.3), y + Inches(0.19), Inches(1.3), Inches(0.36))
        write(label, name, size=13.5, color=AMBER if i < 3 else TEAL, bold=True,
              space_after=0, first=True)
        y += Inches(0.78)

    deck.note(
        slide, y + Inches(0.05),
        "Result: a coloured revision is re-broken in under ten minutes instead of hours — which "
        "is what keeps the breakdown, and therefore the schedule, actually true.",
    )


def prototype_slide(deck: Deck):
    slide, top = deck.slide(
        "Proof", "A working prototype, not a mockup",
        "Dependency-free Python. Fountain in; breakdown, stripboard, DOOD and call sheets out. "
        "69 tests.",
    )
    left_w = int(CONTENT_W * 0.52)
    right_x = MARGIN + left_w + Inches(0.3)
    right_w = CONTENT_W - left_w - Inches(0.3)

    deck.code(slide, MARGIN, top, left_w, Inches(3.55), [
        "$ python3 -m breakdown.cli script.fountain",
        "",
        "15 scenes | 4.4 pages | 70 elements",
        "22 tags need review",
        "",
        "Sc. 1  INT. ROADSIDE DINER - NIGHT      3/8",
        "   CAST         DOC, MAYA",
        "   PROPS        chipped enamel mug,",
        "                pocketwatch, counter",
        "   WARDROBE     soaked leather jacket, boots",
        "   VEHICLES     battered pickup",
        "   SFX          rain",
        "",
        "POSSIBLE MISSES - low-confidence tags",
        "   sc.1  SET_DRESSING  neon sign    0.55",
        "   sc.3  PROPS         coffee       0.34",
    ], size=10.5)

    deck.code(slide, right_x, top, right_w, Inches(1.7), [
        "DAY OUT OF DAYS",
        "                1   2   3   4",
        "AGENT SMITH    SW   W   W  WF   paid 4",
        "DOC            SW  WF   -   -   paid 2",
        "MAYA           SW   W  WF   -   paid 3",
        "SHERIFF BRODY  SW   H  WF   -   paid 3",
    ], size=10.5)

    frame = textbox(slide, right_x, top + Inches(1.95), right_w, Inches(1.6))
    write(frame, "What the prototype demonstrates", size=15, color=AMBER, bold=True,
          space_after=8, first=True)
    for line in (
        "Slugline grammar, scene segmentation and page eighths",
        "Interaction-driven prop vs. set-dressing classification",
        "SMITH folded into AGENT SMITH, automatically",
        "Location-grouped board, with hold days made visible",
        "Every tag resolves to the span of text behind it",
    ):
        write(frame, "·  " + line, size=12.5, color=MUTED, space_after=5, line_spacing=1.2)


def evaluation_slide(deck: Deck):
    slide, top = deck.slide(
        "Evaluation", "Targets we hold ourselves to, and the ones that actually decide it",
        "Recall is quoted before precision deliberately.",
    )
    y = deck.table(
        slide, top,
        ["Component", "Metric", "MVP", "v1"],
        [
            ("Scene segmentation", "Boundary F1", "98%", "99.5%"),
            ("Character extraction", "F1", "95%", "98%"),
            ("Character alias clustering", "B³ F1", "85%", "93%"),
            ("Pronoun coreference", "CoNLL F1", "70%", "80%"),
            ("Props", "Recall / precision", "85% / 70%", "92% / 80%"),
            ("Wardrobe", "Recall / precision", "80% / 70%", "90% / 80%"),
            ("VFX / stunt scene flags", "Recall", "90%", "97%"),
        ],
        widths=[0.36, 0.3, 0.17, 0.17], row_h=Inches(0.33), size=11,
    )
    deck.cards(slide, y + Inches(0.05), [
        ("≥80%", "TIME REDUCTION", "Upload to AD-locked breakdown, against their manual baseline"),
        ("<15", "CORRECTIONS / 100 TAGS", "Tracked per category, so we know where model effort belongs"),
        ("≈0", "ESCAPED MISSES", "Elements found after lock — the metric that maps to real money"),
        ("<10 min", "REVISION TURNAROUND", "Re-break of a coloured revision, end to end"),
    ], accent=[TEAL, TEAL, CORAL, TEAL], height=Inches(1.5))


def errors_slide(deck: Deck):
    slide, top = deck.slide(
        "Risk in the model", "Where it will go wrong, and what happens when it does",
        "The through-line: fail loudly, degrade to a suggestion, never delete silently.",
    )
    deck.table(
        slide, top,
        ["Error mode", "Cause", "Mitigation"],
        [
            ("Missed prop", "Unusual or indirect phrasing", "Recall-first thresholds; misses tray; demote to set dressing rather than drop"),
            ("Segmentation breaks", "Malformed slugline, reformatted export", "Permissive heading grammar plus a learned line tagger fallback"),
            ("False-positive props", "Every concrete noun tagged", "Interaction-verb requirement; separate set-dressing category"),
            ("Wrong coreference", "Two same-gender characters in a scene", "Scene-scoped candidates; leave unattached below a confidence floor"),
            ("Duplicate elements", "Alias drift across 120 pages", "Cross-scene element view with merge; persistent per-project alias map"),
            ("OCR garbage", "Scanned or photographed pages", "Confidence-gated OCR; a breakdown with bad pages cannot auto-lock"),
            ("Non-US formats", "European sluglines, translated scripts", "Locale-configurable grammar; never require a reformatting pass first"),
            ("Over-trust", "Users accept everything unread", "Nothing auto-locks; lock states how many tags are still unreviewed"),
        ],
        widths=[0.2, 0.28, 0.52], row_h=Inches(0.4), size=10.5,
    )


def security_slide(deck: Deck):
    slide, top = deck.slide(
        "Security, privacy and IP", "Unreleased scripts are the most leak-sensitive documents in the industry",
        "A leak would end the product, so this is a first-class requirement rather than a "
        "compliance checkbox.",
    )
    gap = Inches(0.28)
    width = int((CONTENT_W - gap) / 2)
    left_items = [
        ("Purge by default", "Source files deleted after processing; only the structured breakdown is retained."),
        ("Encryption and keys", "TLS 1.3, AES-256 at rest, customer-managed keys on enterprise plans."),
        ("Forensic watermarking", "Per-user watermarks on generated PDFs, so a leak is traceable."),
        ("Access control", "Per-project RBAC, SSO/SAML, MFA, and a full audit log of every view and export."),
    ]
    right_items = [
        ("No training on customer scripts", "Off by default. Opt-in requires a separate, revocable written grant."),
        ("Licensed training corpus only", "Public-domain or licensed scripts, with provenance recorded per document."),
        ("Self-hosted inference", "Default posture. Any third-party model API requires zero retention."),
        ("On-prem / VPC deployment", "Removes the biggest studio objection; model sizes chosen to keep it affordable."),
    ]
    deck.bullets(slide, top, left_items, width=width, left=MARGIN, size=13.5, gap=10)
    deck.bullets(slide, top, right_items, width=width, left=MARGIN + width + gap, size=13.5,
                 gap=10, bullet_color=TEAL)

    deck.note(
        slide, top + Inches(3.35),
        "SOC 2 Type II is the realistic gate for studio sales. Audit logging, access control and "
        "retention behaviour are designed for it from the start, not retrofitted.",
    )


def architecture_slide(deck: Deck):
    slide, top = deck.slide(
        "Architecture", "Stateless services, queued long jobs, GPU only where it earns its cost",
    )
    gap = Inches(0.22)
    width = int((CONTENT_W - gap * 2) / 3)
    tiers = [
        ("Client", ["Web review UI", "iPad annotation", "Public REST API"], AMBER),
        ("Services", ["Ingest: OCR, PDF, FDX", "Breakdown: NER, coref", "Schedule: optimizer",
                      "Export: PDF, CSV, webhooks"], TEAL),
        ("State", ["PostgreSQL: breakdown, users", "Object storage: scripts, assets",
                   "Redis / SQS: job queue"], VIOLET),
    ]
    for i, (name, rows, color) in enumerate(tiers):
        left = MARGIN + i * (width + gap)
        card = rect(slide, left, top, width, Inches(2.35), INK_SOFT)
        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.05)), color
        ))
        frame = card.text_frame
        write(frame, name.upper(), size=12, color=color, bold=True, space_after=8, first=True)
        for row in rows:
            write(frame, row, size=13, color=WHITE, space_after=6, line_spacing=1.15)
        if i < 2:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW, left + width + Inches(0.04), top + Inches(1.05),
                Inches(0.14), Inches(0.18),
            )
            _no_outline(_fill(arrow, INK_LINE))

    y = top + Inches(2.6)
    deck.cards(slide, y, [
        ("1 GPU node", "INFERENCE", "T4/L4 class. Inference is bursty and cacheable — a script is broken down once, then only diffed"),
        ("$1.2–2k / mo", "AT 10–20 SCRIPTS/DAY", "Two CPU app nodes, managed Postgres, object storage and egress"),
        ("Helm chart", "ON-PREM OPTION", "Distil-size models chosen so CPU inference stays a viable fallback"),
    ], accent=[TEAL, AMBER, VIOLET], height=Inches(1.5))


def roadmap_slide(deck: Deck):
    slide, top = deck.slide(
        "Delivery", "Six phases, each with an exit criterion rather than a date",
        "Structure before elements; the review UI early, because it is the data-collection engine "
        "for everything after it.",
    )
    deck.table(
        slide, top,
        ["Phase", "Deliverable", "Exit criterion"],
        [
            ("P0 Foundations", "Benchmark corpus, annotation guidelines, ingest and text extraction", "30 gold scripts annotated; PDF/FDX/Fountain in, clean text out"),
            ("P1 Structure", "Line classifier, scene segmentation, cast extraction, review UI", "Scene F1 ≥ 98%, cast F1 ≥ 95%, an AD reviews a script end to end"),
            ("P2 Elements", "Props, wardrobe, vehicles, VFX; alias and coreference linking", "Props recall ≥ 85%; fewer than 25 corrections per 100 tags"),
            ("P3 Planning", "Stripboard, scheduler, Day Out of Days, call sheets", "An AD schedules a real feature entirely in-product"),
            ("P4 Pipeline", "Exports, integrations, revision diffing, collaboration, API", "Coloured revision re-broken in under 10 minutes"),
            ("P5 Hardening", "Accuracy tuning from beta corrections, SOC 2 readiness, on-prem", "Beta customers renew; escaped-miss rate at zero"),
        ],
        widths=[0.17, 0.41, 0.42], row_h=Inches(0.44), size=11,
    )


def team_cost_slide(deck: Deck):
    slide, top = deck.slide(
        "Team and cost", "Roughly seven FTE, with two of them on the critical path",
    )
    left_w = int(CONTENT_W * 0.52)
    right_x = MARGIN + left_w + Inches(0.32)
    right_w = CONTENT_W - left_w - Inches(0.32)

    rows = [
        ("Product / project lead", "0.5"), ("NLP / ML engineers", "2.0"),
        ("Backend engineer", "1.0"), ("Frontend engineer", "1.0"),
        ("UI/UX designer", "0.5"), ("QA engineer", "0.5"),
        ("Data annotators (contract)", "1.5"), ("Industry advisor (1st AD)", "0.2"),
    ]
    y = top
    for i, (role, fte) in enumerate(rows):
        card = rect(slide, MARGIN, y, left_w, Inches(0.42), INK_SOFT if i % 2 else INK)
        frame = card.text_frame
        write(frame, role, size=12.5, color=WHITE, space_after=0, first=True)
        value = textbox(slide, MARGIN + left_w - Inches(0.9), y + Inches(0.1), Inches(0.6), Inches(0.3))
        write(value, fte, size=12.5, color=AMBER, bold=True, space_after=0,
              align=PP_ALIGN.RIGHT, first=True)
        y += Inches(0.46)

    frame = textbox(slide, right_x, top, right_w, Inches(3.6))
    write(frame, "Cost", size=15, color=AMBER, bold=True, space_after=8, first=True)
    for label, value in (
        ("Build, P0 through P5", "$1.2M – $1.8M"),
        ("Annotation corpus", "$60k – $100k"),
        ("Infrastructure, per year", "$15k – $24k"),
        ("Maintenance and retraining, per year", "$250k – $350k"),
    ):
        write(frame, value, size=17, color=WHITE, bold=True, space_after=1)
        write(frame, label, size=11.5, color=MUTED, space_after=10)

    write(frame, "The two ML engineers and the annotation contract are the schedule-critical "
                 "path. The industry advisor is small in headcount and enormous in leverage: "
                 "every annotation dispute and every \"would an AD actually do this?\" question "
                 "routes through them.",
          size=12, color=MUTED, line_spacing=1.3, space_before=6)


def roi_slide(deck: Deck):
    slide, top = deck.slide(
        "Value", "The saving is not the AD's time — it is the element that never escapes",
        "Time saved is the easy argument. Preventing one on-set discovery per production is the "
        "real one.",
    )
    y = deck.cards(slide, top, [
        ("3–5 days → hours", "FIRST PASS", "Per feature, plus every re-break the team currently skips"),
        ("~$100k+", "PER AVOIDED INCIDENT", "A half-day of unit time on a mid-size feature, from one missing element"),
        ("Defensible budgets", "UPSTREAM EFFECT", "Element and day counts traceable to a line of script"),
    ], accent=[TEAL, TEAL, AMBER], height=Inches(1.45))

    deck.table(
        slide, y,
        ["Tier", "Price", "For"],
        [
            ("Free trial", "1 script, 20 pages", "Evaluation — the demo is the marketing"),
            ("Indie", "$49/mo or $199/project", "Shorts, indie features, student films"),
            ("Pro", "$149/mo per production", "Full breakdown, scheduling, call sheets, exports"),
            ("Studio", "$499+/mo per production", "Multi-unit, collaboration, integrations, SSO, support SLA"),
            ("Enterprise", "Annual contract", "VPC or on-prem, custom integrations, SOC 2 artifacts, CMK"),
        ],
        widths=[0.16, 0.26, 0.58], row_h=Inches(0.38), size=11.5,
    )
    deck.note(
        slide, y + Inches(2.35),
        "Per-project pricing matches how the industry actually budgets: productions are cost "
        "centres with line items, not perpetual subscriptions.",
        color=AMBER,
    )


def competition_slide(deck: Deck):
    slide, top = deck.slide(
        "Competition", "The market is split between breakdown, scheduling, and suites",
        "Movie Magic remains the scheduling standard, and therefore the format everything must "
        "interoperate with.",
    )
    y = deck.table(
        slide, top,
        ["Product", "Breakdown", "Scheduling", "Where we differ"],
        [
            ("Filmustage", "AI, multilingual", "AI-assisted", "Evidence-linked tags and revision diffing"),
            ("StudioBinder", "Import + manual tagging", "Stripboard", "Automation depth and coreference"),
            ("Yamdu / Celtx", "Auto-tagging, suite", "Drag-drop board", "Accuracy focus over feature breadth"),
            ("Movie Magic", "Manual", "Industry standard", "We interoperate rather than compete"),
            ("Scriptation", "Manual annotation", "None", "We are upstream of, not a replacement for, notes"),
        ],
        widths=[0.16, 0.22, 0.19, 0.43], row_h=Inches(0.38), size=11,
    )
    deck.bullets(slide, y + Inches(0.1), [
        ("Our defensible position", "Evidence-linked confidence-scored tags, revision diffing, recall-first design with a published accuracy benchmark, and on-prem deployment."),
        ("The honest risk", "Incumbents converge on the same feature list. The moat is correction data from real productions and the benchmark we publish against it — not the pipeline, which is reproducible."),
    ], bullet_color=TEAL)


def risks_slide(deck: Deck):
    slide, top = deck.slide("Risks", "What could stop this, and what we do about it")
    deck.table(
        slide, top,
        ["Risk", "Impact", "Likelihood", "Response"],
        [
            ("Accuracy below the trust threshold", "Fatal", "Medium", "Recall-first tuning, evidence links, published per-category benchmarks; gate GA on correction rate"),
            ("Script format variability", "High", "High", "Hybrid rules plus learned line tagger; benchmark deliberately includes bad scans and non-US formats"),
            ("Adoption resistance from ADs", "High", "Medium", "Movie Magic import/export parity so it is additive; keyboard-first manual tagging that wins even with AI off"),
            ("Script leak or security incident", "Fatal", "Low", "Purge by default, watermarking, audit logs, on-prem option, SOC 2"),
            ("Training-data legal exposure", "High", "Low", "Public-domain or licensed corpus with provenance; customer data opt-in only"),
            ("Compute cost at scale", "Medium", "Medium", "Distil-size models, aggressive caching, CPU fallback, batch inference"),
            ("Cyclical industry demand", "Medium", "Medium", "Per-project pricing that scales down; commercials and episodic as non-feature segments"),
        ],
        widths=[0.24, 0.1, 0.12, 0.54], row_h=Inches(0.42), size=10.5,
    )


def closing_slide(deck: Deck):
    slide = deck.blank()
    deck.count += 1
    _no_outline(_fill(
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.16), SLIDE_H), AMBER
    ))
    frame = textbox(slide, Inches(0.95), Inches(1.5), Inches(10.8), Inches(1.4))
    write(frame, "Where this stands", size=36, color=WHITE, bold=True, space_after=12, first=True)
    write(frame, "The problem is real, quantified, and upstream of everything else in "
                 "pre-production. The pipeline is designed stage by stage, and the structural "
                 "half of it already runs.",
          size=16, color=MUTED, line_spacing=1.35, space_after=0)

    items = [
        ("Written", "A full solution document: schemas, pipeline, evaluation, security, roadmap, cost"),
        ("Built", "A working prototype producing breakdown, stripboard, DOOD and call sheets — 69 tests"),
        ("Next", "Annotate the benchmark corpus, then replace the rule baselines where a model beats them"),
    ]
    y = Inches(3.5)
    gap = Inches(0.28)
    width = int((SLIDE_W - Inches(1.9) - gap * 2) / 3)
    for i, (label, body) in enumerate(items):
        left = Inches(0.95) + i * (width + gap)
        card = rect(slide, left, y, width, Inches(1.55), INK_SOFT)
        _no_outline(_fill(
            slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, y, width, Inches(0.05)),
            [TEAL, TEAL, AMBER][i],
        ))
        frame = card.text_frame
        write(frame, label.upper(), size=12, color=[TEAL, TEAL, AMBER][i], bold=True,
              space_after=7, first=True)
        write(frame, body, size=13, color=WHITE, line_spacing=1.25, space_after=0)

    frame = textbox(slide, Inches(0.95), SLIDE_H - Inches(0.9), Inches(11), Inches(0.4))
    write(frame, "docs/SOLUTION.md   ·   prototype/README.md", size=12, color=DIM,
          font=MONO, space_after=0, first=True)


def build(output: Path) -> Path:
    deck = Deck()
    title_slide(deck)
    agenda_slide(deck)
    problem_slide(deck)
    personas_slide(deck)
    pipeline_slide(deck)
    extraction_slide(deck)
    linking_slide(deck)
    confidence_slide(deck)
    revision_slide(deck)
    prototype_slide(deck)
    evaluation_slide(deck)
    errors_slide(deck)
    security_slide(deck)
    architecture_slide(deck)
    roadmap_slide(deck)
    team_cost_slide(deck)
    roi_slide(deck)
    competition_slide(deck)
    risks_slide(deck)
    closing_slide(deck)
    return deck.save(output)


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(__file__).resolve().parent.parent / "Script_Breakdown_Assistant.pptx"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"Wrote {build(target)}")
