# 1.2 docs: the rows of replay.md that name scenario tests become left — design spec

Card `997c71a1`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `92574380` (1.1, the recordings move
to `tests/recordings`, commit `c24dd3fb`). Docs card: no code, no new tests.

## Parent constraints

There is no separate design document for M11; the milestone card's description is the parent spec (as in
`docs/superpowers/specs/1-1-tests-the-92574380.md:6-8`). It is cited by paragraph: P1 "Goal", P2 "Why this is more
than a deletion", P3 "Order", P4 "Decisions", P5 "Run order". Repository rules are cited by line of `CLAUDE.md`.

- `tests/scenario/` is deleted, as the owner decided on 12-09; the recordings stay as data (milestone P1).
- "122 rows of docs/project/engine-test-map/ name scenario tests, and the meta-test
  `tests/architecture/test_map_rows_name_real_tests.py` fails a row that is not left and names a test that does not
  exist" (milestone P2). This card handles the rows of `replay.md`; card 1.3 handles the other maps.
- "1.2 and 1.3 the test-map rows that name scenario tests become left"; each card leaves all three gates green
  (milestone P3; story description; `CLAUDE.md:9-20`).
- Never loosen a guard, a gate or an existing test (`CLAUDE.md:38`). `tests/scenario/` is frozen (`CLAUDE.md:34`).
- The meta-tests of the audit run under the gates and must stay green (`CLAUDE.md:50-55`).

## What must be true after this card

### 1. Every non-left row of `## Scenarios` in `docs/project/engine-test-map/replay.md` is `left`

Today the `## Scenarios` table (`replay.md:67` on) has 70 rows: 3 `replayed`, 50 `deviation`, 17 `left`. Each of the
53 non-left rows names exactly one `unlit` test,
`tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<scenario>]`, and no other test. So the
card's second branch ("a row that names a scenario test and also a test outside tests/scenario/ keeps its verdict and
drops the scenario name") has no case in this file; the implementer confirms that with the grep of step 1 and applies
only the first branch.

For each of the 53 rows:

- **scenario cell**: unchanged. The rows keep their order and their number (70).
- **verdict cell**: `left`. No other verdict is used ("Do not invent a new verdict", card).
- **`unlit` test cell**: empty (a single space between the pipes, as the 17 existing `left` rows have: `| left |  |`).
- **note cell**: exactly this text, then the row's former verdict and its deviation links:

  - a former `deviation` row:
    `the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `deviation`, with <the row's existing links, unchanged, in their order>`
  - a former `replayed` row (empty note today):
    `the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `replayed``

  Every `[text](../engine-deviations.md#anchor)` link a row holds today is kept byte for byte ("The deviation links of
  a row stay", card). The former verdict is recorded in the note so that what the map proved is not lost; it is not a
  verdict.

The 17 rows that are already `left` are not changed.

### 2. One paragraph at the top of `replay.md` states the rule once

Inserted after the opening paragraph (after `replay.md:12`) and before `## Findings` (`replay.md:14`), separated by
blank lines. It is not a heading, so `## Findings` stays the first `##` section. It says, in short sentences:

- the date 2026-12-22 and milestone M11 (the scenario tier goes, owner decision 12-09);
- the rule: a row whose only named `unlit` test lives under `tests/scenario/` is `left`, its note says that the replay
  that proved it left with the scenario tier and that the recording stays in `tests/recordings`, and it keeps its
  deviation links and names its former verdict;
- a row that also names a test outside `tests/scenario/` would keep its verdict and drop the scenario name (no row of
  this file does);
- the replays still exist when this paragraph is written: the rows went `left` with the tier, not before it; card 1.4
  deletes the tier;
- the 17 rows that were `left` before keep their notes, which name
  `test_a_scenario_whose_form_is_left_still_passes_its_checks`; that test leaves with the tier as well.

Reference text (the implementer may reflow it to the file's 120-column wrap, not change what it says):

```markdown
On 2026-12-22, milestone M11 removes the scenario tier (`tests/scenario/`), as the owner decided on 12-09. From then
on, a row whose only named `unlit` test lives under `tests/scenario/` is `left`: its note says that the replay that
proved it left with the scenario tier and that the recording stays in `tests/recordings`, names the verdict the row
had, and keeps its deviation links. A row that also named a test outside `tests/scenario/` would keep its verdict and
drop the scenario name; no row of this file does. The replays still exist when this is written: the rows went `left`
with the tier, not before it, and card 1.4 deletes the tier. The 17 rows that were `left` before keep their notes;
`test_a_scenario_whose_form_is_left_still_passes_its_checks`, which they name, leaves with the tier too.
```

### 3. `docs/project/engine-test-map/README.md` counts stay true

The counting rule is at `README.md:24-28` ("`Mapped` counts the rows whose verdict is not `left`. A `left` row …
counts as `Left`."). After this card `replay.md` has 0 non-left and 70 `left` rows. Only the places that count
`replay.md`'s Mapped and Left rows change:

- **`README.md:1420`**, the `replay.md` row of "Milestone 5: the files mapped": `| — | 53 | 17 | 0 |` becomes
  `| — | 0 | 70 | 0 |`. All other cells unchanged.
- **`README.md:1430-1431`**: "`Mapped` is its 3 `replayed` and 50 `deviation` rows, `Left` its 17 `left` rows. The
  `left` rows give their reasons in [replay.md](replay.md#findings):" becomes text that says: `Mapped` is 0 and `Left`
  all 70 rows; the 53 rows that were `replayed` (3) or `deviation` (50) became `left` on 2026-12-22 with the scenario
  tier (milestone M11, [replay.md](replay.md)'s opening paragraph); the 17 rows left before give their reasons in
  [replay.md](replay.md#findings): — followed by the existing bullet list (`README.md:1432-1449`), unchanged.
- **`README.md:1715-1716`** (Phase 03 done-when, item 1, a check made at commit `efe33c2`): "[replay.md](replay.md)
  has 3 `replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not." becomes past tense at that
  commit ("had, at that commit, 3 … and 17 …") plus one clause: since milestone M11 (2026-12-22) all 70 rows are
  `left`. Nothing else in the item changes.
- `README.md:1720` and `README.md:1738-1739` ("The maintainer accepted the 17 `left` rows", "The 17 `left` replay rows
  … are not open") stay: they speak of the 17 rows of Findings 1 to 6, which are still there and still accepted.

### 4. The gates stay green

- `uv run pytest -q tests/architecture` passes, in particular:
  - `test_map_rows_name_real_tests.py::test_every_map_row_names_a_test_that_exists`: it skips rows whose verdict
    lowercased is `left` (`tests/architecture/test_map_rows_name_real_tests.py:100-101`), so all 70 rows of
    `replay.md` are skipped, and today it passes because the scenario tests still exist.
  - `test_findings_name_their_closing.py`: it reads only `## Findings` / `## Milestone N: findings` sections
    (`tests/architecture/test_findings_name_their_closing.py:11`). The new paragraph sits before `## Findings`, so it
    is not read as an entry. `replay.md`'s one Findings entry (`replay.md:17-28`) already ends "None, by design
    (accepted by the maintainer on 2026-12-07)." and names no scenario test as its closing, so it needs no repair.
- `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` stay green (no file they read changes
  except the two docs above).

## Error paths and the scenario-tier check (card step 4)

The card's step 4 runs `uv run pytest -q tests/scenario/test_test_map.py` and says: "it may pin map text; if it fails
on a change this card made, say which row and stop: the file is frozen."

- **`tests/scenario/test_test_map.py` does not read `replay.md`.** It reads `tests/scenario/TEST_MAP.md` through
  `map_checks.py`. It must pass before and after the card; the implementer runs it and records the result. If it
  fails, the implementer names the row and stops, as the card says.
- **A different frozen scenario test does pin `replay.md` and will fail.**
  `tests/scenario/test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario` (`test_replay_runs.py:392-401`)
  reads `replay.md`'s `## Scenarios` table (`REPLAY_MAP`, line 73; `_map_rows`, line 112) and asserts:
  - line 398: the scenarios of the non-left rows equal `REPLAYED` (the 53 replayed scenarios); after this card there
    are none, so the assertion fails;
  - line 399: every `left` row's note matches `LEFT_NOTE = card 03\.5\.9\.[2-7], ` (line 79); the 53 new notes do not;
  - line 400: at least one linked anchor sits in a `deviation` row; after this card no row is `deviation`.

  The first row whose change breaks it is `one_card_run` (`replay.md:71`, former `deviation`); every one of the 53
  changed rows breaks lines 398-399. This failure is inherent in the card's deliverable: no rewording of a `left`
  row satisfies line 398, and the card forbids inventing a verdict. It is not a regression of the gates:
  - the test is under `tests/scenario/`, which `uv run pytest -q -n 4` does not collect (`CLAUDE.md:13-16`);
  - the `scenario` CI job runs only on pull requests into `main` and on a manual dispatch
    (`.github/workflows/ci.yml:41-42`); M11 runs with `--base-branch dev` (milestone P5), and card 1.4 deletes the
    test before the milestone reaches `main`;
  - the test is not edited, skipped or marked: `tests/scenario/` is frozen (`CLAUDE.md:34`) and no test is loosened
    (`CLAUDE.md:38`).

  The implementer runs `uv run pytest -q tests/scenario/test_replay_runs.py -k one_row_per_scenario` after the change,
  confirms it fails on exactly these assertions (first failure: line 398), and reports the failure, its first row
  (`one_card_run`) and the reason above in the commit message body and in the card's result. If it fails for any other
  reason (row order, a verdict outside `VERDICTS`, row count), that is a defect of this card's edit and must be fixed.
- **Wrong row count or order.** The table must still hold 70 rows in `recorder.SCENARIOS` order; the edit only changes
  cells. A deleted, added or moved row is a defect.
- **A lost link.** The number of `](../engine-deviations.md#` occurrences in `replay.md` is the same before and after.

## Tests that prove it

No new tests (docs card). The existing checks, each with its tier:

| Check | Tier | Why this tier |
|---|---|---|
| `uv run pytest -q tests/architecture` (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py`) | architecture, in the gates | the meta-tests that hold the map honest; they run on every card |
| `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` | the three gates | every card leaves them green (`CLAUDE.md:9-20`) |
| `uv run pytest -q tests/scenario/test_test_map.py` | scenario, outside the gates | card step 4; must pass, it does not read `replay.md` |
| `uv run pytest -q tests/scenario/test_replay_runs.py -k one_row_per_scenario` | scenario, outside the gates | expected to fail on lines 398-400 as described above; run to confirm the failure is exactly that one |
| shell counts on `replay.md` (below) | manual check in the plan | proves the cell-level contract of section 1 |

Shell counts after the edit (the plan's verification step):

- `grep -c 'tests/scenario/test_replay_runs.py::' docs/project/engine-test-map/replay.md` → `0`
- `grep -c '^| `[a-z_0-9]*` | left |' docs/project/engine-test-map/replay.md` → `70`
- `grep -c '| deviation |\|| replayed |' docs/project/engine-test-map/replay.md` → `0`
- `grep -c 'the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`' docs/project/engine-test-map/replay.md`
  → `53` (the top paragraph words the rule differently, so only the 53 rows match)
- `grep -o '](../engine-deviations.md#[^)]*)' docs/project/engine-test-map/replay.md | wc -l` → the same number as
  before the edit.

## Out of scope

- **Card 1.3**: the rows of the other maps that name scenario tests (e.g. `tests/scenario/test_bootstrap_*.py` at
  `README.md:842,1068,1235,1258` and in per-map files).
- **Card 1.4**: deleting `tests/scenario/`, its CI job and its settings, and moving the stand-in agent; that deletion
  is what makes `test_the_replay_map_has_one_row_per_scenario` go away.
- **Card 1.5**: the docs that say so, including `replay.md:3-12` (the opening paragraph still names
  `tests/scenario/recordings/`, `replay_subject.py`, `replay_expected.py` and `uv run pytest tests/scenario`), the
  17 old `left` notes, and README Findings whose closing names a replay row (e.g. `README.md:764`
  "the replay row `resume_killed_milestone` (deviation)"). This card adds the M11 paragraph but does not rewrite the
  opening paragraph.
- `docs/project/engine-deviations.md`: unchanged; no anchor is removed or renamed.
- Any file under `tests/`, `unlit/` or `.github/`.
