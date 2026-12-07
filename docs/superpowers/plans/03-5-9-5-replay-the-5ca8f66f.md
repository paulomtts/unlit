<!-- The spec, prepended verbatim; the plan follows the rule below. -->

# 03.5.9.5 replay: the board families

Card `5ca8f66f`, story S9 ("The replay") of milestone 5, the fifth of its seven cards; blocked by `3c8f5d48`
(03.5.9.4, the milestone, story and parallel families), which is done on this branch (`7b9b656`). Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling spec this card follows in
shape is `docs/superpowers/specs/03-5-9-4-replay-the-3c8f5d48.md` (**R4**). `<name>.json:N` is line `N` of
`tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay every scenario of the board families (M5 §7 l. 166: `board_*`, `detached_board*`) against `unlit`; make each
equal its recording's expected form, or, where a decided difference, a non-reproducible form or a scenario the replay
cannot drive keeps it from being compared, run its own checks against `unlit` (where it can be driven) and record why in
the replay map. Fix the one `unlit` defect the family exposes: two milestone runs held at once in one process write into
each other's run.

The twelve scenarios, whose rows in `docs/project/engine-test-map/replay.md` (l. 69-78, 83, 85) now read
`left | card 03.5.9.5, board`:

- `board_*` (9, `tests/scenario/board_run.py`, `SCENARIOS`/`CHECKS` l. 895-898): `board_two_independent`,
  `board_blocked_pair`, `board_escalated_blocks_dependent`, `board_one_slot`, `board_claim_refused`,
  `board_two_blockers_refused`, `board_stacks_on_blocker`, `board_three_chain`, `board_relaunch_stacks`;
- `board_down_comments` (`tests/scenario/board_comments.py`);
- `detached_board` (`tests/scenario/detached_run.py`);
- `detached_board_pause_resume` (`tests/scenario/detached_board_pause_resume.py`).

Observable result: `uv run pytest tests/scenario -k board -q` passes; each of the twelve that can be driven runs either
as `test_the_replay_matches_its_recording[<name>]` or as
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`; none of the twelve rows still reads
`card 03.5.9.5, board` as a promise of a later replay (a `left` row of this card gives its reason).

## 2. What the exploration measured

Each scenario was run through `replay()` against `unlit` with no seam applied, checked with its own check, and compared
with `expected_form()` under the expectations already in `EXPECTATIONS`:

| scenario | own check | form vs expected | class (M5 §7 l. 154-157) |
|---|---|---|---|
| `board_blocked_pair` | passes | equal | none |
| `board_claim_refused` | passes | equal | none |
| `board_two_blockers_refused` | passes | equal | none |
| `board_relaunch_stacks` | passes | equal | none |
| `board_two_independent` | fails: `milestone escalated: ValueError: store is bound to run '<A>' but was handed run '<B>'` | not reached | `unlit` defect (5.1) |
| `board_one_slot` | fails, same error | not reached | `unlit` defect (5.1) |
| `board_escalated_blocks_dependent` | passes | ~6000 diff lines: one milestone's rows and events in the other's run (`stories.total` 2, not 1; extra `run_upsert` events) | `unlit` defect (5.1) |
| `detached_board_pause_resume` | raises `RecordingError: timed out waiting for the board's two runs to be listed and named` (`detached_board_pause_resume.py:232`) | not reached | presumed 5.1 (two concurrent milestones); re-run after the fix |
| `board_stacks_on_blocker` | passes | 34 diff lines, `git log` order only | not yet known: reproducibility (5.4) |
| `board_three_chain` | passes | 176 diff lines, `git log` order only | not yet known: reproducibility (5.4) |
| `detached_board` | fails: log under `data/unlit/boards`, checked against `data/agent-manager/boards` | not reached | replay seam (5.2) |
| `board_down_comments` | fails: `run 1 warnings: 0 comment warnings, expected 5` | not reached | cannot be driven (5.3) |

The exploration is evidence, not the proof: the plan re-runs every replay (section 7).

## 3. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks (`masking.py`),
  checks, scenario modules (`board_run.py`, `board_comments.py`, `detached_run.py`, `detached_board_pause_resume.py`,
  `recorder.py`, `drive.py`, `sandbox.py`) and the stand-in (`fake_claude.py`) are never edited (M5 §7 l. 142-153,
  §7a l. 169-174, §10 Call 5 l. 215; card). The replay's own files, `replay_subject.py`, `replay_seams.py`,
  `replay_expected.py` and `test_replay_runs.py`, grow as R4 §4 explains: `git show --stat 7b9b656` shows the previous
  card edited `replay_subject.py` in place. If the maintainer reads "no existing file there is modified" literally,
  the card stops here.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 146).
- A difference is (a) an `unlit` defect: fixed in the owning module, failing test first; (b) an `am` defect or decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` naming the scenario and the
  recording's line, and the replay's expected form says so; (c) a mask that hid something: a `## Findings` entry in the
  replay map, never a widened mask (M5 §7 l. 154-157).
- A scenario that cannot be driven through the shim without editing a scenario file is listed `left` with the reason,
  never forced (M5 §7 l. 147-149).
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason
  (M5 §7 l. 158-159). A `left` note matches `LEFT_NOTE` (`tests/scenario/test_replay_runs.py:57`,
  `card 03\.5\.9\.[2-7], `), so this card's start `card 03.5.9.5, `.
- A fix may touch `unlit` code in any of the four modules and the composition root, failing test first (M5 §7a
  l. 170-171). Another module is reached only through its `contract/` (M5 §3 l. 61-63).
- A port lands only with its first user (M5 §3 l. 79-80).
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card (M5 §7a l. 172-174).
- The engine speaks as `unlit` (P3 §5); no other word changes.
- Waits are on events, files and pids, never a time budget (M5 §7 l. 160-161; `tests/architecture/test_no_wall_clock.py`).
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §7 l. 150-153, §10 Call 6 l. 216).
- No `#` comments, contract-only docstrings, no skip or xfail, no private name reached from a test; never loosen a guard,
  a gate, the profile or an existing test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

Run `uv run xarch where <path>` before creating any file. Checked: `tests/modules/runstore/adapters/*` is the unit tier
(an adapter over its `infra/` client; `test_db_run_holds.py` exists and builds `DbRunHolds` over a real SQLite file),
`tests/acceptance/*` the acceptance tier (no fakes), `tests/scenario/*` the scenario tier.

| File | Change |
|---|---|
| `unlit/modules/runstore/adapters/db_run_holds.py` | Journal writes and the held-run checkpoint read route to the calling context's hold (5.1). |
| `unlit/modules/runstore/application/ports/run_holds.py` | The `RunHolds` docstring states the routing rule of 5.1 in place of "the newest hold still open". |
| `tests/modules/runstore/adapters/test_db_run_holds.py` | The tests of 6.1. |
| `tests/scenario/replay_seams.py` | One `Seam` on `detached_run.boards_folder` for `detached_board` (5.2). |
| `tests/scenario/replay_subject.py` | `REPLAYED` and `CHECKED_ONLY` gain names (5.5). Nothing else. |
| `tests/scenario/replay_expected.py`, `test_replay_runs.py` | Only if a re-run shows a difference a decided deviation explains and an expectation can express (6.4). |
| `docs/project/engine-deviations.md` | Only for a decided difference found by 6.4; none is expected. The 5.1 fix restores `am`'s contract and gets no section. |
| `docs/project/engine-test-map/replay.md` | The twelve rows and the Findings (section 8). |

No change to `masking.py`, a recording, a check, a scenario module or the stand-in.

## 5. Behaviour

### 5.1 Each run held in a process gets its own writes (the `unlit` fix)

**The defect.** A board run (`BoardRunService._board` / `_dispatch`,
`unlit/modules/runs/application/services/board_run_service.py:115-150`) runs one `MilestoneRunService.run_async` per
open milestone whose blockers are clean, as concurrent asyncio tasks of one event loop (one `grafo` node each), bounded
by one shared semaphore; each takes its own hold (`MilestoneEngineService.recorded`, `milestone_engine_service.py:114`).
`DbRunHolds` (`unlit/modules/runstore/adapters/db_run_holds.py:41-43`, `_current` l. 213-217) sends every journal write
(`record_run`, `record_story`, `record_subtask_row`, `record_attempt`, `latest_checkpoint`, `enqueue_comment`,
`mark_comment_posted`, `record_comment_failure`, `record_phase`, `record_subtask`, `save_checkpoint`, l. 149-192) to the
newest hold still open. With two milestones held at once, the older run's writes land in the newer run's store: the
store refuses a run row of another id (`ValueError: store is bound to run ...`, `db_run_store.py:333`), which escalates
the older milestone, and the rows and events it does accept belong to the wrong run. Serial boards (one milestone held
at a time) and parallel lanes of one milestone (one run) never showed it.

`am` routes by context: `current_run: ContextVar[RunDeps]`
(`/home/mtts/Code/agent-manager-pin/src/agent_manager/runtime/state.py:70`), set by the engine for the run it drives
(`runtime/engine.py:305`, reset l. 370) and read by the journal writers (`runtime/checkpoint.py:52,106`,
`runtime/compile.py:173,239`, `dispatch.py:611`). The fix restores that contract; it is not a deviation from `am`, so it
gets no section in `engine-deviations.md`, only a note in the affected map rows.

**The contract after the fix** (`RunHolds` and `DbRunHolds` docstrings):

- `hold` and `adopt` make the new hold the hold of the calling context: the current task, or the current thread when no
  task runs, and every task and thread started from it afterwards with the context copied (`asyncio.create_task`,
  `asyncio.to_thread`, `asyncio.run`, which is how every worker of a run is started: `controlled`'s worker, the
  `ThreadBridge` of `workflow`, the lanes of `supervise_service.py:82`, the integration's `_to_completion`). A context
  started before the hold, or a sibling task, is not affected.
- A journal write, and `latest_checkpoint`, go into the hold of the calling context while that hold is open.
- When the calling context has no open hold of its own (it never held one, or its hold was released), the write goes
  into the newest hold still open, as today, so a process that holds one run at a time behaves exactly as before;
  `NoRunOpenError` when no hold is open at all.
- `release(token)` ends the hold whatever context calls it; a context whose hold was released falls back as above and
  never writes into a closed store.
- Writes are still fenced by the routed hold's lease (`LeaseLostError` once it is lost). `controlled` and
  `controlled_async` already take their token and are unchanged.

Observable: a board with two independent open milestones and two slots records two runs, each with only its own run
row, story rows, subtask rows, attempts, phases, checkpoints, comments and events; neither milestone escalates with
`store is bound to run`.

The plan must list every place a milestone's journal write is made from, and say for each that it runs in a context
copied from the milestone's task after its hold (a thread started with `threading.Thread`, or an executor's
`run_in_executor`, does not copy the context; any such path that writes is either changed to copy it or shown to write
nothing). The heartbeat thread of `live_control.py:117` and the store's own writer thread (`db_run_store.py:254`) sit
below the routing and are not callers of it.

### 5.2 `detached_board` reads `unlit`'s boards folder

`detached_run.boards_folder` (`tests/scenario/detached_run.py:132-134`) hard-codes `data_home/"agent-manager"/"boards"`;
`unlit` writes a detached board's log and report under its own data folder and prints that path
(`data_home/"unlit"/"boards"`; the sandbox's `agent-manager` link to `unlit`'s data, `replay_subject.py:29,153`, is not
what `unlit` prints). The replay adds `Seam(detached_run, "boards_folder", ...)` to `SEAMS["detached_board"]` returning
`sandbox.data_home / UNLIT_DATA / "boards"` (`UNLIT_DATA` from `replay_subject.py`), as `REPLACED_DATABASE` does for
the store. The seam changes where the check looks, never what it checks. After it, `detached_board`'s form is compared
with `expected_form`; the run-tree expectation already rewrites the recording's `agent-manager/boards` to
`unlit/boards`. The detached board's file stems stay masked by the frozen `board-file` mask.
`detached_board_pause_resume` does not use `boards_folder` (its module never names it) and gets no seam.

### 5.3 `board_down_comments` cannot be driven

The scenario downs comments by putting `BrdShim` (`tests/scenario/board_comments.py:73-95`) first on the sandbox's
`PATH`, a `brd` that fails every `brd comment ...`. `unlit` never starts a `brd` process: its board is the board module
in process, so the shim is never reached and no comment fails (`run 1 warnings: 0 comment warnings, expected 5`). A seam
in the test process cannot reach the `unlit` subprocess, and the replay gives `unlit` no fault switch of its own. This is
M5 §7 l. 147-149's case: the row is `left` with the reason, never forced, and the scenario is in neither `REPLAYED` nor
`CHECKED_ONLY` (its checks cannot pass without the comment failures the shim was to cause).

What the scenario proves (a comment the board refuses is a warning, stays pending and is posted on a later run) is
proved against `FakeBoardPort` by `tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`
and `::test_board_down_leaves_rows_pending_then_posts_them_later` (`docs/project/engine-test-map/test_comments.md:116`)
and `::test_three_failures_abandon_a_row_with_one_warning_each_flush` (l. 118). The plan confirms each name exists.

### 5.4 What a form that is not reproducible becomes

`board_stacks_on_blocker` and `board_three_chain` differ, after the fix, only in the order of the integrate branch's
`git log` and so the `<sha:N>` ranks the mask hands out by first appearance. Each is replayed at least three times
against the same `unlit` commit:

- if the diffs differ between runs, the form is not reproducible (R4 §5.4): the name goes to `CHECKED_ONLY`, its row is
  `left`, and it joins the replay map's Findings entry 4 (section 8). A mask is never widened and an expectation never
  rewrites the replay's form.
- if every run gives the same non-empty diff, it is a real ordering difference: the plan finds which merge `unlit`
  performs first against `am`'s (`board_run.py`'s recording lines named in the diff) and classifies it by 6.4.
- if every run is equal to the expected form, it goes to `REPLAYED`.

The same rule applies to any other scenario of the family whose re-runs disagree.

### 5.5 `REPLAYED` and `CHECKED_ONLY`

`REPLAYED` gains every scenario whose replay equals its expected form on every re-run (section 7); by the exploration,
`board_blocked_pair`, `board_claim_refused`, `board_two_blockers_refused`, `board_relaunch_stacks`, and, after 5.1 and
5.2, `board_two_independent`, `board_one_slot`, `board_escalated_blocks_dependent`, `detached_board` and
`detached_board_pause_resume` if they are equal. The order of `REPLAYED` is the order of the non-`left` rows of the
replay map, which `test_the_replay_map_has_one_row_per_scenario` requires: the board names where their rows stand
(after `parallel_relaunch_after_escalation`'s row and before `integrate_clean`'s for `board_*`; `detached_board` and
`detached_board_pause_resume` at rows 83 and 85).

`CHECKED_ONLY` gains the names section 5.4 or 6.4 sends there. No name is in both; `board_down_comments` is in neither.

## 6. Tests

### 6.1 The fix, failing test first

Written before 5.1's code; each fails before it and passes after. Tier: unit, the folder's (`xarch where`:
`tests/modules/runstore/adapters/` mirrors `adapters/`; the existing tests build `DbRunHolds` over a real SQLite file in
`tmp_path`, and these follow them).

| Test (`tests/modules/runstore/adapters/test_db_run_holds.py`) | Proves |
|---|---|
| `test_two_tasks_each_write_into_their_own_hold` | two asyncio tasks of one loop each `hold` a different run, then, interleaved (each awaits an event the other sets, no sleep), record a run row, a story row and a phase; each run's store holds only its own rows and events, and no `ValueError` is raised |
| `test_a_thread_started_from_a_holding_task_writes_into_its_hold` | a write made through `asyncio.to_thread` from the task that holds run A, while a later task holds run B, lands in A |
| `test_a_context_with_no_hold_writes_into_the_newest_open_hold` | a write from a context that took no hold goes into the newest open hold (the single-run behaviour is unchanged) |
| `test_a_context_whose_hold_was_released_falls_back_to_the_newest_open_hold` | after task A releases, a write from A's context goes into B's open hold, never into A's closed store; with none open, `NoRunOpenError` |
| `test_the_checkpoint_read_is_the_calling_contexts_run` | `latest_checkpoint` from task A answers A's checkpoint of a card both runs saved |

The existing tests of the file stay as they are and pass (the single-hold path).

### 6.2 End to end

The scenario tier is the end-to-end proof of 5.1, through the real wiring, real git, the real board and the stand-in:
`test_the_replay_matches_its_recording[board_two_independent]`, `[board_one_slot]`,
`[board_escalated_blocks_dependent]` (or their checked-only form if 5.4 or 6.4 sends one there). No acceptance test is
added: a board run with two concurrent milestones needs the stand-in harness, which only the scenario tier has.

### 6.3 The replays (scenario tier, CI `scenario` job)

`test_the_replay_matches_its_recording[<name>]` for each name added to `REPLAYED`,
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each added to `CHECKED_ONLY`, and
`test_as_am_undoes_as_unlit[<name>]` for each name added to `REPLAYED` (a failure there is a finding, never a changed
rename). Scenario tier because the proof is the whole run.

### 6.4 If a re-run shows a difference the exploration did not

Classify it by section 3's rule. An `unlit` defect gets a failing test first in the tier its owning module's folder
gives it, the fix there, a deviation section only if it departs from `am`, and a note in the scenario's map row. A
decided difference an expectation can express (a rewrite of the recording's form, never the replay's) gets an
`Expectation` in `replay_expected.py` naming its deviation section, with cases in
`test_each_expectation_rewrites_only_its_form` written first. A hiding mask or a non-reproducible form is a `## Findings`
entry ending with what closes it. A difference only a frozen-contract change could remove stops the card.

`detached_board_pause_resume` in particular: if it still times out in `named_runs` after 5.1, the cause is looked for
in the detached board's pause and its runs listing (`detach_board_service.py`, the `runs`/`status` reads), by this rule.

## 7. Verification

- Each of the eleven driven replays (all twelve but `board_down_comments`) runs at least three times against the
  final commit; a name goes in `REPLAYED` only if every run equals the expected form. Report the diff line counts of
  any that do not.
- `timeout 3600 uv run pytest tests/scenario -k board -q`: report the counts and the test ids it ran (the replays and
  checked-only cases of the family, the frozen recording tests whose names contain `board`, and any support test whose
  id contains `board`, such as the `board-init-names-unlit` expectation cases).
- `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not
  test_a_scenario_whose_form"`: the fast support tests, the map test included.
- `uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q`.
- The three gates.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.

## 8. The replay map

The twelve rows of `docs/project/engine-test-map/replay.md`:

- a name in `REPLAYED`: `unlit test` column
  `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`; verdict `deviation` with a link
  for each expectation that changes its recording (checked by dropping it: the expected form with it differs from the
  one without), `replayed` only if none does. `board_two_independent`, `board_one_slot` and
  `board_escalated_blocks_dependent` (and `detached_board_pause_resume` if 5.1 is what unblocked it) add
  "`unlit` fix: each run held in a process gets its own writes"; `detached_board` adds "replay seam:
  `detached_run.boards_folder` reads `unlit`'s boards folder".
- a name in `CHECKED_ONLY`: verdict `left`, empty `unlit test` column, note starting `card 03.5.9.5, `, giving the
  reason and naming `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`.
- `board_down_comments`: verdict `left`, empty `unlit` test, note `card 03.5.9.5, cannot be driven: ...` with 5.3's
  reason and a pointer to its Findings entry.

`## Findings`:

- The first line names `5ca8f66f` beside `77cfa7d5`, `39a191fc`, `7cdbb736` and `3c8f5d48`.
- Entry 4 (`parallel_one_lane`'s form is not reproducible) is joined by each board scenario 5.4 finds
  non-reproducible, with its measured diff counts; it still ends `Milestone 5, the maintainer's call.`
- A new entry: `board_down_comments` cannot be driven: `unlit` reaches its board in process, so the scenario's `brd`
  shim is never called and no comment fails; neither its form nor its checks run. The behaviour it records is proved
  against `FakeBoardPort` by the three tests of 5.3. Ends `Milestone 5, the maintainer's call.`

## 9. Out of scope

- The other replay families: `live_*`, `detached_*` other than `detached_board*`, `story_detached_*`, `signals_*`,
  `timeout_*` (card 03.5.9.6); `multi_*`, `store_*` (card 03.5.9.7). Their rows stay as they are.
- A fault switch in `unlit` for the board's comment writes, which `board_down_comments` would need; that is a new
  feature, the maintainer's call (section 8's Findings entry).
- Any change to a mask, a recording, a check, a scenario module or the stand-in.
- The milestone-5 map README section and the done-when list (story S10).

---

# 03.5.9.5 Replay: the board families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the twelve board-family scenarios against `unlit` (each `REPLAYED`, `CHECKED_ONLY`, or `left` as
not drivable), and fix the one `unlit` defect they expose: two milestone runs held at once in one process write into
each other's run.

**Architecture:** `DbRunHolds` (the `runstore` adapter behind `RunHolds` and `RunJournal`) keeps, in a module-level
`contextvars.ContextVar`, the tokens of the holds the calling context took or adopted. Every journal write and
`latest_checkpoint` go into the newest of those still open; a context with none open falls back to the newest hold
still open (today's behaviour), `NoRunOpenError` when none is. Every worker of a milestone run is started with
`asyncio.create_task`/`ensure_future`, `asyncio.to_thread` or `asyncio.run`, which copy the context, so a milestone's
lanes, steps, agents and integration write into its own hold. Then a replay seam points `detached_run.boards_folder` at
`unlit`'s boards folder, the twelve replays are re-run three times each, classified, and recorded in `REPLAYED` /
`CHECKED_ONLY` and the replay map.

**Tech Stack:** Python 3.13, `asyncio`, `contextvars`, pytest, `uv`, `ruff` (line length 140), `xarch`, SQLite.

**Spec:** `docs/superpowers/specs/03-5-9-5-replay-the-5ca8f66f.md` (prepended above).

## Global Constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, `masking.py`, checks,
  scenario modules (`board_run.py`, `board_comments.py`, `detached_run.py`, `detached_board_pause_resume.py`,
  `recorder.py`, `drive.py`, `sandbox.py`) and `fake_claude.py` are never edited. This plan creates no file under
  `tests/scenario/`.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.
- Another module is reached only through its `contract/`; a port lands only with its first user.
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card.
- The engine speaks as `unlit`; no other word changes.
- Waits are on events, files and pids, never a time budget; no test asserts on the wall clock (the new unit tests wait
  on `asyncio.Event`s only, no `sleep`).
- The replay runs in CI's `scenario` job, never under `uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only (no history, no
  comparison with `am`); no skip or xfail; no private name reached from a test; never loosen a guard, a gate, the
  profile or an existing test.
- The 5.1 fix restores `am`'s contract: no section in `docs/project/engine-deviations.md` for it, only a note in the
  affected map rows.
- Run `uv run xarch where <path>` before creating any file.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.
- Every replay run gets `timeout` (`timeout 1800` per probe, `timeout 3600` per family run). Never `pkill`/`killall`;
  only signal a PID you recorded. Never bare `git stash`; use a WIP commit to set work aside.

## Review Focus

1. **A grafo worker task that runs a second milestone after its first one released** (a board's dependent milestone
   picked up by the worker that ran its blocker, while a third milestone holds): the worker's context still names the
   released token, and the dependent's writes must go into the dependent's own hold, not into the third's. Pinned by
   Task 1's `test_a_context_that_held_twice_writes_into_its_newest_open_hold`.
2. **A workflow walked on a lane's thread with its own event loop** (`pygents_engine`'s `asyncio.run` inside
   `asyncio.to_thread(lane)`, then `ThreadBridge`'s `asyncio.to_thread` for each agent and step): the agent runner's
   phase, attempt and checkpoint writes must land in the lane's milestone. Pinned by Task 1's
   `test_an_event_loop_run_on_a_holding_tasks_thread_writes_into_its_hold`.
3. **A single-run process** (`unlit run --card`, a story run, `unlit resume`, a detached child that adopts): one hold
   at a time, taken in the main thread or a task; nothing may change. Pinned by Task 1's
   `test_a_context_with_no_hold_writes_into_the_newest_open_hold` and every existing test of
   `tests/modules/runstore/adapters/test_db_run_holds.py` (`test_an_adopted_lease_writes_under_its_token` among them),
   run in Task 1 Step 6, and the already-replayed scenarios run in Task 4 Step 2.
4. **A write after the context's own hold was released, with a sibling's hold open** (the milestone's `finally`
   releasing while another milestone still runs, then a late write from a leftover worker): it must never reach the
   closed store; it goes into the open hold, and with none open raises `NoRunOpenError`. Pinned by Task 1's
   `test_a_context_whose_hold_was_released_falls_back_to_the_newest_open_hold`.
5. **A milestone's write made on a thread that does not copy the context** (`threading.Thread`, `run_in_executor`):
   it would fall back to the newest hold and land in the wrong run. Pinned by Task 1 Step 7's audit: a `grep` that
   must list only the two runstore threads below the routing (the heartbeat and the store's writer); a new hit fails
   the step and is changed to copy the context before the task is committed.

---

### Task 1: `runstore` — each run held in a process gets its own writes

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_holds.py` (imports; class docstring l. 41-43; `_enter` l. 203-210;
  `_current` l. 213-217; the docstrings of `hold`, `adopt`, `latest_checkpoint`, `enqueue_comment`,
  `mark_comment_posted`, `record_comment_failure`, `record_phase`, `record_subtask`, `save_checkpoint`)
- Modify: `unlit/modules/runstore/application/ports/run_holds.py` (the `RunHolds` docstring l. 12-14; `hold` and
  `adopt` docstrings)
- Test: `tests/modules/runstore/adapters/test_db_run_holds.py` (append; existing tests unchanged)

**Interfaces:**
- Consumes: the existing `World` fixture of `test_db_run_holds.py` (`world.holds: DbRunHolds`, `world.queries:
  RunQueries`, `world.client: SqliteClient`, `world.repo: Path`, `world.run(run_id, status) -> dict`), constants `RUN`,
  `OTHER`, `NOW`, `PHASE`.
- Produces: no new public name. `DbRunHolds` keeps every signature; its routing changes as the spec's 5.1 contract
  says. Later tasks rely only on the behaviour (two concurrent milestones of a board no longer escalate with
  `store is bound to run`).

`xarch where tests/modules/runstore/adapters/test_db_run_holds.py` gives the unit tier (the file exists); no file is
created in this task.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runstore/adapters/test_db_run_holds.py` (all names it uses are already imported at the top of
the file: `asyncio`, `pytest`, `StoryRun`, `SubtaskRun`, `DbEvents`, `NoRunOpenError`, `CheckpointEntry`):

```python
THIRD = "20261204T000002Z-cccccccc"


def tree_of(world: World, run_id: str, story_id: str, card_id: str) -> None:
    world.holds.record_run(world.run(run_id))
    world.holds.record_story(StoryRun(card_id=story_id, title="Story", level=0, status="started").model_dump(mode="json"))
    world.holds.record_subtask_row(
        story_id,
        SubtaskRun(card_id=card_id, branch=f"m5/{card_id}", base_branch="main", status="started").model_dump(mode="json"),
    )
    world.holds.record_phase(story_id, card_id, PHASE)


def stories_of(world: World, run_id: str) -> list[str]:
    loaded = world.queries.load_run(run_id)
    return [] if loaded is None else [story.card_id for story in loaded.stories]


def event_stories_of(world: World, run_id: str) -> set[str]:
    return {row.story_id for row in DbEvents(world.client).read_run(run_id) if row.story_id is not None}


async def holding(
    world: World,
    run_id: str,
    held: asyncio.Event,
    theirs_held: asyncio.Event,
    wrote: asyncio.Event,
    theirs_wrote: asyncio.Event,
    write: Callable[[], Awaitable[object]],
) -> object:
    token = world.holds.hold(world.repo, run_id, ())
    try:
        held.set()
        await theirs_held.wait()
        return await write()
    finally:
        wrote.set()
        await theirs_wrote.wait()
        world.holds.release(token, failed=False)


async def side_by_side(
    world: World, first: Callable[[], Awaitable[object]], second: Callable[[], Awaitable[object]],
) -> list[object]:
    a_held, b_held, a_wrote, b_wrote = asyncio.Event(), asyncio.Event(), asyncio.Event(), asyncio.Event()
    return await asyncio.gather(
        holding(world, RUN, a_held, b_held, a_wrote, b_wrote, first),
        holding(world, OTHER, b_held, a_held, b_wrote, a_wrote, second),
    )


async def taken(world: World, run_id: str) -> str:
    return world.holds.hold(world.repo, run_id, ())


def test_two_tasks_each_write_into_their_own_hold(world: World) -> None:
    async def first() -> None:
        tree_of(world, RUN, "s1", "c1")

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (
        stories_of(world, RUN), stories_of(world, OTHER), event_stories_of(world, RUN), event_stories_of(world, OTHER),
    ) == (["s1"], ["s2"], {"s1"}, {"s2"})


def test_a_thread_started_from_a_holding_task_writes_into_its_hold(world: World) -> None:
    async def first() -> None:
        await asyncio.to_thread(tree_of, world, RUN, "s1", "c1")

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == (["s1"], ["s2"])


def test_an_event_loop_run_on_a_holding_tasks_thread_writes_into_its_hold(world: World) -> None:
    async def walk() -> None:
        tree_of(world, RUN, "s1", "c1")

    async def first() -> None:
        await asyncio.to_thread(asyncio.run, walk())

    async def second() -> None:
        tree_of(world, OTHER, "s2", "c2")

    asyncio.run(side_by_side(world, first, second))
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == (["s1"], ["s2"])


def test_a_context_with_no_hold_writes_into_the_newest_open_hold(world: World) -> None:
    first = asyncio.run(taken(world, RUN))
    second = asyncio.run(taken(world, OTHER))
    tree_of(world, OTHER, "s2", "c2")
    world.holds.release(second, failed=False)
    world.holds.release(first, failed=False)
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == ([], ["s2"])


def test_a_context_whose_hold_was_released_falls_back_to_the_newest_open_hold(world: World) -> None:
    async def main() -> None:
        world.holds.release(world.holds.hold(world.repo, RUN, ()), failed=False)
        other = await asyncio.create_task(taken(world, OTHER))
        tree_of(world, OTHER, "s2", "c2")
        world.holds.release(other, failed=False)
        with pytest.raises(NoRunOpenError):
            world.holds.record_run(world.run(RUN))

    asyncio.run(main())
    assert (stories_of(world, RUN), stories_of(world, OTHER)) == ([], ["s2"])


def test_a_context_that_held_twice_writes_into_its_newest_open_hold(world: World) -> None:
    async def main() -> None:
        world.holds.release(world.holds.hold(world.repo, THIRD, ()), failed=False)
        token = world.holds.hold(world.repo, RUN, ())
        other = await asyncio.create_task(taken(world, OTHER))
        tree_of(world, RUN, "s1", "c1")
        world.holds.release(other, failed=False)
        world.holds.release(token, failed=False)

    asyncio.run(main())
    assert (stories_of(world, RUN), stories_of(world, OTHER), stories_of(world, THIRD)) == (["s1"], [], [])


def test_the_checkpoint_read_is_the_calling_contexts_run(world: World) -> None:
    async def mine() -> object:
        tree_of(world, RUN, "s1", "c1")
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
        return world.holds.latest_checkpoint("c1", turn_only=False)

    async def theirs() -> None:
        tree_of(world, OTHER, "s1", "c1")
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "b"}, NOW, None))
        world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "parked", {"name": "b"}, NOW, None))

    async def both() -> list[object]:
        a_held, b_held, a_wrote, b_wrote = asyncio.Event(), asyncio.Event(), asyncio.Event(), asyncio.Event()
        return await asyncio.gather(
            holding(world, OTHER, b_held, a_held, b_wrote, a_wrote, theirs),
            holding(world, RUN, a_held, b_held, a_wrote, b_wrote, mine),
        )

    _, latest = asyncio.run(both())
    assert isinstance(latest, Checkpoint) and (latest.run_id, latest.seq, latest.reason) == (RUN, 0, "turn")
```

Add these imports at the top of the file, in their sorted places:

```python
from collections.abc import Awaitable, Callable
```

```python
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
```

How the interleave works: each task holds its run, sets `held`, and waits for the other's `held`, so both holds are
open before either writes; each then writes and waits, in its `finally`, for the other's `wrote` before releasing, so
neither hold closes while the other writes (and a write that raises still sets `wrote`, so the test fails instead of
hanging).

- [ ] **Step 2: Run the new tests to verify the routing ones fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_holds.py -q`
Expected: 5 FAILED, every other test passing:
`test_two_tasks_each_write_into_their_own_hold`, `test_a_thread_started_from_a_holding_task_writes_into_its_hold`,
`test_an_event_loop_run_on_a_holding_tasks_thread_writes_into_its_hold`,
`test_a_context_that_held_twice_writes_into_its_newest_open_hold` and
`test_the_checkpoint_read_is_the_calling_contexts_run`, each with
`ValueError: store is bound to run '...' but was handed run '...'` (or, for the checkpoint test, the other run's
checkpoint). `test_a_context_with_no_hold_writes_into_the_newest_open_hold` and
`test_a_context_whose_hold_was_released_falls_back_to_the_newest_open_hold` PASS already: they pin the fallback the
fix keeps (spec 5.1, "as today"), so they cannot fail before it. (The planner measured exactly this split, 5 failed and
2 passed, against `7b9b656`.)

- [ ] **Step 3: Route the writes by context**

In `unlit/modules/runstore/adapters/db_run_holds.py`:

(a) Add the import between `from collections.abc import ...` and `from dataclasses import dataclass` (ruff's import
sorting, `I001`, rejects it anywhere else, e.g. right after `import threading`):

```python
from contextvars import ContextVar
```

(b) After the `_Held` dataclass, add:

```python
_HELD: ContextVar[tuple[str, ...]] = ContextVar("unlit_runstore_held", default=())
```

(c) Replace the class docstring with:

```python
    """`RunHolds` and `RunJournal` over the run database: each hold is a store of its own run and a `Lease` on it.

    A hold belongs to the context that took or adopted it, and to every task and thread started from that context
    afterwards with the context copied. Every journal write, and `latest_checkpoint`, go into the newest open hold of
    the calling context; when the calling context has none open, into the newest hold still open; with none open,
    `NoRunOpenError`. Safe to call from several threads."""
```

(d) Replace `_enter` with:

```python
    def _enter(self, store: DbRunStore, lease: Lease) -> None:
        try:
            lease.__enter__()
        except BaseException:
            store.close()
            raise
        with self._lock:
            self._open[lease.token] = _Held(store, lease)
        _HELD.set((*_HELD.get(), lease.token))
```

(e) Replace `_current` with:

```python
    def _current(self) -> DbRunStore:
        mine = _HELD.get()
        with self._lock:
            for token in reversed(mine):
                held = self._open.get(token)
                if held is not None:
                    return held.store
            if not self._open:
                raise NoRunOpenError()
            return next(reversed(self._open.values())).store
```

(f) Docstrings of the public methods (bodies unchanged):

- `hold`: `"""Open `run_id`'s store in `root`'s project and enter a `Lease` with `claims`; answer its token. The hold
  becomes the calling context's. The lease's refusals propagate with the store closed and nothing held."""`
- `adopt`: `"""Open `run_id`'s store and adopt the lease `token`; the hold becomes the calling context's.
  `LeaseLostError` propagates with the store closed."""`
- `release`: `"""Exit the hold `token`'s lease, cleanly or as after a failure, then close its store whatever happens,
  whichever context calls it."""`
- `latest_checkpoint`: `"""The latest checkpoint of `card_id` in the run of the hold the calling context writes
  into, of reason `turn` only with `turn_only`."""`
- `enqueue_comment`: `"""Queue the comment through the store of the hold the calling context writes into, once per
  key."""`
- `mark_comment_posted`: `"""Mark `key` posted through the store of the hold the calling context writes into."""`
- `record_comment_failure`: `"""Count one failed post of `key` through the store of the hold the calling context
  writes into."""`
- `record_phase`: `"""`RunJournal.record_phase` into the hold the calling context writes into."""`
- `record_subtask`: `"""`RunJournal.record_subtask` into the hold the calling context writes into."""`
- `save_checkpoint`: `"""`RunJournal.save_checkpoint` into the hold the calling context writes into."""`

Keep every line within 120 characters, wrapping a docstring as the file already does.

- [ ] **Step 4: State the routing rule on the port**

In `unlit/modules/runstore/application/ports/run_holds.py`, replace the `RunHolds` class docstring with:

```python
    """The runs this process holds: their leases, their claims, the control requests addressed to them, and the writes
    made into them. `root` is a located repository folder.

    A hold belongs to the context that took or adopted it: the current task, or the current thread when no task runs,
    and every task and thread started from it afterwards with the context copied (`asyncio.create_task`,
    `asyncio.to_thread`, `asyncio.run`). A context started before the hold, or a sibling task, is not affected. A
    write, and `latest_checkpoint`, go into the newest open hold of the calling context; when the calling context has
    none open (it never held one, or its holds were released), into the newest hold still open; with none open,
    `NoRunOpenError`. `release` ends a hold whichever context calls it. Every write is fenced by the lease of the hold
    it goes into, `LeaseLostError` once that is lost."""
```

and append to the `hold` docstring's first sentence, and to `adopt`'s, the sentence `The hold becomes the calling
context's.` (after "answer the lease's token." in `hold`, after "and open its records." in `adopt`). Change
`latest_checkpoint`'s "in the held run" to "in the run of the hold the calling context writes into".

- [ ] **Step 5: Run the file to verify everything passes**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_holds.py -q`
Expected: all pass (the 7 new tests and every existing one).

- [ ] **Step 6: Run the runstore, runs and acceptance tests**

Run: `uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q`
Expected: all pass.

- [ ] **Step 7: Audit every place a milestone's journal write is made from**

Run:
```bash
grep -rn "threading.Thread\|run_in_executor\|ThreadPoolExecutor\|to_thread\|create_task\|ensure_future\|asyncio.run(\|TaskGroup\|copy_context\|Context()" unlit --include=*.py
```
Expected: exactly these hits (line numbers may shift by a few), each classified as below. A hit not in this table that
starts a thread with `threading.Thread`, `run_in_executor` or a `ThreadPoolExecutor`, or runs work in a fresh
`contextvars.Context()`, and can reach a `RunRecords`, `OutboxRecords` or `RunJournal` write, must be changed to copy
the context (`asyncio.to_thread`, or `contextvars.copy_context().run` as the thread's target) with a unit test in its
module's tier before this task is committed.

| Hit | Context | Writes |
|---|---|---|
| `runs/application/services/board_run_service.py:106` `asyncio.run(self._board(...))` | copied from the CLI thread; no hold yet | the board writes nothing itself |
| `runs/adapters/grafo_graph_runner.py:77-78` `ensure_future` | copied from the caller; for a board no hold yet, for a milestone's lanes the milestone's task after its hold | through the nodes |
| `grafo` `TreeExecutor` workers (`.venv/.../grafo/executor.py:96,108`, `asyncio.create_task`) | copied from the executor task or from a worker after its node ended (its hold released, Review Focus 1) | a milestone node: `hold` sets the milestone's token in the worker's context, then every write below |
| `runs/application/services/milestone_run_service.py:52` `asyncio.run(self.run_async(...))` | copied from the CLI thread | through `run_async`, whose `recorded` holds in the task |
| `runs/application/services/milestone_engine_service.py:269` `_to_completion` (`asyncio.to_thread`) | copied from the milestone's task after its hold | Integrate's story and subtask rows, its resolver's workflow |
| `runstore/adapters/live_control.py:248-249` (`ensure_future(work)`, `create_task(watch)`) | copied from the milestone's task after its hold | `work` is the supervisor (all lanes); `watch` reads controls through the store directly, below the routing |
| `runstore/adapters/live_control.py:219,221,267,270` `asyncio.to_thread` | copied | store calls below the routing (`pending_controls`, `mark_control_handled`, `close_window`) |
| `runstore/adapters/live_control.py:117` heartbeat `threading.Thread` | not copied | below the routing: the lease's own store, never a journal write |
| `runstore/adapters/db_run_store.py:254` writer `threading.Thread` | not copied | below the routing: executes jobs already routed to its store |
| `runstore/adapters/db_run_holds.py:142` `controlled` (`asyncio.run`, `asyncio.to_thread`) | copied from the caller after its hold | the card run's work |
| `runs/application/services/supervise_service.py:82` `_slotted` (`asyncio.to_thread(lane)`) | copied from a grafo worker of the milestone | the lane: story, subtask, bases rows, comments, the workflow |
| `workflow/adapters/pygents_engine.py:40` `asyncio.run(self._walk(plan))` | copied from the lane's thread | the walk: step runner, agent runner, checkpoints (Review Focus 2) |
| `workflow/adapters/thread_bridge.py:50,73` `asyncio.to_thread` | copied from the walk's task | agent runner's phase and attempt rows, step runner's subtask and phase rows, checkpoint service |
| `runs/application/controller.py:313` `asyncio.run(self._story.run(...))` | copied from the CLI thread | a story run: one hold at a time |
| `runs/application/services/detach_run_service.py:186` `asyncio.run(self._engine.run(...))` | copied from the detached child's thread after its adopt | one run per process |

The `_HELD` var is also read by `latest_checkpoint`, so `task_resume_service.py:84` (inside its hold, main thread) and
`checkpoint_service.py` (on the walk's threads) read their own run.

- [ ] **Step 8: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_holds.py unlit/modules/runstore/application/ports/run_holds.py \
  tests/modules/runstore/adapters/test_db_run_holds.py
git commit -m "fix(runstore): each run held in a process gets its own writes, routed by the calling context's hold"
```

---

### Task 2: The `detached_board` replay seam reads `unlit`'s boards folder

**Files:**
- Modify: `tests/scenario/replay_seams.py` (imports; a new function `unlit_boards_folder` and constant `UNLIT_BOARDS`
  before `SEAMS`; `SEAMS` gains `"detached_board"`; the `SEAMS` docstring)
- Test: `tests/scenario/test_replay_runs.py` (one fast support test, appended after
  `test_a_checked_only_scenario_is_never_also_replayed`)

**Interfaces:**
- Consumes: `tests.scenario.replay_subject.UNLIT_DATA` (`"unlit"`, already imported in `replay_seams.py`),
  `tests.scenario.replay_subject.build_replay_sandbox(folder: Path) -> Sandbox` (already imported in
  `test_replay_runs.py`), `tests.scenario.detached_run.boards_folder(sandbox: Sandbox) -> Path`.
- Produces: `tests.scenario.replay_seams.unlit_boards_folder(sandbox: Sandbox) -> Path`,
  `tests.scenario.replay_seams.UNLIT_BOARDS: Seam`, `SEAMS["detached_board"] == (UNLIT_BOARDS,)`.

- [ ] **Step 1: Write the failing support test**

In `tests/scenario/test_replay_runs.py`, extend the import from `tests.scenario.replay_seams`:

```python
from tests.scenario.replay_seams import SEAMS, UNLIT_BOARDS, check_form, unlit_boards_folder
```

and add `detached_run` to the `from tests.scenario import ...` line:

```python
from tests.scenario import detached_run, drive, recorder, recording, sandbox
```

Then append after `test_a_checked_only_scenario_is_never_also_replayed`:

```python
def test_the_detached_board_reads_unlits_boards_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        unlit_boards_folder(built),
        SEAMS["detached_board"],
        (UNLIT_BOARDS.owner, UNLIT_BOARDS.name),
        UNLIT_BOARDS.wrap(detached_run.boards_folder),
    ) == (built.data_home / "unlit" / "boards", (UNLIT_BOARDS,), (detached_run, "boards_folder"), unlit_boards_folder)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k test_the_detached_board_reads_unlits_boards_folder`
Expected: ERROR at collection, `ImportError: cannot import name 'UNLIT_BOARDS' from 'tests.scenario.replay_seams'`.

- [ ] **Step 3: Add the seam**

In `tests/scenario/replay_seams.py`:

(a) Imports: add `from pathlib import Path` after `from datetime import datetime`; change
`from tests.scenario import contract_control, contract_reads, contract_run, store_contention` to

```python
from tests.scenario import contract_control, contract_reads, contract_run, detached_run, store_contention
```

and add, after `from tests.scenario.feed_contract import Feed`:

```python
from tests.scenario.sandbox import Sandbox
```

(b) After `REPLACED_DATABASE = ...` and its docstring, add:

```python
def unlit_boards_folder(sandbox: Sandbox) -> Path:
    """The folder `unlit` writes a detached board's log and report to, under the sandbox's data folder."""
    return sandbox.data_home / UNLIT_DATA / "boards"


UNLIT_BOARDS = Seam(detached_run, "boards_folder", lambda _: unlit_boards_folder)
"""`detached_run.boards_folder`, which names `am`'s boards folder, made to name `unlit`'s."""
```

(c) In `SEAMS`, after the `"feed_replaced_smaller"` entry, add:

```python
    "detached_board": (UNLIT_BOARDS,),
```

(d) In the `SEAMS` docstring, after "the two replaced-database feeds remove `runs.db`" replace the final `.` with
`; `detached_board`'s check looks for the board's log and report in `unlit`'s boards folder (deviation "The run tree
lies in `unlit`'s data folder").` so the docstring ends:

```python
"""... the two replaced-database
feeds remove `runs.db`; `detached_board`'s check looks for the board's log and report in `unlit`'s boards folder
(deviation "The run tree lies in `unlit`'s data folder")."""
```

(rewrap to the file's width; the rest of the docstring is unchanged).

- [ ] **Step 4: Run the support tests**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
```
Expected: all pass, the new test included.

- [ ] **Step 5: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/replay_seams.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): the detached_board replay reads unlit's boards folder"
```

---

### Task 3: Replay the twelve board scenarios and record them

**Files:**
- Modify: `tests/scenario/replay_subject.py` (`REPLAYED` and `CHECKED_ONLY` only)
- Modify: `docs/project/engine-test-map/replay.md` (the twelve rows, l. 69-78, 83, 85; `## Findings`)
- Possibly modify (only per spec 6.4): `tests/scenario/replay_expected.py`, `tests/scenario/test_replay_runs.py`,
  `docs/project/engine-deviations.md`, and an `unlit` module with its failing test first
- Create outside the repository: `/tmp/replay-5ca8f66f/probe.py`, `/tmp/replay-5ca8f66f/links.py` (measuring scripts,
  never committed)

**Interfaces:**
- Consumes: Task 1's fix; Task 2's `SEAMS["detached_board"]`; `tests.scenario.replay_subject.replay(name, folder)`,
  `CHECK_SEAMS`, `in_am_form`; `tests.scenario.replay_expected.expected_form(name)`, `EXPECTATIONS`;
  `tests.scenario.replay_seams.SEAMS`, `check_form(name)`; `tests.scenario.recorder.CHECKS`;
  `tests.scenario.recording.dump`, `load`, `RECORDINGS_DIR`; `tests.scenario.masking.as_unlit`.
- Produces: `REPLAYED` and `CHECKED_ONLY` together holding the eleven driven names, each exactly once;
  `board_down_comments` in neither.

- [ ] **Step 1: Write the probe (outside the repository)**

Create `/tmp/replay-5ca8f66f/probe.py`. It applies the same seams `_apply_seams` in `test_replay_runs.py` applies
(the process ends after one scenario, so nothing is restored):

```python
import difflib
import sys
import tempfile
from pathlib import Path

from tests.scenario import recorder, recording
from tests.scenario.replay_expected import expected_form
from tests.scenario.replay_seams import SEAMS, check_form
from tests.scenario.replay_subject import CHECK_SEAMS, in_am_form, replay

name, out = sys.argv[1], Path(sys.argv[2])
for module, attribute in [CHECK_SEAMS[name]] if name in CHECK_SEAMS else []:
    setattr(module, attribute, in_am_form(getattr(module, attribute)))
for seam in SEAMS.get(name, ()):
    if isinstance(seam.owner, dict):
        seam.owner[seam.name] = seam.wrap(seam.owner[seam.name])
    else:
        setattr(seam.owner, seam.name, seam.wrap(getattr(seam.owner, seam.name)))
try:
    with tempfile.TemporaryDirectory() as folder:
        value = replay(name, Path(folder))
except Exception as error:
    print(f"{name}\traised={type(error).__name__}: {error}", flush=True)
    raise SystemExit(0)
failures = recorder.CHECKS[name](check_form(name)(value))
expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
diff = list(difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm=""))
out.write_text("\n".join(diff), encoding="utf-8")
print(f"{name}\tcheck_failures={len(failures)}\tdiff_lines={len(diff)}\t{failures[:3]}", flush=True)
```

- [ ] **Step 2: Run each of the eleven driven scenarios three times**

From the worktree root:
```bash
mkdir -p /tmp/replay-5ca8f66f/out
for round in 1 2 3; do
  for name in board_two_independent board_blocked_pair board_escalated_blocks_dependent board_one_slot \
      board_claim_refused board_two_blockers_refused board_stacks_on_blocker board_three_chain board_relaunch_stacks \
      detached_board detached_board_pause_resume; do
    PYTHONPATH=. timeout 1800 uv run python /tmp/replay-5ca8f66f/probe.py "$name" "/tmp/replay-5ca8f66f/out/$name.$round.diff"
  done
done 2>&1 | tee /tmp/replay-5ca8f66f/rounds.txt
```
Expected, by the exploration (spec section 2) with Tasks 1 and 2 landed: `check_failures=0` for all eleven;
`diff_lines=0` in all three rounds for `board_blocked_pair`, `board_claim_refused`, `board_two_blockers_refused`,
`board_relaunch_stacks`, and, now that the fix has landed, for `board_two_independent`, `board_one_slot`,
`board_escalated_blocks_dependent`; `detached_board` reaching its form (its check passing with Task 2's seam);
`board_stacks_on_blocker` and `board_three_chain` differing only in `git log` order / `<sha:N>` ranks (34 and 176
lines in the exploration). `detached_board_pause_resume` either reaches its form (5.1 unblocked it) or still prints
`raised=RecordingError: timed out waiting for the board's two runs to be listed and named`. Keep `rounds.txt`: its
counts go in the report and the Findings.

If a scenario raises, or a check fails, and it is not `detached_board_pause_resume`'s timeout: stop and classify by
spec section 6.4 using superpowers:systematic-debugging. An `unlit` defect gets a failing test first in the tier its
owning module's folder gives it (`uv run xarch where <path>`), the fix there, a deviation section only if the fix
departs from `am`, and a note in the scenario's map row; then re-run this step for that scenario.

- [ ] **Step 3: If `detached_board_pause_resume` still times out, find the cause**

Only when Step 2 printed `raised=RecordingError` for it. Read where it waits
(`tests/scenario/detached_board_pause_resume.py:232`, `named_runs`) to see which listing it polls and what it expects
(two runs, each with a name), then run the scenario once with a kept folder and read what `unlit runs` answered:

```bash
PYTHONPATH=. timeout 1800 uv run python - <<'EOF'
from pathlib import Path
from tests.scenario.replay_subject import replay
folder = Path("/tmp/replay-5ca8f66f/dbpr")
folder.mkdir(parents=True, exist_ok=True)
try:
    replay("detached_board_pause_resume", folder)
except Exception as error:
    print(type(error).__name__, error)
EOF
ls /tmp/replay-5ca8f66f/dbpr/sandbox/data/unlit/boards
cat /tmp/replay-5ca8f66f/dbpr/sandbox/data/unlit/boards/*.log | tail -50
```

Look in `unlit/modules/runs/application/services/detach_board_service.py` and the `runs`/`status` reads for why the
board's two runs are not listed or named, and classify by spec 6.4: an `unlit` defect gets its failing test first and
the fix, a deviation section only if it departs from `am`; a difference only a frozen-contract change could remove
stops the card (report it). If it is a case the replay cannot drive without editing the scenario, it is `left` with the
reason as `board_down_comments` is (spec 5.3's rule), named in neither tuple, with a Findings entry ending
`Milestone 5, the maintainer's call.` Re-run Step 2's loop for it afterwards.

- [ ] **Step 4: Check reproducibility and classify each of the eleven**

Apply these rules in order, per scenario, over its three rounds:

1. `diff_lines=0` in all three rounds → `REPLAYED`.
2. The counts differ between rounds → `CHECKED_ONLY`, not reproducible (spec 5.4); it joins Findings entry 4.
3. The same non-zero count in every round: compare the three diffs (`diff /tmp/replay-5ca8f66f/out/<name>.1.diff
   /tmp/replay-5ca8f66f/out/<name>.2.diff`). If they differ in content → rule 2. If identical and only `git log` order
   / `<sha:N>` ranks differ, it is a real ordering difference: find in the diff which merge `unlit` performs first
   against `am`'s (the recording's lines are named by the diff's `-` lines; `grep -n "Merge" tests/scenario/recordings/<name>.json`),
   and classify it by spec 6.4 (an `unlit` defect → failing test and fix; a decided difference an expectation can
   express → an `Expectation` in `replay_expected.py` naming its deviation section, its cases written first in
   `test_each_expectation_rewrites_only_its_form`; otherwise a Findings entry).
4. Anything else → spec 6.4 as in rule 3.

If a rule-2 or rule-3 name has fewer than three rounds that disagree only by order, run two more rounds of it before
deciding; never widen a mask and never rewrite the replay's form.

- [ ] **Step 5: Confirm each `REPLAYED` name's links**

Create `/tmp/replay-5ca8f66f/links.py`:

```python
import sys

from tests.scenario import recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS, expected_form


def without(name, dropped):
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    value = {key: item for key, item in renamed.items() if key != "am"}
    for expectation in EXPECTATIONS:
        if expectation is not dropped:
            value = expectation.rewrite(value)
    return value


for name in sys.argv[1:]:
    full = expected_form(name)
    print(name, [f"{e.name}#{e.deviation}" for e in EXPECTATIONS if without(name, e) != full])
```

Run it over every name Step 4 put in `REPLAYED`:
```bash
PYTHONPATH=. uv run python /tmp/replay-5ca8f66f/links.py <names...>
```
The planner ran it against `7b9b656`: `board_two_blockers_refused` → `[]`; `detached_board_pause_resume` →
`run-tree`, `iso-datetime`, `hello-version`; every other board name → `run-tree`, `iso-datetime`. If an expectation was
added in Step 4, re-run it and use its output.

- [ ] **Step 6: Extend `REPLAYED` and `CHECKED_ONLY`**

In `tests/scenario/replay_subject.py`. The exploration's likely classification, which Step 4 decides (the two
`git log` scenarios as not reproducible, as `parallel_one_lane` was), is:

```python
REPLAYED: tuple[str, ...] = (
    "one_card_run",
    "wiring_card_run",
    "wiring_critic_spec_once",
    "wiring_critic_plan_once",
    "wiring_critic_spec_twice",
    "wiring_critic_both_once",
    "wiring_ignored_documents",
    "wiring_usage_limit_far",
    "wiring_usage_limit_waited",
    "story_blocked_refused",
    "story_two_in_sequence",
    "feed_snapshot_race",
    "feed_cursor_above_head",
    "feed_cursor_at_head",
    "feed_replaced_larger",
    "feed_replaced_smaller",
    "feed_from_now",
    "feed_refusals",
    "feed_since_seq_resume",
    "milestone_card_killed_in_plan",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "board_two_independent",
    "board_blocked_pair",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "board_claim_refused",
    "board_two_blockers_refused",
    "board_relaunch_stacks",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "detached_board",
    "detached_board_pause_resume",
    "contract_am",
    "contract_run",
    "contract_status",
    "contract_runs",
    "contract_events",
    "contract_logs",
    "contract_watch",
    "contract_pause",
    "contract_cancel",
    "contract_reset",
)
```

```python
CHECKED_ONLY: tuple[str, ...] = (
    "contract_backup",
    "contract_resume",
    "milestone_review_fail_relaunch",
    "milestone_parked_continues",
    "parallel_one_lane",
    "parallel_relaunch_after_escalation",
    "board_stacks_on_blocker",
    "board_three_chain",
)
```

Adjust to Step 4's result: a name Step 4 found equal in all rounds goes to `REPLAYED` at its map position, one it sent
to `CHECKED_ONLY` leaves `REPLAYED`; `detached_board_pause_resume` is in `REPLAYED` only if every round reached its
form equal, else where Step 3 decided. The order of `REPLAYED` is the order of the non-`left` rows of the replay map
(the board rows in the map's order `board_two_independent`, `board_blocked_pair`, `board_escalated_blocks_dependent`,
`board_one_slot`, `board_claim_refused`, `board_two_blockers_refused`, `board_stacks_on_blocker`, `board_three_chain`,
`board_relaunch_stacks`, between `parallel_two_lanes` and `integrate_clean`; `detached_board`, then
`detached_board_pause_resume`, between `integrate_red_suite` and `contract_am`). `board_down_comments` is in neither.
Docstrings stay.

- [ ] **Step 7: Update the replay map**

In `docs/project/engine-test-map/replay.md`:

(a) The Findings' first line becomes:

```markdown
None of the replays of cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48` and `5ca8f66f` shows a difference that a
mask hid.
```

(b) Entry 4 becomes (with the two board scenarios if Step 4 sent them there; fill every count from `rounds.txt` — no
placeholder may be committed):

```markdown
4. `parallel_one_lane`'s, `board_stacks_on_blocker`'s and `board_three_chain`'s forms are not reproducible: the order
   of the integrate branch's `git log`, and so the `<sha:N>` ranks the mask hands out by first appearance, follows
   which second each concurrent lane's commits land in, so three replays of the same `unlit` commit differed from the
   expected form by 156, 162 and 162 diff lines (`parallel_one_lane`), <B1>, <B2> and <B3>
   (`board_stacks_on_blocker`) and <C1>, <C2> and <C3> (`board_three_chain`). Their own checks still run against
   `unlit`. Milestone 5, the maintainer's call.
```

(c) Append entry 5:

```markdown
5. `board_down_comments` cannot be driven: the scenario downs comments with a `brd` shim first on the sandbox's
   `PATH` that fails every `brd comment`, and `unlit` reaches its board in process, so the shim is never called and
   no comment fails (`run 1 warnings: 0 comment warnings, expected 5`); neither its form nor its checks run. What it
   records, a comment the board refuses is a warning, stays pending and is posted on a later run, is proved against
   `FakeBoardPort` by `tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`,
   `::test_board_down_leaves_rows_pending_then_posts_them_later` and
   `::test_three_failures_abandon_a_row_with_one_warning_each_flush`. A fault switch in `unlit` for the board's comment
   writes would let the replay drive it. Milestone 5, the maintainer's call.
```

If Step 3 found `detached_board_pause_resume` cannot be driven, add an entry 6 for it in the same shape, with the
measured reason.

(d) Replace the ten board rows (l. 69-78) with, for the likely classification:

```markdown
| `board_two_independent` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_two_independent]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); `unlit` fix: each run held in a process gets its own writes |
| `board_blocked_pair` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_blocked_pair]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `board_escalated_blocks_dependent` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_escalated_blocks_dependent]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); `unlit` fix: each run held in a process gets its own writes |
| `board_one_slot` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_one_slot]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); `unlit` fix: each run held in a process gets its own writes |
| `board_claim_refused` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_claim_refused]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `board_two_blockers_refused` | replayed | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_two_blockers_refused]` |  |
| `board_stacks_on_blocker` | left |  | card 03.5.9.5, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[board_stacks_on_blocker]` runs its own checks against `unlit` |
| `board_three_chain` | left |  | card 03.5.9.5, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[board_three_chain]` runs its own checks against `unlit` |
| `board_relaunch_stacks` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[board_relaunch_stacks]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `board_down_comments` | left |  | card 03.5.9.5, cannot be driven: `unlit` reaches its board in process, so the scenario's `brd` shim, which fails every `brd comment`, is never called and no comment fails; neither its form nor its checks run (Findings 5) |
```

and the two detached rows (l. 83 and l. 85) with:

```markdown
| `detached_board` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[detached_board]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); replay seam: `detached_run.boards_folder` reads `unlit`'s boards folder |
```

```markdown
| `detached_board_pause_resume` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[detached_board_pause_resume]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [hello version](../engine-deviations.md#the-followers-hello-carries-unlits-version-under-the-key-am); `unlit` fix: each run held in a process gets its own writes |
```

Rules for adjusting a row to Step 4's and Step 5's results:
- A `REPLAYED` name: its links are exactly Step 5's output for it (`deviation`), or none (`replayed`, empty note);
  `board_two_independent`, `board_one_slot` and `board_escalated_blocks_dependent` carry the fix note, and
  `detached_board_pause_resume` carries it only if Task 1 is what unblocked it (it timed out before and reaches its
  form now with no other change; if Step 3 made another fix, name that fix too, as `contract_watch`'s row does with
  `unlit` fixes).
- A `CHECKED_ONLY` name: `left`, empty `unlit test` column, note starting `card 03.5.9.5, ` with its reason and naming
  `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` (and the fix note in parentheses at the end for
  the three the fix unblocked).
- A name Step 3 found not drivable: `left`, note `card 03.5.9.5, cannot be driven: <reason> (Findings <n>)`.

- [ ] **Step 8: Run the fast support tests (the map test among them)**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
```
Expected: all pass, `test_the_replay_map_has_one_row_per_scenario` and
`test_a_checked_only_scenario_is_never_also_replayed` included. Then:
```bash
uv run pytest tests/architecture -q
```
Expected: all pass (`test_findings_name_their_closing.py` reads each Findings entry's closing sentence;
`test_map_rows_name_real_tests.py` each non-`left` row's test).

- [ ] **Step 9: Run the family**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k board -q -rA 2>&1 | tee /tmp/replay-5ca8f66f/family.txt
```
Expected: all pass; the ids include `test_the_replay_matches_its_recording[<name>]` and
`test_as_am_undoes_as_unlit[<name>]` for each `REPLAYED` board name,
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each `CHECKED_ONLY` one,
`test_the_detached_board_reads_unlits_boards_folder`, the frozen recording tests whose names contain `board`, and the
`board-init-names-unlit` expectation cases. A failing `test_as_am_undoes_as_unlit[<name>]` is a Finding (spec 6.4),
never a changed rename.

- [ ] **Step 10: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat main -- tests/scenario
```
Expected: all green; the diff lists only `tests/scenario/replay_seams.py`, `tests/scenario/replay_subject.py`,
`tests/scenario/test_replay_runs.py` (and `replay_expected.py` only if Step 4 added an expectation) plus the files of
earlier commits on this branch, all named `replay_*.py` or `test_replay_*.py`.

- [ ] **Step 11: Commit**

```bash
git add tests/scenario/replay_subject.py docs/project/engine-test-map/replay.md
git commit -m "test(scenario): replay the board scenarios against unlit; the non-reproducible forms are left and their checks run, board_down_comments cannot be driven"
```
(Add `tests/scenario/replay_expected.py`, `tests/scenario/test_replay_runs.py`, `docs/project/engine-deviations.md`
and any `unlit` fix with its test if Steps 3-4 changed them; a separate `fix(...)` commit for an `unlit` fix is
better.)

---

### Task 4: Verify the whole card

**Files:** none changed unless a check fails.

- [ ] **Step 1: Reproducibility of the `REPLAYED` board names against the final commit**

Re-run Task 3 Step 2's loop restricted to the board names now in `REPLAYED` (three rounds), into
`/tmp/replay-5ca8f66f/final.txt`. Expected: `diff_lines=0` every time. A name that disagrees once moves to
`CHECKED_ONLY` per spec 5.4, joins Findings entry 4 with its counts, and Task 3 Steps 6, 7, 8, 10 and 11 are repeated
for it.

- [ ] **Step 2: The family, the support tests, the module tests and the gates**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k board -q -rA
timeout 3600 uv run pytest tests/scenario -k "one_card or wiring or story or feed or milestone or resume_killed or parallel or integrate or contract" -q
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat main -- tests/scenario
```
Expected: all green (the second line re-runs the replays of earlier cards, so a regression of Task 1 on a single-run
scenario shows); the last lists only `replay_*.py` / `test_replay_*.py` files.

- [ ] **Step 3: Report**

Report: the counts and test ids of the family run; the `diff_lines` of all rounds per scenario from `rounds.txt` and
`final.txt`; each scenario's final class (`REPLAYED` with its links, `CHECKED_ONLY` with its reason, or `left` as not
drivable); the `unlit` fix, its seven tests and Task 1 Step 7's audit table; anything classified by spec 6.4; that the
three tests of spec 5.3 exist (`grep -n "def test_flush\|def test_board_down_leaves_rows_pending_then_posts_them_later\|def test_three_failures_abandon_a_row_with_one_warning_each_flush" tests/modules/runs/application/services/test_comment_outbox_service.py`
prints three lines: the planner found them at l. 208, 291 and 300). No commit in this task unless a step above changed
a file, in which case commit it with a message naming what changed.

---

## Self-review against the spec

- §1 goal, the twelve: Task 3 (eleven driven, `board_down_comments` left); the fix: Task 1.
- §3 constraints: Global Constraints; no scenario module, mask, recording or stand-in edited (Task 3 Step 10's diff).
- §4 files: every file of the table is touched by Tasks 1-3; `engine-deviations.md` only per 6.4.
- §5.1 contract: Task 1 Step 3 (code, adapter docstrings), Step 4 (port docstring), Step 7 (the list of every place a
  milestone's journal write is made from, with its context).
- §5.2 seam: Task 2. §5.3: Task 3 Step 7 (row, Findings 5), Task 4 Step 3 (the three tests' names). §5.4: Task 3
  Step 4, Task 4 Step 1. §5.5: Task 3 Step 6.
- §6.1: Task 1 Step 1 holds the five named tests plus two from the Review Focus. Two of the five
  (`..._no_hold_...`, `..._released_falls_back_...`) pin the fallback the spec keeps "as today", so they pass before
  the fix as well; the other five new tests fail before it (measured: 5 failed, 2 passed).
- §6.2-6.3: Task 3 Step 9. §6.4: Task 3 Steps 2-4. §7: Task 3 Steps 2, 8-10 and Task 4. §8: Task 3 Step 7.
<!-- task-pipeline: validated -->
