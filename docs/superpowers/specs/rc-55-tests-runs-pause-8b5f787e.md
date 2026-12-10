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
