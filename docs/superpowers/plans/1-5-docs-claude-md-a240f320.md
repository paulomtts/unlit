# 1.5 docs: CLAUDE.md, testing.md, the audit and the roadmap say the scenario tier is gone — design spec

Card `a240f320`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `497f96f1` (1.4, the tier, its CI job
and its settings deleted and the stand-in moved; commits `074c27e8`, `c5930d8b`, `6efda24f`). Docs card: no code, no
new tests.

## Parent constraints

M11 has no separate design document. The milestone card's description is the parent spec, as in
`docs/superpowers/specs/1-4-tests-delete-tests-497f96f1.md:9-12` and
`docs/superpowers/specs/1-3-docs-the-other-test-4daf52a6.md:9-12`. It is cited by paragraph: P1 "Goal", P2 "Why this is
more than a deletion", P3 "Order", P4 "Decisions", P5 "Run order". Repository rules are cited by line of `CLAUDE.md`
as it stands before this card.

- `tests/scenario/` is deleted, as the owner decided on 12-09; the recordings stay as data because real tests still
  read them, and the stand-in agent stays because acceptance tests still start it (milestone P1).
- "1.5 the docs say so": this card is the last of the chain, after 1.4 deleted the tier (milestone P3; story
  description). Each card leaves all three gates green (`CLAUDE.md:9-20`).
- The recordings were moved, not edited (milestone P4). The docs now say the rule of `CLAUDE.md:34` ("its recordings
  stay as `am` made them. Never edit them") about `tests/recordings/`; the rule itself is kept, not loosened
  (`CLAUDE.md:38`).
- The parity axis is not deleted: the owner decides that (card). This card only says what of it stays and what is
  gone.
- `tests/scenario/TEST_MAP.md` and `tests/scenario/NOT_RECORDED.md` were deleted with the folder by 1.4
  (`docs/superpowers/specs/1-4-tests-delete-tests-497f96f1.md:34-38`, "every tracked file"). They now live only in git
  history.
- The engine test map was handled by 1.2 and 1.3; `docs/superpowers/` is history (card).
- Roadmap: edit only the JSON block (`docs/roadmap.html:3-9`, the AGENTS comment); never renumber an id; text fields
  accept backticks and nothing else. Do not republish the page (card).
- A card changes at most about 300 lines (`CLAUDE.md:24-27`). Expected here: about 60 lines changed.
- STEP LIMIT RULE (card): no step runs the whole suite or a whole test folder other than `tests/architecture`. The
  run's own verify step runs the full gate.

## Facts the docs must state

Every rewritten sentence states these, and only these, about the tier (checked on this branch):

- The scenario tier, `tests/scenario/`, replayed the recordings of the pinned `am` engine. Milestone M11 deleted it,
  with its CI job `scenario` and its pytest and `xarch` settings, on 2026-12-22.
- The `am` recordings stay as data in `tests/recordings/` (71 entries: the run recordings and `seams/`, which holds
  `launcher.json` and `steps.json`). They stay as `am` made them and are never edited. They are read by the runstore
  tests (`tests/modules/runstore/recordings.py`, `tests/modules/runstore/adapters/test_recording_loads.py`), the seam
  tests (`tests/modules/harness/launcher_recording.py`, `tests/modules/workflow/steps_recording.py`,
  `tests/modules/workflow/verify_recording.py`) and the git tests
  (`tests/git/modules/workflow/adapters/test_git_cli_replay.py`). A doc names "the runstore, seam and git tests"; it
  need not list the files.
- The stand-in agent, `fake_claude.py`, and its tests live in `tests/acceptance/`.
- `uv run pytest -q -n 4` does not collect `tests/soak/` (`pyproject.toml`, `norecursedirs = ["soak"]`). There is no
  scenario CI job.
- The wall-clock guard (`tests/architecture/test_no_wall_clock.py`) scans every test file; it has no exemption.
- The guard named `scenario-coverage` (in `uv run xarch check --strict`) is about `Result` variants and table rows, not
  the tier. It keeps its name and every mention of it stays.

## What must be true after this card

1. **`CLAUDE.md`.**
   - Gates (lines 17-19): the bullet reads that `uv run pytest -q -n 4` runs the suite on four `pytest-xdist` workers
     and does not collect `tests/soak/`. The sentence about the `scenario` CI job is gone.
   - Rules (line 34): the bullet reads, in substance: the `am` recordings in `tests/recordings/` stay as `am` made them;
     never edit them. They are data read by the runstore, seam and git tests; the scenario tier that replayed them was
     deleted by milestone M11, and the stand-in agent lives in `tests/acceptance/`.
   - The audit (lines 45-46): after the list of axes, one sentence: the parity axis keeps the engine test map and the
     deviations list; the replay of the recordings (the scenario tier) was deleted by milestone M11.
   - Line 53: "no test asserts on the wall clock; only `wait_until` in `tests/modules/runstore/wait.py` waits on a
     deadline." (the "outside `tests/scenario/`" exemption is gone).
   - Line 57: "A fixed finding becomes a new test, so it stays closed." ("or scenario" is gone).
   - Nothing else in the file changes.

2. **`docs/project/testing.md`.**
   - Index line 15 and heading line 96 become `3.6 scenario (deleted)`; no other section is renumbered (other docs cite
     section numbers, e.g. `docs/project/board-contract.md:7` cites roadmap 3.7, and a renumbering would silently
     move them).
   - Section 3.6's litmus block is replaced by a short paragraph (not a TIP block) stating the facts above: what the
     tier was, that M11 deleted it on 2026-12-22, where the recordings are and who reads them, and that the stand-in
     lives in `tests/acceptance/` beside the acceptance tests that start it.
   - The tier table (line 42), the files table (line 188) and the data table (line 273) lose their `scenario` row.
   - Running (lines 57-58): the first bullet ends "it does not collect `tests/soak/`"; the scenario bullet is gone.
   - Section 3.4 litmus (line 89): the sentence "If an agent runs as well, it is a scenario test." is removed; section
     3.7 litmus (line 104): "it is a git, scenario or acceptance test" becomes "it is a git or acceptance test". Both
     mirror the profile edits of 1.4 (`architecture/unlit/unlit.yaml`; 1.4 spec item 7).
   - Line 194 ("the list of scenarios") and line 382 (`scenario-coverage`) use the word in its other senses and are
     not touched.

3. **`docs/project/parity-run.md`.** Row 4 of the criteria table (line 27) stays as the record of 12-07. One line is
   added right after the table: the scenario tier of criterion 4 was deleted by milestone M11 on 2026-12-22; the result
   above stands as the record of the run.

4. **`docs/project/artifacts/guards/no-wall-clock.md`.** Line 7 reads "An `assert` in `tests/` that reads the wall
   clock ..." (the parenthesis "(not `tests/scenario/`)" is gone). Nothing else changes.

5. **`docs/project/engine-deviations.md`.** Every section is history (each is dated by its **Commit.**) and is not
   edited, including its **Milestone 5.** bullet and its `tests/scenario/` paths. Only the intro (lines 3-6) changes:
   - "The recordings of milestone 0 stay as `am` made them; milestone 5's replay of them must expect each difference
     below." is now false. It becomes: the recordings of milestone 0 stay as `am` made them, in `tests/recordings/`;
     milestone 5's replay of them expected each difference below.
   - One added sentence: that replay, the scenario tier, left with milestone M11 on 2026-12-22, so each section's
     **Milestone 5.** bullet and `tests/scenario/` paths are history, and a section written from now on has the first
     four bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**).
   - The sentence "A deviation that changes a recorded value also changes the `unlit` test that pinned the old value
     ..." stays.

6. **`.claude/skills/audit/dimensions/parity/CHECKLIST.md`.** The axis, its three checks, their ids and their
   `applies-to` stay.
   - Frontmatter `standards` (line 5) drops the two deleted files: `[docs/project/engine-test-map/README.md,
     docs/project/engine-deviations.md]`. The frontmatter stays valid YAML.
   - Line 24: the recordings live in `tests/recordings/` and are never edited (the rest of the sentence stays). Then a
     short paragraph: what stays (the engine test map, the deviations list, the docs and the roadmap); what is gone
     (the replay of the recordings, the scenario tier, deleted by milestone M11); and that `TEST_MAP.md` and
     `NOT_RECORDED.md` are read from git history:
     `git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/TEST_MAP.md)~1:tests/scenario/TEST_MAP.md"`
     (the same with `NOT_RECORDED.md`). The command names no commit hash, so it survives a squash merge.
   - PA1 (d) (line 49) and Look for (line 53): they name the two files as "the deleted `tests/scenario/TEST_MAP.md`
     (and `NOT_RECORDED.md`), read from git history as above".
   - PA2 (lines 71-72): "Milestone 5's replay of the recordings then fails on a difference no one wrote down." becomes:
     a reader then cannot tell a deliberate difference from a regression.
   - PA2 Look for (line 80): a section written after M11 is missing one of its four bullets (**`am`.**, **`unlit`.**,
     **Differs from.**, **Commit.**); the **Milestone 5.** bullet of older sections is history and its absence in a
     new section is not a finding.
   - PA2 Confirm by (line 83): "a recording in `tests/recordings/`".
   - PA2 Severity (lines 86-87): "high when the difference shows in an output a recording holds, since the recording is
     the only record of what `am` printed; medium otherwise."
   - Line 128: "- the replay of the recordings itself: gone with the scenario tier, deleted by milestone M11."
   - Other mentions of milestone 5 that describe the past (examples, map findings) stay.

7. **`.claude/skills/audit/dimensions/parity/examples.md`.** Line 29: "what milestone 5's replay must expect" becomes
   "what milestone 5's replay had to expect (the replay left with M11)". Nothing else changes.

8. **`.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`.**
   - Line 25 becomes: the recordings in `tests/recordings/` are `am`'s and are never edited, so a finding against a
     recording is reported, not fixed; a finding against a test that reads one is fixed in the test. The scenario tier
     (`tests/scenario/`) was deleted by milestone M11.
   - Line 156: the Not-a-finding list ends "...or its own `infra/` client; `tests/soak/`." (`tests/scenario/` is gone;
     the `claude` stand-ins of `tests/acceptance/` are already listed on line 154).
   - Lines 39 and 168 name the `scenario-coverage` guard and are not touched (the card's "lines near 39, 168" is
     resolved here: they do not say the folder is frozen).

9. **`.claude/skills/audit/SKILL.md` and `.claude/workflows/audit.js`** (not named by the card, found by its grep;
   they repeat the frozen-folder rule to every audit agent, so leaving them would tell agents a falsehood):
   - `SKILL.md:105` becomes: a finding against a recording in `tests/recordings/` is reported, never fixed: the
     recordings stay as `am` made them.
   - `SKILL.md:97`: "a fixed finding becomes a test, so it stays closed" ("or a scenario" is gone).
   - `audit.js:253`: the string becomes `'- A finding against a recording in tests/recordings/ is reported, never
     fixed.\n' +`. Only the text inside the quotes changes; the line stays one string literal joined by `+`, and the
     file stays valid JavaScript (`node --check .claude/workflows/audit.js` passes if `node` is installed).

10. **`docs/roadmap.html`** (JSON block only):
    - `stopped.resume`: the first clause ("First, the scenario tier is deleted (milestone `M09 Real-code tests` is
      done, see above; it uses `xarch` 0.4.1 with a `fakes.only` list of edges): `tests/scenario/` replays `am` for
      parity, and `am` is retired.") is removed; "Second, milestone `M08 Run ergonomics`" becomes "First, milestone
      `M08 Run ergonomics`"; the rest of the field stays word for word.
    - `stopped.note`: one sentence is added before its last sentence ("Phases 08 and 09 still wait for the owner's
      work."): milestone `M11 The scenario tier goes` is done on 2026-12-22: `tests/scenario/` and its CI job are
      deleted; the `am` recordings stay as data in `tests/recordings/`, read by the runstore, seam and git tests; the
      stand-in agent lives in `tests/acceptance/`.
    - `stopped.date` and `updated` become `"2026-12-22"`; `draft` becomes `60`.
    - `stand.lead`: the clause "; the `scenario` job runs only for pull requests into `main` or when started by hand
      (pull requests 54 and 55)" is removed, so the sentence reads "CI runs once per pull request (and on pushes to
      `main`)."
    - History stays: `phases[2]` (its `done_when` and the `source` of items 0, 5 and 6), `phases[6].items[0].source`
      and `decisions[0].answer` describe the past and are not touched.
    - No other key changes; no id is renumbered; the block parses as JSON; the page is not republished.

11. **The grep is clean.** `grep -rn 'tests/scenario' CLAUDE.md docs .claude .github` prints only:
    - `docs/superpowers/**` (history);
    - `docs/project/engine-test-map/**` (cards 1.2 and 1.3);
    - the historic sections of `docs/project/engine-deviations.md` and its new intro sentence;
    - `docs/roadmap.html` history (`phases[2].items[0].source`);
    - the explaining sentences this card writes (`CLAUDE.md` rules bullet, `testing.md` 3.6, the parity checklist's
      git-history command and its PA1 mentions, the test-quality checklist line 25).

    And `grep -rn 'scenario' CLAUDE.md .claude/skills/audit .claude/workflows` prints no line that says the tier
    exists, runs, or is frozen.

12. **The gates stay green.** `uv run pytest -q tests/architecture` (the audit meta-tests read only
    `docs/project/engine-test-map/`, which this card does not edit), `uv run ruff check`, `uv run xarch check --strict`.

## Error paths

- **A rewritten sentence would need a fact not listed above** (a count, a date, a reader): check it on the branch
  first (`ls`, `git log`, `grep`); if it cannot be checked, leave the fact out rather than guess.
- **The roadmap JSON no longer parses** after an edit: the page renders blank. Check with
  `uv run python -c "import json,re; s=open('docs/roadmap.html').read(); json.loads(re.search(r'id=\"roadmap-data\">(.*?)</script>', s, re.S).group(1))"`;
  it must exit 0. Text inside a JSON string uses no unescaped `"`.
- **The parity checklist frontmatter no longer parses**: the audit workflow's Select phase reads it. Check with
  `uv run python -c "import yaml; t=open('.claude/skills/audit/dimensions/parity/CHECKLIST.md').read(); yaml.safe_load(t.split('---')[1])"`
  if PyYAML is importable; else compare the edited line's shape with line 5 before the edit.
- **An edit seems to need a code or test change** (for example a test that reads `CLAUDE.md`): none does
  (`tests/acceptance/test_composition.py:518` writes its own `CLAUDE.md` into `tmp_path`). If one turns up, stop and
  report; this card changes no code.
- **A sentence of a historic section looks false**: leave it; history is not rewritten (card). Only the intro of
  `engine-deviations.md` changes.

## Tests that prove it

| Check | Tier | Why |
| --- | --- | --- |
| `uv run pytest -q tests/architecture` | guard | The audit meta-tests (`CLAUDE.md:48-54`) and the wall-clock guard; they must stay green. They read none of the edited files, so this proves the card broke nothing. |
| `uv run ruff check` | gate | Unchanged Python; stays green. |
| `uv run xarch check --strict` | gate | Unchanged profile and code; stays green. |
| roadmap JSON parse (error paths) | check | Proves item 10 keeps the page valid. |
| parity frontmatter parse (error paths) | check | Proves item 6 keeps the audit's Select phase working. |
| `node --check .claude/workflows/audit.js` (if `node` exists) | check | Proves item 9 keeps the workflow script valid. |
| the greps of item 11 | check | Prove no doc still says the tier exists. |

No new test is added: this is a docs card (card), and no test reads these files.

## Order for the planner

One task is enough; split in two only if a reviewer would judge them apart:

1. `CLAUDE.md`, `docs/project/testing.md`, `parity-run.md`, `artifacts/guards/no-wall-clock.md`,
   `engine-deviations.md` intro, `docs/roadmap.html` (items 1-5, 10), then the JSON parse.
2. `.claude/skills/audit/` (parity checklist and examples, test-quality checklist, `SKILL.md`) and
   `.claude/workflows/audit.js` (items 6-9), then the YAML parse and `node --check`.

Then the greps of item 11 and the three checks of item 12.

## Out of scope

- `docs/superpowers/**` and `docs/project/engine-test-map/**` (history; cards 1.2 and 1.3).
- The historic sections of `docs/project/engine-deviations.md`, row 4 of `parity-run.md`, and the historic roadmap
  entries listed in item 10.
- Deleting or renaming the parity axis, or any check id: the owner decides that.
- The `scenario-coverage` guard and every mention of it.
- Any code, test, profile or CI change (card 1.4 did them).
- Republishing the roadmap artifact (owner only, on request).
- The pinned `am` checkout (read only).


---

# 1.5 docs: the scenario tier is gone — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every live doc, audit checklist and the roadmap say that the scenario tier (`tests/scenario/`) was deleted by
milestone M11, that the `am` recordings stay as data in `tests/recordings/`, and that the stand-in agent lives in
`tests/acceptance/`.

**Architecture:** Docs-only card. Two tasks: (1) the repository docs and the roadmap JSON block, (2) the audit skill's
checklists, `SKILL.md` and the audit workflow script. Each step replaces an exact old text with an exact new text. The
"failing test" of each task is a grep that still finds the stale text; the "passing test" is the same grep finding
none, plus a parse check for every machine-read file (roadmap JSON, checklist YAML frontmatter, `audit.js`).

**Tech Stack:** Markdown, an HTML page with an embedded JSON block, YAML frontmatter, one JavaScript file; checks with
`grep`, `uv run python`, `node --check`, `uv run pytest -q tests/architecture`, `uv run ruff check`,
`uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/1-5-docs-claude-md-a240f320.md` (copied verbatim above this plan).

## Global Constraints

- Docs card: no code, no test, no profile, no CI change. If an edit seems to need one, stop and report.
- STEP LIMIT RULE: no step runs the whole suite or a whole test folder other than `tests/architecture`. Never run
  `uv run pytest -q -n 4`; the run's own verify step does that.
- Never edit `docs/superpowers/**`, `docs/project/engine-test-map/**`, the historic sections of
  `docs/project/engine-deviations.md` (everything after its intro), row 4 of `docs/project/parity-run.md`, or the
  historic roadmap entries (`phases[2]`, `phases[6].items[0].source`, `decisions[0].answer`).
- The guard `scenario-coverage` and every mention of it stay as they are.
- Roadmap: edit only the JSON block; never renumber an id; text fields accept backticks and nothing else; do not
  republish the page.
- The rule "recordings stay as `am` made them; never edit them" is kept, only moved to `tests/recordings/`; never
  loosened.
- The parity axis, its checks PA1 to PA3, their ids and their `applies-to` stay.
- Facts to state, and only these: the tier replayed the recordings of the pinned `am` engine; M11 deleted it, with its CI
  job `scenario` and its pytest and `xarch` settings, on 2026-12-22; the recordings are in `tests/recordings/` (71
  entries, `seams/` holds `launcher.json` and `steps.json`) and are read by "the runstore, seam and git tests"; the
  stand-in `fake_claude.py` and its tests live in `tests/acceptance/`; `uv run pytest -q -n 4` does not collect
  `tests/soak/`; the wall-clock guard has no exemption.
- Keep the wrap width of each file (about 120 columns in `CLAUDE.md`, the checklists and `engine-deviations.md`;
  `testing.md` uses one line per paragraph).
- Temporary files only under `$TMPDIR` (never `/tmp` by name).

## Review Focus

1. **The roadmap JSON stops parsing** after an edit (an unescaped `"` or a lost comma): the page renders blank. Task 1
   Step 9 parses the block and asserts the edited fields.
2. **The parity checklist frontmatter stops parsing**: the audit workflow's Select phase reads only that frontmatter and
   would drop the axis. Task 2 Step 6 parses it with PyYAML and asserts the `standards` list and the three check ids.
3. **`audit.js` stops being valid JavaScript** after the string edit: `/audit` fails to start. Task 2 Step 6 runs
   `node --check` (node is installed on this machine).
4. **The `testing.md` index link no longer matches its heading** (`[[#3.6 scenario (deleted)]]` vs
   `### 3.6 scenario (deleted)`): the index link goes dead, and a renumbering would move citations in other docs. Task 1
   Step 9 greps both and checks `### 3.7 soak` and `### 3.8 guard` keep their numbers.
5. **The git-history command in the parity checklist prints nothing** (a typo in the path, or a hash that a squash merge
   removes): an auditor cannot read `TEST_MAP.md` or `NOT_RECORDED.md`. Task 2 Step 6 runs both commands and checks
   their first lines.

---

### Task 1: Repository docs and the roadmap say the scenario tier is gone

**Files:**
- Modify: `CLAUDE.md:17-19, 34, 45-46, 53-54, 57-58`
- Modify: `docs/project/testing.md:15, 42, 57-58, 89, 96-99, 104, 188, 273`
- Modify: `docs/project/parity-run.md:31` (add one line after the table)
- Modify: `docs/project/artifacts/guards/no-wall-clock.md:7`
- Modify: `docs/project/engine-deviations.md:3-6` (intro only)
- Modify: `docs/roadmap.html:13-22` (JSON block: `draft`, `updated`, `stopped.date`, `stopped.note`, `stopped.resume`,
  `stand.lead`)
- Test: the greps and the JSON parse below (no test file: no test reads these files)

**Interfaces:**
- Consumes: nothing.
- Produces: nothing a later task reads. Task 2 is independent and edits only `.claude/`.

- [ ] **Step 1: Run the stale-text grep to see it fail (RED)**

Run:

```bash
grep -n 'tests/scenario' CLAUDE.md docs/project/testing.md docs/project/artifacts/guards/no-wall-clock.md docs/roadmap.html
grep -n 'or scenario\|scenario test\|git, scenario\|^| scenario |\|#3.6 scenario\]\]\|^### 3.6 scenario$' CLAUDE.md docs/project/testing.md
grep -n 'must expect each difference' docs/project/engine-deviations.md
grep -n 'the `scenario` job runs only' docs/roadmap.html
```

Expected: every command prints at least one line, among them `CLAUDE.md:17`, `CLAUDE.md:34`, `CLAUDE.md:53`,
`CLAUDE.md:57`, `docs/project/testing.md:57`, `:58`, `:15`, `:42`, `:89`, `:96`, `:104`, `:188`, `:273`,
`no-wall-clock.md:7`, `docs/roadmap.html:19`, `docs/roadmap.html:22`, `engine-deviations.md:4`.

- [ ] **Step 2: Edit `CLAUDE.md` (spec item 1)**

Five replacements; nothing else in the file changes.

(a) Gates, lines 17-19. Old:

```
- `uv run pytest -q -n 4` runs the suite on four `pytest-xdist` workers. It does not collect `tests/scenario/` or
  `tests/soak/`; the scenarios run as their own CI job, `scenario`, only on pull requests into `main` and when the `ci`
  workflow is started by hand.
```

New:

```
- `uv run pytest -q -n 4` runs the suite on four `pytest-xdist` workers. It does not collect `tests/soak/`.
```

(b) Rules, line 34. Old:

```
- `tests/scenario/` is frozen: its recordings stay as `am` made them. Never edit them.
```

New:

```
- The `am` recordings in `tests/recordings/` stay as `am` made them. Never edit them. They are data read by the
  runstore, seam and git tests; the scenario tier that replayed them, `tests/scenario/`, was deleted by milestone M11,
  and the stand-in agent lives in `tests/acceptance/`.
```

(c) The audit, lines 45-46. Old:

```
The audit has three axes, one folder each under `.claude/skills/audit/dimensions/`: domain-correctness, test-quality,
parity.
```

New:

```
The audit has three axes, one folder each under `.claude/skills/audit/dimensions/`: domain-correctness, test-quality,
parity. The parity axis keeps the engine test map and the deviations list; the replay of the recordings (the scenario
tier) was deleted by milestone M11.
```

(d) Lines 53-54. Old:

```
   - `test_no_wall_clock.py`: no test outside `tests/scenario/` asserts on the wall clock; only `wait_until` in
     `tests/modules/runstore/wait.py` waits on a deadline.
```

New:

```
   - `test_no_wall_clock.py`: no test asserts on the wall clock; only `wait_until` in `tests/modules/runstore/wait.py`
     waits on a deadline.
```

(e) Lines 57-58. Old:

```
   real ones, and reports before it offers the pull request. A fixed finding becomes a new test or scenario, so it
   stays closed. `/audit` itself changes no code.
```

New:

```
   real ones, and reports before it offers the pull request. A fixed finding becomes a new test, so it stays closed.
   `/audit` itself changes no code.
```

- [ ] **Step 3: Edit `docs/project/testing.md` (spec item 2)**

(a) Index, line 15. Old: `  - [[#3.6 scenario]]` New: `  - [[#3.6 scenario (deleted)]]`

(b) Tier table, line 42: delete this whole line:

```
| scenario | a run, through `bootstrap/` | a whole run works through the real wiring, over real git and the real board, with a scripted stand-in for the agent | the app built by `bootstrap/`; real `git` and the real board in `tmp_path`; a scripted stand-in executable for the agent, started as a child process; nothing outside `tmp_path` |
```

(c) Running, lines 57-58. Old:

```
- unit, integration, rendering, acceptance, git, guard: `uv run pytest -q -n 4`, which runs the suite on four `pytest-xdist` workers; it does not collect `tests/scenario/` or `tests/soak/`
- scenario: `uv run pytest tests/scenario -q`, its own CI job, on pull requests into `main`
```

New:

```
- unit, integration, rendering, acceptance, git, guard: `uv run pytest -q -n 4`, which runs the suite on four `pytest-xdist` workers; it does not collect `tests/soak/`
```

(d) Section 3.4 litmus, line 89: remove the last sentence. Old (end of the line):

```
If it runs a command through `bootstrap/`, it is an acceptance test. If an agent runs as well, it is a scenario test.
```

New (end of the line):

```
If it runs a command through `bootstrap/`, it is an acceptance test.
```

(e) Section 3.6, lines 96-99. Old:

```
### 3.6 scenario

> [!TIP]
> **Litmus test.** Does it build the app with `bootstrap/`, run cards over a real git repository and the real board with a scripted executable standing in for the agent, and assert what the run left behind (its events, its final statuses, the board, the repository)? If yes, it is a scenario test. If it runs one command with no agent and asserts only the envelope and the exit code, it is an acceptance test. If it repeats or lengthens the work to look for contention or leaks, it is a soak test.
```

New (a plain paragraph, not a TIP block, on one line):

```
### 3.6 scenario (deleted)

The scenario tier, `tests/scenario/`, replayed the recordings of the pinned `am` engine through the real wiring, with a scripted stand-in for the agent. Milestone M11 deleted it, with its CI job `scenario` and its pytest and `xarch` settings, on 2026-12-22. The `am` recordings stay as data in `tests/recordings/`, as `am` made them, and are never edited; the runstore, seam and git tests read them. The stand-in agent, `fake_claude.py`, and its tests live in `tests/acceptance/`, beside the acceptance tests that start it. The other sections keep their numbers.
```

(f) Section 3.7 litmus, line 104. Old (end of the line): `If one pass proves what it asserts, it is a git, scenario or acceptance test.`
New: `If one pass proves what it asserts, it is a git or acceptance test.`

(g) Files table, line 188: delete this whole line:

```
| scenario | scenario family | a table of the run's setup (the cards, the stand-in's script) and what it must leave behind, a row for every way a run ends |
```

(h) Data table, line 273: delete this whole line:

```
| scenario | repositories, boards and scripts written into `tmp_path` by the test; never the repository's own files |
```

Do not touch line 194 ("The table is the list of scenarios") or line 382 (`scenario-coverage`).

- [ ] **Step 4: Edit `docs/project/parity-run.md` (spec item 3)**

Row 4 stays. After the last table row (line 31), insert one blank line and one line, so the file reads:

```
| 8 | Every `unlit` defect met is written down | Met. The run met none |

The scenario tier of criterion 4 was deleted by milestone M11 on 2026-12-22; the result above stands as the record of the run.

## Not proved
```

- [ ] **Step 5: Edit `docs/project/artifacts/guards/no-wall-clock.md` (spec item 4)**

Line 7. Old:

```
An `assert` in `tests/` (not `tests/scenario/`) that reads the wall clock (`time.monotonic()`, `time.time()`,
```

New:

```
An `assert` in `tests/` that reads the wall clock (`time.monotonic()`, `time.time()`,
```

Nothing else changes.

- [ ] **Step 6: Edit the intro of `docs/project/engine-deviations.md` (spec item 5)**

Lines 3-6 only. Old:

```
Each section is a place where `unlit` deliberately prints or does something other than `am` (`agent-manager`, commit
`74cc2a0`), because `am` has a defect the maintainer chose to fix. The recordings of milestone 0 stay as `am` made them;
milestone 5's replay of them must expect each difference below. A deviation that changes a recorded value also changes
the `unlit` test that pinned the old value, and that edit is the deviation, not a weakened test.
```

New:

```
Each section is a place where `unlit` deliberately prints or does something other than `am` (`agent-manager`, commit
`74cc2a0`), because `am` has a defect the maintainer chose to fix. The recordings of milestone 0 stay as `am` made them,
in `tests/recordings/`; milestone 5's replay of them expected each difference below. That replay, the scenario tier
(`tests/scenario/`), left with milestone M11 on 2026-12-22, so each section's **Milestone 5.** bullet and
`tests/scenario/` paths are history, and a section written from now on has the first four bullets (**`am`.**,
**`unlit`.**, **Differs from.**, **Commit.**). A deviation that changes a recorded value also changes the `unlit` test
that pinned the old value, and that edit is the deviation, not a weakened test.
```

No section below the intro is edited.

- [ ] **Step 7: Edit the roadmap JSON block (spec item 10)**

Run this script from the worktree root. Each replacement asserts it matches exactly once, so a miss stops the script
before it writes:

```bash
uv run python - <<'EOF'
from pathlib import Path

path = Path("docs/roadmap.html")
text = path.read_text()
edits = [
    ('"draft": 59,', '"draft": 60,'),
    ('"updated": "2026-12-16",', '"updated": "2026-12-22",'),
    ('"date": "2026-12-16",', '"date": "2026-12-22",'),
    (
        "First, the scenario tier is deleted (milestone `M09 Real-code tests` is done, see above; it uses `xarch` "
        "0.4.1 with a `fakes.only` list of edges): `tests/scenario/` replays `am` for parity, and `am` is retired. "
        "Second, milestone `M08 Run ergonomics`",
        "First, milestone `M08 Run ergonomics`",
    ),
    (
        " Phases 08 and 09 still wait for the owner's work.",
        " Milestone `M11 The scenario tier goes` is done on 2026-12-22: `tests/scenario/` and its CI job are deleted; "
        "the `am` recordings stay as data in `tests/recordings/`, read by the runstore, seam and git tests; the "
        "stand-in agent lives in `tests/acceptance/`. Phases 08 and 09 still wait for the owner's work.",
    ),
    (
        "; the `scenario` job runs only for pull requests into `main` or when started by hand (pull requests 54 and 55)",
        "",
    ),
]
for old, new in edits:
    count = text.count(old)
    assert count == 1, (count, old)
    text = text.replace(old, new)
path.write_text(text)
print("roadmap edited")
EOF
```

Expected: `roadmap edited`. If an assertion fails, the file is unchanged: read lines 13-22 of `docs/roadmap.html`,
compare with the old text, and fix the script, not the history.

- [ ] **Step 8: Run the stale-text grep again (GREEN)**

```bash
grep -n 'tests/scenario' CLAUDE.md docs/project/testing.md docs/project/artifacts/guards/no-wall-clock.md docs/roadmap.html
grep -n 'or scenario\|scenario test\|git, scenario\|^| scenario |\|#3.6 scenario\]\]\|^### 3.6 scenario$' CLAUDE.md docs/project/testing.md
grep -n 'must expect each difference' docs/project/engine-deviations.md
grep -n 'the `scenario` job runs only' docs/roadmap.html
```

Expected:
- first command: only the new `CLAUDE.md` rules bullet ("the scenario tier that replayed them, `tests/scenario/`"),
  `docs/project/testing.md` section 3.6 paragraph, and `docs/roadmap.html` lines for `phases[2].items[0].source`
  (history) and the new `stopped.note` sentence. No line from Gates, the wall-clock bullet, Running, or
  `no-wall-clock.md`.
- second, third and fourth commands: no output.

- [ ] **Step 9: Run the parse checks (Review Focus 1 and 4)**

```bash
uv run python - <<'EOF'
import json
import re

s = open("docs/roadmap.html").read()
d = json.loads(re.search(r'id="roadmap-data">(.*?)</script>', s, re.S).group(1))
assert d["draft"] == 60, d["draft"]
assert d["updated"] == "2026-12-22"
assert d["stopped"]["date"] == "2026-12-22"
assert d["stopped"]["resume"].startswith(
    "Next, in this order (owner decisions of 12-09). First, milestone `M08 Run ergonomics`"
)
assert "Do not run the `untangle` cards." in d["stopped"]["resume"]
assert "Milestone `M11 The scenario tier goes` is done on 2026-12-22" in d["stopped"]["note"]
assert d["stopped"]["note"].endswith("Phases 08 and 09 still wait for the owner's work.")
assert "CI runs once per pull request (and on pushes to `main`). Since 12-08" in d["stand"]["lead"]
assert "scenario" not in d["stand"]["lead"]
print("roadmap ok")
EOF
grep -n '3.6 scenario (deleted)\|^### 3.7 soak$\|^### 3.8 guard$\|\[\[#3.7 soak\]\]\|\[\[#3.8 guard\]\]' docs/project/testing.md
git diff --stat
```

Expected: `roadmap ok`; the grep prints line 15 (`[[#3.6 scenario (deleted)]]`), the `### 3.6 scenario (deleted)`
heading, and both `3.7 soak` and `3.8 guard` index entries and headings; `git diff --stat` lists exactly the six files
of this task.

- [ ] **Step 10: Run the guard tests and the two gates (no whole suite)**

```bash
timeout 600 uv run pytest -q tests/architecture
uv run ruff check
uv run xarch check --strict
```

Expected: all pass (the meta-tests read only `docs/project/engine-test-map/`, which this task does not touch).

- [ ] **Step 11: Commit**

```bash
git add CLAUDE.md docs/project/testing.md docs/project/parity-run.md docs/project/artifacts/guards/no-wall-clock.md docs/project/engine-deviations.md docs/roadmap.html
git commit -m "docs: CLAUDE.md, testing.md, the deviations intro and the roadmap say the scenario tier is gone"
```

---

### Task 2: The audit skill and its workflow say the scenario tier is gone

**Files:**
- Modify: `.claude/skills/audit/dimensions/parity/CHECKLIST.md:5, 24-25, 48-49, 52-54, 70-72, 79-81, 83, 86-87, 128`
- Modify: `.claude/skills/audit/dimensions/parity/examples.md:29-30`
- Modify: `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md:25, 156`
- Modify: `.claude/skills/audit/SKILL.md:96-97, 105`
- Modify: `.claude/workflows/audit.js:253`
- Test: the greps, the YAML parse, `node --check` and the git-history commands below

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: the parity checklist frontmatter that `.claude/workflows/audit.js` Select phase reads: keys `name`,
  `description`, `principle`, `standards` (now two paths), `checks` (ids `PA1`, `PA2`, `PA3`, unchanged).

- [ ] **Step 1: Run the stale-text grep to see it fail (RED)**

```bash
grep -rn 'scenario' .claude/skills/audit .claude/workflows | grep -v 'scenario-coverage'
grep -n 'five bullets\|replay will fail\|then fails on a' .claude/skills/audit/dimensions/parity/CHECKLIST.md
grep -n 'must expect' .claude/skills/audit/dimensions/parity/examples.md
```

Expected: the first command prints the ten lines `test-quality/CHECKLIST.md:25`, `:156`, `SKILL.md:97`, `:105`,
`parity/CHECKLIST.md:5`, `:24`, `:49`, `:53`, `:83`, `:128`, `audit.js:253`; the second prints lines 71, 80 and 86; the
third prints line 30.

- [ ] **Step 2: Edit `.claude/skills/audit/dimensions/parity/CHECKLIST.md` (spec item 6)**

(a) Frontmatter line 5. Old:

```
standards: [docs/project/engine-test-map/README.md, docs/project/engine-deviations.md, tests/scenario/TEST_MAP.md, tests/scenario/NOT_RECORDED.md]
```

New:

```
standards: [docs/project/engine-test-map/README.md, docs/project/engine-deviations.md]
```

(b) Lines 24-25. Old:

```
The recordings live in `tests/scenario/recordings/` and are never edited: a finding against one is fixed in the map,
the deviations list or the code, never in the recording.
```

New:

````
The recordings live in `tests/recordings/` and are never edited: a finding against one is fixed in the map, the
deviations list or the code, never in the recording.

What stays of this axis: the engine test map, the deviations list, the docs and the roadmap. What is gone: the replay
of the recordings, the scenario tier (`tests/scenario/`), deleted by milestone M11. Its `TEST_MAP.md` and
`NOT_RECORDED.md` are read from git history:

```
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/TEST_MAP.md)~1:tests/scenario/TEST_MAP.md"
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/NOT_RECORDED.md)~1:tests/scenario/NOT_RECORDED.md"
```
````

(The outer four-backtick fence is only for this plan; the file gets the paragraph and a plain three-backtick block.)

(c) PA1 (d), lines 48-49. Old:

```
- (d) an `am` test file of brought-over code with no map file, or an `am` behaviour that neither a recording
  (`tests/scenario/TEST_MAP.md`) nor a map row names.
```

New:

```
- (d) an `am` test file of brought-over code with no map file, or an `am` behaviour that neither a recording (the
  deleted `tests/scenario/TEST_MAP.md`, read from git history as above) nor a map row names.
```

(d) PA1 Look for, lines 51-54. Old:

```
**Look for:** the `## Tests` table of each map in `docs/project/engine-test-map/` (columns
`am test | verdict | unlit test | note`), its `## Findings`, and the README's count table; the roadmap's `phases` for
the milestones that are done; `tests/scenario/TEST_MAP.md` and `tests/scenario/NOT_RECORDED.md` for what the
recordings cover.
```

New:

```
**Look for:** the `## Tests` table of each map in `docs/project/engine-test-map/` (columns
`am test | verdict | unlit test | note`), its `## Findings`, and the README's count table; the roadmap's `phases` for
the milestones that are done; the deleted `tests/scenario/TEST_MAP.md` (and `NOT_RECORDED.md`), read from git history
as above, for what the recordings cover.
```

(e) PA2 body, lines 70-72. Old:

```
`unlit` prints or does something other than `am` on purpose, and `docs/project/engine-deviations.md` has no section for
it, or its section does not name what it differs from. Milestone 5's replay of the recordings then fails on a
difference no one wrote down.
```

New:

```
`unlit` prints or does something other than `am` on purpose, and `docs/project/engine-deviations.md` has no section for
it, or its section does not name what it differs from. A reader then cannot tell a deliberate difference from a
regression.
```

(f) PA2 Look for, lines 78-81. Old:

```
**Look for:** a map finding that says `am` did otherwise and was changed ("`am` never did", "differs from the
recording", "Flagged for the maintainer" on a behaviour change); a section of `docs/project/engine-deviations.md`
missing one of its five bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**, **Milestone 5.**); a
**Differs from.** that names no recording and no `am` test and does not say that none pins it.
```

New:

```
**Look for:** a map finding that says `am` did otherwise and was changed ("`am` never did", "differs from the
recording", "Flagged for the maintainer" on a behaviour change); a section of `docs/project/engine-deviations.md`
written after M11 that is missing one of its four bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**;
the **Milestone 5.** bullet of older sections is history and its absence in a new section is not a finding); a
**Differs from.** that names no recording and no `am` test and does not say that none pins it.
```

(g) PA2 Confirm by, lines 83-84. Old:

```
**Confirm by:** naming the `am` behaviour (an `am` test, a recording in `tests/scenario/recordings/`, or `am` source at
commit `74cc2a0`) and the `unlit` code or test that differs.
```

New:

```
**Confirm by:** naming the `am` behaviour (an `am` test, a recording in `tests/recordings/`, or `am` source at commit
`74cc2a0`) and the `unlit` code or test that differs.
```

(h) PA2 Severity, lines 86-87. Old:

```
**Severity:** high when the difference shows in an output a recording holds, since milestone 5's replay will fail on
it; medium otherwise.
```

New:

```
**Severity:** high when the difference shows in an output a recording holds, since the recording is the only record of
what `am` printed; medium otherwise.
```

(i) Line 128. Old:

```
- the replay of the recordings itself: the scenario tier, `tests/scenario/`, which is frozen.
```

New:

```
- the replay of the recordings itself: gone with the scenario tier, deleted by milestone M11.
```

Leave every other mention of milestone 5 (examples, map findings, PA3's `Milestone 5` finding) as it is.

- [ ] **Step 3: Edit `.claude/skills/audit/dimensions/parity/examples.md` (spec item 7)**

Lines 29-30. Old:

```
`docs/project/engine-deviations.md` names the recording `store_busy_exit_3`, the commit, and what milestone 5's replay
must expect. Proved by `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
```

New:

```
`docs/project/engine-deviations.md` names the recording `store_busy_exit_3`, the commit, and what milestone 5's replay
had to expect (the replay left with M11). Proved by
`test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
```

Nothing else changes.

- [ ] **Step 4: Edit `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md` (spec item 8)**

(a) Line 25. Old:

```
`tests/scenario/` is frozen: it is never edited, so a finding there is reported, not fixed.
```

New:

```
The recordings in `tests/recordings/` are `am`'s and are never edited, so a finding against a recording is reported,
not fixed; a finding against a test that reads one is fixed in the test. The scenario tier (`tests/scenario/`) was
deleted by milestone M11.
```

(b) Line 156. Old:

```
module's controller or its own `infra/` client; `tests/scenario/` and `tests/soak/`.
```

New:

```
module's controller or its own `infra/` client; `tests/soak/`.
```

Lines 39 and 168 (`scenario-coverage`) are not touched.

- [ ] **Step 5: Edit `.claude/skills/audit/SKILL.md` and `.claude/workflows/audit.js` (spec item 9)**

(a) `SKILL.md` lines 96-97. Old:

```
Fixing a finding is a separate step that the maintainer or the shepherding session chooses; a fixed finding becomes
a test or a scenario, so it stays closed.
```

New:

```
Fixing a finding is a separate step that the maintainer or the shepherding session chooses; a fixed finding becomes
a test, so it stays closed.
```

(b) `SKILL.md` line 105. Old:

```
- A finding in `tests/scenario/` is reported, never fixed: that folder is frozen.
```

New:

```
- A finding against a recording in `tests/recordings/` is reported, never fixed: the recordings stay as `am` made them.
```

(c) `.claude/workflows/audit.js` line 253. Old:

```
  '- A finding in tests/scenario/ is reported, never fixed.\n' +
```

New:

```
  '- A finding against a recording in tests/recordings/ is reported, never fixed.\n' +
```

Only the text inside the quotes changes; the line stays one string literal followed by ` +`.

- [ ] **Step 6: Run the greps and the parse checks (GREEN; Review Focus 2, 3, 5)**

```bash
grep -rn 'scenario' .claude/skills/audit .claude/workflows | grep -v 'scenario-coverage'
grep -n 'five bullets\|replay will fail\|then fails on a' .claude/skills/audit/dimensions/parity/CHECKLIST.md
grep -n 'must expect' .claude/skills/audit/dimensions/parity/examples.md
uv run python - <<'EOF'
import yaml

t = open(".claude/skills/audit/dimensions/parity/CHECKLIST.md").read()
fm = yaml.safe_load(t.split("---")[1])
assert fm["standards"] == ["docs/project/engine-test-map/README.md", "docs/project/engine-deviations.md"], fm["standards"]
assert [c["id"] for c in fm["checks"]] == ["PA1", "PA2", "PA3"]
assert all(c["applies-to"] == "docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md" for c in fm["checks"])
print("frontmatter ok")
EOF
node --check .claude/workflows/audit.js && echo "audit.js ok"
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/TEST_MAP.md)~1:tests/scenario/TEST_MAP.md" | head -1
git show "$(git log --diff-filter=D -1 --format=%h -- tests/scenario/NOT_RECORDED.md)~1:tests/scenario/NOT_RECORDED.md" | head -1
```

Expected:
- first grep: only lines that say the tier is gone or point to git history: `test-quality/CHECKLIST.md` line 26 ("The
  scenario tier (`tests/scenario/`) was deleted by milestone M11."), `parity/CHECKLIST.md` lines of the new
  paragraph, its two `git show` lines, PA1 (d) and Look for ("the deleted `tests/scenario/TEST_MAP.md`"), and the last bullet of "What this axis leaves to others"
  ("gone with the scenario tier"). No line says the tier exists, runs, or is frozen; no `SKILL.md` or `audit.js` line.
- second and third greps: no output.
- `frontmatter ok`, `audit.js ok`, `# Test map`, `# Not recorded`.

- [ ] **Step 7: Run the whole-card grep of spec item 11, the guard tests and the two gates**

```bash
grep -rn 'tests/scenario' CLAUDE.md docs .claude .github | grep -v 'docs/superpowers/\|docs/project/engine-test-map/'
grep -rn 'frozen' CLAUDE.md .claude/skills/audit .claude/workflows
timeout 600 uv run pytest -q tests/architecture
uv run ruff check
uv run xarch check --strict
```

Expected:
- first grep: only `CLAUDE.md` rules bullet; `docs/project/testing.md` section 3.6; `docs/project/engine-deviations.md`
  intro and its historic sections; `docs/roadmap.html` `phases[2].items[0].source` and the new `stopped.note`
  sentence; the parity checklist's paragraph, `git show` lines and PA1 mentions; `test-quality/CHECKLIST.md` line 26.
  Nothing from `.github`, `SKILL.md`, `audit.js`, `no-wall-clock.md` or `parity-run.md`.
- second grep: no line that calls `tests/scenario/` frozen.
- tests and gates pass.

- [ ] **Step 8: Commit**

```bash
git add .claude/skills/audit/dimensions/parity/CHECKLIST.md .claude/skills/audit/dimensions/parity/examples.md .claude/skills/audit/dimensions/test-quality/CHECKLIST.md .claude/skills/audit/SKILL.md .claude/workflows/audit.js
git commit -m "docs: the audit checklists, SKILL.md and audit.js say the scenario tier is gone"
```

---

## Self-review against the spec

1. **Spec coverage.** Item 1 → Task 1 Step 2 (a-e). Item 2 → Step 3 (a-h), lines 194 and 382 named as untouched.
   Item 3 → Step 4. Item 4 → Step 5. Item 5 → Step 6 (intro only; the "A deviation that changes ..." sentence kept).
   Item 10 → Step 7 (all six key edits) and Step 9 (parse and field asserts). Item 6 → Task 2 Step 2 (a-i). Item 7 →
   Step 3. Item 8 → Step 4. Item 9 → Step 5. Item 11 → Task 1 Step 8, Task 2 Steps 6-7. Item 12 → Task 1 Step 10,
   Task 2 Step 7. Error paths: JSON parse (Task 1 Step 9), YAML parse (Task 2 Step 6, PyYAML is importable),
   `node --check` (node is installed), the script's `count == 1` asserts stop on a mismatch. One note: item 10 requires
   the new `stopped.note` sentence to name `tests/scenario/`; item 11's allowed list does not mention it, so Step 8 and
   Task 2 Step 7 list it as expected.
2. **Placeholder scan.** Every edit gives the exact old and new text; no "TBD" or "similar to".
3. **Consistency.** The same wording is used throughout: "deleted by milestone M11", "2026-12-22", "the runstore,
   seam and git tests", "`tests/recordings/`", "`tests/acceptance/`". Facts were checked on this branch: 71 entries in
   `tests/recordings/`, `seams/` holds `launcher.json` and `steps.json`, `tests/acceptance/fake_claude.py` and
   `test_fake_claude.py` exist, `pyproject.toml:32` has `norecursedirs = ["soak"]`, `tests/scenario/` is absent, and
   both `git show` commands print the deleted files.
4. **Review Focus.** Each of the five lines has its check in the owning task (Task 1 Step 9; Task 2 Step 6).
<!-- task-pipeline: validated -->
