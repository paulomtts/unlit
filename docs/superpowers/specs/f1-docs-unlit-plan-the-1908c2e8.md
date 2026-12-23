# F1 docs: `unlit plan`, the `planning` module and the skills' handover: design spec

Card `1908c2e8` (M10, plan Task 13 / F1). Parent design spec:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the design"). Parent plan:
`docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"), Task 13, lines
660-699. Read both with `git show <ref>:<path>`; they are not on this branch.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/architecture/` or `tests/modules/`. A step has a 30-minute limit, and the
whole suite with the run's temp folder on disk does not fit in it. Steps of two earlier milestones were killed for
this. Run only:

- `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text and over the
plan's "Global Constraints" line 21 ("Gates, all green after every task").

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

Requirement **V15** (the design, section 3, lines 63-64): the project documentation describes the module `planning`,
the two commands, the proposal file and the rules; a handover note says what the two plugin skills replace and where
the rule OVERLAP contradicts today's prose (the design, section 6, decision "OVERLAP contradicts today's
`setup-milestone` prose", lines 178-182).

Docs only. No file under `unlit/` or `tests/` changes. The card has no tests of its own, and that is correct: its gate
is that the two meta-tests of `tests/architecture/` that read `docs/project/engine-test-map/` stay green with the new
rows, and that every statement in the pages matches the code built by story B (HEAD `bbfb04a2`).

## 2. Source of truth

**The code, not the design.** Every statement is checked against the file it describes before it is written (the
plan, Task 13, Step 1, lines 672-674):

| Statement | Checked against |
|---|---|
| The rules, their order, their messages | `unlit/modules/planning/application/logic/judge_proposal.py` and each `*_rule.py` beside it |
| The two limits | `unlit/modules/planning/domain/limits.py` (`MAX_LINES = 300`, `MAX_FILES = 10`) |
| The commands, options, output, exit codes | `unlit/cli/commands/plan.py`, `unlit/cli/terminal.py` (`show`, `fail`) |
| The file format | `unlit/modules/planning/application/logic/read_proposal.py`, `unlit/modules/planning/domain/proposal.py` |
| The trailer and the card text | `.../logic/plan_key.py`, `.../logic/card_text.py` |
| The apply's semantics | `.../logic/apply_plan.py`, `unlit/modules/planning/application/services/` |
| The ports and adapters | `unlit/modules/planning/application/ports/`, `unlit/modules/planning/adapters/`, `unlit/bootstrap/app.py` |
| The metrics | `.../logic/critical_path.py`, `.../logic/story_lanes.py` |

Where the code and the design differ, the docs follow the code and the difference is reported in the result note of
the implement step. A mismatch found here is **reported, not fixed**: no code changes in this card.

Facts already checked against the code while writing this spec (the implement step checks them again):

- `unlit plan check PROPOSAL [--pretty]` and `unlit plan apply PROPOSAL [--repo-dir PATH] [--dry-run] [--pretty]`.
- Every refusal of both commands goes through `fail` and **exits 1** (the design, section 12, Q5, lines 288-289);
  `unlit check` itself exits 3. A refusal of the shape check after an apply carries the check's own type
  (`CardShapeError`), with `milestone_id` and `created`, and still exits 1.
- Error types: `ProposalInvalid` (`findings: [{rule, path, message}]`, `metrics` or `null`), `ProposalMalformed`
  (`problems: [{path, message}]`), `ProposalUnreadable`, `PlanBoardRefused` (the board's message and `created`).
- `check` needs no project and writes nothing.
- STRUCTURE runs first; when it reports, no other rule runs and `metrics` is `null`. Otherwise FILES, SIZE, OVERLAP,
  DOCS-AFTER-CODE, COVERAGE, in that order, and the metrics are present.
- SIZE does not count `__init__.py` files or files under `tests/` toward `MAX_FILES`.
- The trailer is `Plan-Key: <slug>/<key>`, the last line of every created card's description, after a blank line.
- **One apply at a time is not enforced.** No lock is taken in `planning` or in `cli/commands/plan.py`. The design,
  section 9 "Not covered", lines 239-240: two applies of one file at the same moment can create a card twice. The
  docs state it as a **rule of use**, never as a guarantee, and never tie it to the board contract's section 5
  ("Writes are serialized"), which is about the engine's write lock, not the apply.

## 3. Deliverables (observable content of each page)

### 3.1 `README.md`: a new section `## Planning a milestone`

Placed after `### Checking a board` (README line 731) and before the next `##` heading, or as a `##` section before
`## Runs` (line 559); the plan picks one and states it. It cross-links `unlit check`. It states:

1. The flow: write a proposal file, run `unlit plan check` until it reports no finding, have a person approve **the
   file** (approval is on the file, not on cards), run `unlit plan apply`.
2. Both commands with their options, the success envelope of each (`check`, `apply`, `apply --dry-run`) and every
   error type of section 2, each with **exit 1**; that `unlit check` exits 3 and the apply runs it after creating the
   cards.
3. The file: a JSON object with exactly `slug`, `spec`, `requirements`, `cards`; the required card fields (`key`,
   `title`, `description`, `parent`, `blocked_by`) and the subtask fields (`files`, `est_lines`, `kind` with its four
   values, `spec_refs`); that an unknown, missing or wrongly typed key is a `ProposalMalformed` problem with its path.
   A short example file.
4. The rule table: the six rule ids in the order they run, one line each, with the two limits named as
   `MAX_LINES` and `MAX_FILES` and their values, and what SIZE does not count.
5. The metrics: critical path and lanes, in cards.
6. The apply: the board is read once; a card whose `Plan-Key` already exists is kept as it is; a missing blocker edge
   on a kept card is added; a card no longer in the file is reported `unplanned` and stays; **the apply never updates
   and never deletes a card**; a board refusal stops it, what was created stays, and a second apply creates only the
   rest; `--dry-run` writes nothing and does not run the shape check; **one apply at a time** is the documented use
   (not enforced).
7. That **`check` writes nothing** and needs no project.
8. The module `planning`: it holds the two commands, is not part of the engine, and has two ports, `ProposalFiles`
   (read a proposal file) and `PlanBoard` (read the cards, add a card, add a blocker edge), implemented by
   `LocalProposalFiles` and `BoardPlanBoard`, wired in `unlit/bootstrap/app.py`.

### 3.2 `CLAUDE.md`

- One sentence after the first paragraph (which ends "this file does not repeat them."): the module `planning` holds
  `unlit plan check` and `unlit plan apply` and is not part of the engine.
- Section "Cutting cards": one sentence that `unlit plan check` enforces the 300 lines and the 10 files (rule SIZE;
  the 10 do not count `__init__.py` files or files under `tests/`). The existing lines stay.
- Nothing else in `CLAUDE.md` changes; the gates and rules sections are untouched.

### 3.3 `docs/project/board-contract.md`

A short note on the `Plan-Key` trailer, under section 2 "The records" or as a new last section (the plan picks one):
a card's `description` is free text; `Plan-Key: <slug>/<key>` as its last line is a convention of `unlit plan apply`,
not a board field; the board contract has no key field (the design, section 9, lines 224-226). It says the apply
reads the last such line and that a key on two cards keeps the first. Sections 1 to 6 keep their numbers.

### 3.4 `docs/project/engine-test-map/planning.md` (new)

The design, section 12, Q8, lines 294-296. The meta-tests accept a file with no `am` source (checked by exploration
against both meta-tests), so the rows go in one new file, not in the map's `README.md`. Its shape:

- `# Test map: planning`, then one line saying the module has no `am` source, so the file has no `Source:` line and
  every row is `added`.
- `## Findings` with one plain paragraph (for example "None. Nothing in this map is open.") and **no list entries**:
  `test_findings_name_their_closing.py` requires the heading in every map file and a closing sentence on every list
  entry.
- `## Added`: one table whose header contains a column named exactly `unlit test` and a column `verdict`, every row
  verdict `added`, naming the tests of plan Tasks 1 to 12. Every reference is a full path `tests/<path>.py::name`
  (two files are named `test_plan.py`: `tests/cli/commands/test_plan.py` and `tests/acceptance/test_plan.py`, so a
  bare basename fails). Names come from `grep -n '^def test_' <file>`, never guessed (several contain `_s_` for an
  apostrophe). A cell may hold several references; rows may be grouped one per test file to stay short.

The files to cover: `tests/cli/commands/test_plan.py`, `tests/acceptance/test_plan.py`, every file under
`tests/modules/planning/` (`domain/`, `application/`, `application/logic/`, `adapters/`). The plan lists each file and
the exact names. Optionally the map's `README.md` links `planning.md` in one line; its `## Findings` is not changed.

### 3.5 `docs/roadmap.html`

There is no M10 row: the phases run 01 to 09 and phase 08 item 8.3 ("Planning workflow") is a different thing. "The
milestone's state" is **one sentence added to the `stopped.note` text** (in the JSON block near line 18): milestone
M10 (`unlit plan check` and `unlit plan apply`, the module `planning`) is built by its run and reaches `dev` through a
pull request once its audit is clean. No phase id or item is invented, no other entry changes. The `leave-me-alone`
"today" text stays: the plugin is not changed yet. The page stays valid HTML with a valid JSON block.

### 3.6 `docs/project/plugin-handover-unlit-plan.md` (new)

Written after reading the two skills as installed, never editing them:
`/home/mtts/.claude/plugins/marketplaces/paulomtts-plugins/plugins/leave-me-alone/skills/setup-milestone/SKILL.md` and
`.../skills/feature/SKILL.md` (plugin version 6.5.0). For each skill, three parts: what stays prose, what
`unlit plan check` now enforces (with the rule id), what changes. Each change names the skill's section by its
heading. Content (the plan, Task 13, Step 4, lines 681-697):

- `setup-milestone`, "Sequence": steps 1 to 5 (the `unlit add` / `unlit block` loop) are replaced by: write
  `proposal.json` beside the plan, run `unlit plan check`, fix the findings, show the tree, and after the user
  approves run `unlit plan apply`. Step 6's `unlit check` is run by the apply; reading the tree back and step 7 (the
  dry run of `unlit run`) stay.
- `setup-milestone`, "What `blocked_by` means" and "Same-level stories run in parallel lanes": the lines that
  overlapping files are a merge-time concern and never a reason for an edge are **replaced by OVERLAP**: two stories
  with no dependency path may not share a file; add a story edge or merge them. The composition root
  (`unlit/bootstrap/app.py`) is not exempt in this version. The note quotes the lines it replaces.
- "Sizing" stays prose and names the two limits `unlit` enforces (SIZE: `MAX_LINES` 300, `MAX_FILES` 10, not counting
  `__init__.py` or `tests/`). "No `and` in a title" and "name the tests first" stay prose: `unlit` does not check them.
- The shape rules (one milestone, stories, subtasks chained) are now STRUCTURE; files are FILES; spec coverage is
  COVERAGE.
- A `docs` card lists in `files` the code files it documents, so DOCS-AFTER-CODE can hold it behind them (the design,
  section 12, Q3, lines 282-285).
- `/feature`, step 2 ("Milestone (Opus)"): the Opus agent writes the proposal and runs `unlit plan check`; the session
  shows the tree and asks before `unlit plan apply`.
- The plugin is changed in its own repository, in a later step; this note is its input.

## 4. Error paths and what the card does on each

- **A meta-test refuses the new rows** in `planning.md`: try the fallback layout (a section of the map's `README.md`,
  the design Q8). If both layouts are refused, **stop and escalate**; never change a meta-test.
- **A statement the code does not bear out** (for example a message, an exit code, a field name): write what the code
  does and report the mismatch in the result note; do not change code.
- **A skill's section heading or line is not where expected** (the plugin may have moved on): quote what is installed
  and name the version read.

## 5. Tests

No new test. The card's proof is the existing meta-tests, run on the changed docs:

| Test | Tier | Why it proves this card |
|---|---|---|
| `tests/architecture/test_map_rows_name_real_tests.py` | architecture (meta) | Every reference in `planning.md`'s `unlit test` column names a test that exists, by a path that is unique. |
| `tests/architecture/test_findings_name_their_closing.py` | architecture (meta) | `planning.md` has a `## Findings` section and every entry in it ends with what closes it. |

`uv run ruff check` and `uv run xarch check --strict` stay green (no Python changes, so they prove only that nothing
else broke). The statements' match with the code is proved by the review step reading each page against the files of
section 2; this is judgment, not a test, by design (the card: "Docs only: no tests of its own, and that is correct").

## 6. Out of scope

- Any change to `unlit/` or `tests/`, including a mismatch found here (reported, not fixed).
- Editing the plugin skills (`leave-me-alone`): a later step in the plugin's own repository.
- `docs/project/design.md` and `docs/project/domain.md`: empty templates no module fills; left as they are, although
  the plan's Task 13 lists them (the card overrides the plan).
- Enforcing one apply at a time, a board lock, updating or deleting cards (the design, section 11, last row).
- The work of sibling cards of story B (the code and its tests) and the roadmap artifact published from
  `docs/roadmap.html` (republishing it is not this card's job).

## 7. For the planner

- One commit, exactly: `docs: unlit plan check, unlit plan apply, the planning module and the skills' handover`, with
  the run's trailers.
- Tasks: (1) the test map file and its meta-tests; (2) README section; (3) `CLAUDE.md` and `board-contract.md`;
  (4) roadmap note; (5) handover note; (6) the checks of section 0 and the commit. Each task names the code file(s)
  it reads to check its statements.
- `uv run xarch where docs/project/plugin-handover-unlit-plan.md` and `.../engine-test-map/planning.md`: docs paths
  sit outside the app parts, so no placement guard applies; the plan states that answer.
- Size: docs are not counted against the 300 lines; still keep the README section near 90 lines, the handover note
  near 100 and the test map near 80.
