# 2.3 runs: the run records adapter, held to the store's schema — design spec

Card: `946f3e9b` "2.3 runs: the run records adapter, held to the store's schema" (Plan-Key
`bootstrap-untangle/records-move`), kind refactor. Blocked by `7f5500cf` (2.2, the outbox adapter), which is merged
into this branch (`1fbdfa93`).

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (commit `c9aa55b4`). Read it with
`git show docs/bootstrap-untangle-spec:docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`. It is not in
this worktree. Line numbers below refer to that file.

Parent plan: `docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, task `records-move` (lines
168-181), and "Rules that bind every task" (lines 66-79).

**Where the card and the parent plan differ, the card is right.** The plan's task lists rows for `hold`, `adopt`,
`hand_off`, `set_holder`, `release_handed_off`, `took_over`, `controlled` and `controlled_async`. The card moves those
to the next two cards. This card has only the two schema tests, `locate`, and one call before any `locate`.

## 1. What it delivers

`RunstoreRunRecords`, the adapter that implements `runs`' port `RunRecords` over `runstore`'s controller, moves from
`unlit/bootstrap/` to `unlit/modules/runs/adapters/`. Its body stays exactly the same. A new unit test file in
`tests/modules/runs/adapters/` holds the adapter's first rows, and also a gate test that fails when the run records of
`runs` and of `runstore` drift apart.

Inherited requirements:

- `R-MOVED` (parent spec line 46): the class lives in `unlit/modules/runs/adapters/`, with no change other than its
  imports. The file's imports are already absolute and name no `bootstrap` module, so the file does not change at all.
- `R-TWINS` (parent spec line 45): the run records of `runs` and of `runstore` cannot drift unseen. A gate test fails
  when a field, a constraint or a default differs, and when a full run does not survive the store and back.
- `R-TESTS` (parent spec line 49): the adapter has a unit test in `tests/modules/runs/adapters/`. This card writes the
  rows of `locate` and of the "no repository located" error. The next two cards add the rest (§7).
- Parent spec D1 (lines 136-177): two record sets, one in each module. The schema test and the round trip are what
  hold them together ("They are held together by two tests (5.3)", line 172).
- Parent spec §5.3 (lines 316-334): `git mv` to `unlit/modules/runs/adapters/` under the same name, the only other
  change is the import in `bootstrap/app.py`. The test file holds the two record-set tests, described at lines
  327-334.
- Parent spec §5.4 (lines 352-355): the two `workflow` tests import `Run` from `unlit.bootstrap.ports` and build the
  story and the subtask from one validated `Run`, then record the same three rows with the same values.
- Parent spec D5 (lines 241-253): the unit test hands the adapter a small private class, written in the test file. The
  class answers a `Result` from `runstore`'s contract and keeps the commands it was sent. The test imports neither
  `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`.
- Parent spec §8 (lines 426-441): nothing a user or another program can observe changes.

## 2. Observable behavior that must not change

Every answer, error and command of the class stays the same (card, "Behaviour that must not change"). Today's code,
`unlit/bootstrap/runstore_run_records.py`, is the reference. The rows this card pins:

| Port call | State before | Command sent | Controller answers | Port answers |
|---|---|---|---|---|
| `locate(repo_dir)` | any | `LocateRepo(repo_dir)` | `RepoLocated(root)` | returns `root`; later calls send `root` as their `repo_dir` |
| `locate(repo_dir)` | any | `LocateRepo(repo_dir)` | `ReadRefused(kind, message)` | raises `RecordsRefusedError` with `.kind == kind`, `.message == message`; no root is kept |
| `set_holder(run_id, token, pid)` | no `locate` answered | nothing | — | raises `RecordsRefusedError` with `.kind == "RepoDirError"` and `.message == "no repository was located before the run's records were used"` |

The message is the module constant `_NOT_LOCATED` (`runstore_run_records.py:71`); the check is `_located()`
(`runstore_run_records.py:265-268`). `set_holder` (`runstore_run_records.py:180-181`) is the case to use because it
calls `_located()` at once. `hold()` and `adopt()` are lazy context managers: their `_located()` fires on `with`
entry, not on the call.

The composition is the same afterwards: `unlit/bootstrap/app.py` still wires `records=RunstoreRunRecords(runstore)`
(today line 774). Only the module that the import line names changes.

The two record sets: today all nine pairs give the same `model_json_schema()` once every `description` key is dropped
(explore finding). This card adds no difference and fixes none.

## 3. Changes

1. Run `uv run xarch where unlit/modules/runs/adapters/runstore_run_records.py` and
   `uv run xarch where tests/modules/runs/adapters/test_runstore_run_records.py` first. The first says: `adapters/` of
   module `runs`, may import its own `domain/` and any module's `contract/`, tested by the second path in the unit tier.
2. `git mv unlit/bootstrap/runstore_run_records.py unlit/modules/runs/adapters/runstore_run_records.py`. The content
   stays byte for byte the same (305 moved lines, not counted).
3. `unlit/bootstrap/app.py`: delete line 27 `from unlit.bootstrap.runstore_run_records import RunstoreRunRecords`. Add
   `from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords` in its isort position, right after
   `from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords` (today line 120).
   `uv run ruff check` must accept the order.
4. New `tests/modules/runs/adapters/test_runstore_run_records.py`, about 115 lines, written first (§4.1).
5. `tests/modules/workflow/application/task_walk.py` and
   `tests/modules/workflow/application/services/test_agent_runner.py` (about +22, −9): §4.2.

Nothing else in `unlit/`, `tests/` or `architecture/` names the old module (explore finding: a grep finds only
`app.py`, `task_walk.py` and `test_agent_runner.py`).

## 4. Tests

### 4.1 New: `tests/modules/runs/adapters/test_runstore_run_records.py`, unit tier

Why the unit tier: every test here runs pure code, with no store, disk or process. The adapter tests check one
adapter's translation against a stub of the provider's controller, the unit tier's litmus for an adapter (parent spec
D5, lines 248-250), and `xarch where` names this exact file as the adapter's unit test. The two record-set tests
validate and dump pydantic models of two contracts in memory. The file starts with a module docstring that begins
`Unit:` and states the contract, as `tests/modules/runs/adapters/test_runstore_outbox_records.py:1-2` does.

Imports: the adapter from `unlit.modules.runs.adapters.runstore_run_records`; `RecordsRefusedError` from
`unlit.modules.runs.domain.errors`; the `runs` records from `unlit.modules.runs.contract`; the `runstore` records and
the commands and results (`LocateRepo`, `RepoLocated`, `ReadRefused`, `SetLeaseHolder`) from
`unlit.modules.runstore.contract`. Both contracts export all nine record names (explore finding). Import the two
contracts as modules (for example `import unlit.modules.runs.contract as runs` and
`import unlit.modules.runstore.contract as store`) so the parametrized test can take the class by name with
`getattr`.

The stub: a private class `_Answering` in the test file, as in `test_runstore_outbox_records.py`. It is built with the
`Result` to answer and keeps a list `asked` of every command it receives. It has `locate_repo` and
`set_lease_holder`, each appending its command and returning the given result. It is handed to the adapter typed as
`Any`.

| # | Test | Proves |
|---|---|---|
| 1 | `test_each_record_has_the_schema_the_store_validates`, parametrized over the nine names `Attempt`, `CheckConfig`, `Dispatch`, `HarnessAssignment`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun` | For each name, the class of `unlit.modules.runs.contract` and the class of `unlit.modules.runstore.contract` give the same `model_json_schema()` once every `description` key is dropped, at every depth of the nested dicts and lists. A private helper does the drop recursively. It drops only keys named `description`, so a field named `description` in `properties` would still be compared (no record has one today). |
| 2 | `test_a_full_run_survives_the_store_and_back` | A `runs` `Run` with every field of every level at a value that is not its default (§4.1.1) is dumped with `model_dump(mode="json")`, validated as `runstore`'s `Run`, dumped with `model_dump(mode="json")`, and validated as `runs`' `Run`. The result equals the original. The names of the `step` table of `config.task_edits` come back in the original order, which is not alphabetical: assert `list(back.config.task_edits["step"]) == [...]` as well as equality. |
| 3 | `test_a_located_repository_is_the_store_root` | `RepoLocated(root)` with `root != repo_dir`: `locate(repo_dir)` returns `root`, and the command sent is `LocateRepo(repo_dir)`. Then `set_holder("run-1", "token", 42)` sends `SetLeaseHolder(root, "run-1", "token", 42)`: the kept root, not `repo_dir`. Assert `(answer, runstore.asked) == (root, [LocateRepo(repo_dir), SetLeaseHolder(root, ...)])`. |
| 4 | `test_a_refused_locate_raises_the_store_refusal` | `ReadRefused("RepoDirError", "not a repository")` raises `RecordsRefusedError` with that `kind` and `message`; `runstore.asked == [LocateRepo(repo_dir)]`. |
| 5 | `test_a_call_before_any_locate_is_refused_with_nothing_sent` | A fresh adapter: `set_holder(...)` raises `RecordsRefusedError` with `kind == "RepoDirError"` and `message == "no repository was located before the run's records were used"`; `runstore.asked == []`. |

The `set_lease_holder` stub returns whatever result the stub holds; `set_holder` ignores it
(`runstore_run_records.py:181`). Test 3 uses one stub whose result is `RepoLocated(root)` for both calls; that is
enough.

Review focus added to the owning test:

- A refused `locate` keeps no root: after test 4's refusal, a `set_holder` call raises the `RepoDirError` of test 5 and
  sends nothing more. Add this to test 4 (two asserts) or as test 6
  `test_a_refused_locate_leaves_no_repository_located`.

#### 4.1.1 The full run of test 2

Read the fields from `unlit/modules/runs/domain/models.py` (`Dispatch` 67, `Attempt` 80, `PhaseRun` 94, `SubtaskRun`
108, `StoryRun` 119, `HarnessAssignment` 130, `CheckConfig` 137, `RunConfig` 153, `Run` 208). Every field, including
each optional one, gets a value that is not its default:

- `Run`: `id`, `workflow`, `repo_dir`, `base_branch`, `branch_prefix`, `status` (not `"pending"`), `started_at` (a
  timezone-aware `datetime`), `config`, `milestone_id`, and `stories` with one story.
- `StoryRun`: `card_id`, `title`, `level` (not 0), `status`, `tip_branch`, and `subtasks` with one subtask.
- `SubtaskRun`: `card_id`, `branch`, `base_branch`, `status`, `worktree_path`, and `phases` with one phase.
- `PhaseRun`: `name`, `kind` (`"deterministic"` or `"agent"`), `status`, `started_at`, `ended_at`, `detail`, and
  `attempts` with one attempt.
- `Attempt`: `n`, `dispatch`, `status` (not `"started"`), `exit_code`, `duration`, `prompt_path`, `result_path`,
  `stdout_path`.
- `Dispatch`: `harness`, `model`, `role`, `cwd`, `prompt_path`, `result_path`, `timeout` (not `1800.0`).
- `RunConfig`: `max_concurrent_stories` (not 4), `dry_run=True`, `launcher` (not `"direct"`), `harness_map` with one
  `HarnessAssignment`, `story_id`, `verify` (non-empty), `allow_no_verification=True`, `isolation_warning`,
  `harness_timeout`, `harness_timeouts` (non-empty), `max_limit_wait_hours` (not 5.0), `check` (a `CheckConfig` with
  `commands`, `max_fixes` not 2, and a non-empty `protected`), and `task_edits` whose `step` table holds two tables
  whose names are not in alphabetical order (for example `{"step": {"verify": {...}, "explore": {...}}}`).

No value uses the clock: datetimes are constants. Paths are plain `Path` constants; nothing is written to disk.

### 4.2 Edited: the two `workflow` integration tests

`tests/modules/workflow/application/task_walk.py:33` and
`tests/modules/workflow/application/services/test_agent_runner.py:18` import `Run, StoryRun, SubtaskRun` from
`unlit.bootstrap.runstore_run_records`. That module no longer exists, and an integration test may not import another
module, so (parent spec §5.4, lines 352-355):

- Replace the import with `from unlit.bootstrap.ports import Run` (`ports.py:39` imports it from
  `unlit.modules.runs.contract`; `ports.py` has no `__all__`). `StoryRun` and `SubtaskRun` are no longer imported.
- At each call site (`task_walk.py:334-336` in `headed()`, `test_agent_runner.py:338-341` in `_recorded()`), build one
  `run = Run.model_validate({...})` with the same run fields as today and `"stories": [{...story fields...,
  "subtasks": [{...subtask fields...}]}]`, then `story = run.stories[0]` and `subtask = story.subtasks[0]`. Call
  `record_run(run)`, `record_story(story)`, `record_subtask(<story id>, subtask)` with the same story id as today.
  Paths in the dict may stay `Path` values; `model_validate` accepts them.
- The values are today's: `task_walk.py` — run `id=run_id, workflow="task", repo_dir=REPO, base_branch=BASE,
  branch_prefix="m1"`; story `card_id=STORY, title=CARD.title, level=0`; subtask `card_id=CARD_ID, branch=BRANCH,
  base_branch=BASE, worktree_path=WT`. `test_agent_runner.py` — the same with `SOURCE_RUN`, `source.story`,
  `"A story"`, `source.card`.

Why the rows and events stay the same although the run now holds its story and the story its subtask: the store
writes the run "without its `stories`" and the story "without its `subtasks`", in both the journal payload and the row
(`unlit/modules/runstore/adapters/db_run_store.py:323-350`, `db_run_rows.py:25` and `58-59`). These two files stay in
the integration tier; no assertion changes.

### 4.3 Existing tests

The integration tests of `runs` run the adapter over the real store. They are not edited and must stay green (card).
No existing assertion changes; one that turns red is a mistake to find.

## 5. Error paths

- A refused `locate` surfaces as `RecordsRefusedError(kind, message)`, with `str(error) == f"{kind}: {message}"`
  (`runs/domain/errors.py`). Test 4.
- A call that needs a repository before any answered `locate` raises `RecordsRefusedError("RepoDirError",
  _NOT_LOCATED)` and sends nothing. Test 5 and the review-focus row.
- A drift between the two record sets fails test 1 (schema, type, constraint, default, `extra`) or test 2 (validator
  and serializer, step order).
- Exceptions from the controller are not caught. This is unchanged and not tested here; the adapter has no code for it.

## 6. Constraints (verbatim from the card and the parent plan's rules)

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only: what a caller can rely on, not history
  or implementation.
- Tests run real code; only an edge (child process, git, clock, sleep, random id) is faked. Nothing is added to
  `tests/fakes/`.
- Never loosen a guard, a gate, the profile or an existing test. Do not touch `architecture/unlit/unlit.yaml`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml` or `tests/recordings/`.
- Run `uv run xarch where <path>` before you create or move a file. Move with `git mv`.
- Temporary files only through `tempfile` or `tmp_path` (none are needed here).
- When a stop condition is met, or a change would pass 300 changed lines (`git diff -M --numstat`), stop and say so.
  Estimate: about 150 counted lines, plus 305 moved lines that are not counted.

**Stop condition (card):** if test 1 finds a difference between the two sets that this card did not make, stop and
report which record and which field. Do not edit either set to make it pass.

## 7. Out of scope

- The unit tests of every other method of the adapter (`hold`, `adopt`, `hand_off`, `release_handed_off`,
  `took_over`, `controlled`, `controlled_async`, the `record_*` methods, `load_run`, the checkpoints, `live_claim`,
  `live_lease`, `checkpoint_cards`, `request_control`): the next two cards add them to the same file (parent plan
  `records-rows`, lines 183-191, and the card that takes the plan's remaining `records-move` rows).
- Any change to either record set, to `kernel/logic/step_order.py`, to the port `RunRecords` or to `runstore`'s
  contract.
- The other moved adapters (`HarnessIsolationProbe`, `HarnessRunDetacher`, `WorkflowControllerSteps`,
  `WorkflowSubtaskWalker`): stage S3. `RunstoreOutboxRecords`: card 2.2, done.
- `bootstrap/`'s final shape, the board adapter (`R-BOARD`), the statuses adapter (`R-STATUSES`), the ADR and docs.
- Narrowing the door `unlit.bootstrap.ports` gives the `workflow` tests to `Run` (parent spec §12, question 4).
