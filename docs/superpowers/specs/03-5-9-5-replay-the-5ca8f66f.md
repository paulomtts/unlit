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
