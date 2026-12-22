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

---

# 1.2 The rows of replay.md that name scenario tests become left Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The 53 rows of `docs/project/engine-test-map/replay.md` that name the scenario replay test become `left`,
with a note that records the former verdict and keeps every deviation link, one paragraph at the top states the rule,
and the `replay.md` counts in `docs/project/engine-test-map/README.md` say 0 mapped and 70 left.

**Architecture:** Docs only. One `uv run python -` heredoc rewrites the 53 table rows mechanically. It checks every row
it touches and stops without writing if a row does not have the expected shape. One Edit inserts the paragraph. Three
Edits change the README counts. No file under `tests/`, `unlit/` or `.github/` changes.

**Tech Stack:** Markdown, Python 3 (stdlib only, through `uv run python`), `grep`, pytest (only to run checks).

**Spec:** `docs/superpowers/specs/1-2-docs-the-rows-of-997c71a1.md` (the text above this plan).

## Global Constraints

- `tests/scenario/` is frozen: never edit, skip or mark a file under it (`CLAUDE.md:34`).
- Never loosen the profile, a guard, a gate or an existing test (`CLAUDE.md:38`).
- No verdict other than `replayed`, `deviation`, `left` ("Do not invent a new verdict", card).
- The `## Scenarios` table keeps its 70 rows in the same order. Only the verdict, `unlit` test and note cells of the 53
  non-left rows change.
- Every `](../engine-deviations.md#…)` link is kept byte for byte. `replay.md` holds 162 of them before the edit (159 in
  `## Scenarios`) and must hold 162 after.
- Note prefix, exact: ``the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was ``
- New `left` rows use an empty test cell with one space: `| left |  |`.
- Prose in `replay.md` and `README.md` wraps at 120 columns (tables are exempt).
- The three gates stay green: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Temporary files only through `tempfile`/`tmp_path`. This plan writes none: the script runs from a heredoc.
- Never use `pkill`/`killall`. Stop a stuck command with `timeout`.

### A clarification of the spec, decided here

Spec section 1 says the note of a former `deviation` row ends "it was `deviation`, with <the row's existing links,
unchanged, in their order>". 12 of the 50 `deviation` notes hold more than links: after the links they have
`; replay seam: …` or `; \`unlit\` fix: …` clauses (for example `story_detached_pause_resume`, `detached_board_pause_resume`,
`feed_refusals`). Dropping that text would lose what the map recorded, and the spec's aim is that "what the map proved
is not lost". So the script puts the **whole former note, unchanged**, after `it was \`deviation\`, with `. For the 38
notes that hold only links this is exactly what the spec says. For the 12 others, the links stay unchanged and in
their order, and the trailing clauses stay too. None of the spec's shell counts changes because of this.

## Review Focus

1. **A deviation note with text after its links** (the 12 rows above): the reader expects the `unlit` fix and replay
   seam clauses to survive. Task 1 Step 6 checks this with a grep for `; \`unlit\` fix` and `; replay seam` counts
   before and after.
2. **A row whose test cell names a different scenario from its scenario cell** (a copy-paste slip in the map): the
   rewrite would hide it. The script asserts that the bracketed id equals the scenario name for each row it rewrites.
3. **A note cell that holds a `|`**: it would break the table and `_map_rows` (`zip(..., strict=True)` in
   `tests/scenario/test_replay_runs.py:115`). The new notes add no `|`. Task 1 Step 6 checks that each table row
   still has exactly 5 pipes.
4. **The new paragraph read as a Findings entry**: `test_findings_name_their_closing.py` reads only `## Findings`
   sections. The paragraph goes before `## Findings` and has no heading. Task 1 Step 8 runs that test.
5. **README numbers that disagree with the map**: the reader expects `README.md`'s `replay.md` row to agree with the
   file. Task 2 Step 1 greps the old numbers (RED), and Step 5 greps the new ones and counts the rows of `replay.md`
   again.

---

### Task 1: replay.md — the 53 rows become `left`, and one paragraph states the rule

**Files:**
- Modify: `docs/project/engine-test-map/replay.md:12-14` (insert one paragraph between the opening paragraph and
  `## Findings`)
- Modify: `docs/project/engine-test-map/replay.md:71-140` (the 53 non-left rows of `## Scenarios`)
- Test (run only, never edited): `tests/architecture/test_map_rows_name_real_tests.py`,
  `tests/architecture/test_findings_name_their_closing.py`, `tests/scenario/test_test_map.py`,
  `tests/scenario/test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario`

**Interfaces:**
- Consumes: commit `c24dd3fb` (card 1.1): the recordings are in `tests/recordings`, so the note can say so.
- Produces: `replay.md` with 0 non-left rows and 70 `left` rows, and the opening paragraph of M11 that Task 2's README
  text links to as "[replay.md](replay.md)'s opening paragraph".

- [ ] **Step 1: Record the baseline (the RED check)**

Run from the worktree root:

```bash
f=docs/project/engine-test-map/replay.md
grep -c 'tests/scenario/test_replay_runs.py::' $f
grep -c '^| `[a-z_0-9]*` | left |' $f
grep -c '| deviation |\|| replayed |' $f
grep -c 'the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`' $f
grep -o '](../engine-deviations.md#[^)]*)' $f | wc -l
grep -c '; `unlit` fix' $f
grep -c '; replay seam' $f
grep -c '^| ' $f
```

Expected, in order: `53`, `17`, `53`, `0`, `162`, then two numbers (write them down as FIX_BEFORE and SEAM_BEFORE),
then the number of table lines (write it down as ROWS_BEFORE; it includes the header and separator rows). The first
four are the RED state: the targets of Step 6 are `0`, `70`, `0`, `53`.

- [ ] **Step 2: Confirm the second branch of the card has no case (card step 1)**

Run:

```bash
grep -E '\| (deviation|replayed) \|' docs/project/engine-test-map/replay.md \
  | grep -v '| `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording\[[a-z_0-9]*\]` |'
```

Expected: no output (exit code 1). Every non-left row names exactly the one scenario test and nothing else, so only
the first branch applies. If anything is printed, stop: that row names another test and must keep its verdict; this
plan does not cover it.

- [ ] **Step 3: Run the scenario map check before the change (card step 4, baseline)**

Run: `timeout 600 uv run pytest -q tests/scenario/test_test_map.py`
Expected: PASS. It reads `tests/scenario/TEST_MAP.md`, not `replay.md`. Write down the summary line.

Also run: `timeout 600 uv run pytest -q tests/scenario/test_replay_runs.py -k one_row_per_scenario`
Expected: PASS (`1 passed`, rest deselected). This is the baseline for Step 9.

- [ ] **Step 4: Rewrite the 53 rows**

Run from the worktree root (the script writes the file only after every check passes):

```bash
uv run python - <<'EOF'
import re
from pathlib import Path

path = Path("docs/project/engine-test-map/replay.md")
text = path.read_text(encoding="utf-8")
head, marker, rest = text.partition("\n## Scenarios\n")
assert marker, "no ## Scenarios section"
assert "\n## " not in rest, "## Scenarios is expected to be the last section"

prefix = (
    "the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); "
    "the recording stays in `tests/recordings`; it was "
)
row = re.compile(
    r"^\| (`(?P<name>[a-z_0-9]+)`) \| (?P<verdict>deviation|replayed) \| "
    r"`tests/scenario/test_replay_runs\.py::test_the_replay_matches_its_recording\[(?P<id>[a-z_0-9]+)\]` \|"
    r"(?P<note>.*)\|$"
)

lines = rest.split("\n")
changed = {"deviation": 0, "replayed": 0}
for index, line in enumerate(lines):
    if not line.startswith("| `"):
        continue
    found = row.match(line)
    if found is None:
        assert "| left |" in line, f"unexpected row shape: {line[:120]}"
        continue
    assert found["id"] == found["name"], f"test id {found['id']} differs from scenario {found['name']}"
    note = found["note"].strip()
    assert "|" not in note, f"pipe in note of {found['name']}"
    if found["verdict"] == "replayed":
        assert note == "", f"replayed row {found['name']} has a note: {note}"
        new_note = prefix + "`replayed`"
    else:
        assert "](../engine-deviations.md#" in note, f"deviation row {found['name']} has no link"
        new_note = prefix + "`deviation`, with " + note
    lines[index] = f"| `{found['name']}` | left |  | {new_note} |"
    changed[found["verdict"]] += 1

assert changed == {"deviation": 50, "replayed": 3}, changed
new_text = head + marker + "\n".join(lines)
assert new_text.count("](../engine-deviations.md#") == text.count("](../engine-deviations.md#")
assert "tests/scenario/test_replay_runs.py::" not in new_text
path.write_text(new_text, encoding="utf-8")
print(changed)
EOF
```

Expected output: `{'deviation': 50, 'replayed': 3}`. If an assertion fails, the file is not written. Read the message,
look at that row, and fix the cause; do not weaken an assertion.

- [ ] **Step 5: Insert the M11 paragraph**

Use the Edit tool on `docs/project/engine-test-map/replay.md`. old_string (the last line of the opening paragraph, the
blank line, and the heading):

```markdown
`board_down_comments`, which cannot be driven, so neither its form nor its checks run (Findings 5).

## Findings
```

new_string:

```markdown
`board_down_comments`, which cannot be driven, so neither its form nor its checks run (Findings 5).

On 2026-12-22, milestone M11 removes the scenario tier (`tests/scenario/`), as the owner decided on 12-09. From then
on, a row whose only named `unlit` test lives under `tests/scenario/` is `left`: its note says that the replay that
proved it left with the scenario tier and that the recording stays in `tests/recordings`, names the verdict the row
had, and keeps its deviation links. A row that also named a test outside `tests/scenario/` would keep its verdict and
drop the scenario name; no row of this file does. The replays still exist when this is written: the rows went `left`
with the tier, not before it, and card 1.4 deletes the tier. The 17 rows that were `left` before keep their notes;
`test_a_scenario_whose_form_is_left_still_passes_its_checks`, which they name, leaves with the tier too.

## Findings
```

Every line of the paragraph is at most 120 columns. `## Findings` stays the first `##` heading.

- [ ] **Step 6: Run the counts again (the GREEN check)**

```bash
f=docs/project/engine-test-map/replay.md
grep -c 'tests/scenario/test_replay_runs.py::' $f
grep -c '^| `[a-z_0-9]*` | left |' $f
grep -c '| deviation |\|| replayed |' $f
grep -c 'the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`' $f
grep -o '](../engine-deviations.md#[^)]*)' $f | wc -l
grep -c '; `unlit` fix' $f
grep -c '; replay seam' $f
grep -c '^| ' $f
awk -F'|' '/^\| `/ && NF != 6 {print NR": "NF-1" pipes"}' $f
grep -n '^## ' $f
awk 'NR>=13 && NR<=21 && length>120 {print NR": "length}' $f
```

Expected, in order:
- `0` (the first `grep -c` prints `0` and exits 1; that is the pass)
- `70`
- `0`
- `53`
- `162`
- FIX_BEFORE (the same number as Step 1)
- SEAM_BEFORE (the same number as Step 1)
- ROWS_BEFORE (the same number as Step 1)
- no output from the pipe-count `awk` (every row has exactly 5 pipes)
- `## Findings` first, then `## Scenarios`, the same two headings as before
- no output from the line-length `awk` (the paragraph wraps at 120)

Then check the order of rows and the cells of two sample rows:

```bash
diff <(git show HEAD:docs/project/engine-test-map/replay.md | grep -o '^| `[a-z_0-9]*`') \
     <(grep -o '^| `[a-z_0-9]*`' docs/project/engine-test-map/replay.md)
grep -F '| `story_blocked_refused` |' docs/project/engine-test-map/replay.md
grep -F '| `one_card_run` |' docs/project/engine-test-map/replay.md
```

Expected: the `diff` prints nothing (the 70 scenario names are in the same order as at `HEAD`). The two sample rows
read exactly:

```markdown
| `story_blocked_refused` | left |  | the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `replayed` |
| `one_card_run` | left |  | the replay that proved it left with the scenario tier (milestone M11, owner decision 12-09); the recording stays in `tests/recordings`; it was `deviation`, with [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
```

- [ ] **Step 7: Confirm the 17 old `left` rows did not change**

Run: `git diff -U0 docs/project/engine-test-map/replay.md | grep -c '^-| `'`
Expected: `53`. Only the 53 former non-left rows were removed and replaced. No old `left` row is in the diff.

- [ ] **Step 8: Run the architecture meta-tests**

Run: `timeout 600 uv run pytest -q tests/architecture`
Expected: PASS, including `test_map_rows_name_real_tests.py::test_every_map_row_names_a_test_that_exists` (all 70 rows
of `replay.md` are now skipped as `left`) and `test_findings_name_their_closing.py` (the new paragraph is before
`## Findings`, so it is not read as an entry).

- [ ] **Step 9: Run the scenario checks of card step 4 and confirm the expected failure**

Run: `timeout 600 uv run pytest -q tests/scenario/test_test_map.py`
Expected: PASS, the same summary as Step 3. If it fails, name the row it reports and stop: the file is frozen.

Run: `timeout 600 uv run pytest -q tests/scenario/test_replay_runs.py -k one_row_per_scenario`
Expected: FAIL, `1 failed`, on the assertion at `tests/scenario/test_replay_runs.py:398`:

```
assert tuple(row["scenario"].strip("`") for row in rows if row["verdict"] != "left") == REPLAYED
```

with the left side `()`. Its first missing scenario is `one_card_run`. Lines 396 (row order) and 397 (verdicts in
`VERDICTS`) must pass; the traceback shows line 398 as the failing line. This failure is the card's deliverable, not a
regression: no `left` row can satisfy line 398, line 399 needs `card 03.5.9.N, ` at the start of each `left` note, and
line 400 needs a `deviation` row. The test is under `tests/scenario/`, which `uv run pytest -q -n 4` does not collect,
its CI job runs only on pull requests into `main` and on a manual dispatch (`.github/workflows/ci.yml:41-42`), and card
1.4 deletes it. Do not edit, skip or mark it.

If the traceback points at line 396 or 397 instead, the edit changed the row order, the row count or a verdict
spelling: that is a defect of Step 4 or 5. Fix it with `git checkout docs/project/engine-test-map/replay.md` and redo
Steps 4 and 5.

- [ ] **Step 10: Commit**

```bash
git add docs/project/engine-test-map/replay.md
git status --short
git commit -m "docs: the rows of replay.md that name scenario tests become left

The 53 rows of docs/project/engine-test-map/replay.md that named
tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording
(3 replayed, 50 deviation) are left. Each note says the replay that proved
it left with the scenario tier and the recording stays in tests/recordings,
names the former verdict, and keeps the row's former note, its deviation
links unchanged. One paragraph at the top states the rule.

Expected failure outside the gates: the frozen scenario test
tests/scenario/test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario
fails at line 398 (no row is left that is not left, so the tuple is () and
not REPLAYED); its first row is one_card_run. No left row can satisfy it and
no verdict may be invented. The test is not collected by the gates, its CI
job runs only on pull requests into main, and card 1.4 deletes it.
tests/scenario/test_test_map.py passes; it does not read replay.md.

Plan-Hash: <hash>"
```

`git status --short` before the commit must show only ` M docs/project/engine-test-map/replay.md` staged (the
untracked spec and plan files are committed by the workflow, not here). Use the `Plan-Hash` value the workflow gives
you in place of `<hash>`.

---

### Task 2: README.md — the `replay.md` counts say 0 mapped and 70 left, and the gates stay green

**Files:**
- Modify: `docs/project/engine-test-map/README.md:1420` (the `replay.md` row of "Milestone 5: the files mapped")
- Modify: `docs/project/engine-test-map/README.md:1430-1431` (the paragraph under the table)
- Modify: `docs/project/engine-test-map/README.md:1715-1716` (Phase 03 done-when, item 1)
- Unchanged on purpose: `README.md:1432-1449` (the bullet list of the 17 old `left` rows), `README.md:1720` and
  `README.md:1738-1739` (they speak of the 17 accepted rows of Findings 1 to 6, which are still there).

**Interfaces:**
- Consumes: Task 1's `replay.md`: 0 non-left rows, 70 `left`, the M11 paragraph above `## Findings`.
- Produces: nothing later tasks use. Card 1.3 changes other rows of this README; it does not touch these three places.

- [ ] **Step 1: The RED check: the README still gives the old numbers**

Run:

```bash
r=docs/project/engine-test-map/README.md
grep -n '`4b324ec4`, `4bde458b` | — | 53 | 17 | 0 |' $r
grep -n 'Mapped` is its 3 `replayed` and 50 `deviation`' $r
grep -n 'has 3$' $r
grep -n '`replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not.' $r
```

Expected: matches on lines 1420, 1430, 1715 and 1716. If a line number differs, use the number grep prints in the
Edits below (old_string is matched by text, not by number).

- [ ] **Step 2: Change the table row (line 1420)**

Edit `docs/project/engine-test-map/README.md`. old_string:

```markdown
| [replay.md](replay.md) | — (the 70 scenario recordings of milestone 0) | `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4`, `4bde458b` | — | 53 | 17 | 0 |
```

new_string:

```markdown
| [replay.md](replay.md) | — (the 70 scenario recordings of milestone 0) | `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4`, `4bde458b` | — | 0 | 70 | 0 |
```

- [ ] **Step 3: Change the paragraph under the table (lines 1430-1431)**

Edit `docs/project/engine-test-map/README.md`. old_string:

```markdown
The `replay.md` row counts scenarios, not tests, and is not summed: `Mapped` is its 3 `replayed` and 50 `deviation`
rows, `Left` its 17 `left` rows. The `left` rows give their reasons in [replay.md](replay.md#findings):
```

new_string:

```markdown
The `replay.md` row counts scenarios, not tests, and is not summed: `Mapped` is 0 and `Left` all 70 rows. The 53 rows
that were `replayed` (3) or `deviation` (50) became `left` on 2026-12-22 with the scenario tier (milestone M11,
[replay.md](replay.md)'s opening paragraph). The 17 rows left before give their reasons in
[replay.md](replay.md#findings):
```

The bullet list that follows (`- \`contract_resume\`, …` to `- \`board_down_comments\` …`) is not changed.

- [ ] **Step 4: Change Phase 03 done-when, item 1 (lines 1714-1716)**

Edit `docs/project/engine-test-map/README.md`. old_string:

```markdown
   "after the masks and the recorded deviations": of the 70 scenario recordings, [replay.md](replay.md) has 3
   `replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not. The `left` groups and their
```

new_string:

```markdown
   "after the masks and the recorded deviations": of the 70 scenario recordings, [replay.md](replay.md) had, at that
   commit, 3 `replayed` and 50 `deviation` rows, which match, and 17 `left` rows, which do not; since milestone M11
   (2026-12-22) all 70 rows are `left`. The `left` groups and their
```

Nothing else in item 1 changes. (The last line is shorter than the wrap width; leave it so, so that the rest of the
item is not reflowed.)

- [ ] **Step 5: The GREEN check**

```bash
r=docs/project/engine-test-map/README.md
f=docs/project/engine-test-map/replay.md
grep -c '`4b324ec4`, `4bde458b` | — | 0 | 70 | 0 |' $r
grep -c 'Mapped` is 0 and `Left` all 70 rows' $r
grep -c 'since milestone M11' $r
grep -c '`replayed` and 50 `deviation` rows, which match' $r
grep -c 'The maintainer accepted the 17 `left` rows on 2026-12-07.' $r
grep -c 'The 17 `left` replay rows' $r
grep -c '^| `[a-z_0-9]*` | left |' $f
grep -cE '^\| `[a-z_0-9]+` \| (deviation|replayed) \|' $f
awk 'NR>=1428 && NR<=1434 && length>120 {print NR": "length}' $r
awk 'NR>=1712 && NR<=1719 && length>120 {print NR": "length}' $r
git diff --stat
```

Expected, in order: `1`, `1`, `1`, `1` (the item now reads "3 `replayed` and 50 `deviation` rows, which match" after
"had, at that commit,"), `1`, `1`, `70` (the map's `Left`), `0` (the map's `Mapped`), no output, no output, and
`git diff --stat` shows only `docs/project/engine-test-map/README.md` (Task 1 is already committed).

- [ ] **Step 6: Run the three gates**

Run each, one after the other:

```bash
timeout 1800 uv run pytest -q -n 4
uv run ruff check
uv run xarch check --strict
```

Expected: all three pass. `pytest` prints `passed` with no failures (it does not collect `tests/scenario/`). `ruff`
prints `All checks passed!`. `xarch check --strict` exits 0. If one fails, read its message: this card changes only two
Markdown files, so a failure that names another file was there before; report it with its output instead of changing
code.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/README.md
git status --short
git commit -m "docs: the test map README counts replay.md as 0 mapped and 70 left

The replay.md row of Milestone 5: the files mapped gives 0 mapped and 70
left, the paragraph under the table says the 53 replayed and deviation rows
became left with the scenario tier on 2026-12-22, and Phase 03 done-when
item 1 keeps its counts as of its commit and adds that all 70 rows are left
since milestone M11.

Plan-Hash: <hash>"
```

`git status --short` before the commit must show only `docs/project/engine-test-map/README.md` staged. Use the
`Plan-Hash` value the workflow gives you in place of `<hash>`.

---

## Self-review against the spec

- Spec §1 (53 rows become `left`, cells, note text, links kept, 17 old rows unchanged, order and count kept): Task 1
  Steps 4, 6, 7. The note text for former `deviation` rows keeps the whole former note; see "A clarification of the
  spec, decided here".
- Spec §1, second branch has no case: Task 1 Step 2.
- Spec §2 (one paragraph after the opening paragraph, before `## Findings`, no heading, the reference text): Task 1
  Step 5, checked in Step 6 (headings, line lengths) and Step 8 (Findings meta-test).
- Spec §3 (README line 1420, lines 1430-1431, lines 1715-1716; lines 1720 and 1738-1739 stay): Task 2 Steps 2-5.
- Spec §4 (gates green, architecture meta-tests): Task 1 Step 8, Task 2 Step 6.
- Spec "Error paths" (test_test_map passes; test_the_replay_map_has_one_row_per_scenario fails at line 398 first,
  first row `one_card_run`, reported in the commit body; any other failure is a defect; row count and order; link
  count): Task 1 Steps 3, 6, 9, 10.
- Spec "Shell counts after the edit": all five are in Task 1 Step 6 with the spec's expected values.
- Out of scope (card 1.3, 1.4, 1.5, `engine-deviations.md`, `tests/`, `unlit/`, `.github/`): no step touches them.
<!-- task-pipeline: validated -->
