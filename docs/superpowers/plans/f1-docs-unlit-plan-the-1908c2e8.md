STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

# F1 docs: `unlit plan`, the `planning` module and the skills' handover Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Document `unlit plan check`, `unlit plan apply`, the proposal file, the six rules and the module `planning`
(README, `CLAUDE.md`, board contract, test map, roadmap note), and write the handover note for the two plugin skills
(V15).

**Architecture:** Docs only. Six pages change or are created; no file under `unlit/` or `tests/` changes. Every
statement was checked against the code at HEAD `bbfb04a2` while planning, and each task re-checks its statements with
the commands it names before writing. The full text of every new page and section is in this plan; the engineer
copies it, then runs the checks.

**Tech Stack:** Markdown, one JSON block inside `docs/roadmap.html`, `uv`, pytest (two meta-tests), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/f1-docs-unlit-plan-the-1908c2e8.md` (prepended above). Parent design:
`git show docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`.

## Global Constraints

- STEP LIMIT: run only `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite (`uv run pytest -q -n 4`) or a whole folder (`tests/`, `tests/architecture/`, `tests/modules/`).
- No file under `unlit/` or `tests/` changes. A statement the code does not bear out is written as the code does it and reported in the implement step's result note; the code is not changed.
- Never edit a meta-test, a guard, a gate, `tests/recordings/`, the plugin skills under `~/.claude/plugins/`, or `/home/mtts/Code/agent-manager-pin`.
- `docs/project/design.md` and `docs/project/domain.md` are not touched (spec section 6).
- In `docs/roadmap.html` only the `stopped.note` string changes; the page keeps a valid JSON block.
- In `CLAUDE.md` only the two sentences of Task 3 are added; the gates and rules sections stay as they are.
- The board contract keeps its sections 1 to 6 with their numbers; the new note is section 7.
- One commit at the end, exactly: `docs: unlit plan check, unlit plan apply, the planning module and the skills' handover`, with the trailers the run's brief gives (`Plan-Hash`). No commit in Tasks 1 to 5.
- Temporary files only through the run's `$TMPDIR` (`mktemp`); never `/tmp` or `/dev/shm` by name.
- `uv run xarch where docs/project/plugin-handover-unlit-plan.md` and `uv run xarch where docs/project/engine-test-map/planning.md` answer `part: none: ungoverned`: docs paths sit outside the app parts, so no placement guard applies.

## Facts checked against the code while planning (HEAD `bbfb04a2`)

These hold, and the pages below say them. No mismatch between the code and the spec's section 2 was found.

- `unlit plan check PROPOSAL [--pretty]`, `unlit plan apply PROPOSAL [--repo-dir PATH] [--dry-run] [--pretty]`
  (`unlit/cli/commands/plan.py:26-29`, `:57`, `:98-99`); registered as `plan` in `unlit/bootstrap/app.py:846`.
- Success: `show` prints `{"ok": true, "data": ...}` as one line of `json.dumps`, `--pretty` indents by 2
  (`unlit/cli/terminal.py:12-17`). Every refusal goes through `fail`, which exits 1 (`terminal.py:20-22`).
- `check` data: `proposal`, `findings: []`, `metrics` with `critical_path`, `critical_cards`, `lanes`, `lane_count`
  (`plan.py:32-38`, `:61`). `apply` data: `milestone_id`, `created`, `blocked: [{key, by}]`, `kept`, `unplanned`,
  `check: "passed"` (`plan.py:85-87`). `--dry-run` data: `would_create: [{key, title, parent, blocked_by}]`,
  `would_block: [{key, by}]`, `kept`, `unplanned` (`plan.py:67-72`); `would_create`/`would_block` carry proposal keys
  (`PlannedCard.key`), `kept`/`unplanned`/`created`/`blocked` carry plan keys `<slug>/<key>` (`apply_plan.py:24-31`,
  `apply_service.py:52-56`).
- Error types: `ProposalInvalid` (`findings`, `metrics` or `null`), `ProposalMalformed` (`problems`),
  `ProposalUnreadable`, `PlanBoardRefused` (`created`), and the shape check's own `kind` with `milestone_id` and
  `created` (`plan.py:41-50`, `:75-76`, `:88-92`). `--dry-run` never runs the shape check (`plan.py:65-78`).
- `unlit check` alone exits 3 (`README.md:780`, `terminal.py:44`).
- Rule order: STRUCTURE, then FILES, SIZE, OVERLAP, DOCS-AFTER-CODE, COVERAGE; `metrics` `None` exactly when STRUCTURE
  reports (`judge_proposal.py:13-27`).
- `MAX_LINES = 300`, `MAX_FILES = 10` (`domain/limits.py`); `counted_files` drops entries whose last segment is
  `__init__.py` and entries that start with `tests/` (`size_rule.py:8-11`).
- File format: top keys `slug`, `spec`, `requirements`, `cards`; card keys `key`, `title`, `description`, `parent`,
  `blocked_by`; subtask keys `files`, `est_lines`, `kind`, `spec_refs`; `slug`/`key` match `[a-z][a-z0-9-]{0,39}`;
  `title` not blank; `est_lines` an integer `>= 0`; `kind` one of `behavior, docs, config, refactor`
  (`read_proposal.py:9`, `:66-93`, `:118-121`; `domain/proposal.py:3`).
- Trailer `Plan-Key: <slug>/<key>` after a blank line, last line (`plan_key.py:5`, `:31-36`); the reader takes the
  last line that is exactly `Plan-Key: <value>` with no whitespace in the value, and of two cards with one key keeps
  the first (`plan_key.py:39-55`). Subtask text adds `Kind:`, `Files:`, `Est-Lines:`, `Spec:` (`card_text.py:5-22`).
- The apply reads the board once (`apply_service.py:59-62`), never updates or deletes, stops at the first refusal and
  keeps what it created (`apply_service.py:30-57`); kept cards get only missing edges, extra board edges are left
  alone, absent cards of the slug are `unplanned` (`apply_plan.py:11-47`).
- No lock in `unlit/modules/planning/` or `unlit/cli/commands/plan.py` (`grep -rn -i lock` finds none).
- Ports `ProposalFiles.read`, `PlanBoard.cards/add/block`; adapters `LocalProposalFiles`, `BoardPlanBoard`; wired in
  `unlit/bootstrap/app.py:475-481`.
- The README example file below was run through `uv run unlit plan check` while planning: exit 0,
  `critical_path ["loop", "readme"]`, `lanes ["core"]`.
- The test map file below was run through both meta-tests' `_problems` functions while planning: no problem; a
  misspelled name in it is reported, so the table is read.

## Review Focus

1. **"One apply at a time" read as a guarantee.** A person running two applies at once expects the docs to warn
   them; the README must call it a rule of use, not enforced, and must not cite board contract section 5. Pinned by
   Task 2 Step 4 (`grep -c "It is not enforced"` is 1; `grep -c "Writes are serialized"` in the new section is 0).
2. **Exit codes taken from the engine commands.** A script author expects `unlit plan` to exit 3 like `unlit check`;
   the README must say every refusal of both commands exits 1, and that a shape-check refusal inside `apply` exits 1
   too. Pinned by Task 2 Step 4 (`grep -c "every refusal of both commands exits 1"` is 1).
3. **A nested `tests` folder.** A person with `app/tests/test_x.py` expects it to be uncounted; only paths that
   start with `tests/` are. Pinned by Task 2 Step 4 (`grep -c "paths that start with \`tests/\`"` is 1 in the README)
   and Task 5 Step 3 (same grep on the handover note).
4. **Editing a card's title in the file and applying again.** A person expects the card to change; it is kept as
   it is. Pinned by Task 2 Step 4 (`grep -c "whatever its title or text now"` is 1, `grep -c "never updates and never
   deletes"` is 1).
5. **Dry-run keys against apply keys.** A script reading `would_create` expects the same form as `created`; one has
   the file's keys, the other plan keys. Pinned by Task 2 Step 4 (`grep -c "name the file's own keys"` is 1).

---

### Task 1: The test map file `planning.md`

**Files:**
- Create: `docs/project/engine-test-map/planning.md`
- Modify: `docs/project/engine-test-map/README.md:7-11` (one bullet after **Layout.**; `## Findings` and every
  `## Milestone N: findings` section untouched)
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing, not edited)

**Interfaces:**
- Consumes: the test names of plan Tasks 1 to 12 (files listed in Step 1).
- Produces: nothing other tasks rely on.

- [ ] **Step 1: Re-read the test names from the files, never from memory**

Run:
```bash
for f in tests/cli/commands/test_plan.py tests/acceptance/test_plan.py $(find tests/modules/planning -name 'test_*.py' | sort); do echo "== $f"; grep -n '^def test_' "$f"; done
```
Expected: 22 files, the same names as in the table of Step 3 (names such as
`test_a_card_s_blockers_are_listed_by_id` spell an apostrophe as `_s_`). If a name differs, use the name the file has.

- [ ] **Step 2: Confirm the file does not exist yet (red)**

Run: `test -f docs/project/engine-test-map/planning.md; echo $?`
Expected: `1`

- [ ] **Step 3: Write `docs/project/engine-test-map/planning.md` with exactly this content**

````markdown
# Test map: planning

The module `planning` (`unlit plan check`, `unlit plan apply`) has no `am` source, so this page has no `Source:` line
and every row is `added`. The rows name the tests of milestone M10, plan Tasks 1 to 12, one row per test file.

## Findings

None. Nothing in this map is open.

## Added

| verdict | `unlit` test | what they pin |
|---|---|---|
| added | `tests/cli/commands/test_plan.py::test_plan_check_renders_the_controllers_answer`, `tests/cli/commands/test_plan.py::test_plan_check_help_names_its_argument`, `tests/cli/commands/test_plan.py::test_plan_apply_renders_the_controllers_answers`, `tests/cli/commands/test_plan.py::test_a_dry_run_never_asks_for_the_apply_or_the_check`, `tests/cli/commands/test_plan.py::test_a_refused_apply_never_asks_for_the_check`, `tests/cli/commands/test_plan.py::test_plan_apply_resolves_the_repo_dir`, `tests/cli/commands/test_plan.py::test_plan_apply_help_names_its_arguments` | `unlit plan check` and `unlit plan apply` print the controller's answers, exit 0 or 1, and `--dry-run` or a refused apply never runs the shape check |
| added | `tests/acceptance/test_plan.py::test_a_file_the_check_accepts_passes_unlit_check_once_applied`, `tests/acceptance/test_plan.py::test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file`, `tests/acceptance/test_plan.py::test_the_same_file_twice_creates_nothing_the_second_time`, `tests/acceptance/test_plan.py::test_a_dry_run_leaves_the_board_empty`, `tests/acceptance/test_plan.py::test_a_file_edited_by_hand`, `tests/acceptance/test_plan.py::test_plan_check_needs_no_project` | through the real wiring: an accepted file, applied, passes `unlit check`; a shape `unlit check` refuses is a STRUCTURE finding; a second apply creates nothing; `--dry-run` writes nothing; `check` needs no project |
| added | `tests/modules/planning/domain/test_proposal.py::test_a_level_follows_from_the_parent`, `tests/modules/planning/domain/test_proposal.py::test_children_come_in_file_order`, `tests/modules/planning/domain/test_proposal.py::test_the_path_of_a_card_names_its_place` | a card's level follows from its parent; children in file order; a card's path |
| added | `tests/modules/planning/application/logic/test_apply_plan.py::test_an_empty_board_gets_every_card_blockers_first`, `tests/modules/planning/application/logic/test_apply_plan.py::test_a_board_that_has_every_card_gets_no_step`, `tests/modules/planning/application/logic/test_apply_plan.py::test_only_the_missing_cards_are_planned`, `tests/modules/planning/application/logic/test_apply_plan.py::test_a_kept_card_missing_an_edge_gets_the_edge`, `tests/modules/planning/application/logic/test_apply_plan.py::test_an_edge_to_another_card_is_not_the_edge_and_an_extra_edge_is_left_alone`, `tests/modules/planning/application/logic/test_apply_plan.py::test_a_kept_card_is_never_planned_again_whatever_its_title`, `tests/modules/planning/application/logic/test_apply_plan.py::test_a_card_the_file_no_longer_has_is_unplanned`, `tests/modules/planning/application/logic/test_apply_plan.py::test_another_proposal_s_cards_are_ignored`, `tests/modules/planning/application/logic/test_apply_plan.py::test_a_proposal_without_stories_plans_only_its_milestone` | the steps of an apply: missing cards created blockers first, kept cards never changed, a missing edge added, an absent card `unplanned` |
| added | `tests/modules/planning/application/logic/test_card_text.py::test_a_subtask_s_text_stands_alone`, `tests/modules/planning/application/logic/test_card_text.py::test_a_story_s_text_is_its_description_and_the_trailer`, `tests/modules/planning/application/logic/test_card_text.py::test_a_subtask_without_spec_refs_or_fields_is_still_written` | the description a card gets, with the subtask's facts and the trailer |
| added | `tests/modules/planning/application/logic/test_coverage_rule.py::test_every_id_named_by_a_subtask_passes`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_an_id_no_subtask_names_is_reported_at_its_place`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_a_ref_that_is_not_listed_is_reported_at_the_card`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_a_proposal_without_requirements_and_without_refs_passes`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_one_ref_on_two_cards_is_no_finding`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_an_uncovered_id_comes_before_an_unlisted_ref_and_case_counts`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_an_id_listed_twice_and_named_by_nobody_is_reported_at_each_place`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_refs_with_no_requirements_are_reported_at_each_entry`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_requirements_with_no_cards_are_all_reported`, `tests/modules/planning/application/logic/test_coverage_rule.py::test_refs_on_a_card_with_no_level_are_ignored` | rule COVERAGE |
| added | `tests/modules/planning/application/logic/test_critical_path.py::test_the_critical_path_is_the_chain_with_the_most_subtasks`, `tests/modules/planning/application/logic/test_critical_path.py::test_one_story_is_its_own_path`, `tests/modules/planning/application/logic/test_critical_path.py::test_a_tie_keeps_the_first_chain_in_file_order`, `tests/modules/planning/application/logic/test_critical_path.py::test_subtasks_come_in_chain_order_whatever_the_file_order`, `tests/modules/planning/application/logic/test_critical_path.py::test_no_stories_is_an_empty_path`, `tests/modules/planning/application/logic/test_critical_path.py::test_a_cycle_among_stories_still_returns`, `tests/modules/planning/application/logic/test_critical_path.py::test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain`, `tests/modules/planning/application/logic/test_critical_path.py::test_a_tie_between_chains_keeps_the_one_ending_first_in_file_order` | the metric `critical_path` |
| added | `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_after_the_code_in_its_chain_passes`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_before_the_code_in_its_chain_is_reported`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_in_a_story_beside_the_code_is_reported`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_in_a_story_that_blocks_the_code_s_story_is_reported`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_a_docs_card_that_names_only_its_own_pages_passes`, `tests/modules/planning/application/logic/test_docs_after_code_rule.py::test_two_docs_cards_sharing_a_page_are_not_judged` | rule DOCS-AFTER-CODE |
| added | `tests/modules/planning/application/logic/test_files_rule.py::test_each_named_path_is_repository_relative`, `tests/modules/planning/application/logic/test_files_rule.py::test_a_subtask_with_no_file_is_reported`, `tests/modules/planning/application/logic/test_files_rule.py::test_a_file_named_twice_in_one_card_is_reported`, `tests/modules/planning/application/logic/test_files_rule.py::test_every_later_repeat_names_the_first_entry`, `tests/modules/planning/application/logic/test_files_rule.py::test_a_story_is_not_judged`, `tests/modules/planning/application/logic/test_files_rule.py::test_findings_come_in_file_order`, `tests/modules/planning/application/logic/test_files_rule.py::test_an_empty_proposal_has_no_finding`, `tests/modules/planning/application/logic/test_files_rule.py::test_the_first_matching_row_gives_the_one_finding` | rule FILES |
| added | `tests/modules/planning/application/logic/test_judge_proposal.py::test_a_clean_proposal_has_no_finding_and_has_metrics`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_a_structure_finding_stops_every_other_rule`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_an_empty_proposal_is_one_structure_finding`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_findings_come_in_rule_order`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_metrics_are_present_when_another_rule_reports`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_a_rule_s_findings_keep_their_own_order`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_judging_twice_gives_equal_verdicts`, `tests/modules/planning/application/logic/test_judge_proposal.py::test_a_verdict_is_a_frozen_value` | the rule order; STRUCTURE stops the others; metrics present when another rule reports |
| added | `tests/modules/planning/application/logic/test_overlap_rule.py::test_stories_with_disjoint_files_pass`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_two_unrelated_stories_sharing_a_file_are_reported_once`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_stories_joined_by_an_edge_may_share_a_file`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_stories_joined_through_a_third_may_share_a_file`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_siblings_under_one_blocker_sharing_a_file_are_reported`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_a_file_shared_inside_one_story_is_not_reported`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_the_composition_root_is_not_exempt`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_three_unrelated_stories_sharing_a_file_give_one_finding_per_pair`, `tests/modules/planning/application/logic/test_overlap_rule.py::test_an_earlier_story_blocked_by_a_later_one_may_share_a_file` | rule OVERLAP; the composition root is not exempt |
| added | `tests/modules/planning/application/logic/test_plan_key.py::test_a_key_written_is_the_key_read`, `tests/modules/planning/application/logic/test_plan_key.py::test_a_text_with_no_line_to_keep_is_the_trailer_alone`, `tests/modules/planning/application/logic/test_plan_key.py::test_a_description_without_a_trailer_has_no_key`, `tests/modules/planning/application/logic/test_plan_key.py::test_a_trailer_inside_the_text_is_not_the_key`, `tests/modules/planning/application/logic/test_plan_key.py::test_the_last_trailer_wins`, `tests/modules/planning/application/logic/test_plan_key.py::test_cards_are_keyed_and_the_first_of_two_wins` | the `Plan-Key` trailer: written, read from the last line, the first of two cards kept |
| added | `tests/modules/planning/application/logic/test_reach.py::test_blockers_are_followed_through_other_cards`, `tests/modules/planning/application/logic/test_reach.py::test_blockers_of_ends_on_a_cycle_and_keeps_a_key_that_names_no_card`, `tests/modules/planning/application/logic/test_reach.py::test_in_order_puts_blockers_first_and_keeps_file_order_otherwise`, `tests/modules/planning/application/logic/test_reach.py::test_in_order_counts_a_blocker_reached_through_a_card_it_was_not_given`, `tests/modules/planning/application/logic/test_reach.py::test_in_order_puts_cards_on_a_cycle_last_in_file_order` | the reach over `blocked_by` and the blockers-first order the rules and the apply share |
| added | `tests/modules/planning/application/logic/test_read_proposal.py::test_a_whole_file_reads_into_the_types`, `tests/modules/planning/application/logic/test_read_proposal.py::test_text_that_is_not_json_is_one_problem_at_the_root`, `tests/modules/planning/application/logic/test_read_proposal.py::test_a_document_that_is_no_object_is_refused`, `tests/modules/planning/application/logic/test_read_proposal.py::test_every_problem_is_reported_with_its_path`, `tests/modules/planning/application/logic/test_read_proposal.py::test_a_key_or_slug_of_the_wrong_form_is_reported`, `tests/modules/planning/application/logic/test_read_proposal.py::test_a_field_of_the_wrong_type_is_reported`, `tests/modules/planning/application/logic/test_read_proposal.py::test_the_subtask_fields_are_optional` | the file format: every problem of a malformed file with its path |
| added | `tests/modules/planning/application/logic/test_size_rule.py::test_a_card_at_the_limits_passes`, `tests/modules/planning/application/logic/test_size_rule.py::test_a_card_over_300_lines_is_reported`, `tests/modules/planning/application/logic/test_size_rule.py::test_a_card_over_ten_counted_files_is_reported`, `tests/modules/planning/application/logic/test_size_rule.py::test_package_files_and_test_files_are_not_counted`, `tests/modules/planning/application/logic/test_size_rule.py::test_a_card_over_both_limits_is_reported_twice`, `tests/modules/planning/application/logic/test_size_rule.py::test_a_nested_tests_folder_is_counted`, `tests/modules/planning/application/logic/test_size_rule.py::test_a_card_with_no_est_lines_is_not_reported`, `tests/modules/planning/application/logic/test_size_rule.py::test_only_subtasks_are_judged` | rule SIZE: `MAX_LINES` 300, `MAX_FILES` 10, `__init__.py` and `tests/` not counted |
| added | `tests/modules/planning/application/logic/test_story_lanes.py::test_levels_place_a_story_after_all_its_blockers`, `tests/modules/planning/application/logic/test_story_lanes.py::test_the_lanes_are_the_widest_level`, `tests/modules/planning/application/logic/test_story_lanes.py::test_unrelated_stories_are_one_level`, `tests/modules/planning/application/logic/test_story_lanes.py::test_no_stories_is_no_level_and_no_lane`, `tests/modules/planning/application/logic/test_story_lanes.py::test_a_tie_keeps_the_first_widest_level`, `tests/modules/planning/application/logic/test_story_lanes.py::test_stories_in_a_cycle_form_the_last_level`, `tests/modules/planning/application/logic/test_story_lanes.py::test_a_blocker_that_is_not_a_story_is_ignored` | the metric `lanes` |
| added | `tests/modules/planning/application/logic/test_structure_rule.py::test_a_well_shaped_proposal_has_no_finding`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_key_used_twice_is_reported_at_the_second_card`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_proposal_needs_exactly_one_milestone`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_milestone_with_a_blocker_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_parent_that_names_no_card_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_card_under_a_subtask_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_blocker_must_be_a_card_of_the_same_level`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_cycle_among_stories_is_reported_with_its_trail`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_cycle_among_a_story_s_subtasks_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_each_sibling_group_reports_its_own_cycle`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_story_without_subtasks_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_story_s_subtasks_are_one_chain`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_group_with_a_bad_blocker_draws_no_chain_finding`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_subtask_without_kind_or_est_lines_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_story_or_milestone_with_a_subtask_field_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_loop_of_parents_is_reported`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_blocker_with_a_duplicated_key_resolves_to_the_first_card`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_story_with_a_duplicated_key_has_no_subtask_of_its_own`, `tests/modules/planning/application/logic/test_structure_rule.py::test_a_long_chain_of_subtasks_is_walked_to_its_end`, `tests/modules/planning/application/logic/test_structure_rule.py::test_findings_come_in_the_file_order_of_the_card_at_fault` | rule STRUCTURE |
| added | `tests/modules/planning/application/test_apply_proposal.py::test_apply`, `tests/modules/planning/application/test_apply_proposal.py::test_an_apply_after_a_refusal_half_way_creates_only_the_rest`, `tests/modules/planning/application/test_apply_proposal.py::test_a_card_removed_from_the_file_is_unplanned_and_stays` | `ApplyService.apply` over the real board: created, kept, blocked, unplanned; a second apply after a refusal creates only the rest |
| added | `tests/modules/planning/application/test_check_proposal.py::test_check`, `tests/modules/planning/application/test_check_proposal.py::test_text_that_is_not_json_is_malformed_at_the_root`, `tests/modules/planning/application/test_check_proposal.py::test_an_empty_file_is_malformed_at_the_root`, `tests/modules/planning/application/test_check_proposal.py::test_a_file_with_a_byte_order_mark_is_malformed_not_a_crash`, `tests/modules/planning/application/test_check_proposal.py::test_every_problem_of_a_malformed_file_is_reported_in_order`, `tests/modules/planning/application/test_check_proposal.py::test_checking_twice_gives_equal_results`, `tests/modules/planning/application/test_check_proposal.py::test_the_check_writes_no_file` | `CheckService` over a real file: unreadable, malformed, invalid, accepted; it writes no file |
| added | `tests/modules/planning/application/test_preview_apply.py::test_preview`, `tests/modules/planning/application/test_preview_apply.py::test_a_preview_leaves_the_board_as_it_was` | `ApplyService.preview`: the steps of an apply, and the board left as it was |
| added | `tests/modules/planning/adapters/test_board_plan_board.py::test_every_card_is_listed_a_card_before_those_below_it`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_card_s_blockers_are_listed_by_id`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_folder_outside_every_project_is_refused`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_missing_or_foreign_card_is_refused_naming_it`, `tests/modules/planning/adapters/test_board_plan_board.py::test_add_answers_the_new_card_s_id`, `tests/modules/planning/adapters/test_board_plan_board.py::test_add_sends_the_parent_and_the_blockers`, `tests/modules/planning/adapters/test_board_plan_board.py::test_block_adds_an_edge`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_refused_add_is_raised_with_the_board_s_reason`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_loop_is_refused_naming_both_cards`, `tests/modules/planning/adapters/test_board_plan_board.py::test_a_refused_block_is_raised_with_the_board_s_reason` | `BoardPlanBoard`: the cards read in tree order, `add` and `block`, each refusal in the board's words |
| added | `tests/modules/planning/adapters/test_local_proposal_files.py::test_the_text_of_a_file_is_read`, `tests/modules/planning/adapters/test_local_proposal_files.py::test_a_missing_file_is_unreadable`, `tests/modules/planning/adapters/test_local_proposal_files.py::test_bytes_that_are_not_utf8_are_unreadable`, `tests/modules/planning/adapters/test_local_proposal_files.py::test_a_folder_is_unreadable` | `LocalProposalFiles`: a file's text read; missing, not UTF-8 or a folder is unreadable |
````

Every reference is a full path (`tests/<path>.py::name`): two files are named `test_plan.py`, so a basename would be
reported as naming several files. The header's `` `unlit` test `` cell is read as `unlit test` by the meta-test. The
`## Findings` section holds one plain paragraph and no list entry.

- [ ] **Step 4: Add the layout bullet to `docs/project/engine-test-map/README.md`**

Insert directly after the **Layout.** bullet (which ends `` `test_integrate_step.md`. ``, line 11) this bullet:

```markdown
- **planning.md.** The module `planning` has no `am` source: [planning.md](planning.md) has no `Source:` line and
  maps its tests as `added` rows only.
```

- [ ] **Step 5: Run the two meta-tests (green)**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all passed (the parametrised self-tests and the two real-map tests), no failure. If a row is refused, fix
the name in `planning.md` from the output of Step 1. If the layout itself is refused, move the `## Added` table under
a `## Planning` section of the map's `README.md` (spec section 4) and run again; if that is refused too, stop and
escalate. Never change a meta-test.

---

### Task 2: The README section `## Planning a milestone`

**Files:**
- Modify: `README.md` (insert a `##` section before `## Runs`, line 559, after the `### For agents` paragraph that ends
  "comments and output.")

**Interfaces:**
- Consumes: the facts listed under "Facts checked against the code while planning".
- Produces: the anchor `#planning-a-milestone`, which Task 3 (board contract) and Task 5 (handover note) link to.

Placement chosen: a `##` section before `## Runs`, so the README reads Board, then Planning a milestone, then Runs.
It links to `#checking-a-board` for `unlit check`.

- [ ] **Step 1: Re-check the statements against the code**

Run each and compare with the expected output:
```bash
grep -n 'typer.Option\|typer.Argument\|@app.command' unlit/cli/commands/plan.py
grep -n 'raise typer.Exit' unlit/cli/terminal.py | head -2
grep -n '"would_create"\|"would_block"\|"check": "passed"\|"critical_cards"\|"lane_count"' unlit/cli/commands/plan.py
grep -n 'fail(' unlit/cli/commands/plan.py
cat unlit/modules/planning/domain/limits.py
sed -n 13,27p unlit/modules/planning/application/logic/judge_proposal.py
grep -n '_FORM =\|_TOP\b.*=\|_CARD\b.*=\|_SUBTASK\b.*=' unlit/modules/planning/application/logic/read_proposal.py
grep -rn -i 'lock' unlit/modules/planning unlit/cli/commands/plan.py
```
Expected: options `--pretty`, `--repo-dir`, `--dry-run` and the argument `PROPOSAL`; `raise typer.Exit(1)` in `fail`;
the four output keys; `fail` with `ProposalInvalid`, `ProposalMalformed`, `ProposalUnreadable`, `PlanBoardRefused`
and `kind`; `MAX_LINES = 300`, `MAX_FILES = 10`; the rule order STRUCTURE, FILES, SIZE, OVERLAP, DOCS-AFTER-CODE,
COVERAGE; the key form `[a-z][a-z0-9-]{0,39}` and the four key lists; **no line** from the lock grep. A difference:
write what the code says and add it to the result note.

- [ ] **Step 2: Confirm the section is absent (red)**

Run: `grep -c '^## Planning a milestone' README.md`
Expected: `0`

- [ ] **Step 3: Insert the section**

Insert this text, followed by one blank line, directly before the line `## Runs` of `README.md`:

````markdown
## Planning a milestone

`unlit plan` creates a milestone's cards from one JSON file, the proposal, instead of one `unlit add` and `unlit block`
at a time. The flow:

1. Write the proposal file (below).
2. Run `unlit plan check proposal.json` and fix the file until it reports no finding.
3. Have a person approve the file. The approval is on the file, not on cards: nothing is on the board yet.
4. Run `unlit plan apply proposal.json` from the repository. It creates the cards, then runs
   [`unlit check`](#checking-a-board) on the new milestone.

```bash
unlit plan check PROPOSAL [--pretty]
unlit plan apply PROPOSAL [--repo-dir PATH] [--dry-run] [--pretty]
```

- `--repo-dir` (default `.`): the repository whose board gets the cards. `--pretty` indents the JSON by 2.
- `--dry-run`: list what an apply would create and block, and write nothing. It does not run the shape check.
- **`check` writes nothing** and needs no project: it reads the one file and judges it.

**Output.** One line of JSON. On success `{"ok": true, "data": ...}`, exit 0:

- `check`: `{"proposal", "findings": [], "metrics": {"critical_path", "critical_cards", "lanes", "lane_count"}}`.
- `apply`: `{"milestone_id", "created", "blocked": [{"key", "by"}], "kept", "unplanned", "check": "passed"}`.
- `apply --dry-run`: `{"would_create": [{"key", "title", "parent", "blocked_by"}], "would_block": [{"key", "by"}],
  "kept", "unplanned"}`. `would_create` and `would_block` name the file's own keys; every other list names plan keys
  (`<slug>/<key>`).

On a refusal `{"ok": false, "error": {"type", "message", ...}}`, and **every refusal of both commands exits 1**:

| `type` | When | More fields |
|---|---|---|
| `ProposalUnreadable` | the file cannot be read as UTF-8 text: missing, a folder, no permission | none |
| `ProposalMalformed` | the text is not a proposal | `problems: [{path, message}]` |
| `ProposalInvalid` | the proposal breaks a rule | `findings: [{rule, path, message}]`, `metrics` (`null` after a STRUCTURE finding) |
| `PlanBoardRefused` | `apply` only: the board refused, for example no project at or above `--repo-dir` | `created` |
| the shape check's own type, such as `CardShapeError` | `apply` only: `unlit check` refused the new milestone | `milestone_id`, `created` |

`created` lists the plan keys of the cards created before the refusal. `unlit check` run on its own exits 3; inside
`apply` its refusal exits 1. A usage error exits 2.

**The file.** A JSON object with exactly the keys `slug`, `spec` (a string), `requirements` (a list of ids) and `cards`.
Every card has `key`, `title`, `description`, `parent` (a key, or `null` for the milestone) and `blocked_by` (a list of
keys). A subtask also has `files`, `est_lines` (an integer, 0 or more), `kind` (`behavior`, `docs`, `config` or
`refactor`) and `spec_refs`. `slug` and every `key` match `[a-z][a-z0-9-]{0,39}`; a `title` is not blank. An unknown,
missing or wrongly typed key is a `ProposalMalformed` problem with its path, such as `cards[2].files[0]`.

```json
{"slug": "retry", "spec": "docs/specs/retry.md", "requirements": ["R1", "R2"], "cards": [
  {"key": "m", "title": "Retry failed uploads", "description": "The goal.", "parent": null, "blocked_by": []},
  {"key": "core", "title": "The retry loop", "description": "The story.", "parent": "m", "blocked_by": []},
  {"key": "loop", "title": "Retry an upload three times", "description": "Constraints.", "parent": "core",
   "blocked_by": [], "files": ["app/upload.py", "tests/test_upload.py"], "est_lines": 120, "kind": "behavior",
   "spec_refs": ["R1"]},
  {"key": "docs", "title": "Document the retry", "description": "The story.", "parent": "m", "blocked_by": ["core"]},
  {"key": "readme", "title": "Describe the retry in the README", "description": "Read app/upload.py first.",
   "parent": "docs", "blocked_by": [], "files": ["README.md", "app/upload.py"], "est_lines": 0, "kind": "docs",
   "spec_refs": ["R2"]}]}
```

**The rules**, in the order they run. When STRUCTURE reports, no other rule runs and `metrics` is `null`; otherwise
every rule runs and the metrics are present.

| Rule | A finding when |
|---|---|
| `STRUCTURE` | the file is not one milestone (`parent` null, no blocker) with stories under it and subtasks under the stories; a key is used twice; a story is blocked by a card that is not a story, or a subtask by a card that is not a subtask of its story; there is a cycle; a story has no subtask, or its subtasks are not one chain; a card that is not a subtask has `files`, `est_lines`, `kind` or `spec_refs`, or a subtask lacks `kind` or `est_lines` |
| `FILES` | a subtask names no file, or an entry is empty, has a backslash, is absolute, has a `.`, `..` or empty segment, or repeats an entry of the same card |
| `SIZE` | a subtask's `est_lines` is above `MAX_LINES` (300), or it names more than `MAX_FILES` (10) counted files; `__init__.py` files and paths that start with `tests/` are not counted |
| `OVERLAP` | two stories with no `blocked_by` path between them, either way, name the same file; add an edge or merge them. No path is exempt, `unlit/bootstrap/app.py` included |
| `DOCS-AFTER-CODE` | a `docs` subtask names a file that a subtask of another kind names, and does not follow it: earlier in its own chain, or in a story its story reaches over `blocked_by` |
| `COVERAGE` | an id of `requirements` is named in no subtask's `spec_refs`, or a subtask's `spec_refs` names an id not in `requirements` |

**The metrics**, counted in cards: `critical_path` is the subtask keys of the heaviest chain of stories over
`blocked_by` (each story weighs its number of subtasks), and `lanes` is the story keys of the widest level of
stories that can run side by side. `critical_cards` and `lane_count` are their lengths.

**The apply.** It checks the file as `check` does, then reads the board once.

- Each card it creates ends its description with the trailer `Plan-Key: <slug>/<key>`, after a blank line. A
  subtask's description is followed by its `Kind:`, `Files:`, `Est-Lines:` and `Spec:` lines.
- A card whose `Plan-Key` is already on the board is kept as it is, whatever its title or text now; a blocker edge the
  kept card lacks is added, and a board edge the file does not have is left alone.
- A card of the same slug that the file no longer has is listed in `unplanned` and stays.
- **The apply never updates and never deletes a card.**
- A board refusal stops it at once: the cards created stay, and a second apply creates only the rest.
- **One apply at a time** is the rule of use. It is not enforced: two applies of one file at the same moment can
  create a card twice.

**The module.** `unlit/modules/planning` holds the two commands and is not part of the engine. It has two ports:
`ProposalFiles` reads a proposal file, implemented by `LocalProposalFiles`; `PlanBoard` reads the cards, adds a card
and adds a blocker edge, implemented by `BoardPlanBoard` over the board module. Both are wired in
`unlit/bootstrap/app.py`.

````

- [ ] **Step 4: Check the section (green) and its example file**

Run:
```bash
grep -c '^## Planning a milestone' README.md
grep -c 'It is not enforced' README.md
grep -c 'every refusal of both commands exits 1' README.md
grep -c 'paths that start with `tests/`' README.md
grep -c 'whatever its title or text now' README.md
grep -c 'never updates and never deletes' README.md
grep -c "name the file's own keys" README.md
awk '/^## Planning a milestone/{f=1} /^## Runs/{f=0} f' README.md | grep -c 'Writes are serialized'
f=$(mktemp --suffix=.json); awk '/^## Planning a milestone/{s=1} /^## Runs/{s=0} s&&/^```json/{j=1;next} j&&/^```/{j=0} s&&j' README.md > "$f"; uv run unlit plan check "$f"; echo "exit $?"; rm -f "$f"
```
Expected: `1`, `1`, `1`, `1`, `1`, `1`, `1`, `0`; then one line `{"ok": true, "data": {... "findings": [], "metrics":
{"critical_path": ["loop", "readme"], "critical_cards": 2, "lanes": ["core"], "lane_count": 1}}}` and `exit 0`.

---

### Task 3: `CLAUDE.md` and the board contract's `Plan-Key` note

**Files:**
- Modify: `CLAUDE.md:7` (one sentence after the first paragraph) and `CLAUDE.md:20-25` (one bullet in "Cutting cards")
- Modify: `docs/project/board-contract.md` (a new last section `## 7. The `Plan-Key` trailer`, after section 6)

**Interfaces:**
- Consumes: the README anchor `#planning-a-milestone` from Task 2.
- Produces: nothing other tasks rely on.

Placement chosen for the board contract: a new last section 7, so sections 1 to 6 keep their numbers.

- [ ] **Step 1: Re-check the statements against the code**

Run:
```bash
sed -n 1,12p unlit/modules/planning/domain/limits.py
sed -n 5,8p unlit/modules/planning/application/logic/plan_key.py
sed -n 31,55p unlit/modules/planning/application/logic/plan_key.py
grep -n 'def cards' -A4 unlit/modules/planning/application/ports/plan_board.py
```
Expected: the two limits and the `MAX_FILES` docstring (`__init__.py` files and files under `tests/` not counted);
`TRAILER = "Plan-Key"`; `with_plan_key` writes body, blank line, `Plan-Key: <key>`; `plan_key_of` takes the last
line that is exactly `Plan-Key: <value>` with a non-empty value holding no whitespace; `keyed` keeps the first of two
cards with one key; `cards` lists each card before the cards below it.

- [ ] **Step 2: Confirm both additions are absent (red)**

Run: `grep -c 'planning' CLAUDE.md; grep -c 'Plan-Key' docs/project/board-contract.md`
Expected: `0` and `0`

- [ ] **Step 3: Add the sentence after `CLAUDE.md`'s first paragraph**

The first paragraph ends with the line `not repeat them.` (line 7). After it, insert a blank line and this line, so
it stands as its own paragraph before the blank line and `## Gates`:

```markdown
The module `planning` holds `unlit plan check` and `unlit plan apply` and is not part of the engine.
```

- [ ] **Step 4: Add the bullet to "Cutting cards"**

After the bullet that ends `took about twice as long and drew every major review finding.` and before the bullet
`- Split a bigger task into several cards, each green on its own.`, insert:

```markdown
- `unlit plan check` enforces the 300 lines and the 10 files (rule SIZE, `MAX_LINES` and `MAX_FILES`); the 10 do not
  count `__init__.py` files or files under `tests/`.
```

The existing bullets stay word for word.

- [ ] **Step 5: Append section 7 to `docs/project/board-contract.md`**

After the last line of section 6 (it ends `[engine-test-map/test_fake_board.md](engine-test-map/test_fake_board.md)).`),
add one blank line and:

```markdown
## 7. The `Plan-Key` trailer

A card's `description` is free text to the board. `unlit plan apply` ends the description of each card it creates
with the line `Plan-Key: <slug>/<key>`, after a blank line ([README, Planning a milestone](../../README.md#planning-a-milestone)).
That line is a convention of `unlit plan apply`, not a board field: the board stores it as part of the text, and this
contract has no key field.
The apply reads the last line of a description that is exactly `Plan-Key: <value>`, the value holding no whitespace;
a card with no such line is not one of its cards. When two cards carry the same key, it keeps the first in the
board's tree order, a card before the cards below it.
```

- [ ] **Step 6: Check (green)**

Run:
```bash
grep -c 'The module `planning` holds `unlit plan check` and `unlit plan apply` and is not part of the engine.' CLAUDE.md
grep -c 'enforces the 300 lines and the 10 files' CLAUDE.md
git diff --numstat CLAUDE.md
grep -n '^## ' docs/project/board-contract.md
```
Expected: `1`; `1`; `4	0	CLAUDE.md` (four added lines, nothing removed); the headings `## 1.` to `## 7.` in order,
`## 7. The `Plan-Key` trailer` last.

---

### Task 4: The roadmap note

**Files:**
- Modify: `docs/roadmap.html:18` (the `stopped.note` string of the JSON block; nothing else)

**Interfaces:**
- Consumes: nothing.
- Produces: nothing.

- [ ] **Step 1: Confirm the sentence is absent and the anchor text is unique (red)**

Run:
```bash
grep -c 'Milestone M10' docs/roadmap.html
grep -c "M08 goes to \`dev\` through a pull request after its audit. Phases 08 and 09" docs/roadmap.html
```
Expected: `0` and `1`

- [ ] **Step 2: Add one sentence to `stopped.note`**

In `docs/roadmap.html`, replace exactly

```text
M08 goes to `dev` through a pull request after its audit. Phases 08 and 09
```

with

```text
M08 goes to `dev` through a pull request after its audit. Milestone M10 (`unlit plan check` and `unlit plan apply`, the module `planning`) is built by its `unlit` run and reaches `dev` through a pull request once its audit is clean. Phases 08 and 09
```

Do not change `draft`, `updated`, `stopped.date`, `resume`, the phases or the `leave-me-alone` "today" text (the
plugin is not changed yet). No phase id or item is added.

- [ ] **Step 3: Check the JSON block and the diff (green)**

Run:
```bash
uv run python -c "import json,re,pathlib; t=pathlib.Path('docs/roadmap.html').read_text(); d=json.loads(re.search(r'<script type=\"application/json\" id=\"roadmap-data\">(.*?)</script>', t, re.S).group(1)); print('Milestone M10' in d['stopped']['note'], d['draft'], d['updated'])"
git diff --numstat docs/roadmap.html
```
Expected: `True 61 2026-12-22`; `1	1	docs/roadmap.html`.

---

### Task 5: The handover note

**Files:**
- Create: `docs/project/plugin-handover-unlit-plan.md`

**Interfaces:**
- Consumes: the README anchor `#planning-a-milestone` from Task 2.
- Produces: nothing in this repository; the plugin's later change reads it.

- [ ] **Step 1: Read the two skills as installed (read only, never edit)**

Run:
```bash
P=~/.claude/plugins/marketplaces/paulomtts-plugins/plugins/leave-me-alone
grep -n '"version"' $P/.claude-plugin/plugin.json
grep -n '^#' $P/skills/setup-milestone/SKILL.md $P/skills/feature/SKILL.md
grep -n 'Conflict avoidance\|Same-level stories run in parallel lanes\|more than about ten files\|every subtask must trace\|in a story blocked by it\|touches few files' $P/skills/setup-milestone/SKILL.md
```
Expected: `"version": "6.5.0"`; in `setup-milestone` the headings "Start from a spec, not from the milestone",
"Rule zero: discover, don't invent", "Sizing: one subtask = one green local branch", "Subtasks that ship no
behavior", "What `blocked_by` means", "Order is stack order, and it must be reproducible", "Worked example",
"Sequence", "Gotchas"; in `feature` "Parsing the arguments", "1. Spec and plan (Fable)", "2. Milestone (Opus)",
"3. Run and watch (`--run`)", "Common mistakes"; one line for each grep term. "Same-level stories run in parallel
lanes" is a bold paragraph inside "Order is stack order, and it must be reproducible", not a heading: the note says
so. If the version or a quoted line differs, quote what is installed and name the version read.

- [ ] **Step 2: Confirm the note is absent (red)**

Run: `test -f docs/project/plugin-handover-unlit-plan.md; echo $?`
Expected: `1`

- [ ] **Step 3: Write `docs/project/plugin-handover-unlit-plan.md` with exactly this content**

````markdown
# Handover: what `unlit plan` replaces in the plugin skills

`unlit plan check` and `unlit plan apply` ([README, Planning a milestone](../../README.md#planning-a-milestone)) take
over part of what two skills of the `leave-me-alone` plugin say in prose. This note is the input for changing the
plugin. The plugin is changed in its own repository, in a later step; this note changes nothing in it.

Read as installed: plugin version 6.5.0,
`~/.claude/plugins/marketplaces/paulomtts-plugins/plugins/leave-me-alone/skills/setup-milestone/SKILL.md` and
`.../skills/feature/SKILL.md`.

## `setup-milestone`

### What `unlit plan check` now enforces

| Today's prose | Rule |
|---|---|
| The opening section: milestone, story and subtask by `--parent`; "What `blocked_by` means": "milestone→milestone, story→story, subtask→subtask"; "Chain every subtask" (section "Order is stack order, and it must be reproducible") | `STRUCTURE` |
| Section "Sizing: one subtask = one green local branch": "it touches few files, in one layer" | `FILES`: a subtask names its files, each a repository-relative path |
| The same section: "more than about ten files" | `SIZE`: `est_lines` at most `MAX_LINES` (300), at most `MAX_FILES` (10) counted files, not counting `__init__.py` files or paths that start with `tests/` |
| Section "Start from a spec, not from the milestone": "every subtask must trace to something the spec asked for" | `COVERAGE`, in part: every requirement is named in some subtask's `spec_refs`, and every ref is a listed requirement; a subtask with no `spec_refs` is not reported |
| Section "Subtasks that ship no behavior", Docs: a docs card belongs "*after* that work in the stack, or in a story blocked by it" | `DOCS-AFTER-CODE` |
| None: the skill allows the opposite (below) | `OVERLAP` |

### What changes

1. **Section "Sequence", steps 1 to 5** (the `unlit add` and `unlit block` loop: milestone, story cards, subtask
   cards, chaining, story dependencies) are replaced by:
   1. write `proposal.json` beside the plan;
   2. run `unlit plan check proposal.json` and fix the findings until it reports none;
   3. show the user the tree the file describes, and its metrics;
   4. after the user approves the file, run `unlit plan apply proposal.json`.

   The file is now the written-down DAG that step 5 asks for. Step 6's `unlit check` is run by the apply; reading
   the tree back (`unlit tree <milestone id>`) and comparing it to the file stays. Step 7, the dry run of
   `unlit run`, stays.
2. **OVERLAP contradicts today's prose.** Two stories with no dependency path between them may not share a file: add
   a story edge or merge them. The composition root (`unlit/bootstrap/app.py`) is not exempt in this version. These
   lines are replaced:
   - Section "What `blocked_by` means", under "It is NOT for:": "**Conflict avoidance.** Overlapping files are a
     merge-time concern, resolved at Integrate — not a reason to serialize."
   - The paragraph "**Same-level stories run in parallel lanes**", which is not a heading of its own but a bold
     paragraph at the end of section "Order is stack order, and it must be reproducible": "Overlapping files are
     allowed. Nothing fails during the run — a conflict surfaces at Integrate, not mid-run, and is resolved there.
     Put a real dependency edge between two stories only when one needs the other's code, never just because they
     touch the same files."

   The rest of "What `blocked_by` means" (an edge means B needs A's output; not for priority or machine load) stays.
3. **A `docs` card lists in `files` the code files it documents**, beside its own pages, so `DOCS-AFTER-CODE` can
   hold it behind the cards that change them. Add this to section "Subtasks that ship no behavior", Docs.
4. **Section "Sizing: one subtask = one green local branch" stays prose** and names the two limits `unlit` enforces
   (`SIZE`: `MAX_LINES` 300, `MAX_FILES` 10, not counting `__init__.py` or `tests/`). Its own guide ("more than about
   ten files, more than about 700 lines of tests to move") is replaced by those numbers.

### What stays prose

- "Its deliverable fits in one sentence with no 'and'" (no `and` in a title): `unlit` does not check it.
- "You can list its tests before any code exists" (name the tests first): `unlit` does not check it.
- "The full suite is green with it alone", the 30-minute step, "Too big" and "Too small".
- "Rule zero: discover, don't invent", "Do not reorder subtasks once their branches exist", the per-edge test of
  "What `blocked_by` means", the worked example (its docs story is blocked by the code story, so `OVERLAP` and
  `DOCS-AFTER-CODE` agree with it), "Short ids must stay unique" and "Gotchas".

## `feature`

### What changes

- **Section "2. Milestone (Opus)"**: the Opus agent writes the proposal file, following `setup-milestone`, and runs
  `unlit plan check` until it reports no finding. It creates no card. It reports the file's path and the check's
  output (the metrics) instead of a milestone id.
- The session shows the user the tree the file describes and asks before it runs `unlit plan apply`. Only after the
  apply does the session have the milestone id, `unlit tree <id>` and the dry run of `unlit run`.
- "Check the report against the spec": `COVERAGE` now proves that every requirement has a subtask; the session still
  checks the intended dependencies.

### What `unlit plan check` now enforces

The same rules as for `setup-milestone`; `/feature` reaches them through that skill.

### What stays prose

Steps 1 (spec and plan by Fable) and 3 (run and watch), "Parsing the arguments" and "Common mistakes".
````

- [ ] **Step 4: Check the quotes against the skill and the note's content (green)**

Run:
```bash
P=~/.claude/plugins/marketplaces/paulomtts-plugins/plugins/leave-me-alone/skills/setup-milestone/SKILL.md
grep -c 'Overlapping files are a merge-time concern, resolved at Integrate — not a reason to serialize.' $P
grep -c 'Overlapping files are allowed. Nothing fails during the run — a conflict surfaces at Integrate, not mid-run, and is resolved there.' $P
grep -c 'paths that start with `tests/`' docs/project/plugin-handover-unlit-plan.md
grep -c 'STRUCTURE\|FILES\|SIZE\|OVERLAP\|DOCS-AFTER-CODE\|COVERAGE' docs/project/plugin-handover-unlit-plan.md
grep -c 'is not exempt in this version' docs/project/plugin-handover-unlit-plan.md
```
Expected: `1`; `1`; `1` or more; 10 or more; `1`.

---

### Task 6: The checks and the one commit

**Files:**
- No new change; commits the work of Tasks 1 to 5.

**Interfaces:**
- Consumes: every page of Tasks 1 to 5.
- Produces: the card's commit.

- [ ] **Step 1: Prove no code or test changed**

Run: `git status --porcelain -- unlit tests`
Expected: no output.

- [ ] **Step 2: Run the three named checks of the step limit**

Run:
```bash
uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py
uv run ruff check
uv run xarch check --strict
```
Expected: all passed; `All checks passed!`; `xarch` reports no violation. Do not run the whole suite or any folder.

- [ ] **Step 3: Commit**

```bash
git add README.md CLAUDE.md docs/project/board-contract.md docs/project/engine-test-map/planning.md docs/project/engine-test-map/README.md docs/roadmap.html docs/project/plugin-handover-unlit-plan.md
git commit -m "docs: unlit plan check, unlit plan apply, the planning module and the skills' handover" -m "Plan-Hash: <the value the run's brief gives>"
```

Use the trailers the run's brief gives, as the earlier cards of this milestone did (`git log -1 --format=%B d900df40`
shows one `Plan-Hash:` line). The spec and this plan are committed by the run's `docs_commit` step, not here.

---

## Self-review

- **Spec coverage:** §0 first line → line 1 of this file; step limit → Global Constraints and Task 6 Step 2. §3.1
  items 1-8 → Task 2 Step 3 (flow; commands, envelopes, error table with exit 1 and `unlit check` exit 3; the file
  and example; rule table with `MAX_LINES`/`MAX_FILES` and what SIZE does not count; metrics; apply semantics with
  one apply at a time as a rule of use; `check` writes nothing; the module and its ports). §3.2 → Task 3 Steps 3-4.
  §3.3 → Task 3 Step 5 (section 7). §3.4 → Task 1 (no `Source:` line, `## Findings` paragraph, `## Added` table
  with full paths, 22 files) plus the optional README link. §3.5 → Task 4. §3.6 → Task 5 (per skill: stays prose,
  enforced with rule id, changes; Sequence steps 1-5; OVERLAP with quoted lines; Sizing; shape rules; docs `files`;
  `/feature` step 2; later step in the plugin's repository). §4 error paths → Task 1 Step 5, Facts section, Task 5
  Step 1. §5 tests → Task 1 Step 5 and Task 6 Step 2. §6 out of scope → Global Constraints. §7 → six tasks, one
  commit, `xarch where` answer in Global Constraints; sizes: README section 93 lines, handover 81, test map 35.
- **Placeholders:** none in the page texts; the only angle-bracket value is the run's `Plan-Hash`, which the run
  supplies.
- **Consistency:** rule ids, `MAX_LINES`/`MAX_FILES`, `Plan-Key: <slug>/<key>`, `LocalProposalFiles`,
  `BoardPlanBoard`, `#planning-a-milestone` are spelled the same in every page.
- **Review Focus:** five lines, each pinned by a grep in Task 2 Step 4 or Task 5 Step 4.
- **Deviation from the spec:** none in content. The spec's "Same-level stories run in parallel lanes" is named as a
  section; it is a bold paragraph inside "Order is stack order, and it must be reproducible" in version 6.5.0, and
  the note says so (spec §4, third bullet).
<!-- task-pipeline: validated -->
