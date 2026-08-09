"""A reference implementation of the Script Breakdown Assistant pipeline.

Stdlib only, deliberately: the structural half of the problem does not need a model, and having
a dependency-free baseline is what lets us measure whether a learned extractor is actually
earning its inference cost.
"""

from .model import Breakdown, Category, Element, Mention, Scene
from .pipeline import run, run_file
from .schedule import build_schedule, cast_day_counts, day_out_of_days

__all__ = [
    "Breakdown",
    "Category",
    "Element",
    "Mention",
    "Scene",
    "run",
    "run_file",
    "build_schedule",
    "day_out_of_days",
    "cast_day_counts",
]

__version__ = "0.1.0"
