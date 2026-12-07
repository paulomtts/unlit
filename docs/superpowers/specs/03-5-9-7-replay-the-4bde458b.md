# 03.5.9.7 replay: the multi-process and store families

Card `4bde458b`, story S9 ("The replay") of milestone 5, the last of its seven cards; blocked by `4b324ec4` (03.5.9.6,
the live, detached and signal families), which is done on this branch (`37ce099`, `fa8b4fe`, `895b09d`, `0d0e0d7`).
Parent designs: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling spec this card follows in shape
is `docs/superpowers/specs/03-5-9-6-replay-the-4b324ec4.md` (**R6**), which follows R5's rule for forms that are not
reproducible (R6 §5.3). `<name>.json:N` is line `N` of `tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay every scenario of the multi-process and store families (M5 §7 l. 167: `multi_*`, `store_*`) against `unlit`;
make each equal its recording's expected form, or, where the form is not reproducible, run its own checks against
`unlit` and record why in the replay map. Fix the one `unlit` defect the replay finds (section 5.1).

The seven scenarios, whose rows in `docs/project/engine-test-map/replay.md` (l. 106-112) now read
`left | | card 03.5.9.7, multi-process and store`, in `recorder.SCENARIOS` order:

- `multi_repo_dir_refused`, `multi_claimed_card_refused`, `multi_two_prefixes`, `multi_prefix_in_use_refused`,
  `multi_resume_takes_over` (`tests/scenario/multi_process.py:366-528`, checks `:191-363`);
- `store_two_processes_in_order`, `store_busy_exit_3` (`tests/scenario/store_contention.py:267-332`, checks `:226-264`).

Observable result: `uv run pytest tests/scenario -k 'multi_ or store_' -q` passes; each of the seven runs either as
`test_the_replay_matches_its_recording[<name>]` or as `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`;
no row still reads `card 03.5.9.7, multi-process and store`. After this card no row of the replay map is `left` for want
of a card: every `left` row names the reason its form or its drive is left.

## 2. What the spec author measured

Each scenario was run through `replay()` against `unlit` at `0d0e0d7`, its own check run over `as_am` of the result,
and the result compared with `expected_form()` under the `EXPECTATIONS` already there (a scratch script outside the
repository; for `store_busy_exit_3` it set `store_contention.STORE_NAME = "runs.db"`, the seam of 5.2, and, to see the
whole form past the failing check, replaced `store_contention.checked` by the identity).

| scenario | own check | diff lines vs expected, three runs | what differs |
|---|---|---|---|
| `multi_repo_dir_refused` | passes | 0, 0, 0 | nothing |
| `multi_claimed_card_refused` | passes | 59, 59, 32 | the order of `git.after`'s integrate-branch log, and the `<sha:N>` ranks that follow |
| `multi_two_prefixes` | passes | 0, 0, 0 | nothing |
| `multi_prefix_in_use_refused` | passes | 29, 0, 0 | the same log order |
| `multi_resume_takes_over` | passes | 29, 29, 59 | the same log order |
| `store_two_processes_in_order` | passes | 0, 0, 0 | nothing |
| `store_busy_exit_3` | **fails**: `busy: exit 3, stdout '{"error": {"message": "record_attempt: ...", "type": "SubtaskWalkError"}, ...}'` | 19, 19, 19 | the envelope's `type` (`SubtaskWalkError` for `StoreBusyError`), `5 attempt(s)` for `1 attempt(s)` in the message and in stderr, and stderr's lines |

Every diff line of the three `multi_*` diffs lies in a `git log` entry (`body`, `parents`, `sha`, `subject`): a
`feat: implement this card` commit and a `docs: add spec and plan ...` commit or a merge trade places. These three run
one slot (`--max-concurrent 1`), so it is not two lanes racing: commits landing in the same second tie in `git log`'s
date order. It is the class of the replay map's Findings entry 4, and the runs differ from each other, so the forms are
not reproducible (R6 §5.3, R5 §5.4).

`store_busy_exit_3`'s stderr, after the mask, was the same in all three runs:

```
lease <hex32:1>: a cleanup write after an earlier error failed: close_window: ... 5 attempt(s) ...
lease <hex32:1> missed a heartbeat: beat: ... 5 attempt(s) ...
lease <hex32:1>: a cleanup write after an earlier error failed: release_claims: ... 5 attempt(s) ...
lease <hex32:1>: a cleanup write after an earlier error failed: release_lease: ... 5 attempt(s) ...
```

where the recording (`store_busy_exit_3.json:213`) has five lines: `missed a heartbeat`, `close_window`,
`missed a heartbeat`, `release_claims`, `release_lease`, each with `1 attempt(s)`.

Which `EXPECTATIONS` change each recording (each rewrite applied in order, kept when it changed the value): none for
`multi_repo_dir_refused`; `run-tree` and `iso-datetime` for the other six. `as_am(as_unlit(recording)) == recording`
holds for all seven. No scenario needed a `CHECK_SEAMS` entry: none of the seven checks reads a text `unlit` prints as
`unlit` (`multi_process.py:191-363`, `store_contention.py:226-264` name only error types, branches, run ids and the
`record_` and `stayed busy or locked` words).

This is evidence, not the proof: the plan re-runs every replay three times (section 7).

## 3. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks (`masking.py`),
  checks, scenario modules (`multi_process.py`, `store_contention.py`, and what they import: `drive.py`, `lanes.py`,
  `milestone_run.py`, `detached_run.py`, `detached_board_pause_resume.py`, `parallel_milestone.py`, `story_run.py`,
  `sandbox.py`, `recorder.py`) and the stand-in (`fake_claude.py`) are never edited (M5 §7 l. 142-153, §7a l. 169-174;
  card). The replay's own files `replay_seams.py`, `replay_subject.py` and `test_replay_runs.py` grow, as cards
  03.5.9.2-6 grew them (R6 §3). If the maintainer reads "no existing file there is modified" literally, the card stops
  here.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 146).
- A difference is (a) an `unlit` defect: fixed in the owning code, failing test first; (b) an `am` defect or decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` naming the scenario and the
  recording's line, and the replay's expected form says so; (c) a mask that hid something: a `## Findings` entry in the
  replay map, never a widened mask (M5 §7 l. 154-157). Dropping or reordering stderr lines on either side of the
  comparison would hide what a mask must not hide, and is not done.
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason (M5 §7 l. 158-159).
  A `left` note matches `LEFT_NOTE` (`tests/scenario/test_replay_runs.py:67`), so this card's start `card 03.5.9.7, `.
- A fix may touch `unlit` code in any of the four modules and the composition root, failing test first (M5 §7a
  l. 170-171); another module is reached only through its `contract/` (M5 §3). A port lands only with its first user;
  this card adds none.
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3 (M5 §7a l. 172-174). The fix of 5.1 changes which `type` one failure reports inside that envelope,
  at the same exit 3; the envelope's shape and the codes are untouched.
- The engine speaks as `unlit` (P3 §5 l. 95-120); the store is `runs.db` in `unlit`'s data folder (P3 §6 l. 121-163;
  deviation "The run database is `runs.db`").
- Waits are on events, files and pids, never a time budget (M5 §7 l. 160-161; `tests/architecture/test_no_wall_clock.py`).
  The replay adds no wait of its own; the new acceptance test of 6.1 waits on a child process with the file's
  `HANG_GUARD`, as its neighbours do.
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §7 l. 150-153).
- No `#` comments, contract-only docstrings, no skip or xfail, no private name reached from a test; never loosen a guard,
  a gate, the profile or an existing test (`CLAUDE.md`).
- Process safety: no `pkill`, `killall` or pattern `kill`; a stuck replay is stopped with `timeout` or by a recorded PID.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

Run `uv run xarch where <path>` before touching any file; all of these exist.

| File | Change |
|---|---|
| `unlit/bootstrap/workflow_subtask_walker.py` | `WalkBusy` raises `RecordsRefusedError("StoreBusyError", message)` (5.1). |
| `unlit/modules/runs/application/ports/subtask_walker.py` | Both walk docstrings state the busy journal's error (5.1). |
| `unlit/modules/runs/domain/errors.py` | `SubtaskWalkError`'s docstring: the workflow refused a walk, nothing else (5.1). |
| `unlit/modules/runs/application/services/subtask_drive_service.py` | Its docstring's list of what propagates names `RecordsRefusedError` (5.1). |
| `unlit/modules/runs/contract/results.py` | `WalkFailed`'s docstring (l. 145): the workflow refused a walk, nothing else (5.1). |
| `tests/acceptance/test_composition.py` | One test and its child script (6.1). |
| `tests/scenario/replay_seams.py` | `UNLIT_STORE_NAME` and `SEAMS["store_busy_exit_3"]`; the `SEAMS` docstring names it (5.2). |
| `tests/scenario/replay_subject.py` | `REPLAYED` and `CHECKED_ONLY` gain names (5.3). Nothing else. |
| `tests/scenario/test_replay_runs.py` | One seam test (6.2). |
| `docs/project/engine-deviations.md` | Two `Milestone 5.` lines and one `unlit` bullet updated (section 8). No new section. |
| `docs/project/engine-test-map/replay.md` | The seven rows and the Findings (section 8). |

No change to `masking.py`, a recording, a check, a scenario module, the stand-in, `replay_expected.py` or `CHECK_SEAMS`
unless 6.4 finds a difference the measurement did not.

## 5. Behaviour

### 5.1 A journal write that gives up mid-walk is `StoreBusyError` (`unlit` fix)

`am` printed the envelope `{"type": "StoreBusyError", "message": "record_attempt: the database stayed busy or locked
through ..."}` at exit 3 when the store stayed locked through a write the walk made (`store_busy_exit_3.json:205-212`).
`unlit` prints the same message under `"type": "SubtaskWalkError"`, so `store_busy_exit_3`'s own check fails
(`store_contention.py:252-255`: `refused_as(busy, "StoreBusyError")`).

The path: the workflow answers a walk whose journal write gave up with `WalkBusy(message)`
(`unlit/modules/workflow/application/controller.py:108-109`), and `WorkflowSubtaskWalker._walked`
(`unlit/bootstrap/workflow_subtask_walker.py:96-105`) raises `SubtaskWalkError(message)` for it, the class meant for a
walk the workflow refused. `RunsController.run` turns `SubtaskWalkError` into `WalkFailed`, rendered `SubtaskWalkError`
(`unlit/cli/commands/run.py:288-289`). The store's own refusal already has its carrier: `RecordsRefusedError(kind,
message)`, which `RunsController.run` turns into `RecordsRefused(kind, message)` and the command renders as `kind`
(`run.py:276-277`; the row `records-refused-store-busy` of `tests/cli/commands/test_run.py:245`), and which a detached
child reports the same way (`REPORTED_ERRORS`, `report_text`). The replay map's predecessor, `test_cli.md` Findings 70,
left this end-to-end render to "Milestone 5, the replay of story S9".

After the fix:

- `WorkflowSubtaskWalker` answers `WalkBusy(message)`, from `walk_integrate` and from `walk_task` alike, by raising
  `RecordsRefusedError("StoreBusyError", message)`, the message the workflow's (the store's text, `record_...: the
  database stayed busy or locked through N attempt(s) over S s (retry budget: ...)`).
- `WalkRefused(phase, message)` still raises `SubtaskWalkError(message)`; `CheckpointMismatched` still raises
  `CheckpointMismatchError`. Nothing else changes.
- So `unlit run` (foreground, card, story or milestone) whose walk meets a store that stays locked prints
  `{"ok": false, "error": {"type": "StoreBusyError", "message": "<the store's text>"}}` at exit 3; a detached run's
  report carries the same type and text; `unlit resume` reports it as `ResumeRefused("StoreBusyError", ...)`
  (`RunsController.resume` already catches `RecordsRefusedError` first, `controller.py:244`).
- Docstrings: `SubtaskWalker.walk_integrate` and `walk_task` (`ports/subtask_walker.py:32`, `:56`) say they raise
  `SubtaskWalkError` when the workflow refused the walk and `RecordsRefusedError` with kind `StoreBusyError`, its message
  the store's, when a journal write gave up; `SubtaskWalkError` (`domain/errors.py:186`) says "The workflow refused a
  walk. The message is the workflow's."; `WalkFailed`
  (`contract/results.py:145`) says "The workflow refused a walk."; `SubtaskDriveService.drive`'s list (`subtask_drive_service.py:36`) reads
  "`CheckpointMismatchError`, `SubtaskWalkError`, `RecordsRefusedError` or any other exception of the walk propagates
  unchanged".

This brings `unlit` back to `am`'s envelope, so it is a fix with no deviation section; the replay map row says
"`unlit` fix" (section 8), as `contract_run`'s does.

### 5.2 `store_busy_exit_3` locks `unlit`'s store

`store_contention.store_path` (l. 106-108) names `<data>/agent-manager/am.db`, and `DbLock` takes that file's write lock
(l. 312). Through the sandbox's `agent-manager` link it is `<data>/unlit/am.db`, a file `unlit` never opens, so without a
seam the run would never be busy. The seam `contract_status` already uses (`replay_seams.py`, `SEAMS["contract_status"]`)
is named and reused:

- `UNLIT_STORE_NAME = Seam(store_contention, "STORE_NAME", lambda _: UNLIT_STORE)`, with the docstring
  "`store_contention.STORE_NAME`, which names `am.db`, made to name `unlit`'s `runs.db`.";
- `SEAMS["contract_status"]`'s third seam becomes `UNLIT_STORE_NAME` (the same value, now named);
- `SEAMS["store_busy_exit_3"] = (UNLIT_STORE_NAME,)`.

The `SEAMS` docstring's first clause about the store becomes "`contract_status`'s store entry and locked file, and
`store_busy_exit_3`'s locked file, are `runs.db` (deviation "The run database is `runs.db`")". The seam changes which
file the lock child locks, never what the check checks.

`store_two_processes_in_order` never calls `store_path` and gets no seam.

### 5.3 `REPLAYED` and `CHECKED_ONLY`

`REPLAYED` gains every scenario whose replay equals its expected form on each of three re-runs (section 7). By the
measurement: `multi_repo_dir_refused`, `multi_two_prefixes`, `store_two_processes_in_order`, in that order, right after
`timeout_killed_and_resumed` and before `contract_am` (the order of the non-`left` rows of the replay map,
`test_the_replay_map_has_one_row_per_scenario`).

`CHECKED_ONLY` gains, at its end:

- `multi_claimed_card_refused`, `multi_prefix_in_use_refused`, `multi_resume_takes_over`: their forms are not
  reproducible (section 2; R5 §5.4's rule): a mask is never widened and an expectation never rewrites the replay's form.
- `store_busy_exit_3`: see 5.4.

If a re-run of a name listed for `REPLAYED` differs, R5 §5.4 applies: diffs that differ between runs send it to
`CHECKED_ONLY` and Findings entry 4; the same non-empty diff every time is a real difference, classified by 6.4.

### 5.4 `store_busy_exit_3`'s form is left

After 5.1 and 5.2 the measured diff that remains is (a) `5 attempt(s)` where the recording says `1 attempt(s)`, in the
envelope's message and in each stderr line, and (b) the stderr's lines themselves.

(a) is the decided deviation "The writer's busy timeout is 250 ms" (`engine-deviations.md` l. 8-22), which an
expectation could express. (b) is not. A reading of `unlit/modules/runstore/adapters/live_control.py` shows why: the
lease's heartbeat thread (l. 111-118, 174-180; `HEARTBEAT_SECONDS`, l. 18) wakes every `HEARTBEAT_SECONDS = 5.0` after its last beat and logs
`missed a heartbeat` when its beat gives up, while the walk's `record_attempt` and the lease's exit writes
`close_window`, `release_claims` and `release_lease` (l. 132-149, 238-276) each give up after five tries of about
2-3 s on the one writer thread (`db_run_store.py:150`), and `__exit__` stops the heartbeat before `release_claims`
(l. 137). How many beats fall in that window, and before or after `close_window`, follows where the heartbeat's 5 s
period stands when the scenario takes the lock, which the scenario does not control (the lock is taken once a1's
implement is held, `store_contention.py:310-313`, a time set by everything the run did before). Three runs on one
machine gave the same four lines; a slower or faster runner can give zero, one or two heartbeat lines in either place.
`am`'s five lines are the same race under 30 s writes. No rewrite of the recording can say which lines `unlit` will
print, and removing the heartbeat lines from both sides would be a hiding rewrite.

So `store_busy_exit_3` goes to `CHECKED_ONLY`, a new Findings entry (section 8) records why, and no expectation is added
for (a): with the form left, nothing replayed would use it. Its own check still runs against `unlit` and proves what the
scenario promises: exit 3 refused as `StoreBusyError` on a `record_` write that `stayed busy or locked`, equal `events`
reads under the lock, one run, integrity checked with no mismatch, neither the run nor a1 done. The 5-attempt budget
itself stays pinned by
`tests/modules/runstore/adapters/test_db_run_store.py::test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
(named by the deviation).

**Call** (the spec author's, for the maintainer to overrule): left by reading, not by a differing run. The alternative,
an expectation rewriting the recording's stderr to the four lines measured here, would pin a timing this machine
happened to give and fail on another one; R5's rule treats exactly that class (a form set by when things land on the
clock) as not reproducible.

## 6. Tests

### 6.1 The busy walk (acceptance tier, `tests/acceptance/test_composition.py`)

Written before 5.1's code; fails before (`["SubtaskWalkError", None, False]`) and passes after.

| Test | Proves |
|---|---|
| `test_a_busy_journal_crosses_the_walker_as_the_stores_refusal` | A child script (`_BUSY_WALK`, built like `_WALK`: the app from `_APP`, a held run with its story and subtask rows recorded, a stand-in `claude` on `PATH` that exits 0) opens its own `sqlite3` connection to `app.settings.data_dir / "runs.db"`, runs `BEGIN IMMEDIATE`, then calls `WorkflowSubtaskWalker(app.workflow, run, folder).walk_task(...)` for the subtask, catches the raised error and records `[type(error).__name__, getattr(error, "kind", None), <the message clause below>]`, rolls the foreign connection back, releases the run and prints it as JSON. The test asserts `["RecordsRefusedError", "StoreBusyError", True]`. |

Tier: acceptance, because the adapter lives in `bootstrap/`, which has no tier of its own (`docs/project/testing.md`
l. 48), and this file is where the composition root's adapters are proved through the real wiring
(`test_a_lost_lease_crosses_the_records_adapter_untouched` is the precedent). A child process, because the foreign lock
and the run's writer must be two connections, as they are in the scenario. The script's third value is `isinstance(kind,
str) and message.split(":")[0].startswith("record_") and "stayed busy or locked" in message`, with `kind` the second
value and `message = getattr(error, "message", str(error))` (`str(RecordsRefusedError)` is prefixed with the kind); if the first write the
walk makes under the lock is not a `record_*` write in this setup, the planner reads the walk's first journal write and
asserts the operation it names, never drops the clause. The child waits on nothing but its own calls; the test waits on
the child with `finished(...)` (`HANG_GUARD`). Run time: one give-up of five tries, a few seconds.

The existing `tests/cli/commands/test_run.py` row `records-refused-store-busy` already proves the render of
`RecordsRefused("StoreBusyError", ...)`; no change there. The existing `walk-failed` row and the
`test_bases_service.py:224` row (`SubtaskWalkError("a journal write gave up")`, a fake walker's answer) stay: the first
is still true of a refused walk; the second tests that the bases service lets a walk's error through, whatever its text.

### 6.2 The seam (scenario tier, `tests/scenario/test_replay_runs.py`)

Written before 5.2's code; fails before (an `ImportError` of `UNLIT_STORE_NAME`) and passes after. Scenario tier
because the file is that tier's; it runs no scenario.

| Test | Proves |
|---|---|
| `test_the_busy_store_scenario_locks_unlits_store` | for a sandbox from `build_replay_sandbox(tmp_path)` and `monkeypatch`, after `_apply_seams("store_busy_exit_3", monkeypatch)`: `SEAMS["store_busy_exit_3"] == (UNLIT_STORE_NAME,)`; `(UNLIT_STORE_NAME.owner, UNLIT_STORE_NAME.name) == (store_contention, "STORE_NAME")`; `UNLIT_STORE_NAME in SEAMS["contract_status"]`; and `store_contention.store_path(built).resolve() == (built.data_home / "unlit" / "runs.db").resolve()` (the link resolves to `unlit`'s store) |

### 6.3 The replays (scenario tier, CI `scenario` job)

`test_the_replay_matches_its_recording[<name>]` and `test_as_am_undoes_as_unlit[<name>]` for each name added to
`REPLAYED`; `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each added to `CHECKED_ONLY`.
Scenario tier because the proof is the whole run through real processes, a real foreign SQLite lock, git and the board.
`test_the_replay_map_has_one_row_per_scenario` proves the map and `REPLAYED` agree;
`test_a_checked_only_scenario_is_never_also_replayed` that no name is in both.
`test_a_scenario_whose_form_is_left_still_passes_its_checks[store_busy_exit_3]` is the end-to-end proof of 5.1: it fails
before the fix (section 2) and passes after.

### 6.4 If a re-run shows a difference the measurement did not

Classify it by section 3's rule. An `unlit` defect gets a failing test first in the tier its owning code's folder gives
it, the fix there, a deviation section only if it departs from `am`, and a note in the scenario's map row. A decided
difference an expectation can express (a rewrite of the recording's form, never the replay's) gets an `Expectation` in
`replay_expected.py` naming its deviation section, with rows written first in
`test_each_expectation_rewrites_only_its_form`. A hiding mask or a non-reproducible form is a `## Findings` entry ending
with what closes it. A difference only a frozen-contract change could remove stops the card.

## 7. Verification

- Each of the seven replays runs three times against the final commit (the three in `REPLAYED` through
  `test_the_replay_matches_its_recording`, the four in `CHECKED_ONLY` through
  `test_a_scenario_whose_form_is_left_still_passes_its_checks`, plus once each through `replay()` compared with
  `expected_form` to record the diff counts for the Findings). A name stays in `REPLAYED` only if every run equals the
  expected form. Report every diff line count, and for `store_busy_exit_3` the stderr's line kinds of each run.
- `timeout 3600 uv run pytest tests/scenario -k 'multi_ or store_' -q`: report the counts and what it ran (the family's
  replays and checked-only cases, the frozen recording tests of `test_multi_process.py` and `test_store_contention.py`
  whose ids match, and any support test whose id matches, such as the new seam test).
- `uv run pytest tests/acceptance/test_composition.py -q`.
- `uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not
  test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`: the fast support tests, the map test
  included.
- The three gates.
- `git diff --stat 0d0e0d7 -- tests/scenario` lists only `replay_seams.py`, `replay_subject.py` and
  `test_replay_runs.py`.

## 8. The documents

### The replay map, `docs/project/engine-test-map/replay.md`

The seven rows, each in place (the map's row order does not change):

- `multi_repo_dir_refused`: verdict `replayed`, `unlit test`
  `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[multi_repo_dir_refused]`, empty note.
- `multi_two_prefixes`, `store_two_processes_in_order`: verdict `deviation`, `unlit test` the matching
  `test_the_replay_matches_its_recording[<name>]`, note
  `[run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t)`.
- `multi_claimed_card_refused`, `multi_prefix_in_use_refused`, `multi_resume_takes_over`: verdict `left`, empty
  `unlit test`, note `card 03.5.9.7, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows
  which second each commit lands in, so the form is not reproducible (Findings 4);
  `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` runs its own checks against `unlit``.
- `store_busy_exit_3`: verdict `left`, empty `unlit test`, note `card 03.5.9.7, the stderr's missed-heartbeat lines
  follow the heartbeat's period against the foreign lock, so the form is not reproducible (Findings 6); `unlit` fix: a
  journal write that gives up mid-walk is `StoreBusyError`, not `SubtaskWalkError`; replay seam:
  `store_contention.STORE_NAME` names `runs.db`;
  `test_a_scenario_whose_form_is_left_still_passes_its_checks[store_busy_exit_3]` runs its own checks against `unlit``.

`## Findings`:

- The first line names `4bde458b` after `4b324ec4`.
- Entry 4 is joined by `multi_claimed_card_refused`, `multi_prefix_in_use_refused` and `multi_resume_takes_over` with
  their measured diff counts from section 7, and says these three run one slot, so the tie is between commits of one
  lane landing in the same second; it still ends `Milestone 5, the maintainer's call.`
- A new entry 6: `store_busy_exit_3`'s form is left: its stderr's `missed a heartbeat` lines, how many and where among
  the cleanup lines, follow where the lease heartbeat's 5 s period stands when the scenario takes the lock (5.4's
  reading, with the measured lines); the `5 attempt(s)` of the deviation "The writer's busy timeout is 250 ms" is the
  other difference, and would be an expectation if the form were compared. Its own checks still run against `unlit`.
  Ends `Milestone 5, the maintainer's call.`

### `docs/project/engine-deviations.md`

- "The writer's busy timeout is 250 ms", `Milestone 5.` line: "The replay runs `store_busy_exit_3`'s own checks only
  (replay map Findings 6): its stderr's heartbeat lines are not reproducible. Were its form compared, it would expect
  'through 5 attempt(s)' where the recording says '1 attempt(s)'."
- "The run database is `runs.db`", `Milestone 5.` line: `store_contention.STORE_NAME` is replaced for
  `contract_status` and `store_busy_exit_3` (the write lock another process holds).
- "A run's git or walk failure is an envelope", `unlit` bullet: add "A journal write that gives up mid-walk is the
  store's `StoreBusyError`, as in `am` (`store_busy_exit_3.json:205-212`)."

## 9. Out of scope

- The other replay families (cards 03.5.9.1-6, done); their rows stay as they are.
- Making the integrate branch's `git log` order reproducible (Findings 4) or the heartbeat lines deterministic
  (Findings 6): the maintainer's call.
- An `Expectation` for `5 attempt(s)` (5.4).
- Any change to a mask, a recording, a check, a scenario module, the stand-in, `CHECK_SEAMS` or the CI workflow.
- The milestone-5 map README section and the done-when list (story S10).
- Any change to `unlit/` beyond 5.1, unless 6.4 finds a defect.
