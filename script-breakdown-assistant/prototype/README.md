# Script Breakdown Assistant — reference prototype

A dependency-free implementation of the breakdown pipeline described in
[`../docs/SOLUTION.md`](../docs/SOLUTION.md). It reads a screenplay and produces the structured
breakdown, the stripboard, the Day Out of Days, and the call sheets that a production actually
runs on.

It exists so the design is testable rather than aspirational. The learned components in the
full design (prop/wardrobe NER, neural coreference) are represented here by their rule-based
baselines — which is the intended first step anyway: bootstrap with rules, measure them, and
require any model to beat the number before it earns its inference cost.

## Running it

Python 3.10+. No dependencies.

```bash
cd script-breakdown-assistant/prototype

# The breakdown, scene by scene, with a low-confidence review tray at the end
python3 -m breakdown.cli samples/the_last_diner.fountain --format summary

# Structured output for the API / integrations
python3 -m breakdown.cli samples/the_last_diner.fountain --format json > breakdown.json
python3 -m breakdown.cli samples/the_last_diner.fountain --format csv  > breakdown.csv

# Planning outputs. The sample is a ~4 page short, so a lower daily page target
# produces a board with several days on it.
python3 -m breakdown.cli samples/the_last_diner.fountain --format stripboard --eighths-per-day 12
python3 -m breakdown.cli samples/the_last_diner.fountain --format dood       --eighths-per-day 12
python3 -m breakdown.cli samples/the_last_diner.fountain --format callsheet  --day 1 --eighths-per-day 12
```

`--start-date YYYY-MM-DD` fixes the first shoot day (weekends are skipped), and `--title` /
`--revision` label the output.

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
```

69 tests covering slugline variants, line classification, the precision guards, alias
resolution, element identity, board packing, and the DOOD codes.

## What it does

| Module | Stage | Notes |
| --- | --- | --- |
| `segment.py` | Ingest and structure | Slugline grammar (including `INT/EXT`, numbered and European-ish forms), line classification, scene segmentation, page eighths |
| `extract.py` | Element extraction | Category lexicons, interaction-verb detection, trigger phrases for stunts/SFX/VFX/makeup, confidence scoring, evidence spans |
| `link.py` | Linking | Character alias resolution, element identity across scenes, prop/set-dressing reconciliation |
| `schedule.py` | Planning | Location-grouped stripboard, day packing, Day Out of Days, cast day counts |
| `reports.py` | Output | Summary, JSON, CSV, stripboard, DOOD, call sheet |

Three behaviours are worth calling out, because they are the design decisions rather than the
plumbing:

**Every tag cites its source.** A mention carries the character offsets of the exact text that
produced it, so `scene.body[start:end] == mention.surface` holds. The review UI in the full
product is built on this, and there is a test asserting it.

**Handling changes the category.** A jukebox in the corner is set dressing at 0.55 confidence;
a chair someone throws is a prop at 0.75. An object handled anywhere in the script is treated
as a prop everywhere, so two departments never each assume the other owns it.

**Nothing is dropped, only demoted.** Low-confidence tags land in a "possible misses" tray
rather than being discarded, because a false positive costs one click and a false negative
costs a shoot day.

## What it deliberately does not do

- No OCR or PDF/FDX ingest — plain text and Fountain only.
- Pronoun coreference is a recency heuristic, not a model.
- Prop and wardrobe recognition is lexicon-bound, so it will miss anything unusual. That gap is
  precisely what the annotated corpus and the learned extractor in the plan are for.
- The scheduler is a greedy grouping pass with no cast-availability constraints or local search.
