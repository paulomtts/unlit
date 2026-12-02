# 03.1.6.1 docs: the engine test map's index and the milestone's findings

Card `bc54c9b2`, the only subtask of S6 ("The test map, checked against what was built", `7d25d209`) of milestone 1
("Inner rings", `89d3590c`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below,
"design"), sections 5 (l. 95-119), 6 (l. 121-162) and 7 (l. 164-204).

This card writes one new document, `docs/project/engine-test-map/README.md`, the page the maintainer reads to land the
milestone, and corrects per-file map rows that are wrong. It changes no code and no test: nothing under `unlit/`,
`tests/`, `pyproject.toml` or the profile.

"The pin" is the clean checkout of `am` at commit `74cc2a0`, `/home/mtts/Code/agent-manager-pin`. It is read, never
edited, never imported.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Every `am` test of the code a milestone brings over is listed against the `unlit` test or table row that proves the same thing, or as left with the reason | design l. 186-190 |
| The map is a document of the milestone's pull request and the maintainer reads it | design l. 189-190 |
| A behaviour no `unlit` test proves is a finding, not a footnote | design l. 191 |
| Milestone 1 lands the pure parts: `census`, `dag`, `steps/reducers`, workflow definitions, prompts, role files, result models, the board interface and its in-memory fake, shared kernel types | design l. 171 |
| Milestones 2-5 own `runstore`, `harness`, `workflow` (steps and runtime), `runs` | design l. 172-175 |
| Where each `am` source file goes, by module | design l. 142-148 (table) |
| `export`, `migrate`, the legacy import and the five paid `e2e` tests are not brought over | design l. 100-101 |
| `board.py` is replaced by adapters over the board's controller; the `brd`-tier tests (about 70) are reshaped into tests of those adapters | design l. 155-160 |
| The role files are 29 data files in the design | design l. 118 |
| Read what was built (`unlit/`, `tests/`), not the specs; fix a wrong row; do not change code | card |
| Nothing under `tests/scenario/` is edited | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green | card |
| Never run `xarch` or a gate with a loosened profile, guard or test | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `docs/project/engine-test-map/README.md`, new (section 4).
2. The check of each of the 18 per-file maps against the pin and the tree (section 5), and the correction of every
   wrong row and every stale `Findings` entry it turns up, in the per-file map that holds it (section 6).

Out of scope:

- Any code or test change. A row is fixed by editing the map, never by adding, renaming or editing a test. If a row
  can be made true only by a code change, it is written as a finding (section 4.3) and left.
- The board port and its fake (card 03.1.2.1, `41de951f`, a sibling story of this milestone, still in progress and
  not merged into this card's base). Its maps (`test_fake_board.md`, and `test_board.py`'s `left` rows) are that
  card's. This card's README names that card as their owner (section 4.4) and writes no line for files it cannot see.
- The milestone-0 map `tests/scenario/TEST_MAP.md` and everything under `tests/scenario/` (frozen).
- The pin's `tests/e2e/` (25 files): carried by milestone 0 as recordings, or left by the design (paid). The README
  says this in one sentence; it maps nothing there.
- Verifying the `:<line>` suffix of each `am` test name against the pin, and the counts of rows of a parametrized
  table inside a `unlit` test: not asked by the card. Only the existence of the test function (section 5) is checked.
- Any change to `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`. A place where what was built differs
  from the design is a finding of the README, not an edit of the design.

## 3. The per-file maps this card reads

All 18 files of `docs/project/engine-test-map/` as of the base, each of the shape: a `Source:` line (pin path, card),
`## Findings`, `## Where each class went`, `## Tests` (columns `am test | verdict | unlit test | note`), and optionally
`## Added` or, in `test_reducers.md`, `## Carried from test_results.py`.

| Map | Pin test file | Card |
|---|---|---|
| `test_errors.md` | `tests/test_errors.py` | `2ce44800` |
| `test_stop.md` | `tests/runtime/test_stop.py` | `2ce44800` |
| `test_limits.md` | `tests/harness/test_limits.py` | `2ce44800` |
| `test_models.md` | `tests/test_models.py` | `bf3ca092` |
| `test_census.md` | `tests/test_census.py` | `18f9fc75` |
| `test_dag.md` | `tests/test_dag.py` | `1608463b` |
| `test_phases.md` | `tests/workflow/test_phases.py` | `a7d41c09` |
| `test_declared.md` | `tests/workflow/test_declared.py` | `a7d41c09` |
| `test_integrate.md` | `tests/workflow/test_integrate.py` | `a7d41c09` |
| `test_task.md` | `tests/workflow/test_task.py` | `a7d41c09` |
| `test_results.md` | `tests/test_results.py` | `c21cfc5c` |
| `test_reducers.md` | `tests/steps/test_reducers.py` | `c386b8bf` |
| `test_loader.md` | `tests/roles/test_loader.py` | `364e862b` |
| `test_critic_briefs.md` | `tests/roles/test_critic_briefs.py` | `999747c8` |
| `test_document_briefs.md` | `tests/roles/test_document_briefs.py` | `999747c8` |
| `test_one_shot_briefs.md` | `tests/roles/test_one_shot_briefs.py` | `999747c8` |
| `test_reviewer_brief.md` | `tests/roles/test_reviewer_brief.py` | `999747c8` |
| `test_prompt.md` | `tests/test_prompt.py` | `d461183c` |

The card column is whatever each map's `Source:` line says; the table above is what exploration read and the
implementer copies the `Source:` line, not this table, if they differ.

## 4. `README.md`: what it must contain

Plain markdown, no HTML, in this order. Every count in it is recounted from the maps after section 6's corrections,
never copied from this spec.

### 4.1 What the map is

A short opening, at most one paragraph of prose and one list:

- what the map is (design l. 186-191, in words: every `am` test of the code a milestone brings over, against the
  `unlit` test or table row that proves the same thing, or `left` with the reason; a behaviour nothing proves is a
  finding);
- the source: `am` at `74cc2a0`;
- the per-file layout (one file per pin test file, named after it; the sections of section 3);
- the meaning of each verdict word the maps use: `moved`, `reshaped`, `carried`, `left`, `added`, each in one line;
  the implementer lists exactly the set of verdict words that occur in the `## Tests`, `## Added` and
  `## Carried from test_results.py` tables (at the base: `moved`, `reshaped`, `carried`, `left`, `added`);
- that the map grows by milestone: milestone 1 writes the rows below, milestones 2-5 add a file per pin test file they
  bring over and a line in section 4.2.

### 4.2 The files of this milestone

`## Milestone 1: the files mapped`, one table, one row per map of section 3, in the order of section 3:

| Column | Content |
|---|---|
| Map | link to the per-file map, relative (`[test_census.md](test_census.md)`) |
| `am` test file | the pin path |
| Card | the card id from the map's `Source:` line |
| Tests | the number of `am` test functions in the pin file (`def test_` and `async def test_` at any indent, not text inside a string) |
| Mapped | rows of `## Tests` and `## Carried from test_results.py` whose verdict is not `left`, counted against the pin file they name |
| Left | rows whose verdict is `left` |
| Added | rows with verdict `added` (no `am` test) |

and a total row. For each file `Mapped + Left = Tests` must hold; a file where it does not is a wrong map, fixed under
section 6 before the README is written.

Counting rules, to keep the numbers honest:

- A row whose verdict is `left` but whose `unlit test` cell names a test (the "left in part" rows, for example
  `test_models.md`'s `test_a_new_run_config_records_the_cli_default_but_a_recorded_one_keeps_its_own`) counts as
  `Left`.
- A pin test mapped by one row in its own file counts once, even when its row names several `unlit` tests.
- `test_reducers.md`'s `## Carried from test_results.py` rows count for `test_results.py`, not for
  `test_reducers.py`. After section 6's correction they are also rows of `test_results.md`; they count once.

Expected at the base, for cross-checking only (exploration's count; the README holds the recount):

| Map | Tests | Mapped | Left | Added |
|---|---|---|---|---|
| `test_census.md` | 77 | 74 | 3 | 4 |
| `test_dag.md` | 101 | 101 | 0 | 8 |
| `test_models.md` | 87 | 85 | 2 | 3 |
| `test_errors.md` | 3 | 1 | 2 | 6 |
| `test_stop.md` | 9 | 9 | 0 | 2 |
| `test_limits.md` | 3 | 1 | 2 | 1 |
| `test_results.md` | 55 | 55 after section 6 (50 before) | 0 after (5 before) | 4 |
| `test_reducers.md` | 100 | 98 | 2 | per its `## Added` |
| `test_prompt.md` | 87 | 82 | 5 | 0 |
| `test_loader.md` | 37 | 37 | 0 | 0 |
| `test_critic_briefs.md` | 6 | 6 | 0 | 0 |
| `test_document_briefs.md` | 4 | 4 | 0 | 0 |
| `test_one_shot_briefs.md` | 6 | 6 | 0 | 0 |
| `test_reviewer_brief.md` | 6 | 6 | 0 | 0 |
| `test_phases.md` | 21 | 20 | 1 | 3 |
| `test_declared.md` | 10 | 0 | 10 | 0 |
| `test_integrate.md` | 10 | 0 | 10 | 0 |
| `test_task.md` | 30 | 0 | 30 | 0 |

Under the table, one sentence each for: `test_declared.md`, `test_integrate.md` and `test_task.md` are `left`
wholesale for milestone 4 (the code they test, `workflow/task.py` and `workflow/integrate.py`, comes with the steps
and the runtime); and the role files' briefs maps (`*_briefs.md`, `test_reviewer_brief.md`) prove text the role files
carry.

### 4.3 The findings, gathered

`## Findings`, one numbered list, grouped by map in the order of section 3 under a bold map name. Each entry:

- one or two sentences restating the per-file finding (what nothing proves, or what differs from `am`), not a copy of
  the whole paragraph;
- the milestone that owns closing it, where the per-file finding names one (`milestone 3`, `4` or `5`), or "none,
  by design" when it records a choice (for example the docstrings rewritten to the contract, `xarch` holding a rule an
  `am` test held);
- a link to its source, `[test_<x>.md, Finding <n>](test_<x>.md#findings)`.

Every numbered or bulleted entry under every per-file `## Findings` heading has exactly one entry here. A map whose
`## Findings` says "None" or "None yet" contributes no entry, and the README lists those maps by name in one sentence
after the list (at the base: `test_errors.md`, `test_stop.md`, `test_declared.md`, `test_integrate.md`,
`test_task.md`). The closing paragraph after `test_prompt.md`'s numbered findings (if it states a fact nothing proves)
is an entry too.

A finding that a later card closed is gathered as closed, not dropped: "closed by <card>, see <link>". At the base
this is `test_results.md` Finding 1 (the five dump-versus-gate tests), closed by 03.1.4.3 (`c386b8bf`) in
`test_reducers.md`'s `## Carried from test_results.py`; section 6 also corrects the per-file text.

Then `### Milestone-wide findings`, the findings that belong to no single file, each a fact found while writing the
README, with its evidence:

1. The design says the role files are 29 data files (design l. 118); the pin's `src/agent_manager/roles/bundles/`
   holds 27 files and `unlit` carries 27 (`test_loader.md`). State it; the design is not edited.
2. The design puts the board interface and its in-memory fake in milestone 1 (design l. 171, l. 155-158). Nothing in
   this card's base declares the engine's board port: it is card 03.1.2.1 (`41de951f`), in progress. The milestone
   cannot land until that card's map is in the tree and has its line in section 4.2.
3. The pin's meta tests (section 4.4, last table) are owned by no milestone.
4. Any other mismatch section 5's check turns up that is not a wrong row (for example an `unlit` test a row names
   that exists under a different name and cannot be renamed without a code change).

A finding is a statement of fact; it proposes no fix.

### 4.4 Not yet brought over

`## Not yet brought over`, two tables, every entry with its owner. The owner is a milestone number from design l. 171-175
and the module from design l. 142-148, or "not brought over (design l. 100-101)", or, only for the meta tests, "none".
A file that milestone 1 brought over in part is listed with the part left (for example `harness/limits.py`: `read_tail`,
milestone 3; `prompt.py`: `RenderedPrompt.write`, milestone 4; `models.py`: the `max_limit_wait` default, milestone 5),
taking each part from the per-file maps' `## Where each class went` tables.

**Source files**, every `.py` file under the pin's `src/agent_manager/` that is not wholly brought over (the
`__init__.py` files are listed only where they hold code), each with its owner. At the base the expected owners are:

| Owner | Pin source files |
|---|---|
| 2, `runstore` | `store/{backup,checkpoints,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `control.py`, `paths.py`, the read sides of `cli.py` (`status`, `runs`, `events`, `watch`, `logs`, `backup`) |
| 3, `harness` | `harness/{base,claude,claude_limits,launcher,registry}.py`, the rest of `harness/limits.py` (`read_tail`, `TAIL_BYTES`), `argv_guard.py`, `detach.py`, `locks.py` |
| 4, `workflow` | `steps/{docs_commit,integrate,plan_check,rollup,verify,worktree}.py`, `runtime/{bridge,checkpoint,compile,context,engine,state,walk}.py`, `dispatch.py`, `workflow/{task,integrate}.py`, the rest of `prompt.py` (`RenderedPrompt.write`; the parts `test_prompt.md`'s findings name) |
| 5, `runs` | `bases.py`, `comments.py`, `integration.py`, `orchestrate.py`, `runs.py`, the write sides of `cli.py` (`run`, `resume`, `pause`, `cancel`, `reset`) and its error envelope (`HANDLED`), the rest of `models.py`; `board.py` is not carried but replaced by adapters over the board's controller (design l. 155-158) |
| not brought over | `export.py`, `migrate.py`, `store/legacy.py` (design l. 100-101) |

**Test files**, every `.py` file under the pin's `tests/` outside `tests/e2e/` that has no per-file map in section 4.2,
each with its owner, helpers (`conftest.py`, `*helpers.py`, `eventlines.py`) included and marked as helpers. Expected:

| Owner | Pin test files |
|---|---|
| 1, card 03.1.2.1 (`41de951f`) | `tests/test_fake_board.py` (its map lands with that card) |
| 2 | `tests/store/test_{backup,checkpoints,contention,db,events,journal,leases,outbox,projects,queries,replay,writer}.py`, `tests/store/conftest.py`, `tests/storehelpers.py`, `tests/test_store.py`, `tests/test_control.py`, `tests/test_paths.py`, `tests/test_cli_backup.py`, `tests/test_cli_read_only.py`, `tests/eventlines.py` |
| 3 | `tests/harness/test_{base,claude,claude_limits,launcher,registry}.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` |
| 4 | `tests/steps/test_{docs_commit,integrate,plan_check,rollup,stale_base,verify,worktree}.py`, `tests/runtime/test_{bridge,cancellation,checkpoint,compile,context,engine_registry,exactly_once,resume,state,stop_bridge,walk}.py`, `tests/runtime/conftest.py`, `tests/test_dispatch.py`, `tests/test_engine.py`, `tests/test_integrate_workflow.py` |
| 5 | `tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py`, `tests/test_board.py` (reshaped into tests of the board adapters, design l. 159-160) |
| 2 and 5, split by command | `tests/test_cli.py` (its command-contract subset is already mapped by milestone 0 in `tests/scenario/TEST_MAP.md`) |
| not brought over | `tests/test_export.py`, `tests/test_cli_export.py`, `tests/test_cli_migrate.py`, `tests/test_migrate.py`, `tests/store/test_legacy.py`, `tests/legacyhelpers.py` |
| none (`am`'s own documents and tier machinery; this repository's `xarch` guard and `docs/project/testing.md` hold the same ground) | `tests/conftest.py`, `tests/test_architecture_md.py`, `tests/test_audit_suite.py`, `tests/test_claude_md.py`, `tests/test_conftest_tiers.py`, `tests/test_package.py`, `tests/test_readme.py`, `tests/test_spelling.py`, `tests/test_tier_guards.py` |

The "none" row is this card's one judgement call: the design's table (l. 142-148) does not name these files. The
README says so in a sentence and Milestone-wide finding 3 records it for the maintainer. `tests/conftest.py` also
holds `am`'s fake board, which 03.1.2.1 carries; the README says that half goes with that card.

Under the tables, one sentence: the pin's `tests/e2e/` is not listed, because milestone 0 carried it as recordings or
left it as the paid harness (`tests/scenario/TEST_MAP.md`).

The two tables together with section 4.2 name every `.py` file under the pin's `src/agent_manager/` and `tests/`
(outside `tests/e2e/`) at least once: a file in none of them is a defect of the README (section 7, check R3).

## 5. The check of each per-file map

For each of the 18 maps, against the pin and this card's tree:

- **C1, every pin test has a row.** The set of `am` test names in the map's `## Tests` table (the first cell with the
  `` ` `` and the `:<line>` suffix removed) equals the set of top-level and class-level `def test_` / `async def test_`
  names in the pin file. No missing name, no extra name, no name twice. For `test_results.md` the five tests carried
  by `test_reducers.md` count as rows of `test_results.md` after section 6.
- **C2, every `unlit` test a row names exists.** Each `` `<path>::<function>` `` (or `<letter>::<function>` resolved
  through the map's own letter legend) in a `unlit test` cell names a file under `tests/` that defines that function
  (`def <function>` at module level). A `[case]` suffix is stripped; the case itself is not checked (out of scope,
  section 2).
- **C3, the verdict words are the known set** of section 4.1.

The check is run with a throwaway script outside the worktree (for example under `/tmp`), never committed, reading
the maps, the pin and `tests/` only. Exploration ran such a check at the base and found C1 and C2 clean, with one
merged pair (`test_models.md` names `test_is_canceled_true` / `false`, merged into
`tests/kernel/logic/test_canceled.py::test_is_canceled` and said so in the row; that row is correct as it stands).

## 6. Corrections to the per-file maps

1. **`test_results.md`.** Its five `left` rows (`test_a_dumped_clean_review_passes_the_real_review_gate`,
   `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too`,
   `test_a_dumped_review_with_no_commits_blocks_on_implement`,
   `test_a_dumped_explore_result_passes_the_real_exploration_output_gate`,
   `test_the_models_leave_an_empty_summary_for_the_gate_to_judge`) are wrong now: each is proved by the row of the
   same name in `test_reducers.md`'s `## Carried from test_results.py`. Each row's verdict becomes the verdict that
   section gives it (`reshaped`), its `unlit test` cell names the same test as that section with the full path
   (`tests/modules/workflow/application/logic/test_gates.py::...`, or whatever path the `G` legend of
   `test_reducers.md` resolves to), and its note says "carried by 03.1.4.3 (`c386b8bf`)". Finding 1 is rewritten to
   say it is closed and where. The `:<line>` suffixes and every other row stay.
2. **Any row C1, C2 or C3 finds wrong**, fixed in its map to say what the tree holds: a row for a missing pin test
   (verdict and `unlit` test found by reading the tree; `left` with the reason only if no test proves it, plus a
   finding); an extra or duplicate row removed; a wrong `unlit` test name replaced by the existing test that proves
   the row. Never by a code or test change.
3. **A per-file finding that is no longer true** (for example one that says a name does not exist yet that now
   exists) is rewritten to say what is true, in the same numbered slot, so its link from the README still holds.

The commit that makes section 6's changes says, for each map touched, which rows changed and why.

## 7. Observable behaviour and error paths

What a reader (the maintainer, or a later milestone's card) can rely on:

- **R1.** Opening `docs/project/engine-test-map/README.md` shows the four parts of section 4 in that order: what the
  map is, `## Milestone 1: the files mapped`, `## Findings` (with `### Milestone-wide findings`),
  `## Not yet brought over`.
- **R2.** Every per-file map in the folder has exactly one row in section 4.2's table, and its link opens it.
  A map in the folder with no row, or a row whose link points at no file, is a defect.
- **R3.** Every `.py` file of the pin's `src/agent_manager/` and of `tests/` outside `tests/e2e/` is named somewhere
  in the README (section 4.2's table or a table of section 4.4), with an owner.
- **R4.** In section 4.2, `Mapped + Left = Tests` for every row, and `Tests` equals the pin's count for that file.
- **R5.** Every entry under every per-file `## Findings` has one entry in the README's `## Findings`, with a working
  link to its file's `#findings` anchor.
- **R6.** C1, C2 and C3 hold for all 18 maps after the corrections.
- **R7.** The three gates stay green; `git diff --stat` against the base shows only
  `docs/project/engine-test-map/*.md` (and this spec and its plan).
- **R8.** No text of the README or of a corrected row says `am` where it names `unlit`'s own command or variable;
  `am` is named only as the source (design l. 112-116 governs what the engine says, not what the map says about its
  source).

Error paths:

- A per-file map that cannot be made true without changing code: the row stays as close to true as words allow
  (`left`, reason "no `unlit` test proves this; see Findings"), the per-file `## Findings` gains an entry, and the
  README gathers it. The card does not stop.
- A rule that blocks the work (a gate that fails on a markdown change, which no gate should): stop and say so in the
  result note; do not work around it.
- A pin file whose `def test_` lines include text inside strings (as milestone 0 found in `tests/e2e/`): the count is
  of functions, not of lines, and the README's `Tests` column says functions.

## 8. Tests

No automated test is added, and that is deliberate:

| Proof | Tier | Why |
|---|---|---|
| C1, C2, C3 (section 5), run as a throwaway script against the pin, the maps and `tests/` | none (not committed) | the pin is absent at test time in CI (design l. 206-240, milestone 0's rule that nothing reads the pin when tests run), and the card forbids a code change; a committed test of the README would be a new test file the card does not name |
| R2-R5, checked by the same throwaway script over the README | none (not committed) | same |
| `uv run pytest -q` | all tiers of `pytest` | the gate; proves nothing under `tests/` changed behaviour |
| `uv run ruff check` | lint | the gate; nothing it reads changes |
| `uv run xarch check --strict` | architecture | the gate; proves no file was added where no part covers it (markdown under `docs/` is not code) |

The script's output (each check's name and `ok` or the failing names) is pasted into the result note so the reviewer
can see it ran; the reviewer re-runs it.

## 9. For the planner: review focus candidates

1. A count copied from this spec or from a map's prose instead of recounted: R4 must be computed, and the
   `test_results.md` / `test_reducers.md` overlap counted once.
2. A per-file finding dropped while gathering (a map has several numbered findings plus a trailing paragraph, as
   `test_prompt.md` does): R5 compares counts per file.
3. A pin file named in no table (a helper such as `tests/legacyhelpers.py`, or `tests/store/test_legacy.py`, which
   sits under `store/` but belongs to the legacy import): R3 compares the whole file list.
4. A `G::` or `L::` short name in a corrected `test_results.md` row resolved through the wrong legend: C2 resolves
   each map's letters through that map's own legend.
5. A claim about card 03.1.2.1's work written as fact: the README names that card as owner and states that its map is
   not in this tree, nothing more.
