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
