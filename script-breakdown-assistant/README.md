# Script Breakdown Assistant

A problem analysis, solution design, and working prototype for an NLP-powered assistant that
turns a screenplay into a production breakdown, a shooting schedule, and the reports that hang
off them — the work Assistant Directors currently do by hand over three to five days per
feature.

## What is here

| | |
| --- | --- |
| [`docs/SOLUTION.md`](docs/SOLUTION.md) | The detailed solution: problem statement, users, data model, the six-stage pipeline, NLP approach, training data, evaluation targets, error modes, security and IP, architecture, roadmap, team, cost and risk |
| [`Script_Breakdown_Assistant.pptx`](Script_Breakdown_Assistant.pptx) | A 20-slide presentation of the same material ([PDF export](Script_Breakdown_Assistant.pdf)) |
| [`deck/build_deck.py`](deck/build_deck.py) | The script that generates the deck, so its numbers cannot drift from the document |
| [`prototype/`](prototype/README.md) | A working, dependency-free implementation of the structural half of the pipeline, with 69 tests |

## The short version

The breakdown is upstream of the stripboard, the budget, and every department's pull list, so
its errors do not cancel — they compound. The expensive failure is not the days of tagging; it
is the single element nobody wrote down, discovered on the shoot day while a $200k-a-day unit
waits.

The design follows from that asymmetry. A false positive costs one click and a false negative
costs a shoot day, so the system optimises for recall, demotes rather than discards, links every
tag to the exact span of script that produced it, and never locks a breakdown on its own. Rules
handle the structural 70% of the problem where screenplay format is explicit; learned models are
reserved for the open-vocabulary parts — props, wardrobe, coreference — where they actually earn
their inference cost.

## Try the prototype

```bash
cd prototype
python3 -m breakdown.cli samples/the_last_diner.fountain --format summary
python3 -m breakdown.cli samples/the_last_diner.fountain --format stripboard --eighths-per-day 12
python3 -m breakdown.cli samples/the_last_diner.fountain --format dood --eighths-per-day 12
python3 -m unittest discover -s tests -t . -v
```

No dependencies. It parses the script, extracts and categorizes elements with confidence scores,
folds `SMITH` into `AGENT SMITH`, groups scenes into a location-ordered board, and prints the Day
Out of Days with hold days made visible.

## Rebuild the deck

```bash
pip install -r deck/requirements.txt
python3 deck/build_deck.py
```
