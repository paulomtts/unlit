# RC.54 tests(runs): six runs service tests run the real code: design

Card `fe085b0e` (milestone M09 Real-code tests, story SG Runs onto real code). Plan: Story G, Task 54 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`; Story G and its table, the batch row
"54"; "The migration recipe" lines 96-136; "Global Constraints" lines 20-36; "Review Focus" lines 38-50). Parent
spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), called **RCT** below. Neither
file is in this checkout's tree: read them with `git show f649c345:<path>`. RC.52
(`docs/superpowers/specs/rc-52-tests-runs-wired-ce65f6b2.md`) wrote the rig this card uses; RC.53 made the walker's and
the steps' ports say every refusal the real code raises.

## 1. Goal

Move these six files of `tests/modules/runs/application/services/` off the own-code fakes and onto the real code, as
`bootstrap/` wires it, through `tests/modules/runs/application/wired.py`:

| Abbrev in the test map | File | Ids now | Fakes it uses now |
|---|---|---|---|
| PR | `test_plan_record_service.py` | 3 | `FakeRunRecords` |
| US | `test_repository_upkeep_service.py` | 8 | `FakeWorkflowSteps` (7 ids), `wired` (1 id, RC.53) |
| RC | `test_run_comment_service.py` | 5 | `FakeOutboxRecords`, `FakeRunsBoard`, `FakeClock` |
| BS | `test_base_branch_service.py` | 16 (one parametrized `test_resolve`) | `FakeWorkflowSteps` |
| — | `test_run_settings_service.py` | 8 | `FakeRunSettings` |
| KD | `test_subtask_drive_service.py` | 13 | `FakeSubtaskWalker` |

After the card, no test in these files builds a `Fake*` of `unlit`'s own code. Each id stays, or is named under
`Dropped:` in the commit body. Every test stays in the **integration** tier (`uv run xarch where` says so for each
file): it runs `bootstrap/`'s wiring with real `git`, real disk and real SQLite in the sandbox, and fakes only edges.

## 2. Inherited constraints

- RCT 4.1 (lines 215-228): the only fakes are the ten edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`,
  `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`) plus
  `Mock(spec=Reexec)`. No new `Fake*` class; no fake of `unlit`'s own code, disk or SQLite.
- RCT 5.2 (lines 341-362): each service is built from `App.ports.runs` (`records`, `outbox`, `board`, `steps`,
  `settings`, `walker(run)`).
- RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW` of `tests/fakes/edges.py`; the module's `wired(**given)`
  writes starting state through the real controllers and `App.ports`.
- RCT 5.4 (lines 403-430): the agent is `ScriptedAgent` with `Play = Passes | Answers | Garbles | Ends`.
- RCT 5.5 (lines 432-440): runs tests use real `git` in a sandbox repository made by `a_repository`.
- RCT 7 (lines 457-474): a test keeps its path, function name and row ids; an id that goes is named
  `<id>: fake-only` or `<id>: moved to <test id>`; an assertion on an own-code fake becomes one on the `Result`, a
  real read, or an edge fake.
- RCT 8 (lines 476-493): a test over 1 s, or a file whose tests average over 150 ms, is reported with where the time
  goes.
- Plan "The migration recipe" (lines 96-136), all nine steps, and Story G's rules on assertions (journal → store,
  board, repository or edge reads; a scripted `SubtaskWalkError`, `RecordsRefusedError`, `CheckpointMismatchError`
  becomes the condition that makes the real code raise it, else `fake-only`).
- Plan Global Constraints (lines 20-36): no `#` comments; contract-only docstrings; `xarch where` before a new file;
  `tests/scenario/`, `tests/soak/`, the profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`
  and `guards.dead-code.known` untouched; no wall-clock reads; no private details; the three gates green.

## 3. Where the code and the plan disagree (the code wins)

The commit message and the report name each of these.

1. **`Wired` has no `runs()` or `timeline(kept)`** (RC.52 spec 3.7). This card reads one run with `Wired.run(run_id)`
   and the store's pending comments with `app.ports.runs.outbox.pending_comments(...)`. It adds no read to
   `wired.py` unless a test below cannot be written without it; a read it adds goes through `App.ports.runs`.
2. **Cards are seeded through `CardSeed` and the CLI; card ids come from `Wired.ids`**, not literal ids like `"c1"`
   or `a_plan_id(12)`. A `StoryPlan` or `Card` a test passes to a service is built with the board's ids.
3. **`REPO` is the sandbox's `REPO`**, not `/w/repo` or `/repo`. Every expected message that names the repository is
   built from `str(REPO)` (or the `Wired.repository`).
4. **The `same object` identity checks go.** A real refusal is a new object; a test asserts the type and the message
   (with `match=` where the text comes from `git` or the board). The test names stay.
5. **No fake is deleted.** `grep -rlw` shows every fake these files use has other users (`FakeRunRecords`,
   `FakeWorkflowSteps`, `FakeOutboxRecords`, `FakeRunsBoard`, `FakeRunSettings`, `FakeSubtaskWalker` through
   `services/story_rig.py` and other unmigrated files). `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py`
   is unchanged. Task 76 deletes them.

## 4. Observable behaviour, file by file

Each section lists the test ids, what real state each `given` becomes, and what each assertion reads. "Kept" means
the id stays with its path, function name and parameter id.

### 4.1 `test_plan_record_service.py` (PR)

Service: `PlanRecordService(w.app.ports.runs.records)`. The rows are recorded under a run the test holds: the run is
seeded with `RunSeed(a_run([]).model_copy(update={"repo_dir": REPO}))`, then the test calls `records.locate(REPO)` and
records the plan inside `with records.hold(run.id, ()):`. `ROOT` becomes `REPO`.

- `test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks` — kept. Reads: `w.run(run.id).stories` holds
  story `a` (level 0, tip `branch_of(a2)`, status `pending`) with subtasks `a1` (base `main`) and `a2` (base
  `branch_of(a1)`), then story `b` (level 1) with `b1` (base `branch_of(a2)`), each subtask `pending` with its branch
  and `worktree_for(REPO, branch)`. The answered `rows` keep the order `[a, b]`, `[a1, a2]`, `[b1]`, and each answered
  row equals the stored row (field equality, not identity; a `StoryRun` loaded from the store carries its
  `subtasks`, so compare with that list set or compare the fields).
- `test_a_done_subtask_is_not_recorded_but_still_anchors_the_next` — kept. Reads: the stored story `a` has the one
  subtask `a2` with base `branch_of(a1)`; `list(rows[a.id][1]) == [a2.id]`.
- `test_a_relative_root_records_nothing` — kept. `ValueError` with the same message; the stored run has no stories.

### 4.2 `test_repository_upkeep_service.py` (US)

Service: `RepositoryUpkeepService(w.app.ports.runs.steps)`, over `w.repository`.

- `test_refresh_git_refreshes_the_repository_once` — kept. Given: `REPO` with a remote `origin` that is a bare
  repository in the sandbox holding a branch `REPO` has not fetched. Then: `refresh_git` answers `None` and
  `git(REPO, "rev-parse", "--verify", "refs/remotes/origin/<branch>")` finds the fetched ref. (If the real
  `refresh_repository` does not fetch, the observable is what it does do, e.g. a stale worktree record pruned; the
  code wins and the commit message says which.)
- `test_a_failed_or_busy_refresh_propagates[a git failure propagates]` — kept. Given: `origin` points at a sandbox
  path that does not exist. Then: `WorkflowStepError`; `match=` on a stable part of the real `git` text (`fetch`,
  `origin`), not on the full argv.
- `test_a_failed_or_busy_refresh_propagates[a busy lock propagates]` — **Dropped: moved to
  `tests/modules/workflow/application/test_refresh_repository.py::test_refresh_repository[a busy lock is reported and
  no git runs]`.** No edge reaches this wait: `bootstrap/app.py` builds `ProcessLocks(data_dir)` with the real
  `time.monotonic`, the real sleep and `LOCK_TIMEOUT_SECONDS = 600.0`, and `HarnessRepositoryLock(harness)` passes no
  timeout, so a lock held from outside (flock, a child, another thread) makes the test wait 600 s of real time. The
  parametrize keeps one row, `a git failure propagates`; the test map row
  `test_a_git_lock_timeout_in_refresh_git_propagates_before_any_git_call` already names that `RR` row and stays valid.
  Wiring the edge clock and sleeper into `ProcessLocks` is a `bootstrap/` change outside this card.
- `test_a_relative_root_asks_nothing` — kept, unchanged apart from the service's port.
- `test_a_stale_story_is_rerolled_done_through_its_anchor` — kept. Given: the stale milestone seeded on the board
  with `CardSeed`s (stories 1, 2, 3 with their subtasks; statuses as `a_stale_milestone` has them), and the
  `StoryPlan` list built with the board's ids. Then: warnings `[]`; `w.statuses()` shows the anchors (`12`, `21`)
  `done` and their stories rolled up as the real board rolls them up; story 3's cards are not touched.
- `test_a_failed_reroll_is_a_warning_naming_the_story_and_its_anchor_and_the_next_story_is_rerolled` — kept.
  Given: story 1's anchor in the plan is an id the board does not hold. Then: one warning
  `could not re-roll stale story <story 1> through subtask <missing id>: no card, issue, or document with id
  <missing id>`, and story 2's anchor is `done` on the board.
- `test_a_failure_that_is_not_the_boards_propagates` — **Dropped: fake-only.** A non-board exception from
  `set_card_status` has no edge that produces it.
- `test_a_status_write_the_board_fails_raises_card_status_error` — kept as RC.53 wrote it.

Review Focus 3 applies here: the harness's lock registry (`_LOCKS` of `process_lock.py`) is process-wide and keyed
by lock path, and the sandbox path is fixed per process, so no test of this card holds a git or board lock from
outside the code under test.

### 4.3 `test_run_comment_service.py` (RC)

Service: `RunCommentService(CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, RUN_ID,
token)`. `RUN_ID` and `OTHER_RUN` are seeded with `RunSeed` (repo `REPO`); the post happens inside
`records.hold(RUN_ID, ())` (the outbox writes into the run this process holds), and the token is the hold's token
when the hold answers one, else `TOKEN`. `CARD` and `OTHER_CARD` are seeded cards; `KEY`, `BODY`, `COMMENT` are built
from their ids. `w.fakes.clock` reads `NOW`.

- `test_the_poster_keeps_its_run_and_token_and_construction_touches_nothing` — kept. Reads: `run_id`, `token`;
  `pending_comments(None, None) == []`; `w.posts()` all empty.
- `test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card` — kept. Given: a row `other` enqueued
  for `OTHER_CARD`. Then: warnings `[]`; `w.posts()[CARD] == [BODY]` and `w.posts()[OTHER_CARD] == []`;
  `pending_comments` holds `other` and not `KEY`; the last line of `BODY` is `unlit-key: KEY`. The `queued_at == NOW`
  part goes if no runs port reads it (`PendingComment` has no `queued_at`); the commit message says so.
- `test_a_board_refusal_is_one_warning_and_the_comment_stays_pending` — kept. Given: the board refuses the comment
  for a real reason: the comment's card id is one the board does not hold (`comment_add` answers `Nowhere`, raised
  as `BoardError`, which the outbox counts as a refusal). Not a board lock held from outside: the board lock waits
  the harness's real 600 s (see 4.2). Then: one warning
  `board comment <KEY> on card <card> not posted (attempt 1 of 3), will retry: <the board's real message>`; the row
  is still pending; `w.posts()` shows nothing new.
- `test_a_flush_failing_other_than_on_the_board_propagates` — **Dropped: fake-only**, unless the implementer finds a
  real store condition under which `pending_comments` raises a non-board error (a held write lock does not block a
  read). The commit body says which.
- `test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call` — kept. Given: `leftover` is
  enqueued for `CARD` while `OTHER_RUN` is held, an hour before `NOW` (the clock is set back, or the enqueue passes
  `now=`), and the hold is released. Then: the post under `RUN_ID` answers `[]` and
  `w.posts()[CARD] == ["left over", BODY]`.

### 4.4 `test_base_branch_service.py` (BS)

Service: `BaseBranchService(wired(repository=<repo>).app.ports.runs.steps)`. The `given` column becomes a real
repository the row builds; the `calls` column goes (no own-code fake records probes). `then` stays, with `/w/repo`
replaced by `str(REPO)` in `NO_DEFAULT` and the "not a branch of" messages. All 16 ids are kept; the
`BS::test_resolve row <id>` rows of `docs/project/engine-test-map/test_base_branch.md` stay valid.

| Id | Real repository |
|---|---|
| `defaults-to-the-checked-out-main` | `a_repository()` |
| `origin-head-wins-over-the-checked-out-branch` | local `trunk` and `feature`; `refs/remotes/origin/HEAD` a symbolic ref to `refs/remotes/origin/trunk`; `feature` checked out |
| `origin-head-on-the-remote-only` | `origin/trunk` only (remote ref), `origin/HEAD` to it; `main` checked out |
| `dangling-origin-head-falls-back` | `origin/HEAD` a symbolic ref to `refs/remotes/origin/gone`, which does not exist; `main` checked out |
| `master-checked-out` | `main` renamed `master` |
| `master-when-detached` | `main` renamed `master`; HEAD detached |
| `no-default-on-an-unborn-branch` | an empty repository (`git init -b main`, no commit) |
| `no-default-lists-the-branches` | `develop` and `feature`, HEAD detached, `main` deleted |
| `not-a-git-repository` | `REPO` a plain folder; no enclosing repository (the sandbox is under the temp dir) |
| `explicit-local-branch-kept` | local `develop` |
| `explicit-remote-branch-kept` | `origin/release` only |
| `explicit-slashed-branch-kept` | `origin/release/1.2` only |
| `explicit-missing-refused-listing-branches` | `develop` and `main` |
| `explicit-missing-in-a-repository-with-no-branches` | an empty repository |
| `explicit-empty-name-refused` | `a_repository()` (only `main`) |
| `relative-repo-refused` | none; `Path("repo")` |

A row's repository is built by a function the parameter names (a builder per row, or a small table of `git`
commands), so each row builds only its own state. The service reads only: after `resolve`, `git status --porcelain`
and the list of refs are as before (one test, or folded into `test_resolve` as an extra equality).

### 4.5 `test_run_settings_service.py`

Service: `RunSettingsService(w.app.ports.runs.settings)`; the profile is the `unlit.toml` `a_repository(profile=...)`
commits (`[run]` `base_branch`, `max_concurrent`, `isolation`; `[verify]` `commands`; `[harness.timeouts]`).
`PROFILE_FILE` is `REPO / "unlit.toml"`.

- `test_flags_beat_the_profile_which_beats_the_default` — kept. The expected `RecordedSettings` is what the real
  profile module reports for that file (its own defaults included); the flags still win where given.
- `test_a_repository_without_a_profile_resolves_to_flags_and_defaults` — kept; `a_repository(profile=None)`.
- `test_the_profile_is_read_once_even_when_every_flag_is_given` — kept, as: an invalid profile still refuses when
  every flag is given (the profile is read even then); `max_concurrent == 2` for a valid one. The `calls` count goes.
- `test_an_invalid_or_unreadable_profile_refuses_the_run[invalid]` — kept. Given: `isolation = "bogus"`. Then:
  `InvalidProfileError` with `path == PROFILE_FILE` and the real `(key, message)` problems.
- `test_an_invalid_or_unreadable_profile_refuses_the_run[unreadable]` — kept. Given: text that is not TOML. Then:
  `UnreadableProfileError` with `path == PROFILE_FILE` and the real reason.
- `test_an_invalid_profile_is_reported_before_a_bad_flag` — kept. `InvalidProfileError`, not `ValueError`, with
  `max_concurrent=0`.
- `test_a_bad_flag_is_refused_after_the_profile_is_read` — kept. `ValueError` matching `RecordedSettings`.
- `test_a_relative_repository_is_refused_before_the_profile_is_read` — kept; same message; the `calls` part goes.

### 4.6 `test_subtask_drive_service.py` (KD)

Service: `w.drivers(run)` over a run recorded with `RunSeed` (`repo_dir=REPO`, a story and a subtask whose ids are
seeded cards, branches cut by `a_repository`), the subtask's worktree passed as `directories`, the cards as
`ports.board.show(...)` answers them. Walks are steered to the shortest real end (RCT 8): a stop triggered before the
drive (ends `stopped`, no agent launch), an agent phase that `Ends(...)` or a verify command that fails, not a full
task walk, unless the id needs one.

- `test_the_drive_walks_task_with_the_gate_parameters[with-suite]` — kept. Then: the verify command `pytest` reaches
  `w.fakes.commands.calls`. `[opted-out]` — kept: with `()` and `allow_no_verification=True`, no verify command is run
  and the drive is not refused for lack of one.
- `test_the_walk_s_drive_comes_back_unchanged` — kept, as: the drive answers the walk's real summary (status,
  `failed_phase`, `detail`) for an escalation the test steers.
- `test_the_stop_handed_to_the_walk_is_the_one_given[untriggered]` / `[triggered]` — kept. Triggered: status
  `stopped`, `w.agent.launches == []`, the stop still triggered. Untriggered: the walk reaches an agent phase
  (`launches` non-empty) and the stop is still untriggered.
- `test_two_drives_each_hand_their_own_stop` — kept. Two drives, the first stop triggered, the second not: the first
  ends `stopped` without a launch, the second launches.
- `test_a_checkpoint_reaches_the_walk_beside_the_stop[checkpoint]` / `[none]` — kept. Checkpoint: a checkpoint the
  real store saved from an earlier walk (`records.latest_checkpoint`) is passed; the drive's `resumed_at` names its
  phase. None: `resumed_at is None`.
- `test_two_subtasks_each_walk_their_own_row_and_card` — kept. Two subtasks of one story: each drive's agent
  launches name its own card (the brief's card id) and its own worktree.
- `test_a_walk_failure_propagates_as_the_same_object[checkpoint-mismatch]` — kept. A checkpoint saved under a digest
  that is not the workflow's → `CheckpointMismatchError`.
- `[walk-refused]` — kept. A run whose recorded `task_edits` no longer resolve → `SubtaskWalkError` matching
  `the run's recorded flow no longer resolves`.
- `[journal-busy]` — kept if a second SQLite connection holding the store's write lock, with `FakeSleeper` absorbing
  the retries, makes the walk raise `RecordsRefusedError("StoreBusyError", ...)` without a real-time wait; else
  **Dropped: moved to
  `tests/acceptance/test_composition.py::test_a_busy_journal_crosses_the_walker_as_the_stores_refusal`** (the same
  refusal through the real walker), with the reason in the commit body.
- `[runtime-error]` — **Dropped: fake-only.**

## 5. The test map

Rows of `docs/project/engine-test-map/` that name a dropped id are changed in this card so
`tests/architecture/test_map_rows_name_real_tests.py` stays green: the row's test column names a kept test that
covers the same behaviour, or its verdict is changed per the map's legend. Known rows: `test_orchestrate.md` (PR,
US incl. `test_a_failure_that_is_not_the_boards_propagates`, RC incl.
`test_a_flush_failing_other_than_on_the_board_propagates`, KD), `test_cli.md` (KD rows, incl.
`test_a_walk_failure_propagates_as_the_same_object`; the row of `test_drive_subtask_async_lets_an_engine_error_out`
names `row runtime-error`, which goes, so its target or verdict changes), `test_base_branch.md` (BS rows, unchanged if
ids stay). The rows naming `US::test_a_failed_or_busy_refresh_propagates` stay valid: the function keeps its
`a git failure propagates` row, and the busy-lock row already names its `RR` target.

## 6. Speed

`uv run pytest -q --durations=10 <the six files>`: any test over 1 s is fixed or named in the report with where the
time goes; a file averaging over 150 ms is named too. Expected: PR, US, RC, settings, BS well under; KD is the risk
(a full task walk is about 1.5 s), hence the short ends in 4.6.

## 7. Card size

Five files are mechanical. `test_subtask_drive_service.py` (13 ids over real walks, a store-busy setup and a
checkpoint mismatch) may not fit the 30-minute implement step beside them. The plan orders the work so that file
is last and its own commit; if it does not fit, the implement step stops after the other five and reports the split
(a card for `test_subtask_drive_service.py` alone). Cases are never dropped to make it fit.

## 8. Out of scope

The other batches of Story G (their files stay on the old rig); every other module's tests; deleting any fake, port
test or `LEGACY_RUNS` entry (Task 76); `tests/fakes/edges.py` and `tests/fakes/scripted_agent.py` except a needed knob
as its own small commit with a test in `tests/acceptance/test_edges.py`; `tests/fakes/fake_board_port.py` (RC.77);
`tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any behaviour change in `unlit/` except a bug a
real-code test finds (fixed with a test, and written up in `docs/project/engine-deviations.md` when it deviates from
`am`); `pytest-xdist`.

## 9. Proof

- Recipe step 4 for every file: one row per outcome flipped, seen failing with the real outcome, put back.
- `uv run pytest --collect-only -q <files>` before and after; every line gone is in `Dropped:`.
- `uv run pytest -q tests/architecture`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit `tests(runs): plan_record, repository_upkeep, run_comment, base_branch, run_settings, subtask_drive run the
  real code`, with `Dropped:` lines, the section 3 deviations, and the `Plan-Hash:` trailer.
