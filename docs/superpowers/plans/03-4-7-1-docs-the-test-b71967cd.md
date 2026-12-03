# 03.4.7.1 docs: the test map of milestone 4, checked against what was built

Card `b71967cd`, story S7 (the test map) of phase 03 milestone 4, parent `76a70e15`. The last card of the milestone.
Mostly docs: one constant of `unlit/` is derived instead of declared (§4.6) and one unit test is added; every other
change is under `docs/project/`.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**): §1 l. 16-19
  (the seam recording's 371 cases: `verify` 119, `docs_commit` 60, `integrate` 57, `worktree` 48, `plan_check` 41,
  `rollup` 37, `stale_base` 9); §2 l. 46-49 (the maps and the milestone-1 findings marked "Milestone 4" are closed in
  this milestone); §3 l. 76-78 (the controller gains one use case per thing `runs` will call: walk a subtask, run the
  integrate workflow, write a card's status and roll it up); §7 l. 126-136 (one map per `am` test file, findings end
  with their closing, seam cases `replayed` or `left` with a reason, a deviation recorded with the case id); §8 l. 152
  (S7: "milestone 4's section of the map README, the workflow controller's use cases checked against `runs`' needs")
  and l. 154-155 (each use case lands with the story that makes it possible).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5 l. 95-119 (what is brought
  over; l. 112-116 the engine speaks as `unlit`, which is not a deviation); §6 l. 121-162 (a split may move code, never
  change what it does); §7 l. 164-204 (tests reshaped; the test map; a behaviour no test proves is a finding).
- The model for this card: `docs/superpowers/specs/03-3-4-1-docs-the-test-a6dd5cdb.md` (milestone 3's card of the same
  kind) and README l. 801-901 (its result).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`,
  `docs/project/engine-deviations.md` (section style).

The card reads the code and the map files, never a card spec's promise of them. Where a map disagrees with the code
or with this card's rules, the map is corrected, then the README gathers it.

## 1. Goal

A maintainer landing milestone 4 opens `docs/project/engine-test-map/README.md` and finds, in the shape of milestone
3's sections:

1. `## Milestone 4: the files mapped` — one table of every `am` test file milestone 4 mapped, columns `Map`, `am` test
   file, `Card`, `Tests`, `Mapped`, `Left`, `Added`, a `**Total**` row, then seven unsummed rows for the
   `steps_seam_*.md` maps, counted as `launcher_seam.md` is in milestone 3's table, totalling 371 cases.
2. `## Milestone 4: findings` — every finding of every milestone-4 map, one numbered entry each, numbered on through the
   section, each the finding in short, then its closing, then a link to the full text.
3. No `left` row (test map or seam map) names a card of this milestone as what is still to come, and every one gives a
   reason.
4. Every milestone-1 finding that said "Milestone 4" ends either `Closed by card ...` (the card whose code and test
   prove it), or is re-pointed with its reason to `Milestone 5` or `None, by design`. None still says "Milestone 4" as a
   promise.
5. The `workflow` controller's use cases are checked against the three `runs` needs of milestone design §3 l. 76-78,
   and the result is written down (§4.5).
6. `## Not yet brought over` no longer lists milestone 4's files as owed.
7. `docs/project/engine-deviations.md` has a section for every deviation from `am` a milestone-4 map or row names.

## 2. Inherited constraints

- Gate meta-tests (`CLAUDE.md`, "The audit", point 1) read these documents on every gate:
  - `tests/architecture/test_map_rows_name_real_tests.py`: every row whose verdict is not `left` names tests that
    exist.
  - `tests/architecture/test_findings_name_their_closing.py`: a Findings entry's last sentence (trailing links stripped)
    must fullmatch `_CLOSING` (l. 16-22): ``Closed by card `<8 hex>` ``, `Closed by ...(engine-deviations.md...)`,
    `Milestone 3|4|5` or `Milestones N and M` (digits 3-5), `Milestone <n>, the maintainer's call`, `None, by design`,
    each followed by end, `.`, `,`, `:`, `;` or ` (` and more text. Section headings it reads: `## Findings` and
    `## Milestone <n>: findings` (l. 11). Two cards in one closing are written ``Closed by card `aaaaaaaa`, with card
    `bbbbbbbb`.``
  - `tests/architecture/test_no_wall_clock.py`: the new test asserts no wall clock.
- `tests/scenario/` and the `am` pin are never edited; no `#` comments in `unlit/` or `tests/`; docstrings state the
  contract only; never loosen a profile, guard, gate or test (`CLAUDE.md`).
- Run `uv run xarch where <path>` before creating or changing a test file; put it in the tier its folder gives.

## 3. What exists today (verified by the spec author)

### 3.1 Counts of the 23 milestone-4 test maps

Counted from each map's `## Tests` table (one row per `am` test; verdict column) and its `## Added` bullets, by the
script of §6. `Mapped` = rows whose verdict is not `left`; `Added` = rows with verdict `added` plus `## Added` bullets
(milestone 2's rule, used by milestone 3). The `Card` column is the cards the map's `Source:` line names.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| `test_worktree.md` | `tests/steps/test_worktree.py` | `175188b8` | 44 | 35 | 9 | 0 |
| `test_stale_base.md` | `tests/steps/test_stale_base.py` | `217474fe`, `9f7e3355` | 9 | 9 | 0 | 0 |
| `test_plan_check.md` | `tests/steps/test_plan_check.py` | `b0619ec5` | 41 | 41 | 0 | 10 |
| `test_docs_commit.md` | `tests/steps/test_docs_commit.py` | `3429c885`, `9f7e3355` | 37 | 36 | 1 | 0 |
| `test_integrate_step.md` | `tests/steps/test_integrate.py` | `6f22906b` | 39 | 39 | 0 | 0 |
| `test_verify.md` | `tests/steps/test_verify.py` | `b17113d5`, `4ecbfcef` | 87 | 85 | 2 | 17 |
| `test_rollup.md` | `tests/steps/test_rollup.py` | `6cd37fc7` | 35 | 35 | 0 | 0 |
| `test_board.md` | `tests/test_board.py` | `3f7d3404` | 70 | 41 | 29 | 0 |
| `test_fake_board.md` | `tests/test_fake_board.py` | `6cd37fc7` | 33 | 27 | 6 | 0 |
| `test_dispatch.md` | `tests/test_dispatch.py` | `d0d50a8e`, `bc8bb7ca`, `cc440b98` | 138 | 122 | 16 | 20 |
| `test_integrate_workflow.md` | `tests/test_integrate_workflow.py` | `6eaf7a21`, `6215a331` | 6 | 6 | 0 | 0 |
| `test_state.md` | `tests/runtime/test_state.py` | `efdcbfa8` | 5 | 5 | 0 | 1 |
| `test_context.md` | `tests/runtime/test_context.py` | `efdcbfa8` | 6 | 5 | 1 | 8 |
| `test_bridge.md` | `tests/runtime/test_bridge.py` | `da7f6748` | 6 | 6 | 0 | 3 |
| `test_checkpoint.md` | `tests/runtime/test_checkpoint.py` | `3a6bd80f` | 22 | 22 | 0 | 12 |
| `test_compile.md` | `tests/runtime/test_compile.py` | `5334e07d` | 34 | 34 | 0 | 10 |
| `test_walk.md` | `tests/runtime/test_walk.py` | `c4d3cf88`, `ce03275f` | 30 | 29 | 1 | 0 |
| `test_engine.md` | `tests/test_engine.py` | `e12a99f9`, `6215a331` | 91 | 90 | 1 | 10 |
| `test_engine_registry.md` | `tests/runtime/test_engine_registry.py` | `5334e07d` | 6 | 6 | 0 | 1 |
| `test_stop_bridge.md` | `tests/runtime/test_stop_bridge.py` | `da7f6748`, `6215a331` | 10 | 10 | 0 | 0 |
| `test_cancellation.md` | `tests/runtime/test_cancellation.py` | `da7f6748`, `6215a331` | 7 | 7 | 0 | 0 |
| `test_resume.md` | `tests/runtime/test_resume.py` | `6215a331` | 36 | 36 | 0 | 0 |
| `test_exactly_once.md` | `tests/runtime/test_exactly_once.py` | `6215a331` | 15 | 15 | 0 | 1 |
| **Total** | | | 807 | 741 | 66 | 93 |

The `am` paths in column 2 are the author's reading of each map's `Source:` line; the engineer copies them from the
map. `test_board.md`'s and `test_fake_board.md`'s `Source:` lines give 70 and 33 tests; the counts agree.
`test_walk.md:49` writes its verdict as `` `left` `` (backticked) — normalise it to `left` (§4.4) so the count and the
meta-test both read it as `left`.

### 3.2 The seven seam maps (cases, not tests; unsummed)

| Map | Card | Replayed | Left | Cases | Milestone design §1 |
|---|---|---|---|---|---|
| `steps_seam_verify.md` | `b17113d5`, `4ecbfcef` | 119 | 0 | 119 | 119 |
| `steps_seam_docs_commit.md` | `3429c885`, `9f7e3355` | 30 | 30 | 60 | 60 |
| `steps_seam_integrate.md` | `6f22906b` | 23 | 34 | 57 | 57 |
| `steps_seam_worktree.md` | `175188b8` | 21 | 27 | 48 | 48 |
| `steps_seam_plan_check.md` | `b0619ec5` | 41 | 0 | 41 | 41 |
| `steps_seam_rollup.md` | `6cd37fc7` | 37 | 0 | 37 | 37 |
| `steps_seam_stale_base.md` | `217474fe`, `9f7e3355` | 0 | 9 | 9 | 9 |
| all seven | | 271 | 100 | 371 | 371 |

### 3.3 Earlier maps milestone 4 changed (stay counted in their own milestone's table)

`test_checkpoints.md` (milestone 2), `test_dag.md`, `test_declared.md`, `test_integrate.md`, `test_task.md`,
`test_loader.md`, `test_phases.md`, `test_prompt.md` (milestone 1), `test_locks.md` (milestone 3). The engineer
confirms each with `git log --format='%h %s' dev..HEAD -- docs/project/engine-test-map/<map>` (or against the
milestone's base commit) and lists exactly the ones changed.

### 3.4 Promises this card must settle

Verified against the code at this branch's head:

1. **The git lock.** `test_worktree.md` l. 80, 81, 82, 89, 90, 91 are `left` with "the git lock's adapter: card
   `5c5fda84` (03.4.3.2)"; `test_worktree.md` Finding 3 and `test_stale_base.md` Finding 2 end "Closed by card
   `5c5fda84`"; `test_locks.md` Finding 4 and README l. 862 (milestone 3 entry) say the same. Card `5c5fda84` built
   `harness`'s `HoldProjectLock` use case (`unlit/modules/harness/contract/commands.py`, `HarnessController`), and the
   board adapter `BoardModuleBoard` uses it. **No adapter implements `RepositoryLock`**
   (`unlit/modules/workflow/application/ports/repository_lock.py`): only `tests/fakes/fake_repository_lock.py` does,
   and `unlit/bootstrap/app.py` builds no `WorkflowController` at all (it builds only `BoardModuleBoard`). The claim is
   true for the harness half and false for the workflow half.
2. **`test_critic_briefs.md` Finding 2** ("Milestone 4": make the test import `VALIDATED_MARKER`). `plan_check` came
   over (`unlit/modules/workflow/application/logic/plan_check.py`), but `tests/modules/workflow/adapters/test_critic_briefs.py`
   is a unit test of `adapters/`, whose tier may import only its own module's `adapters/`, `application/ports/` and
   `domain/` (`uv run xarch where`), not `application/logic/`. The literal is pinned on the logic side by
   `tests/modules/workflow/application/logic/test_plan_check.py::test_the_marker_is_the_exact_literal_validate_writes`.
3. **`test_prompt.md` Finding 1** ("Milestone 4": `dispatch` must fill `repo_documents` through `RepoDocReader`).
   Not done: `repo_documents` is read only by `application/logic/prompt.py`; `RepoDocReader` /
   `LocalRepoDocReader` have no caller outside their own files and tests; the shipped workflow declares `repo_docs`
   (`declared_workflows_service.py`), and the walk rig hands `repo_documents` in through the walk's context
   (`tests/modules/workflow/walk_rig.py:115`).
4. **`test_declared.md` Finding 1** (`LAUNCHER_TIMEOUT` declared as 1800 s, not derived from `DEFAULT_TIMEOUT`;
   deadline "at the latest card `b71967cd`"). Still true: `application/logic/agent_timeout.py:7` is
   `timedelta(seconds=1800)`; `domain/dispatch.py:16` is `DEFAULT_TIMEOUT = 1800.0`; `am` derives it
   (`am:workflow/task.py:31`, `timedelta(seconds=dispatch.DEFAULT_TIMEOUT)`); no test ties the two.
   `application/logic/` may import `domain/`.
5. **`test_loader.md` Finding 5** ("Milestones 3 and 4": the callers of the loader in `dispatch.py` and `phases`).
   Dispatch and phases loading came over in `d0d50a8e` and `6eaf7a21`.
6. **`test_task.md` Finding 1 and `test_integrate.md` Finding 1** ("Milestone 4, cards `c4d3cf88` and `ce03275f`":
   the runtime's table holds every parameter `task()`'s gates take; reserved context keys; the merge gate binding the
   integration worktree; `verify` binding the synthetic subtask's `card`). Candidate proofs:
   `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_the_real_resolver_table_is_checked`,
   `tests/modules/workflow/application/logic/test_subtask_context.py::test_every_key_the_engine_sets_is_reserved`,
   `tests/modules/workflow/application/logic/test_resume.py::test_reserved_keys_error`, and the walk tests over
   `walk_rig.py` (`INTEGRATE_CONTEXT`, `GATE_CONTEXT`).
7. **Milestone-4 maps whose closing is "Milestone 4, the maintainer's call"**: `test_board.md` 1, 2, 6;
   `test_dispatch.md` 9 (l. 37, adoption); `test_stale_base.md` 3; `test_verify.md` 3 (l. 30). The engineer reads each
   against the code: `test_dispatch.md` 9 says adopt has no caller, but
   `application/services/checkpoint_service.py` and `agent_runner.py` now use `deps.adopt` and the walk's resume and
   exactly-once tests (card `6215a331`) prove adoption.
8. **The controller.** `WorkflowController` (`unlit/modules/workflow/application/controller.py`) has one use case,
   `walk_subtask(WalkSubtask)`; `WalkSubtask.workflow` is `Literal["task", "integrate"]`, so it serves both "walk a
   subtask" and "run the integrate workflow". There is no use case "write a card's status and roll it up"; the rollup
   is a step service only. `test_board.md` Finding 2 records the gap with "story S7 or milestone 5".
9. **`## Not yet brought over`** (README l. 903-986): the Source row `4, workflow` and the Test row `| 4 | ...` still
   list milestone 4's files as owed; the Test row `1, card 03.1.2.1 (41de951f)` says `tests/test_fake_board.py`'s map
   "lands with that card" (it landed in milestone 4, card `6cd37fc7`); the row `5` lists `tests/test_board.py`, mapped
   in milestone 4 by card `3f7d3404`. There is a "Milestone 3 brought over:" list and no milestone-4 one.

## 4. Required changes

### 4.1 `## Milestone 4: the files mapped` (README)

- Inserted after `## Milestone 3: findings` and before `## Not yet brought over`.
- Lead paragraph: counted as in milestones 2 and 3 (`Added` = `added` rows plus `## Added` bullets).
- One table, rows in §3.1's order (steps, board, dispatch, declared workflows, runtime), links `[name.md](name.md)`,
  `Card` as the map's `Source:` line names, the `**Total**` row, then seven rows, one per seam map in §3.2's order,
  each with `am` test file `— (the steps' seam recording, step <step>)`, `Tests` `—`, `Mapped` its replayed cases,
  `Left` its left cases, `Added` 0.
- A paragraph after the table: the seam rows count recorded cases of `tests/scenario/recordings/seams/steps.json`,
  not tests, and are not summed; together they are 271 replayed and 100 left, the recording's 371 cases (milestone
  design §1 l. 16-19), each case `left` with its reason in its map.
- A paragraph naming the earlier maps milestone 4 changed (§3.3) and the table each stays counted in.
- A paragraph on the `left` rows: each of the 66 `left` rows and 100 left cases gives its reason in its map, and none
  names a card of milestone 4 as what is still to come; name the groups the engineer finds (rows held by
  `xarch check --strict`, rows proved by the harness's `ProcessLocks` tests, `test_board.md`'s 29 `brd`-binary
  rows, cases that cannot be driven the same way).
- **The engineer recounts with §6's script and writes what it gives**, not §3's tables, if they differ.

### 4.2 `## Milestone 4: findings` (README)

- After §4.1's section. Lead paragraph as milestone 3's (README l. 833-838), with "Milestone 4" for this milestone's
  own calls: "Milestone 4, the maintainer's call" marks a choice a card of this milestone flagged for the maintainer,
  which landing the milestone settles.
- One bold heading per milestone-4 map that has findings, in §3.1's order then the seam maps, entries numbered 1..N
  through the whole section. Each entry: the finding in short (true to the map's full text), the **same closing as the
  map's entry**, then `[<map>, Finding N](<map>#findings)`.
- The finding counts per map, from the maps today (to recount): `test_worktree` 5, `test_stale_base` 3,
  `test_plan_check` 2, `test_docs_commit` 2, `test_integrate_step` 3, `test_verify` 5, `test_rollup` 1, `test_board` 6,
  `test_fake_board` 2, `test_dispatch` 9, `test_integrate_workflow` 1, `test_state` 2, `test_context` 3,
  `test_checkpoint` 2, `test_compile` 3, `test_walk` 4, `test_engine` 3, `test_cancellation` 1, `test_resume` 2,
  `test_exactly_once` 2, plus the seam maps' findings. A line after the entries names the maps with none
  (`test_bridge.md`, `test_engine_registry.md`, `test_stop_bridge.md` today).
- Findings of the earlier maps changed by milestone 4 (§3.3) that milestone 4 added (for example `test_checkpoints.md`'s
  new ones, `test_locks.md` Finding 4) are gathered here too, under their own bold heading after the seam maps.
- A `### Milestone-wide findings` subsection holds §4.5's controller check.
- Every closing the guard accepts. No entry ends "Closed by card `b71967cd`" unless this card's own diff proves it
  (§4.6 is the only one the author expects).

### 4.3 Milestone-1 findings that said "Milestone 4" (README l. 126-235 and the maps)

Each is changed **in its map and in the README entry together**, same closing in both:

| README entry | Map, finding | New closing |
|---|---|---|
| `test_loader.md` Finding 5 (README l. 138) | `test_loader.md` 5 | ``Closed by card `d0d50a8e`, with card `6eaf7a21`.`` (dispatch and phases loading call the loader) |
| `test_critic_briefs.md` Finding 2 (l. 147) | `test_critic_briefs.md` 2 | `None, by design:` the adapters tier may not import `application/logic/`, so the test keeps the literal and `test_plan_check.py::test_the_marker_is_the_exact_literal_validate_writes` pins the same literal on the logic side (§3.4.2). |
| `test_prompt.md` Finding 1 (l. 182) | `test_prompt.md` 1 | `Milestone 5:` no code of milestone 4 reads through `RepoDocReader`; the walk takes `repo_documents` from its context, and the code that builds a real walk's context fills it (§3.4.3). |
| `test_declared.md` Finding 1 (l. 211) | `test_declared.md` 1 | ``Closed by card `b71967cd`.`` (§4.6) |
| `test_task.md` Finding 1 (l. 224) | `test_task.md` 1 | ``Closed by card `c4d3cf88`, with card `ce03275f`.`` naming the test(s) that prove it — **only after** the engineer confirms a test binds `task()`'s gates from the table the engine builds; see below. |
| `test_integrate.md` Finding 1 (l. 232) | `test_integrate.md` 1 | as above, for the three parts (reserved keys, merge gate binds the integration worktree, `verify` binds the synthetic subtask's `card`), each named by its test. |

Rule for the last two: for each part, find the `unlit` test that fails if the part breaks (read it; a test that sets
the value by hand in its own table does not count). Every part proved → close by the cards named, naming the tests.
A part not proved → add the test in the tier `xarch where` gives (an integration test of `WalkService` over
`walk_rig.py` most likely), and close by card `b71967cd`. If adding it exceeds this card, re-point that part to
`Milestone 5` with its reason; never leave "Milestone 4" as a promise.

Also the milestone-wide entries in the README that name "Milestone 4" (grep §6) get the same treatment.

### 4.4 Every `left` row names its reason and no card of milestone 4

- `test_worktree.md` l. 80, 81, 82, 89, 90, 91: keep the verdict `left` and the `ProcessLocks` test names; the note
  becomes: the lock's keying, layers and waiting are `ProcessLocks`' (proved by the named `HL::` test); the adapter of
  `RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5 (see Finding 3).
  No card is named.
- `test_worktree.md` Finding 3 and `test_stale_base.md` Finding 2 are rewritten true to §3.4.1: the `harness` use case
  is card `5c5fda84`'s; no adapter implements `RepositoryLock` and nothing builds the workflow controller outside the
  tests; closing `Milestone 5.` `test_locks.md` Finding 4 likewise (`Milestone 5.`; it already names "Milestones 4 and
  5" — keep whichever is true after the rewrite, with the harness half credited to `5c5fda84`). README l. 862
  (milestone 3 list) is left as is if it speaks only of the harness use case; if it claims the git lock, correct it the
  same way.
- `test_walk.md:49`: verdict `` `left` `` → `left`.
- The engineer greps every `left` row and every left seam case (the seam maps use their own column layout; read them,
  §6) for `03\.4\.`, an 8-hex card id of milestone 4 (list in §3.1/§3.2, plus `5c5fda84`, `1ef90259`, `bc8bb7ca`,
  `cc440b98`, `6eaf7a21`), "later card", "next card" and "Milestone 4", and rewrites any found as above.

### 4.5 The controller checked against `runs`' needs (S7, milestone design l. 152)

**Call** (the spec author's, for the maintainer to overrule): this card checks and records; it does not add a use case.
A controller use case with no caller and no command is milestone 5's to shape, with `runs` as its first caller.

A `### Milestone-wide findings` entry under §4.2 states, against milestone design §3 l. 76-78:

- "walk a subtask": `WorkflowController.walk_subtask` with `workflow="task"`;
- "run the integrate workflow": the same use case with `workflow="integrate"` (one use case, not two);
- "write a card's status and roll it up": **absent**; the rollup is the step service the walk calls, and
  `BoardModuleBoard` is wired in `bootstrap/` but no use case reaches it from outside the module. Closing:
  `Milestone 5.`

`test_board.md` Finding 2 is re-pointed in the map and its README entry: its closing becomes `Milestone 5.` (it now
names "story S7 or milestone 5"; S7 is this card, which decided milestone 5).

The remaining "Milestone 4, the maintainer's call" entries (§3.4.7) keep that closing, except where the code shows them
closed: `test_dispatch.md` 9 is re-read; if `deps.adopt` has a caller and a test proves adoption across a crash, it
becomes ``Closed by card `6215a331`.`` naming that test.

### 4.6 `LAUNCHER_TIMEOUT` derived from `DEFAULT_TIMEOUT` (closes `test_declared.md` Finding 1)

Observable behaviour: `LAUNCHER_TIMEOUT` equals `timedelta(seconds=DEFAULT_TIMEOUT)` (1800 s today) and follows it if
`DEFAULT_TIMEOUT` changes; `AGENT_TIMEOUT_FLOOR` and `agent_timeout` keep their values. This restores `am`'s
derivation (`am:workflow/task.py:31`); it is not a deviation.

- `unlit/modules/workflow/application/logic/agent_timeout.py`: `LAUNCHER_TIMEOUT: timedelta =
  timedelta(seconds=DEFAULT_TIMEOUT)`, importing `DEFAULT_TIMEOUT` from `unlit.modules.workflow.domain.dispatch`.
  The docstring stays contract only.
- `tests/modules/workflow/application/logic/test_agent_timeout.py` gains
  `test_the_launcher_timeout_is_dispatchs_default_timeout`: `LAUNCHER_TIMEOUT == timedelta(seconds=DEFAULT_TIMEOUT)`.
  The existing `test_the_launcher_timeout_is_thirty_minutes` stays.
- `test_declared.md` Finding 1 and its row 34 (if the row says the two are not tied) updated; closing
  ``Closed by card `b71967cd`.``

### 4.7 `## Not yet brought over` (README)

As milestone 3 did (commit `3b616ff`, README l. 949-967):

- Source table: drop the row `4, workflow`. Test table: drop the row `| 4 | ...`; the row `1, card 03.1.2.1` loses
  `tests/test_fake_board.py` (drop the row if nothing is left); the row `5` loses `tests/test_board.py`. If a part of a
  listed file is still owed (for example the rest of `prompt.py` named by `test_prompt.md`'s findings 1 and 6, or
  `board.py`'s place in row `5`), it moves to the `5, runs` row with a pointer to the finding.
- Add "Milestone 4 brought over:" after "Milestone 3 brought over:", one bullet per `am` source file or group, each
  saying where it went in `unlit/modules/workflow/` (or `harness`) and which maps hold its tests: `steps/{worktree,
  plan_check,docs_commit,integrate,verify,rollup}.py`; `board.py` as `BoardPort`, `BoardModuleBoard` and the fake;
  `dispatch.py`; `workflow/{task,integrate}.py` as `DeclaredWorkflowsService`; `runtime/{state,context,bridge,
  checkpoint,compile,walk,engine}.py` (and `engine_registry`, `stop_bridge` if the maps name them); `harness`'s two
  use cases (`HoldProjectLock`, the launch). The engineer takes each target name from the map's `## Where each name
  went` section, not from memory.

### 4.8 `docs/project/engine-deviations.md`

For each deviation a milestone-4 map names (in a row note or a finding: "deviat", "differs from `am`", "where `am`",
"`am` answered", "unlike `am`") that has no section, add one in the file's style: `## Title`, then **`am`.**,
**`unlit`.**, **Differs from.** (the `am` test or seam case id), **Commit.** (`git log -S` finds it), **Milestone 5.**
(what milestone 5's replay must expect). Not deviations: the design's rename to `unlit` (phase design l. 112-116),
layout changes a map records under "Where each name went", §4.6. The author expects few or none: the milestone's cards
added about twenty sections already. The engineer reports in the commit message which were added, or that none was
missing.

## 5. Tests that prove it

| Test | Tier | Why this tier |
|---|---|---|
| `tests/architecture/test_map_rows_name_real_tests.py` (existing) | architecture (meta) | Proves every non-`left` row of every map, including re-written rows, names tests that exist; reads documents, so it is a meta-test. |
| `tests/architecture/test_findings_name_their_closing.py` (existing) | architecture (meta) | Proves every Findings entry of every map and of `## Milestone 4: findings` ends with an accepted closing. |
| `tests/architecture/test_no_wall_clock.py` (existing) | architecture (meta) | Proves the new test asserts no wall clock. |
| `tests/modules/workflow/application/logic/test_agent_timeout.py::test_the_launcher_timeout_is_dispatchs_default_timeout` (new) | unit (`application/logic/`, per `xarch where`) | A pure value rule between two constants; logic may import domain; no I/O. |
| Any test §4.3 adds for `test_task.md` / `test_integrate.md` Finding 1 | the tier `xarch where` gives its path (integration for a `WalkService` test over fakes) | It proves a binding through the walk, which needs ports (fakes). |

The README tables are checked by §6's recount, not by a test: no meta-test reads counts.

## 6. Commands for the engineer

```bash
cd docs/project/engine-test-map
cat > /tmp/count_m4.py <<'EOF'
import re, sys
from pathlib import Path
def sec(t, n):
    m = re.search(r'^## ' + n + r'\b.*?$(.*?)(?=^## |\Z)', t, re.M | re.S)
    return m.group(1) if m else ''
for f in sys.argv[1:]:
    t = Path(f).read_text()
    rows = [l for l in sec(t, 'Tests').splitlines() if l.startswith('| `') and l.split('|')[2].strip() != 'verdict']
    v = [[c.strip().strip('`') for c in r.split('|')][2] for r in rows]
    added = sum(l.startswith('- ') for l in sec(t, 'Added').splitlines())
    print(f, len(rows), sum(x != 'left' for x in v), v.count('left'), v.count('added') + added,
          len(re.findall(r'^\d+\. ', sec(t, 'Findings'), re.M)))
EOF
python3 /tmp/count_m4.py test_worktree.md test_stale_base.md   # and every other map of §3.1
for f in steps_seam_*.md; do echo "$f $(grep -c '| replayed |' $f) $(grep -c '| left |' $f)"; done
grep -n 'Milestone 4\|Milestones 3 and 4\|Milestones 4 and 5' *.md
grep -n -i 'deviat\|differs\|where `am`' test_*.md steps_seam_*.md
grep -n '^## ' ../engine-deviations.md
```

The script lives outside the worktree (`/tmp`), so nothing is committed; per map it prints Tests, Mapped, Left, Added
and the number of findings.

## 7. Out of scope

- Building the `RepositoryLock` adapter, the bootstrap wiring of the `WorkflowController`, a rollup use case, or the
  `repo_documents` read: milestone 5 (§4.4, §4.5, §4.3).
- Changing any map row's verdict from `left` to a mapped verdict by writing new tests, except §4.3's last-resort test.
- The `/audit` of the integrate branch (milestone design §9 call 8): the session that shepherds the run does it.
- `tests/scenario/` (frozen) and the `am` pin (read only).

## 8. Acceptance

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green.
- `grep -rn '03\.4\.' docs/project/engine-test-map/` prints only `Source:` lines, the `Card` column of README tables,
  and `Closed by card` closings.
- `grep -n 'Milestone 4' docs/project/engine-test-map/*.md` prints only "Milestone 4, the maintainer's call" closings,
  the section headings and table text of §4.1/§4.2, and "Milestone 4 brought over:".
- README numbers equal the recount; seam rows total 371 = 271 + 100.

---

# 03.4.7.1 The test map of milestone 4, checked against what was built: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gather milestone 4's test map into `docs/project/engine-test-map/README.md` (one counted table, one numbered
findings list, the controller checked against `runs`' needs), settle every "Milestone 4" promise against the code, and
derive `LAUNCHER_TIMEOUT` from `DEFAULT_TIMEOUT`.

**Architecture:** Six tasks. Tasks 1 and 2 change code or tests (the timeout derivation; three walk tests that settle
binding promises) and the map rows those tests prove. Tasks 3 and 4 correct the maps and the README's earlier entries
so that every finding tells the truth about the code. Task 5 writes the README's two milestone-4 sections from the
corrected maps. Task 6 rewrites `## Not yet brought over`, checks the deviations file and runs the acceptance greps
and the gates. Each Markdown edit is a small Python script with exact old and new text that asserts the old text is
there once (that assertion is the RED for a docs step: it fails if the map drifted from what this plan read).

**Tech Stack:** Python 3.13, pytest, `uv`; Markdown; `python3` for the edit scripts and the count script;
`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/03-4-7-1-docs-the-test-b71967cd.md` (above, verbatim).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are never edited.
- Never loosen a profile, guard, gate or existing test.
- A Findings entry's last sentence (trailing links stripped) must fullmatch the guard's `_CLOSING`:
  ``Closed by card `<8 hex>` ``, `Closed by ...(engine-deviations.md...)`, `Milestone 3|4|5` or
  `Milestones N and M`, `Milestone <n>, the maintainer's call`, `None, by design`, each followed by end, `.`, `,`,
  `:`, `;` or ` (` and more text. Two cards: ``Closed by card `aaaaaaaa`, with card `bbbbbbbb`.``
- No `left` row and no Findings entry names a card of milestone 4 (or `03.4.`, "S6", "later card", "next card",
  "Milestone 4") as what is still to come; "Milestone 4, the maintainer's call" stays only where §3.4.7 keeps it.
- README entries are numbered on through `## Milestone 4: findings` (1 to 71), not restarted per map; the
  milestone-wide subsection is numbered from 1.
- Run `uv run xarch where <path>` before creating or changing a test file.
- Write what the code says. Where this plan and the code disagree, the code wins and the text is corrected.

## Corrections to the spec found while planning

Each was checked against the code at `1463677`; re-check before you write (the step that uses it says how).

1. **`Added` undercounts three maps.** `test_rollup.md`, `test_board.md` and `test_fake_board.md` list their added
   tests as a table under `## Added` (`| added | ... |`), which spec §6's script does not read (it counts `- `
   bullets only). Their `Added` is 7, 17 and 18, not 0; the milestone total is 135, not 93. Task 5's count script
   reads all three forms.
2. **`test_dispatch.md` Findings 6 and 7 are closed falsely.** No adapter implements `RecordedRuns` or `PhaseJournal`:
   `unlit/modules/workflow/adapters/runstore_journal.py` (`RunstoreJournal`) has `record_phase`, `record_subtask`
   and `save_checkpoint`, but no `record_attempt` and no `read`; the walk rig hands the runner `Mock(spec=PhaseJournal)`
   and a `FakeRecordedRuns`. Both are re-pointed to `Milestone 5` (Task 4).
3. **`test_dispatch.md` Finding 9** is closed by two cards: the agent tool of `WorkflowCompiler` calls `adopt` on a
   resume that carries a floor (`unlit/modules/workflow/adapters/workflow_compiler.py:123-128`, commit `76c4988`, card
   `5334e07d`), and card `6215a331`'s walk tests prove the adoption across a crash. Closing:
   ``Closed by card `5334e07d`, with card `6215a331`.`` (Task 4).
4. **`test_verify.md` rows `:867` and `:895` name a milestone-4 story** ("the walk (arguments) card of S6") as what is
   to come, which §4.4's grep list misses. No test shows the walk binding the Explore result into `verify`: the walk
   rig's Explore result names only `full_suite`, and `verify` runs only `typecheck` and `lint` from it. Task 2 adds
   the walk tests that prove it, and the rows become `reshaped`. This flips two `left` rows by writing tests, which
   spec §7 excludes except for §4.3's last resort; it is the same case as §4.3's (a "Milestone 4" promise that only
   a test can settle), so the plan treats it as such and records it here for the maintainer.
5. **Two milestone-1 rows flip too**, so milestone 1's table changes: `test_declared.md` row `:34` (§4.6: the test
   the card adds is exactly what `am`'s test checks) and `test_integrate.md` row `:195` (§4.3's last-resort test).
   Milestone 1's rows become `test_declared.md` 10 / 8 / 2 / 5 and `test_integrate.md` 10 / 7 / 3 / 0, and its total
   652 / 631 / 21 / 45; the paragraph under that table that says the binding "milestone 4's story S6 brings" is
   rewritten (Task 2).
6. **`test_locks.md` Finding 4 is outside `## Findings`.** It sits after the last row of `## Tests` (lines 64-66), so
   the closing guard never read it. Task 4 moves it into `## Findings` and rewrites it.
7. **README milestone-2 entry 45 disagrees with its map.** `test_checkpoints.md` Finding 1 now reads "None, by
   design" (the store's checkpoint write goes through `RunJournal.save_checkpoint`); README entry 45 still says
   "Milestone 5". Task 3 gathers the map's text.
8. **Three more stale notes**: `test_checkpoint.md:44` says "03.4.6.4's"; `test_stale_base.md:27` (Where each name
   went) says the adapter "is card `5c5fda84`'s"; `test_dispatch.md:189` and `:191` point at "(Finding 9)" for the
   bridge's cancel, which is Finding 8. Task 4 fixes them.
9. **Acceptance grep for `Milestone 4`** (spec §8) will also print the lead paragraphs of milestone 2's and milestone
   3's findings (README, the closing vocabulary of those milestones). They describe those milestones' lists, are
   history, and stay.

## Review Focus

1. **A README closing that differs from its map's** after the re-points (`test_dispatch.md` 6, 7, 9, `test_board.md`
   2, `test_worktree.md` 3, `test_stale_base.md` 2, `test_locks.md` 4): Task 5 Step 5 runs a script that compares
   every milestone-4 entry's closing with its map's finding's closing.
2. **The "have no findings" line glued to the last entry** (no blank line), so the guard reads it as entry 71's last
   sentence and fails: the block keeps a blank line; Task 5 Step 5 runs `test_findings_name_their_closing.py`.
3. **A `left` row or finding that still promises milestone-4 work in other words** ("S6", "story S", "this
   milestone", a milestone-4 card id): Task 6 Step 4 greps every map for each.
4. **Milestone 1's total left stale after the row flips** (652 / 629 / 23 / 45 instead of 652 / 631 / 21 / 45): Task 2
   Step 9 asserts the new line.
5. **A characterisation test that cannot fail** (the three walk tests and the timeout test pass on today's code):
   each is run once against a deliberate mutation of the code it pins and must fail there (Task 1 Step 2, Task 2
   Steps 3 and 6), then the mutation is reverted with `git checkout --`.

---

### Task 1: `LAUNCHER_TIMEOUT` is derived from `DEFAULT_TIMEOUT`

**Files:**
- Modify: `unlit/modules/workflow/application/logic/agent_timeout.py:1-8`
- Test: `tests/modules/workflow/application/logic/test_agent_timeout.py`
- Modify (docs): `docs/project/engine-test-map/test_declared.md` (Source line, Finding 1, row `:34`),
  `docs/project/engine-test-map/README.md` (milestone 1 table row of `test_declared.md`, entry 46)

**Interfaces:**
- Consumes: `unlit.modules.workflow.domain.dispatch.DEFAULT_TIMEOUT: float` (1800.0).
- Produces: `LAUNCHER_TIMEOUT: timedelta == timedelta(seconds=DEFAULT_TIMEOUT)`; `AGENT_TIMEOUT_FLOOR` and
  `agent_timeout(minutes: int) -> timedelta` unchanged. Task 2 Step 9 edits the same README table and expects this
  task's `test_declared.md` row there.

- [ ] **Step 1: Check the tier and write the test**

Run: `uv run xarch where tests/modules/workflow/application/logic/test_agent_timeout.py`
Expected: `kind: test, unit tier`; `may import: its own module's application/logic/ and domain/, kernel/, kernel/logic/`.

In `tests/modules/workflow/application/logic/test_agent_timeout.py`, replace the import block

```python
from unlit.modules.workflow.application.logic.agent_timeout import AGENT_TIMEOUT_FLOOR, LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN
```

with

```python
from unlit.modules.workflow.application.logic.agent_timeout import AGENT_TIMEOUT_FLOOR, LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN
```

and add, right after `test_the_launcher_timeout_is_thirty_minutes`:

```python


def test_the_launcher_timeout_is_dispatchs_default_timeout():
    assert LAUNCHER_TIMEOUT == timedelta(seconds=DEFAULT_TIMEOUT)
```

- [ ] **Step 2: Run it against a changed `DEFAULT_TIMEOUT` to see it fail (RED)**

Today both are 1800 s, so the test passes on the unchanged tree; what it must catch is the two drifting apart.

```bash
sed -i 's/^DEFAULT_TIMEOUT = 1800.0$/DEFAULT_TIMEOUT = 1801.0/' unlit/modules/workflow/domain/dispatch.py
grep -c '^DEFAULT_TIMEOUT = 1801.0$' unlit/modules/workflow/domain/dispatch.py
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_agent_timeout.py::test_the_launcher_timeout_is_dispatchs_default_timeout
```

Expected: the `grep` prints `1`; the test FAILS with `assert datetime.timedelta(seconds=1800) == datetime.timedelta(seconds=1801)`.
Leave the mutation in place for Step 4.

- [ ] **Step 3: Derive the constant**

Replace the head of `unlit/modules/workflow/application/logic/agent_timeout.py`

```python
from datetime import timedelta

from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

LAUNCHER_TIMEOUT: timedelta = timedelta(seconds=1800)
"""How long the launcher lets one agent process run."""
```

with

```python
from datetime import timedelta

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

LAUNCHER_TIMEOUT: timedelta = timedelta(seconds=DEFAULT_TIMEOUT)
"""How long the launcher lets one agent process run: dispatch's `DEFAULT_TIMEOUT`."""
```

- [ ] **Step 4: Run with the mutation (the constant now follows), then revert it (GREEN)**

```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_agent_timeout.py
```

Expected: `test_the_launcher_timeout_is_dispatchs_default_timeout` PASSES; `test_the_launcher_timeout_is_thirty_minutes`
and `test_the_floor_is_the_launcher_timeout_plus_the_one_margin` FAIL (they pin 1800 s and 2100 s, and the constant
now follows the mutated 1801 s). That is the derivation working. Now revert:

```bash
git checkout -- unlit/modules/workflow/domain/dispatch.py
git diff --stat unlit/modules/workflow/domain/dispatch.py
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_agent_timeout.py tests/modules/workflow/application/services/test_declared_workflows_service.py
```

Expected: the `git diff --stat` prints nothing; all tests PASS.

- [ ] **Step 5: Correct `test_declared.md` and the README (docs RED, then GREEN)**

Write `/tmp/t1_docs.py`:

```python
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")


def swap(name: str, old: str, new: str) -> None:
    path = MAPS / name
    text = path.read_text()
    assert text.count(old) == 1, f"{name}: expected the old text once, found {text.count(old)}:\n{old}"
    path.write_text(text.replace(old, new))


swap("test_declared.md",
     "`src/agent_manager/workflow/integrate.py`. Cards `a7d41c09`, `6eaf7a21`.",
     "`src/agent_manager/workflow/integrate.py`. Cards `a7d41c09`, `6eaf7a21`, `b71967cd`.")
swap("test_declared.md",
     """1. **`LAUNCHER_TIMEOUT` is declared, not derived.** It is `timedelta(seconds=1800)` in
   `unlit/modules/workflow/application/logic/agent_timeout.py`, not `timedelta(seconds=dispatch.DEFAULT_TIMEOUT)`:
   dispatch's `DEFAULT_TIMEOUT` is not in this card's base, and no test proves the two agree (row 34). Milestone 4: the
   first card whose base holds both, at the latest card `b71967cd` (03.4.7.1).""",
     """1. **`LAUNCHER_TIMEOUT` is derived from dispatch's `DEFAULT_TIMEOUT`.** It was declared as
   `timedelta(seconds=1800)` in `unlit/modules/workflow/application/logic/agent_timeout.py`, because dispatch's
   `DEFAULT_TIMEOUT` was not in card `6eaf7a21`'s base; it is now `timedelta(seconds=DEFAULT_TIMEOUT)`, as in `am`, and
   `L::test_the_launcher_timeout_is_dispatchs_default_timeout` proves the two agree (row 34). Closed by card
   `b71967cd`.""")
swap("test_declared.md",
     "| `test_launcher_timeout_is_the_dispatch_default:34` | left | `L::test_the_launcher_timeout_is_thirty_minutes` | the thirty minutes are proved; the dispatch half is not in this card's base (Finding 1) |",
     "| `test_launcher_timeout_is_the_dispatch_default:34` | reshaped | `L::test_the_launcher_timeout_is_dispatchs_default_timeout` and `L::test_the_launcher_timeout_is_thirty_minutes` | the constant is derived from `DEFAULT_TIMEOUT` and the thirty minutes are pinned (Finding 1) |")
swap("README.md",
     "| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09`, `6eaf7a21` | 10 | 7 | 3 | 5 |",
     "| [test_declared.md](test_declared.md) | `tests/workflow/test_declared.py` | `a7d41c09`, `6eaf7a21`, `b71967cd` | 10 | 8 | 2 | 5 |")
swap("README.md",
     """46. `LAUNCHER_TIMEOUT` is declared as 1800 s, not derived from dispatch's `DEFAULT_TIMEOUT`, which is not in card
    `6eaf7a21`'s base, and no test proves the two agree. Milestone 4: the first card whose base holds both, at the
    latest card `b71967cd` (03.4.7.1). [test_declared.md, Finding 1](test_declared.md#findings)""",
     """46. `LAUNCHER_TIMEOUT` was declared as 1800 s; it is now derived from dispatch's `DEFAULT_TIMEOUT`, and
    `tests/modules/workflow/application/logic/test_agent_timeout.py::test_the_launcher_timeout_is_dispatchs_default_timeout`
    proves the two agree. Closed by card `b71967cd`. [test_declared.md, Finding 1](test_declared.md#findings)""")
```

Run it (from the worktree root): `python3 /tmp/t1_docs.py`
Expected: no output. If an assertion fires, the map no longer holds the text this plan read: open the file, copy the
current text into the script's `old`, keep the `new`, and rerun.

Then:

```bash
python3 /tmp/count_m4.py docs/project/engine-test-map/test_declared.md
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py
```

`/tmp/count_m4.py` is written in Task 5 Step 1; if it does not exist yet, write it now from there. Expected:
`test_declared.md tests=10 mapped=8 left=2 added=5 ...`; both meta-tests PASS. (The milestone 1 total line is updated
in Task 2 Step 9, after the second flip.)

- [ ] **Step 6: Gates and commit**

```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add unlit/modules/workflow/application/logic/agent_timeout.py tests/modules/workflow/application/logic/test_agent_timeout.py docs/project/engine-test-map/test_declared.md docs/project/engine-test-map/README.md
git commit -m "fix(workflow): LAUNCHER_TIMEOUT is dispatch's DEFAULT_TIMEOUT; close test_declared.md Finding 1 (card b71967cd)"
```

Expected: all green before the commit. Milestone 1's total line still reads 652 / 629 / 23 / 45 until Task 2 Step 9
flips the second row; no meta-test reads counts.

---

### Task 2: the walk binds `explore` into `verify` and runs `integrate`'s `verify` as the walked card

**Files:**
- Test: `tests/modules/workflow/application/test_walk_task.py` (new test and constant)
- Test: `tests/modules/workflow/application/test_walk_integrate.py` (new test)
- Modify (docs): `docs/project/engine-test-map/test_verify.md` (Source line, rows `:867`, `:895`),
  `docs/project/engine-test-map/test_integrate.md` (Source line, rows `:84`, `:153`, `:162`, `:195`, Finding 1),
  `docs/project/engine-test-map/test_task.md` (row `:467`, Finding 1),
  `docs/project/engine-test-map/README.md` (milestone 1 rows of `test_integrate.md`, the total, the paragraph after
  the table, entries 49 and 51)

**Interfaces:**
- Consumes: `tests.modules.workflow.walk_rig`: `Rig(results=..., ...)`, `Rig.walk(**changes) -> Walked`,
  `Rig.runner: FakeCommandRunner` whose `calls` is `list[tuple[list[str], str, dict[str, str] | None]]`, `COMMANDS`,
  `SUMMARY`, `CARD_ID`, `RUN` (`RunPlace("run-1", ...)`), `INTEGRATE_CONTEXT`;
  `tests.modules.workflow.application.services.worktree_answers.WT` (`"/abs/wt"`);
  `unlit.modules.workflow.domain.results.ExploreResult`, `Verification`.
- Produces: `tests/modules/workflow/application/test_walk_task.py::test_verify_runs_the_cards_commands_then_the_explore_phases_own`
  and `tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card`,
  named by Task 5's README entries and by the maps below.

- [ ] **Step 1: Check the tier**

```bash
uv run xarch where tests/modules/workflow/application/test_walk_task.py
uv run xarch where tests/modules/workflow/application/test_walk_integrate.py
```

Expected for both: `kind: test, integration tier`; `may import: its own module's application/controller.py,
application/services/, application/logic/, domain/, application/ports/ and contract/, kernel/, kernel/logic/`;
`fakes: may import tests/fakes/`.

- [ ] **Step 2: Write the `explore` test**

In `tests/modules/workflow/application/test_walk_task.py`, replace

```python
from tests.modules.workflow.walk_rig import (
    CARD_ID,
    NOW,
    STORY,
    TASK_AGENT_PHASES,
```

with

```python
from tests.modules.workflow.walk_rig import (
    CARD_ID,
    COMMANDS,
    NOW,
    STORY,
    SUMMARY,
    TASK_AGENT_PHASES,
```

replace

```python
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN
```

with

```python
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN
from unlit.modules.workflow.domain.results import ExploreResult, Verification
```

replace

```python
BROKEN_REFS = GitError("fatal: not a git repository", argv=list(REFS), exit_code=128)
```

with

```python
BROKEN_REFS = GitError("fatal: not a git repository", argv=list(REFS), exit_code=128)
LINTED = ExploreResult(
    refused=False,
    reason=None,
    summary=SUMMARY,
    verification=Verification(full_suite=list(COMMANDS), typecheck="uv run mypy", lint=["uv run ruff check"]),
).model_dump_json()
```

and add, right after `test_a_task_walk_runs_every_phase_in_order_and_ends_done`:

```python


def test_verify_runs_the_cards_commands_then_the_explore_phases_own():
    rig = Rig(results={"explorer": [LINTED]})

    walked = rig.walk()

    assert (walked.summary.status, [argv for argv, _, _ in rig.runner.calls]) == (
        "done", [["uv", "run", "pytest", "-q"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]])
```

- [ ] **Step 3: Run it, then against a `verify` that drops the Explore result (RED)**

```bash
timeout 300 uv run pytest -q "tests/modules/workflow/application/test_walk_task.py::test_verify_runs_the_cards_commands_then_the_explore_phases_own"
sed -i 's/plan_explore_commands(explore)/plan_explore_commands(None)/' unlit/modules/workflow/application/services/verify.py
grep -c 'plan_explore_commands(None)' unlit/modules/workflow/application/services/verify.py
timeout 300 uv run pytest -q "tests/modules/workflow/application/test_walk_task.py::test_verify_runs_the_cards_commands_then_the_explore_phases_own"
git checkout -- unlit/modules/workflow/application/services/verify.py
git diff --stat unlit/
```

Expected: first run PASSES (the walk already binds `explore`; this test pins it); the `grep` prints `1`; the second run
FAILS with the list holding only `['uv', 'run', 'pytest', '-q']`; the `git diff --stat` prints nothing.

- [ ] **Step 4: Write the `integrate` test**

In `tests/modules/workflow/application/test_walk_integrate.py`, replace

```python
def test_a_clean_integration_runs_its_suite_in_the_worktree():
```

with

```python
def test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card():
    rig = Rig()

    walked = rig.walk(workflow="integrate", extra_context=INTEGRATE_CONTEXT)

    overlay = {"UNLIT_RUN_ID": RUN.run_id, "UNLIT_CARD_ID": CARD_ID}
    assert (walked.summary.status, rig.runner.calls) == ("done", [(["uv", "run", "pytest", "-q"], WT, overlay)])


def test_a_clean_integration_runs_its_suite_in_the_worktree():
```

(`CARD_ID`, `INTEGRATE_CONTEXT`, `RUN`, `Rig` and `WT` are already imported by that file.)

- [ ] **Step 5: Run it**

```bash
timeout 300 uv run pytest -q "tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card"
```

Expected: PASS.

- [ ] **Step 6: Run it against a `verify` that drops the card (RED), then revert**

```bash
sed -i 's/id_overlay(run_id, card)/id_overlay(run_id, None)/' unlit/modules/workflow/application/services/verify.py
grep -c 'id_overlay(run_id, None)' unlit/modules/workflow/application/services/verify.py
timeout 300 uv run pytest -q "tests/modules/workflow/application/test_walk_integrate.py::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card"
git checkout -- unlit/modules/workflow/application/services/verify.py
git diff --stat unlit/
timeout 300 uv run pytest -q tests/modules/workflow/application/test_walk_integrate.py tests/modules/workflow/application/test_walk_task.py
```

Expected: `grep` prints `1`; the mutated run FAILS (the overlay holds only `UNLIT_RUN_ID`); `git diff --stat` prints
nothing; the last run PASSES.

- [ ] **Step 7: Correct `test_verify.md`, `test_integrate.md` and `test_task.md`**

Write `/tmp/t2_maps.py`:

```python
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")
WALK_TASK = "tests/modules/workflow/application/test_walk_task.py"
WALK_INTEGRATE = "tests/modules/workflow/application/test_walk_integrate.py"
WALK_SUBTASK = "tests/modules/workflow/application/test_walk_subtask.py"


def swap(name: str, old: str, new: str) -> None:
    path = MAPS / name
    text = path.read_text()
    assert text.count(old) == 1, f"{name}: expected the old text once, found {text.count(old)}:\n{old}"
    path.write_text(text.replace(old, new))


swap("test_verify.md",
     "Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Cards `b17113d5` and `4ecbfcef`.",
     "Source: `am` at `74cc2a0`, `tests/steps/test_verify.py`. Cards `b17113d5`, `4ecbfcef` and `b71967cd`.")
swap("test_verify.md",
     "| `test_the_engine_binds_the_real_explore_dump_into_the_run:867` | left | — | the binding of `explore` is the walk (arguments) card of S6; the `run_suite` half: `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_the_real_explore_dump_into_the_run]` |",
     f"| `test_the_engine_binds_the_real_explore_dump_into_the_run:867` | reshaped | `{WALK_TASK}::test_verify_runs_the_cards_commands_then_the_explore_phases_own` and `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_the_real_explore_dump_into_the_run]` | a whole `task` walk binds the Explore result into `verify`, which runs its typecheck and lint after the card's commands; the `run_suite` half is the recorded case |")
swap("test_verify.md",
     "| `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase:895` | left | — | the binding of `explore` is the walk (arguments) card of S6; the `run_suite` half: `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase]` |",
     f"| `test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase:895` | reshaped | `{WALK_INTEGRATE}::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` and `S::test_each_run_suite_case_answers_what_am_recorded[verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase]` | a whole `integrate` walk, which has no `explore` phase, runs only the card's commands; the `run_suite` half is the recorded case |")

swap("test_integrate.md",
     "Cards `a7d41c09`, `6eaf7a21`. `am`'s `tests/steps/test_integrate.py` is mapped in",
     "Cards `a7d41c09`, `6eaf7a21`, `b71967cd`. `am`'s `tests/steps/test_integrate.py` is mapped in")
swap("test_integrate.md",
     "| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | `I::test_no_resolve_input_is_produced_by_another_phase` | the producer half is proved; the reserved-key half needs the runtime (Finding 1) |",
     "| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | `I::test_no_resolve_input_is_produced_by_another_phase` | the producer half is proved; the reserved-key half is proved through the walk, not key by key (Finding 1) |")
swap("test_integrate.md",
     "| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | — | needs the runtime's binding (Finding 1) |",
     f"| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | `{WALK_INTEGRATE}::test_walk_integrate[a resolver that finishes the merge ends done and verify runs in the worktree]` | proved through a whole walk, not gate by gate (Finding 1) |")
swap("test_integrate.md",
     "| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | — | needs the runtime's binding (Finding 1) |",
     f"| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | `{WALK_INTEGRATE}::test_walk_integrate[a resolved claim without a finished merge is refused by the gate]` | proved through a whole walk whose git answers only in the integration worktree; there is no `git_runner` parameter to bind (Finding 1) |")
swap("test_integrate.md",
     "| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | left | — | needs the runtime's binding (Finding 1) |",
     f"| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | reshaped | `{WALK_INTEGRATE}::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` | through a whole `integrate` walk: `verify` runs with the walked card's id and the run's id (Finding 1) |")
swap("test_integrate.md",
     """1. **Binding is not proved** (rows 84, 153, 162, 195): that `resolve`'s inputs are no context key the engine reserves,
   that every gate binds every required parameter, that the merge gate binds the integration worktree, and that
   `verify` binds the synthetic subtask's `card` need the runtime's `RESERVED_CONTEXT_KEYS`, `bind_arguments`,
   `gate_values` and `subtask_context`. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).""",
     f"""1. **Binding is proved through the walk** (rows 84, 153, 162, 195). A whole `integrate` walk on the real engine
   binds every step and gate from the table the engine builds:
   `{WALK_INTEGRATE}::test_walk_integrate[a resolver that finishes the merge ends done and verify runs in the worktree]`
   ends `done`, so every gate bound its parameters and the extra context's `merge_tip` and `conflict_files` are no
   reserved key (`{WALK_SUBTASK}::test_walk_subtask[a reserved extra key is refused]` shows a reserved one is
   refused); `{WALK_INTEGRATE}::test_walk_integrate[a resolved claim without a finished merge is refused by the gate]`
   answers the merge gate's git questions in the integration worktree only, so the gate binds that worktree; and
   `{WALK_INTEGRATE}::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` proves `verify` runs
   as the walked card. Rows 84, 153 and 162 stay `left`: the walk proves them in part, not key by key or gate by
   gate. Closed by card `b71967cd`.""")

swap("test_task.md",
     "| `test_every_gate_binds_every_parameter_against_real_results:467` | left | — | needs the runtime's binding (Finding 1) |",
     f"| `test_every_gate_binds_every_parameter_against_real_results:467` | left | `{WALK_TASK}::test_a_task_walk_runs_every_phase_in_order_and_ends_done` | proved through a whole walk, not gate by gate (Finding 1) |")
swap("test_task.md",
     """1. **Binding is not proved.** The verdict rows (479 to 575) call each gate with the arguments a table the test writes
   out holds, by parameter name; row 467 is left. No test proves that the runtime's table holds every parameter
   `task()`'s gates take. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).""",
     f"""1. **Binding is proved through the walk.** The verdict rows (479 to 575) call each gate with the arguments a table
   the test writes out holds, by parameter name; row 467 is left. That the table the engine builds (`subtask_context`,
   the caller's extra context and the phase results, through `gate_values` and `bind_arguments`) holds every parameter
   `task()`'s gates take is proved by a whole walk:
   `{WALK_TASK}::test_a_task_walk_runs_every_phase_in_order_and_ends_done` runs every gate of `task()` on the real
   engine, and a gate parameter the table lacks would end the walk short of `done`. Closed by card `c4d3cf88`, with
   card `ce03275f`.""")
```

Before running it, check the row texts it expects (RED: each `grep -c` prints `1`):

```bash
cd docs/project/engine-test-map
grep -c 'the binding of `explore` is the walk (arguments) card of S6' test_verify.md      # expect 2
grep -c 'needs the runtime' test_integrate.md test_task.md                                 # expect 4 and 1
cd -
python3 /tmp/t2_maps.py
cd docs/project/engine-test-map
grep -c 'S6' test_verify.md                       # expect 0
grep -c 'needs the runtime' test_integrate.md test_task.md   # expect 0 and 0
python3 /tmp/count_m4.py test_verify.md test_integrate.md test_task.md
cd -
```

Expected after: `test_verify.md tests=87 mapped=87 left=0 added=17 ...`, `test_integrate.md tests=10 mapped=7 left=3
added=0 ...`, `test_task.md tests=30 mapped=29 left=1 added=0 ...`.

- [ ] **Step 8: Run the meta-tests**

```bash
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py
```

Expected: PASS (every new reference names a test that exists; both rewritten findings end in a closing).

- [ ] **Step 9: Milestone 1's table, its paragraph and entries 49 and 51**

Write `/tmp/t2_readme.py`:

```python
from pathlib import Path

README = Path("docs/project/engine-test-map/README.md")
WALK_TASK = "tests/modules/workflow/application/test_walk_task.py"
WALK_INTEGRATE = "tests/modules/workflow/application/test_walk_integrate.py"


def swap(old: str, new: str) -> None:
    text = README.read_text()
    assert text.count(old) == 1, f"expected the old text once, found {text.count(old)}:\n{old}"
    README.write_text(text.replace(old, new))


swap("| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09`, `6eaf7a21` | 10 | 6 | 4 | 0 |",
     "| [test_integrate.md](test_integrate.md) | `tests/workflow/test_integrate.py` | `a7d41c09`, `6eaf7a21`, `b71967cd` | 10 | 7 | 3 | 0 |")
swap("| **Total** | | | 652 | 629 | 23 | 45 |",
     "| **Total** | | | 652 | 631 | 21 | 45 |")
swap("""`test_declared.md`, `test_integrate.md` and `test_task.md` are mapped by card `6eaf7a21`, which builds the declared
workflows in `DeclaredWorkflowsService`. What they leave is the binding of gates, steps and context keys by the
runtime, which milestone 4's story S6 brings; the dispatch half of the launcher timeout; and two source scans, one held
by `xarch check --strict` and one made moot by construction.""",
     """`test_declared.md`, `test_integrate.md` and `test_task.md` are mapped by card `6eaf7a21`, which builds the declared
workflows in `DeclaredWorkflowsService`; card `b71967cd` maps two more of their rows, the launcher timeout and the
card `verify` binds. What they leave is four binding rows that whole walks prove only in part (`test_task.md` and
`test_integrate.md`, Findings 1), and two source scans, one held by `xarch check --strict` and one made moot by
construction.""")
swap("""49. No test proves that the runtime's table holds every parameter `task()`'s gates take: the verdict tests bind from
    the test's own table. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).
    [test_task.md, Finding 1](test_task.md#findings)""",
     f"""49. That the table the engine builds holds every parameter `task()`'s gates take is proved by a whole walk, which
    binds every gate from it and ends done (`{WALK_TASK}::test_a_task_walk_runs_every_phase_in_order_and_ends_done`).
    Closed by card `c4d3cf88`, with card `ce03275f`. [test_task.md, Finding 1](test_task.md#findings)""")
swap("""51. Reserved context keys, the merge gate binding the integration worktree, and `verify` binding the synthetic
    subtask's `card` are not proved. Milestone 4, cards `c4d3cf88` (03.4.6.3) and `ce03275f` (03.4.6.4).
    [test_integrate.md, Finding 1](test_integrate.md#findings)""",
     f"""51. That `resolve`'s inputs are no reserved key, that every gate binds, that the merge gate binds the integration
    worktree and that `verify` runs as the walked card are proved through whole `integrate` walks, the last by
    `{WALK_INTEGRATE}::test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card`. Closed by card
    `b71967cd`. [test_integrate.md, Finding 1](test_integrate.md#findings)""")
```

```bash
grep -c '^| \*\*Total\*\* | | | 652 | 629 | 23 | 45 |$' docs/project/engine-test-map/README.md   # expect 1 (RED)
python3 /tmp/t2_readme.py
grep -c '^| \*\*Total\*\* | | | 652 | 631 | 21 | 45 |$' docs/project/engine-test-map/README.md   # expect 1 (GREEN)
grep -n 'story S6 brings\|Milestone 4, cards' docs/project/engine-test-map/README.md             # expect nothing
```

- [ ] **Step 10: Gates and commit**

```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_integrate.py docs/project/engine-test-map/test_verify.md docs/project/engine-test-map/test_integrate.md docs/project/engine-test-map/test_task.md docs/project/engine-test-map/README.md
git commit -m "test(workflow): the walk binds explore into verify and runs integrate's verify as the walked card; close the binding findings (card b71967cd)"
```

---

### Task 3: milestone 1's "Milestone 4" findings re-pointed, and milestone 2's entry 45 gathered again

**Files:**
- Modify: `docs/project/engine-test-map/test_loader.md` (Finding 5), `test_critic_briefs.md` (Finding 2),
  `test_prompt.md` (Finding 1), `README.md` (entries 19, 22, 33, 45)

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces: the maps' closings that Task 6's acceptance greps check.

- [ ] **Step 1: Check the facts the new text states**

```bash
grep -n 'roles: RoleFiles' unlit/modules/workflow/application/services/agent_runner.py
grep -n 'def check' unlit/modules/workflow/application/services/declared_workflows_service.py
grep -n 'def test_the_marker_is_the_exact_literal_validate_writes' tests/modules/workflow/application/logic/test_plan_check.py
uv run xarch where tests/modules/workflow/adapters/test_critic_briefs.py | grep 'may import'
grep -rn 'RepoDocReader\|repo_documents' unlit --include=*.py | grep -v 'ports/repo_doc_reader.py\|adapters/local_repo_doc_reader.py'
```

Expected: `agent_runner.py` takes `roles: RoleFiles`; `DeclaredWorkflowsService.check` exists; the marker test exists;
the adapters test may import its own module's `adapters/`, `application/ports/` and `domain/` only (no
`application/logic/`); `repo_documents` is read only in `application/logic/prompt.py` (and `domain/prompt.py`), no
caller of `RepoDocReader` outside its own files. If any differs, write what the output shows.

- [ ] **Step 2: Write and run the edit script (RED is its assertions)**

Write `/tmp/t3.py`:

```python
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")


def swap(name: str, old: str, new: str) -> None:
    path = MAPS / name
    text = path.read_text()
    assert text.count(old) == 1, f"{name}: expected the old text once, found {text.count(old)}:\n{old}"
    path.write_text(text.replace(old, new))


swap("test_loader.md",
     """   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.
   Milestones 3 and 4.""",
     """   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.
   `harness/claude.py` came over in milestone 3; `dispatch.py` reads the role files through `RoleFiles` in
   `AgentRunnerService`, and `workflow/phases.py`'s loading is `DeclaredWorkflowsService.check`. Closed by card
   `d0d50a8e`, with card `6eaf7a21`.""")
swap("test_critic_briefs.md",
     """   over with milestone 4 (the plan check step). Until then `C` holds `"<!-- task-pipeline: validated -->"` as a module
   constant; the milestone that brings `plan_check` should make the test import it. Milestone 4.""",
     """   over with milestone 4 (the plan check step). `C` holds `"<!-- task-pipeline: validated -->"` as a module constant:
   `plan_check` came over as `application/logic/plan_check.py`, but `C` is a unit test of `adapters/`, which may not
   import `application/logic/`, so it keeps the literal, and
   `tests/modules/workflow/application/logic/test_plan_check.py::test_the_marker_is_the_exact_literal_validate_writes`
   pins the same literal where it is defined. None, by design.""")
swap("test_prompt.md",
     """   No caller fills that key yet: `dispatch`, milestone 4, must call the port, and only for a phase that declares
   `repo_docs` (`am` read lazily). Until then no `unlit` test proves the read and the formatting together, and the
   port's integration test proves the fake only. A context that lacks `repo_documents` now fails naming that key,
   where `am` failed naming `repo_dir` when there was no worktree. Milestone 4.""",
     """   No caller fills that key: no code of milestone 4 reads through `RepoDocReader`, and the walk takes
   `repo_documents` from the context it is given (the walk tests hand it in). Whoever builds a real walk's context must
   call the port, and only for a phase that declares `repo_docs` (`am` read lazily). Until then no `unlit` test proves
   the read and the formatting together, and the port's integration test proves the fake only. A context that lacks
   `repo_documents` now fails naming that key, where `am` failed naming `repo_dir` when there was no worktree.
   Milestone 5: the code that builds a real walk's context fills it.""")

swap("README.md",
     """19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
    and `999747c8`. `dispatch.py` and `workflow/phases.py`'s loading belong to milestone 4, and `harness/claude.py`
    belongs to milestone 3. Milestones 3 and 4. [test_loader.md, Finding 5](test_loader.md#findings)""",
     """19. The loader's callers in `am` are not rows of this map. `prompt.py` and the brief tests came over with `d461183c`
    and `999747c8`, `harness/claude.py` with milestone 3, and `dispatch.py` and `workflow/phases.py`'s loading with
    cards `d0d50a8e` and `6eaf7a21`. Closed by card `d0d50a8e`, with card `6eaf7a21`.
    [test_loader.md, Finding 5](test_loader.md#findings)""")
swap("README.md",
     """22. `VALIDATED_MARKER` is a literal in the test until `plan_check` comes over. Then the test should import it.
    Milestone 4. [test_critic_briefs.md, Finding 2](test_critic_briefs.md#findings)""",
     """22. `VALIDATED_MARKER` stays a literal in the test: the adapters tier may not import `application/logic/`, where
    `plan_check` brought it, and the logic tier's own test pins the same literal. None, by design.
    [test_critic_briefs.md, Finding 2](test_critic_briefs.md#findings)""")
swap("README.md",
     """33. No caller fills `repo_documents` from `RepoDocReader` yet, so no test proves the read and the formatting
    together. Milestone 4. [test_prompt.md, Finding 1](test_prompt.md#findings)""",
     """33. No caller fills `repo_documents` from `RepoDocReader`: the walk takes it from its context, so no test proves the
    read and the formatting together. Milestone 5: the code that builds a real walk's context fills it.
    [test_prompt.md, Finding 1](test_prompt.md#findings)""")
swap("README.md",
     """45. `DbCheckpoints` has no port: its only user is `DbRunStore`, which no application code uses before the write side.
    Milestone 5. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)""",
     """45. No production code uses `DbCheckpoints` directly: the store's checkpoint write is reached through `runstore`'s
    `RunJournal.save_checkpoint` over `DbRunStore.save_checkpoint` (card `3a6bd80f`), and `DbCheckpoints` has no port
    of its own. None, by design. [test_checkpoints.md, Finding 1](test_checkpoints.md#findings)""")
```

```bash
python3 /tmp/t3.py
grep -n 'Milestones 3 and 4\|Milestone 4\.$\|Milestone 4\. \[' docs/project/engine-test-map/README.md docs/project/engine-test-map/test_loader.md docs/project/engine-test-map/test_critic_briefs.md docs/project/engine-test-map/test_prompt.md
```

Expected: the script prints nothing; the `grep` prints nothing.

- [ ] **Step 3: Meta-tests, gates and commit**

```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add docs/project/engine-test-map/test_loader.md docs/project/engine-test-map/test_critic_briefs.md docs/project/engine-test-map/test_prompt.md docs/project/engine-test-map/README.md
git commit -m "docs: re-point milestone 1's Milestone 4 findings to what the code shows; gather test_checkpoints.md Finding 1 again (card b71967cd)"
```

---

### Task 4: the milestone-4 maps tell the truth about the lock, the controller, adoption and the journals

**Files:**
- Modify: `docs/project/engine-test-map/test_worktree.md` (rows `:589`, `:602`, `:611`, `:834`, `:846`, `:857`;
  Finding 3), `test_stale_base.md` (Finding 2; Where-row of `git_lock`), `test_locks.md` (Finding 4 moved into
  `## Findings`), `test_walk.md` (row `:41` verdict), `test_checkpoint.md` (row `:282` note), `test_board.md`
  (Finding 2), `test_dispatch.md` (Findings 6, 7, 9; rows `:2350`, `:2378`), `README.md` (milestone 3 entry 6)

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces: the maps' findings Task 5 gathers, with these closings: `test_worktree.md` 3 `Milestone 5.`,
  `test_stale_base.md` 2 `Milestone 5.`, `test_locks.md` 4 `Milestone 5.`, `test_board.md` 2 `Milestone 5 (...)`,
  `test_dispatch.md` 6 `Milestone 5.`, 7 `Milestone 5.`, 9 ``Closed by card `5334e07d`, with card `6215a331`.``

- [ ] **Step 1: Check the facts the new text states**

```bash
grep -rln 'RepositoryLock' unlit
grep -n 'WorkflowController\|BoardModuleBoard(' unlit/bootstrap/app.py
grep -n '    def ' unlit/modules/workflow/adapters/runstore_journal.py
grep -rln 'class .*RecordedRuns\|def read(self, run_id' unlit/modules/workflow/adapters/ || echo "no RecordedRuns adapter"
grep -n 'getattr(runner, "adopt"' unlit/modules/workflow/adapters/workflow_compiler.py
git log --format='%h %s' -S'getattr(runner, "adopt"' -- unlit
grep -n 'def test_a_crash_after_the_dispatch_returned_adopts_on_resume' tests/modules/workflow/application/test_walk_exactly_once.py
grep -n 'def walk_subtask' unlit/modules/workflow/application/controller.py
```

Expected: `RepositoryLock` only in `application/ports/repository_lock.py`, the two services and `domain/errors.py`
(no adapter); `app.py` builds `BoardModuleBoard(board, harness, files)` and no `WorkflowController`;
`RunstoreJournal` has `record_phase`, `record_subtask`, `save_checkpoint` (no `record_attempt`); "no RecordedRuns
adapter"; the `adopt` call at `workflow_compiler.py:123`, from `76c4988 feat(workflow): the agent tool renders,
dispatches or adopts, ...` (card `5334e07d`); the exactly-once test exists; one use case `walk_subtask`. If any
differs, write what the output shows.

- [ ] **Step 2: Write and run the edit script (RED is its assertions)**

Write `/tmp/t4.py`:

```python
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")


def swap(name: str, old: str, new: str, count: int = 1) -> None:
    path = MAPS / name
    text = path.read_text()
    assert text.count(old) == count, f"{name}: expected the old text {count}x, found {text.count(old)}:\n{old}"
    path.write_text(text.replace(old, new))


LOCK_NOTE_OLD = ("the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` "
                 "(03.4.3.2) |")
LOCK_NOTE_NEW = ("the lock's keying, layers and waiting are `ProcessLocks`', proved by the test named; the adapter of "
                 "`RepositoryLock` over `harness`'s `HoldProjectLock`, and the wiring that builds it, are milestone 5's "
                 "(Finding 3) |")
swap("test_worktree.md", LOCK_NOTE_OLD, LOCK_NOTE_NEW, count=6)
swap("test_worktree.md",
     """3. **The repository lock is a port with a fake.** `ensure` holds `RepositoryLock` around its re-check and its
   `worktree add`, and the `fast_forward` parameter and the `base_fast_forwarded` key are here; what remains is the
   adapter over `harness`'s `ProcessLocks`, the `harness` use case that holds a lock across a block, and the bootstrap
   wiring. Closed by card `5c5fda84`.""",
     """3. **The repository lock is a port with a fake, and no adapter.** `ensure` holds `RepositoryLock` around its
   re-check and its `worktree add`, and the `fast_forward` parameter and the `base_fast_forwarded` key are here. The
   `harness` use case that holds a project lock across a block is `HoldProjectLock` (card `5c5fda84`), but no adapter
   implements `RepositoryLock` over it (only `FakeRepositoryLock` does), and nothing outside the tests builds the
   workflow controller: `unlit/bootstrap/app.py` builds only `BoardModuleBoard`. Milestone 5.""")

swap("test_stale_base.md",
     """2. **The repository lock is a port with a fake, and no adapter yet.** Both services hold `RepositoryLock`; its adapter
   over `harness`'s `ProcessLocks.lock(Path(repo), "git")`, the `harness` use case that holds a lock across a block, and
   the bootstrap wiring of one `ProcessLocks` are not in this card. Closed by card `5c5fda84`.""",
     """2. **The repository lock is a port with a fake, and no adapter.** Both services hold `RepositoryLock`. The `harness`
   use case that holds a project lock across a block is `HoldProjectLock` (card `5c5fda84`), over one
   `ProcessLocks(settings.data_dir)` the bootstrap builds; no adapter implements `RepositoryLock` over it (name
   `git`), and nothing outside the tests builds the workflow controller. Milestone 5.""")
swap("test_stale_base.md",
     "the adapter over `ProcessLocks.lock(root, \"git\")` is card `5c5fda84`'s (Finding 2) |",
     "the adapter over `harness`'s `HoldProjectLock` (name `git`) is milestone 5's (Finding 2) |")

swap("test_locks.md",
     """4. The `workflow` board adapter `BoardModuleBoard` takes the lock (name `board`) through `HoldProjectLock`, and the lock
   tests of `tests/acceptance/test_workflow_board.py` exercise the bootstrap wiring of `HoldProjectLock` (card
   `3f7d3404`). The git lock of milestone 4 and the outbox flush of milestone 5 do not take it yet. Milestones 4 and 5.
""",
     "")
swap("test_locks.md",
     """   with a stand-in. None, by design.

## Where each name went""",
     """   with a stand-in. None, by design.
4. The `workflow` board adapter `BoardModuleBoard` takes the lock (name `board`) through `HoldProjectLock`, and the lock
   tests of `tests/acceptance/test_workflow_board.py` exercise the bootstrap wiring of `HoldProjectLock` (card
   `3f7d3404`). The git lock does not take it: no adapter implements `workflow`'s `RepositoryLock` over
   `HoldProjectLock` ([test_worktree.md](test_worktree.md), Finding 3); nor does the outbox flush. Milestone 5.

## Where each name went""")

swap("test_walk.md",
     "| `test_importing_the_module_loads_no_pygents:41` | `left` | — |",
     "| `test_importing_the_module_loads_no_pygents:41` | left | — |")
swap("test_checkpoint.md",
     "the six phase-row reads are 03.4.6.4's, already pinned |",
     "the six phase-row reads are card `ce03275f`'s, already pinned |")

swap("test_board.md",
     """2. The workflow controller use case "write a card's status and roll it up" (milestone design §8) is not in this card:
   no command reaches `workflow` yet, and an acceptance test may build no `workflow` command. Until it lands the rollup
   runs over the real board in no test: the rollup's use of the lock is proved over the fake
   ([test_rollup.md](test_rollup.md)) and the adapter's lock over the real board (`A`). Milestone 4, the maintainer's
   call (story S7 or milestone 5).""",
     """2. The workflow controller has no use case "write a card's status and roll it up" (milestone design §3): no command
   reaches `workflow` yet, and an acceptance test may build no `workflow` command. Until it lands the rollup runs over
   the real board in no test: the rollup's use of the lock is proved over the fake ([test_rollup.md](test_rollup.md))
   and the adapter's lock over the real board (`A`). Milestone 5 (the README's milestone-wide finding of milestone 4
   records the check against `runs`' needs).""")

swap("test_dispatch.md",
     """6. **`adopt` reads another run through the `RecordedRuns` port, which has no adapter yet**: reading the run's events
   (never a projection), turning an empty or undecodable run into `RecordedRunUnreadable` with a `"<class>: <text>"`
   reason, and shedding retired usage keys are the adapter's. Closed by card `ce03275f` (03.4.6.4).""",
     """6. **`adopt` reads another run through the `RecordedRuns` port, which has no adapter**: reading the run's events
   (never a projection), turning an empty or undecodable run into `RecordedRunUnreadable` with a `"<class>: <text>"`
   reason, and shedding retired usage keys are the adapter's. Only `FakeRecordedRuns` implements the port; the walk
   tests fold it from the earlier walks' journal writes. Milestone 5.""")
swap("test_dispatch.md",
     """7. **The journal port has no adapter yet** (`PhaseJournal`); the runner's records are proved against a mock with the
   port's spec. Closed by card `ce03275f` (03.4.6.4).""",
     """7. **The journal port has no adapter** (`PhaseJournal`): `RunstoreJournal` implements `StepJournal` and
   `CheckpointJournal` (`record_phase`, `record_subtask`, `save_checkpoint`) but not `record_attempt`, and the walk
   tests hand the runner a mock with the port's spec. Milestone 5.""")
swap("test_dispatch.md",
     """9. **`adopt` has no caller, in `am` as in `unlit`**: nothing in `am` at `74cc2a0` calls `AgentRunner.adopt`; whether
   resume adopts recorded phases is open. Milestone 4, the maintainer's call.""",
     """9. **`adopt` had no caller in `am`**: nothing in `am` at `74cc2a0` calls `AgentRunner.adopt`. In `unlit` the agent
   tool of `WorkflowCompiler` calls it when a resume carries a floor, and
   `tests/modules/workflow/application/test_walk_exactly_once.py::test_a_crash_after_the_dispatch_returned_adopts_on_resume`
   proves a finished phase is adopted once across a crash. Closed by card `5334e07d`, with card `6215a331`.""")
swap("test_dispatch.md",
     "cancelling a running attempt is the bridge's (Finding 9) |",
     "cancelling a running attempt is the bridge's (Finding 8) |",
     count=2)

swap("README.md",
     """   acceptance test exercises the bootstrap wiring (card `3f7d3404`); the git lock of milestone 4 and the outbox flush
   of milestone 5 do not take it yet. Milestones 4 and 5. [test_locks.md, Finding 4](test_locks.md#findings)""",
     """   acceptance test exercises the bootstrap wiring (card `3f7d3404`); the git lock does not, since no adapter
   implements `RepositoryLock`, nor does the outbox flush. Milestone 5. [test_locks.md, Finding 4](test_locks.md#findings)""")
```

```bash
python3 /tmp/t4.py
cd docs/project/engine-test-map
awk '/^## Findings/{p=1;next} /^## /{p=0} p' test_locks.md | grep -cE '^[0-9]+\. '     # expect 4
tail -1 test_locks.md | cut -c1-3                                                       # expect "| —" (a table row)
grep -c '5c5fda84` (03.4.3.2)' test_worktree.md                                          # expect 0
grep -c '| `left` |' test_walk.md                                                        # expect 0
grep -n 'Milestones 4 and 5' test_locks.md README.md                                     # expect nothing
cd -
```

- [ ] **Step 3: Meta-tests, gates and commit**

```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add docs/project/engine-test-map/
git commit -m "docs: the git lock, journals and RecordedRuns have no adapter yet, adopt has its caller; correct the milestone-4 maps (card b71967cd)"
```

---

### Task 5: README: `## Milestone 4: the files mapped` and `## Milestone 4: findings`

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (insert before `## Not yet brought over`)

**Interfaces:**
- Consumes: the maps as Tasks 1-4 left them; `/tmp/count_m4.py`.
- Produces: the two sections; Task 6 reads nothing from them.

- [ ] **Step 1: Write the count script**

Write `/tmp/count_m4.py` (it reads `added` rows of `## Tests`, `- ` bullets of `## Added` and `| added |` rows of an
`## Added` table, which `test_rollup.md`, `test_board.md` and `test_fake_board.md` use):

```python
import re
import sys
from pathlib import Path


def section(text: str, name: str) -> str:
    found = re.search(r"^## " + name + r"\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1) if found else ""


def rows(text: str) -> list[list[str]]:
    return [[cell.strip().strip("`") for cell in line.split("|")][1:-1]
            for line in text.splitlines() if line.startswith("|") and not line.startswith("|---")]


for name in sys.argv[1:]:
    text = Path(name).read_text()
    cells = [row for row in rows(section(text, "Tests")) if row[1] != "verdict"]
    am_rows = [row for row in cells if row[0] not in ("—", "-", "")]
    verdicts = [row[1] for row in am_rows]
    added_rows = sum(row[1] == "added" for row in cells)
    added = section(text, "Added")
    bullets = sum(line.startswith("- ") for line in added.splitlines())
    table = sum(row[0] == "added" for row in rows(added))
    findings = len(re.findall(r"^(?:\d+\. |- )", section(text, "Findings"), re.M))
    print(f"{Path(name).name} tests={len(am_rows)} mapped={sum(v != 'left' for v in verdicts)} "
          f"left={verdicts.count('left')} added={added_rows + bullets + table} findings={findings}")
```

- [ ] **Step 2: Recount (RED: the README has no milestone-4 section yet)**

```bash
grep -c '^## Milestone 4' docs/project/engine-test-map/README.md     # expect 0
cd docs/project/engine-test-map
python3 /tmp/count_m4.py test_worktree.md test_stale_base.md test_plan_check.md test_docs_commit.md test_integrate_step.md test_verify.md test_rollup.md test_board.md test_fake_board.md test_dispatch.md test_integrate_workflow.md test_state.md test_context.md test_bridge.md test_checkpoint.md test_compile.md test_walk.md test_engine.md test_engine_registry.md test_stop_bridge.md test_cancellation.md test_resume.md test_exactly_once.md
for f in steps_seam_verify.md steps_seam_docs_commit.md steps_seam_integrate.md steps_seam_worktree.md steps_seam_plan_check.md steps_seam_rollup.md steps_seam_stale_base.md; do echo "$f replayed=$(grep -c '| replayed |' $f) left=$(grep -c '| left |' $f) findings=$(awk '/^## Findings/{p=1;next} /^## /{p=0} p' $f | grep -cE '^[0-9]+\. ')"; done
cd -
```

Expected (the planner's count after Tasks 1-4):

```
test_worktree.md tests=44 mapped=35 left=9 added=0 findings=5
test_stale_base.md tests=9 mapped=9 left=0 added=0 findings=3
test_plan_check.md tests=41 mapped=41 left=0 added=10 findings=2
test_docs_commit.md tests=37 mapped=36 left=1 added=0 findings=2
test_integrate_step.md tests=39 mapped=39 left=0 added=0 findings=3
test_verify.md tests=87 mapped=87 left=0 added=17 findings=5
test_rollup.md tests=35 mapped=35 left=0 added=7 findings=1
test_board.md tests=70 mapped=41 left=29 added=17 findings=6
test_fake_board.md tests=33 mapped=27 left=6 added=18 findings=2
test_dispatch.md tests=138 mapped=122 left=16 added=20 findings=9
test_integrate_workflow.md tests=6 mapped=6 left=0 added=0 findings=1
test_state.md tests=5 mapped=5 left=0 added=1 findings=2
test_context.md tests=6 mapped=5 left=1 added=8 findings=3
test_bridge.md tests=6 mapped=6 left=0 added=3 findings=0
test_checkpoint.md tests=22 mapped=22 left=0 added=12 findings=2
test_compile.md tests=34 mapped=34 left=0 added=10 findings=3
test_walk.md tests=30 mapped=29 left=1 added=0 findings=4
test_engine.md tests=91 mapped=90 left=1 added=10 findings=3
test_engine_registry.md tests=6 mapped=6 left=0 added=1 findings=0
test_stop_bridge.md tests=10 mapped=10 left=0 added=0 findings=0
test_cancellation.md tests=7 mapped=7 left=0 added=0 findings=1
test_resume.md tests=36 mapped=36 left=0 added=0 findings=2
test_exactly_once.md tests=15 mapped=15 left=0 added=1 findings=2
steps_seam_verify.md replayed=119 left=0 findings=2
steps_seam_docs_commit.md replayed=30 left=30 findings=1
steps_seam_integrate.md replayed=23 left=34 findings=1
steps_seam_worktree.md replayed=21 left=27 findings=2
steps_seam_plan_check.md replayed=41 left=0 findings=1
steps_seam_rollup.md replayed=37 left=0 findings=1
steps_seam_stale_base.md replayed=0 left=9 findings=1
```

Totals: tests 807, mapped 743, left 64, added 135; seam 271 replayed + 100 left = 371. Paste the output into your task
report. If any number differs, use the recount in Step 3's table, total and paragraphs, not the numbers printed there.

- [ ] **Step 3: Write the block**

Write this exact text to `/tmp/m4-section.md`. It starts with `## Milestone 4: the files mapped` and ends with one
blank line, so that `## Not yet brought over` follows after a blank line:

````markdown
## Milestone 4: the files mapped

Counted as in milestones 2 and 3 (the rules above milestone 2's table): `Added` counts the rows with the verdict
`added` in `## Tests` plus the new tests listed under `## Added`, one bullet or one `added` table row each
(`test_rollup.md`, `test_board.md` and `test_fake_board.md` list theirs as a table).

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_worktree.md](test_worktree.md) | `tests/steps/test_worktree.py` | `175188b8` | 44 | 35 | 9 | 0 |
| [test_stale_base.md](test_stale_base.md) | `tests/steps/test_stale_base.py` | `217474fe`, `9f7e3355` | 9 | 9 | 0 | 0 |
| [test_plan_check.md](test_plan_check.md) | `tests/steps/test_plan_check.py` | `b0619ec5` | 41 | 41 | 0 | 10 |
| [test_docs_commit.md](test_docs_commit.md) | `tests/steps/test_docs_commit.py` | `3429c885`, `9f7e3355` | 37 | 36 | 1 | 0 |
| [test_integrate_step.md](test_integrate_step.md) | `tests/steps/test_integrate.py` | `6f22906b` | 39 | 39 | 0 | 0 |
| [test_verify.md](test_verify.md) | `tests/steps/test_verify.py` | `b17113d5`, `4ecbfcef`, `b71967cd` | 87 | 87 | 0 | 17 |
| [test_rollup.md](test_rollup.md) | `tests/steps/test_rollup.py` | `6cd37fc7` | 35 | 35 | 0 | 7 |
| [test_board.md](test_board.md) | `tests/test_board.py` | `3f7d3404` | 70 | 41 | 29 | 17 |
| [test_fake_board.md](test_fake_board.md) | `tests/test_fake_board.py` | `6cd37fc7` | 33 | 27 | 6 | 18 |
| [test_dispatch.md](test_dispatch.md) | `tests/test_dispatch.py` | `d0d50a8e`, `bc8bb7ca`, `cc440b98` | 138 | 122 | 16 | 20 |
| [test_integrate_workflow.md](test_integrate_workflow.md) | `tests/test_integrate_workflow.py` | `6eaf7a21`, `6215a331` | 6 | 6 | 0 | 0 |
| [test_state.md](test_state.md) | `tests/runtime/test_state.py` | `efdcbfa8` | 5 | 5 | 0 | 1 |
| [test_context.md](test_context.md) | `tests/runtime/test_context.py` | `efdcbfa8` | 6 | 5 | 1 | 8 |
| [test_bridge.md](test_bridge.md) | `tests/runtime/test_bridge.py` | `da7f6748` | 6 | 6 | 0 | 3 |
| [test_checkpoint.md](test_checkpoint.md) | `tests/runtime/test_checkpoint.py` | `3a6bd80f` | 22 | 22 | 0 | 12 |
| [test_compile.md](test_compile.md) | `tests/runtime/test_compile.py` | `5334e07d` | 34 | 34 | 0 | 10 |
| [test_walk.md](test_walk.md) | `tests/runtime/test_walk.py` | `c4d3cf88`, `ce03275f` | 30 | 29 | 1 | 0 |
| [test_engine.md](test_engine.md) | `tests/test_engine.py` | `e12a99f9`, `6215a331` | 91 | 90 | 1 | 10 |
| [test_engine_registry.md](test_engine_registry.md) | `tests/runtime/test_engine_registry.py` | `5334e07d` | 6 | 6 | 0 | 1 |
| [test_stop_bridge.md](test_stop_bridge.md) | `tests/runtime/test_stop_bridge.py` | `da7f6748`, `6215a331` | 10 | 10 | 0 | 0 |
| [test_cancellation.md](test_cancellation.md) | `tests/runtime/test_cancellation.py` | `da7f6748`, `6215a331` | 7 | 7 | 0 | 0 |
| [test_resume.md](test_resume.md) | `tests/runtime/test_resume.py` | `6215a331` | 36 | 36 | 0 | 0 |
| [test_exactly_once.md](test_exactly_once.md) | `tests/runtime/test_exactly_once.py` | `6215a331` | 15 | 15 | 0 | 1 |
| **Total** | | | 807 | 743 | 64 | 135 |
| [steps_seam_verify.md](steps_seam_verify.md) | — (the steps' seam recording, step `verify`) | `b17113d5`, `4ecbfcef` | — | 119 | 0 | 0 |
| [steps_seam_docs_commit.md](steps_seam_docs_commit.md) | — (the steps' seam recording, step `docs_commit`) | `3429c885`, `9f7e3355` | — | 30 | 30 | 0 |
| [steps_seam_integrate.md](steps_seam_integrate.md) | — (the steps' seam recording, step `integrate`) | `6f22906b` | — | 23 | 34 | 0 |
| [steps_seam_worktree.md](steps_seam_worktree.md) | — (the steps' seam recording, step `worktree`) | `175188b8` | — | 21 | 27 | 0 |
| [steps_seam_plan_check.md](steps_seam_plan_check.md) | — (the steps' seam recording, step `plan_check`) | `b0619ec5` | — | 41 | 0 | 0 |
| [steps_seam_rollup.md](steps_seam_rollup.md) | — (the steps' seam recording, step `rollup`) | `6cd37fc7` | — | 37 | 0 | 0 |
| [steps_seam_stale_base.md](steps_seam_stale_base.md) | — (the steps' seam recording, step `stale_base`) | `217474fe`, `9f7e3355` | — | 0 | 9 | 0 |

The seven `steps_seam_*.md` rows count recorded cases of `tests/scenario/recordings/seams/steps.json`, not tests, and
are not summed in the total: they map no `am` test file, so `Tests` is `—`; `Mapped` is each map's replayed cases and
`Left` its cases left. Together they are 271 replayed and 100 left, the recording's 371 cases (milestone design §1),
each case `left` with its reason in its map.

Milestone 4's cards also changed earlier maps, which stay counted in their own milestone's table:
[test_dag.md](test_dag.md), [test_declared.md](test_declared.md), [test_integrate.md](test_integrate.md),
[test_loader.md](test_loader.md), [test_phases.md](test_phases.md), [test_prompt.md](test_prompt.md) and
[test_task.md](test_task.md) in milestone 1's, [test_checkpoints.md](test_checkpoints.md) in milestone 2's and
[test_locks.md](test_locks.md) in milestone 3's.

Each of the 64 `left` rows and each of the 100 left cases gives its reason in its map, and none names a card of
milestone 4 as what is still to come. `test_board.md`'s 29 rows and `test_fake_board.md`'s 6 test the `brd` binary's
argv, envelope, payload and process, which an in-process board does not have. `test_dispatch.md`'s 16 are the runner's
construction by the run commands (milestone 5), the `on_spawn` hook a launch no longer has, the `RecordedRuns`
adapter's reading of a run, and a result-model table by name that does not exist. Six of `test_worktree.md`'s 9 are
the lock's keying, layers and waiting, proved by the tests of `harness`'s `ProcessLocks` they name, and the other
three threads on real git (its Finding 5). The source scans `left` in `test_context.md` and `test_walk.md` are held
by `xarch check --strict`; `test_docs_commit.md`'s one is the real symlinked worktree, proved in halves, and
`test_engine.md`'s one `am`'s default clock, which is not brought over. The 100 left cases build real repositories or
run real threads and record their final state, not the calls the step made, so each is proved in two halves, as its
row says.

## Milestone 4: findings

Each entry gives the finding in short, then what closes it, then a link to the full text. The list gathers every
finding of every milestone-4 map, one entry each, including those already closed, then the finding milestone 4 added
to an earlier map. "Closed by card" names the card of this milestone that proves or removes it; "Milestone 5" names
the later milestone whose code proves or removes it; "Milestone 4, the maintainer's call" marks a choice a card of
this milestone flagged for the maintainer, which landing the milestone settles; "Milestone 5, the maintainer's call"
marks such a choice left to milestone 5's cards; "None, by design" marks a choice or a fact that leaves nothing to
close.

**test_worktree.md**

1. `ensure` is proved in two halves, never on real git end to end: the git tier proves what each command does to a
   real repository, the services tier that `WorktreeService` issues the right commands in the right order over
   `FakeGitPort` and `FakeFiles`. Milestone 5. [test_worktree.md, Finding 1](test_worktree.md#findings)
2. `am`'s `git_runner=` parameter is the `GitPort` port, its recorders are `FakeGitPort.calls`, and the missing-git
   test points `GitCli` at a missing file. None, by design. [test_worktree.md, Finding 2](test_worktree.md#findings)
3. `ensure` holds the port `RepositoryLock`, but no adapter implements it over `harness`'s `HoldProjectLock` (card
   `5c5fda84`) and nothing outside the tests builds the workflow controller. Milestone 5.
   [test_worktree.md, Finding 3](test_worktree.md#findings)
4. `os.path.realpath` and `Path.is_dir` are `Files.same_place` and `Files.is_folder`; a symlinked spelling is proved
   on real disk only. None, by design. [test_worktree.md, Finding 4](test_worktree.md#findings)
5. Threads on real git are proved in halves: the services tier holds the re-check and the add under the lock, the
   lock's own tests serialise two threads on one lock. Milestone 5. [test_worktree.md, Finding 5](test_worktree.md#findings)

**test_stale_base.md**

6. The stale base is proved in two halves, never on real git end to end: the git tier proves each command
   `fast_forward_base` issues, the services tier the order and the lock over fakes. Milestone 5.
   [test_stale_base.md, Finding 1](test_stale_base.md#findings)
7. Both services hold `RepositoryLock`, which no adapter implements over `harness`'s `HoldProjectLock` (card
   `5c5fda84`), and nothing outside the tests builds the workflow controller. Milestone 5.
   [test_stale_base.md, Finding 2](test_stale_base.md#findings)
8. A checked-out base is re-checked under the lock for cleanliness, not for its tip, so a writer that moves it
   meanwhile can leave the step reporting `True` without having moved it; no commit can be lost. Milestone 4, the
   maintainer's call. [test_stale_base.md, Finding 3](test_stale_base.md#findings)

**test_plan_check.md**

9. The step on a real file system is proved in two halves: `DiskFiles` on real files, `PlanCheckService` and the
   recording's replay over `FakeFiles`, whose error texts are pinned equal to the real ones. Milestone 5 (the
   whole-run replay exercises it on disk). [test_plan_check.md, Finding 1](test_plan_check.md#findings)
10. `am`'s `list=` and `read=` callables are the `Files` port; the tests that injected `read=` put the error in
    `FakeFiles.refused`. None, by design. [test_plan_check.md, Finding 2](test_plan_check.md#findings)

**test_docs_commit.md**

11. The step is proved in two halves, never on real git end to end: the git tier proves each command, the services
    tier `DocsCommitService` and `DocsBackfillService` over fakes, and the symlinked worktree on real paths.
    Milestone 5. [test_docs_commit.md, Finding 1](test_docs_commit.md#findings)
12. A commit whose raw object is not UTF-8 text makes `cat-file`'s decoding raise `UnicodeDecodeError` out of the
    step, as in `am`; no test pins it. Milestone 5, the maintainer's call.
    [test_docs_commit.md, Finding 2](test_docs_commit.md#findings)

**test_integrate_step.md**

13. The step is proved in two halves, never on real git end to end: the git tier proves each command and that `main`
    did not move, the services tier `IntegrateService` and `MergeGateService` over fakes. Milestone 5.
    [test_integrate_step.md, Finding 1](test_integrate_step.md#findings)
14. `dirty_paths` strips each porcelain line, so a staged and an unstaged modification read alike in the verdict, as
    the recording pins. Milestone 5, the maintainer's call. [test_integrate_step.md, Finding 2](test_integrate_step.md#findings)
15. A touched file that cannot be read raises its `OSError` out of `measure_merge` and the gate, as in `am`; no test
    pins it. Milestone 5, the maintainer's call. [test_integrate_step.md, Finding 3](test_integrate_step.md#findings)

**test_verify.md**

16. An Explore command whose program resolves to nothing is skipped, and the card's own commands are never checked.
    Closed by card `4ecbfcef`. [test_verify.md, Finding 1](test_verify.md#findings)
17. A real child sees `UNLIT_RUN_ID` and `UNLIT_CARD_ID` from the overlay laid on the parent environment
    `SubprocessCommandRunner` is given, never a stale inherited one. Closed by card `4ecbfcef`.
    [test_verify.md, Finding 2](test_verify.md#findings)
18. `is_none_like` also matches a real program named `none`, `null`, `nil` or `n/a` followed by a non-word character,
    so Explore naming one sees it skipped; this is `am`'s behaviour, and a user's `--verify` command is never
    filtered. Milestone 4, the maintainer's call. [test_verify.md, Finding 3](test_verify.md#findings)
19. The planning `ValueError`s say `verify.run_suite` though the planners raise them, because the seam recording's
    raised messages carry that text. None, by design. [test_verify.md, Finding 4](test_verify.md#findings)
20. `VerifyService` and the real adapters are proved in two halves joined by `RUNS`, never in one test, since no tier
    may hold a service and an adapter together. Milestone 5. [test_verify.md, Finding 5](test_verify.md#findings)

**test_rollup.md**

21. The rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`; the wired board's cross-process write
    lock is proved over the real board module by the lock tests of `tests/acceptance/test_workflow_board.py`. Closed
    by card `3f7d3404`. [test_rollup.md, Finding 1](test_rollup.md#findings)

**test_board.md**

22. The fake and the real board share one contract by case, not by code: the same case ids run over the fake and over
    the wired adapter, and a case added to one side only is caught only in review. Milestone 4, the maintainer's
    call. [test_board.md, Finding 1](test_board.md#findings)
23. No workflow controller use case writes a card's status and rolls it up, so the rollup runs over the real board in
    no test; its use of the lock is proved over the fake and the adapter's lock over the real board. Milestone 5
    (milestone-wide finding 1 below). [test_board.md, Finding 2](test_board.md#findings)
24. `show` of an issue's or a document's id is refused as `CardNotFoundError`, where `am` answered the issue as a
    card; see [engine-deviations.md](../engine-deviations.md). None, by design.
    [test_board.md, Finding 3](test_board.md#findings)
25. A comment body holding `[[card-id]]` also makes a link ref on the real board; the port's records carry no refs and
    no engine code reads them. None, by design. [test_board.md, Finding 4](test_board.md#findings)
26. The wired adapter waits the harness's default ten minutes for the lock and no setting changes it, so a zero wait
    is proved only over a stub harness. Milestone 5. [test_board.md, Finding 5](test_board.md#findings)
27. The fake's release rule is narrower than the board's (it releases a blocker only on `done` and ignores a blocker
    id it does not hold); no shared case depends on the difference. Milestone 4, the maintainer's call.
    [test_board.md, Finding 6](test_board.md#findings)

**test_fake_board.md**

28. The fake is held to the real board case by case: every case the real board can be seeded for runs again under the
    same id over the wired adapter. Closed by card `3f7d3404`. [test_fake_board.md, Finding 1](test_fake_board.md#findings)
29. The fake now refuses a status outside the board's vocabulary and answers `blocked_by` ascending by id, as the
    board does. Closed by card `3f7d3404`. [test_fake_board.md, Finding 2](test_fake_board.md#findings)

**test_dispatch.md**

30. The harness names and the default harness come from the launcher, which reads them from `harness`'s
    `ListHarnesses`. None, by design. [test_dispatch.md, Finding 1](test_dispatch.md#findings)
31. The runner opens its attempts in the run folder it is given; that this is the folder `runstore`'s `OpenRunFolder`
    answers is the composition root's. Milestone 5. [test_dispatch.md, Finding 2](test_dispatch.md#findings)
32. `classify` takes the limit hit `harness` already read, so `am`'s `clock` and `adapter.limit_hit` parameters are
    gone. None, by design. [test_dispatch.md, Finding 3](test_dispatch.md#findings)
33. `ProcessEnd` carries no log path, so `classify` cannot read the log as a result. None, by design.
    [test_dispatch.md, Finding 4](test_dispatch.md#findings)
34. `next_attempt` counts attempt folders only, a deviation recorded in [engine-deviations.md](../engine-deviations.md).
    None, by design. [test_dispatch.md, Finding 5](test_dispatch.md#findings)
35. `adopt` reads another run through the `RecordedRuns` port, which no adapter implements: only `FakeRecordedRuns`
    does. Milestone 5. [test_dispatch.md, Finding 6](test_dispatch.md#findings)
36. The journal port `PhaseJournal` has no adapter: `RunstoreJournal` does not record attempts, and the walk tests
    hand the runner a mock. Milestone 5. [test_dispatch.md, Finding 7](test_dispatch.md#findings)
37. A running attempt could not be cancelled, since each launch had a fresh `LaunchHandle` nothing outside the adapter
    reached. Closed by card `da7f6748` (03.4.6.2). [test_dispatch.md, Finding 8](test_dispatch.md#findings)
38. `adopt` had no caller in `am`; in `unlit` the agent tool calls it when a resume carries a floor, and the walk's
    exactly-once tests prove a finished phase is adopted once across a crash. Closed by card `5334e07d`, with card
    `6215a331`. [test_dispatch.md, Finding 9](test_dispatch.md#findings)

**test_integrate_workflow.md**

39. The conflict is not made by a real git: the walk reads scripted answers, the shapes the merge gate's own tests
    pin. None, by design. [test_integrate_workflow.md, Finding 1](test_integrate_workflow.md#findings)

**test_state.md**

40. That `Adoption`'s fields are `runstore`'s `TurnFloor`'s is proved through `runstore`'s published `FloorEntry`,
    pinned on both sides. Closed by card `3a6bd80f`. [test_state.md, Finding 1](test_state.md#findings)
41. `RunDeps` and `current_run` are in `domain/`, not `adapters/`: they import no outside package, and
    `take_adoption` is a state transition. None, by design. [test_state.md, Finding 2](test_state.md#findings)

**test_context.md**

42. A `$model` tag names `unlit`'s module path, so a checkpoint `unlit` writes differs in text from `am`'s and `unlit`
    cannot decode a model `am` tagged. Milestone 5: a replay that compares stored checkpoint state expects `unlit`
    module paths. [test_context.md, Finding 1](test_context.md#findings)
43. `decode` imports nothing: a model whose module the engine has not loaded is refused; see
    [engine-deviations.md](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror). None,
    by design. [test_context.md, Finding 2](test_context.md#findings)
44. The codec and the pool helpers are static methods of `ContextCodec` and `PoolCodec`, since a file of `domain/` or
    `adapters/` defines no public top-level function. None, by design. [test_context.md, Finding 3](test_context.md#findings)

**test_checkpoint.md**

45. `WalkService` gives `RunDeps.checkpoints` a `CheckpointService` over its `CheckpointJournal`; composing it with
    `RunstoreJournal` and `SystemClock` is the composition root's. Milestone 5.
    [test_checkpoint.md, Finding 1](test_checkpoint.md#findings)
46. `StoreRunJournal.save_checkpoint` is tested against a mock store; no test saves a checkpoint end to end into a
    real run database. Milestone 5. [test_checkpoint.md, Finding 2](test_checkpoint.md#findings)

**test_compile.md**

47. `RunDeps.store`, `story_id` and `clock` are read by no tool; `store` stays `None` for the positional order a test
    pins. None, by design. [test_compile.md, Finding 1](test_compile.md#findings)
48. `clear_cache` is not brought over: no test needs it. None, by design. [test_compile.md, Finding 2](test_compile.md#findings)
49. The exact prompt text of a looped-back phase is `render_prompt`'s, proved by the `feedback` rows of its own tests.
    None, by design. [test_compile.md, Finding 3](test_compile.md#findings)

**test_walk.md**

50. "Importing the module loads no `pygents`" is held by `xarch check --strict` (`pygents-only-in-workflow`), not by a
    test. None, by design. [test_walk.md, Finding 1](test_walk.md#findings)
51. `am`'s private alias `_gate_values` is not carried. None, by design. [test_walk.md, Finding 2](test_walk.md#findings)
52. `subtask_context` takes the `SubtaskFacts` Protocol, not `runs`' `SubtaskRun`, and no test proves `SubtaskRun`
    satisfies it. Milestone 5 (the `runs` caller passes its record). [test_walk.md, Finding 3](test_walk.md#findings)
53. The real recording path from `RunstoreJournal` to `DbRunStore` is proved link by link, not end to end.
    Milestone 5. [test_walk.md, Finding 4](test_walk.md#findings)

**test_engine.md**

54. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) is not built.
    Milestone 5. [test_engine.md, Finding 1](test_engine.md#findings)
55. `SavedCheckpoint.kept_commands` has no caller outside tests: its caller is the resume report. Milestone 5.
    [test_engine.md, Finding 2](test_engine.md#findings)
56. `am`'s default clock is not brought over: the walk is always given its `Clock`. Milestone 5.
    [test_engine.md, Finding 3](test_engine.md#findings)

**test_cancellation.md**

57. An `asyncio` cancel of the walk and the kill of its turn's process are not driven end to end; the kill is proved at
    the bridge and a killed walk's resumable turn by the resume tests. Milestone 5.
    [test_cancellation.md, Finding 1](test_cancellation.md#findings)

**test_resume.md**

58. `am`'s five-step and loop workflows are not built: every resume row walks the declared `task` workflow. None, by
    design. [test_resume.md, Finding 1](test_resume.md#findings)
59. A fresh process is not simulated: a newly built controller over the same compiled `task` stands in for it. None,
    by design. [test_resume.md, Finding 2](test_resume.md#findings)

**test_exactly_once.md**

60. Orphaned `started` attempts are not marked `harness_error` on resume, which is the resume command's; a `started`
    attempt is proved never adopted. Milestone 5. [test_exactly_once.md, Finding 1](test_exactly_once.md#findings)
61. The source run is read through a fake `RecordedRuns` folded from the earlier walks' journal writes; whether the
    journal file or the events are read is the adapter's. None, by design.
    [test_exactly_once.md, Finding 2](test_exactly_once.md#findings)

**steps_seam_verify.md**

62. `verify.run_suite_leaves_the_worktree_and_the_repo_untouched` observes a real repository, which no tier builds
    around the service; the adapters tier runs that case's command for real. None, by design.
    [steps_seam_verify.md, Finding 1](steps_seam_verify.md#findings)
63. The real-runner cases are proved in two halves joined by `RUNS`, never in one test. Milestone 5.
    [steps_seam_verify.md, Finding 2](steps_seam_verify.md#findings)

**steps_seam_docs_commit.md**

64. The real-repository cases are not replayed: each records a real repository's final state, not the git calls, and
    is proved in two halves. Milestone 5. [steps_seam_docs_commit.md, Finding 1](steps_seam_docs_commit.md#findings)

**steps_seam_integrate.md**

65. The real-repository cases are not replayed: each records a real repository's final state, not every git call, and
    is proved in two halves. Milestone 5. [steps_seam_integrate.md, Finding 1](steps_seam_integrate.md#findings)

**steps_seam_worktree.md**

66. The 21 real-git cases are not replayed: `ensure` is a service and no tier runs it over the real adapter, so each is
    proved in two halves. Milestone 5. [steps_seam_worktree.md, Finding 1](steps_seam_worktree.md#findings)
67. Of the 8 lock cases, 2 are replayed over `FakeRepositoryLock`; the 6 others observe real threads and the real lock
    and are proved in halves. Milestone 5. [steps_seam_worktree.md, Finding 2](steps_seam_worktree.md#findings)

**steps_seam_plan_check.md**

68. The cases are replayed over `FakeFiles`, not on real files. Milestone 5 (the whole-run replay runs the step on
    disk). [steps_seam_plan_check.md, Finding 1](steps_seam_plan_check.md#findings)

**steps_seam_rollup.md**

69. The recorded lock was a real `flock`; the replay runs against the fake's in-process lock, and that the wired
    board's lock keeps another process out is proved over the real board module. Closed by card `3f7d3404`.
    [steps_seam_rollup.md, Finding 1](steps_seam_rollup.md#findings)

**steps_seam_stale_base.md**

70. The real-git cases are not replayed: each records the final state of real repositories, not the git calls; the 5
    `ensure` cases are proved in two halves. Milestone 5. [steps_seam_stale_base.md, Finding 1](steps_seam_stale_base.md#findings)

**test_locks.md** (milestone 3's map, changed by milestone 4)

71. The board adapter takes the project lock through `HoldProjectLock` (card `3f7d3404`); the git lock does not, since
    no adapter implements `RepositoryLock`, nor does the outbox flush. Milestone 5.
    [test_locks.md, Finding 4](test_locks.md#findings)

`test_bridge.md`, `test_engine_registry.md` and `test_stop_bridge.md` have no findings.

### Milestone-wide findings

1. The workflow controller's use cases, checked against what `runs` will call (milestone design §3): "walk a
   subtask" is `WorkflowController.walk_subtask` with `workflow="task"`, and "run the integrate workflow" is the same
   use case with `workflow="integrate"`, one use case for both. "Write a card's status and roll it up" has none: the
   rollup is `RollupService`, a step the walk calls, and `BoardModuleBoard` is built in `bootstrap/`, but no use case
   reaches it from outside the module. Milestone 5: `runs` is the first caller, and its cards shape the use case.

Here "milestone design" means `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md`.

````

(The file must contain only the text between the two ```` fences, not the fences.)

- [ ] **Step 4: Splice it in before `## Not yet brought over`**

```bash
python3 - <<'EOF'
from pathlib import Path

readme = Path("docs/project/engine-test-map/README.md")
text = readme.read_text()
anchor = "## Not yet brought over\n"
assert text.count(anchor) == 1
assert "## Milestone 4:" not in text
block = Path("/tmp/m4-section.md").read_text().rstrip("\n") + "\n\n"
assert block.startswith("## Milestone 4: the files mapped\n")
readme.write_text(text.replace(anchor, block + anchor))
EOF
grep -n '^## ' docs/project/engine-test-map/README.md
```

Expected: the headings in order: `## Milestone 1: ...` ... `## Milestone 3: findings`, `## Milestone 4: the files
mapped`, `## Milestone 4: findings`, `## Not yet brought over`.

- [ ] **Step 5: Check numbering, closings and totals (GREEN)**

```bash
python3 - <<'EOF'
import re
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")
readme = (MAPS / "README.md").read_text()
section = re.search(r"^## Milestone 4: findings$(.*?)^### Milestone-wide findings", readme, re.M | re.S).group(1)
CLOSING = re.compile(r"(Closed by card `[0-9a-f]{8}`(?:, with card `[0-9a-f]{8}`)?|Milestones? \d(?: and \d)*"
                     r"(?:, the maintainer's call)?|None, by design)")
SENTENCE_END = re.compile(r"(?<=[.!?])(?:\*\*)?\s+(?=[A-Z`*])")
LINKS = re.compile(r"(?<=\.)(?:\s+\[[^\]]+\]\([^)\s]+\))+\.?\s*$")


def entries(text):
    found, current = [], None
    for line in text.splitlines():
        start = re.match(r"(\d+)\. ", line)
        if start:
            current = [int(start.group(1)), line[start.end():].strip()]
            found.append(current)
        elif not line.strip() or line.startswith(("#", "**", "`")):
            current = None
        elif current is not None:
            current[1] += " " + line.strip()
    return found


def closing(text):
    last = LINKS.sub("", SENTENCE_END.split(text)[-1])
    return CLOSING.match(last).group(1)


gathered = entries(section)
assert [n for n, _ in gathered] == list(range(1, 72)), [n for n, _ in gathered]
problems = []
for number, text in gathered:
    target, finding = re.search(r"\[[^\]]+, Finding (\d+)\]\(([^)#]+)#findings\)\s*$", text).group(2, 1)
    source = (MAPS / target).read_text()
    block = re.search(r"^## Findings$(.*?)(?=^## |\Z)", source, re.M | re.S).group(1)
    own = dict((n, t) for n, t in entries(block))[int(finding)]
    if closing(text) != closing(own):
        problems.append(f"{number}: README '{closing(text)}' vs {target} {finding} '{closing(own)}'")
print("\n".join(problems) or "every closing matches its map")
EOF
grep -c '^| \*\*Total\*\* | | | 807 | 743 | 64 | 135 |$' docs/project/engine-test-map/README.md   # expect 1
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py tests/architecture/test_map_rows_name_real_tests.py
```

Expected: `every closing matches its map`; the total line found once; both meta-tests PASS. A mismatch means the
entry's closing was copied wrong: fix the README entry, never the map, unless the map is the one that is false to the
code (then fix both).

- [ ] **Step 6: Gates and commit**

```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add docs/project/engine-test-map/README.md
git commit -m "docs: gather milestone 4's test map: the files mapped, 71 findings and the controller checked against runs (card b71967cd)"
```

---

### Task 6: `## Not yet brought over`, the deviations check, the acceptance greps

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (`## Not yet brought over`)
- Check (no change expected): `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes: everything above.
- Produces: the finished card.

- [ ] **Step 1: Check the names the new list gives**

```bash
for name in WorktreeService StaleBaseService GitCli GitPort RepositoryLock PlanCheckService Files DiskFiles DocsCommitService DocsBackfillService Scratch TempScratch IntegrateService MergeGateService VerifyService CommandRunner SubprocessCommandRunner SuiteLogs LocalSuiteLogs RollupService BoardPort BoardModuleBoard AttemptService AgentRunnerService DispatchFiles LocalDispatchFiles AgentLauncher HarnessLauncher Sleeper SystemSleeper StopCheck RecordedRuns PhaseJournal DeclaredWorkflowsService ContextCodec PoolCodec ThreadBridge CheckpointHooks CheckpointService CheckpointJournal RunstoreJournal WorkflowCompiler GateEvaluationService StepRunnerService StepJournal WalkService PygentsEngine SubtaskEngine HoldProjectLock ListHarnesses BuildCommand; do
  printf '%s %s\n' "$name" "$(grep -rlw "class $name" unlit | head -1)"
done
ls tests/fakes/fake_board_port.py
```

Expected: every name prints a file. Any that prints nothing: find where it went (`grep -rn "<name>" docs/project/engine-test-map/*.md`)
and write the real name in Step 2's text.

- [ ] **Step 2: Rewrite the section (RED is the script's assertions)**

Write `/tmp/t6.py`:

```python
from pathlib import Path

README = Path("docs/project/engine-test-map/README.md")


def swap(old: str, new: str) -> None:
    text = README.read_text()
    assert text.count(old) == 1, f"expected the old text once, found {text.count(old)}:\n{old}"
    README.write_text(text.replace(old, new))


swap("| 4, `workflow` | `steps/{docs_commit,integrate,plan_check,rollup,verify,worktree}.py`, `runtime/{bridge,checkpoint,context,state,walk}.py`, `dispatch.py`, `workflow/{task,integrate}.py`, the rest of `prompt.py` (the parts named by `test_prompt.md`'s findings 1 and 6) |\n",
     "")
swap("the rest of `models.py` (`DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait`), `board.py` (not carried, but replaced by adapters over the board's controller, design l. 155-158) |",
     "the rest of `models.py` (`DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default`, `_default_max_limit_wait`), the rest of `prompt.py`: reading the repository documents a phase declares through `RepoDocReader` ([test_prompt.md](test_prompt.md#findings) Finding 1) |")
swap("| 1, card 03.1.2.1 (`41de951f`) | `tests/test_fake_board.py` (its map lands with that card) |\n",
     "")
swap("| 4 | `tests/steps/test_{docs_commit,integrate,plan_check,rollup,stale_base,verify,worktree}.py`, `tests/runtime/test_{bridge,checkpoint,context,state,walk}.py`, `tests/runtime/conftest.py` (helper), `tests/test_dispatch.py` |\n",
     "")
swap(", `tests/test_runs.py`, `tests/test_board.py` (reshaped into tests of the board adapters, design l. 159-160) |",
     ", `tests/test_runs.py` |")
swap("`tests/conftest.py` also holds `am`'s fake\nboard, and that half goes with card 03.1.2.1.",
     "`tests/conftest.py` also holds `am`'s fake\nboard, and that half is `FakeBoardPort` ([test_fake_board.md](test_fake_board.md)).")
swap("""  `harness/launcher.py` in full but the alias `_kill_tree` and `clear_probe_cache`.

""",
     """  `harness/launcher.py` in full but the alias `_kill_tree` and `clear_probe_cache`.

Milestone 4 brought over, into `workflow` unless named:

- `steps/worktree.py` in full, with its tests `tests/steps/test_worktree.py` and `tests/steps/test_stale_base.py`
  ([test_worktree.md](test_worktree.md), [test_stale_base.md](test_stale_base.md)): the pure rules in
  `application/logic/worktree.py`, `ensure` as `WorktreeService.ensure`, `fast_forward_base` as
  `StaleBaseService.fast_forward_base`, `run_git` as the port `GitPort` and the adapter `GitCli`, and `git_lock` as
  the port `RepositoryLock`, which has no adapter yet ([test_worktree.md](test_worktree.md), Finding 3).
- `steps/plan_check.py` in full ([test_plan_check.md](test_plan_check.md)): the rules in
  `application/logic/plan_check.py`, `find_validated_plan` and `mark_validated` as `PlanCheckService`, the file
  callables as the port `Files` and the adapter `DiskFiles`.
- `steps/docs_commit.py` in full ([test_docs_commit.md](test_docs_commit.md)): the rules in
  `application/logic/docs_commit.py`, `commit_documents` as `DocsCommitService`, the backfill and the stale-branch
  retirement as `DocsBackfillService`, the temporary folder as the port `Scratch` and the adapter `TempScratch`.
- `steps/integrate.py` in full ([test_integrate_step.md](test_integrate_step.md)): the rules in
  `application/logic/integrate.py` and `application/logic/merge_gate.py`, `merge_tip` as `IntegrateService`,
  `measure_merge` and `merge_completed_gate` as `MergeGateService`.
- `steps/verify.py` in full ([test_verify.md](test_verify.md)): `run_suite` as `VerifyService.run_suite`, the
  planners in `application/logic/command_plan.py`, the output and report rules in `application/logic/command_output.py`
  and `application/logic/suite_report.py`, `run_command` as the port `CommandRunner` and the adapter
  `SubprocessCommandRunner`, the logs as the port `SuiteLogs` and the adapter `LocalSuiteLogs`.
- `steps/rollup.py` in full ([test_rollup.md](test_rollup.md)): the rules in `application/logic/rollup.py` and
  `set_status` as `RollupService`, over the port `BoardPort`.
- `board.py` in full ([test_board.md](test_board.md), [test_fake_board.md](test_fake_board.md)): the port
  `BoardPort`, the adapter `BoardModuleBoard` over the board module's controller and `harness`'s `HoldProjectLock`,
  the records in `domain/board.py`, `BoardError` and `BoardLockError` in `domain/errors.py`; `tests/conftest.py`'s
  fake board as `FakeBoardPort`.
- `dispatch.py` in full ([test_dispatch.md](test_dispatch.md)): the records in `domain/dispatch.py`, the rules in
  `application/logic/dispatch.py` and `application/logic/limit_wait.py`, `next_attempt`, `read_result`, `classify`
  and `RenderedPrompt.write` as `AttemptService`, `AgentRunner` as `AgentRunnerService`, over the ports
  `DispatchFiles`, `AgentLauncher`, `PhaseJournal`, `RecordedRuns`, `Sleeper` and `StopCheck` and the adapters
  `LocalDispatchFiles`, `HarnessLauncher` and `SystemSleeper`; `PhaseJournal` and `RecordedRuns` have no adapter yet
  ([test_dispatch.md](test_dispatch.md), Findings 6 and 7).
- `workflow/task.py` and `workflow/integrate.py` in full ([test_declared.md](test_declared.md),
  [test_task.md](test_task.md), [test_integrate.md](test_integrate.md),
  [test_integrate_workflow.md](test_integrate_workflow.md)): `DeclaredWorkflowsService.task()` and `.integrate()`,
  and the timeouts in `application/logic/agent_timeout.py`.
- `runtime/state.py` and `runtime/context.py` in full ([test_state.md](test_state.md), [test_context.md](test_context.md)):
  `Adoption`, `RunDeps` and `current_run` in `domain/`, `ContextCodec` in `domain/context_codec.py`, `PoolCodec` in
  `adapters/pool_codec.py`.
- `runtime/bridge.py` in full ([test_bridge.md](test_bridge.md), [test_stop_bridge.md](test_stop_bridge.md),
  [test_cancellation.md](test_cancellation.md)): `ThreadBridge`, killing through `harness`'s `LaunchHandle`.
- `runtime/checkpoint.py` in full ([test_checkpoint.md](test_checkpoint.md)): `CheckpointHooks` and
  `CheckpointService`, over the port `CheckpointJournal` and the adapter `RunstoreJournal`, through `runstore`'s
  `SaveCheckpoint`.
- `runtime/compile.py` in full ([test_compile.md](test_compile.md), [test_engine_registry.md](test_engine_registry.md)):
  `WorkflowCompiler`; `tests/runtime/conftest.py`'s `fresh_pygents` as a workflow name of each test's own.
- `runtime/walk.py` in full ([test_walk.md](test_walk.md)): `application/logic/binding.py`,
  `application/logic/subtask_context.py`, `application/logic/document_paths.py`, `domain/gate_verdict.py`,
  `GateEvaluationService` and `StepRunnerService`, over the port `StepJournal` and the adapter `RunstoreJournal`.
- `runtime/engine.py` in full ([test_engine.md](test_engine.md), [test_resume.md](test_resume.md),
  [test_exactly_once.md](test_exactly_once.md)): `WorkflowController.walk_subtask` through `WalkService`, over the
  port `SubtaskEngine` and the adapter `PygentsEngine`.
- `harness`'s use cases `HoldProjectLock` ([test_locks.md](test_locks.md)), `ListHarnesses` and `BuildCommand`, which
  `workflow` reaches through `BoardModuleBoard` and `HarnessLauncher`.

""")
```

```bash
python3 /tmp/t6.py
awk '/^## Not yet brought over/{p=1} p' docs/project/engine-test-map/README.md | grep -n '^| 4\|03.1.2.1\|test_board.py\|test_fake_board.py`'
```

Expected: the script prints nothing; the `grep` prints nothing (no row owned by milestone 4, no `test_board.py` or
`test_fake_board.py` still owed, no card 03.1.2.1). If Step 1 found a name missing, correct its bullet before running.

- [ ] **Step 3: Deviations check**

```bash
cd docs/project/engine-test-map
M4="test_worktree test_stale_base test_plan_check test_docs_commit test_integrate_step test_verify test_rollup test_board test_fake_board test_dispatch test_integrate_workflow test_state test_context test_bridge test_checkpoint test_compile test_walk test_engine test_engine_registry test_stop_bridge test_cancellation test_resume test_exactly_once"
FILES="$(for m in $M4; do printf '%s.md ' $m; done)$(ls steps_seam_*.md | tr '\n' ' ')"
grep -oh 'deviation "[^"]*"\|engine-deviations.md), "[^"]*"' $FILES | sed 's/.*"\(.*\)"/\1/' | sort -u | while read -r title; do
  grep -qxF "## $title" ../engine-deviations.md && echo "ok: $title" || echo "MISSING: $title"
done
grep -oh 'engine-deviations.md#[a-z0-9-]*' $FILES | sort -u
grep -n -i 'deviat\|differs from `am`\|where `am`\|`am` answered\|unlike `am`' $FILES | grep -v 'deviation "\|engine-deviations.md' | cut -c1-200
cd -
```

Expected: seven `ok:` lines and no `MISSING:`; the two anchors (`#a-model-is-decoded-in-json-mode`,
`#a-model-tag-that-names-no-loaded-model-is-an-engineerror`) match `## A model is decoded in JSON mode` and
`## A model tag that names no loaded model is an \`EngineError\``; the last `grep` prints `test_board.md:30` (covered by
`## \`show\` of an issue or a document is refused`), `steps_seam_stale_base.md:35` and `:38` ("the recorded ref is
`refs/am/stale/` (deviation)", covered by `## The stale-branch ref and the scratch folder are named for unlit`) and
the `steps_seam_rollup.md` lines 14, 40, 41, 48 and 51 (covered by
`## \`BoardError\` carries no \`argv\` and no \`exit_code\``), and nothing else. The planner found every deviation
already has its section, so no section is added; if one is `MISSING`, add it in the file's style (`## Title`,
**`am`.**, **`unlit`.**, **Differs from.**, **Commit.** from `git log -S`, **Milestone 5.**) and name it in the commit
message.

- [ ] **Step 4: Acceptance greps (spec §8)**

```bash
cd docs/project/engine-test-map
echo '--- 03.4.'; grep -rn '03\.4\.' .
echo '--- Milestone 4'; grep -n 'Milestone 4' *.md
echo '--- milestone-4 cards in left rows'; grep -nE '\| `?left`? \|' *.md | grep -E '03\.4\.|S6|story S|later card|next card|Milestone 4|175188b8|217474fe|9f7e3355|b0619ec5|3429c885|6f22906b|b17113d5|4ecbfcef|6cd37fc7|3f7d3404|d0d50a8e|bc8bb7ca|cc440b98|6eaf7a21|6215a331|efdcbfa8|da7f6748|3a6bd80f|5334e07d|c4d3cf88|ce03275f|e12a99f9|5c5fda84|1ef90259'
echo '--- S6 / story S7 promises'; grep -n 'S6\|story S7' test_*.md steps_seam_*.md | grep -v 'test_backup.md\|test_cli.md'
cd -
```

Expected:
- `03.4.`: only `Source:` lines (e.g. `test_walk.md:4`), and `Closed by card` closings (`test_dispatch.md` Finding 8,
  `test_prompt.md` Findings 3 and 5, README entries 35, 37 of milestone 1 and 37 of milestone 4).
- `Milestone 4`: only "Milestone 4, the maintainer's call" closings (`test_board.md` 1 and 6, `test_stale_base.md` 3,
  `test_verify.md` 3, README entries 8, 18, 22, 27 of milestone 4), the `## Milestone 4:` headings, the lead
  paragraph of `## Milestone 4: findings`, the paragraph "Milestone 4's cards also changed earlier maps", "Milestone 4
  brought over", and the lead paragraphs of milestones 2's and 3's findings (history, kept; Correction 9).
- left rows: nothing.
- `S6` / `story S7`: nothing (`test_backup.md` and `test_cli.md` speak of milestone 2's S6 and are excluded).

Anything else printed is a promise still open: rewrite it as Task 4 did (reason, no card of milestone 4, a closing the
guard accepts) and rerun.

- [ ] **Step 5: Full gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three green. Paste the summary lines into the task report.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs: milestone 4 brought over; nothing of milestone 4 is owed; every deviation the maps name has its section (none was missing) (card b71967cd)"
```

(If Step 3 added a section, say which in the message instead of "none was missing".)

---

## Self-review (planner)

- **Spec coverage.** §4.1 → Task 5 (table, seam rows, paragraphs; counts corrected, Correction 1). §4.2 → Task 5
  (71 entries, the `test_locks.md` heading, milestone-wide finding, the no-findings line). §4.3 → Task 1 (declared),
  Task 2 (task, integrate; the last-resort test added), Task 3 (loader, critic briefs, prompt). §4.4 → Task 4
  (`test_worktree.md` rows and Finding 3, `test_stale_base.md` 2, `test_locks.md` 4, README milestone-3 entry 6,
  `test_walk.md:49`) and Task 6 Step 4 (greps). §4.5 → Task 5's milestone-wide finding, Task 4's `test_board.md` 2 and
  `test_dispatch.md` 9. §4.6 → Task 1. §4.7 → Task 6 Steps 1-2. §4.8 → Task 6 Step 3. §5's tests → Tasks 1, 2 and the
  meta-tests in every task. §8 → Task 6 Steps 4-5.
- **Placeholders.** None: every edit is exact old and new text, every test is written out.
- **Names.** `test_the_launcher_timeout_is_dispatchs_default_timeout`,
  `test_verify_runs_the_cards_commands_then_the_explore_phases_own`,
  `test_the_integrate_verify_runs_only_the_cards_commands_as_the_walked_card` and `LINTED` are spelled the same in
  every task and map; `/tmp/count_m4.py` is defined once (Task 5 Step 1) and Task 1 Step 5 points to it.
- **Review Focus.** Each line has its check: closings (Task 5 Step 5), the blank line (Task 5 Step 5 meta-test),
  promises in other words (Task 6 Step 4), milestone 1's total (Task 2 Step 9), characterisation tests that cannot fail
  (Task 1 Step 2, Task 2 Steps 3 and 6).
