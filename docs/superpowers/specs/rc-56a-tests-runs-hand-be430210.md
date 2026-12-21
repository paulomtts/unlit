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
