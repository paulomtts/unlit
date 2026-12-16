# RC.56a tests(runs): hand_off_service, story_run_service run the real code: design

Card `be430210` (milestone M09 Real-code tests, story SG Runs onto real code). Plan: Story G, Task 56 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`), the first card of its split (RC.56b takes
`services/test_milestone_resume_service.py` and `test_resume.py`); "The migration recipe"; "Global Constraints";
"Review Focus". Parent spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`),
called **RCT** below. Neither file is in this checkout's tree: read them with `git show f649c345:<path>`. RC.52
(`docs/superpowers/specs/rc-52-tests-runs-wired-ce65f6b2.md`) wrote the rig this card uses; RC.55
(`docs/superpowers/specs/rc-55-tests-runs-pause-8b5f787e.md`, commit `aa8f3670`) is the previous batch and settled
the "store busy" wording this card copies.

## 1. Goal

Move these two files of `tests/modules/runs/application/services/` off the own-code fakes and onto the real code, as
`bootstrap/` wires it, through `tests/modules/runs/application/wired.py`:

| Abbrev in the test map | File | Ids now | Fakes it reaches now |
|---|---|---|---|
| HO | `test_hand_off_service.py` | 11 (8 standalone, 3 rows of `test_the_child_reports_a_reported_error_under_the_lease_and_returns`) | `FakeRunRecords` (journal, `holder_refusal`, `adopt_refusal`), `FakeRunDetacher` (journal, `refusals`, `bodies`, `reports`) |
| YR | `test_story_run_service.py` | 14 (6 standalone, 2 rows of `..._nothing_to_run_...`, 6 rows of `test_the_supervisor_is_built_once_...`) | `story_rig.a_rig`/`a_bare_rig` (`FakeRunsBoard`, `FakeRunRecords`, `FakeWorkflowSteps`, `FakeSubtaskDriver`, `FakeOutboxRecords`, `FakeRunDetacher`), `board_seeds.seed_story`, `rig.journal`, `rig.built` |

25 ids in all (`uv run pytest --collect-only -q <files>`). After the card no test in these files builds a `Fake*` of
`unlit`'s own code, a rig of `services/story_rig.py`, or a seed of `services/board_seeds.py`. Each id stays, or is
named under `Dropped:` in the commit body. Both files stay in the **integration** tier (`uv run xarch where` says so):
they drive the runs services built by `Wired`'s builders over `App.ports.runs`, with real `git`, real disk and real
SQLite in the sandbox, and fake only edges.

## 2. Inherited constraints

- RCT 3: tests run real code and fake only the edges.
- RCT 4.1: the only fakes are the ten edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`; `ScriptedAgent` plays the `claude` child process behind `FakeProcessLauncher`. No new `Fake*`
  class; no subclass of an own-code fake. A test-local callable handed in as `HandOffService`'s `engine` argument is a
  value the service is given, not a fake of a port, and stays.
- RCT 5.2: services are built from `App.ports.runs`; RCT 5.3: `SANDBOX`, `DATA`, `REPO`, `NOW`, `HERE` of
  `tests/fakes/edges.py`; `wired(**given)` writes starting state through the real CLI, controllers and `App.ports`;
  RCT 5.5: real `git` in a repository made by `a_repository`.
- RCT 7: a test keeps its path, function name and row ids; an id that goes is named `<id>: fake-only (<reason>)` or
  `<id>: moved to <test id>`; an assertion on an own-code fake becomes one on the result, a real read, or an edge fake.
- RCT 8: a test over 1 s, or a file whose tests average over 150 ms, is reported with where the time goes.
- Plan "The migration recipe", all nine steps; Story G's rules on assertions (journal → store, board, repository or
  edge reads).
- Plan Global Constraints: no `#` comments; contract-only docstrings; `uv run xarch where` before a new file;
  `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and
  `guards.dead-code.known` untouched; no wall-clock reads and no deadline loop (`tests/architecture/test_no_wall_clock.py`);
  no private details; the three gates green on the card alone.
- `xarch where` for both files: integration tier; may import the runs module's `application/services/`,
  `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`, `bootstrap/`, `tests/fakes/`, and test
  code from `tests/modules/runs/` only. So `tests/modules/runstore/wait.py:wait_until` is **not** importable here (it
  matters for the cancel row, 4.2.6).

## 3. Where the code and the plan disagree (the code wins)

The commit message and the report name each of these.

1. **`Wired` has no `runs()` and no `timeline(kept)`.** Its reads are `statuses()`, `posts()` (title → list of comment
   bodies, not tuples) and `run(run_id)` (`wired.py:160-177`). This card reads those, plus
   `w.app.ports.runs.records` for leases.
2. **`Wired` has no `story_runs()` builder.** This card adds one (recipe step 3):
   `def story_runs(self) -> StoryRunService`, answering `StoryRunService(self.preflights(), self.engine())`, as
   `bootstrap/app.py:741` builds it, with a one-line contract docstring. `test_wired.py::
   test_every_service_builder_builds_over_the_apps_ports` gains the entry `"story_runs": w.story_runs()` in its
   `built` dict, and its expected-type dict gains `"story_runs": StoryRunService`, so the new builder is held to the
   same check as its siblings.
3. **There is no `StopSignal.trigger` play.** `ScriptedAgent` plays only `Passes`, `Answers`, `Garbles`, `Ends`, and the
   live control polls every real `CONTROL_POLL_SECONDS = 1.0` s (`runstore/adapters/live_control.py:15`). The cancel
   row therefore sends its cancel at the one point where it is applied without waiting: after the engine's recorded
   stage took the lease (the lease row is `accepting = 1` from the take, `runstore/adapters/db_leases.py:145-159`) and
   before the engine's run starts `LiveControl.watch`, whose first tick applies pending requests at once
   (`live_control.py:225-236`). See 4.2.6.
4. **A busy store does not ride on `FakeSleeper`.** `BusyRetry` sleeps on the real clock (`bootstrap/app.py:447`). No
   case of this card needs a busy store; the one case whose only real trigger is a busy or broken store is dropped
   (4.1.3), with RC.55's wording.
5. **Ids, tokens and texts are the real code's.** Card ids come from `w.ids[title]`; the lease token is the one
   `records.hold(...)` yields; run ids are `mint_run_id(w.ids[story], NOW)` (`runs/application/logic/run_id.py`); log
   and report paths are the `RunFiles` the real detacher opens under `DATA`. Each expected error text is the real
   one, read once and written into the expectation (built from `REPO`, `DATA`, `RUN_ID` where it names them).
6. **No fake or helper is deleted.** `FakeRunRecords`, `FakeRunDetacher`, `story_rig.py`, `board_seeds.py` and
   `helpers.py` keep other users (`grep -rlw` before committing; delete only what has none). `LEGACY_RUNS` in
   `tests/architecture/test_fakes_are_edges.py` is unchanged.

## 4. Observable behaviour, file by file

Common imports: `from tests.modules.runs.application.wired import CardSeed, RunSeed, Wired, a_repository, git, wired`
and `from tests.fakes.edges import DATA, NOW, REPO` as needed.

### 4.1 `test_hand_off_service.py` (HO)

Path: `Wired.hand_offs()` → `HandOffService(ports.records, ports.detacher)`; `records` is
`bootstrap/runstore_run_records.py` (`hold`, `hand_off`, `adopt`, `set_holder`, `release_handed_off`, `live_lease`);
`detacher` is `bootstrap/harness_run_detacher.py`, whose `detach` goes through harness `DetachService.detach` (opens
the log on real disk, then the edge `FakeDetacher.spawn`) and whose `write_report` writes the real report file. A
refused detach or report write arrives as `DetachRefusedError(kind=<OSError type name>, <message>)`
(`harness/application/controller.py:63,122-140`).

The `Rig` class goes. Its replacement is a few module-level functions over `Wired`:

- `RUN_ID` stays `"20260930T080030Z-0000000b"`; `PAYLOAD = {"run_id": RUN_ID, "status": "done"}`.
- `a_handed_off(claims=("card:c1",)) -> tuple[Wired, str, RunFiles]`: `w = wired(recorded=[RunSeed(...)])` with
  `RUN_ID` recorded `started` for `REPO` if `hold` needs a recorded run (RC.55 did:
  `a_milestone_run(RUN_ID, status="started").model_copy(update={"repo_dir": REPO})`; the code wins), then
  `records.locate(REPO)`, `with records.hold(RUN_ID, claims) as token: records.hand_off(token)`, and
  `files = w.app.ports.runs.detacher.open_run_log(RUN_ID)`; answers `(w, token, files)`.
- `an_engine(answer=PAYLOAD) -> tuple[Callable[[], dict], list[str]]`: a callable that appends `"engine"` to the
  returned list, then raises `answer` when it is an exception, else answers it.
- `released(w) -> bool`: a fresh `records.hold(RUN_ID, ("card:c1",))` enters and exits without a refusal (both the
  lease and the claim are free); a `RecordsRefusedError` answers `False`.
- `a_handed_off` sets `w.fakes.detacher.pid = os.getpid()` before answering. `live_lease` judges a lease of this host
  live through `FakeProcesses.alive(pid)` (`runstore/application/services/repo_read_service.py:38`), and the
  `FakeProcesses` that `wired` builds knows only this process's pid (any other raises `KeyError`) and takes no new
  pids after construction; `FakeDetacher.pid` is a public attribute. So the detached child's pid is this process's
  pid, and 4.1.1 reads it as `w.fakes.detacher.pid`.

| Test (id kept) | Given (real state) | When | Then |
|---|---|---|---|
| 4.1.1 `test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go` | `a_handed_off()` | `w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)` | payload items `[("run_id", RUN_ID), ("pid", <detacher pid>), ("log", str(files.log)), ("detached", True)]` in that order; `w.fakes.detacher.spawns` is one entry whose log is `files.log`; `w.fakes.detacher.signals == ["go"]`; the lease's holder read back (`records.live_lease(RUN_ID)`) names the detacher's pid; the engine list is empty (the body has not run). The "hold closed first" part is the given: the hold exited before the call. |
| 4.1.2 `test_a_refused_detach_releases_the_handed_off_lease_and_raises` | `a_handed_off()`; `w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")` | `hand_off(...)` | raises `DetachRefusedError` equal to `DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")` (the real text); `signals == []`; `released(w)`; the engine list is empty |
| 4.1.3 `test_a_failed_holder_update_aborts_the_child_and_releases` | — | — | **Dropped** (section 5) |
| 4.1.4 `test_the_detached_body_is_the_child_of_this_run` | 4.1.1's given and call | `w.fakes.detacher.spawns[0][0]()` (the body, run in this process) | the engine list is `["engine"]`; `files.report.read_text()` is `ok_report(PAYLOAD)` exactly as the harness writes it (the report text plus its newline, `harness/application/logic/detach_files.py`; the code wins); `released(w)` |
| 4.1.5 `test_the_child_adopts_runs_the_engine_reports_then_releases` | `a_handed_off()` | `w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)` | answers `None`; engine list `["engine"]`; report file as in 4.1.4; `released(w)` |
| 4.1.6 `test_the_child_reports_a_reported_error_under_the_lease_and_returns[a-value-error, a-claim, a-refused-store]` | `a_handed_off()`; the engine raises the row's error (same three values as today) | `child(...)` | answers `None`; engine list `["engine"]`; the report file holds `error_report(error)` as the harness writes it; `released(w)` |
| 4.1.7 `test_a_crashing_child_writes_no_report_and_still_releases` | `a_handed_off()`; engine raises `RuntimeError("engine bug")` | `child(...)` | raises that very error; engine list `["engine"]`; `files.report` does not exist; `released(w)` |
| 4.1.8 `test_a_refused_adopt_runs_no_engine_and_writes_no_report` | `a_handed_off()`, then the handed-off lease released through `records.release_handed_off(RUN_ID, token)` (a token that no longer holds the lease) | `child(...)` with that token | raises `RecordsRefusedError` whose kind is `"LeaseLostError"` with the real text (not `RuntimeError`: the code wins); engine list `[]`; `files.report` does not exist |
| 4.1.9 `test_a_refused_report_write_propagates_and_still_releases` | `a_handed_off()`; `files.report.mkdir(parents=True)` (a folder where the report file goes) | `child(...)` | raises `DetachRefusedError` with kind `"IsADirectoryError"` and the real text; engine list `["engine"]`; `released(w)` |

If the real `adopt` of 4.1.8 refuses with another kind or class, the expectation takes the real one, provided it is
the adopt's refusal (the engine did not run); the commit names it.

### 4.2 `test_story_run_service.py` (YR)

Path: `Wired.story_runs()` (3.2) → `StoryRunService.run` → `StoryPreflightService.preflight`, then
`MilestoneEngineService.recorded` and `.run`, lanes walking subtasks through the real workflow with `ScriptedAgent`.

Common given:

- `PREFIX = "m3"`. Cards seeded with `CardSeed`: `"M"`; `"Story 1"` (parent `"M"`) with `"Story 1 subtask 1"` and
  `"Story 1 subtask 2"` (parent `"Story 1"`, the second blocked by the first); `"Story 2"` (parent `"M"`) with
  `"Story 2 subtask 1"`. A row that changes a status passes `status=` on the seed; "B blocked by A" is
  `blocked_by=["Story 1"]` on `"Story 2"`.
- `a_repository(profile=VERIFIED_PROFILE)`; every run passes `commands=["true"]` unless the row says otherwise.
- After `wired(...)`, each subtask's worktree `worktree_for(REPO, subtask_branch(PREFIX, SubtaskPlan(id, title,
  "todo")))` is added to `w.fakes.commands.directories` (the ids are minted by then; the code wins if the field is
  named otherwise).
- `run_story(w, title="Story 1", **overrides)`: `asyncio.run(w.story_runs().run(w.ids[title], root=REPO,
  base_branch="main", branch_prefix=PREFIX, commands=["true"], **overrides))`.
- `run_id = mint_run_id(w.ids[title], NOW)`; branch names from `subtask_branch(PREFIX, ...)` over minted ids.
- A walk to `done` is the default play. A row that needs the run to end early uses `plays={"explore": [Garbles("not
  json")]}`, which escalates the first subtask at its first phase (as `test_subtask_drive_service.py` does).

| Test (id kept) | Given | Then |
|---|---|---|
| 4.2.1 `test_a_preflight_refusal_propagates_with_nothing_held_or_driven` | Story 1 (todo) and Story 2 blocked by Story 1 | `run_story(w, "Story 2")` raises `StoryBlockedError`; `w.agent.launches == []`; `w.run(mint_run_id(w.ids["Story 2"], NOW)) is None`; every list of `w.posts()` is empty; `records.live_lease(<that run id>) is None` |
| 4.2.2 `test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before` | Story 1 (2 subtasks) and Story 2 (1) | the stored run (`w.run(run_id)`) has exactly one story, Story 1, with subtasks `[A1, A2]` in that order and base branches `["main", A1_BRANCH]`; every `w.agent.launches` cwd is under A1's or A2's worktree, A1's launches before A2's, none under Story 2's subtask's |
| 4.2.3 `test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate` | as 4.2.2 | report items in order `done True, run_id, levels [{"level": 0, "stories": [A]}], completed [A1, A2], tips [{"story": A, "tip": A2_BRANCH}], warnings []` (no `integrated` key); the stored run: status `done`, workflow the milestone workflow, `milestone_id == w.ids["M"]`, `config.story_id == A`, `config.max_concurrent_stories == 1`; `w.statuses()` for Story 1 and its two subtasks as the real board shows them after a clean run (read once; expected `done` for the subtasks); `records.live_lease(run_id) is None` (the lease released); no branch `integration_branch(PREFIX)` exists in `REPO` (`git(REPO, "branch", "--list", ...)` is empty) |
| 4.2.4 `test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done[finished]` | Story 1 `todo` with its two subtasks `done`; branch `A2_BRANCH` created with `git(REPO, "branch", A2_BRANCH)` if the real tip needs it | `report["done"] is True`, `levels []`, `completed []`, `tips [{"story": A, "tip": A2_BRANCH}]`; `w.agent.launches == []`; stored run status `done`, `config.story_id == A` |
| 4.2.4 `[out-of-play]` | Story 1 `canceled`, subtasks `todo` | as above with `tips []` |
| 4.2.5 `test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip` | Story 1 `done` with two `done` subtasks; Story 2 blocked by Story 1 with one todo subtask; `git(REPO, "branch", A2_BRANCH)` | `run_story(w, "Story 2")`: the stored run's only subtask is B1 with base branch `A2_BRANCH`; report `levels [{"level": 0, "stories": [B]}]`, `tips [{"story": B, "tip": B1_BRANCH}]`, `completed [B1]` |
| 4.2.6 `test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask` | as 4.2.2 | see below |
| 4.2.7 `test_the_supervisor_is_built_once_from_the_recorded_started_run_row[defaults, launcher-and-warning, harness-timeouts, max-limit-wait, checker, task-edits]` | as 4.2.2, plays `GARBLED` (early escalation); the row's overrides; `launcher-and-warning` also needs `bwrap` to be a launcher `FakeProcessLauncher` accepts (it is: `LauncherForm.of("bwrap")`) | the stored run's `config` equals the row's `RunConfig` with the suite the run was given (`verify=["true"]` and whatever else the real recorded stage sets, read once and written out in the row); `milestone_id`, `branch_prefix`, `base_branch`, `started_at == NOW` as `started_run` had them. `rig.built` and the journal names go: "built once from the row" is now "the row the store holds is the one every lane reads" (the stored config is what `supervisors(run, ...)` receives) |
| 4.2.8 `test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list` | as 4.2.7 (GARBLED); `commands=["pytest", "ruff check"], allow_no_verification=True` | stored `config.verify == ["pytest", "ruff check"]` and the opt-out recorded as the real config records it; the first explore brief (`w.agent.launches[0].brief`) names both commands in its `## verification` section (what reached the lane). If the real preflight resolves the programs through `FakeCommandRunner.resolves`, the row adds what it needs through `commands=`/`directories=` of `wired`; the code wins |

**4.2.6, the cancel.** `StoryRunService.run` is the preflight, then `engine.recorded(pre)`, then `engine.run(...)`
inside it (`story_run_service.py`). The test runs those same three calls itself, with the same arguments `run` passes
(`w.preflights().preflight(...)`, `engine = w.engine()`, `with engine.recorded(pre) as recorded:`), sends
`w.runs.cancel(CancelRun(run_id, REPO))` inside the `with` before `await engine.run(pre, recorded, commands=...,
allow_no_verification=...)`, and asserts:

- the answer of the cancel is `ControlRequested` (the lease accepts);
- the report: `canceled True`, `run_id`, `stopped` a one-element list naming Story 1, A1 and the `before_phase` the
  real walk parks at (read once; the first phase of the task workflow is expected), `completed []`, `pending []` (or
  what the real report lists for A2, read once), `warnings []`;
- the stored run's status `canceled`; A2 never launched (`w.agent.launches` has no cwd under A2's worktree);
- `w.posts()["Story 1 subtask 1"]` ends with `compose_canceled(run_id=run_id, card_id=A1, before_phase=<that phase>,
  branch=A1_BRANCH, relaunch=f"unlit run --story {A} --branch-prefix {PREFIX} --base-branch main")`, and the run-end
  comment `compose_run_end(...)` (as `story_rig.run_end` builds it, `story_id=A`, total 2) sits on the card the real
  engine posts it to, built with the lease token the run took (from the deterministic `FakeIdSource` sequence or the
  store; the code wins).

This drives the story service's own stages rather than `StoryRunService.run`; the commit names it. If the request is
refused (`NotAcceptingError`), or the pre-applied stop never parks a subtask (the report's `stopped` is empty), the
row has no deterministic real path from this tier: it is dropped as `fake-only (the live control polls on a real 1 s
asyncio sleep; no edge reaches it and wait_until is not importable from the runs tests)`, and the map row
`test_orchestrate.md:747` is updated to name only `RU::test_resumable_run` with the verdict it then deserves.

## 5. What goes

- `tests/modules/runs/application/services/test_hand_off_service.py::test_a_failed_holder_update_aborts_the_child_and_releases`:
  `fake-only (set_holder fails only on a busy or broken store; the store's busy retry sleeps on the real clock and a
  broken store fails release_handed_off the same way; no edge reaches it)`.
- Possibly 4.2.6, only under the condition its section names.

No other id may go. A row whose real outcome differs from the old one keeps its id with the real outcome, named in
the commit body.

## 6. Test map

Rows that name these files (`docs/project/engine-test-map/`), each kept in step in this card:

- `test_cli.md:1049` names the dropped HO test: its verdict becomes `left`, the `unlit` cell `—`, the note the
  `fake-only` reason above. If `README.md`'s count table counts `test_cli.md`'s rows by verdict, its `Mapped` and
  `Left` figures for that file move by one each.
- Notes that describe the fakes are reworded to the real reads, the test names unchanged: `test_orchestrate.md:739`
  ("through the fakes"), `:740` ("rows never written"), `:743` ("the journal's last `release`" → the lease is free
  after the run), `:746` ("`FakeWorkflowSteps.refs`" → a local branch made with real `git`), `:747` (the cancel's
  route, 4.2.6), `:938` ("the supervisor built once" → the stored `started` row's config). `test_cli.md:1004-1007`,
  `:1047`, `test_detach.md:16`, `test_orchestrate.md:144,171,685,689,766,939,995-997` name tests that stay; edit them
  only if their note names a fake.
- `uv run pytest -q tests/architecture` must pass (map rows name real tests; findings end with what closes them).

## 7. Tests this card leaves

| Test | Tier | Why that tier |
|---|---|---|
| the 10 kept HO ids (4.1) | integration | each drives `HandOffService` as `bootstrap/` wires it over real store, real disk and the `FakeDetacher` edge |
| the 13 or 14 kept YR ids (4.2) | integration | each drives a story run over the real board, store, workflow and `git`, with `ScriptedAgent` and `FakeCommandRunner` as the only stand-ins |
| `test_wired.py::test_every_service_builder_builds_over_the_apps_ports` (gains `story_runs`) | integration | it is the rig's own check that every builder builds over `App.ports` |

No new test file; no unit test is added (no logic moves).

## 8. Time

A real walk of one subtask costs about 1.6 s (`test_wired_card.py`). 4.2.2 and 4.2.3 walk two subtasks (about 3 s
each), 4.2.5 one (about 1.6 s); 4.2.7 and 4.2.8 escalate at the first phase. The report and the commit body give each
test over 1 s with where its time goes (the walk's phases, `git worktree` and commits), and say whether
`test_story_run_service.py` averages over 150 ms. HO tests are store and disk only; any over 1 s is found and named.

## 9. Out of scope

- RC.56b's files: `services/test_milestone_resume_service.py`, `test_resume.py`; every other batch of Story G.
- Deleting `FakeRunRecords`, `FakeRunDetacher`, `story_rig.py`, `board_seeds.py`, `helpers.py`, or any port test;
  editing `LEGACY_RUNS` (Task 76).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_detacher.py`: no knob is needed by this
  design. If the implementer finds one is, it is its own small commit with its test, and the report says why.
- Any change to `unlit/` except an obvious bug a real-code test finds (fixed with a test, written up in
  `docs/project/engine-deviations.md` when it deviates from `am`).
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, the guards.

## 10. Plan hand-off

The planner writes the plan in the writing-plans format: Task 1 adds `Wired.story_runs()` and its `test_wired.py`
entry; Task 2 migrates `test_hand_off_service.py` (4.1); Task 3 migrates `test_story_run_service.py` (4.2) with 4.2.6
last; Task 4 updates the test map (6), runs recipe steps 7 to 9, and commits once as
`tests(runs): hand_off_service and story_run_service run the real code` with the body: deviations from this spec
(the code wins), texts now the real code's, Time, and the `Dropped:` lines, and the `Plan-Hash` trailer. Each
migration task carries recipe step 4: one row per result shape is first seen failing with its expected outcome
flipped, then put back.

## 11. Review focus for this card

1. 4.1.8 and 4.1.9 reach their path: the adopt is refused by the store, not by a missing run; the report write fails
   on the folder, after the engine ran.
2. 4.2.1's refusal is the real `StoryBlockedError` for Story 2, and nothing was recorded for either story.
3. 4.2.6 parks A1 by the cancel, not by an escalation or a missing worktree: the stored status is `canceled` and the
   `canceled` comment is on A1.
4. 4.2.7 rows differ from each other in the stored config: a row that passes with its override removed does not
   reach its path.
5. No state leaks between tests: each test builds its own `a_repository()` and `wired(...)`; nothing is module-level
   except constants.


---

# RC.56a hand_off_service and story_run_service run the real code: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_hand_off_service.py` and `test_story_run_service.py` of
`tests/modules/runs/application/services/` off the own-code fakes and onto the real runs services as `bootstrap/`
wires them, through `tests/modules/runs/application/wired.py`.

**Architecture:** Each test builds `wired(...)` (the real app over the edge fakes, real `git`, real SQLite and the
real board in the sandbox), writes its starting state through the real store, the real board CLI or the repository,
drives one service built by a `Wired` builder, and asserts the answer plus real reads (the store, the board, the
report file on disk, `git`) and edge reads (`FakeDetacher`, `ScriptedAgent`). `Wired` gains a `story_runs()` builder
and a `uuids=` keyword (see "What the probes established"). No `unlit/` code changes; no fake or helper is deleted.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch` (`no-duplicates`, `dead-code`, `fakes-are-edges`
guards), SQLite, real `git`.

**Spec:** `docs/superpowers/specs/rc-56a-tests-runs-hand-be430210.md` (prepended above). The batch recipe is "The
migration recipe" of `docs/superpowers/plans/2026-12-09-real-code-tests.md` at commit `f649c345`
(`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`).

## Global Constraints

- Each task leaves all three gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and
  `guards.dead-code.known` are not edited. `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is unchanged.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_detacher.py` are not edited.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `<id>: fake-only (<reason>)` or `<id>: moved to <test id>`.
- The only fakes are the ten edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`. No new `Fake*` class, no subclass of an own-code fake. The local `an_engine` callable handed to
  `HandOffService` as `engine` is a value, not a fake of a port.
- No wall-clock reads and no deadline loop (`tests/architecture/test_no_wall_clock.py`); time is `NOW` of
  `tests/fakes/edges.py`.
- Both files stay in the **integration** tier and may import only what `uv run xarch where <file>` allows: the runs
  module's `application/services/`, `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`,
  `bootstrap/`, `tests/fakes/`, and test code from `tests/modules/runs/` only.
- A test over 1 s, or a file whose tests average over 150 ms, is reported with where the time goes.
- Every commit ends with the trailer `Plan-Hash: <hash>`, the value the docs commit of this plan carries:
  `git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/rc-56a-tests-runs-hand-be430210.md`.
- Never use `pkill`/`killall`; stop a stuck run with `timeout 600 uv run pytest ...`.

## Review Focus

1. **A refused adopt that is really a missing run or a lease that is still held** (spec 11.1): 4.1.8 releases the
   handed-off lease through `release_handed_off` first and expects exactly
   `RecordsRefusedError("LeaseLostError", LOST)` with the engine not run and no report file. A test that skipped the
   release would adopt fine and run the engine. Owned by Task 2 (step "see it fail" flips this row's kind).
2. **A report write that fails before the engine runs** (spec 11.1): 4.1.9 puts a folder where the report goes and
   expects `ran == ["engine"]` and `IsADirectoryError` whose message ends in `-> '<report>'` (the atomic replace, after
   the engine). Owned by Task 2.
3. **A blocked-story refusal that records something anyway** (spec 11.2): 4.2.1 checks no agent launch, no stored run,
   no live lease and no comment on any card. Owned by Task 3.
4. **A cancel that parks the subtask for another reason** (spec 11.3): 4.2.6 checks the cancel answer is
   `ControlRequested` (accepted), the stored status `canceled`, the `canceled` comment on A1 naming `worktree`, and no
   agent launch at all. Owned by Task 3 (its "see it fail" step flips the stored status).
5. **A 4.2.7 row that passes without its override** (spec 11.4): each row's expected `RunConfig` holds only its own
   override on top of the defaults (`max_concurrent_stories=1`, `story_id`, `verify=["true"]`), so dropping an
   override fails its row. Owned by Task 3 (its "see it fail" step removes the `checker` row's override).

State leaks (spec 11.5) are closed by construction: every test calls `a_story_board`/`a_handed_off`, which build their
own `wired(...)` (and `a_repository(...)`), and the modules hold only constants.

## What the probes established (read before Task 1)

These were run against the real code in this worktree on 2026-12-10, before the plan was written; the code below is
the code that passed (HO 10 passed, YR 14 passed, `test_wired.py` 16 passed, `ruff check` clean,
`xarch check --strict` "no violations", `uv run pytest -q tests/architecture` 147 passed).

- **Every card shares one short id under the default id source.** `FakeIdSource()` answers `UUID(int=1)`,
  `UUID(int=2)`, ..., so every card id starts `00000000` and `short_id` is `00000000` for all of them. The `plan_check`
  phase finds a card's plan by short id (`PlanCheckService.find_validated_plan` → `pick_plan(names, short)`), so A2,
  cut from A1's branch, finds A1's plan, skips `spec` and `plan`, and escalates at `docs_commit` ("cannot find the
  spec_path document"). A two-subtask walk therefore needs card ids whose short ids differ. `wired` gains
  `uuids: Sequence[UUID] = ()` (passed as `ids=FakeIdSource(*uuids)` to `fake_edges`, which already accepts `ids`),
  and `wired.py` gains `SPREAD_UUIDS`, a thousand `UUID(int=(n << 96) | n)`; with them the cards are
  `00000002-...-000000000002` (M) to `00000007-...` (Story 2 subtask 1), and both subtasks walk to `done`. A walk uses
  well under a thousand ids.
- **The story preflight needs a located repository.** `StoryPreflightService.preflight` calls `records.live_claim`,
  which refuses `RepoDirError: no repository was located before the run's records were used` unless
  `records.locate(REPO)` ran first (the CLI's settle does it). `a_story_board` calls it. The blocked refusal (4.2.1) is
  raised before the store is touched.
- **Hand-off needs no recorded run.** `records.hold(RUN_ID, ("card:c1",))` works on an empty store once located; no
  `RunSeed` is needed (the spec's "if `hold` needs a recorded run": it does not).
- **A held lease refuses with `LeaseHeldError`, not `RecordsRefusedError`.** A fresh `hold` while the handed-off
  lease is live raises `LeaseHeldError("the lease of run ... is held by pid <os.getpid()> on this-host")`; a held
  claim would raise `ClaimHeldError`. `released(w)` catches those two.
- **The detacher's pid is this process's pid.** `FakeProcesses` knows only `os.getpid()`, so `a_handed_off` sets
  `w.fakes.detacher.pid = os.getpid()`. The hold's own pid is the same number, so 4.1.1 proves the lease was pointed
  at the child and kept by `live_lease(RUN_ID).pid` plus `released(w) is False` (a refused detach releases it).
- **Real texts.** A refused detach is `DetachRefusedError` with kind `BlockingIOError`, message `[Errno 11] Resource
  temporarily unavailable` (`DetachRefusedError` has no `__eq__`, so kind and message are compared). A refused adopt is
  `RecordsRefusedError` kind `LeaseLostError`, message
  `this process lost the lease of run '20260930T080030Z-0000000b': no process holds it now` (not `RuntimeError`). A
  report path that is a folder gives `DetachRefusedError` kind `IsADirectoryError`, message
  `[Errno 21] Is a directory: '<run folder>/.report-<random>.tmp' -> '<report>'`: the temp name is random, so the test
  checks the prefix and the suffix. The report file holds `ok_report(...)`/`error_report(...)` plus `"\n"`.
- **The cancel is deterministic.** Sent inside `engine.recorded(pre)` before `engine.run`, `w.runs.cancel(CancelRun(
  run_id, REPO))` answers `ControlRequested` with `requested_at == NOW.isoformat()`; the live control applies it on its
  first tick, the first lane parks A1 **before `worktree`** (the task workflow's first phase), no agent is launched,
  A2 is never reached, the report's `pending` is `[]`, the store says `canceled`, A1 gets the `canceled` comment and
  the milestone card `M` gets the run-end comment under the token `recorded.token`. So 4.2.6 is kept, not dropped.
- **Clean story run board state.** After 4.2.3's run the board shows `M: in_progress`, Story 1 and both subtasks
  `done`, Story 2 and its subtask `todo`; `live_lease(run_id)` is `None`; `git branch --list m3-integrate` is empty.
- **`launcher="bwrap"`** escalates the first explore with `KeyError: 'bwrap'` (the edge launcher knows no `bwrap`
  form here); the row still ends `escalated` with the given config stored, which is all it asserts.
- **4.2.4 `finished` needs no branch:** the tip `m3/task-story-1-subtask-2-<short>` is reported without it existing.
  4.2.5 creates `A2`'s branch anyway (a done story's branch exists in a real repository).
- **4.2.8** needs no `FakeCommandRunner.resolves` entry: the run escalates at `explore` before any verify command
  runs; the first explore brief holds `## verification\n[\n  "pytest",\n  "ruff check"\n]`.
- **Time** (this machine, under load): HO tests 0.26-0.40 s each (creating and migrating the sandbox run store); YR:
  4.2.2 and 4.2.3 about 1.5-2.6 s (two full walks: 14 phases each, `git worktree add`, two commits each), 4.2.5 about
  1.0-1.8 s (one walk), the 4.2.7 rows and 4.2.8 about 0.6-1.1 s (preflight, worktree, two explore attempts), 4.2.6
  about 0.5-0.9 s, 4.2.4 about 0.45-0.8 s, 4.2.1 about 0.2 s. Both files average over 150 ms.
- **Nothing becomes unused:** `FakeRunDetacher` (4 files), `FakeRunRecords` (21), `story_rig` (14), `board_seeds`
  (17), `a_bare_rig` (8), `a_rig` (10), `started_run` (4), `run_end` (6) keep users; `xarch`'s `dead-code` guard stays
  clean.

## Where the code and the spec disagree (the code wins; name each in the final commit body)

1. `wired` gains `uuids=` and `SPREAD_UUIDS` (spec 9 forbids knobs in `tests/fakes/`, not in `wired.py`): the default
   id source gives every card the short id `00000000`, and `plan_check` then hands A1's plan to A2.
2. `released(w)` catches `LeaseHeldError` and `ClaimHeldError`, not `RecordsRefusedError` (spec 4.1).
3. `a_handed_off` records no run: `hold` needs none.
4. 4.1.2 compares the refusal's kind and message, since `DetachRefusedError` has no `__eq__`.
5. 4.1.9's message names a random temp file, so its prefix and suffix are asserted, not the whole text.
6. 4.2.6 parks A1 before `worktree` (the task workflow's first phase), with no agent launched and `pending` `[]`.
7. 4.2.7's `config` column is the row's own fields; the expected `RunConfig` adds `max_concurrent_stories=1`,
   `story_id=w.ids["Story 1"]` and `verify=["true"]` (ids are minted at run time, so the row cannot hold them).
8. 4.2.4's `tips` column is `tipped`, `(story title, subtask title)` pairs turned into ids and branches after seeding.
9. The test map's `test_orchestrate.md:742` (`test_a_story_run_with_the_real_integrate_leaves_no_integration_branch`)
   moves from `left` to `reshaped`: 4.2.3 now proves with real `git` that no `m3-integrate` branch exists. The README
   row for `test_orchestrate.md` moves from 371/5 to 372/4.

## File structure

| File | Task | What changes |
|---|---|---|
| `tests/modules/runs/application/wired.py` | 1 | `SPREAD_UUIDS`, `wired(uuids=...)`, `Wired.story_runs()` |
| `tests/modules/runs/application/test_wired.py` | 1 | `story_runs` in the builder check; one new test for `uuids` |
| `tests/modules/runs/application/services/test_hand_off_service.py` | 2 | rewritten over `wired`; 10 ids kept, 1 dropped |
| `docs/project/engine-test-map/test_cli.md` | 2 | row at line 1049 becomes `left` |
| `docs/project/engine-test-map/README.md` | 2, 4 | `test_cli.md` counts (Task 2); `test_orchestrate.md` counts (Task 4) |
| `tests/modules/runs/application/services/test_story_run_service.py` | 3 | rewritten over `wired`; 14 ids kept |
| `docs/project/engine-test-map/test_orchestrate.md` | 4 | notes of rows 739, 740, 743, 746, 747, 938 reworded; row 742 `reshaped` |

No change to `unlit/`, `tests/fakes/`, `story_rig.py`, `board_seeds.py`, `helpers.py`.

---

### Task 1: `Wired.story_runs()` and `wired(uuids=...)`

**Files:**
- Modify: `tests/modules/runs/application/wired.py` (imports at lines 1-52, constants at 53-60, `Wired.engine` at
  ~216-224, `wired` at ~261-293)
- Test: `tests/modules/runs/application/test_wired.py` (imports at lines 1-35, `test_every_service_builder_builds_over_the_apps_ports` at 183-225)

**Interfaces:**
- Consumes: `StoryRunService(preflight: StoryPreflightService, engine: MilestoneEngineService)` from
  `unlit/modules/runs/application/services/story_run_service.py`; `FakeIdSource(*ids: UUID)` from
  `tests/fakes/fake_id_source.py`; `fake_edges(..., ids=...)` from `tests/fakes/edges.py`; `short_id(card_id) -> str`
  from `unlit/kernel/logic/short_id.py`.
- Produces: `SPREAD_UUIDS: tuple[UUID, ...]`; `wired(..., uuids: Sequence[UUID] = ()) -> Wired`;
  `Wired.story_runs(self) -> StoryRunService`. Task 3 uses all three.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/test_wired.py`:

Add `SPREAD_UUIDS,` to the `from tests.modules.runs.application.wired import (...)` block, after `SILENT_PROFILE,`:

```python
from tests.modules.runs.application.wired import (
    SILENT_PROFILE,
    SPREAD_UUIDS,
    CardSeed,
    RunSeed,
    a_repository,
    git,
    wired,
)
```

After `from tests.modules.runs.builders import a_run, a_story_run, a_subtask_run` add:

```python
from unlit.kernel.logic.short_id import short_id
```

After `from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService` add:

```python
from unlit.modules.runs.application.services.story_run_service import StoryRunService
```

In `test_every_service_builder_builds_over_the_apps_ports`, after the line `"milestone_runs": w.milestone_runs(),` add:

```python
        "story_runs": w.story_runs(),
```

and after the line `"milestone_runs": MilestoneRunService,` add:

```python
        "story_runs": StoryRunService,
```

At the end of the file add:

```python


def test_given_uuids_every_seeded_card_has_its_own_short_id():
    w = wired(cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")], uuids=SPREAD_UUIDS)

    assert sorted(short_id(card) for card in w.ids.values()) == ["00000002", "00000003", "00000004"]
```

(The first id goes to the board's project, so the three cards are the 2nd to 4th of `SPREAD_UUIDS`.)

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: collection error `ImportError: cannot import name 'SPREAD_UUIDS'`.

- [ ] **Step 3: Implement in `wired.py`**

In `tests/modules/runs/application/wired.py`:

After `from typing import Any` add:

```python
from uuid import UUID
```

After `from tests.fakes.fake_command_runner import FakeCommandRunner` add:

```python
from tests.fakes.fake_id_source import FakeIdSource
```

After `from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService` add:

```python
from unlit.modules.runs.application.services.story_run_service import StoryRunService
```

After the `VERIFIED_PROFILE` constant and its docstring add:

```python
SPREAD_UUIDS: tuple[UUID, ...] = tuple(UUID(int=(n << 96) | n) for n in range(1, 1001))
"""A thousand ids whose first eight hex digits differ from one another, the `n`th `UUID(int=(n << 96) | n)`: handed to
`wired(uuids=...)`, every card it mints has its own short id."""
```

In class `Wired`, directly before `def milestone_runs(self) -> MilestoneRunService:` add:

```python
    def story_runs(self) -> StoryRunService:
        """A story run over `preflights()` and `engine()`, as `bootstrap/` builds it."""
        return StoryRunService(self.preflights(), self.engine())

```

In `def wired(`, after the parameter `directories: Iterable[str] = (),` add the parameter:

```python
    uuids: Sequence[UUID] = (),
```

Replace the docstring's second paragraph with:

```python
    The agent plays `plays`; the command runner answers `commands`, then passes `["true"]`, and holds `directories`;
    the probe runner answers `probes`; the clock reads `now`; the id source answers `uuids` in order, then raises
    `StopIteration`, or counts from `UUID(int=1)` when none are given. A seed naming no earlier seed, or a title used
    twice, raises `ValueError` before its CLI call; a CLI call that fails raises `AssertionError` with its output; a
    store refusal propagates.
```

and in the `fake_edges(...)` call, after `probes=FakeProbeRunner(dict(probes or {})),` add:

```python
        ids=FakeIdSource(*uuids),
```

(`FakeIdSource()` with no ids counts from `UUID(int=1)`, the default it had, so every other caller is unchanged.)

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py`
Expected: `16 passed`.

- [ ] **Step 5: See the new test fail with its outcome flipped, then put it back**

Temporarily change `uuids=SPREAD_UUIDS` to nothing (delete `, uuids=SPREAD_UUIDS`) in
`test_given_uuids_every_seeded_card_has_its_own_short_id`.
Run: `timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py -k short_id`
Expected: FAIL, `['00000000', '00000000', '00000000'] == ['00000002', '00000003', '00000004']`. Put it back and
re-run: PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 1500 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`xarch` prints `OK: no violations`).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/wired.py tests/modules/runs/application/test_wired.py
git commit -m "$(cat <<'EOF'
tests(runs): Wired builds story runs and takes the ids it mints

Wired.story_runs() builds StoryRunService over preflights() and engine(), as bootstrap/ does, and
test_every_service_builder_builds_over_the_apps_ports holds it to the same check as its siblings.

wired(uuids=...) hands the id source its ids; SPREAD_UUIDS gives every card its own short id. The default
id source starts every card id with 00000000, and plan_check finds a card's plan by short id, so a second
subtask stacked on the first took the first one's plan and escalated at docs_commit.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the value from Global Constraints>
EOF
)"
```

---

### Task 2: `test_hand_off_service.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_hand_off_service.py`
- Modify: `docs/project/engine-test-map/test_cli.md:1049`
- Modify: `docs/project/engine-test-map/README.md:1407` (the `test_cli.md` row of the milestone-5 table) and
  `:1416-1418` (the paragraph under it)

**Interfaces:**
- Consumes: `wired() -> Wired`; `Wired.hand_offs() -> HandOffService`; `Wired.app.ports.runs.records`
  (`locate(repo_dir)`, `hold(run_id, claims) -> ContextManager[str]`, `hand_off(token)`,
  `release_handed_off(run_id, token)`, `live_lease(run_id) -> LeaseHolder | None`);
  `Wired.app.ports.runs.detacher.open_run_log(run_id) -> RunFiles`; `Wired.fakes.detacher` (`pid`, `refusal`,
  `spawns: list[tuple[Callable[[], None], Path]]`, `signals: list[str]`); `HandOffService.hand_off(*, run_id, token,
  files, engine) -> dict`, `HandOffService.child(*, run_id, token, report, engine) -> None`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_hand_off_service.py tests/modules/runs/application/services/test_story_run_service.py > /tmp/rc56a-before.txt; tail -1 /tmp/rc56a-before.txt`
Expected: `25 tests collected`.

- [ ] **Step 2: Check the tier**

Run: `uv run xarch where tests/modules/runs/application/services/test_hand_off_service.py | head -3`
Expected: `kind: test, integration tier`.

- [ ] **Step 3: Rewrite the file**

Replace the whole of `tests/modules/runs/application/services/test_hand_off_service.py` with:

```python
import os
from collections.abc import Callable
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.wired import Wired, wired
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    ClaimHeldError,
    DetachRefusedError,
    LeaseHeldError,
    RecordsRefusedError,
)

RUN_ID = "20260930T080030Z-0000000b"
CLAIMS = ("card:c1",)
PAYLOAD = {"run_id": RUN_ID, "status": "done"}
CLAIM = ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW)
LOST = f"this process lost the lease of run '{RUN_ID}': no process holds it now"


def a_handed_off() -> tuple[Wired, str, RunFiles]:
    w = wired()
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, CLAIMS) as token:
        records.hand_off(token)
    w.fakes.detacher.pid = os.getpid()
    return w, token, w.app.ports.runs.detacher.open_run_log(RUN_ID)


def an_engine(answer: dict[str, Any] | BaseException = PAYLOAD) -> tuple[Callable[[], dict[str, Any]], list[str]]:
    ran: list[str] = []

    def run() -> dict[str, Any]:
        ran.append("engine")
        if isinstance(answer, BaseException):
            raise answer
        return answer

    return run, ran


def released(w: Wired) -> bool:
    try:
        with w.app.ports.runs.records.hold(RUN_ID, CLAIMS):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go():
    w, token, files = a_handed_off()
    engine, ran = an_engine()

    payload = w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    holder = w.app.ports.runs.records.live_lease(RUN_ID)
    assert (
        list(payload.items()), [log for _, log in w.fakes.detacher.spawns], w.fakes.detacher.signals,
        holder.pid if holder else None, ran, released(w),
    ) == (
        [("run_id", RUN_ID), ("pid", w.fakes.detacher.pid), ("log", str(files.log)), ("detached", True)],
        [files.log], ["go"], w.fakes.detacher.pid, [], False,
    )


def test_a_refused_detach_releases_the_handed_off_lease_and_raises():
    w, token, files = a_handed_off()
    w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")
    engine, ran = an_engine()

    with pytest.raises(DetachRefusedError) as caught:
        w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    assert ((caught.value.kind, caught.value.message), w.fakes.detacher.signals, ran, released(w)) == (
        ("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [], [], True,
    )


def test_the_detached_body_is_the_child_of_this_run():
    w, token, files = a_handed_off()
    engine, ran = an_engine()
    w.hand_offs().hand_off(run_id=RUN_ID, token=token, files=files, engine=engine)

    w.fakes.detacher.spawns[0][0]()

    assert (ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        ["engine"], ok_report(PAYLOAD) + "\n", True,
    )


def test_the_child_adopts_runs_the_engine_reports_then_releases():
    w, token, files = a_handed_off()
    engine, ran = an_engine()

    answer = w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (answer, ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        None, ["engine"], ok_report(PAYLOAD) + "\n", True,
    )


@pytest.mark.parametrize("error", [
    pytest.param(ValueError("max_concurrent must be at least 1, got 0"), id="a-value-error"),
    pytest.param(ClaimedError(CLAIM, NOW), id="a-claim"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store is busy"), id="a-refused-store"),
])
def test_the_child_reports_a_reported_error_under_the_lease_and_returns(error):
    w, token, files = a_handed_off()
    engine, ran = an_engine(error)

    answer = w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (answer, ran, files.report.read_text(encoding="utf-8"), released(w)) == (
        None, ["engine"], error_report(error) + "\n", True,
    )


def test_a_crashing_child_writes_no_report_and_still_releases():
    w, token, files = a_handed_off()
    bug = RuntimeError("engine bug")
    engine, ran = an_engine(bug)

    with pytest.raises(RuntimeError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (caught.value, ran, files.report.exists(), released(w)) == (bug, ["engine"], False, True)


def test_a_refused_adopt_runs_no_engine_and_writes_no_report():
    w, token, files = a_handed_off()
    w.app.ports.runs.records.release_handed_off(RUN_ID, token)
    engine, ran = an_engine()

    with pytest.raises(RecordsRefusedError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert ((caught.value.kind, caught.value.message), ran, files.report.exists()) == (
        ("LeaseLostError", LOST), [], False,
    )


def test_a_refused_report_write_propagates_and_still_releases():
    w, token, files = a_handed_off()
    files.report.mkdir(parents=True)
    engine, ran = an_engine()

    with pytest.raises(DetachRefusedError) as caught:
        w.hand_offs().child(run_id=RUN_ID, token=token, report=files.report, engine=engine)

    assert (
        caught.value.kind, caught.value.message.startswith("[Errno 21] Is a directory: "),
        caught.value.message.endswith(f" -> '{files.report}'"), ran, released(w),
    ) == ("IsADirectoryError", True, True, ["engine"], True)
```

`test_a_failed_holder_update_aborts_the_child_and_releases` is gone (spec section 5).

- [ ] **Step 4: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_hand_off_service.py --durations=0`
Expected: `10 passed`; each test about 0.3 s.

- [ ] **Step 5: See one row per result shape fail with its outcome flipped, then put each back** (recipe step 4)

One at a time, change the expectation, run the one test, see it FAIL, put it back:

1. 4.1.1 (a payload): in `test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`
   change the last expected value `False` to `True`. Expected: FAIL (the handed-off lease is still held).
2. 4.1.2 (a raised refusal): change `"BlockingIOError"` in the expected tuple to `"OSError"`. Expected: FAIL.
3. 4.1.5 (a report file): change `ok_report(PAYLOAD) + "\n"` to `ok_report(PAYLOAD)`. Expected: FAIL (the file ends
   in a newline).
4. 4.1.8 (a refused adopt): change `"LeaseLostError"` to `"LeaseHeldError"`. Expected: FAIL.
5. 4.1.9 (a refused write): change the expected `["engine"]` to `[]`. Expected: FAIL (the engine ran before the
   write).

Run each with: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_hand_off_service.py -k <test name>`.
After putting all five back: `10 passed`.

- [ ] **Step 6: Mark the dropped test `left` in the map**

In `docs/project/engine-test-map/test_cli.md` replace the line

```
| `test_a_failed_lease_pid_update_aborts_the_child_and_releases:15788` | reshaped | `HO::test_a_failed_holder_update_aborts_the_child_and_releases` | |
```

with

```
| `test_a_failed_lease_pid_update_aborts_the_child_and_releases:15788` | left | — | `set_holder` fails only on a busy or broken store; the store's busy retry sleeps on the real clock and a broken store fails `release_handed_off` the same way, so no edge reaches it |
```

In `docs/project/engine-test-map/README.md`, in the milestone-5 table row that starts
`| [test_cli.md](test_cli.md) | \`tests/test_cli.py\`, its milestone-5 rows |`, change the ending `| 415 | 395 | 20 | 111 |`
to `| 415 | 394 | 21 | 111 |`. In the paragraph below that table replace

```
417 `left` rows it ended with. Over milestones 2 and 5 together the file's 648 `am` tests are 626 mapped (231 by
milestone 2's cards, 395 by milestone 5's) and 22 `left` (the 20 above and 2 of milestone 2's own), with 111 `## Added`
```

with

```
417 `left` rows it ended with. Over milestones 2 and 5 together the file's 648 `am` tests are 625 mapped (231 by
milestone 2's cards, 394 by milestone 5's) and 23 `left` (the 21 above and 2 of milestone 2's own), with 111 `## Added`
```

- [ ] **Step 7: Check nothing became unused**

Run: `for n in FakeRunDetacher FakeRunRecords; do echo "$n $(grep -rlw $n tests --include=*.py | wc -l)"; done`
Expected: both above 0 (4 and 21 when this plan was written). Delete nothing.

- [ ] **Step 8: Run the gates**

Run: `timeout 1500 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; `tests/architecture/test_map_rows_name_real_tests.py` passes (the dropped test is no longer named).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_hand_off_service.py docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/README.md
git commit -m "$(cat <<'EOF'
tests(runs): hand_off_service runs the real code

The hand-off and the child run over the sandbox store and the harness detacher as bootstrap/ wires them:
the lease is held and handed off for real, the report is a file on disk, and FakeDetacher is the only
stand-in. Each test reads the lease back by taking it again.

Texts now the real code's: a refused adopt is RecordsRefusedError LeaseLostError, not RuntimeError; a report
path that is a folder is DetachRefusedError IsADirectoryError, written after the engine ran.

Time: each test costs about 0.3 s, spent creating and migrating the sandbox run store; the file averages
over 150 ms.

Dropped: tests/modules/runs/application/services/test_hand_off_service.py::test_a_failed_holder_update_aborts_the_child_and_releases: fake-only (set_holder fails only on a busy or broken store; the store's busy retry sleeps on the real clock and a broken store fails release_handed_off the same way; no edge reaches it)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the value from Global Constraints>
EOF
)"
```

---

### Task 3: `test_story_run_service.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_story_run_service.py`

**Interfaces:**
- Consumes (Task 1): `SPREAD_UUIDS`, `wired(..., uuids=...)`, `Wired.story_runs() -> StoryRunService`; and existing:
  `VERIFIED_PROFILE`, `CardSeed(title, parent=None, blocked_by=(), status=None)`, `a_repository(profile=...)`,
  `git(repository, *args) -> str`, `Wired.preflights()`, `Wired.engine()`, `Wired.runs.cancel(CancelRun) ->
  ControlRequested | ControlRefused`, `Wired.run(run_id) -> Run | None`, `Wired.posts() -> dict[str, list[str]]`,
  `Wired.statuses() -> dict[str, str]`, `Wired.agent.launches: list[AgentLaunch]` (`phase`, `role`, `cwd`, `brief`),
  `Wired.fakes.commands.directories: set[str]`; `MilestoneEngineService.recorded(pre)` (a context manager yielding
  `RecordedMilestoneRun` with `token`) and `async MilestoneEngineService.run(pre, recorded, *, commands,
  allow_no_verification=False) -> dict`; `StoryPreflightService.preflight(story, *, root, base_branch, branch_prefix,
  commands, ...)` → a preflight with `run_id`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Check the tier**

Run: `uv run xarch where tests/modules/runs/application/services/test_story_run_service.py | head -3`
Expected: `kind: test, integration tier`.

- [ ] **Step 2: Rewrite the file**

Replace the whole of `tests/modules/runs/application/services/test_story_run_service.py` with:

```python
import asyncio
from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    VERIFIED_PROFILE,
    CardSeed,
    Wired,
    a_repository,
    git,
    wired,
)
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import CancelRun, ControlRequested
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

PREFIX = "m3"
A, A1, A2 = "Story 1", "Story 1 subtask 1", "Story 1 subtask 2"
B, B1 = "Story 2", "Story 2 subtask 1"
GARBLED: Mapping[str, Sequence[Play]] = {"explore": [Garbles("not json")]}
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}


def story_cards(
    story: str | None = None, subtasks: str | None = None, b_blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    return [
        CardSeed("M"),
        CardSeed(A, parent="M", status=story),
        CardSeed(A1, parent=A, status=subtasks),
        CardSeed(A2, parent=A, blocked_by=[A1], status=subtasks),
        CardSeed(B, parent="M", blocked_by=b_blocked_by),
        CardSeed(B1, parent=B),
    ]


def a_story_board(cards: Sequence[CardSeed], plays: Mapping[str, Sequence[Play]] | None = None) -> Wired:
    a_repository(profile=VERIFIED_PROFILE)
    w = wired(cards=cards, plays=plays, uuids=SPREAD_UUIDS)
    w.fakes.commands.directories.update(str(worktree_for(REPO, branch(w, title))) for title in (A1, A2, B1))
    w.app.ports.runs.records.locate(REPO)
    return w


def branch(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def run_id(w: Wired, title: str = A) -> str:
    return mint_run_id(w.ids[title], NOW)


def stored(w: Wired, title: str = A) -> Run:
    run = w.run(run_id(w, title))
    assert run is not None
    return run


def run_story(w: Wired, title: str = A, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"commands": ["true"], **overrides}
    return asyncio.run(w.story_runs().run(w.ids[title], root=REPO, base_branch="main", branch_prefix=PREFIX, **given))


def test_a_preflight_refusal_propagates_with_nothing_held_or_driven():
    w = a_story_board(story_cards(b_blocked_by=[A]))

    with pytest.raises(StoryBlockedError):
        run_story(w, B)

    assert (
        w.agent.launches, w.run(run_id(w, B)), w.app.ports.runs.records.live_lease(run_id(w, B)),
        sorted({len(bodies) for bodies in w.posts().values()}),
    ) == ([], None, None, [0])


def test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before():
    w = a_story_board(story_cards())

    run_story(w)

    run = stored(w)
    worktrees = [worktree_for(REPO, branch(w, title)) for title in (A1, A2)]
    assert (
        [story.card_id for story in run.stories],
        [row.card_id for row in run.stories[0].subtasks],
        [row.base_branch for row in run.stories[0].subtasks],
        list(dict.fromkeys(launch.cwd for launch in w.agent.launches)),
    ) == ([w.ids[A]], [w.ids[A1], w.ids[A2]], ["main", branch(w, A1)], worktrees)


def test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate():
    w = a_story_board(story_cards())

    report = run_story(w)

    run = stored(w)
    assert list(report.items()) == [
        ("done", True),
        ("run_id", run_id(w)),
        ("levels", [{"level": 0, "stories": [w.ids[A]]}]),
        ("completed", [w.ids[A1], w.ids[A2]]),
        ("tips", [{"story": w.ids[A], "tip": branch(w, A2)}]),
        ("warnings", []),
    ]
    assert (
        run.status, run.workflow, run.milestone_id, run.config.story_id, run.config.max_concurrent_stories,
        w.statuses(), w.app.ports.runs.records.live_lease(run_id(w)),
        git(REPO, "branch", "--list", integration_branch(PREFIX)),
    ) == (
        "done", MILESTONE_WORKFLOW, w.ids["M"], w.ids[A], 1,
        {"M": "in_progress", A: "done", A1: "done", A2: "done", B: "todo", B1: "todo"}, None, "",
    )


@pytest.mark.parametrize("story_status, subtask_status, tipped", [
    pytest.param("todo", "done", [(A, A2)], id="finished"),
    pytest.param("canceled", "todo", [], id="out-of-play"),
])
def test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done(story_status, subtask_status, tipped):
    w = a_story_board(story_cards(story=story_status, subtasks=subtask_status))

    report = run_story(w)

    run = stored(w)
    assert (
        report["done"], report["levels"], report["completed"], report["tips"], w.agent.launches, run.status,
        run.config.story_id,
    ) == (
        True, [], [], [{"story": w.ids[story], "tip": branch(w, tip)} for story, tip in tipped], [], "done", w.ids[A],
    )


def test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip():
    w = a_story_board(story_cards(story="done", subtasks="done", b_blocked_by=[A]))
    git(REPO, "branch", branch(w, A2))

    report = run_story(w, B)

    run = stored(w, B)
    assert (
        [story.card_id for story in run.stories],
        [(row.card_id, row.base_branch) for row in run.stories[0].subtasks],
        report["levels"], report["tips"], report["completed"],
    ) == (
        [w.ids[B]],
        [(w.ids[B1], branch(w, A2))],
        [{"level": 0, "stories": [w.ids[B]]}], [{"story": w.ids[B], "tip": branch(w, B1)}], [w.ids[B1]],
    )


@pytest.mark.parametrize("overrides, config", [
    pytest.param({}, {}, id="defaults"),
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 {"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING}, id="launcher-and-warning"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, id="max-limit-wait"),
    pytest.param({"checks": CHECK}, {"check": CHECK}, id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, id="task-edits"),
])
def test_the_supervisor_is_built_once_from_the_recorded_started_run_row(overrides, config):
    w = a_story_board(story_cards(), plays=GARBLED)

    run_story(w, **overrides)

    run = stored(w)
    assert (run.config, run.milestone_id, run.branch_prefix, run.base_branch, run.started_at, run.status) == (
        RunConfig(max_concurrent_stories=1, story_id=w.ids[A], verify=["true"], **config),
        w.ids["M"], PREFIX, "main", NOW, "escalated",
    )


def test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list():
    w = a_story_board(story_cards(), plays=GARBLED)

    run_story(w, commands=["pytest", "ruff check"], allow_no_verification=True)

    config = stored(w).config
    brief = w.agent.launches[0].brief.read_text(encoding="utf-8")
    assert (config.verify, config.allow_no_verification, '## verification\n[\n  "pytest",\n  "ruff check"\n]' in brief) == (
        ["pytest", "ruff check"], True, True,
    )


def test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask():
    w = a_story_board(story_cards())
    pre = w.preflights().preflight(w.ids[A], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    engine = w.engine()

    with engine.recorded(pre) as recorded:
        answer = w.runs.cancel(CancelRun(pre.run_id, REPO))
        report = asyncio.run(engine.run(pre, recorded, commands=["true"]))

    relaunch = f"unlit run --story {w.ids[A]} --branch-prefix {PREFIX} --base-branch main"
    canceled = compose_canceled(
        run_id=run_id(w), card_id=w.ids[A1], before_phase="worktree", branch=branch(w, A1), relaunch=relaunch,
    )
    run_end = compose_run_end(
        run_id=run_id(w), milestone_id=w.ids["M"], token=recorded.token, payload={**report, "total": 2},
        story_id=w.ids[A], branch_prefix=PREFIX, base_branch="main",
    )
    assert answer == ControlRequested({
        "run_id": run_id(w), "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": False,
        "message": f"cancel requested for run {run_id(w)}; it stops at its next phase boundary and cannot be resumed",
    })
    assert list(report.items()) == [
        ("canceled", True),
        ("run_id", run_id(w)),
        ("stopped", [{"story": w.ids[A], "subtask": w.ids[A1], "before_phase": "worktree"}]),
        ("completed", []),
        ("pending", []),
        ("warnings", []),
    ]
    posts = w.posts()
    assert (stored(w).status, w.agent.launches, posts[A1], posts["M"], posts[A2]) == (
        "canceled", [], [canceled.body], [run_end.body], [],
    )
```

What each helper does, for the reader: `story_cards` seeds `M`, Story 1 with two subtasks (the second blocked by the
first), Story 2 with one subtask; `a_story_board` makes the repository with `VERIFIED_PROFILE`, wires it with
`SPREAD_UUIDS`, adds each subtask's worktree to the command runner's directories, and locates the store;
`branch`/`run_id` derive names from minted ids exactly as the engine does; `stored` reads the run the store holds;
`run_story` is `StoryRunService.run` with `commands=["true"]` unless overridden. 4.2.6 runs the three stages of
`StoryRunService.run` itself (preflight, `engine.recorded`, `engine.run`) so the cancel lands between them.

- [ ] **Step 3: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_story_run_service.py --durations=0`
Expected: `14 passed`. 4.2.2 and 4.2.3 about 1.5-2.6 s, 4.2.5 about 1-1.8 s, the rest under about 1.1 s.

- [ ] **Step 4: See one row per result shape fail with its outcome flipped, then put each back** (recipe step 4)

One at a time, change, run the one test with `-k`, see it FAIL, put it back:

1. 4.2.1 (a refusal): change `run_story(w, B)` to `run_story(w, A)` inside `pytest.raises`. Expected: FAIL with
   `DID NOT RAISE` (Story 1 is not blocked). This also proves the refusal is Story 2's own.
2. 4.2.3 (a done report): change `"M": "in_progress"` to `"M": "todo"` in the expected statuses. Expected: FAIL.
3. 4.2.4 `finished` (nothing to run): change `[(A, A2)]` to `[(A, A1)]`. Expected: FAIL (the tip is A2's branch).
4. 4.2.6 (a cancel): change the expected stored status `"canceled"` to `"escalated"`. Expected: FAIL.
5. 4.2.7 `checker` (a stored config): change `pytest.param({"checks": CHECK}, {"check": CHECK}, id="checker")` to
   `pytest.param({}, {"check": CHECK}, id="checker")`. Expected: FAIL (`check=None` stored). This is Review Focus 5.

After putting all five back: `14 passed`.

- [ ] **Step 5: Compare the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_hand_off_service.py tests/modules/runs/application/services/test_story_run_service.py > /tmp/rc56a-after.txt; diff /tmp/rc56a-before.txt /tmp/rc56a-after.txt`
Expected: the only difference is the line
`tests/modules/runs/application/services/test_hand_off_service.py::test_a_failed_holder_update_aborts_the_child_and_releases`
gone, and the count line `25 tests collected` → `24 tests collected`.

- [ ] **Step 6: Check nothing became unused**

Run: `for n in story_rig board_seeds a_rig a_bare_rig started_run run_end; do echo "$n $(grep -rlw $n tests --include=*.py | wc -l)"; done`
Expected: every count above 1 (the defining file plus users). Delete nothing.

- [ ] **Step 7: Run the gates**

Run: `timeout 1500 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/application/services/test_story_run_service.py
git commit -m "$(cat <<'EOF'
tests(runs): story_run_service runs the real code

Story runs walk their subtasks over the real board, store, workflow and git, with ScriptedAgent and the
command runner as the only stand-ins; each test reads the stored run, the board, the comments, the agent's
launches or the repository.

Deviations from the spec (the code wins): the cards are minted from SPREAD_UUIDS so each has its own short id;
the cancel drives the story service's own three stages (preflight, recorded, run) and sends a real cancel
between the recorded stage and the run, which parks the first subtask before worktree with no agent launched.

Time: test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before and
test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate cost about 1.5-2.6 s each (two
full walks of 14 phases, git worktree add and two commits per subtask); the blocker test about 1-1.8 s (one
walk); the supervisor rows and the commands test about 0.6-1.1 s (preflight, worktree, two explore
attempts). The file averages over 150 ms.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the value from Global Constraints>
EOF
)"
```

---

### Task 4: the test map, recipe steps 7 to 9, and the card's commit

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md:739,740,742,743,746,747,938`
- Modify: `docs/project/engine-test-map/README.md:1409` (the `test_orchestrate.md` row of the milestone-5 table)

**Interfaces:**
- Consumes: the test names of Tasks 2 and 3 (unchanged from before the card).
- Produces: nothing.

- [ ] **Step 1: Reword the notes that name fakes, and move row 742**

In `docs/project/engine-test-map/test_orchestrate.md`, replace each old text (the last cell of the row, or for 742
the whole row) with the new one. Each old text occurs once in the file.

Line 739: replace

```
| no run folder or row is nothing held, recorded, built or driven, through the fakes |
```

with

```
| no run row in the store, no lease, no comment and no agent launch is nothing held, recorded, built or driven |
```

Line 740: replace

```
| the sibling story's rows never written, in place of its board status |
```

with

```
| the stored run holds only the selected story's rows, and every agent launch ran in its subtasks' worktrees, the first's before the second's |
```

Line 743: replace

```
| the lease released is the journal's last `release`, in place of the lease and claim rows |
```

with

```
| the lease released is `live_lease` answering `None` after the run, read from the store |
```

Line 746: replace

```
| the blocker's tip is a local branch through `FakeWorkflowSteps.refs` |
```

with

```
| the blocker's tip is a local branch made with real `git` |
```

Line 747: replace

```
| the cancel is the drive's own `stop.request`; not resumable is `RU`'s row `a canceled run is refused` |
```

with

```
| the cancel is a real `unlit cancel` request sent once the recorded stage holds the lease and before the engine runs, applied on the live control's first tick, so the first subtask parks before `worktree`; not resumable is `RU`'s row `a canceled run is refused` |
```

Line 938: replace

```
| the supervisor built once from the `started` row, after the plan rows (Findings 14, 21) |
```

with

```
| the stored `started` row's config, the one every lane's supervisor is built from, is the run's given knobs (Findings 14, 21) |
```

Row 742, the whole line

```
| `test_a_story_run_with_the_real_integrate_leaves_no_integration_branch:10379` | left | — | no integration branch exists without Integrate, which this engine refuses to reach for a story run; that real git shows no `<prefix>-integrate` branch after a story run is the replay's (`story_two_in_sequence`) |
```

becomes

```
| `test_a_story_run_with_the_real_integrate_leaves_no_integration_branch:10379` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate` | after a clean story run real `git` lists no `<prefix>-integrate` branch in the repository |
```

The rows naming tests that stay
(`test_cli.md:1004-1007`, `:1047`, `test_detach.md:16`, `test_orchestrate.md:144,171,685,689,766,939,995-997`) name no
fake and are left as they are.

- [ ] **Step 2: Update the `test_orchestrate.md` count**

In `docs/project/engine-test-map/README.md`, the milestone-5 table row that starts
`| [test_orchestrate.md](test_orchestrate.md) | \`tests/test_orchestrate.py\` |` ends `| 376 | 371 | 5 | 220 |`; change
that ending to `| 376 | 372 | 4 | 220 |`.

Run: `grep -c "| left |" docs/project/engine-test-map/test_orchestrate.md`
Expected: `4`.

- [ ] **Step 3: Run the map meta-tests**

Run: `timeout 600 uv run pytest -q tests/architecture`
Expected: all pass (147 when this plan was written).

- [ ] **Step 4: Recipe steps 7 to 9 — the gates, the time, the review**

Run: `timeout 1500 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

Run: `timeout 600 uv run pytest -q --durations=0 tests/modules/runs/application/services/test_hand_off_service.py tests/modules/runs/application/services/test_story_run_service.py | grep -E "s call"`
and note every test over 1 s and both files' averages for the report and the commit body (the figures in "What the
probes established" are the expected range).

Run: `uv run xarch review tests/modules/runs/application/wired.py tests/modules/runs/application/test_wired.py tests/modules/runs/application/services/test_hand_off_service.py tests/modules/runs/application/services/test_story_run_service.py`
(if `xarch review` needs a key that is not set, say so in the report and go on). Fix any real finding in the task
that owns the file, re-run the gates.

- [ ] **Step 5: Commit, with the card's message**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -m "$(cat <<'EOF'
tests(runs): hand_off_service and story_run_service run the real code

The test map's notes for the story run tests name the real reads in place of the fakes they named, and the
story run without Integrate now proves with real git that no integration branch is left, so that am test
is reshaped, not left.

Deviations from the spec (the code wins): wired takes uuids= and SPREAD_UUIDS, since the default id source
gives every card the short id 00000000 and plan_check then hands the first subtask's plan to the second;
released() catches LeaseHeldError and ClaimHeldError, the hold's real refusals; the hand-off records no run,
since hold needs none; the refused-detach test compares kind and message, DetachRefusedError having no __eq__;
the folder-for-report test checks the message's prefix and suffix, the temp name being random; the cancel
drives the story service's three stages itself and parks the first subtask before worktree; the supervisor
rows hold only their own config fields, the minted story id added at run time.

Texts now the real code's: a refused adopt is RecordsRefusedError LeaseLostError "this process lost the lease
of run '20260930T080030Z-0000000b': no process holds it now"; a refused report write is DetachRefusedError
IsADirectoryError; the report file holds the envelope and one newline; the cancel answer is ControlRequested
"cancel requested for run <run id>; it stops at its next phase boundary and cannot be resumed".

Time: the hand-off tests cost about 0.3 s each (the sandbox run store's creation); the two two-subtask story
tests about 1.5-2.6 s each and the blocker test about 1-1.8 s (full walks: 14 phases, git worktree add and
two commits per subtask); the escalating story tests about 0.6-1.1 s. Both files average over 150 ms.

Dropped: tests/modules/runs/application/services/test_hand_off_service.py::test_a_failed_holder_update_aborts_the_child_and_releases: fake-only (set_holder fails only on a busy or broken store; the store's busy retry sleeps on the real clock and a broken store fails release_handed_off the same way; no edge reaches it)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the value from Global Constraints>
EOF
)"
```

Replace the Time figures with the ones Step 4 measured.

## Report (after Task 4)

Give: the ids kept (10 HO, 14 YR) and the one dropped with its reason; the deviations listed above; each test over
1 s with where its time goes, and that both files average over 150 ms; the `xarch review` outcome.

## Self-review

- **Spec coverage.** 3.1 (reads): `statuses()`, `posts()`, `run()`, `records.live_lease` used throughout Task 3.
  3.2: Task 1. 3.3 and 4.2.6: Task 3's last test, kept (the probe shows the cancel parks A1). 3.4 and 5: Task 2's
  dropped id, in its commit and Task 4's. 3.5: ids from `w.ids`, run ids from `mint_run_id`, files from
  `open_run_log`, real texts. 3.6: Task 2 Step 7 and Task 3 Step 6. 4.1.1-4.1.9: Task 2. 4.2.1-4.2.8: Task 3.
  6: Task 2 Step 6 (`test_cli.md:1049`, README) and Task 4 (the `test_orchestrate.md` notes). 7: no new file; the
  `test_wired.py` entry in Task 1. 8: Task 4 Step 4 and the commit bodies. 10: Tasks 1-4 in that order, 4.2.6 last
  in its file, each migration task with its flip step, the card's commit title and body in Task 4. 11: Review Focus.
- **Placeholders.** None but the two named on purpose: `Plan-Hash: <the value from Global Constraints>` (read with
  the command given there) and the Time figures the implementer measures.
- **Types.** `wired(uuids=...)`, `SPREAD_UUIDS`, `Wired.story_runs()` are defined in Task 1 and used with those names
  in Task 3; `a_handed_off`, `an_engine`, `released` are local to Task 2; `story_cards`, `a_story_board`, `branch`,
  `run_id`, `stored`, `run_story` local to Task 3.
- **Commits.** The spec asks for one commit as the card's; the methodology asks for one per task, and each task must
  leave the gates green, which forces the `test_cli.md` row into Task 2 (the map meta-test fails while it names the
  dropped test). So each task commits, and Task 4's commit carries the spec's title and the whole body.
<!-- task-pipeline: validated -->
