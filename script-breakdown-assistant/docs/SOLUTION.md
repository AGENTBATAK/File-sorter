# Script Breakdown Assistant — Detailed Solution

A design and delivery document for an NLP-powered assistant that turns a screenplay into a
structured production breakdown, a shooting schedule, and the reports that hang off them.

---

## 1. The problem, stated precisely

A script breakdown is the act of reading a screenplay scene by scene and recording every
physical, human, and logistical element the production must supply on the shoot day: which
actors, which props, which wardrobe, which vehicles, which stunts, which visual effects, which
location. It is the input to almost everything downstream — the stripboard, the Day Out of Days
report, the call sheets, the department pull lists, and the budget.

Today that work is done by hand. A 1st Assistant Director reads a 100-page script with a
highlighter or a tagging tool and produces a few hundred breakdown sheets. The work is slow and
it is unforgiving:

| Symptom | Consequence |
| --- | --- |
| Reading and tagging a feature takes 3–5 working days | The AD is unavailable for creative and logistical prep during the busiest week of pre-production |
| A missed prop or wardrobe change is not discovered until the shoot day | The unit waits. On a mid-size feature a shoot day is roughly $200k–$300k, so an hour of waiting is real money |
| Element names drift ("AGENT SMITH", "SMITH", "THE AGENT") | Character counts, DOOD, and cast day calculations are wrong, which corrupts the budget |
| Re-breakdown after every script revision (coloured pages) | Each revision costs hours again; teams skip it and the schedule silently rots |
| Non-standard or multilingual formatting | Manual reformatting or translation passes before breakdown can even begin |

The failure mode is compounding: the breakdown is upstream of scheduling and budgeting, so a
small extraction error becomes a scheduling error, which becomes a budget error, which becomes
an overage. Productions that run more than about 30% over budget are dramatically more likely to
fail outright.

**Problem statement.** Given a screenplay in any of the formats a production actually receives
(PDF, scanned PDF, Final Draft `.fdx`, Fountain, Word), produce a complete, auditable, editable
breakdown of every production element, keep it synchronized across script revisions, and emit it
into the scheduling, budgeting, and asset systems the crew already uses — in minutes, not days,
with the human retaining final authority over every tag.

### 1.1 Goals

1. Reduce first-pass breakdown time for a feature from days to under an hour of human review.
2. Never silently drop an element. Optimize for recall, and surface uncertainty rather than hide it.
3. Keep a human in the loop by construction: every machine tag is a *suggestion* until confirmed.
4. Make revisions cheap: re-breaking a revised script must be a diff, not a restart.
5. Emit into existing pipelines (Movie Magic, Final Draft, StudioBinder-style CSV, call sheets).

### 1.2 Non-goals

- We are not writing a screenwriting editor. We ingest scripts, we do not author them.
- We are not replacing the AD. The tool proposes; the AD disposes.
- We are not doing full budgeting. We produce the element and day counts a budget is built from.
- We are not training on customer scripts by default. Opt-in only, with contractual rights.

---

## 2. Users and jobs to be done

| Persona | What they need from the breakdown | Success looks like |
| --- | --- | --- |
| **1st Assistant Director** | The master breakdown and the stripboard. Owns correctness. | First pass reviewed in under an hour; no element discovered late on set |
| **Line Producer / UPM** | Element counts, cast days, location days to build and defend the budget | Budget assumptions traceable to a specific scene and line of script |
| **Production Manager / 2nd AD** | DOOD, cast call times, daily call sheets | Call sheets generated from the schedule, not retyped |
| **Props Master** | Every prop, which scene, hero vs. background, quantity | A pull list that matches the script, exportable to inventory |
| **Costume Designer** | Wardrobe per character per scene, and every change/continuity beat | Change list with scene ordering and continuity notes |
| **Location Manager** | Distinct locations, INT/EXT, day/night, scene counts per location | Scout list ranked by shoot days |
| **VFX / Stunt Coordinator** | Flagged scenes with the triggering line of script | Early visibility on the expensive scenes |

**The core workflow** all of them share: import script → machine pass → human review and
correction → lock breakdown → schedule → publish reports → repeat on each script revision.

---

## 3. Solution overview

A pipeline of narrow, individually testable stages, wrapped in a review UI that treats machine
output as a draft.

```
  Script file            Normalized script        Breakdown             Plan
  ───────────            ─────────────────        ─────────             ────
  PDF / scan   ─┐                                ┌─ Scenes            ┌─ Stripboard
  FDX          ─┼─► Ingest ─► Segment ─► Extract ─┼─ Elements  ─► Plan ┼─ DOOD
  Fountain     ─┤   + OCR     scenes     + link   └─ Mentions          └─ Call sheets
  DOCX         ─┘                                                       Exports
                                    ▲                    │
                                    └──── human review ◄─┘
```

Stage responsibilities:

1. **Ingest** — get from a file to a clean, line-oriented text stream with layout metadata
   (indentation, capitalization, page numbers). OCR only when the PDF has no text layer.
2. **Segment** — classify every line as scene heading, action, character cue, dialogue,
   parenthetical, transition, or shot; group into scenes.
3. **Extract** — find element mentions inside action and dialogue; classify into categories.
4. **Link (coreference / normalization)** — collapse mentions of the same real thing into one
   element with one canonical name, across the whole script.
5. **Plan** — order scenes into a stripboard subject to constraints; derive DOOD and call sheets.
6. **Review** — every stage's output is inspectable, editable, and its edits feed back as
   training signal and as project-local overrides.

The pipeline is deliberately *hybrid*: deterministic rules where the format is explicit
(sluglines, character cues, page structure) and learned models only where language is genuinely
open-ended (props, wardrobe, coreference). Rules give us precision and explainability for free
on the 70% of the problem that is structural; models are reserved for the part that needs them.

---

## 4. Data model

### 4.1 Core entities

```
Project ──< Script ──< Revision ──< Scene ──< Mention >── Element
                                      │                     │
                                      └──< SceneElement ─────┘   (link table, carries role)
Project ──< Schedule ──< Strip (─► Scene)  ──< Day
```

### 4.2 Scene

| Field | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Stable across revisions where possible |
| `number` | string | Script scene number; may be `12A` after revisions |
| `sequence` | int | Script order |
| `int_ext` | enum | `INT`, `EXT`, `INT_EXT`, `UNKNOWN` |
| `set_name` | string | Normalized location/set, e.g. `DINER` |
| `time_of_day` | enum | `DAY`, `NIGHT`, `DAWN`, `DUSK`, `CONTINUOUS`, `UNKNOWN` |
| `raw_heading` | string | Verbatim slugline, for audit |
| `page_start`, `page_eighths` | numeric | Length in eighths of a page — the scheduling unit |
| `synopsis` | text | Auto-summarized, human-editable |
| `body` | text | Full scene text |
| `confidence` | float | Parser confidence in the heading classification |

### 4.3 Element

One row per real-world thing, shared across scenes.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | uuid | |
| `category` | enum | 20 standard categories (see 4.4) |
| `name` | string | Canonical display name |
| `aliases` | string[] | Every surface form seen in the script |
| `description` | text | |
| `department` | enum | Derived from category, overridable |
| `attributes` | jsonb | Category-specific: quantity, hero/background, period, size |
| `assets` | file[] | Reference images, spec sheets |
| `status` | enum | `suggested`, `confirmed`, `rejected`, `manual` |
| `confidence` | float | Max confidence across its mentions |

### 4.4 Categories

Aligned with the industry-standard colour-coded breakdown so exports map 1:1:

`CAST`, `BACKGROUND` (extras), `STUNTS`, `VEHICLES`, `PROPS`, `SET_DRESSING`, `WARDROBE`,
`MAKEUP_HAIR`, `SPECIAL_EFFECTS`, `VISUAL_EFFECTS`, `ANIMALS`, `ANIMAL_WRANGLER`, `MUSIC`,
`SOUND`, `SPECIAL_EQUIPMENT`, `SECURITY`, `ADDITIONAL_LABOR`, `GREENERY`, `MISC`, `NOTES`.

### 4.5 Mention

The evidence layer. This is what makes the system auditable and what makes review fast.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | uuid | |
| `element_id` | uuid | Nullable until linked |
| `scene_id` | uuid | |
| `span_start`, `span_end` | int | Character offsets into scene body |
| `surface` | string | Exact text, e.g. `"a chipped enamel mug"` |
| `predicted_category` | enum | |
| `confidence` | float | |
| `source` | enum | `rule`, `model`, `human` |

Every tag in the UI links back to the exact line of script that produced it. An AD can never be
asked to trust a tag whose origin they cannot see in one click.

### 4.6 Scheduling entities

**Strip** — one scene positioned in the shooting order: `scene_id`, `day_id`, `order`,
`estimated_hours`, `unit`, `locked`, `notes`. **Day** — `date`, `unit`, `location`,
`call_time`, `wrap_time`, `is_company_move`. Banners and day-breaks are strips with no scene.

### 4.7 JSON breakdown interchange

The pipeline's canonical output, and the format the reference prototype emits:

```json
{
  "project": "Untitled Feature",
  "revision": "Blue 2026-08-09",
  "scenes": [
    {
      "number": "1",
      "int_ext": "INT",
      "set_name": "DINER",
      "time_of_day": "NIGHT",
      "page_eighths": 12,
      "elements": {
        "CAST": ["MAYA", "DOC"],
        "PROPS": ["chipped enamel mug", "revolver"],
        "WARDROBE": ["leather jacket"],
        "VEHICLES": [],
        "VISUAL_EFFECTS": []
      },
      "mentions": [
        {"surface": "chipped enamel mug", "category": "PROPS",
         "span": [142, 161], "confidence": 0.71, "source": "model"}
      ]
    }
  ]
}
```

---

## 5. The pipeline in detail

### 5.1 Ingest

- **Text-layer PDF** — extract with `pdfplumber`/`PyMuPDF`, preserving x-position per word. The
  x-offset is the single most informative feature in a screenplay: dialogue, character cues,
  and action live at fixed, distinguishable indents.
- **Scanned PDF** — detect absence of a text layer, then OCR (Tesseract, or PaddleOCR for
  non-Latin scripts) at 300 DPI with deskew and despeckle. Retain word-level bounding boxes so
  indentation reasoning still works. Flag pages with mean OCR confidence below threshold for
  human spot-check rather than trusting them.
- **FDX / Fountain** — these carry explicit element types. Parse them structurally and skip
  layout inference entirely. FDX also carries scene numbers and revision colours.
- **DOCX** — style-name mapping first, indentation fallback.
- **Normalization** — de-hyphenate line breaks, strip headers/footers/page numbers and
  `CONTINUED:` markers, normalize smart quotes and dashes, detect and strip watermarks.

### 5.2 Scene segmentation and line classification

Rules first, model second:

- A **scene heading** matches an anchored pattern over a left-margin, all-caps line:
  `^(INT|EXT|INT\.?/EXT|I/E)[\.\s]` and optionally ends in a time-of-day token. We also accept
  numbered forms (`12  INT. DINER - NIGHT  12`) and European variants.
- A **character cue** is an all-caps short line at the dialogue indent, not ending in a period,
  optionally followed by `(V.O.)`, `(O.S.)`, `(CONT'D)`.
- **Dialogue** is the block under a cue at the dialogue indent; **parenthetical** is a
  wrapped-in-parens line inside it; **transition** matches `CUT TO:`, `DISSOLVE TO:`, etc.;
  everything else at the action indent is **action**.

For scripts where indentation is unreliable (bad OCR, reformatted exports), fall back to a
sequence labeller (BiLSTM-CRF, or a fine-tuned small transformer) over line-level features:
capitalization ratio, leading whitespace, line length, previous/next line class, presence of
terminal punctuation. This mirrors the published screenplay-parser literature, which treats
parsing as line-tagging precisely because format cannot be assumed.

Time-of-day and INT/EXT are parsed from the heading; a missing time-of-day inherits from the
previous scene when the heading says `CONTINUOUS`, otherwise it is marked `UNKNOWN` and
surfaced for review rather than guessed.

**Page eighths** are computed from the physical line count of the scene against a 55-line page,
rounded to the nearest eighth, with a minimum of 1/8 — this is the unit the stripboard runs on.

### 5.3 Element extraction

Different categories need genuinely different machinery:

| Category | Primary method | Why |
| --- | --- | --- |
| `CAST` | Rule: the set of character cues, plus all-caps mentions in action | Cues are structurally explicit; near-perfect precision |
| `BACKGROUND` | Lexicon + pattern (`a crowd of`, `PATRONS`, `passers-by`) | Small closed vocabulary, plural/collective nouns |
| Locations / sets | Rule from the slugline, plus normalization | Explicit |
| `PROPS` | Learned NER + interaction heuristics | Open vocabulary; needs context |
| `WARDROBE` | Learned NER + garment lexicon | Open vocabulary but strongly lexical |
| `VEHICLES` | Lexicon + NER | Mostly a closed-ish vocabulary with modifiers |
| `STUNTS`, `SFX`, `VFX` | Trigger-phrase classifier at sentence level | These are *events*, not nouns — better as scene-level flags |
| `ANIMALS`, `MUSIC`, `SOUND` | Lexicon + NER | |

**Props — the hard case.** A prop is not "a noun in the action". It is an object a character
*interacts with*. The discriminating signal is syntactic: the object of a manipulation verb
whose subject is a character. So:

1. Dependency-parse each action sentence.
2. Take noun phrases in the `dobj`/`obj`/`pobj` position of verbs in a manipulation lexicon
   (`grab, hold, pick up, draw, pour, load, hand, throw, unfold, button, wear, drop, slam`).
3. Score the head noun against a learned classifier for prop-likeness (portable, concrete,
   human-scale) using embeddings plus a curated lexicon.
4. Everything concrete that is *not* interacted with becomes a `SET_DRESSING` suggestion at
   lower confidence — which is the correct department split, and it means we never drop a noun,
   we only demote it.

`He buttons his jacket` is the canonical ambiguity: `button` is a manipulation verb and `jacket`
is in the garment lexicon, so it emits a `WARDROBE` mention (garment lexicon wins over prop) *and*
a continuity note, since a garment being manipulated on-screen is a wardrobe continuity beat.

**Confidence is first-class.** Every mention carries a calibrated score. The UI has three bands:
auto-accepted (high), shown as a suggestion needing one click (medium), and collected in a
"possible misses" tray (low). We tune the thresholds for recall, because the cost of a false
positive is one click and the cost of a false negative is a shoot-day delay. The asymmetry is
enormous and should be reflected everywhere in the tuning.

### 5.4 Linking and coreference

Three distinct problems, often conflated:

1. **Alias resolution** — `AGENT SMITH` / `SMITH` / `THE AGENT` are one character. Solved with
   string containment over the cue vocabulary, plus title stripping, plus a same-scene
   co-occurrence check (two names that appear in dialogue with each other in the same scene are
   probably not the same person), plus a review prompt for the ambiguous residue.
2. **Pronominal coreference** — `he`, `she`, `they` back to a character. Screenplays are
   unusually tractable here because the candidate set per scene is small and the character cues
   give a strong salience prior. A neural coref model (e.g. a fine-tuned SpanBERT-style
   resolver) restricted to the scene's character set, with the most-recently-cued character as
   the prior, works well. This matters because `She loads the revolver` must attribute the prop
   to the right character for the DOOD and the props-per-actor list.
3. **Element identity across scenes** — the `revolver` in scene 1 and scene 40 are one prop.
   Resolved by normalized-head-noun matching plus modifier compatibility, with a merge/split
   control in the UI. Merges are a per-project override that persists across revisions.

### 5.5 Revision diffing

Productions revise constantly, and re-breaking from scratch is the reason teams stop keeping the
breakdown current. On a new revision we:

1. Align scenes between revisions (heading + fuzzy body similarity, robust to renumbering).
2. Classify each scene as unchanged, modified, added, or omitted.
3. Re-run extraction *only* on modified and added scenes.
4. Preserve every human confirmation on unchanged scenes.
5. Present a diff: "3 scenes changed, 2 new props, 1 character removed from sc. 42."

This turns a re-break from hours into a five-minute review, which is what makes the tool sticky.

### 5.6 Scheduling

Given the breakdown, produce a stripboard. This is a constrained ordering problem:

- **Objective** — minimize company moves, minimize cast days (an actor paid for a day should
  work that day), respect day/night blocks, group by location, honour actor availability
  windows, keep daily page-eighths under a target.
- **Method** — greedy grouping by `(location, int_ext, time_of_day)` to build candidate blocks,
  then local search / simulated annealing over block ordering against a weighted cost function.
  Hard constraints (availability, locked strips) are enforced as feasibility filters; soft
  constraints are cost terms with user-tunable weights. This is not where the ML value is; a
  well-tuned heuristic beats a black box here because the AD needs to understand *why* a scene
  moved, and be able to lock it and re-solve.
- **Outputs** — stripboard, Day Out of Days (per cast member: Start Work / Work / Hold / Finish),
  and per-day call sheets with scene list, cast call times, location, and department notes.

---

## 6. UX flows

**Flow 1 — First breakdown.**
Upload script → progress view with per-stage status → *Scene review* (a left rail of scenes, the
script text on the right with tags inline and colour-coded) → the AD works top-down, confirming
with keyboard shortcuts (`1`–`9` to categorize the selected span, `Enter` to confirm, `X` to
reject) → a "possible misses" tray at the bottom of each scene holds low-confidence candidates
→ lock the breakdown.

The single most important interaction detail: **selecting any text in the script and pressing a
category key creates an element.** Everything else in the review UI is secondary to making
manual tagging faster than the tool the AD used before.

**Flow 2 — Element review.** A cross-scene view per category: all props in one list, with scene
counts, merge/split, bulk re-categorize, and per-element notes and reference images. This is
where duplicate collapsing actually happens, because it is visible there and invisible in the
scene view.

**Flow 3 — Schedule.** Drag strips on a board, lock what must not move, hit re-solve, inspect
the diff. Conflicts (an actor double-booked, a night scene in a day block) surface as inline
warnings on the strip, not as a modal.

**Flow 4 — Publish.** Choose recipients and formats; generate call sheets, DOOD, department
pull lists; push to the integrations configured for the project.

**Flow 5 — Revision.** Upload the new coloured pages, review the diff, accept, re-solve schedule.

Collaboration throughout: per-project roles (AD writes, department heads comment), comment
threads anchored to an element or scene, and an activity log. Departments need to see the
breakdown as soon as it is drafted, not when it is finished.

---

## 7. Integrations

| Target | Direction | Mechanism |
| --- | --- | --- |
| Final Draft | in/out | `.fdx` XML, including scene numbers and revision colours |
| Fountain | in/out | Plain-text spec |
| Movie Magic Scheduling | out | Breakdown CSV / `.sex`-compatible export; scene, elements, eighths |
| Movie Magic Budgeting | out | Element and day counts as CSV for budget line seeding |
| StudioBinder / Yamdu / Celtx | out | CSV/XLSX in their column conventions |
| Call sheets | out | Branded PDF + email/SMS distribution |
| Asset & inventory systems | both | REST API + webhooks; props/wardrobe pull lists with status |
| Task trackers (Jira, Trello, Asana, ShotGrid) | out | Webhook: confirmed VFX/prop element → task in the department board |
| Storage (Drive, Dropbox, Box) | in | Watch a folder for new revisions |

Everything is also available through a public REST API and signed webhooks, because studios will
want to wire this into pipelines we have not anticipated.

---

## 8. Evaluation

### 8.1 Component metrics and targets

| Component | Metric | MVP target | v1 target |
| --- | --- | --- | --- |
| Line classification | Accuracy | 97% | 99% |
| Scene segmentation | Boundary F1 | 98% | 99.5% |
| INT/EXT + time-of-day | Accuracy | 97% | 99% |
| Character extraction | F1 | 95% | 98% |
| Character alias clustering | B³ F1 | 85% | 93% |
| Pronoun coreference | CoNLL F1 (MUC/B³/CEAF avg) | 70% | 80% |
| Props | Recall / Precision | 85% / 70% | 92% / 80% |
| Wardrobe | Recall / Precision | 80% / 70% | 90% / 80% |
| Vehicles / animals | F1 | 85% | 92% |
| VFX / stunt scene flags | Recall | 90% | 97% |
| Page eighths | Mean abs. error | 0.5/8 | 0.25/8 |

Recall is quoted before precision deliberately, and the targets are asymmetric, for the reason
given in 5.3.

### 8.2 End-to-end metrics

These are the ones that decide whether the product is real:

- **Time to reviewed breakdown** — wall-clock from upload to AD-locked, versus their manual
  baseline. Target: ≥ 80% reduction.
- **Correction rate** — edits per 100 machine tags. Target: < 15 at v1. Tracked per category so
  we know where to spend model effort.
- **Escaped-miss rate** — elements added *after* the breakdown was locked, discovered during
  prep or shooting. This is the metric that maps to real production cost. Target: near zero.
- **Revision turnaround** — minutes to re-break a coloured revision. Target: < 10 minutes.

### 8.3 Method

Hold out a benchmark of 30+ scripts spanning genre, era, budget tier, and format quality
(including deliberately bad scans and non-US formatting), gold-annotated by two ADs with
adjudication of disagreements. Report per-script, not just pooled, so a single long script cannot
mask failures. Run the full suite in CI on every model change and block regressions. Separately,
run periodic timed studies with working ADs on scripts they have broken down manually, comparing
our output to their sheets element by element.

---

## 9. Training data and annotation

- **Corpus** — public-domain and licensed screenplays, plus scripts contributed under explicit
  written grant. Target 300+ scripts, ~40k scenes, for the extraction models; the structural
  parser needs far less because it is mostly rules.
- **Bootstrapping** — run the rule layer over the corpus to produce weak labels, then have
  annotators *correct* rather than tag from scratch. This is roughly 5× faster and it directly
  measures rule-layer quality as a side effect.
- **Annotation schema** — span-level category labels using the 20 production categories,
  element-identity clusters per script, and character coreference chains. Guidelines must pin
  down the genuinely contested cases up front: prop vs. set dressing (is it interacted with?),
  wardrobe vs. prop (is it worn?), specific vs. generic ("a gun" vs. "Maya's Colt"), and
  off-screen mentions (referenced in dialogue but not present — tagged, but flagged `mentioned`
  not `present`).
- **Quality control** — double-annotate 15%, require Cohen's κ ≥ 0.75 per category, adjudicate
  below that and revise the guidelines rather than blaming annotators.
- **Feedback loop** — user corrections in the product are the highest-value data we will ever
  have. Collected only under opt-in, and used as (a) per-project overrides immediately and
  (b) aggregate training data on a retraining cadence, after review for leakage of identifiable
  content.

---

## 10. Error modes and mitigations

| # | Error mode | Cause | Mitigation |
| --- | --- | --- | --- |
| 1 | Missed prop from unusual phrasing | Open vocabulary, indirect phrasing | Recall-first thresholds; "possible misses" tray; set-dressing demotion instead of deletion |
| 2 | Scene segmentation breaks | Malformed slugline, `INT/EXT`, missing time-of-day, reformatted export | Permissive heading patterns + learned line tagger fallback; flag low-confidence headings for review |
| 3 | False positive props | Every concrete noun tagged | Interaction-verb requirement; separate set-dressing category; precision monitored per category |
| 4 | Wrong coreference | Multiple same-gender characters in a scene | Scene-scoped candidate set, cue-recency prior, and a confidence floor below which the mention is left unattached rather than misattached |
| 5 | Duplicate elements | Alias drift across 120 pages | Cross-scene element view with merge; persistent per-project alias map |
| 6 | OCR garbage | Scanned or photographed pages | Confidence-gated OCR, page-level flags, and a hard refusal to auto-lock a breakdown containing low-confidence pages |
| 7 | Non-US / multilingual formats | European sluglines, translated scripts | Locale-configurable heading grammar; multilingual models; never require a reformatting pass as a precondition |
| 8 | Over-trust in automation | Users accept everything without reading | Nothing auto-locks; review progress is explicit per scene; the lock action states how many low-confidence tags remain unreviewed |
| 9 | Silent drift after revisions | Re-break skipped | Revision diffing that makes the re-break cheap, plus a staleness banner when the schedule's source revision is not the latest |
| 10 | Schedule solver produces something an AD would never do | Objective mismatch | Tunable weights, hard locks, and an explanation of the cost delta for any move |

The through-line: **fail loudly, degrade to a suggestion, never delete silently.**

---

## 11. Security, privacy, and legal

Unreleased screenplays are among the most leak-sensitive documents in the industry, and a leak
would end the product. This is a first-class requirement, not a compliance checkbox.

- **In transit** TLS 1.3. **At rest** AES-256 with per-project keys; customer-managed keys (KMS/HSM)
  available on enterprise plans.
- **Retention** — configurable, defaulting to purge of source files after processing; only the
  structured breakdown is retained. Hard delete with certificate of destruction on request.
- **Access control** — per-project RBAC, SSO/SAML, enforced MFA for enterprise, full audit log of
  every view, export, and download.
- **Watermarking** — per-user forensic watermarking on generated PDFs so a leak is traceable.
- **Isolation** — per-tenant storage isolation; no cross-tenant model inference caching.
- **Training rights** — no customer content used for training without a separate, explicit,
  revocable written grant. Default off. Enterprise contracts state this plainly.
- **Third-party AI** — if any external LLM API is used, it must be under a zero-retention
  agreement; otherwise inference stays inside our infrastructure. Given the sensitivity, the
  default posture is self-hosted models.
- **Copyright** — we process the customer's own document under their instruction; we do not
  redistribute it and we do not train on it. Our own training corpus is public-domain or
  licensed, with provenance recorded per document.
- **Explainability** — every machine decision is traceable to its source span and its method
  (`rule` vs. `model`), and every one is user-editable. This is both a UX requirement and the
  practical answer to "why did it say that?".
- **Compliance path** — SOC 2 Type II is the realistic gate for studio sales; design the audit
  log, access control, and retention behaviour for it from the start rather than retrofitting.
  GDPR/CCPA obligations are light (little personal data) but crew contact details in call sheets
  *are* personal data and must be handled accordingly.

---

## 12. Architecture and deployment

```
                        ┌──────────────────────────────┐
   Web / iPad client ───►      API Gateway (REST)       │
                        │      authn/z, rate limit      │
                        └───────────────┬───────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
            ┌───────────────┐   ┌───────────────┐   ┌───────────────┐
            │  Ingest svc   │   │ Breakdown svc │   │ Schedule svc  │
            │ OCR / parse   │   │ NER / coref   │   │ optimizer     │
            └───────┬───────┘   └───────┬───────┘   └───────┬───────┘
                    │                   │                   │
                    └────────► Job queue (Redis/SQS) ◄───────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
             PostgreSQL          Object storage        Export / notify
          (breakdown, users)     (scripts, assets)    (PDF, CSV, webhooks)
```

- **Stateless services**, containerized, autoscaled. Long jobs run as queued workers so a
  120-page OCR pass never blocks a request.
- **GPU** only for the extraction and coref models; a single T4/L4-class instance handles the
  expected throughput because inference is bursty and cacheable (a script is broken down once,
  then only diffed). Distil-size models are chosen deliberately so CPU inference is a viable
  fallback and on-prem deployment stays affordable.
- **On-prem / VPC deployment** offered as a Helm chart for studios that will not send scripts to
  a third party. This is a sales requirement in the enterprise segment, so the architecture
  avoids managed-service lock-in in the critical path.
- **Indicative infrastructure cost** at 10–20 scripts/day: one GPU node (~$400–900/mo depending
  on class and commitment), two CPU app nodes, managed Postgres, object storage, and egress —
  on the order of **$1.2k–$2k/month**, i.e. ~$15–24k/year.

---

## 13. Roadmap

| Phase | Deliverable | Exit criteria |
| --- | --- | --- |
| **P0 — Foundations** | Requirements, benchmark corpus, annotation guidelines, ingest + text extraction | 30 gold scripts annotated; PDF/FDX/Fountain in, clean text out |
| **P1 — Structure** | Line classifier, scene segmentation, character extraction, review UI v1 | Scene F1 ≥ 98%, character F1 ≥ 95%, an AD can review a script end to end |
| **P2 — Elements** | Props/wardrobe/vehicles/VFX extraction, alias + coref linking, element view | Props recall ≥ 85%; correction rate < 25/100 tags |
| **P3 — Planning** | Stripboard, scheduler, DOOD, call sheets | An AD schedules a real feature entirely in-product |
| **P4 — Pipeline** | Exports, integrations, revision diffing, collaboration, API | Re-break of a coloured revision in < 10 min |
| **P5 — Hardening** | Accuracy tuning from beta corrections, SOC 2 readiness, on-prem chart, docs | Beta customers renew; escaped-miss rate ≈ 0 |

Sequencing rationale: structure before elements (elements are meaningless without correct scene
boundaries), review UI early (it is the data-collection engine for everything after it), and
scheduling before integrations (integrations without a schedule have nothing to export).

## 14. Team

| Role | Allocation | Responsibility |
| --- | --- | --- |
| Product / project lead | 0.5 | Scope, domain liaison, beta management |
| NLP/ML engineers | 2.0 | Parser, extraction, coref, evaluation harness |
| Backend engineer | 1.0 | API, pipeline orchestration, integrations, exports |
| Frontend engineer | 1.0 | Review UI, stripboard, collaboration |
| UI/UX designer | 0.5 | Review and scheduling interaction design |
| QA engineer | 0.5 | Benchmark automation, release testing |
| Data annotators | 1.5 (contract) | Corpus annotation, adjudication |
| Industry advisor (1st AD / line producer) | 0.2 | Validation, guideline arbitration, beta recruiting |

Roughly 7 FTE, of which the two ML engineers and the annotation contract are the schedule-
critical path. The industry advisor is small in headcount and enormous in leverage: nearly every
annotation-guideline dispute and every "would an AD actually do this?" question routes through
them.

## 15. Cost and ROI

**Build.** At fully loaded rates of ~$180k/engineer-year, a ~7 FTE team through P0–P5 lands
around **$1.2M–$1.8M**, plus ~$60–100k for annotation and ~$20k for infrastructure during
development. Ongoing maintenance, retraining, and support runs ~$250–350k/year.

**Value, per production.** The direct, defensible saving is AD time: 3–5 days of first-pass
breakdown plus re-breaks on every revision, reduced to hours. At an AD's day rate that alone is
a few thousand dollars per project, which is real but not the argument.

The argument is the *escaped miss*. A mid-size feature shoot day costs $200k–$300k. A single
element discovered on the day — the wrong period wardrobe, a missing hero prop, an unflagged
stunt — routinely costs a half-day of unit time. Preventing one such incident per production
pays for the tool many times over, and the tool's whole design (recall-first, flag-don't-drop,
cheap re-breaks) is aimed at exactly that failure. Faster, more accurate breakdowns also feed a
more defensible budget, which is where the 30%-overage failure risk actually lives.

**Pricing that follows from that.** Per-project pricing matches how the industry budgets
(productions are cost centres with line items, not perpetual subscriptions):

| Tier | Price | For |
| --- | --- | --- |
| Free trial | 1 script, 20 pages | Evaluation; the demo *is* the marketing |
| Indie | $49/mo or $199/project | Shorts, indie features, student films |
| Pro | $149/mo per production | Full breakdown + scheduling + call sheets + exports |
| Studio | $499+/mo per production | Multi-unit, collaboration, integrations, SSO, support SLA |
| Enterprise / on-prem | Annual contract | VPC or on-prem, custom integrations, SOC 2 artifacts, CMK |

## 16. Competitive position

The market is not empty, but it is split. Tools cluster into breakdown-focused (StudioBinder,
Scriptation), scheduling-focused (Movie Magic, Studiovity), and all-in-one suites (Celtx, Yamdu),
with Filmustage and Shamel pushing hardest on AI breakdown specifically. Movie Magic remains the
scheduling standard and the format everything must interoperate with.

Where we differentiate:

1. **Evidence-linked, confidence-scored tags.** Competitors present tags as facts. We present
   them as claims with a citation and a score, which is what makes review fast and trustworthy.
2. **Revision diffing.** Nobody solves the re-break problem well, and it is the reason
   breakdowns go stale in practice.
3. **Recall-first design with an explicit misses tray.** The product's stated job is to never let
   an element escape, and it is measured on that.
4. **Deployment flexibility.** On-prem/VPC removes the single biggest studio objection, and the
   model-size choices are made to keep that affordable.
5. **Coreference done properly**, so props and wardrobe attribute to the right character, which
   is what makes department pull lists correct rather than approximately correct.

The honest risk is that Filmustage and the incumbents converge on the same feature set. The
defensible moat is the correction data from real productions and the accuracy benchmark we
publish against it — not the pipeline architecture, which is reproducible.

## 17. Risks

| Risk | Impact | Likelihood | Response |
| --- | --- | --- | --- |
| Accuracy below the trust threshold; users revert to manual | Fatal | Medium | Recall-first tuning, evidence links, per-category published benchmarks, gate GA on correction rate |
| Script format variability breaks parsing | High | High | Hybrid rules + learned line tagger; benchmark deliberately includes bad scans and non-US formats |
| Adoption resistance from ADs with entrenched workflows | High | Medium | Import/export parity with Movie Magic so the tool is additive, not a migration; keyboard-first manual tagging that beats their current tool even with AI off |
| Script leak or security incident | Fatal | Low | Encryption, purge-by-default, watermarking, audit logs, on-prem option, SOC 2 |
| Legal exposure from training data | High | Low | Public-domain/licensed corpus only, provenance tracked, opt-in for customer data |
| Compute cost at scale | Medium | Medium | Distil-size models, aggressive caching, CPU fallback, batch inference |
| Incumbent competitive response | Medium | High | Compete on the parts that require production data and domain judgement, not on feature checklists |
| Seasonal/cyclical demand and industry downturns | Medium | Medium | Per-project pricing that scales down with the customer, plus non-feature segments (commercials, episodic, corporate) |

---

## 18. Reference prototype

`script-breakdown-assistant/prototype/` contains a working, dependency-free implementation of the
structural half of this pipeline: Fountain/plain-text ingest, line classification, scene
segmentation, rule-and-lexicon element extraction with confidence scores and evidence spans,
character alias clustering, page-eighths estimation, stripboard generation, and Day Out of Days.

It exists to make this document concrete and testable rather than aspirational — the schemas in
section 4 are the schemas it emits, and the stage boundaries in section 5 are its module
boundaries. It is not the product: the learned components described in 5.3 and 5.4 are
represented by their rule-based baselines, which is precisely the "bootstrap the rules first,
then measure what the model must beat" strategy the plan calls for.

```bash
cd script-breakdown-assistant/prototype
python3 -m breakdown.cli samples/the_last_diner.fountain --format summary
python3 -m breakdown.cli samples/the_last_diner.fountain --format json > breakdown.json
python3 -m breakdown.cli samples/the_last_diner.fountain --format stripboard --eighths-per-day 12
python3 -m breakdown.cli samples/the_last_diner.fountain --format dood --eighths-per-day 12
python3 -m unittest discover -s tests -t . -v
```
