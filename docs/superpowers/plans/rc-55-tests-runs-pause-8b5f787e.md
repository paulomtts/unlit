# RC.55 tests(runs): pause, cancel, settle, reset, check run the real code: design

Card `8b5f787e` (milestone M09 Real-code tests, story SG Runs onto real code). Plan: Story G, Task 55 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`; Story G and its table, the batch row
"55"; "The migration recipe"; "Global Constraints"; "Review Focus"). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), called **RCT** below. Neither file
is in this checkout's tree: read them with `git show f649c345:<path>`. RC.52
(`docs/superpowers/specs/rc-52-tests-runs-wired-ce65f6b2.md`) wrote the rig this card uses; RC.54
(`docs/superpowers/specs/rc-54-tests-runs-plan-fe085b0e.md`) is the previous batch and settled the "store busy" and
"board lock" questions this card meets again.

## 1. Goal

Move these five files of `tests/modules/runs/application/` off the own-code fakes and onto the real code, as
`bootstrap/` wires it, through `tests/modules/runs/application/wired.py`:

| Abbrev in the test map | File | Ids now | Fakes it reaches now |
|---|---|---|---|
| QP | `test_pause.py` | 8 (7 rows of `test_pause`, 1 standalone) | `FakeRunRecords.control_answers`, `rig.journal` |
| QC | `test_cancel.py` | 8 (7 rows of `test_cancel`, 1 standalone) | same as QP |
| SE | `test_settle.py` | 31 rows of `test_settle` | `a_settle_rig`: `FakeRunRecords.located`, `FakeRunSettings`, `FakeIsolationProbe`, `FakeWorkflowSteps` git map |
| ZC | `test_reset.py` | 13 (12 rows of `test_reset`, 1 standalone) | `FakeRunRecords` (runs, leases, refusal, hold_refusal, held_runs, took_over, checkpoints, open_checkpoints, located, located_from) |
| — | `test_check.py` | 10 (8 rows of `test_check`, 2 standalone) | `FakeRunRecords`, `FakeRunsBoard` (+ `board_seeds.py`), `ABoardThatCrashes` |

70 ids in all (`uv run pytest --collect-only -q <files>`). After the card no test in these files builds a `Fake*` of
`unlit`'s own code, a rig of `services/story_rig.py`, or a helper of `helpers.py`. Each id stays, or is named under
`Dropped:` in the commit body. Every test stays in the **integration** tier (`uv run xarch where` says so): it drives
`RunsController` (`w.runs`) as `bootstrap/` wires it, with real `git`, real disk and real SQLite in the sandbox, and
fakes only edges.

## 2. Inherited constraints

- RCT 3: the rule's wording. Tests run real code and fake only the edges.
- RCT 4.1: the only fakes are the ten edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`. No new `Fake*` class; no subclass of an own-code fake (so `ABoardThatCrashes` goes).
- RCT 5.2: services and the controller are built from `App.ports.runs`; RCT 5.3: `SANDBOX`, `DATA`, `REPO`, `NOW`,
  `HERE` of `tests/fakes/edges.py`, and `wired(**given)` writes starting state through the real CLI, controllers and
  `App.ports`; RCT 5.5: runs tests use real `git` in a repository made by `a_repository`.
- RCT 7: a test keeps its path, function name and row ids; an id that goes is named `<id>: fake-only` or
  `<id>: moved to <test id>`; an assertion on an own-code fake becomes one on the `Result`, a real read, or an edge
  fake.
- RCT 8: a test over 1 s, or a file whose tests average over 150 ms, is reported with where the time goes.
- Plan "The migration recipe", all nine steps; Story G's rules on assertions (journal → store, board, repository or
  edge reads).
- Plan Global Constraints: no `#` comments; contract-only docstrings; `xarch where` before a new file;
  `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and
  `guards.dead-code.known` untouched; no wall-clock reads (`tests/architecture/test_no_wall_clock.py`); no private
  details; the three gates green on the card alone.
- `xarch where` for all five files: integration tier; may import the runs module's `application/controller.py`,
  `application/services/`, `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`,
  `bootstrap/`, `tests/fakes/` and `tests/modules/runs/`. **Not** the runstore or workflow contracts or domains, so no
  `CheckpointEntry`, `CheckpointRecord`, `SaveCheckpoint` (see 3.4).

## 3. Where the code and the plan disagree (the code wins)

The commit message and the report name each of these.

1. **Messages are the real code's.** Every expected text that names the repository is built from `str(REPO)` (or
   `w.repository`), never `/work/rel/repo`, `/repo` or `ROOT`. Texts the real code words differently from the fake's
   scripted text (the repo-dir refusal, the unknown-run refusal, the profile refusals, the isolation fallback, the
   lease holder's pid and host) take the real wording: the implementer runs the row once, reads the real text, and
   writes it into the expectation as an f-string over `REPO`, `os.getpid()`, `HERE`, `NOW`. Each such change is named
   in the commit body.
2. **Time is the edge clock's.** `AT`/`EARLIER` become `NOW` and `NOW + timedelta(...)` read through `w.fakes.clock`
   (`advance`). No `datetime.now()`.
3. **Leases are real.** A "live" run is one this test process holds: a run recorded `started` through `RunSeed`, then
   `w.app.ports.runs.records.hold(run_id, ())` (lease pid `os.getpid()`, host `HERE`, heartbeat the clock's now; the
   default `FakeProcesses` says the pid is alive). `records.hand_off(token)` keeps the lease row without a heartbeat,
   so `w.fakes.clock.advance(seconds)` ages it: under `LEASE_STALE_SECONDS` (30, `runstore/domain/lease_row.py`) it is
   live, over it it is dead. A run recorded `started` whose seeding hold was released has no lease (dead, holder
   `None`).
4. **Checkpoints are seeded as rows.** No port the integration tier may import writes a checkpoint (every route takes a
   runstore or workflow type), and a real card run that leaves one costs about 1.6 s
   (`test_wired_card.py`). The `reset` row therefore writes its checkpoint rows straight into the sandbox run store,
   through `w.app.run_store.connect()` (`App.run_store` is `bootstrap/`'s), as "a row that says so" (recipe step 6):
   `INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)` with
   `project_id` read from `projects` for `str(REPO)` after `records.locate(REPO)`, `agent` `'{}'` (or the smallest text
   the reader accepts) and `saved_at` an ISO time. This is a local helper in `test_reset.py`
   (`a_checkpoint_row(w, run_id, card_id, seq, reason, saved_at, workflow="task")`), not a `wired` keyword: `wired`
   keywords write through controllers and ports only.
5. **Board ids are minted.** Cards are seeded with `CardSeed`; ids come from `w.ids[title]`. `shape_problem`,
   `shape_refusal` and `seed_*` of `services/board_seeds.py` take literal plan ids and a `FakeBoardPort`; this card
   does not use them. `test_check.py` builds its expected texts from `w.ids` with local functions of the same wording
   (`shape_refusal` is the run's wording, copied as a local function or, if `board_seeds.py`'s text helper can be
   called with minted ids, reused); `board_seeds.py` itself is not edited (other files still use it).
6. **No fake or helper is deleted.** `helpers.py` is still used by `test_resume.py` and `test_run.py`;
   `a_settle_rig` by `services/test_run_flags_service.py`; `FakeRunRecords`, `FakeRunsBoard` and `board_seeds.py` by
   many unmigrated files. `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is unchanged. Task 76 deletes
   them. The implementer re-runs `grep -rlw` for each before committing and deletes only what has no user left.
7. **The milestone and card phases are the real workflow's.** `TASK_PHASES` of `story_rig.py` goes; the expected
   "the agent phases are: ..." text is the list the real `SettleRun` refusal prints (read once, written as a constant
   in `test_settle.py`).

## 4. Observable behaviour, file by file

Common wiring for every file: `from tests.modules.runs.application.wired import CardSeed, RunSeed, a_repository, git,
wired` and `from tests.fakes.edges import HERE, NOW, REPO, SANDBOX` as needed. `FOLDER` (a relative path the fakes
used) becomes either `REPO` or, in the "as given" tests, `REPO.relative_to(SANDBOX)` under
`contextlib.chdir(SANDBOX)`. A non-directory repo-dir is `SANDBOX / "nowhere"` (absent) or a file made in the
sandbox; its expected text is the real `RepoDirError` text.

A recorded run is `RunSeed(a_milestone_run(RUN, status=..., workflow=...).model_copy(update={"repo_dir": REPO}))`
(`tests/modules/runs/builders.py`). `RUN = "r1"`.

### 4.1 `test_pause.py` (QP) and 4.2 `test_cancel.py` (QC)

Path: `RunsController.pause`/`cancel` → `ControlService` → `RunstoreRunRecords.request_control` → runstore
`ControlTarget.lease_for`. The two files are the same table with the command swapped; every row is kept.

| Row | Given (real state) | Then |
|---|---|---|
| `requested` | `RUN` recorded `started`; the request is made inside `records.hold(RUN, ())` | `ControlRequested` with `requested_at == NOW.isoformat()`, `already_requested False`, the same message |
| `already-requested` | as `requested`; inside the hold a `cancel` is made at `NOW`, the clock advances 3 s, then the row's command | pause: effective `cancel`, `requested_at == NOW.isoformat()`, `already_requested True`, the same message; cancel: the same with command `cancel` |
| `unknown-run` | nothing recorded | `ControlRefused("UnknownRunError", <real text>)` |
| `not-running` | `RUN` recorded `stopped` (pause) / `done` (cancel) | `ControlRefused("NotRunningError", <the same text>)` |
| `dead-run` | pause: `RUN` recorded `started`, no lease (holder `None` text); cancel: recorded `started`, held, `hand_off(token)`, clock advanced 31 s (holder text with `os.getpid()`, `HERE`, `31s ago`) | `ControlRefused("DeadRunError", <real text>)` |
| `not-accepting` | `RUN` recorded `started`; inside the hold, `records.controlled(lambda: None, token=token, stop=StopSignal())` has returned (its window is closed), then the request | `ControlRefused("NotAcceptingError", <the same text>)` |
| `repo-dir` | `when` names a path that is not a directory | `ControlRefused("RepoDirError", <real text>)` |

If the request cannot be made from inside the same process's hold (the store refuses its own holder, or the
`controlled` window is the only accepting state), the row uses `hand_off(token)` with the clock unmoved for a live
lease; the code wins and the commit says which state each row uses.

- `test_a_pause_asks_the_records_once_with_the_run_and_the_folder_as_given` /
  `test_a_cancel_asks_the_records_once_...` — kept. Given: `RUN` live as in `requested`; `when` names the repository
  relative to `SANDBOX` under `contextlib.chdir(SANDBOX)`. Then: the answer is `ControlRequested` with
  `already_requested False` (the relative folder was located as typed, and nothing else was asked first), and a second
  identical request answers `already_requested True` with the first `requested_at` (exactly one request is recorded).
  No journal is read.

### 4.3 `test_settle.py` (SE)

Path: `RunsController.settle` → `RunFlagsService.settle`: flags (no I/O), then `records.locate`, the profile from
`REPO/unlit.toml`, isolation through `HarnessIsolationProbe` over `FakeProbeRunner` (keyed by the probe's first word,
`bwrap`, `unshare`; an unscripted probe raises `KeyError`), then the base branch with real `git`. `ROOT` becomes
`REPO`. Every row is kept; the map names rows of `SE::test_settle` by id (`test_base_branch.md`, `test_cli.md`,
`test_runs.md`, `test_orchestrate.md`, `test_errors.md`), so no row id changes.

The parametrize `given` becomes keyword arguments for `wired` plus a repository: a row's `given` is a dict with any
of `profile` (the `unlit.toml` text), `branches` (for `a_repository`), `probes`, `origin_head` (a branch name the
test points `refs/remotes/origin/HEAD` at with `git(REPO, "symbolic-ref", "refs/remotes/origin/HEAD",
"refs/remotes/origin/<name>")`). The test body: `a_repository(branches=..., profile=...)`, optional `origin_head`,
`w = wired(probes=...)`, `assert w.runs.settle(when) == then`. Default probes `{"bwrap": 0}` where the row reaches
isolation with `auto` or `bwrap` and expects `bwrap`.

- Profile rows (`settled-from-profile`, `flags-over-profile`, `from-env-empty-list`): profile text
  `[run]\nbase_branch = "trunk"\n[verify]\ncommands = ["profile suite"]\n[harness]\ntimeout = 900\n` (keys as
  `services/test_run_settings_service.py` and `profile/domain/published.py` use them) and a `trunk` branch. Same
  expectations.
- `base-from-profile`: profile `[run]\nbase_branch = "trunk"\n`, branch `trunk`.
- `base-from-flag`: branch `trunk`.
- `base-missing`: branch `trunk`; `SettleRefused("BaseBranchError", f"--base-branch 'nope' is not a branch of
  {REPO}; existing branches: main, trunk")` (real list; the code wins on order).
- `base-derived`: branches `{"origin/trunk": ["t"]}`, `origin_head` `trunk`; base `trunk`.
- `invalid-profile`: a profile the real profile module refuses as invalid (`[run]\nmax_concurrent = 0\n` or the
  smallest invalid value it names); `SettleRefused("InvalidProfileError", <real text over REPO / "unlit.toml">)`.
- `unreadable-profile`: a profile that is not TOML (e.g. `"[run\n"`); `SettleRefused("UnreadableProfileError", <real
  text>)`.
- `isolation-auto-falls-back`: probes `{"bwrap": 1, "unshare": 1}`; `RunSettled(REPO, RecordedSettings(), "main",
  "direct", <the harness's real warning>)`.
- `isolation-named`: probes `{"bwrap": 0}`; same expectation.
- `isolation-unavailable`: probes `{"bwrap": 1}`, `isolation="bwrap"`; `SettleRefused("IsolationUnavailableError",
  <real text>)`.
- `dry-run-probes-nothing`: no probes scripted; `RunSettled(REPO, RecordedSettings(), "main")`. Passing proves no
  probe ran (an unscripted probe raises).
- `repo-dir`, `repo-dir-before-base`: `when`'s folder is a non-directory; `SettleRefused("RepoDirError", <real
  text>)`. `repo-dir-before-base` keeps `base_branch="nope"`, proving locate comes first.
- Flag-only rows (`from-env-*`, `harness-timeouts`, `no-harness-timeout`, `flag-refused-*`, `*-resolve`,
  `milestone-lists-resolve`, `dry-run-refuses-a-malformed-timeout`): `when` as now with `REPO`; the refused rows keep
  their texts except the phase list (3.7). Rows that settle expect probes `{"bwrap": 0}` and base `main`.

### 4.4 `test_reset.py` (ZC)

Path: `RunsController.reset` → `ResetService.reset` over the real store (its docstring orders the refusals:
locate, unknown, live lease, `done`, then the hold; under the hold the run is read again).

| Row | Given | Then |
|---|---|---|
| `reset` | `RUN` recorded `stopped` (workflow `task`); checkpoint rows: `card-1`/`task` seq 1 `turn` in `RUN` at `NOW`, and `card-1`/`task` seq 2 `turn` in `r0` at `NOW + 1s` (newer, so the card is still open in `r0` once `RUN` is canceled; `r0` has no runs row, which reads as not canceled) | same payload: `cards == [{"card_id": "card-1", "workflow": "task", "open_in": "r0"}]`; `w.run(RUN).status == "canceled"` |
| `no-checkpoint` | `RUN` recorded `stopped` | same payload; status `canceled` in the store |
| `already-canceled` | `RUN` recorded `canceled` | same payload |
| `took-over` | `RUN` recorded `stopped`; held, `hand_off(token)`, clock advanced 10 minutes | `took_over == {"pid": os.getpid(), "host": HERE, "heartbeat_at": NOW.isoformat()}`; the rest as `no-checkpoint` |
| `unknown-run` | nothing recorded | `ResetRefused("UnknownRunError", <real text naming REPO>)` |
| `live` | `RUN` recorded `stopped`; held, `hand_off(token)`, clock advanced 5 s | `ResetRefused("RunIsLiveError", <real ResetOfLiveRunError text: pid os.getpid(), host HERE, heartbeat 5s ago>)`; the store still says `stopped` |
| `done` | `RUN` recorded `done` | `ResetRefused("NotResettableError", DONE_TEXT)` |
| `repo-dir` | `RUN` recorded `stopped`; `when`'s folder a non-directory | `ResetRefused("RepoDirError", <real text>)` |

Dropped (all four depend on a state changing between two reads of one call, or on a busy store no edge reaches):

- `test_reset[live-at-hold]` — `Dropped: moved to
  tests/modules/runs/application/services/test_reset_service.py::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry`
  if that id exists when the card runs (RC.57 migrates that file), else `fake-only`: a live holder appearing between
  `live_lease` and `hold` is a race inside one call with no edge to time it.
- `test_reset[done-under-hold]` — `fake-only`: the run turning `done` between the first read and the hold is the same
  race.
- `test_reset[store-busy-at-hold]` — `fake-only`: the store's busy retry sleeps for real and no edge reaches it
  (RC.54, commits `7f214276`, `98cfe00a`). It is not "moved to"
  `tests/acceptance/test_composition.py::test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`: that test
  drives the walker, never `reset`, so it does not prove this case.
- `test_reset[store-busy]` — `fake-only`: `latest_open_checkpoint` is a read and a held write lock does not block a
  read (RC.54).

The two store-busy rows are not tried with a held write lock: the retry sleeps on the real clock (RC.54), so such a row
would cost seconds and break recipe step 8. The two race rows are not reachable without a fake that rewrites a run
between reads. The commit names all four. The `test_cli.md` row of
`test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check:15074` names `ZC::test_reset` row
`live-at-hold`: if that row goes, the map row drops `ZC::test_reset` from its tests and its note, and keeps `ZS`.
`test_cli.md` Finding 49 (line 209, "The fake's `held_runs` maps a run to `Run | None`") is reworded, since
`ZC::test_reset` no longer scripts `held_runs`: the vanished-under-hold case is then named as dropped `fake-only`
(keeping the Finding's closing "None, by design."). Likewise Finding 40 (line 145, "whose fake answers scripted
values (`QP::test_pause`, `QC::test_cancel`)") is reworded to say `QP` and `QC` drive the real `request_control`
over the store; its closing sentence stays. `tests/architecture/test_findings_name_their_closing.py` must still pass.

- `test_a_reset_locates_the_folder_as_given` — kept. Given: `RUN` recorded `stopped`; `when` names the repository
  relative to `SANDBOX` under `contextlib.chdir(SANDBOX)`. Then: `RunReset` with `previous_status "stopped"` and the
  store says `canceled` for the run of `REPO` (the relative folder reached the real locate).

### 4.5 `test_check.py`

Path: `RunsController.check` → `ShapeCheckService.check` over `records.locate` and the real board's roots. Board
`MILESTONE` (the id) becomes `w.ids["Milestone 3: orchestration"]` (the `MILESTONE_TITLE`); a seed of a milestone,
its stories (`Story n`) and subtasks (`Story n subtask k`, each blocked by the one before) is a `CardSeed` list built
by local functions (`a_chained_milestone()`, `an_unchained_story()`, `two_misshapen_milestones_one_after_the_other()`)
that return the seeds.

| Row | Given | Then |
|---|---|---|
| `checked` | milestone, story 1, two chained subtasks | `ShapeChecked({"milestones": [{"milestone_id": w.ids[MILESTONE_TITLE], "title": MILESTONE_TITLE}]})` |
| `records-refused` | `when`'s folder a non-directory | `CheckRefused("RepoDirError", <real text>)` |
| `board-failed` | no cards seeded (so `unlit init` never ran) | `CheckRefused("BoardError", <real text: no registered project at or above REPO ...>)` |
| `milestone-not-found` | as `checked`; name `"nothing like it"` | same message over the real root titles |
| `card-shape` | milestone, story 1 with subtask 1 and an unchained subtask 2 | `CheckRefused("CardShapeError", <the run's text over w.ids>)` |
| `card-shape-several` | milestone 3 with story 2 holding a deep card under its subtask 1; `Milestone 901` with an unchained story 1, blocked by milestone 3 | both refusals joined by a newline, in judged order, over `w.ids` |
| `census-order` | two stories that block each other | `CheckRefused("CensusOrderError", <real text over w.ids>)` |
| `dependency-cycle` | two milestones that block each other | `CheckRefused("DependencyCycleError", <real text over w.ids>)` |

The board refuses a block cycle on `add` and `update` (`closes_a_block_cycle` in the board's card service). The
cycle rows reach their path through `unlit export` of the seeded board, the snapshot edited to add the closing
`blocked_by` edge, and `unlit import --yes` (the import service has no cycle check), all through the real CLI as
`wired.py` drives it; the snapshot file lives in the sandbox. If import refuses the cycle, or the route makes the row
cost over 1 s, the rows go: `census-order: moved to
tests/modules/runs/application/logic/test_order_siblings.py::test_cycle_raises_could_not_be_ordered`;
`dependency-cycle: moved to
tests/modules/runs/application/logic/test_board_levels.py::test_a_two_milestone_cycle_stops_board_levels_naming_both`.
A cycle the real board cannot hold through any CLI path is a deviation worth recording only if `am` allowed it; the
implementer checks `docs/project/engine-deviations.md` and adds nothing if the board's refusal is already there.

- `test_an_error_that_is_no_refusal_propagates` — `Dropped: fake-only`. `ABoardThatCrashes` is a subclass of an
  own-code fake; no edge makes the real board's `roots` raise a non-`BoardError`.
- `test_a_check_locates_the_folder_as_given` — kept. Given: the chained milestone; `when` names the repository
  relative to `SANDBOX` under `contextlib.chdir(SANDBOX)`. Then: `ShapeChecked` as in `checked`.

`test_check.py` is named by no row of `docs/project/engine-test-map/`.

## 5. Tests that prove it

All in the **integration** tier (the five existing files; no new test file): each drives one use case through the
real `RunsController` wired by `bootstrap/` and asserts the `Result`, or a real read (`w.run`, `w.statuses`), which is
what that tier proves. A test that asserted a fake's journal or `located_from` now asserts the `Result` and a real
read of the store, which is what the integration tier is for; no unit or acceptance test is added.

Recipe step 4 binds every kept row: flip one row per `Result` variant per file (e.g. `requested` → `ControlRefused`,
`settled` → `SettleRefused`, `reset` → `ResetRefused`, `checked` → `CheckRefused`) and see it fail showing the real
outcome its id names; a row that passes with its outcome flipped does not reach its path and its `given` is fixed.

## 6. Size and split

The explore step's estimate is that pause, cancel and settle are mechanical and reset (checkpoint rows, lease ageing)
and check (minted ids, cycle seeding) are the hard parts. The plan carries two tasks, one commit each:

- **Task A:** `test_pause.py`, `test_cancel.py`, `test_settle.py`, test map rows they touch.
- **Task B:** `test_reset.py`, `test_check.py`, test map rows they touch.

If the implement step will not fit 30 minutes, the card stops after Task A and reports the split (Task B as its own
card); it never finishes by dropping cases that have a real path.

## 7. Out of scope

- Every other file of Story G (they stay on the old rig until their card): `services/test_reset_service.py`,
  `services/test_run_flags_service.py`, `services/test_shape_check_service.py`, `test_resume.py`, `test_run.py` and
  the rest.
- Deleting `helpers.py`, `services/story_rig.py`, `services/board_seeds.py`, any runs fake or its port test, or any
  `LEGACY_RUNS` entry (Task 76), unless `grep -rlw` shows no user left.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py` (a needed knob only as its own small commit with a test in
  `tests/acceptance/test_edges.py`), `tests/fakes/fake_board_port.py` (RC.77).
- Any change to `unlit/` except a bug a real-code test finds (fixed in this card with a test, and written up in
  `docs/project/engine-deviations.md` when it deviates from `am`). Wiring the edge sleeper into the store's busy retry
  is a `bootstrap/` change outside this card.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, `xarch`, `pytest-xdist`.

## 8. Review Focus (for the plan and the review step)

1. A row that passes over real code for the wrong reason: a `repo-dir` path that is relative and resolves to an
   existing folder, a `dead-run` row whose lease is still live, a settle row that refuses at the profile before the
   base branch it names. Recipe step 4 is the check.
2. Lease state leaking between tests: `hand_off` leaves a lease row and the process-wide lock registry; every test
   builds a new `wired()` over an emptied sandbox (`test_the_sandbox_is_empty_before_every_test`), and no hold
   outlives its test's `with` block.
3. A checkpoint row whose `saved_at` order is the reverse of what the row means (the `reset` row must answer
   `open_in: "r0"`, which needs `r0`'s row newer than `RUN`'s).
4. Hidden expectation drift: an expected text copied from a run without reading it (the real text names `REPO`, the
   real pid and `HERE`); each changed text is listed in the commit body.
5. The files growing slow: 70 ids that ran in 0.09 s now copy a repository and build an app each; recipe step 8
   reports any test over 1 s and any file averaging over 150 ms, with where the time goes.

## 9. Verification

- `uv run pytest -q --durations=10 tests/modules/runs/application/test_{pause,cancel,settle,reset,check}.py`
- `uv run pytest --collect-only -q <files> > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt`: every line gone is
  in `Dropped:`.
- `uv run pytest -q tests/architecture`
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

---

# RC.55 Pause, cancel, settle, reset and check run the real code: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_pause.py`, `test_cancel.py`, `test_settle.py`, `test_reset.py` and `test_check.py` of
`tests/modules/runs/application/` off the own-code fakes and onto the real `RunsController` as `bootstrap/` wires it.

**Architecture:** Each test builds `wired(...)` from `tests/modules/runs/application/wired.py` (the real app over the
edge fakes, real `git`, real SQLite and the real board in the sandbox), writes its starting state through the real
store, the real board CLI or the repository, drives one controller call, and asserts the `Result` (and, for reset, the
status the store holds afterwards). No `unlit/` code changes; no fake or helper is deleted.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch` (`scenario-coverage` and `fakes-are-edges` guards), SQLite.

**Spec:** `docs/superpowers/specs/rc-55-tests-runs-pause-8b5f787e.md` (prepended above). The batch recipe is
"The migration recipe" of `docs/superpowers/plans/2026-12-09-real-code-tests.md` at commit `f649c345`
(`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`).

## Global Constraints

- Each task leaves all three gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and
  `guards.dead-code.known` are not edited. `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is unchanged.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `fake-only` or `moved to <test id>`.
- The only fakes are the ten edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`. No new `Fake*` class, no subclass of an own-code fake.
- No wall-clock reads (`tests/architecture/test_no_wall_clock.py`); time is `NOW` and `w.fakes.clock.advance(...)`.
- The five files stay in the **integration** tier and may import only what `uv run xarch where <file>` allows (no
  runstore or workflow contract or domain type).
- A test over 1 s, or a file whose tests average over 150 ms, is reported with where the time goes.
- Never use `pkill`/`killall`; stop a stuck run with `timeout 300 uv run pytest ...`.

## Review Focus

1. **A `repo-dir` row that resolves to a real folder** (a relative path under the wrong cwd): every `repo-dir` row
   names the absolute `NOWHERE = SANDBOX / "nowhere"`, and its expected text names `NOWHERE` twice; a row that reached
   the board or the store instead would answer another kind. Owned by both tasks (rows `repo-dir`, `records-refused`,
   `repo-dir-before-base`), and Step "see it fail" of each task flips one row per variant.
2. **A lease that is live when the row means dead, or the reverse**: `dead-run` (pause) has no lease at all,
   `dead-run` (cancel) and `took-over` age a handed-off lease past `LEASE_STALE_SECONDS` (30 s) by 31 s and 600 s,
   `live` ages it by only 5 s; every hold is a `with` block that ends inside the test. Owned by Task A (cancel row
   `dead-run`) and Task B (reset rows `took-over`, `live`, the latter also asserting the store still says `stopped`).
3. **Checkpoint rows in the wrong order**: the `reset` row writes `RUN`'s row at `NOW` and `r0`'s at `NOW + 1s`, and
   expects `open_in: "r0"`; reversed, the row would answer `open_in: None` and fail. Owned by Task B (row `reset`).
4. **Expected texts copied rather than read**: every text naming the repository, the pid or the host is an f-string
   over `REPO`, `NOWHERE`, `PROFILE_FILE`, `os.getpid()`, `HERE`; the code below was run against the real code on
   2026-12-10 and passed. Owned by both tasks (every refused row).
5. **The files growing slow**: each store-backed test costs about 0.3 to 0.5 s (see "What the probes established").
   Owned by both tasks: the durations step and the report name it.

## What the probes established (read before Task A)

These were run against the real code in this worktree before the plan was written; the code below is the code that
passed (65 passed, `ruff` clean, `xarch check --strict` "no violations", the four map/guard meta-tests green).

- **`xarch`'s `scenario-coverage` guard binds the table tests.** A test body with an `if` statement or an `if`
  expression fails it, and the `then` column of each row must be a call of a variant of the use case's union
  (`ControlRequested`/`ControlRefused`, `RunSettled`/`RunFlagRefused`/`SettleRefused`, `RunReset`/`ResetRefused`,
  `ShapeChecked`/`CheckRefused`) written in the row, not a lambda or a tuple. Hence: pause and cancel carry the
  recorded runs as a list in `given`; settle builds its repository in a helper `wired_over(given)`; reset adds a fourth
  column `stored` after `then`; check writes ids as `<title>` placeholders that `minted(value, w.ids)` replaces after
  seeding. Extra columns are allowed (the guard needs `given`, `when`, `then` among them).
- **Pause and cancel inside the test's own hold work.** `records.hold(RUN, ())` in the test process makes a live,
  accepting lease (pid `os.getpid()`, host `HERE`); a request made inside it is recorded; `records.controlled(lambda:
  None, token=token, stop=StopSignal())` closes the window, and a request after it is `NotAcceptingError`. A run
  recorded `started` through `RunSeed` has no lease once `wired` releases its seeding hold (pause `dead-run`). A held
  lease handed off with `records.hand_off(token)` keeps its row; the clock advanced 31 s makes it dead (cancel
  `dead-run`), unadvanced it stays live.
- **`requested_at` of an already-requested row is the first request's time** (`NOW`), even after the clock moved.
- **Real texts that differ from the old scripted ones:** the repo-dir refusal is
  `--repo-dir '<NOWHERE>' is not a directory (resolved to <NOWHERE>)`; the profile refusal says `must be 1 or more`;
  the unreadable profile carries `tomllib`'s text `Expected ']' at the end of a table declaration (at line 1, column 5)`;
  the isolation refusal is `isolation bwrap is unavailable: bwrap --bind / / --dev-bind /dev /dev --proc /proc
  --unshare-pid --die-with-parent --new-session true exited 1 — pass --isolation none to run without it`; the cancel
  dead-lease text names `pid {os.getpid()} on this-host`; the reset unknown-run text names `REPO`; the board with no
  project answers `no registered project at or above {REPO}; run \`unlit init\` there`.
- **The phase list** the real `SettleRun` refusal prints is `explore, spec, validate_spec, plan, validate_plan,
  implement, review` (milestone and board runs add `, resolve`).
- **Cycles reach the check through `unlit export` / `unlit import --yes`.** Import keeps the minted ids and has no
  cycle check; each cycle row costs about 0.17 s.
- **Checkpoint rows** go into the sandbox run store through `w.app.run_store.connect()`: `projects` has columns
  `id, repo_dir, created_at`; the row must be committed (`connection.commit()`), since the outermost `connect()` block
  rolls an open transaction back.
- **Time:** every test that writes the run store (pause, cancel, reset) takes about 0.3 to 0.5 s: the first
  `connect()` creates and migrates the SQLite file (about 250 statements and 12 commits) in the sandbox on disk.
  Settle and check tests take 0.01 to 0.17 s. No test is over 1 s; `test_pause.py`, `test_cancel.py` and
  `test_reset.py` average over 150 ms, which the commit bodies and the report name.
- **`test_reset_service.py::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry` exists** (line 152), so
  `test_reset[live-at-hold]` is `moved to` it.
- **Nothing becomes unused:** after both tasks `helpers` (108 files), `a_bare_rig` (9), `a_settle_rig` (2),
  `TASK_PHASES` (5), `board_seeds` (18), `FakeRunRecords` (22), `FakeRunsBoard` (15) still have users.

## Where the code and the spec disagree (the code wins; name each in the commit body)

1. Spec 4.3's `origin_head` key becomes a `git` key: a list of `git` argument tuples run in `REPO` by `wired_over`
   (`ORIGIN_HEAD_AT_TRUNK`), since the test body may hold no `if`.
2. Spec 4.4's "`w.run(RUN).status`" assertion is the table's fourth column `stored`, read as
   `getattr(w.run(RUN), "status", None)` for every row (so `unknown-run` checks `None`, `live` and `repo-dir` check
   `stopped`, `done` checks `done`).
3. Spec 4.5's ids from `w.ids` are written as `<title>` placeholders in `when` and `then`, minted by `minted()` after
   `wired` seeds the board (the guard wants a variant call in `then`).
4. Spec 3.5's "copied as a local function": `shape_refusal`, `unchained(n)`, `deep_card(n)` are local to
   `test_check.py`; `board_seeds.py` is not imported (it builds over `FakeBoardPort`).
5. The `invalid-profile` text is `must be 1 or more`, not `must be at least 1`.

## File structure

| File | Task | What changes |
|---|---|---|
| `tests/modules/runs/application/test_pause.py` | A | rewritten over `wired`; 8 ids kept |
| `tests/modules/runs/application/test_cancel.py` | A | rewritten over `wired`; 8 ids kept |
| `tests/modules/runs/application/test_settle.py` | A | rewritten over `wired` and `a_repository`; 31 ids kept |
| `docs/project/engine-test-map/test_cli.md` | A | Finding 40 (lines 144-145) reworded |
| `tests/modules/runs/application/test_reset.py` | B | rewritten over `wired` and real checkpoint rows; 9 ids kept, 4 dropped |
| `tests/modules/runs/application/test_check.py` | B | rewritten over `wired` and the real board; 9 ids kept, 1 dropped |
| `docs/project/engine-test-map/test_cli.md` | B | Finding 49 (lines 208-210) reworded; row at line 1023 drops `ZC::test_reset` |

No new file; no change to `wired.py`, `tests/fakes/`, `unlit/`.

---

### Task A: pause, cancel and settle run the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/test_pause.py`
- Modify (rewrite): `tests/modules/runs/application/test_cancel.py`
- Modify (rewrite): `tests/modules/runs/application/test_settle.py`
- Modify: `docs/project/engine-test-map/test_cli.md:144-145` (Finding 40)

**Interfaces:**
- Consumes (all existing): `wired(cards=(), plays=None, commands=(), now=NOW, probes=None, recorded=(), repository=None,
  directories=()) -> Wired`, `RunSeed(run: Run)`, `Wired.runs: RunsController`, `Wired.app.ports.runs.records`
  (`hold(run_id, claims) -> ContextManager[str]`, `hand_off(token)`, `controlled(work, *, token, stop)`),
  `Wired.fakes.clock.advance(seconds)`, `a_repository(branches=None, profile=SILENT_PROFILE) -> Path`,
  `git(repository, *args) -> str`, `SILENT_PROFILE` from `tests/modules/runs/application/wired.py`; `NOW`, `REPO`, `SANDBOX`, `HERE` from
  `tests/fakes/edges.py`; `a_milestone_run(run_id, milestone_id=None, status="escalated", workflow="milestone") -> Run`
  from `tests/modules/runs/builders.py`; `StopSignal` from `unlit/kernel/stop.py`.
- Produces: nothing other tasks use. Task B uses the same rig the same way (it repeats its own helpers).

- [ ] **Step 1: Record the ids of all five files**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py > /tmp/rc55-before.txt; tail -1 /tmp/rc55-before.txt`
Expected: `70 tests collected`.

- [ ] **Step 2: Check the tier**

Run: `for f in pause cancel settle; do uv run xarch where tests/modules/runs/application/test_$f.py | head -2; done`
Expected: each says `kind: test, integration tier`.

- [ ] **Step 3: Rewrite `test_pause.py`**

Replace the whole of `tests/modules/runs/application/test_pause.py` with:

```python
"""Use case: ask the process that holds a run to park it at its next phase boundary."""

import contextlib
from collections.abc import Iterator

import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested, PauseRun

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is stopped, not started, so there is nothing to pause; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    "run r1 is recorded started but no process holds its lease; it is not running, so `unlit resume r1` picks it up, or"
    " `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

REQUESTED = "pause requested for run r1; it parks at its next phase boundary, and `unlit resume r1` continues it"


def recorded(status: str) -> RunSeed:
    return RunSeed(a_milestone_run(RUN, status=status).model_copy(update={"repo_dir": REPO}))


@contextlib.contextmanager
def as_recorded(w: Wired) -> Iterator[None]:
    yield


@contextlib.contextmanager
def held(w: Wired) -> Iterator[None]:
    with w.app.ports.runs.records.hold(RUN, ()):
        yield


@contextlib.contextmanager
def held_after_a_cancel_3s_ago(w: Wired) -> Iterator[None]:
    with held(w):
        w.runs.cancel(CancelRun(RUN, REPO))
        w.fakes.clock.advance(3)
        yield


@contextlib.contextmanager
def held_with_its_window_closed(w: Wired) -> Iterator[None]:
    records = w.app.ports.runs.records
    with records.hold(RUN, ()) as token:
        records.controlled(lambda: None, token=token, stop=StopSignal())
        yield


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ([recorded("started")], held), PauseRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "pause", "effective": "pause", "requested_at": NOW.isoformat(),
            "already_requested": False, "message": REQUESTED,
        }),
        id="requested",
    ),
    pytest.param(
        ([recorded("started")], held_after_a_cancel_3s_ago), PauseRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "pause", "effective": "cancel", "requested_at": NOW.isoformat(),
            "already_requested": True, "message": "cancel was already requested for run r1 and covers a pause, so nothing was recorded",
        }),
        id="already-requested",
    ),
    pytest.param(([], as_recorded), PauseRun(RUN, REPO), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        ([recorded("stopped")], as_recorded), PauseRun(RUN, REPO), ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(([recorded("started")], as_recorded), PauseRun(RUN, REPO), ControlRefused("DeadRunError", DEAD), id="dead-run"),
    pytest.param(
        ([recorded("started")], held_with_its_window_closed), PauseRun(RUN, REPO), ControlRefused("NotAcceptingError", CLOSING),
        id="not-accepting",
    ),
    pytest.param(([], as_recorded), PauseRun(RUN, NOWHERE), ControlRefused("RepoDirError", REPO_DIR), id="repo-dir"),
])
def test_pause(given, when, then):
    runs, state = given
    w = wired(recorded=runs)
    with state(w):
        assert w.runs.pause(when) == then


def test_a_pause_asks_the_records_once_with_the_run_and_the_folder_as_given():
    w = wired(recorded=[recorded("started")])
    folder = REPO.relative_to(SANDBOX)

    with held(w), contextlib.chdir(SANDBOX):
        first = w.runs.pause(PauseRun(RUN, folder))
        w.fakes.clock.advance(2)
        second = w.runs.pause(PauseRun(RUN, folder))

    assert first == ControlRequested({
        "run_id": RUN, "command": "pause", "effective": "pause", "requested_at": NOW.isoformat(),
        "already_requested": False, "message": REQUESTED,
    })
    assert second == ControlRequested({
        "run_id": RUN, "command": "pause", "effective": "pause", "requested_at": NOW.isoformat(),
        "already_requested": True, "message": "pause was already requested for run r1; the effective request is pause",
    })
```

- [ ] **Step 4: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_pause.py`
Expected: `8 passed`. A failure here is a real text that moved since the plan was written: read the real text in the
assertion diff, put it in the constant as an f-string over `REPO`/`NOWHERE`/`os.getpid()`/`HERE`, and name it in the
commit body.

- [ ] **Step 5: Rewrite `test_cancel.py`**

Replace the whole of `tests/modules/runs/application/test_cancel.py` with:

```python
"""Use case: ask the process that holds a run to stop it at its next phase boundary and close it for good."""

import contextlib
import os
from collections.abc import Iterator

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

UNKNOWN = "run 'r1' is not in the projection (`unlit runs` lists the ones that are)"

NOT_RUNNING = (
    "run r1 is done, not started, so there is nothing to cancel; `unlit status r1` shows it, and `unlit resume r1`"
    " continues a stopped or escalated run"
)

DEAD = (
    f"run r1 is not running: its lease is held by pid {os.getpid()} on {HERE}, last heartbeat 31s ago; `unlit resume r1`"
    " picks it up, or `unlit reset r1` closes it"
)

CLOSING = "run r1 is finishing and no longer accepts pause or cancel; `unlit status r1` shows how it ends"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

REQUESTED = "cancel requested for run r1; it stops at its next phase boundary and cannot be resumed"


def recorded(status: str) -> RunSeed:
    return RunSeed(a_milestone_run(RUN, status=status).model_copy(update={"repo_dir": REPO}))


@contextlib.contextmanager
def as_recorded(w: Wired) -> Iterator[None]:
    yield


@contextlib.contextmanager
def held(w: Wired) -> Iterator[None]:
    with w.app.ports.runs.records.hold(RUN, ()):
        yield


@contextlib.contextmanager
def held_after_a_cancel_3s_ago(w: Wired) -> Iterator[None]:
    with held(w):
        w.runs.cancel(CancelRun(RUN, REPO))
        w.fakes.clock.advance(3)
        yield


@contextlib.contextmanager
def handed_off_and_silent_for_31s(w: Wired) -> Iterator[None]:
    records = w.app.ports.runs.records
    with records.hold(RUN, ()) as token:
        records.hand_off(token)
    w.fakes.clock.advance(31)
    yield


@contextlib.contextmanager
def held_with_its_window_closed(w: Wired) -> Iterator[None]:
    records = w.app.ports.runs.records
    with records.hold(RUN, ()) as token:
        records.controlled(lambda: None, token=token, stop=StopSignal())
        yield


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ([recorded("started")], held), CancelRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
            "already_requested": False, "message": REQUESTED,
        }),
        id="requested",
    ),
    pytest.param(
        ([recorded("started")], held_after_a_cancel_3s_ago), CancelRun(RUN, REPO),
        ControlRequested({
            "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
            "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
        }),
        id="already-requested",
    ),
    pytest.param(([], as_recorded), CancelRun(RUN, REPO), ControlRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(
        ([recorded("done")], as_recorded), CancelRun(RUN, REPO), ControlRefused("NotRunningError", NOT_RUNNING), id="not-running",
    ),
    pytest.param(
        ([recorded("started")], handed_off_and_silent_for_31s), CancelRun(RUN, REPO), ControlRefused("DeadRunError", DEAD),
        id="dead-run",
    ),
    pytest.param(
        ([recorded("started")], held_with_its_window_closed), CancelRun(RUN, REPO), ControlRefused("NotAcceptingError", CLOSING),
        id="not-accepting",
    ),
    pytest.param(([], as_recorded), CancelRun(RUN, NOWHERE), ControlRefused("RepoDirError", REPO_DIR), id="repo-dir"),
])
def test_cancel(given, when, then):
    runs, state = given
    w = wired(recorded=runs)
    with state(w):
        assert w.runs.cancel(when) == then


def test_a_cancel_asks_the_records_once_with_the_run_and_the_folder_as_given():
    w = wired(recorded=[recorded("started")])
    folder = REPO.relative_to(SANDBOX)

    with held(w), contextlib.chdir(SANDBOX):
        first = w.runs.cancel(CancelRun(RUN, folder))
        w.fakes.clock.advance(2)
        second = w.runs.cancel(CancelRun(RUN, folder))

    assert first == ControlRequested({
        "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": False, "message": REQUESTED,
    })
    assert second == ControlRequested({
        "run_id": RUN, "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": True, "message": "cancel was already requested for run r1; the effective request is cancel",
    })
```

- [ ] **Step 6: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_cancel.py`
Expected: `8 passed`.

- [ ] **Step 7: Rewrite `test_settle.py`**

Replace the whole of `tests/modules/runs/application/test_settle.py` with:

```python
"""Use case: check `run`'s flags and settle the settings a new run starts with."""

import json

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import SILENT_PROFILE, Wired, a_repository, git, wired
from unlit.modules.runs.contract import RecordedSettings, RunFlagRefused, RunSettled, SettleRefused, SettleRun

NOWHERE = SANDBOX / "nowhere"
REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
TIMEOUT = "'--harness-timeout'"
FROM_ENV = "--verify-from-env"
HOSTILE = ["pytest -k 'not slow'", 'echo "q"', "back\\slash", "a\nb", "café", ""]
TASK_TEXT = "explore, spec, validate_spec, plan, validate_plan, implement, review"
PROFILE = '[run]\nbase_branch = "trunk"\n[verify]\ncommands = ["profile suite"]\n[harness]\ntimeout = 900\n'
TRUNK = {"trunk": ["t"]}
FROM_PROFILE = RecordedSettings(base_branch="trunk", verify=("profile suite",), harness_timeout=900.0)
PROFILE_FILE = REPO / "unlit.toml"
FALLBACK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
UNAVAILABLE = (
    "isolation bwrap is unavailable: bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent"
    " --new-session true exited 1 — pass --isolation none to run without it"
)
UNREADABLE = f"{PROFILE_FILE} cannot be read: Expected ']' at the end of a table declaration (at line 1, column 5)"
MILESTONE = SettleRun(REPO, milestone="M3", branch_prefix="m3")
ORIGIN_HEAD_AT_TRUNK = ("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")


def wired_over(given: dict) -> Wired:
    """The program over a new `REPO` holding `given`'s `profile` (silent when absent) and `branches`, with each of its
    `git` argument lists run in it, and its probe runner answering `given`'s `probes` (`bwrap` passes when absent)."""
    a_repository(branches=given.get("branches"), profile=given.get("profile", SILENT_PROFILE))
    for args in given.get("git", ()):
        git(REPO, *args)
    return wired(probes=given.get("probes", {"bwrap": 0}))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, MILESTONE, RunSettled(REPO, RecordedSettings(), "main", "bwrap"), id="settled"),
    pytest.param({"profile": PROFILE, "branches": TRUNK}, MILESTONE, RunSettled(REPO, FROM_PROFILE, "trunk", "bwrap"),
                 id="settled-from-profile"),
    pytest.param(
        {"profile": PROFILE, "branches": TRUNK},
        SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RunSettled(REPO, RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                                          harness_timeout=600.0, max_limit_wait_hours=1.5), "main", "direct"),
        id="flags-over-profile",
    ),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["uv run pytest"]'),
                 RunSettled(REPO, RecordedSettings(verify=("uv run pytest",)), "main", "bwrap"), id="from-env-suite"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json=json.dumps(HOSTILE)),
                 RunSettled(REPO, RecordedSettings(verify=tuple(HOSTILE)), "main", "bwrap"), id="from-env-hostile"),
    pytest.param({"profile": PROFILE, "branches": TRUNK},
                 SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json="[]"),
                 RunSettled(REPO, FROM_PROFILE, "trunk", "bwrap"), id="from-env-empty-list"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True),
                 RunFlagRefused(FROM_ENV, "--verify-from-env needs UNLIT_VERIFY_JSON, and it is unset"), id="from-env-unset"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify_from_env=True, verify_json='["SECRET", 1]'),
                 RunFlagRefused(FROM_ENV, "UNLIT_VERIFY_JSON is not a JSON list of strings"), id="from-env-bad-value"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", verify=("x",), verify_from_env=True, verify_json="[]"),
                 RunFlagRefused(FROM_ENV, "--verify and --verify-from-env are exclusive"), id="from-env-with-verify"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("900", "implement=3600")),
                 RunSettled(REPO, RecordedSettings(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}), "main",
                            "bwrap"),
                 id="harness-timeouts"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3"), RunSettled(REPO, RecordedSettings(), "main", "bwrap"),
                 id="no-harness-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("59",)),
                 RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"), id="flag-refused-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="card-refuses-resolve"),
    pytest.param({}, SettleRun(REPO, story="Story 1", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunFlagRefused(TIMEOUT, f"'resolve=600': unknown phase 'resolve'; the agent phases are: {TASK_TEXT}"),
                 id="story-refuses-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", harness_timeouts=("resolve=600",)),
                 RunSettled(REPO, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="milestone-accepts-resolve"),
    pytest.param({}, SettleRun(REPO, board=True, harness_timeouts=("resolve=600",)),
                 RunSettled(REPO, RecordedSettings(harness_timeouts={"resolve": 600.0}), "main", "bwrap"),
                 id="board-accepts-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", harness_timeouts=("bogus=600",)),
                 RunFlagRefused(TIMEOUT, f"'bogus=600': unknown phase 'bogus'; the agent phases are: {TASK_TEXT}, resolve"),
                 id="milestone-lists-resolve"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", dry_run=True, harness_timeouts=("abc",)),
                 RunFlagRefused(TIMEOUT, "'abc': 'abc' is not a number of seconds"),
                 id="dry-run-refuses-a-malformed-timeout"),
    pytest.param({}, SettleRun(REPO, card="c1", milestone="M3", branch_prefix="m3", harness_timeouts=("abc",)),
                 RunFlagRefused("'--card' / '--milestone'", "give --card or --milestone, not both"), id="flag-refused-target"),
    pytest.param({}, SettleRun(NOWHERE, milestone="M3", branch_prefix="m3"), SettleRefused("RepoDirError", REPO_DIR),
                 id="repo-dir"),
    pytest.param({"profile": "[run]\nmax_concurrent = 0\n"}, MILESTONE,
                 SettleRefused("InvalidProfileError", f"{PROFILE_FILE} is not a valid profile: run.max_concurrent: must be 1 or more"),
                 id="invalid-profile"),
    pytest.param({"profile": "[run\n"}, MILESTONE, SettleRefused("UnreadableProfileError", UNREADABLE),
                 id="unreadable-profile"),
    pytest.param({"probes": {"bwrap": 1, "unshare": 1}}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(), "main", "direct", FALLBACK), id="isolation-auto-falls-back"),
    pytest.param({}, SettleRun(REPO, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 RunSettled(REPO, RecordedSettings(isolation="bwrap"), "main", "bwrap"), id="isolation-named"),
    pytest.param({"probes": {"bwrap": 1}}, SettleRun(REPO, milestone="M3", branch_prefix="m3", isolation="bwrap"),
                 SettleRefused("IsolationUnavailableError", UNAVAILABLE), id="isolation-unavailable"),
    pytest.param({"probes": {}}, SettleRun(REPO, milestone="M3", branch_prefix="m3", dry_run=True),
                 RunSettled(REPO, RecordedSettings(), "main"), id="dry-run-probes-nothing"),
    pytest.param({"branches": TRUNK}, SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="trunk"),
                 RunSettled(REPO, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-flag"),
    pytest.param({"profile": '[run]\nbase_branch = "trunk"\n', "branches": TRUNK}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(base_branch="trunk"), "trunk", "bwrap"), id="base-from-profile"),
    pytest.param({"branches": {"origin/trunk": ["t"]}, "git": [ORIGIN_HEAD_AT_TRUNK]}, MILESTONE,
                 RunSettled(REPO, RecordedSettings(), "trunk", "bwrap"), id="base-derived"),
    pytest.param({"branches": TRUNK}, SettleRun(REPO, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("BaseBranchError", f"--base-branch 'nope' is not a branch of {REPO}; existing branches: main, trunk"),
                 id="base-missing"),
    pytest.param({}, SettleRun(NOWHERE, milestone="M3", branch_prefix="m3", base_branch="nope"),
                 SettleRefused("RepoDirError", REPO_DIR), id="repo-dir-before-base"),
])
def test_settle(given, when, then):
    assert wired_over(given).runs.settle(when) == then
```

- [ ] **Step 8: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_settle.py`
Expected: `31 passed`.

- [ ] **Step 9: See each variant fail for the right reason (recipe step 4)**

Flip one row per variant, run, read, put back:

```bash
mkdir -p /tmp/rc55-flip-a && cp tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py /tmp/rc55-flip-a/
sed -i 's/ControlRefused("DeadRunError", DEAD), id="dead-run"/ControlRefused("NotAcceptingError", DEAD), id="dead-run"/' tests/modules/runs/application/test_pause.py
sed -i '0,/"already_requested": False, "message": REQUESTED,/s//"already_requested": True, "message": REQUESTED,/' tests/modules/runs/application/test_cancel.py
sed -i 's/pytest.param({}, MILESTONE, RunSettled(REPO, RecordedSettings(), "main", "bwrap"), id="settled")/pytest.param({}, MILESTONE, SettleRefused("x", "y"), id="settled")/' tests/modules/runs/application/test_settle.py
sed -i 's/RunFlagRefused(FROM_ENV, "--verify-from-env needs UNLIT_VERIFY_JSON, and it is unset")/RunSettled(REPO, RecordedSettings(), "main")/' tests/modules/runs/application/test_settle.py
timeout 300 uv run pytest -q tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py 2>&1 | grep -E "^FAILED|^E  +[-+] "
cp /tmp/rc55-flip-a/test_pause.py /tmp/rc55-flip-a/test_cancel.py /tmp/rc55-flip-a/test_settle.py tests/modules/runs/application/
```

Expected: four `FAILED` lines (`test_pause[dead-run]` showing `+ DeadRunError`, `test_cancel[requested]` showing the
real `already_requested` `False`, `test_settle[settled]` showing a real `RunSettled`, `test_settle[from-env-unset]`
showing the real `RunFlagRefused`). The last `cp` puts the new files back (do not use `git checkout`: it brings back
the old, unmigrated files); re-run Steps 4, 6 and 8: all pass.

- [ ] **Step 10: Reword Finding 40 of the test map**

In `docs/project/engine-test-map/test_cli.md`, replace the line

```
    `RunRecords.request_control`, whose fake answers scripted values (`QP::test_pause`, `QC::test_cancel`). The
```

with

```
    `RunRecords.request_control`, which `QP::test_pause` and `QC::test_cancel` drive over the real store. The
```

Nothing else of Finding 40 changes; its closing sentence (Closed by card `67fd98f3`, with the two tests it names) stays.

- [ ] **Step 11: Check (recipe step 8)**

```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py
uv run pytest --collect-only -q tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py > /tmp/rc55-after-a.txt
grep -E "test_(pause|cancel|settle)\.py" /tmp/rc55-before.txt | diff - <(grep -E "::" /tmp/rc55-after-a.txt)
timeout 600 uv run pytest -q tests/architecture
grep -rlw -e a_bare_rig -e a_settle_rig -e TASK_PHASES -e FakeRunRecords tests | head
```

Expected: 47 passed, none over 1 s (pause and cancel tests about 0.3 to 0.5 s each: note the file averages for the
commit body); the `diff` prints nothing (no id lost); `tests/architecture` passes; every grep name still has users, so
nothing is deleted.

- [ ] **Step 12: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py docs/project/engine-test-map/test_cli.md
git commit -F - <<'EOF'
tests(runs): pause, cancel and settle run the real code

Pause and cancel drive the real request_control over the sandbox store, with the run's lease held, handed
off and aged by the edge clock; settle reads a real unlit.toml, probes isolation through the probe runner
edge and resolves the base branch with real git.

Deviations from the spec (the code wins): xarch's scenario-coverage guard forbids an if in a table test's
body, so pause and cancel carry the recorded runs as a list in given and settle builds its repository in
wired_over(given); base-derived points origin/HEAD through a given "git" list, not an origin_head key.

Texts now the real code's: the repo-dir refusal names SANDBOX/nowhere; cancel dead-run names
pid os.getpid() on this-host, 31s ago; invalid-profile says "must be 1 or more"; unreadable-profile carries
tomllib's message; isolation-unavailable is the harness's text with the full bwrap probe; the phase list is
the real workflow's.

Time: each pause and cancel test costs about 0.3-0.5 s, spent creating and migrating the sandbox run store
on disk; test_pause.py and test_cancel.py average over 150 ms. Settle tests stay under 0.05 s.
EOF
```

Expected: the three gates pass; one commit.

### Task B: reset and check run the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/test_reset.py`
- Modify (rewrite): `tests/modules/runs/application/test_check.py`
- Modify: `docs/project/engine-test-map/test_cli.md:208-210` (Finding 49) and the row at line 1023

**Interfaces:**
- Consumes (all existing): as Task A, plus `CardSeed(title, parent=None, blocked_by=(), status=None)`,
  `Wired.ids: Mapping[str, str]` (title to minted card id), `Wired.repository: Path`, `Wired.run(run_id) -> Run | None`,
  `Wired.app.cli` (the typer app), `Wired.app.run_store` (`SqliteClient`; `connect()` yields the thread's
  `sqlite3.Connection`), `Wired.app.ports.runs.records.locate(repo_dir) -> Path`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Check the tier**

Run: `for f in reset check; do uv run xarch where tests/modules/runs/application/test_$f.py | head -2; done`
Expected: each says `kind: test, integration tier`.

- [ ] **Step 2: Rewrite `test_reset.py`**

Replace the whole of `tests/modules/runs/application/test_reset.py` with:

```python
"""Use case: close a run nobody is driving by recording it canceled under its own lease."""

import contextlib
import os
from collections.abc import Callable
from datetime import datetime, timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.contract import ResetRefused, ResetRun, RunReset

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

UNKNOWN = f"run 'r1' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"

LIVE_TEXT = (
    f"run r1 is still running in pid {os.getpid()} on {HERE} (heartbeat 5s ago); `unlit cancel r1` stops it, and"
    " `unlit reset` is for a run nobody is driving"
)

DONE_TEXT = "run r1 finished (done), so there is nothing to close; start new work with `unlit run`"

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)


def recorded(status: str) -> RunSeed:
    return RunSeed(a_milestone_run(RUN, status=status, workflow="task").model_copy(update={"repo_dir": REPO}))


def a_checkpoint_row(
    w: Wired, run_id: str, card_id: str, seq: int, reason: str, saved_at: datetime, workflow: str = "task",
) -> None:
    """One `checkpoints` row of `REPO`'s project in the sandbox run store, committed."""
    w.app.ports.runs.records.locate(REPO)
    with w.app.run_store.connect() as connection:
        project = connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(REPO),)).fetchone()["id"]
        connection.execute(
            "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (project, run_id, card_id, seq, workflow, "digest", reason, "{}", saved_at.isoformat()),
        )
        connection.commit()


def nothing_more(w: Wired) -> None:
    pass


def a_turn_here_and_a_newer_one_in_r0(w: Wired) -> None:
    a_checkpoint_row(w, RUN, "card-1", 1, "turn", NOW)
    a_checkpoint_row(w, "r0", "card-1", 2, "turn", NOW + timedelta(seconds=1))


def handed_off_and_silent_for(seconds: float) -> Callable[[Wired], None]:
    def handed_off(w: Wired) -> None:
        records = w.app.ports.runs.records
        with records.hold(RUN, ()) as token:
            records.hand_off(token)
        w.fakes.clock.advance(seconds)
    return handed_off


@pytest.mark.parametrize("given, when, then, stored", [
    pytest.param(
        ([recorded("stopped")], a_turn_here_and_a_newer_one_in_r0), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False,
            "cards": [{"card_id": "card-1", "workflow": "task", "open_in": "r0"}], "message": CANCELED_MESSAGE,
        }), "canceled",
        id="reset",
    ),
    pytest.param(
        ([recorded("stopped")], nothing_more), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
        }), "canceled",
        id="no-checkpoint",
    ),
    pytest.param(
        ([recorded("canceled")], nothing_more), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "canceled", "status": "canceled", "already_canceled": True, "cards": [],
            "message": "run r1 was already canceled; nothing was written",
        }), "canceled",
        id="already-canceled",
    ),
    pytest.param(
        ([recorded("stopped")], handed_off_and_silent_for(600)), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
            "took_over": {"pid": os.getpid(), "host": HERE, "heartbeat_at": NOW.isoformat()},
        }), "canceled",
        id="took-over",
    ),
    pytest.param(([], nothing_more), ResetRun(RUN, REPO), ResetRefused("UnknownRunError", UNKNOWN), None,
                 id="unknown-run"),
    pytest.param(
        ([recorded("stopped")], handed_off_and_silent_for(5)), ResetRun(RUN, REPO),
        ResetRefused("RunIsLiveError", LIVE_TEXT), "stopped", id="live",
    ),
    pytest.param(([recorded("done")], nothing_more), ResetRun(RUN, REPO), ResetRefused("NotResettableError", DONE_TEXT), "done",
                 id="done"),
    pytest.param(
        ([recorded("stopped")], nothing_more), ResetRun(RUN, NOWHERE), ResetRefused("RepoDirError", REPO_DIR), "stopped",
        id="repo-dir",
    ),
])
def test_reset(given, when, then, stored):
    runs, state = given
    w = wired(recorded=runs)
    state(w)

    assert w.runs.reset(when) == then
    assert getattr(w.run(RUN), "status", None) == stored


def test_a_reset_locates_the_folder_as_given():
    w = wired(recorded=[recorded("stopped")])

    with contextlib.chdir(SANDBOX):
        answer = w.runs.reset(ResetRun(RUN, REPO.relative_to(SANDBOX)))

    assert answer == RunReset({
        "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
        "message": CANCELED_MESSAGE,
    })
    assert w.run(RUN).status == "canceled"
```

- [ ] **Step 3: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_reset.py`
Expected: `9 passed`.

- [ ] **Step 4: Rewrite `test_check.py`**

Replace the whole of `tests/modules/runs/application/test_check.py` with:

```python
"""Use case: check that a board has the shape a run accepts, and plan nothing."""

import contextlib
import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import fields, replace

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, Wired, wired
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

MILESTONE_TITLE = "Milestone 3: orchestration"

NOWHERE = SANDBOX / "nowhere"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

MILESTONE = f"<{MILESTONE_TITLE}>"

NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"


def a_chained_milestone() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
    ]


def an_unchained_story() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1"),
    ]


def two_misshapen_milestones_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 2", parent=MILESTONE_TITLE),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
        CardSeed("Story 2 deep card", parent="Story 2 subtask 1"),
        CardSeed("Milestone 901", blocked_by=[MILESTONE_TITLE]),
        CardSeed("Story 1", parent="Milestone 901"),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1"),
    ]


def two_stories_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 2", parent=MILESTONE_TITLE, blocked_by=["Story 1"]),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
    ]


def two_milestones_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed("Milestone 902"),
        CardSeed("Story 2", parent="Milestone 902"),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
        CardSeed("Milestone 903", blocked_by=["Milestone 902"]),
        CardSeed("Story 3", parent="Milestone 903"),
        CardSeed("Story 3 subtask 1", parent="Story 3"),
    ]


def _cards(cards: list[dict]) -> Iterator[dict]:
    for card in cards:
        yield card
        yield from _cards(card["children"])


def blocked_into_a_cycle(w: Wired, title: str, blocker: str) -> None:
    """Make the card `title` blocked by the card `blocker` too, through `unlit export` and `unlit import --yes` of the
    whole board, since `unlit add` and `unlit update` refuse an edge that closes a cycle."""
    runner = CliRunner()
    snapshot = SANDBOX / "snapshot.json"
    with contextlib.chdir(w.repository):
        exported = runner.invoke(w.app.cli, ["export"], obj=w.app)
        assert exported.exit_code == 0, exported.output
        data = json.loads(exported.stdout)["data"]
        for card in _cards(data["projects"][0]["cards"]):
            if card["id"] == w.ids[title]:
                card["blocked_by"].append(w.ids[blocker])
        snapshot.write_text(json.dumps(data), encoding="utf-8")
        imported = runner.invoke(w.app.cli, ["import", "--yes", str(snapshot)], obj=w.app)
        assert imported.exit_code == 0, imported.output


def with_edges(w: Wired, edges: Sequence[tuple[str, str]]) -> None:
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)


def minted[T](value: T, ids: Mapping[str, str]) -> T:
    """`value` with every `<title>` in its texts, at any depth of its fields, dicts and lists, replaced by the id the
    board minted for `title`."""
    if isinstance(value, str):
        for title, card in ids.items():
            value = value.replace(f"<{title}>", card)
        return value
    if isinstance(value, dict):
        return {key: minted(each, ids) for key, each in value.items()}
    if isinstance(value, list):
        return [minted(each, ids) for each in value]
    if hasattr(value, "__dataclass_fields__"):
        return replace(value, **{field.name: minted(getattr(value, field.name), ids) for field in fields(value)})
    return value


def unchained(n: int) -> str:
    return (
        f'subtask "Story {n} subtask 2" (<Story {n} subtask 2>) of story "Story {n}" (<Story {n}>) '
        f'is not blocked by "Story {n} subtask 1" (<Story {n} subtask 1>), the subtask before it'
    )


def deep_card(n: int) -> str:
    return f'card "Story {n} deep card" (<Story {n} deep card>) sits under subtask "Story {n} subtask 1" (<Story {n} subtask 1>)'


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        (a_chained_milestone(), []), CheckShape(REPO, MILESTONE),
        ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}),
        id="checked",
    ),
    pytest.param(([], []), CheckShape(NOWHERE), CheckRefused("RepoDirError", REPO_DIR), id="records-refused"),
    pytest.param(([], []), CheckShape(REPO), CheckRefused("BoardError", NO_BOARD), id="board-failed"),
    pytest.param(
        (a_chained_milestone(), []), CheckShape(REPO, "nothing like it"),
        CheckRefused(
            "MilestoneNotFoundError",
            'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
        ),
        id="milestone-not-found",
    ),
    pytest.param(
        (two_stories_one_after_the_other(), [("Story 1", "Story 2")]), CheckShape(REPO, MILESTONE),
        CheckRefused(
            "CensusOrderError",
            "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: <Story 1>, <Story 2>",
        ),
        id="census-order",
    ),
    pytest.param(
        (two_milestones_one_after_the_other(), [("Milestone 902", "Milestone 903")]), CheckShape(REPO),
        CheckRefused("DependencyCycleError", "dag: dependency cycle among milestones #<Milestone 902>, #<Milestone 903>"),
        id="dependency-cycle",
    ),
    pytest.param(
        (an_unchained_story(), []), CheckShape(REPO, MILESTONE),
        CheckRefused("CardShapeError", shape_refusal(MILESTONE, MILESTONE_TITLE, unchained(1))),
        id="card-shape",
    ),
    pytest.param(
        (two_misshapen_milestones_one_after_the_other(), []), CheckShape(REPO),
        CheckRefused("CardShapeError", "\n".join([
            shape_refusal(MILESTONE, MILESTONE_TITLE, deep_card(2)),
            shape_refusal("<Milestone 901>", "Milestone 901", unchained(1)),
        ])),
        id="card-shape-several",
    ),
])
def test_check(given, when, then):
    cards, edges = given
    w = wired(cards=cards)
    with_edges(w, edges)

    assert w.runs.check(minted(when, w.ids)) == minted(then, w.ids)


def test_a_check_locates_the_folder_as_given():
    w = wired(cards=a_chained_milestone())

    with contextlib.chdir(SANDBOX):
        answer = w.runs.check(CheckShape(REPO.relative_to(SANDBOX), w.ids[MILESTONE_TITLE]))

    assert answer == ShapeChecked({
        "milestones": [{"milestone_id": w.ids[MILESTONE_TITLE], "title": MILESTONE_TITLE}],
    })
```

- [ ] **Step 5: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_check.py`
Expected: `9 passed`. If `census-order` or `dependency-cycle` fails at `imported.exit_code == 0` (import refusing the
cycle), or costs over 1 s, delete that row and name it `Dropped:` as the spec's 4.5 says
(`census-order: moved to tests/modules/runs/application/logic/test_order_siblings.py::test_cycle_raises_could_not_be_ordered`;
`dependency-cycle: moved to tests/modules/runs/application/logic/test_board_levels.py::test_a_two_milestone_cycle_stops_board_levels_naming_both`).
On 2026-12-10 both passed in about 0.17 s.

- [ ] **Step 6: See each variant fail for the right reason (recipe step 4)**

```bash
mkdir -p /tmp/rc55-flip-b && cp tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py /tmp/rc55-flip-b/
sed -i 's/ShapeChecked({"milestones": \[{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}\]}),/CheckRefused("x", "y"),/' tests/modules/runs/application/test_check.py
sed -i 's/CheckRefused("BoardError", NO_BOARD)/ShapeChecked({"milestones": []})/' tests/modules/runs/application/test_check.py
sed -i '0,/"cards": \[{"card_id": "card-1", "workflow": "task", "open_in": "r0"}\]/s//"cards": []/' tests/modules/runs/application/test_reset.py
sed -i 's/ResetRefused("RunIsLiveError", LIVE_TEXT), "stopped"/ResetRefused("RunIsLiveError", LIVE_TEXT), "canceled"/' tests/modules/runs/application/test_reset.py
timeout 300 uv run pytest -q tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py 2>&1 | grep -E "^FAILED"
cp /tmp/rc55-flip-b/test_reset.py /tmp/rc55-flip-b/test_check.py tests/modules/runs/application/
```

Expected: four `FAILED` lines: `test_reset[reset]` (the real payload names the card open in `r0`), `test_reset[live]`
(the store still says `stopped`), `test_check[checked]` (the real `ShapeChecked` with the minted id),
`test_check[board-failed]` (the real `BoardError`). The last `cp` puts the new files back (not `git checkout`, which
brings back the old ones); re-run Steps 3 and 5: all pass.

- [ ] **Step 7: Update the test map**

In `docs/project/engine-test-map/test_cli.md`, replace Finding 49

```
49. Every reset refusal is one variant, `ResetRefused(kind, message)`, as pause and cancel's `ControlRefused`; both live
    wordings are kind `RunIsLiveError`, the recorded `type` (`ZC::test_reset`). The fake's `held_runs` maps a run to
    `Run | None`, so a run that vanished under the hold can be scripted. None, by design.
```

with

```
49. Every reset refusal is one variant, `ResetRefused(kind, message)`, as pause and cancel's `ControlRefused`; both live
    wordings are kind `RunIsLiveError`, the recorded `type` (`ZC::test_reset` row `live`,
    `ZS::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry`). A run that vanishes under the hold is a
    race inside one call that no edge can time, so no test drives it over the real store. None, by design.
```

and replace the row

```
| `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check:15074` | reshaped | `ZS::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry`, `ZC::test_reset` | row `live-at-hold` |
```

with

```
| `test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check:15074` | reshaped | `ZS::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry` |  |
```

- [ ] **Step 8: Check (recipe step 8)**

```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py
uv run pytest --collect-only -q tests/modules/runs/application/test_pause.py tests/modules/runs/application/test_cancel.py tests/modules/runs/application/test_settle.py tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py > /tmp/rc55-after.txt
diff /tmp/rc55-before.txt /tmp/rc55-after.txt
timeout 600 uv run pytest -q tests/architecture
grep -rlw -e helpers -e a_bare_rig -e board_seeds -e FakeRunRecords -e FakeRunsBoard tests | head
```

Expected: `65 passed`, none over 1 s (reset tests about 0.3 to 0.5 s each); the `diff` shows exactly these five lines
gone (and the count line `70` to `65`):

```
< tests/modules/runs/application/test_reset.py::test_reset[live-at-hold]
< tests/modules/runs/application/test_reset.py::test_reset[done-under-hold]
< tests/modules/runs/application/test_reset.py::test_reset[store-busy-at-hold]
< tests/modules/runs/application/test_reset.py::test_reset[store-busy]
< tests/modules/runs/application/test_check.py::test_an_error_that_is_no_refusal_propagates
```

`tests/architecture` passes (map rows name real tests, every Finding ends with its closing); each grep name still has
users, so nothing is deleted.

- [ ] **Step 9: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/test_reset.py tests/modules/runs/application/test_check.py docs/project/engine-test-map/test_cli.md
git commit -F - <<'EOF'
tests(runs): reset and check run the real code

Reset closes runs recorded in the sandbox store, ages a handed-off lease with the edge clock, and reads
checkpoint rows written straight into the run store; each row also reads the status the store holds after.
Check runs over cards seeded through the real board CLI, with cycles closed through unlit export and
unlit import --yes, since add and update refuse a cycle.

Deviations from the spec (the code wins): xarch's scenario-coverage guard wants a variant call in then and
no if in the body, so reset's store read is a fourth column "stored" and check writes minted ids as
<title> placeholders that minted() fills after seeding; shape texts are local functions over the placeholders,
not board_seeds.py.

Texts now the real code's: the repo-dir refusal names SANDBOX/nowhere; unknown-run names REPO; live and
took-over name pid os.getpid() on this-host; board-failed is the board's "no registered project at or above
REPO; run `unlit init` there".

Time: each reset test costs about 0.3-0.5 s, spent creating and migrating the sandbox run store on disk;
test_reset.py averages over 150 ms. Check tests take 0.05-0.17 s.

Dropped: tests/modules/runs/application/test_reset.py::test_reset[live-at-hold]: moved to tests/modules/runs/application/services/test_reset_service.py::test_a_live_holder_that_slips_past_the_check_is_refused_on_entry
Dropped: tests/modules/runs/application/test_reset.py::test_reset[done-under-hold]: fake-only (the run turning done between two reads of one call; no edge times it)
Dropped: tests/modules/runs/application/test_reset.py::test_reset[store-busy-at-hold]: fake-only (the store's busy retry sleeps on the real clock; no edge reaches it)
Dropped: tests/modules/runs/application/test_reset.py::test_reset[store-busy]: fake-only (latest_open_checkpoint is a read; a held write lock does not block it)
Dropped: tests/modules/runs/application/test_check.py::test_an_error_that_is_no_refusal_propagates: fake-only (ABoardThatCrashes subclassed an own-code fake; no edge makes the real board's roots raise a non-BoardError)
EOF
```

Expected: the three gates pass; one commit.

## Report (after Task B)

State: 70 ids before, 65 after, the five `Dropped:` lines; the deviations named in both commit bodies; the time
(pause, cancel and reset tests 0.3 to 0.5 s each, from creating the run store on disk; those three files average over
150 ms; no test over 1 s); no fake, helper or `LEGACY_RUNS` entry deleted, since each still has users.

## Self-review

- **Spec coverage:** 4.1 and 4.2 → Task A Steps 3 and 5 (all seven rows and the standalone test each); 4.3 → Task A
  Step 7 (31 rows); 4.4 → Task B Step 2 (8 rows kept, 4 dropped, the standalone test) and Step 7 (Findings 49, row
  1023); Finding 40 → Task A Step 10; 4.5 → Task B Step 4 (8 rows, the standalone test, one dropped); section 5's flip
  check → Task A Step 9, Task B Step 6; section 6's two tasks → Tasks A and B; section 9's verification → Task A Step
  11, Task B Step 8.
- **Placeholders:** none; every file is given whole, every map edit with its exact old and new text.
- **Names:** `recorded`, `held`, `as_recorded`, `held_after_a_cancel_3s_ago`, `held_with_its_window_closed`,
  `handed_off_and_silent_for_31s` (cancel), `handed_off_and_silent_for(seconds)` (reset), `a_checkpoint_row`,
  `wired_over`, `minted`, `with_edges`, `blocked_into_a_cycle` are each defined in the file that uses them.
- **Review Focus:** every line names rows that exist in the files above.
<!-- task-pipeline: validated -->
