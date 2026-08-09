"""Human-readable and machine-readable outputs: the artifacts the crew actually receives."""

from __future__ import annotations

import csv
import io

from .model import Breakdown, Category, DEPARTMENT
from .schedule import Schedule, cast_day_counts, day_out_of_days

REVIEW_THRESHOLD = 0.6


def _rule(width: int = 78, char: str = "-") -> str:
    return char * width


def render_summary(breakdown: Breakdown) -> str:
    out: list[str] = []
    out.append(_rule(78, "="))
    out.append(f"BREAKDOWN: {breakdown.title}   ({breakdown.revision})")
    out.append(_rule(78, "="))
    out.append(
        f"{len(breakdown.scenes)} scenes | {breakdown.page_count} pages "
        f"({breakdown.total_eighths}/8) | {len(breakdown.elements)} elements | "
        f"{len(breakdown.low_confidence_mentions(REVIEW_THRESHOLD))} tags need review"
    )
    out.append("")

    for scene in breakdown.scenes:
        flag = "  <-- check heading" if scene.confidence < 0.7 else ""
        out.append(
            f"Sc. {scene.number:>4}  {scene.slug:<44} {scene.page_eighths:>2}/8{flag}"
        )
        if scene.synopsis:
            out.append(f"          {scene.synopsis}")
        for category, names in scene.elements_by_category().items():
            pretty = ", ".join(n.split(":", 1)[-1] for n in names)
            out.append(f"          {category:<18} {pretty}")
        out.append("")

    out.append(_rule())
    out.append("ELEMENTS BY DEPARTMENT")
    out.append(_rule())
    by_department: dict[str, list] = {}
    for element in breakdown.elements:
        by_department.setdefault(DEPARTMENT[element.category], []).append(element)
    for department, elements in sorted(by_department.items()):
        out.append(f"\n{department} ({len(elements)})")
        for element in elements:
            scenes = ",".join(element.scene_numbers[:8])
            more = "..." if len(element.scene_numbers) > 8 else ""
            marker = " ?" if element.confidence < REVIEW_THRESHOLD else "  "
            out.append(
                f" {marker} {element.name:<32} {element.category:<15} "
                f"sc. {scenes}{more}  conf {element.confidence:.2f}"
            )

    review = breakdown.low_confidence_mentions(REVIEW_THRESHOLD)
    if review:
        out.append("")
        out.append(_rule())
        out.append(f"POSSIBLE MISSES - {len(review)} low-confidence tags for human review")
        out.append(_rule())
        for mention in review[:40]:
            out.append(
                f"  sc.{mention.scene_number:<5} {mention.category:<15} "
                f"{mention.surface[:40]:<42} conf {mention.confidence:.2f}"
            )
    return "\n".join(out)


def render_stripboard(breakdown: Breakdown, schedule: Schedule) -> str:
    out: list[str] = []
    out.append(_rule(78, "="))
    out.append(f"STRIPBOARD: {breakdown.title}")
    out.append(
        f"{len(schedule.days)} shoot days | {schedule.company_moves} company moves | "
        f"{breakdown.page_count} pages"
    )
    out.append(_rule(78, "="))
    for day in schedule.days:
        out.append("")
        out.append(
            f"DAY {day.index} - {day.shoot_date.strftime('%a %d %b %Y')} "
            f"({day.eighths}/8, {round(day.eighths / 8.0, 1)} pgs)"
        )
        out.append(_rule())
        for strip in day.strips:
            cast = ", ".join(sorted(strip.to_dict()["cast"]))[:28]
            out.append(
                f"  Sc.{strip.scene.number:<5} {strip.scene.slug:<42} "
                f"{strip.eighths:>2}/8  {cast}"
            )
    return "\n".join(out)


def render_dood(breakdown: Breakdown, schedule: Schedule) -> str:
    dood = day_out_of_days(breakdown, schedule)
    counts = cast_day_counts(dood)
    width = max([len(n) for n in dood] or [10])

    header = " " * (width + 2) + " ".join(f"{d.index:>3}" for d in schedule.days)
    out = [
        _rule(len(header), "="),
        f"DAY OUT OF DAYS: {breakdown.title}",
        _rule(len(header), "="),
        header,
    ]
    for name, row in dood.items():
        cells = " ".join(f"{c:>3}" for c in row)
        totals = counts[name]
        out.append(
            f"{name:<{width}}  {cells}   work {totals['work']} "
            f"hold {totals['hold']} paid {totals['paid']}"
        )
    out.append("")
    out.append("SW start work | W work | H hold (paid, not used) | WF work finish | - not started")
    return "\n".join(out)


def render_call_sheet(breakdown: Breakdown, schedule: Schedule, day_index: int) -> str:
    day = next((d for d in schedule.days if d.index == day_index), None)
    if day is None:
        return f"No shoot day {day_index}."

    out = [
        _rule(78, "="),
        f"CALL SHEET - {breakdown.title} - DAY {day.index} of {len(schedule.days)}",
        f"{day.shoot_date.strftime('%A %d %B %Y')}   General call 07:00   "
        f"Shooting call 08:00",
        _rule(78, "="),
        f"Location(s): {', '.join(day.sets)}",
        f"Total: {day.eighths}/8 ({round(day.eighths / 8.0, 1)} pages)",
        "",
        "SCENES",
        _rule(),
    ]
    for strip in day.strips:
        out.append(f"  Sc.{strip.scene.number:<5} {strip.scene.slug:<44} {strip.eighths:>2}/8")
        if strip.scene.synopsis:
            out.append(f"         {strip.scene.synopsis}")

    out += ["", "CAST", _rule()]
    for name in sorted(day.cast):
        out.append(f"  {name:<30} pickup 06:30   makeup 07:00   on set 08:00")

    departments: dict[str, list[str]] = {}
    for strip in day.strips:
        for mention in strip.scene.mentions:
            if mention.category in (Category.CAST, Category.BACKGROUND):
                continue
            department = DEPARTMENT[mention.category]
            names = departments.setdefault(department, [])
            label = f"{mention.surface} (sc.{mention.scene_number})"
            if label not in names:
                names.append(label)

    if departments:
        out += ["", "DEPARTMENT NOTES", _rule()]
        for department, items in sorted(departments.items()):
            out.append(f"  {department}: {', '.join(items[:10])}")
    return "\n".join(out)


def render_csv(breakdown: Breakdown) -> str:
    """Flat element export, the shape scheduling and budgeting tools import."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["scene", "int_ext", "set", "time_of_day", "eighths", "category",
         "department", "element", "confidence", "source", "note"]
    )
    for scene in breakdown.scenes:
        for mention in scene.mentions:
            writer.writerow([
                scene.number,
                scene.int_ext,
                scene.set_name,
                scene.time_of_day,
                scene.page_eighths,
                mention.category,
                DEPARTMENT[mention.category],
                mention.surface,
                f"{mention.confidence:.2f}",
                mention.source,
                mention.note or "",
            ])
    return buffer.getvalue()
