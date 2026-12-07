<!-- The spec, prepended verbatim; the plan follows the rule below. -->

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

---

# 03.5.9.7 Replay: the multi-process and store families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the seven `multi_*` and `store_*` scenarios against `unlit`, fix the one defect the replay finds (a
journal write that gives up mid-walk is reported as `SubtaskWalkError` instead of `StoreBusyError`), and record every
scenario in the replay map.

**Architecture:** The fix is one `case` arm in the composition root's `WorkflowSubtaskWalker`, which turns the workflow's
`WalkBusy` into the runs module's existing `RecordsRefusedError("StoreBusyError", message)` carrier; its proof is an
acceptance test that holds a real foreign SQLite write lock in a child process. The replay side names an existing seam
(`store_contention.STORE_NAME` → `runs.db`) and reuses it for `store_busy_exit_3`, then lists the seven scenarios in
`REPLAYED` or `CHECKED_ONLY` and writes the replay map rows and Findings.

**Tech Stack:** Python 3, `uv`, `pytest`, `ruff`, `xarch`, SQLite (`sqlite3`), git.

**Spec:** `docs/superpowers/specs/03-5-9-7-replay-the-4bde458b.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); docstrings state
  the contract only.
- `tests/scenario/` recordings, `masking.py`, checks, scenario modules (`multi_process.py`, `store_contention.py`,
  `drive.py`, `lanes.py`, `milestone_run.py`, `detached_run.py`, `detached_board_pause_resume.py`,
  `parallel_milestone.py`, `story_run.py`, `sandbox.py`, `recorder.py`) and `fake_claude.py` are never edited. Only
  `replay_seams.py`, `replay_subject.py` and `test_replay_runs.py` change under `tests/scenario/`.
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`) is read, never edited.
- No skip, no xfail, no private name reached from a test; never loosen a guard, gate, profile or existing test.
- No wait on a time budget: the new acceptance test waits on its child with `finished(...)` (`HANG_GUARD`) only.
- Frozen contracts: the envelope `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 do not change.
- Process safety: never `pkill`, `killall` or `kill` with a pattern; stop a stuck run with `timeout`.
- The scenarios run in CI's `scenario` job, never under `uv run pytest -q`.
- Run `uv run xarch where <path>` before touching each file.

## Review Focus

1. **The integrate walk's busy journal.** `walk_integrate` shares `_walked` with `walk_task`, so a busy journal during an
   integrate walk must also be `RecordsRefusedError("StoreBusyError", ...)`. Task 1's fix is in the shared `_walked`, and
   Task 1 Step 5 reads the `match` to confirm both walks go through it; the end-to-end proof is `store_busy_exit_3`.
2. **A refused walk must stay `SubtaskWalkError`.** The fix must touch only the `WalkBusy` arm. The existing rows
   `walk-failed` of `tests/cli/commands/test_run.py` and `a-walk-failure-keeps-its-class` of
   `tests/modules/runs/application/logic/test_report_text.py` keep proving it; Task 1 Step 6 runs them.
3. **The child's lock must be released before the run is released.** If the foreign connection is still in
   `BEGIN IMMEDIATE` when `release_run` writes, the release gives up too and the child would exit non-zero. The child
   script of Task 1 rolls the foreign connection back in a `finally` nested inside the one that releases the run.
4. **The seam must change only which file is locked.** `UNLIT_STORE_NAME` must be the same object in
   `SEAMS["contract_status"]` and `SEAMS["store_busy_exit_3"]`, and `store_path` must resolve through the sandbox's
   `agent-manager` link to `unlit/runs.db`. Task 2's test asserts all of it.
5. **A form that differs between runs must not be listed as replayed.** A single matching run is not enough; Task 3
   re-runs every scenario three times before a name goes to `REPLAYED`, and again three times through pytest after.

---

### Task 1: A journal write that gives up mid-walk is `StoreBusyError`

**Files:**
- Modify: `tests/acceptance/test_composition.py` (new child script after `_RUN_CHECKPOINT`, l. 155-191; new helper
  after `an_app`, l. 211-213; `test_a_walk_reads_the_repositorys_documents_through_the_reader`, l. 267-279, uses the
  helper; new test at the end of the file)
- Modify: `unlit/bootstrap/workflow_subtask_walker.py:7,96-105`
- Modify: `unlit/modules/runs/application/ports/subtask_walker.py:32,55-57`
- Modify: `unlit/modules/runs/domain/errors.py:187`
- Modify: `unlit/modules/runs/application/services/subtask_drive_service.py:36-37`
- Modify: `unlit/modules/runs/contract/results.py:145`

**Interfaces:**
- Consumes: `WalkBusy(message)` from `unlit.modules.workflow.contract`; `RecordsRefusedError(kind: str, message: str)`
  from `unlit.modules.runs.domain.errors` (attributes `kind`, `message`; `str(error) == f"{kind}: {message}"`).
- Produces: `WorkflowSubtaskWalker.walk_task(...)` and `.walk_integrate(...)` raise
  `RecordsRefusedError("StoreBusyError", <the store's text>)` when the workflow answers `WalkBusy`. Nothing else changes.

The measured fact this test rests on: with a foreign `BEGIN IMMEDIATE` held on `runs.db` before the walk starts, the
walk's first journal write is `save_checkpoint` (the fresh agent's first-turn checkpoint), not a `record_*` write. Two
runs of the child below on `0d0e0d7` both raised
`SubtaskWalkError("save_checkpoint: the database stayed busy or locked through 5 attempt(s) over 2.4 s (retry budget: 5 attempts within 10 s)")`
in about 3 s. So the script's third value asserts the operation `save_checkpoint` (spec 6.1: "the planner reads the
walk's first journal write and asserts the operation it names, never drops the clause").

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/acceptance/test_composition.py` first.

In `tests/acceptance/test_composition.py`, add this child script directly after the closing `)` of `_RUN_CHECKPOINT`
(before `def git(`):

```python
_BUSY_WALK = _APP + textwrap.dedent(
    """
    import sqlite3
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, Run, SubtaskRun
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    run = Run(
        id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
        status="started", started_at="2026-12-04T09:00:00Z",
    )
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
            "status": "started", "started_at": "2026-12-04T09:00:00Z",
        }))
        app.runstore.record_story(
            RecordStory({"card_id": STORY, "title": "Story", "level": 0, "status": "started"})
        )
        app.runstore.record_subtask_row(RecordSubtaskRow(STORY, {
            "card_id": CARD, "branch": "m5/" + CARD[:8], "base_branch": "main", "status": "started",
        }))
        foreign = sqlite3.connect(app.settings.data_dir / "runs.db", isolation_level=None)
        foreign.execute("BEGIN IMMEDIATE")
        try:
            WorkflowSubtaskWalker(app.workflow, run, folder).walk_task(
                story_id=STORY,
                subtask=SubtaskRun(card_id=CARD, branch="m5/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt"),
                repo_dir=repo,
                commands=("git rev-parse --verify HEAD",),
                card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
                parent_story=Card(id=STORY, title="Story", status="in_progress"),
                extra_context={"suite_cmds": ["git rev-parse --verify HEAD"], "allow_no_verification": False,
                               "caller_provided": True, "provided_verification": None},
                stop=StopSignal(),
                resume_from=None,
            )
            raised = None
        except Exception as error:
            kind, message = getattr(error, "kind", None), getattr(error, "message", str(error))
            raised = [
                type(error).__name__,
                kind,
                isinstance(kind, str)
                and message.split(":")[0] == "save_checkpoint"
                and "stayed busy or locked" in message,
            ]
        finally:
            foreign.execute("ROLLBACK")
            foreign.close()
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    print(json.dumps(raised), flush=True)
    """
)
```

Add this helper directly after `def an_app(...)` (after its `return` line, before `def child(`):

```python
def a_stand_in_path(tmp_path: Path) -> str:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_in = bin_dir / "claude"
    stand_in.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stand_in.chmod(0o755)
    return f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
```

Replace the body of `test_a_walk_reads_the_repositorys_documents_through_the_reader` so it uses the helper (the
assertions are unchanged):

```python
def test_a_walk_reads_the_repositorys_documents_through_the_reader(tmp_path: Path) -> None:
    repo = a_repository(tmp_path, {"CLAUDE.md": "the repository rule: every card leaves the gates green\n"})
    walked = json.loads(finished(child(
        _WALK, str(tmp_path / "data"), str(repo), "20261204T090000Z-c1c1c1c1", env={"PATH": a_stand_in_path(tmp_path)},
    )))
    assert walked["walked"] == "SubtaskWalked", walked["detail"]
    assert walked["prompts"] and "the repository rule: every card leaves the gates green" in walked["prompts"][0]
```

Append at the end of the file:

```python
def test_a_busy_journal_crosses_the_walker_as_the_stores_refusal(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    raised = json.loads(finished(child(
        _BUSY_WALK, str(tmp_path / "data"), str(repo), "20261204T090000Z-b1b1b1b1", env={"PATH": a_stand_in_path(tmp_path)},
    )))
    assert raised == ["RecordsRefusedError", "StoreBusyError", True]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/acceptance/test_composition.py -q`
Expected: one failure, `test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`, with
`assert ['SubtaskWalkError', None, False] == ['RecordsRefusedError', 'StoreBusyError', True]`; every other test in the
file passes (the refactored walk test included).

If the child instead exits non-zero (an `AssertionError` from `finished` showing a traceback), read the traceback: the
script must not reach any name the traceback says is missing; fix the script, never the assertion.

- [ ] **Step 3: Write the minimal implementation**

Run `uv run xarch where unlit/bootstrap/workflow_subtask_walker.py`.

In `unlit/bootstrap/workflow_subtask_walker.py`, change the import on line 7 from

```python
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
```

to

```python
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
```

and the `WalkBusy` arm of `_walked` (l. 102-103) from

```python
            case WalkBusy(message):
                raise SubtaskWalkError(message)
```

to

```python
            case WalkBusy(message):
                raise RecordsRefusedError("StoreBusyError", message)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest tests/acceptance/test_composition.py -q`
Expected: all pass.

- [ ] **Step 5: State the contract in the docstrings**

Read `_walked` once more and confirm both `walk_integrate` and `walk_task` call `self._walked(...)` (they do, l. 62 and
l. 80), so the integrate walk gets the same answer.

`unlit/modules/runs/application/ports/subtask_walker.py`, `walk_integrate`'s docstring: replace the line

```
        `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk or a journal write gave up.
```

with

```
        `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with
        kind `StoreBusyError`, its message the store's, when a journal write gave up.
```

`walk_task`'s docstring: replace the two lines

```
        workflow, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk or a
        journal write gave up.
```

with

```
        workflow, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk;
        `RecordsRefusedError` with kind `StoreBusyError`, its message the store's, when a journal write gave up.
```

`unlit/modules/runs/domain/errors.py` l. 187: replace

```python
    """The workflow refused a walk, or a journal write of the walk gave up. The message is the workflow's."""
```

with

```python
    """The workflow refused a walk. The message is the workflow's."""
```

`unlit/modules/runs/contract/results.py` l. 145 (`WalkFailed`): replace

```python
    """The workflow refused a walk, or a journal write of the walk gave up."""
```

with

```python
    """The workflow refused a walk."""
```

`unlit/modules/runs/application/services/subtask_drive_service.py` l. 36-37: replace

```
        escalation is `status == "escalated"`, a stop `"stopped"`, and `CheckpointMismatchError`, `SubtaskWalkError` or
        any other exception of the walk propagates unchanged.
```

with

```
        escalation is `status == "escalated"`, a stop `"stopped"`, and `CheckpointMismatchError`, `SubtaskWalkError`,
        `RecordsRefusedError` or any other exception of the walk propagates unchanged.
```

- [ ] **Step 6: Run the neighbouring tests and the gates**

Run: `timeout 600 uv run pytest tests/acceptance tests/cli/commands/test_run.py tests/modules/runs -q`
Expected: all pass (the `walk-failed`, `records-refused-store-busy` and `a-walk-failure-keeps-its-class` rows among them).

Run: `timeout 1800 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add tests/acceptance/test_composition.py unlit/bootstrap/workflow_subtask_walker.py \
  unlit/modules/runs/application/ports/subtask_walker.py unlit/modules/runs/domain/errors.py \
  unlit/modules/runs/application/services/subtask_drive_service.py unlit/modules/runs/contract/results.py
git commit -m "fix(runs): a journal write that gives up mid-walk is the store's StoreBusyError, not SubtaskWalkError"
```

---

### Task 2: `store_busy_exit_3` locks `unlit`'s store

**Files:**
- Modify: `tests/scenario/test_replay_runs.py` (imports l. 16, l. 19-29; new test at the end of the file)
- Modify: `tests/scenario/replay_seams.py` (new `UNLIT_STORE_NAME` after `AM_BACKUP_PREFIX`; `SEAMS` and its docstring)

**Interfaces:**
- Consumes: `Seam(owner, name, wrap)`, `UNLIT_STORE = "runs.db"`, `SEAMS` from `tests/scenario/replay_seams.py`;
  `_apply_seams(name, monkeypatch)` in `tests/scenario/test_replay_runs.py`; `store_contention.STORE_NAME` and
  `store_contention.store_path(sandbox) -> Path`; `build_replay_sandbox(folder) -> Sandbox`.
- Produces: `replay_seams.UNLIT_STORE_NAME: Seam`; `SEAMS["store_busy_exit_3"] == (UNLIT_STORE_NAME,)`;
  `UNLIT_STORE_NAME` is `SEAMS["contract_status"][2]`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/scenario/test_replay_runs.py`.

In `tests/scenario/test_replay_runs.py`, change line 16 from

```python
from tests.scenario import detached_board_pause_resume, detached_pause_resume, detached_run, drive, recorder, recording, sandbox
```

to

```python
from tests.scenario import (
    detached_board_pause_resume,
    detached_pause_resume,
    detached_run,
    drive,
    recorder,
    recording,
    sandbox,
    store_contention,
)
```

and add `UNLIT_STORE_NAME,` to the `from tests.scenario.replay_seams import (...)` list, between `UNLIT_RUNS,` and
`check_form,`:

```python
from tests.scenario.replay_seams import (
    SEAMS,
    UNLIT_BOARDS,
    UNLIT_PAUSE_RUNS,
    UNLIT_RUN_DIR,
    UNLIT_RUNS,
    UNLIT_STORE_NAME,
    check_form,
    unlit_boards_folder,
    unlit_run_dir,
    unlit_runs_folder,
)
```

Append at the end of the file:

```python
def test_the_busy_store_scenario_locks_unlits_store(tmp_path, monkeypatch):
    built = build_replay_sandbox(tmp_path)

    _apply_seams("store_busy_exit_3", monkeypatch)

    assert (
        SEAMS["store_busy_exit_3"],
        (UNLIT_STORE_NAME.owner, UNLIT_STORE_NAME.name),
        UNLIT_STORE_NAME in SEAMS["contract_status"],
        store_contention.store_path(built).resolve(),
    ) == (
        (UNLIT_STORE_NAME,), (store_contention, "STORE_NAME"), True, (built.data_home / "unlit" / "runs.db").resolve(),
    )
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/scenario/test_replay_runs.py -q -k test_the_busy_store_scenario_locks_unlits_store`
Expected: collection error, `ImportError: cannot import name 'UNLIT_STORE_NAME' from 'tests.scenario.replay_seams'`.

- [ ] **Step 3: Write the minimal implementation**

Run `uv run xarch where tests/scenario/replay_seams.py`.

In `tests/scenario/replay_seams.py`, directly after the `AM_BACKUP_PREFIX` constant and its docstring
(`"""How `am`'s default backup's path starts its file name."""`), before `def _read_text`, add:

```python

UNLIT_STORE_NAME = Seam(store_contention, "STORE_NAME", lambda _: UNLIT_STORE)
"""`store_contention.STORE_NAME`, which names `am.db`, made to name `unlit`'s `runs.db`."""
```

In `SEAMS`, change the `contract_status` entry from

```python
    "contract_status": (
        Seam(contract_reads, "contract_status_failures", reads_as_am),
        Seam(contract_reads, "STORE_ENTRY", lambda _: f"{DATA_FOLDER}/{UNLIT_STORE}"),
        Seam(store_contention, "STORE_NAME", lambda _: UNLIT_STORE),
    ),
```

to

```python
    "contract_status": (
        Seam(contract_reads, "contract_status_failures", reads_as_am),
        Seam(contract_reads, "STORE_ENTRY", lambda _: f"{DATA_FOLDER}/{UNLIT_STORE}"),
        UNLIT_STORE_NAME,
    ),
```

and add, directly after the `"contract_reset": ...` entry (the last one, before the closing `}`):

```python
    "store_busy_exit_3": (UNLIT_STORE_NAME,),
```

In the `SEAMS` docstring, replace

```
`as_am_read`; `contract_status`'s store entry and locked file are `runs.db` (deviation "The run database is
`runs.db`"); `contract_backup`'s stamp
```

with

```
`as_am_read`; `contract_status`'s store entry and locked file, and `store_busy_exit_3`'s locked file, are `runs.db`
(deviation "The run database is `runs.db`"); `contract_backup`'s stamp
```

(the rest of the docstring is unchanged; rewrap only if a line passes 120 characters).

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 600 uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`
Expected: all pass, the new test among them.

- [ ] **Step 5: Run the gates**

Run: `timeout 1800 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/replay_seams.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): store_busy_exit_3 locks unlit's runs.db through the named STORE_NAME seam"
```

---

### Task 3: Replay the seven, list them, and record them in the map

**Files:**
- Modify: `tests/scenario/replay_subject.py:84-111` (`REPLAYED`, `CHECKED_ONLY`; nothing else)
- Modify: `docs/project/engine-test-map/replay.md` (l. 14-15, Findings entry 4 at l. 34-41, new entry 6 after entry 5 (l. 42-49),
  rows l. 106-112)
- Modify: `docs/project/engine-deviations.md` (l. 21-22; the `runs.db` section's `Milestone 5.` line, l. 963-967; the
  `unlit` bullet of "A run's git or walk failure is an envelope", l. 886-887)
- No test file changes: `test_the_replay_map_has_one_row_per_scenario` (map and `REPLAYED` agree, every `left` note
  starts `card 03.5.9.[2-7], `), `test_a_checked_only_scenario_is_never_also_replayed`, the parametrized replays and
  `tests/architecture/test_findings_name_their_closing.py` are the tests for this task.

**Interfaces:**
- Consumes: Task 1's fix (without it `store_busy_exit_3`'s own check fails with `refused_as(busy, "StoreBusyError")`);
  Task 2's `SEAMS["store_busy_exit_3"]`; `replay(name, folder) -> dict`, `expected_form(name)`, `recording.dump(value)`,
  `recorder.CHECKS[name]`, `check_form(name)`; `_apply_seams(name, monkeypatch)`.
- Produces: `REPLAYED` ends `..., "timeout_killed_and_resumed", "multi_repo_dir_refused", "multi_two_prefixes",
  "store_two_processes_in_order", "contract_am", ...`; `CHECKED_ONLY` ends `..., "detached_milestone_pause_resume",
  "multi_claimed_card_refused", "multi_prefix_in_use_refused", "multi_resume_takes_over", "store_busy_exit_3"`.

- [ ] **Step 1: Write the measuring script, outside the repository**

Create a scratch folder outside the repository (`SCRATCH=$(mktemp -d)`) and write `$SCRATCH/measure.py`:

```python
import difflib
import sys
import tempfile
from pathlib import Path

import pytest

from tests.scenario import recorder, recording
from tests.scenario.replay_expected import expected_form
from tests.scenario.replay_seams import check_form
from tests.scenario.replay_subject import replay
from tests.scenario.test_replay_runs import _apply_seams


def stderr_kinds(value: object) -> list[list[str]]:
    if isinstance(value, dict):
        found = []
        text = value.get("stderr")
        if isinstance(text, str) and "lease " in text:
            found.append([line.split(" the database")[0] for line in text.splitlines()])
        return found + [kinds for item in value.values() for kinds in stderr_kinds(item)]
    if isinstance(value, list):
        return [kinds for item in value for kinds in stderr_kinds(item)]
    return []


name = sys.argv[1]
with pytest.MonkeyPatch.context() as patch, tempfile.TemporaryDirectory() as folder:
    _apply_seams(name, patch)
    value = replay(name, Path(folder))
    failures = recorder.CHECKS[name](check_form(name)(value))
    expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
    changed = [
        line for line in difflib.unified_diff(expected.splitlines(), replayed.splitlines(), lineterm="")
        if line[:1] in "+-" and line[:3] not in ("+++", "---")
    ]
    print(f"{name}: check failures {failures}; diff lines {len(changed)}")
    for line in changed:
        print(line)
    if name == "store_busy_exit_3":
        print("stderr:", stderr_kinds(value))
```

(This file is a measuring tool, never committed; it is not under `tests/`, so the no-comments and private-name rules
for tests do not bind it.)

- [ ] **Step 2: Measure each of the seven three times**

From the repository root:

```bash
for name in multi_repo_dir_refused multi_claimed_card_refused multi_two_prefixes multi_prefix_in_use_refused \
            multi_resume_takes_over store_two_processes_in_order store_busy_exit_3; do
  for run in 1 2 3; do
    PYTHONPATH=. timeout 1800 uv run python "$SCRATCH/measure.py" "$name" > "$SCRATCH/$name.$run.txt" 2>&1
    head -1 "$SCRATCH/$name.$run.txt"
  done
done
```

Expected (the spec's measurement, section 2): every line reads `check failures []`;
`multi_repo_dir_refused`, `multi_two_prefixes` and `store_two_processes_in_order` show `diff lines 0` three times;
`multi_claimed_card_refused`, `multi_prefix_in_use_refused` and `multi_resume_takes_over` show counts that differ
between runs (spec: 59, 59, 32; 29, 0, 0; 29, 29, 59), every `+`/`-` line inside a `git log` entry (`body`, `parents`,
`sha`, `subject`); `store_busy_exit_3` shows `diff lines 4` (the spec's 19 was measured before Task 1's fix; this
script run with the fix and the seam in place gives 4), two removed and two added, all in its busy step's envelope
message and stderr (`5 attempt(s)` for `1 attempt(s)`, and the lines), its `stderr:` line listing `lease <hex32:1>: a cleanup write after an
earlier error failed: close_window:`, `lease <hex32:1> missed a heartbeat: beat:`, `... release_claims:`,
`... release_lease:`.

Write down each count and, for `store_busy_exit_3`, each run's stderr line kinds; Step 6 copies them into the Findings.

- [ ] **Step 3: Classify any result that differs from the expected one**

Apply spec section 5.3 and 6.4, in this order:
- A name meant for `REPLAYED` with any non-zero count: if the counts differ between runs, it moves to `CHECKED_ONLY`
  and joins Findings entry 4 (Step 6) with the multi three; if the same non-empty diff repeats on all three runs, it is
  a real difference: classify it (an `unlit` defect gets a failing test first in its owning tier and the fix; a decided
  difference gets an `Expectation` in `tests/scenario/replay_expected.py` with a row first in
  `test_each_expectation_rewrites_only_its_form`; a hiding mask is a new Findings entry). A difference only a
  frozen-contract change could remove stops the card: report it and stop.
- A `check failures` list that is not `[]` for any of the seven: it is an `unlit` defect or a missing seam; stop and
  debug with superpowers:systematic-debugging before going on.
- A `multi_*` diff line outside a `git log` entry: a real difference; classify it as above.
- `store_busy_exit_3` whose diff lies outside its envelope message and stderr: classify it as above.

When everything matches the expected results, go on with Step 4 unchanged.

- [ ] **Step 4: List the seven in `REPLAYED` and `CHECKED_ONLY`**

Run `uv run xarch where tests/scenario/replay_subject.py`.

In `tests/scenario/replay_subject.py`, change the end of `REPLAYED` from

```python
    "timeout_killed_and_resumed",
    "contract_am",
```

to

```python
    "timeout_killed_and_resumed",
    "multi_repo_dir_refused",
    "multi_two_prefixes",
    "store_two_processes_in_order",
    "contract_am",
```

and the end of `CHECKED_ONLY` from

```python
    "detached_milestone",
    "detached_milestone_pause_resume",
)
```

to

```python
    "detached_milestone",
    "detached_milestone_pause_resume",
    "multi_claimed_card_refused",
    "multi_prefix_in_use_refused",
    "multi_resume_takes_over",
    "store_busy_exit_3",
)
```

Change nothing else in the file.

- [ ] **Step 5: Run the map test to verify it fails**

Run: `timeout 300 uv run pytest tests/scenario/test_replay_runs.py -q -k test_the_replay_map_has_one_row_per_scenario`
Expected: FAIL on `assert tuple(... if row["verdict"] != "left") == REPLAYED`: the map still has the three as `left`.

- [ ] **Step 6: Write the replay map**

In `docs/project/engine-test-map/replay.md`:

(a) Lines 14-15, replace

```
None of the replays of cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f` and `4b324ec4` shows a
difference that a mask hid.
```

with

```
None of the replays of cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f`, `4b324ec4` and `4bde458b`
shows a difference that a mask hid.
```

(b) Replace the whole of Findings entry 4 (from `4. \`parallel_one_lane\`'s,` through
`the three 44s identical. Their own checks still run against \`unlit\`. Milestone 5, the maintainer's call.`) with the
text below, putting the counts of Step 2 where the spec's counts stand (59, 59, 32; 29, 0, 0; 29, 29, 59):

```
4. `parallel_one_lane`'s, `board_blocked_pair`'s, `board_stacks_on_blocker`'s, `board_three_chain`'s,
   `detached_board`'s, `detached_milestone`'s and `detached_milestone_pause_resume`'s forms are not reproducible: the
   order of the integrate branch's `git log`, and so the `<sha:N>` ranks the mask hands out by first appearance, follows
   which second each concurrent lane's commits land in, so three replays of the same `unlit` commit differed from the
   expected form by 156, 162 and 162 diff lines (`parallel_one_lane`), 32, 52 and 32 (`board_blocked_pair`), 32, 34 and
   34 (`board_stacks_on_blocker`), 129, 152 and 52 (`board_three_chain`), 56, 52 and 52 (`detached_board`) and 44, 52
   and 32 (`detached_milestone`); five replays of `detached_milestone_pause_resume` differed by 44, 44, 44, 59 and 44,
   the three 44s identical. `multi_claimed_card_refused`'s, `multi_prefix_in_use_refused`'s and
   `multi_resume_takes_over`'s forms are not reproducible for the same reason, though each runs one slot
   (`--max-concurrent 1`): the tie is between commits of one lane landing in the same second, a `feat: implement this
   card` commit and a `docs: add spec and plan ...` commit or a merge trading places, so three replays differed by 59,
   59 and 32 (`multi_claimed_card_refused`), 29, 0 and 0 (`multi_prefix_in_use_refused`) and 29, 29 and 59
   (`multi_resume_takes_over`). Their own checks still run against `unlit`. Milestone 5, the maintainer's call.
```

(c) After entry 5 (which ends `... Milestone 5, the maintainer's call.`, just before the blank line and
`## Scenarios`), add entry 6 on the line directly after entry 5's last line (no blank line between them, so it stays in
the same list), putting Step 2's stderr lines where the measured four stand:

```
6. `store_busy_exit_3`'s form is left: its stderr's `missed a heartbeat` lines, how many and where among the cleanup
   lines, follow where the lease heartbeat's 5 s period (`HEARTBEAT_SECONDS`,
   `unlit/modules/runstore/adapters/live_control.py`) stands when the scenario takes the foreign lock, a time set by
   everything the run did before; three replays printed the same four lines, `close_window`, `missed a heartbeat`,
   `release_claims`, `release_lease`, where the recording (`store_busy_exit_3.json:213`) has five, `missed a
   heartbeat`, `close_window`, `missed a heartbeat`, `release_claims`, `release_lease`, and a slower or faster runner
   can print zero, one or two heartbeat lines in either place. The other difference, `5 attempt(s)` where the
   recording says `1 attempt(s)`, is the [busy timeout](../engine-deviations.md#the-writers-busy-timeout-is-250-ms)
   deviation and would be an expectation were the form compared. Its own checks still run against `unlit`. Milestone 5,
   the maintainer's call.
```

(d) Replace the seven rows (l. 106-112, each `| left | | card 03.5.9.7, multi-process and store |`) with:

```
| `multi_repo_dir_refused` | replayed | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[multi_repo_dir_refused]` | |
| `multi_claimed_card_refused` | left | | card 03.5.9.7, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each commit lands in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[multi_claimed_card_refused]` runs its own checks against `unlit` |
| `multi_two_prefixes` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[multi_two_prefixes]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `multi_prefix_in_use_refused` | left | | card 03.5.9.7, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each commit lands in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[multi_prefix_in_use_refused]` runs its own checks against `unlit` |
| `multi_resume_takes_over` | left | | card 03.5.9.7, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each commit lands in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[multi_resume_takes_over]` runs its own checks against `unlit` |
| `store_two_processes_in_order` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[store_two_processes_in_order]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `store_busy_exit_3` | left | | card 03.5.9.7, the stderr's missed-heartbeat lines follow the heartbeat's period against the foreign lock, so the form is not reproducible (Findings 6); `unlit` fix: a journal write that gives up mid-walk is `StoreBusyError`, not `SubtaskWalkError`; replay seam: `store_contention.STORE_NAME` names `runs.db`; `test_a_scenario_whose_form_is_left_still_passes_its_checks[store_busy_exit_3]` runs its own checks against `unlit` |
```

If Step 3 moved a name between the lists, write its row the way the rows of the list it landed in read.

- [ ] **Step 7: Write the deviations**

In `docs/project/engine-deviations.md`:

(a) "The writer's busy timeout is 250 ms", replace

```
- **Milestone 5.** The replay of `store_busy_exit_3` must expect 'through 5 attempt(s)' where the recording says
  '1 attempt(s)'.
```

with

```
- **Milestone 5.** The replay runs `store_busy_exit_3`'s own checks only (replay map Findings 6): its stderr's
  heartbeat lines are not reproducible. Were its form compared, it would expect 'through 5 attempt(s)' where the
  recording says '1 attempt(s)'.
```

(b) "The run database is `runs.db`", in the `Milestone 5.` line replace

```
  `contract_reads.STORE_ENTRY` and `store_contention.STORE_NAME` for `contract_status` (the store's creation and the
  write lock another process holds), and `feed_contract.Feed.replace_database` for `feed_replaced_larger` and
```

with

```
  `contract_reads.STORE_ENTRY` for `contract_status` (the store's creation), `store_contention.STORE_NAME` for
  `contract_status` and `store_busy_exit_3` (the write lock another process holds), and
  `feed_contract.Feed.replace_database` for `feed_replaced_larger` and
```

(the line after, `feed_replaced_smaller\` (which remove the store and its \`-wal\` and \`-shm\` files).`, is unchanged;
rewrap only if a line passes 120 characters).

(c) "A run's git or walk failure is an envelope", replace the `unlit` bullet

```
- **`unlit`.** `WorkflowStepFailed` is the envelope `{"type": "WorkflowStepError", ...}` and `WalkFailed` is
  `SubtaskWalkError`, both exit 3, foreground and in a detached child's report alike.
```

with

```
- **`unlit`.** `WorkflowStepFailed` is the envelope `{"type": "WorkflowStepError", ...}` and `WalkFailed` is
  `SubtaskWalkError`, both exit 3, foreground and in a detached child's report alike. A journal write that gives up
  mid-walk is the store's `StoreBusyError`, as in `am` (`store_busy_exit_3.json:205-212`).
```

- [ ] **Step 8: Run the support tests to verify they pass**

Run: `timeout 600 uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`
Expected: all pass, `test_the_replay_map_has_one_row_per_scenario` and `test_as_am_undoes_as_unlit[<name>]` for the
three new `REPLAYED` names among them.

Run: `timeout 300 uv run pytest tests/architecture -q`
Expected: all pass (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py` included).

Run: `grep -c "card 03.5.9.7, multi-process and store" docs/project/engine-test-map/replay.md`
Expected: `0`.

- [ ] **Step 9: Run the family's replays three times**

```bash
for run in 1 2 3; do timeout 3600 uv run pytest tests/scenario -k 'multi_ or store_' -q 2>&1 | tail -3; done
```

Expected: each run all green, its summary counting the three `test_the_replay_matches_its_recording[...]` and three
`test_as_am_undoes_as_unlit[...]` cases, the four `test_a_scenario_whose_form_is_left_still_passes_its_checks[...]`
cases, the frozen recording tests of `test_multi_process.py` and `test_store_contention.py` whose ids match, and the
support tests whose ids match (`test_the_busy_store_scenario_locks_unlits_store` among them). A name of `REPLAYED` that
fails any of the three goes back to Step 3.

- [ ] **Step 10: Run the gates and check the scope of the change**

Run: `timeout 1800 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

Run: `git diff --stat 0d0e0d7 -- tests/scenario`
Expected: only `tests/scenario/replay_seams.py`, `tests/scenario/replay_subject.py` and
`tests/scenario/test_replay_runs.py` listed.

- [ ] **Step 11: Commit**

```bash
git add tests/scenario/replay_subject.py docs/project/engine-test-map/replay.md docs/project/engine-deviations.md
git commit -m "test(scenario): replay the multi-process and store families against unlit; four forms are left and their checks run"
```

Report in the card's closing note: every diff line count of Step 2, each `store_busy_exit_3` run's stderr line kinds,
and the counts of each Step 9 run.

---

## Self-review against the spec

- §1 goal, the seven scenarios: Task 3 Steps 2-4, 9. Observable result (`-k 'multi_ or store_'` passes; no row reads
  `card 03.5.9.7, multi-process and store`): Task 3 Steps 8-9.
- §3 constraints: Global Constraints; only the three replay files change under `tests/scenario/` (Task 3 Step 10).
- §4 files: every row has a task (walker, ports, errors, drive service, results → Task 1; `test_composition.py` → Task
  1; `replay_seams.py`, `test_replay_runs.py` → Task 2; `replay_subject.py`, both docs → Task 3).
- §5.1 fix and docstrings: Task 1 Steps 3, 5. §5.2 seam (named, reused for `contract_status`, docstring): Task 2 Step 3.
  §5.3 lists and order: Task 3 Step 4. §5.4 `store_busy_exit_3` left, no expectation: Task 3 Steps 4, 6.
- §6.1 test: Task 1 Step 1; third value asserts `save_checkpoint`, the walk's first journal write as measured (the
  spec's fallback rule), never dropped. §6.2: Task 2 Step 1. §6.3: Task 3 Step 9. §6.4: Task 3 Step 3.
- §7 verification: three measured runs (Task 3 Step 2), three pytest runs (Step 9), acceptance file (Task 1 Step 4),
  support tests (Task 2 Step 4, Task 3 Step 8), gates, diff stat (Task 3 Step 10).
- §8 documents: Task 3 Steps 6-7.
- Placeholders: none; the measured counts in the Findings are the spec's, to be replaced by the executor's own
  measurements where they differ.
- Names: `UNLIT_STORE_NAME`, `_BUSY_WALK`, `a_stand_in_path`, `test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`,
  `test_the_busy_store_scenario_locks_unlits_store` are used the same way in every task.
<!-- task-pipeline: validated -->
