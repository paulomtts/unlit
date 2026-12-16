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

---

# RC.54 Six runs service tests run the real code: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move six files of `tests/modules/runs/application/services/` off the own-code fakes and onto the program as
`bootstrap/` wires it, through `tests/modules/runs/application/wired.py`, keeping every id that has a real path and
naming every other one under `Dropped:`.

**Architecture:** Each test builds a real sandbox repository with `a_repository(...)` (or `git`), calls
`wired(...)` to get the real app over the edge fakes, builds the service under test from `w.app.ports.runs`, and
asserts on the `Result`, on real reads (`w.run`, `w.statuses()`, `w.posts()`, `outbox.pending_comments`, `git`), or on
edge fakes (`w.agent.launches`, `w.fakes.commands.calls`). No new fake, no change in `unlit/`, no change to `wired.py`.

**Tech Stack:** Python 3.13, `uv`, `pytest`, real `git`, real SQLite in the sandbox, `xarch`.

**Spec:** `docs/superpowers/specs/rc-54-tests-runs-plan-fe085b0e.md` (above, prepended). Parent plan:
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` ("The migration recipe", Story G).

## Global Constraints

- Gates on every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and
  `guards.dead-code.known` are not edited. `tests/acceptance/`, `tests/cli/`, `tests/fakes/` are not edited.
- The only fakes are the ten edges plus `Mock(spec=Reexec)`. No new `Fake*` class. No fake is deleted (spec 3.5);
  `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is unchanged.
- A test keeps its path, function name and row ids. An id that goes is named in the commit body as
  `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.
- No wall-clock reads in tests (`time`, `datetime.now`); only the fake clock and `NOW`.
- `uv run xarch where tests/modules/runs/application/services/<file>` says: integration tier; may import its own
  module's `application/services/`, `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`,
  `bootstrap/`, and `tests/fakes/`, `tests/modules/runs/`. So a test here may **not** import
  `unlit.modules.workflow...` or `unlit.modules.harness...` (for example `CommandResult` or `Outcome`).
- Every commit ends with the trailer `Plan-Hash: <the value of the ## plan_hash section of your brief>`.
- No private details (names, emails, paths outside the sandbox) in code or commit text.

## Review Focus

1. **A `given` that no longer reaches the path its id names** (the real code refuses or ends earlier than the fake
   did, so the test passes for the wrong reason). Owned by every task: step "See each test fail for the right reason"
   flips one outcome per file and reads the real outcome in the failure.
2. **A git outside the sandbox answering for the sandbox.** `not-a-git-repository` and the unborn rows of
   `test_base_branch_service.py` would read an enclosing repository if the temp dir sat inside one. Owned by Task 3:
   `test_resolve` sets `GIT_CEILING_DIRECTORIES` to `SANDBOX`.
3. **A test that waits on real time.** A board or git lock held from outside waits the harness's real 600 s, and the
   store's busy retry (`BusyRetry()` in `bootstrap/app.py`) sleeps for real. Owned by Tasks 1, 2 and 4: no test holds a
   lock or a SQLite write lock from outside; the two ids that would need it are dropped (`a busy lock propagates`,
   `journal-busy`), each moved to an existing test that proves it.
4. **A resume that silently becomes a fresh walk.** A checkpoint parked before `worktree` resumes only if its worktree
   exists; otherwise the walk declines it and `resumed_at` is `None`, which would make `[checkpoint]` equal `[none]`.
   Owned by Task 4: `[checkpoint]` adds the worktree with `git worktree add` before the resume and asserts
   `resumed_at == "worktree"`.
5. **Slow walks and slow holds.** A full real `task` walk is about 0.45 s and each run hold's release about 0.28 s.
   Owned by Task 4: only `[with-suite]` and `[opted-out]` walk to `done`; every other KD test ends at `explore`
   (garbled result, two launches) or before `worktree` (stop); each KD test opens one hold (`a_lane`); Step "Check
   speed and ids" names anything over 1 s and the files over 150 ms on average.

## What the probes established (read before Task 1)

These were run against the real wiring while writing this plan; each task's expected values come from them.

- `CardSeed(..., status="done")` on a subtask does **not** roll its story up: a seeded story stays `todo` until the
  re-roll writes its anchor.
- A board refusal on a card the board does not hold reads, in the outbox warning,
  `no entity with id <id>`; a status write on such a card raises `CardStatusError` with
  `no card, issue, or document with id <id>`.
- `refresh_git` over a remote `origin` that is a bare sandbox repository fetches it: `refs/remotes/origin/<branch>`
  appears. With `origin` set to a missing path, it raises `WorkflowStepError` whose text ends
  `(argv=['-C', '<REPO>', 'fetch', 'origin'], exit_code=128)`.
- `records.hold(run_id, ())` yields a token minted by `FakeIdSource`; the outbox enqueue runs inside the run's hold,
  and `pending_comments(None, None)` reads with or without one.
- `RunSettingsService` over the real profile: `[run] base_branch/max_concurrent/isolation`, `[verify] commands`,
  `[harness.timeouts]` resolve exactly to the old expected `RecordedSettings`; `isolation = "bogus"` gives
  `InvalidProfileError(path=<REPO>/unlit.toml, problems=(("run.isolation", "must be one of auto, bwrap, unshare, none"),))`;
  the text `this is not = = toml` gives `UnreadableProfileError` with reason
  `Expected '=' after a key in a key/value pair (at line 1, column 6)`.
- All 16 `test_resolve` rows give, over real repositories, exactly the old `then` (with `/w/repo` → `str(REPO)`).
- KD over the real walker: a triggered stop ends `stopped`, `detail="stopped before worktree"`, no launch; a walk whose
  `explore` result is garbled ends `escalated` at `explore` after two launches with detail
  `<DATA>/unlit/runs/<run id>/<card id>/explore.2/result.json is not valid JSON: Expecting value: line 1 column 1 (char 0)`
  and `results` holding only `worktree`; a passing walk with suite `("true",)` ends `done` and the command runner saw
  `["true"]` in the worktree; a parked checkpoint resumed after `git worktree add` reports `resumed_at == "worktree"`;
  a checkpoint replaced with another digest raises `CheckpointMismatchError` (`was saved under digest 000…0, but
  workflow 'task' has digest …`) with no launch; `RunConfig(task_edits={"name": "task", "remove": ["nope"]})` raises
  `SubtaskWalkError` (`the run's recorded flow no longer resolves: …`) with no launch.
- The store's busy retry is `BusyRetry()` with the real `time.sleep` and `time.monotonic`; no edge reaches it.

## Where the code and the spec disagree (the code wins; name each in the commit body)

1. KD's suite is `("true",)`, not `("pytest",)`: the integration tier may not import `CommandResult`
   (`unlit.modules.workflow`), and `wired`'s command runner passes `["true"]`; an unscripted `pytest` raises
   `AssertionError` inside the fake.
2. KD's run is recorded through `w.app.ports.runs.records` (the same calls `wired`'s `RunSeed` makes), not through
   `RunSeed`: the run's rows need the card ids `wired(cards=...)` mints, so the run can only be built after `wired`.
3. KD's escalation for "the walk's drive comes back unchanged" is a garbled `explore` result (`Garbles`), not an
   `Ends(...)` play: `Ends` needs an `Outcome` (a harness import the tier forbids) with a real stdout path.
4. `PR` keeps the builder ids (`a_plan_subtask(11)` …): `PlanRecordService` never reads the board, so no card is seeded.
5. `RC`'s `queued_at == NOW` part goes: `PendingComment` carries no `queued_at` and no runs port reads it.
6. `RC::test_a_flush_failing_other_than_on_the_board_propagates` is dropped: no store condition makes
   `pending_comments` raise a non-board error (a held write lock does not block a read).
7. `KD[journal-busy]` is dropped: the busy store waits the real `BusyRetry()` budget (real `time.sleep`).
8. `US::test_refresh_git_refreshes_the_repository_once` proves the fetch by the fetched ref, not by a call count.
9. Four commits, one per task, each with the subject `tests(runs): <files> run the real code`, not the one commit of
   spec section 9: section 7 asks that `test_subtask_drive_service.py` be its own commit, and the recipe commits per
   task. Together their bodies carry every `Dropped:` line and every deviation above.

## File structure

| File | Task | Change |
|---|---|---|
| `tests/modules/runs/application/services/test_plan_record_service.py` | 1 | rewritten over `wired` and the real store |
| `tests/modules/runs/application/services/test_repository_upkeep_service.py` | 1 | rewritten over `wired`, real `git` and the real board |
| `docs/project/engine-test-map/test_orchestrate.md` | 1, 2 | the two `## Added` rows of dropped tests removed |
| `docs/project/engine-test-map/README.md` | 2 | `test_orchestrate.md`'s `Added` count 222 → 220 |
| `tests/modules/runs/application/services/test_run_comment_service.py` | 2 | rewritten over the real outbox and board |
| `tests/modules/runs/application/services/test_base_branch_service.py` | 3 | rewritten over real repositories per row |
| `tests/modules/runs/application/services/test_run_settings_service.py` | 3 | rewritten over real `unlit.toml` files |
| `tests/modules/runs/application/services/test_subtask_drive_service.py` | 4 | rewritten over the real walker |
| `docs/project/engine-test-map/test_cli.md` | 4 | the `runtime-error` note retargeted |

Before Task 1, record the ids once:

```bash
F="tests/modules/runs/application/services/test_plan_record_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py tests/modules/runs/application/services/test_run_comment_service.py tests/modules/runs/application/services/test_base_branch_service.py tests/modules/runs/application/services/test_run_settings_service.py tests/modules/runs/application/services/test_subtask_drive_service.py"
uv run pytest --collect-only -q $F > /tmp/rc54-before.txt
tail -1 /tmp/rc54-before.txt
```

Expected: `53 tests collected`. After Task 4 the same command gives 48; the five lines gone are exactly the five
`Dropped:` ids of Tasks 1, 2 and 4.

---

### Task 1: plan_record and repository_upkeep run the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_plan_record_service.py`
- Modify (rewrite): `tests/modules/runs/application/services/test_repository_upkeep_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (one row of `## Added`)

**Interfaces:**
- Consumes: `wired(cards=..., recorded=..., repository=...) -> Wired`, `Wired.run(run_id) -> Run | None`,
  `Wired.statuses() -> dict[str, str]`, `Wired.ids`, `CardSeed(title, parent=None, blocked_by=(), status=None)`,
  `RunSeed(run)`, `a_repository(branches=None, profile=SILENT_PROFILE, *, cut_from=None) -> Path`,
  `git(repository, *args) -> str`, all from `tests/modules/runs/application/wired.py`; `REPO`, `SANDBOX` from
  `tests/fakes/edges.py`; builders `a_run`, `a_plan_story`, `a_plan_subtask`, `a_story_plan`, `a_subtask_plan`,
  `a_card_uuid` from `tests/modules/runs/builders.py`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite `test_plan_record_service.py`**

Replace the whole file with:

```python
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import RunSeed, Wired, a_repository, wired
from tests.modules.runs.builders import a_plan_story, a_plan_subtask, a_run
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun

PREFIX = "m3"


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch(PREFIX, subtask)


def a_pending_row(subtask: SubtaskPlan, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=subtask.id, branch=branch_of(subtask), base_branch=base_branch, status="pending",
        worktree_path=worktree_for(REPO, branch_of(subtask)),
    )


def a_pending_story(story: StoryPlan, level: int, tip: SubtaskPlan, subtasks: list[SubtaskRun]) -> StoryRun:
    return StoryRun(
        card_id=story.id, title=story.title, level=level, status="pending", tip_branch=branch_of(tip),
        subtasks=subtasks,
    )


def a_recorded_run() -> tuple[Wired, Run]:
    a_repository()
    run = a_run([]).model_copy(update={"repo_dir": REPO})
    w = wired(recorded=[RunSeed(run)])
    w.app.ports.runs.records.locate(REPO)
    return w, run


def recorded_plan(
    w: Wired, run: Run, stories: list[StoryPlan], root: Path = REPO,
) -> dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]:
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        return PlanRecordService(records).record_plan(
            plan_levels(stories, branch_prefix=PREFIX, base_branch="main"), root=root, branch_prefix=PREFIX,
        )


def stored(w: Wired, run: Run) -> list[StoryRun]:
    loaded = w.run(run.id)
    assert loaded is not None
    return loaded.stories


def test_the_plan_is_recorded_pending_story_then_its_remaining_subtasks():
    a1, a2, b1 = a_plan_subtask(11), a_plan_subtask(12), a_plan_subtask(21)
    a = a_plan_story(1, [a1, a2])
    b = a_plan_story(2, [b1], blocked_by=[a.id])
    w, run = a_recorded_run()

    rows = recorded_plan(w, run, [a, b])

    assert stored(w, run) == [
        a_pending_story(a, 0, a2, [a_pending_row(a1, "main"), a_pending_row(a2, branch_of(a1))]),
        a_pending_story(b, 1, b1, [a_pending_row(b1, branch_of(a2))]),
    ]
    assert (list(rows), list(rows[a.id][1]), list(rows[b.id][1])) == ([a.id, b.id], [a1.id, a2.id], [b1.id])
    assert [(story, list(subtasks.values())) for story, subtasks in rows.values()] == [
        (story.model_copy(update={"subtasks": []}), story.subtasks) for story in stored(w, run)
    ]


def test_a_done_subtask_is_not_recorded_but_still_anchors_the_next():
    a1, a2 = a_plan_subtask(11, "done"), a_plan_subtask(12)
    a = a_plan_story(1, [a1, a2])
    w, run = a_recorded_run()

    rows = recorded_plan(w, run, [a])

    assert (stored(w, run), list(rows[a.id][1])) == (
        [a_pending_story(a, 0, a2, [a_pending_row(a2, branch_of(a1))])], [a2.id],
    )


def test_a_relative_root_records_nothing():
    a = a_plan_story(1, [a_plan_subtask(11)])
    w, run = a_recorded_run()

    with pytest.raises(ValueError, match="absolute root") as raised:
        recorded_plan(w, run, [a], root=Path("repo"))

    assert (str(raised.value), stored(w, run)) == ("record_plan needs an absolute root, got PosixPath('repo')", [])
```

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_plan_record_service.py`
Expected: `3 passed`.

- [ ] **Step 3: See it fail for the right reason, then put it back**

In `test_a_done_subtask_is_not_recorded_but_still_anchors_the_next`, change the expected base
`branch_of(a1)` to `"main"`. Run the file. Expected: FAIL, and the diff shows the stored row's
`base_branch='m3/task-subtask-11-0000000b'` (the real store's row). Put `branch_of(a1)` back; run again: `3 passed`.

- [ ] **Step 4: Rewrite `test_repository_upkeep_service.py`**

Replace the whole file with:

```python
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import CardStatusError, WorkflowStepError

ORIGIN = SANDBOX / "origin.git"
MISSING = a_card_uuid("ffffffff")
STALE_BOARD = [
    CardSeed("1", status="in_progress"),
    CardSeed("11", parent="1", status="done"),
    CardSeed("12", parent="1", status="done"),
    CardSeed("2"),
    CardSeed("21", parent="2", status="done"),
    CardSeed("3", status="done"),
    CardSeed("31", parent="3", status="done"),
]


def a_stale_milestone(ids: dict[str, str], anchor_of_story_1: str | None = None) -> list[StoryPlan]:
    return [
        a_story_plan(ids["1"], status="in_progress", subtasks=[
            a_subtask_plan(ids["11"], "done"), a_subtask_plan(anchor_of_story_1 or ids["12"], "done"),
        ]),
        a_story_plan(ids["2"], subtasks=[a_subtask_plan(ids["21"], "done")]),
        a_story_plan(ids["3"], status="done", subtasks=[a_subtask_plan(ids["31"], "done")]),
    ]


def an_upkeep(w: Wired) -> RepositoryUpkeepService:
    return RepositoryUpkeepService(w.app.ports.runs.steps)


def test_refresh_git_refreshes_the_repository_once():
    a_repository()
    git(REPO, "clone", "-q", "--bare", str(REPO), str(ORIGIN))
    git(REPO, "remote", "add", "origin", str(ORIGIN))
    git(ORIGIN, "branch", "fresh", "main")
    w = wired()

    refreshed = an_upkeep(w).refresh_git(REPO)

    assert (refreshed, git(REPO, "rev-parse", "refs/remotes/origin/fresh")) == (None, git(ORIGIN, "rev-parse", "fresh"))


@pytest.mark.parametrize("origin", [
    pytest.param(SANDBOX / "missing.git", id="a git failure propagates"),
])
def test_a_failed_or_busy_refresh_propagates(origin):
    a_repository()
    git(REPO, "remote", "add", "origin", str(origin))

    with pytest.raises(WorkflowStepError, match=r"fetch', 'origin'") as raised:
        an_upkeep(wired()).refresh_git(REPO)

    assert str(origin) in str(raised.value)


def test_a_relative_root_asks_nothing():
    with pytest.raises(ValueError, match="absolute root") as raised:
        an_upkeep(wired()).refresh_git(Path("repo"))

    assert str(raised.value) == "refresh_git needs an absolute root, got PosixPath('repo')"


def test_a_stale_story_is_rerolled_done_through_its_anchor():
    w = wired(cards=STALE_BOARD)

    warnings = an_upkeep(w).reroll_stale_stories(a_stale_milestone(dict(w.ids)), REPO)

    assert (warnings, w.statuses()) == (
        [], {"1": "done", "11": "done", "12": "done", "2": "done", "21": "done", "3": "done", "31": "done"},
    )


def test_a_failed_reroll_is_a_warning_naming_the_story_and_its_anchor_and_the_next_story_is_rerolled():
    w = wired(cards=STALE_BOARD)

    warnings = an_upkeep(w).reroll_stale_stories(a_stale_milestone(dict(w.ids), MISSING), REPO)

    statuses = w.statuses()
    assert (warnings, statuses["1"], statuses["2"]) == (
        [
            f"could not re-roll stale story {w.ids['1']} through subtask {MISSING}: "
            f"no card, issue, or document with id {MISSING}",
        ],
        "in_progress",
        "done",
    )


def test_a_status_write_the_board_fails_raises_card_status_error():
    w = wired(cards=[CardSeed("M")])

    with pytest.raises(CardStatusError, match="no card, issue, or document with id nope") as raised:
        w.app.ports.runs.steps.set_card_status(w.repository, "nope", "done")

    assert str(raised.value) == "no card, issue, or document with id nope"
```

`test_a_failure_that_is_not_the_boards_propagates` and the row `a busy lock propagates` are gone on purpose (see
Step 8).

- [ ] **Step 5: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_repository_upkeep_service.py`
Expected: `6 passed`.


- [ ] **Step 6: See it fail for the right reason, then put it back**

In `test_a_stale_story_is_rerolled_done_through_its_anchor`, change the expected `"2": "done"` to `"2": "todo"`. Run
the file. Expected: FAIL showing the board's `'2': 'done'` (the real roll-up through anchor `21`). Put it back.
Then in `test_refresh_git_refreshes_the_repository_once`, delete the line `git(REPO, "remote", "add", "origin", ...)`
and run: expected FAIL with `subprocess.CalledProcessError` from `rev-parse refs/remotes/origin/fresh` (nothing was
fetched without `origin`). Put the line back; run again: `6 passed`.

- [ ] **Step 7: Remove the map row of the dropped test**

In `docs/project/engine-test-map/test_orchestrate.md`, `## Added` table, delete this whole line:

```
| `US::test_a_failure_that_is_not_the_boards_propagates` | only a board failure becomes a warning |
```

Leave the row at the `test_a_git_lock_timeout_in_refresh_git_propagates_before_any_git_call:2236` line as it is: it
names `RR::test_refresh_repository` (where the busy-lock row now lives) and
`US::test_a_failed_or_busy_refresh_propagates`, which still exists.

- [ ] **Step 8: Check**

```bash
timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_plan_record_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py
timeout 300 uv run pytest -q tests/architecture
```

Expected: `9 passed`; no test over 1 s (if one is, name it and where its time goes in the report);
`tests/architecture` all pass (the map guard included).

- [ ] **Step 9: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/services/test_plan_record_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'EOF'
tests(runs): plan_record and repository_upkeep run the real code

The plan rows are read back from the real store, the refresh fetches a bare origin in the sandbox, and the
re-roll writes the real board.

Deviations from the spec (the code wins): PR keeps the builder ids, since PlanRecordService never reads the
board; the refresh is proved by the fetched ref, not a call count.

Dropped: test_a_failed_or_busy_refresh_propagates[a busy lock propagates]: moved to tests/modules/workflow/application/test_refresh_repository.py::test_refresh_repository[a busy lock is reported and no git runs]
Dropped: test_a_failure_that_is_not_the_boards_propagates: fake-only

Plan-Hash: <the ## plan_hash of your brief>
EOF
```

Replace `<the ## plan_hash of your brief>` with the actual value before running.

---

### Task 2: run_comment runs the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_run_comment_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (one row of `## Added`)
- Modify: `docs/project/engine-test-map/README.md` (one count)

**Interfaces:**
- Consumes: `wired`, `Wired.posts() -> dict[str, list[str]]`, `Wired.ids`, `CardSeed`, `RunSeed`, `a_repository`
  (from `wired.py`); `NOW`, `REPO` (from `tests/fakes/edges.py`); `a_run`, `a_card_uuid` (builders);
  `OutboxRecords.enqueue_comment(*, run_id, card_id, key, body, now)` and
  `OutboxRecords.pending_comments(run_id, card_ids) -> list[PendingComment]` through `w.app.ports.runs.outbox`;
  `RunRecords.hold(run_id, claims)` yielding the token.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite `test_run_comment_service.py`**

Replace the whole file with:

```python
from datetime import timedelta

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.wired import CardSeed, RunSeed, Wired, a_repository, wired
from tests.modules.runs.builders import a_card_uuid, a_run
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.outbox import PendingComment

RUN_ID = "20260930T080030Z-0000000a"
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = "lease-token"
CARD, OTHER_CARD = "card one", "card two"
MISSING = a_card_uuid("ffffffff")


def key(card_id: str) -> str:
    return f"{RUN_ID}/{card_id}/done"


def body(card_id: str) -> str:
    return f"unlit · done · run {RUN_ID}\nbranch: m3/a\nunlit-key: {key(card_id)}"


def comment(card_id: str) -> Comment:
    return Comment(card_id=card_id, key=key(card_id), body=body(card_id))


def a_board() -> Wired:
    a_repository()
    runs = [RunSeed(a_run().model_copy(update={"id": run_id, "repo_dir": REPO})) for run_id in (RUN_ID, OTHER_RUN)]
    w = wired(cards=[CardSeed(CARD), CardSeed(OTHER_CARD)], recorded=runs)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_poster(w: Wired, token: str = TOKEN) -> RunCommentService:
    ports = w.app.ports.runs
    return RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, RUN_ID, token,
    )


def posted(w: Wired, queued: Comment) -> list[str]:
    with w.app.ports.runs.records.hold(RUN_ID, ()) as token:
        return a_poster(w, token).post(queued, REPO)


def pending(w: Wired) -> list[PendingComment]:
    return w.app.ports.runs.outbox.pending_comments(None, None)


def test_the_poster_keeps_its_run_and_token_and_construction_touches_nothing():
    w = a_board()

    poster = a_poster(w)

    assert (poster.run_id, poster.token, pending(w), w.posts()) == (
        RUN_ID, TOKEN, [], {CARD: [], OTHER_CARD: []},
    )


def test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card():
    w = a_board()
    with w.app.ports.runs.records.hold(RUN_ID, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=RUN_ID, card_id=w.ids[OTHER_CARD], key="other", body="on the other card", now=NOW,
        )

    warnings = posted(w, comment(w.ids[CARD]))

    assert (warnings, w.posts(), pending(w)) == (
        [],
        {CARD: [body(w.ids[CARD])], OTHER_CARD: []},
        [PendingComment(run_id=RUN_ID, card_id=w.ids[OTHER_CARD], key="other", body="on the other card",
                        failed_attempts=0)],
    )
    assert body(w.ids[CARD]).splitlines()[-1] == f"unlit-key: {key(w.ids[CARD])}"


def test_a_board_refusal_is_one_warning_and_the_comment_stays_pending():
    w = a_board()

    warnings = posted(w, comment(MISSING))

    assert (warnings, pending(w), w.posts()) == (
        [
            f"board comment {key(MISSING)} on card {MISSING} not posted (attempt 1 of 3), will retry: "
            f"no entity with id {MISSING}",
        ],
        [PendingComment(run_id=RUN_ID, card_id=MISSING, key=key(MISSING), body=body(MISSING), failed_attempts=1)],
        {CARD: [], OTHER_CARD: []},
    )


def test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call():
    w = a_board()
    with w.app.ports.runs.records.hold(OTHER_RUN, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=OTHER_RUN, card_id=w.ids[CARD], key="leftover", body="left over", now=NOW - timedelta(hours=1),
        )

    warnings = posted(w, comment(w.ids[CARD]))

    assert (warnings, w.posts()[CARD], pending(w)) == ([], ["left over", body(w.ids[CARD])], [])
```

`test_a_flush_failing_other_than_on_the_board_propagates` is gone on purpose (see Step 5).

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_run_comment_service.py`
Expected: `4 passed`.

- [ ] **Step 3: See it fail for the right reason, then put it back**

In `test_a_board_refusal_is_one_warning_and_the_comment_stays_pending`, change `failed_attempts=1` to
`failed_attempts=0`. Run the file. Expected: FAIL showing the store's real `failed_attempts=1`. Put it back. Then in
`test_a_leftover_row_...` change `["left over", body(w.ids[CARD])]` to `[body(w.ids[CARD])]`; expected FAIL showing
the board's real `['left over', 'unlit · done · …']`. Put it back; run again: `4 passed`.

- [ ] **Step 4: Remove the map row of the dropped test and fix the count**

In `docs/project/engine-test-map/test_orchestrate.md`, `## Added` table, delete this whole line:

```
| `RC::test_a_flush_failing_other_than_on_the_board_propagates` | any other flush failure propagates, the row pending |
```

In `docs/project/engine-test-map/README.md`, the `## Milestone 5: the files mapped` table, row
`| [test_orchestrate.md](test_orchestrate.md) | ...`, change its last cell from `222` to `220` (the two `## Added`
rows removed by Tasks 1 and 2). Check the new count:

```bash
awk 'NR>780 && /^\| `/{n++} END{print n}' docs/project/engine-test-map/test_orchestrate.md
```

Expected: `220`. (If Task 1's row is not yet removed in your checkout, expect `221` here and fix it with Task 1.)

- [ ] **Step 5: Check**

```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_run_comment_service.py
timeout 300 uv run pytest -q tests/architecture
```

Expected: `4 passed`, none over 1 s; architecture all pass.

- [ ] **Step 6: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/services/test_run_comment_service.py docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -F - <<'EOF'
tests(runs): run_comment runs the real code

The comments go through the real outbox in the store and onto the real board; a board refusal is a comment
on a card the board does not hold.

Deviation from the spec (the code wins): the queued_at == NOW part goes, since PendingComment carries no
queued_at and no runs port reads it.

Dropped: test_a_flush_failing_other_than_on_the_board_propagates: fake-only (no store condition makes pending_comments raise a non-board error; a held write lock does not block a read)

Plan-Hash: <the ## plan_hash of your brief>
EOF
```

---

### Task 3: base_branch and run_settings run the real code

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_base_branch_service.py`
- Modify (rewrite): `tests/modules/runs/application/services/test_run_settings_service.py`

**Interfaces:**
- Consumes: `wired(repository=...)`, `a_repository(branches, profile, *, cut_from)`, `git` (from `wired.py`); `REPO`,
  `SANDBOX` (from `tests/fakes/edges.py`); `BaseBranchService(steps).resolve(repo, requested) -> str`;
  `RunSettingsService(settings).resolve(repo_dir, flags) -> RecordedSettings`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite `test_base_branch_service.py`**

Replace the whole file with:

```python
import subprocess
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import a_repository, git, wired
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.domain.errors import BaseBranchError

NO_DEFAULT = (
    f"no --base-branch given and {REPO} has no default branch to derive (no origin/HEAD, no commits on the"
    " checked-out branch, no `master`); pass --base-branch. Existing branches: "
)


def not_a_branch(name: str, listed: str) -> str:
    return f"--base-branch {name!r} is not a branch of {REPO}; existing branches: {listed}"


def origin_head(branch: str) -> None:
    git(REPO, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{branch}")


def only_main() -> None:
    a_repository()


def trunk_on_origin_head_feature_checked_out() -> None:
    a_repository({"trunk": ["t1"], "feature": ["f1"]})
    git(REPO, "update-ref", "refs/remotes/origin/trunk", "trunk")
    origin_head("trunk")
    git(REPO, "checkout", "-q", "feature")


def trunk_on_the_remote_only() -> None:
    a_repository({"origin/trunk": ["t1"]})
    origin_head("trunk")


def origin_head_to_a_gone_branch() -> None:
    a_repository()
    origin_head("gone")


def master_checked_out() -> None:
    a_repository()
    git(REPO, "branch", "-m", "main", "master")


def master_detached() -> None:
    master_checked_out()
    git(REPO, "checkout", "-q", "--detach", "master")


def unborn() -> None:
    REPO.mkdir()
    git(REPO, "init", "-q", "-b", "main")


def develop_and_feature_detached() -> None:
    a_repository({"develop": ["d1"], "feature": ["f1"]})
    git(REPO, "checkout", "-q", "--detach", "main")
    git(REPO, "branch", "-q", "-D", "main")


def a_plain_folder() -> None:
    REPO.mkdir()


def develop() -> None:
    a_repository({"develop": ["d1"]})


def release_on_the_remote() -> None:
    a_repository({"origin/release": ["r1"]})


def slashed_release_on_the_remote() -> None:
    a_repository({"origin/release/1.2": ["r1"]})


def nothing() -> None:
    return None


def snapshot() -> tuple[int, str, int, str]:
    refs = subprocess.run(
        ["git", "-C", str(REPO), "for-each-ref", "--format=%(refname) %(objectname) %(symref)"],
        capture_output=True, text=True, check=False,
    )
    status = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], capture_output=True, text=True, check=False)
    return refs.returncode, refs.stdout, status.returncode, status.stdout


def resolved(when: tuple[Path, str | None]) -> object:
    service = BaseBranchService(wired(repository=REPO).app.ports.runs.steps)
    try:
        return service.resolve(*when)
    except (BaseBranchError, ValueError) as error:
        return type(error).__name__, str(error)


ROWS = [
    pytest.param(only_main, (REPO, None), "main", id="defaults-to-the-checked-out-main"),
    pytest.param(trunk_on_origin_head_feature_checked_out, (REPO, None), "trunk",
                 id="origin-head-wins-over-the-checked-out-branch"),
    pytest.param(trunk_on_the_remote_only, (REPO, None), "trunk", id="origin-head-on-the-remote-only"),
    pytest.param(origin_head_to_a_gone_branch, (REPO, None), "main", id="dangling-origin-head-falls-back"),
    pytest.param(master_checked_out, (REPO, None), "master", id="master-checked-out"),
    pytest.param(master_detached, (REPO, None), "master", id="master-when-detached"),
    pytest.param(unborn, (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"), id="no-default-on-an-unborn-branch"),
    pytest.param(develop_and_feature_detached, (REPO, None), ("BaseBranchError", NO_DEFAULT + "develop, feature"),
                 id="no-default-lists-the-branches"),
    pytest.param(a_plain_folder, (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"), id="not-a-git-repository"),
    pytest.param(develop, (REPO, "develop"), "develop", id="explicit-local-branch-kept"),
    pytest.param(release_on_the_remote, (REPO, "release"), "release", id="explicit-remote-branch-kept"),
    pytest.param(slashed_release_on_the_remote, (REPO, "release/1.2"), "release/1.2",
                 id="explicit-slashed-branch-kept"),
    pytest.param(develop, (REPO, "master"), ("BaseBranchError", not_a_branch("master", "develop, main")),
                 id="explicit-missing-refused-listing-branches"),
    pytest.param(unborn, (REPO, "master"), ("BaseBranchError", not_a_branch("master", "none")),
                 id="explicit-missing-in-a-repository-with-no-branches"),
    pytest.param(only_main, (REPO, ""), ("BaseBranchError", not_a_branch("", "main")),
                 id="explicit-empty-name-refused"),
    pytest.param(nothing, (Path("repo"), None), ("ValueError", "resolve needs an absolute repo, got PosixPath('repo')"),
                 id="relative-repo-refused"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_resolve(given, when, then, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(SANDBOX))
    given()
    before = snapshot()

    assert (resolved(when), snapshot()) == (then, before)
```

All 16 ids are the old ones; the `calls` column is gone (no own-code fake records probes); the read-only promise is
the `snapshot()` equality.

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_base_branch_service.py`
Expected: `16 passed`.

- [ ] **Step 3: See it fail for the right reason, then put it back**

Change the `then` of `origin-head-wins-over-the-checked-out-branch` from `"trunk"` to `"feature"`; run; expected FAIL
showing the real `'trunk'`. Put it back. Change the `then` of `no-default-lists-the-branches` to
`NO_DEFAULT + "none"`; expected FAIL showing the real `develop, feature`. Put it back; run again: `16 passed`.

- [ ] **Step 4: Rewrite `test_run_settings_service.py`**

Replace the whole file with:

```python
from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import a_repository, wired
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.settings import RecordedSettings, SettingFlags

PROFILE_FILE = REPO / "unlit.toml"
FULL_PROFILE = (
    '[run]\nbase_branch = "develop"\nmax_concurrent = 8\nisolation = "bwrap"\n\n'
    '[verify]\ncommands = ["make check"]\n\n'
    "[harness.timeouts]\nimplement = 3600\n"
)
EIGHT_WIDE = "[run]\nmax_concurrent = 8\n"
INVALID_PROFILE = '[run]\nisolation = "bogus"\n'
INVALID_PROBLEMS = (("run.isolation", "must be one of auto, bwrap, unshare, none"),)
UNREADABLE_PROFILE = "this is not = = toml\n"
UNREADABLE_REASON = "Expected '=' after a key in a key/value pair (at line 1, column 6)"
EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="none",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=1.0,
)


def a_service(profile: str | None) -> RunSettingsService:
    a_repository(profile=profile)
    return RunSettingsService(wired().app.ports.runs.settings)


def test_flags_beat_the_profile_which_beats_the_default():
    flags = SettingFlags(max_concurrent=2, verify=("uv run pytest -q",), max_limit_wait_hours=1.0)

    settings = a_service(FULL_PROFILE).resolve(REPO, flags)

    assert settings == RecordedSettings(
        base_branch="develop",
        max_concurrent=2,
        isolation="bwrap",
        verify=("uv run pytest -q",),
        harness_timeout=None,
        harness_timeouts={"implement": 3600.0},
        specs_dir="docs/superpowers/specs",
        plans_dir="docs/superpowers/plans",
        max_limit_wait_hours=1.0,
    )


def test_a_repository_without_a_profile_resolves_to_flags_and_defaults():
    settings = a_service(None).resolve(REPO, SettingFlags(max_concurrent=3))

    assert settings == RecordedSettings(max_concurrent=3)


def test_the_profile_is_read_once_even_when_every_flag_is_given():
    with pytest.raises(InvalidProfileError):
        a_service(INVALID_PROFILE).resolve(REPO, EVERY_FLAG)
    PROFILE_FILE.write_text(EIGHT_WIDE, encoding="utf-8")

    settings = RunSettingsService(wired().app.ports.runs.settings).resolve(REPO, EVERY_FLAG)

    assert settings.max_concurrent == 2


@pytest.mark.parametrize("profile, refusal, field, value", [
    pytest.param(INVALID_PROFILE, InvalidProfileError, "problems", INVALID_PROBLEMS, id="invalid"),
    pytest.param(UNREADABLE_PROFILE, UnreadableProfileError, "reason", UNREADABLE_REASON, id="unreadable"),
])
def test_an_invalid_or_unreadable_profile_refuses_the_run(profile, refusal, field, value):
    service = a_service(profile)

    with pytest.raises(refusal) as raised:
        service.resolve(REPO, SettingFlags())

    assert (raised.value.path, getattr(raised.value, field)) == (PROFILE_FILE, value)


def test_an_invalid_profile_is_reported_before_a_bad_flag():
    service = a_service(INVALID_PROFILE)

    with pytest.raises(InvalidProfileError) as raised:
        service.resolve(REPO, SettingFlags(max_concurrent=0))

    assert (raised.value.path, raised.value.problems) == (PROFILE_FILE, INVALID_PROBLEMS)


def test_a_bad_flag_is_refused_after_the_profile_is_read():
    service = a_service(None)

    with pytest.raises(ValueError, match="RecordedSettings"):
        service.resolve(REPO, SettingFlags(max_concurrent=0))


def test_a_relative_repository_is_refused_before_the_profile_is_read():
    service = a_service(INVALID_PROFILE)

    with pytest.raises(ValueError, match="absolute") as raised:
        service.resolve(Path("repo"), SettingFlags())

    assert str(raised.value) == "resolve needs an absolute repo_dir, got PosixPath('repo')"
```

Notes for the engineer:
- `test_the_profile_is_read_once_even_when_every_flag_is_given` proves the read happens even when every flag is
  given (an invalid profile still refuses), then that a valid profile's `max_concurrent = 8` loses to the flag's `2`.
  The second `wired()` reuses the existing `REPO` (it only builds one when `REPO` is missing); the file written is the
  working-tree `unlit.toml` the profile reads.
- `test_a_relative_repository_...` uses an invalid profile so that, were the profile read, the test would raise
  `InvalidProfileError` instead of the `ValueError`: that is the real proof of "before the profile is read".
- `test_a_bad_flag_is_refused_after_the_profile_is_read` keeps its name; the read-order half is proved by
  `test_an_invalid_profile_is_reported_before_a_bad_flag`.

- [ ] **Step 5: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_run_settings_service.py`
Expected: `8 passed`.

- [ ] **Step 6: See it fail for the right reason, then put it back**

In `test_flags_beat_the_profile_which_beats_the_default`, change the expected `isolation="bwrap"` to
`isolation="auto"`; run; expected FAIL showing the profile's real `isolation='bwrap'`. Put it back. In
`test_a_relative_repository_...`, change `Path("repo")` to `REPO`; expected FAIL with `InvalidProfileError` raised
(the profile is read). Put it back; run again: `8 passed`.

- [ ] **Step 7: Check**

```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_base_branch_service.py tests/modules/runs/application/services/test_run_settings_service.py
timeout 300 uv run pytest -q tests/architecture
```

Expected: `24 passed`, none over 1 s; architecture all pass. The `BS::test_resolve row <id>` rows of
`docs/project/engine-test-map/test_base_branch.md` stay valid (the ids are unchanged); do not edit that map.

- [ ] **Step 8: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/services/test_base_branch_service.py tests/modules/runs/application/services/test_run_settings_service.py
git commit -F - <<'EOF'
tests(runs): base_branch and run_settings run the real code

Each base-branch row builds its own repository with real git and checks the service changes no ref and no
file; the settings rows read real unlit.toml files through the profile module.

Deviations from the spec (the code wins): the calls columns go, as no own-code fake records probes or reads;
the read-once test proves the read by an invalid profile refusing even with every flag given.

Dropped: none

Plan-Hash: <the ## plan_hash of your brief>
EOF
```

---

### Task 4: subtask_drive runs the real walker

This task is last and its own commit (spec section 7). If the implement step's time runs out before it, stop after
Task 3's commit and report the split: a card for `test_subtask_drive_service.py` alone. Never drop a case to fit.

**Files:**
- Modify (rewrite): `tests/modules/runs/application/services/test_subtask_drive_service.py`
- Modify: `docs/project/engine-test-map/test_cli.md` (one note)

**Interfaces:**
- Consumes: `wired(cards=..., plays=..., directories=...)`, `Wired.drivers(run) -> SubtaskDriveService`,
  `Wired.agent.launches: list[AgentLaunch]` (`AgentLaunch(phase, role, cwd, brief)`), `Wired.fakes.commands.calls:
  list[tuple[list[str], str, dict | None]]`, `a_repository`, `git`, `CardSeed` (from `wired.py`); `Garbles`, `Play`
  (from `tests/fakes/scripted_agent.py`); `DATA`, `REPO` (from `tests/fakes/edges.py`);
  `RunRecords.hold`, `record_run`, `record_story`, `record_subtask`, `latest_checkpoint(card_id)`;
  `RunsBoard.show(card_id, repo_dir=...) -> Card`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite `test_subtask_drive_service.py`**

Replace the whole file with:

```python
import dataclasses
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

STORY, CARD, OTHER = "story one", "card one", "card two"
BRANCHES = {CARD: "m3/task-card-one", OTHER: "m3/task-card-two"}
WORKTREES = {title: worktree_for(REPO, branch) for title, branch in BRANCHES.items()}
GARBLED: Mapping[str, Sequence[Play]] = {"explore": [Garbles("not json")]}
OTHER_DIGEST = "0" * 64
UNRESOLVABLE = {"name": "task", "remove": ["nope"]}


@contextmanager
def a_lane(
    plays: Mapping[str, Sequence[Play]] | None = None, task_edits: dict[str, Any] | None = None,
) -> Iterator[tuple[Wired, Run]]:
    a_repository()
    w = wired(
        cards=[CardSeed(STORY), CardSeed(CARD, parent=STORY), CardSeed(OTHER, parent=STORY)],
        plays=plays,
        directories=[str(path) for path in WORKTREES.values()],
    )
    rows = [
        SubtaskRun(
            card_id=w.ids[title], branch=BRANCHES[title], base_branch="main", status="started",
            worktree_path=WORKTREES[title],
        )
        for title in (CARD, OTHER)
    ]
    story = StoryRun(card_id=w.ids[STORY], title=STORY, level=0, subtasks=rows)
    run = a_run([story], config=RunConfig(task_edits=task_edits)).model_copy(update={"repo_dir": REPO})
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run.id, ()):
        records.record_run(run)
        records.record_story(story)
        for row in rows:
            records.record_subtask(story.card_id, row)
        yield w, run


def drive(
    w: Wired,
    run: Run,
    driver: SubtaskDriver,
    stop: StopSignal,
    *,
    title: str = CARD,
    commands: Sequence[str] = ("true",),
    allow_no_verification: bool = False,
    resume_from: RunCheckpoint | None = None,
) -> SubtaskDrive:
    board = w.app.ports.runs.board
    return driver.drive(
        card=board.show(w.ids[title], repo_dir=REPO),
        parent=board.show(w.ids[STORY], repo_dir=REPO),
        subtask=next(row for row in run.stories[0].subtasks if row.card_id == w.ids[title]),
        repo_dir=REPO,
        commands=commands,
        allow_no_verification=allow_no_verification,
        stop=stop,
        resume_from=resume_from,
    )


def a_triggered_stop() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


def parked(w: Wired, run: Run) -> RunCheckpoint:
    drive(w, run, w.drivers(run), a_triggered_stop())
    saved = w.app.ports.runs.records.latest_checkpoint(w.ids[CARD])
    assert saved is not None
    return saved


@pytest.mark.parametrize("commands, allow, ran", [
    pytest.param(("true",), False, [(["true"], str(WORKTREES[CARD]))], id="with-suite"),
    pytest.param((), True, [], id="opted-out"),
])
def test_the_drive_walks_task_with_the_gate_parameters(commands, allow, ran):
    with a_lane() as (w, run):
        drove = drive(w, run, w.drivers(run), StopSignal(), commands=commands, allow_no_verification=allow)

    assert (drove.status, [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]) == ("done", ran)


def test_the_walk_s_drive_comes_back_unchanged():
    with a_lane(GARBLED) as (w, run):
        drove = drive(w, run, w.drivers(run), StopSignal())

    result = DATA / "unlit" / "runs" / run.id / w.ids[CARD] / "explore.2" / "result.json"
    assert (dataclasses.replace(drove, results={}), list(drove.results)) == (
        SubtaskDrive(
            "escalated", failed_phase="explore",
            detail=f"{result} is not valid JSON: Expecting value: line 1 column 1 (char 0)",
        ),
        ["worktree"],
    )


@pytest.mark.parametrize("triggered", [
    pytest.param(False, id="untriggered"),
    pytest.param(True, id="triggered"),
])
def test_the_stop_handed_to_the_walk_is_the_one_given(triggered):
    stop = a_triggered_stop() if triggered else StopSignal()

    with a_lane(GARBLED) as (w, run):
        drove = drive(w, run, w.drivers(run), stop)

    assert (drove.status, bool(w.agent.launches), stop.triggered) == (
        ("stopped", False, True) if triggered else ("escalated", True, False)
    )


def test_two_drives_each_hand_their_own_stop():
    first, second = a_triggered_stop(), StopSignal()

    with a_lane(GARBLED) as (w, run):
        driver = w.drivers(run)
        first_drive = drive(w, run, driver, first)
        launched_by_first = len(w.agent.launches)
        second_drive = drive(w, run, driver, second)

    assert (first_drive.status, launched_by_first, second_drive.status, len(w.agent.launches), second.triggered) == (
        "stopped", 0, "escalated", 2, False,
    )


@pytest.mark.parametrize("saved, resumed_at", [
    pytest.param(True, "worktree", id="checkpoint"),
    pytest.param(False, None, id="none"),
])
def test_a_checkpoint_reaches_the_walk_beside_the_stop(saved, resumed_at):
    stop = StopSignal()

    with a_lane(GARBLED) as (w, run):
        resume_from = None
        if saved:
            resume_from = parked(w, run)
            git(REPO, "worktree", "add", "-q", "-b", BRANCHES[CARD], str(WORKTREES[CARD]), "main")
        drove = drive(w, run, w.drivers(run), stop, resume_from=resume_from)

    assert (drove.resumed_at, drove.status, stop.triggered) == (resumed_at, "escalated", False)


def test_two_subtasks_each_walk_their_own_row_and_card():
    with a_lane(GARBLED) as (w, run):
        driver, stop = w.drivers(run), StopSignal()
        drive(w, run, driver, stop)
        drive(w, run, driver, stop, title=OTHER)

    assert [(launch.cwd, launch.brief.parent.parent.name) for launch in w.agent.launches] == [
        (WORKTREES[CARD], w.ids[CARD]), (WORKTREES[CARD], w.ids[CARD]),
        (WORKTREES[OTHER], w.ids[OTHER]), (WORKTREES[OTHER], w.ids[OTHER]),
    ]


def a_resume_saved_under_another_digest(w: Wired, run: Run) -> RunCheckpoint | None:
    return dataclasses.replace(parked(w, run), digest=OTHER_DIGEST)


def no_resume(w: Wired, run: Run) -> RunCheckpoint | None:
    return None


@pytest.mark.parametrize("task_edits, resume, raised, message", [
    pytest.param(None, a_resume_saved_under_another_digest, CheckpointMismatchError,
                 rf"was saved under digest {OTHER_DIGEST}, but workflow 'task' has digest", id="checkpoint-mismatch"),
    pytest.param(UNRESOLVABLE, no_resume, SubtaskWalkError, "the run's recorded flow no longer resolves",
                 id="walk-refused"),
])
def test_a_walk_failure_propagates_as_the_same_object(
    task_edits: dict[str, Any] | None,
    resume: Callable[[Wired, Run], RunCheckpoint | None],
    raised: type[Exception],
    message: str,
):
    with a_lane(task_edits=task_edits) as (w, run):
        resume_from = resume(w, run)
        with pytest.raises(raised, match=message):
            drive(w, run, w.drivers(run), StopSignal(), resume_from=resume_from)

    assert w.agent.launches == []
```

Notes for the engineer:
- `a_lane` is a context manager that holds the run once for the whole test: the run's rows are recorded and every
  drive (and `latest_checkpoint`, which reads only inside a hold) runs inside that one hold. Do not open a hold per
  drive: each hold's release costs about 0.28 s in the runstore (`db_run_holds.release`), which doubled the file's
  time in the plan's trial run.
- `[checkpoint]` adds the card's worktree by hand before the resume: a checkpoint parked before `worktree` is resumed
  only when its worktree exists (else the walk declines it, warns, and starts over with `resumed_at is None`).
- The brief of every launch lives at `<DATA>/unlit/runs/<run id>/<card id>/<phase>.<n>/...`, so
  `launch.brief.parent.parent.name` is the card id the walk briefed.
- `test_a_walk_failure_propagates_as_the_same_object` keeps its name; the identity check goes (a real refusal is a new
  object); the test asserts type, message and that no agent launched.

- [ ] **Step 2: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_subtask_drive_service.py`
Expected: `11 passed`.

- [ ] **Step 3: See it fail for the right reason, then put it back**

In `test_the_drive_walks_task_with_the_gate_parameters[opted-out]`, change `allow` from `True` to `False` in its
`pytest.param`; run; expected FAIL showing the real `('escalated', [])` (the explore verification gate refuses an
empty suite). Put it back. In `[checkpoint]`, delete the `git(REPO, "worktree", "add", ...)` line; expected FAIL
showing `resumed_at` `None` (the resume declined). Put it back. In `test_the_stop_handed_to_the_walk_is_the_one_given`
change the triggered expectation to `("escalated", True, True)`; expected FAIL showing the real `('stopped', False,
True)`. Put it back; run again: `11 passed`.

- [ ] **Step 4: Retarget the map note of the dropped row**

In `docs/project/engine-test-map/test_cli.md`, the row that starts
`| \`test_drive_subtask_async_lets_an_engine_error_out:1909\` | reshaped |`, replace its last cell
`row \`runtime-error\`` with:

```
rows `checkpoint-mismatch`, `walk-refused`: the real walker's errors come out of the drive; an arbitrary engine exception has no edge that raises it through the real walker
```

so the whole row reads:

```
| `test_drive_subtask_async_lets_an_engine_error_out:1909` | reshaped | `KD::test_a_walk_failure_propagates_as_the_same_object` | rows `checkpoint-mismatch`, `walk-refused`: the real walker's errors come out of the drive; an arbitrary engine exception has no edge that raises it through the real walker |
```

Leave the `## Added` row `KD::test_a_walk_failure_propagates_as_the_same_object | rows checkpoint-mismatch,
walk-refused` as it is (still true).

- [ ] **Step 5: Check speed and ids**

```bash
timeout 600 uv run pytest -q --durations=15 tests/modules/runs/application/services/test_subtask_drive_service.py
F="tests/modules/runs/application/services/test_plan_record_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py tests/modules/runs/application/services/test_run_comment_service.py tests/modules/runs/application/services/test_base_branch_service.py tests/modules/runs/application/services/test_run_settings_service.py tests/modules/runs/application/services/test_subtask_drive_service.py"
uv run pytest --collect-only -q $F > /tmp/rc54-after.txt
diff /tmp/rc54-before.txt /tmp/rc54-after.txt
timeout 300 uv run pytest -q tests/architecture
grep -rlw "FakeRunRecords\|FakeWorkflowSteps\|FakeOutboxRecords\|FakeRunsBoard\|FakeRunSettings\|FakeSubtaskWalker\|FakeClock" tests/modules/runs/application/services/test_plan_record_service.py tests/modules/runs/application/services/test_repository_upkeep_service.py tests/modules/runs/application/services/test_run_comment_service.py tests/modules/runs/application/services/test_base_branch_service.py tests/modules/runs/application/services/test_run_settings_service.py tests/modules/runs/application/services/test_subtask_drive_service.py
```

Expected: `11 passed`; none over 1 s. In the plan's trial run the two `done` walks took about 0.85 s each and the
others 0.35 to 0.6 s, so the file averages about 0.5 s: over the 150 ms line, to be named in the report with where
the time goes (one hold release, about 0.28 s, per test; a full `task` walk, about 0.45 s, for the two `done` rows;
the repository copy and three CLI card seeds for the rest). A test over 1 s is fixed first by checking it opens only
`a_lane`'s one hold. The `diff` shows exactly these five lines gone
(the `<` lines), and the summary line `53` → `48`:

```
tests/modules/runs/application/services/test_repository_upkeep_service.py::test_a_failed_or_busy_refresh_propagates[a busy lock propagates]
tests/modules/runs/application/services/test_repository_upkeep_service.py::test_a_failure_that_is_not_the_boards_propagates
tests/modules/runs/application/services/test_run_comment_service.py::test_a_flush_failing_other_than_on_the_board_propagates
tests/modules/runs/application/services/test_subtask_drive_service.py::test_a_walk_failure_propagates_as_the_same_object[journal-busy]
tests/modules/runs/application/services/test_subtask_drive_service.py::test_a_walk_failure_propagates_as_the_same_object[runtime-error]
```

The `grep` prints nothing (no own-code fake left in the six files). Do not delete any fake: each still has other
users (spec 3.5).

- [ ] **Step 6: Gates and commit**

```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
git add tests/modules/runs/application/services/test_subtask_drive_service.py docs/project/engine-test-map/test_cli.md
git commit -F - <<'EOF'
tests(runs): subtask_drive runs the real walker

Each drive walks the real task workflow through the wired walker, in a real worktree, with the scripted agent:
a stop before the drive, a garbled explore result, or a walk to done with the suite `true`.

Deviations from the spec (the code wins): the suite is `true`, not `pytest` (the tier may not import
CommandResult; wired's runner passes `true`); the run is recorded through app.ports.runs.records, not RunSeed,
since its rows need the card ids wired mints; the escalation is a garbled explore result, not Ends(...), which
needs a harness Outcome; the identity checks go, as a real refusal is a new object.

Dropped: test_a_walk_failure_propagates_as_the_same_object[journal-busy]: moved to tests/acceptance/test_composition.py::test_a_busy_journal_crosses_the_walker_as_the_stores_refusal (the store's busy retry sleeps for real; no edge reaches it)
Dropped: test_a_walk_failure_propagates_as_the_same_object[runtime-error]: fake-only

Plan-Hash: <the ## plan_hash of your brief>
EOF
```

## Report (after Task 4)

State, for the run's report: the five `Dropped:` ids with their reasons; the nine deviations of "Where the code and
the spec disagree"; the `--durations` lines of any test over 1 s and of every file averaging over 150 ms; and, if
Task 4 was split off, that split.

In the plan's trial run (all six files as written here, 48 passed, `ruff check` clean): no test over 1 s; three files
average over 150 ms, each from the runstore's hold release (about 0.28 s per hold, `db_run_holds.release`), which is
outside this card: `test_plan_record_service.py` about 0.30 s (the `RunSeed` hold and the plan's hold),
`test_run_comment_service.py` about 0.45 s (the two `RunSeed` holds and the enqueue and post holds),
`test_subtask_drive_service.py` about 0.5 s (one hold, plus a real walk). `test_repository_upkeep_service.py` about
0.11 s, `test_base_branch_service.py` about 0.02 s, `test_run_settings_service.py` about 0.01 s. Report the numbers
your own run gives.
<!-- task-pipeline: validated -->
