"""Scheduling: turn a breakdown into a stripboard, shoot days, and a Day Out of Days.

The optimizer here is the greedy grouping pass described in section 5.6 — group by set and
time of day, order the blocks, pack them into days under a page target. A production system
adds local search over the block ordering and hard constraints for cast availability, but the
grouping pass is what produces most of the saving and, importantly, it produces a board an AD
can read and argue with.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .model import Breakdown, Category, Scene

DEFAULT_EIGHTHS_PER_DAY = 40  # five pages, a normal day for a mid-size production
SHOOT_DAYS = {0, 1, 2, 3, 4}  # Monday-Friday


@dataclass
class Strip:
    scene: Scene
    order: int

    @property
    def eighths(self) -> int:
        return self.scene.page_eighths

    def to_dict(self) -> dict[str, Any]:
        return {
            "order": self.order,
            "scene": self.scene.number,
            "slug": self.scene.slug,
            "eighths": self.eighths,
            "synopsis": self.scene.synopsis,
            "cast": [
                m.surface
                for m in self.scene.mentions
                if m.category == Category.CAST
            ],
        }


@dataclass
class ShootDay:
    index: int
    shoot_date: date
    strips: list[Strip] = field(default_factory=list)

    @property
    def eighths(self) -> int:
        return sum(s.eighths for s in self.strips)

    @property
    def sets(self) -> list[str]:
        out: list[str] = []
        for strip in self.strips:
            if strip.scene.set_name not in out:
                out.append(strip.scene.set_name)
        return out

    @property
    def cast(self) -> set[str]:
        return {
            m.surface
            for strip in self.strips
            for m in strip.scene.mentions
            if m.category == Category.CAST
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "day": self.index,
            "date": self.shoot_date.isoformat(),
            "sets": self.sets,
            "eighths": self.eighths,
            "pages": round(self.eighths / 8.0, 2),
            "strips": [s.to_dict() for s in self.strips],
            "cast": sorted(self.cast),
        }


@dataclass
class Schedule:
    days: list[ShootDay]

    @property
    def company_moves(self) -> int:
        moves = 0
        previous: str | None = None
        for day in self.days:
            for index, set_name in enumerate(day.sets):
                if previous is not None and set_name != previous:
                    moves += 1
                previous = set_name
                del index
        return moves

    def to_dict(self) -> dict[str, Any]:
        return {
            "shoot_days": len(self.days),
            "company_moves": self.company_moves,
            "days": [d.to_dict() for d in self.days],
        }


def _next_shoot_date(current: date) -> date:
    nxt = current + timedelta(days=1)
    while nxt.weekday() not in SHOOT_DAYS:
        nxt += timedelta(days=1)
    return nxt


def build_schedule(
    breakdown: Breakdown,
    eighths_per_day: int = DEFAULT_EIGHTHS_PER_DAY,
    start_date: date | None = None,
) -> Schedule:
    blocks: dict[tuple[str, str, bool], list[Scene]] = defaultdict(list)
    for scene in breakdown.scenes:
        blocks[(scene.set_name, scene.int_ext, scene.is_night)].append(scene)

    set_weight: dict[str, int] = defaultdict(int)
    for (set_name, _, _), scenes in blocks.items():
        set_weight[set_name] += sum(s.page_eighths for s in scenes)

    # Keep every block of a set adjacent (avoids company moves), heaviest set first, and shoot
    # the day work before the night work at each location.
    ordered_keys = sorted(
        blocks,
        key=lambda k: (-set_weight[k[0]], k[0], k[2], k[1]),
    )

    start = start_date or date.today()
    while start.weekday() not in SHOOT_DAYS:
        start += timedelta(days=1)

    days: list[ShootDay] = [ShootDay(index=1, shoot_date=start)]
    order = 0

    for key in ordered_keys:
        for scene in sorted(blocks[key], key=lambda s: s.sequence):
            day = days[-1]
            if day.strips and day.eighths + scene.page_eighths > eighths_per_day:
                day = ShootDay(index=len(days) + 1, shoot_date=_next_shoot_date(day.shoot_date))
                days.append(day)
            order += 1
            day.strips.append(Strip(scene=scene, order=order))

    return Schedule(days=days)


def day_out_of_days(breakdown: Breakdown, schedule: Schedule) -> dict[str, list[str]]:
    """Per cast member, the standard Start/Work/Hold/Finish code for every shoot day.

    Hold days are the expensive ones: the actor is paid but not used, and they exist purely
    because of how the board is ordered. Surfacing them next to the board is what lets an AD
    see the cost of a scheduling choice while making it.
    """
    cast = [e.name for e in breakdown.elements_of(Category.CAST)]
    work_days: dict[str, set[int]] = {name: set() for name in cast}
    for day in schedule.days:
        for name in day.cast:
            if name in work_days:
                work_days[name].add(day.index)

    dood: dict[str, list[str]] = {}
    for name in sorted(cast):
        worked = sorted(work_days[name])
        if not worked:
            dood[name] = ["-" for _ in schedule.days]
            continue
        first, last = worked[0], worked[-1]
        row: list[str] = []
        for day in schedule.days:
            i = day.index
            if i < first or i > last:
                row.append("-")
            elif i in work_days[name]:
                if first == last:
                    row.append("SWF")
                elif i == first:
                    row.append("SW")
                elif i == last:
                    row.append("WF")
                else:
                    row.append("W")
            else:
                row.append("H")
        dood[name] = row
    return dood


def cast_day_counts(dood: dict[str, list[str]]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for name, row in dood.items():
        work = sum(1 for c in row if c in ("W", "SW", "WF", "SWF"))
        hold = sum(1 for c in row if c == "H")
        counts[name] = {"work": work, "hold": hold, "paid": work + hold}
    return counts
