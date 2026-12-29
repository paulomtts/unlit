STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

---

# 2.3 runs: the run records adapter, held to the store's schema Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `RunstoreRunRecords` unchanged from `unlit/bootstrap/` to `unlit/modules/runs/adapters/`, give it its first unit rows (`locate` and the "no repository located" refusal), and add the gate tests that hold the `runs` and `runstore` run records together.

**Architecture:** A pure `git mv`; only the importers change (`bootstrap/app.py` and two `workflow` integration tests, which now take `Run` from `unlit.bootstrap.ports` and build story and subtask from one validated `Run`). One new unit-tier test file holds a private stub controller `_Answering`, the adapter rows, a parametrized schema comparison over nine record classes, and a full-run round trip through the store's `Run`.

**Tech Stack:** Python 3.13, pydantic v2, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/2-3-runs-the-run-946f3e9b.md` (prepended above).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4` and never a whole folder (`tests/`, `tests/modules`); run only the test files named in the steps, plus `uv run ruff check` and `uv run xarch check --strict`. The run's verify step runs the full gate.
- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only: what a caller can rely on, not history or implementation.
- Tests run real code; only an edge (child process, git, clock, sleep, random id) is faked. Nothing is added to `tests/fakes/`.
- Never loosen a guard, a gate, the profile or an existing test. Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` or `tests/recordings/`.
- Run `uv run xarch where <path>` before you create or move a file. Move with `git mv`.
- Temporary files only through `tempfile` or `tmp_path` (none are needed here).
- When a stop condition is met, or a change would pass 300 changed lines (`git diff -M --numstat`), stop and say so. Estimate: about 150 counted lines, plus 305 moved lines that are not counted.
- Stop condition (card): if test 1 finds a difference between the two sets that this card did not make, stop and report which record and which field. Do not edit either set to make it pass.
- The moved file `unlit/modules/runs/adapters/runstore_run_records.py` stays byte for byte the same as `unlit/bootstrap/runstore_run_records.py`.
- Hand commits need the `Plan-Hash` trailer of this plan's docs commit: read it with `git log -1 --format=%B -- docs/superpowers/plans/2-3-runs-the-run-946f3e9b.md` and copy the `Plan-Hash: ...` line into each commit message.

## Review Focus

1. A refused `locate` leaves no root behind: a later `set_holder` raises the `RepoDirError` refusal and sends nothing more. Pinned by `test_a_refused_locate_leaves_no_repository_located` (Task 1).
2. A second `locate` replaces the kept root: the store root of the last answered `locate` is the one later commands carry (adapter docstring: "the last `locate` answered"). Pinned by `test_a_later_locate_replaces_the_root` (Task 1).
3. The store keeps JSON with sorted keys: the `step` table order of `task_edits` must survive a sorted-key JSON trip, not only an in-memory dump. Pinned by test 2 passing each dump through `json.dumps(..., sort_keys=True)` (Task 2).
4. A schema difference hidden in a nested `$defs` entry or inside a list (`anyOf`, `prefixItems`) must still be caught: the description drop recurses into dicts and lists and drops nothing else. Pinned by `test_only_description_keys_are_dropped_at_every_depth` (Task 2).
5. The workflow tests' recorded rows stay the same although the run now carries its story and the story its subtask: the existing assertions of `task_walk.py` users and `test_agent_runner.py` stay green unedited (Task 1, Step 8).

---

### Task 1: Move the adapter, rewire its importers, and pin `locate`

**Files:**
- Move: `unlit/bootstrap/runstore_run_records.py` → `unlit/modules/runs/adapters/runstore_run_records.py` (no content change)
- Modify: `unlit/bootstrap/app.py:27` (delete) and `unlit/bootstrap/app.py:120` (add after)
- Modify: `tests/modules/workflow/application/task_walk.py:33` and `:329-336`
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py:18` and `:333-341`
- Create: `tests/modules/runs/adapters/test_runstore_run_records.py`

**Interfaces:**
- Consumes: `RunstoreRunRecords(runstore)` with `locate(repo_dir: Path) -> Path` and `set_holder(run_id: str, token: str, pid: int) -> None` (unchanged code); `LocateRepo(repo_dir)`, `RepoLocated(root)`, `ReadRefused(kind, message)`, `SetLeaseHolder(repo_dir, run_id, token, pid)` from `unlit.modules.runstore.contract`; `RecordsRefusedError` (`.kind`, `.message`) from `unlit.modules.runs.domain.errors`.
- Produces: the module `unlit.modules.runs.adapters.runstore_run_records` exporting `RunstoreRunRecords`; the test file with the private stub `_Answering(result)` (attribute `asked: list[object]`, methods `locate_repo`, `set_lease_holder`) and constants `REPO_DIR`, `ROOT`, `NOT_LOCATED` that Task 2 appends to.

- [ ] **Step 1: Check the target paths**

Run:
```bash
uv run xarch where unlit/modules/runs/adapters/runstore_run_records.py
uv run xarch where tests/modules/runs/adapters/test_runstore_run_records.py
```
Expected: the first says `part: adapters/ in module 'runs'` and `tested by: unit tier: tests/modules/runs/adapters/test_runstore_run_records.py`; the second says `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/runs/adapters/test_runstore_run_records.py`:

```python
"""Unit: `RunstoreRunRecords` sends the store root of the last answered `locate` with every command that needs a
repository, raises a store refusal as `RecordsRefusedError` with the store's kind and message, and refuses a call that
needs a repository before any answered `locate` with nothing sent. The run records of `runs` and of `runstore` have the
same schema and a full run survives the store and back."""
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated, SetLeaseHolder

REPO_DIR = Path("checkout/sub")
ROOT = Path("/home/dev/checkout")
NOT_LOCATED = "no repository was located before the run's records were used"


class _Answering:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.asked: list[object] = []

    def locate_repo(self, cmd: LocateRepo) -> Any:
        self.asked.append(cmd)
        return self.result

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Any:
        self.asked.append(cmd)
        return self.result


def test_a_located_repository_is_the_store_root():
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)

    answer = records.locate(REPO_DIR)
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked) == (ROOT, [LocateRepo(REPO_DIR), SetLeaseHolder(ROOT, "run-1", "token", 42)])


def test_a_later_locate_replaces_the_root():
    other = Path("/home/dev/other")
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)
    records.locate(REPO_DIR)
    runstore.result = RepoLocated(other)

    answer = records.locate(Path("other"))
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked[-1]) == (other, SetLeaseHolder(other, "run-1", "token", 42))


def test_a_refused_locate_raises_the_store_refusal():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).locate(REPO_DIR)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", "not a repository", [LocateRepo(REPO_DIR)])


def test_a_refused_locate_leaves_no_repository_located():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))
    records = RunstoreRunRecords(runstore)
    with pytest.raises(RecordsRefusedError):
        records.locate(REPO_DIR)

    with pytest.raises(RecordsRefusedError) as raised:
        records.set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", NOT_LOCATED, [LocateRepo(REPO_DIR)])


def test_a_call_before_any_locate_is_refused_with_nothing_sent():
    runstore = _Answering(RepoLocated(ROOT))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == ("RepoDirError", NOT_LOCATED, [])
```

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.runstore_run_records'`.

- [ ] **Step 4: Move the adapter**

Run:
```bash
git mv unlit/bootstrap/runstore_run_records.py unlit/modules/runs/adapters/runstore_run_records.py
```
Do not edit the moved file.

- [ ] **Step 5: Rewire `unlit/bootstrap/app.py`**

Delete line 27:
```python
from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
```
and add, right after the line `from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords` (today line 120, line 119 after the deletion):
```python
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
```
The wiring `records=RunstoreRunRecords(runstore)` stays as it is.

- [ ] **Step 6: Rewire `tests/modules/workflow/application/task_walk.py`**

Replace line 33
```python
from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun
```
with
```python
from unlit.bootstrap.ports import Run
```
(it sorts before `from unlit.kernel.stop import StopSignal`, so it stays on the same line). Replace the body of `headed()` (lines 329-336):
```python
def headed(w: Wired, run_id: str = "run-1") -> None:
    """Record the head of the run `run_id` as the `runs` module records it before a walk: the run (a `task` run of `REPO`
    on `BASE`), the story `STORY` and `SUBTASK` under it, through `w`'s run records in a hold of the run. A walk adopts
    only from a run whose head is recorded."""
    records = w.app.ports.runs.records
    with running(w, run_id):
        records.record_run(Run(id=run_id, workflow="task", repo_dir=REPO, base_branch=BASE, branch_prefix="m1"))
        records.record_story(StoryRun(card_id=STORY, title=CARD.title, level=0))
        records.record_subtask(STORY, SubtaskRun(card_id=CARD_ID, branch=BRANCH, base_branch=BASE, worktree_path=WT))
```
with:
```python
def headed(w: Wired, run_id: str = "run-1") -> None:
    """Record the head of the run `run_id` as the `runs` module records it before a walk: the run (a `task` run of `REPO`
    on `BASE`), the story `STORY` and `SUBTASK` under it, through `w`'s run records in a hold of the run. A walk adopts
    only from a run whose head is recorded."""
    records = w.app.ports.runs.records
    run = Run.model_validate({
        "id": run_id, "workflow": "task", "repo_dir": REPO, "base_branch": BASE, "branch_prefix": "m1",
        "stories": [{
            "card_id": STORY, "title": CARD.title, "level": 0,
            "subtasks": [{"card_id": CARD_ID, "branch": BRANCH, "base_branch": BASE, "worktree_path": WT}],
        }],
    })
    story = run.stories[0]
    with running(w, run_id):
        records.record_run(run)
        records.record_story(story)
        records.record_subtask(STORY, story.subtasks[0])
```

- [ ] **Step 7: Rewire `tests/modules/workflow/application/services/test_agent_runner.py`**

Replace line 18
```python
from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun
```
with
```python
from unlit.bootstrap.ports import Run
```
(it sorts after `from unlit.bootstrap.app import App` and before `from unlit.kernel.stop import StopSignal`). In `_recorded()` replace
```python
        if source.headed:
            records.record_run(Run(id=SOURCE_RUN, workflow="task", repo_dir=REPO, base_branch=BASE, branch_prefix="m1"))
            records.record_story(StoryRun(card_id=source.story, title="A story", level=0))
            records.record_subtask(source.story, SubtaskRun(card_id=source.card, branch=BRANCH, base_branch=BASE,
                                                            worktree_path=WT))
```
with:
```python
        if source.headed:
            run = Run.model_validate({
                "id": SOURCE_RUN, "workflow": "task", "repo_dir": REPO, "base_branch": BASE, "branch_prefix": "m1",
                "stories": [{
                    "card_id": source.story, "title": "A story", "level": 0,
                    "subtasks": [{"card_id": source.card, "branch": BRANCH, "base_branch": BASE, "worktree_path": WT}],
                }],
            })
            story = run.stories[0]
            records.record_run(run)
            records.record_story(story)
            records.record_subtask(source.story, story.subtasks[0])
```
No assertion in either file changes. The store writes the run without its `stories` and the story without its `subtasks` (`unlit/modules/runstore/adapters/db_run_store.py:323-350`), so the rows and events are the same.

- [ ] **Step 8: Run the named tests**

Run:
```bash
grep -rn "runstore_run_records" unlit tests architecture
timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py
timeout 600 uv run pytest -q -n 4 tests/modules/workflow/application/services/test_agent_runner.py tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_walk_exactly_once.py tests/modules/workflow/application/test_walk_subtask.py tests/modules/workflow/application/test_walk_declared.py
```
Expected: the grep shows only `unlit/bootstrap/app.py` and the new test file, both with the new path (no `unlit.bootstrap.runstore_run_records`); 5 passed; the five workflow files (the ones that call `headed()` or `_recorded()`) all pass, with no assertion edited.

- [ ] **Step 9: Lint and architecture**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git diff -M --numstat HEAD
```
Expected: ruff `All checks passed!`; xarch clean; the move shows `0 0` for the renamed file and the counted lines stay well under 300.

- [ ] **Step 10: Commit**

```bash
git add unlit/bootstrap/app.py unlit/modules/runs/adapters/runstore_run_records.py tests/modules/runs/adapters/test_runstore_run_records.py tests/modules/workflow/application/task_walk.py tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "$(cat <<'EOF'
refactor(runs): the run records adapter moves into runs/adapters with its locate rows

Plan-Hash: <copy from the docs commit>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 2: Hold the two record sets together

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (imports and appended tests)

**Interfaces:**
- Consumes: the file of Task 1; the record classes `Attempt`, `CheckConfig`, `Dispatch`, `HarnessAssignment`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`, exported by both `unlit.modules.runs.contract` and `unlit.modules.runstore.contract`.
- Produces: the private helpers `_without_descriptions(node: Any) -> Any` and `_sorted_json(dump: dict[str, Any]) -> Any`, and the constant `FULL_RUN: runs.Run`. Nothing outside this file uses them.

These are characterization tests: the two sets agree today (checked while planning), so the tests pass on their first run. Step 3 proves each one can fail.

- [ ] **Step 1: Add the imports**

At the top of `tests/modules/runs/adapters/test_runstore_run_records.py`, make the import block:

```python
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import unlit.modules.runs.contract as runs
import unlit.modules.runstore.contract as store
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated, SetLeaseHolder
```
Run `uv run ruff check tests/modules/runs/adapters/test_runstore_run_records.py` and accept its order if it differs (`uv run ruff check --fix` on this one file only fixes import order).

- [ ] **Step 2: Append the record-set tests**

Append to the end of the file:

```python
RECORDS = ["Attempt", "CheckConfig", "Dispatch", "HarnessAssignment", "PhaseRun", "Run", "RunConfig", "StoryRun",
           "SubtaskRun"]
STARTED = datetime(2026, 12, 27, 14, 0, tzinfo=UTC)
ENDED = datetime(2026, 12, 27, 14, 30, tzinfo=UTC)
WORKTREE = Path("/worktrees/card-7")
FOLDER = Path("/runs/run-1/explore.2")

FULL_RUN = runs.Run(
    id="run-1", workflow="task", repo_dir=ROOT, base_branch="dev", branch_prefix="m1", status="started",
    started_at=STARTED, milestone_id="milestone-9",
    config=runs.RunConfig(
        max_concurrent_stories=2, dry_run=True, launcher="bwrap",
        harness_map={"planner": runs.HarnessAssignment(harness="claude", model="opus")},
        story_id="story-3", verify=["uv run pytest -q"], allow_no_verification=True,
        isolation_warning="bwrap is missing", harness_timeout=900.0, harness_timeouts={"explore": 600.0},
        max_limit_wait_hours=1.5,
        check=runs.CheckConfig(commands=["uv run ruff check"], max_fixes=3, protected=["tests/recordings"]),
        task_edits={"step": {"verify": {"kind": "deterministic"}, "explore": {"kind": "agent"}}},
    ),
    stories=[runs.StoryRun(
        card_id="story-3", title="A story", level=1, status="started", tip_branch="m1/story-3",
        subtasks=[runs.SubtaskRun(
            card_id="card-7", branch="m1/card-7", base_branch="dev", status="started", worktree_path=WORKTREE,
            phases=[runs.PhaseRun(
                name="explore", kind="agent", status="failed", started_at=STARTED, ended_at=ENDED,
                detail="the gate failed",
                attempts=[runs.Attempt(
                    n=2,
                    dispatch=runs.Dispatch(harness="claude", model="opus", role="explorer", cwd=WORKTREE,
                                           prompt_path=FOLDER / "prompt.txt", result_path=FOLDER / "result.json",
                                           timeout=45.0),
                    status="gate_failed", exit_code=1, duration=1.25, prompt_path=FOLDER / "prompt.txt",
                    result_path=FOLDER / "result.json", stdout_path=FOLDER / "stdout.txt",
                )],
            )],
        )],
    )],
)


def _without_descriptions(node: Any) -> Any:
    if isinstance(node, dict):
        return {key: _without_descriptions(value) for key, value in node.items() if key != "description"}
    if isinstance(node, list):
        return [_without_descriptions(value) for value in node]
    return node


def _sorted_json(dump: dict[str, Any]) -> Any:
    return json.loads(json.dumps(dump, sort_keys=True))


def test_only_description_keys_are_dropped_at_every_depth():
    schema = {"description": "top", "properties": {"name": {"type": "string", "description": "a field"}},
              "anyOf": [{"description": "first", "type": "integer"}, 3]}

    assert _without_descriptions(schema) == {"properties": {"name": {"type": "string"}},
                                             "anyOf": [{"type": "integer"}, 3]}


@pytest.mark.parametrize("name", RECORDS)
def test_each_record_has_the_schema_the_store_validates(name: str):
    ours = _without_descriptions(getattr(runs, name).model_json_schema())
    theirs = _without_descriptions(getattr(store, name).model_json_schema())

    assert ours == theirs


def test_a_full_run_survives_the_store_and_back():
    stored = store.Run.model_validate(_sorted_json(FULL_RUN.model_dump(mode="json")))
    back = runs.Run.model_validate(_sorted_json(stored.model_dump(mode="json")))

    assert back.config.task_edits is not None
    assert (back, list(back.config.task_edits["step"])) == (FULL_RUN, ["verify", "explore"])
```

Check while you write it: every field of the nine records in `unlit/modules/runs/domain/models.py` (lines 67-221) has a non-default value in `FULL_RUN` (`status` not `pending`/`started` where the default is that value, `level` 1, `max_concurrent_stories` 2, `launcher` `bwrap`, `max_limit_wait_hours` 1.5, `max_fixes` 3, `timeout` 45.0, every optional field set). If a field exists that this list misses, add a non-default value for it.

- [ ] **Step 3: Run them, then prove they bite**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: 16 passed (5 from Task 1, 1 helper test, 9 schema rows, 1 round trip). If any schema row fails, STOP: report the record and the field (stop condition); do not edit either set.

Then prove the round trip can fail, without editing any record: temporarily change `"verify"` and `"explore"` in the expected list of `test_a_full_run_survives_the_store_and_back` to `["explore", "verify"]`, run the file, see that one test fails, and put it back. Run the file again: 16 passed.

- [ ] **Step 4: Lint, architecture and size**

Run:
```bash
uv run ruff check
uv run xarch check --strict
git diff -M --numstat HEAD~1
git diff -M --numstat dev...HEAD
```
Expected: ruff clean, xarch clean; this task adds about 90 lines; the whole card stays under 300 counted lines (the moved file counts `0 0`). If over 300, stop and say so.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "$(cat <<'EOF'
tests(runs): the run records of runs and runstore keep one schema and a full run survives the store

Plan-Hash: <copy from the docs commit>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

## Self-review against the spec

- §3.1 `xarch where`: Task 1 Step 1. §3.2 `git mv`: Task 1 Step 4. §3.3 `app.py` import: Task 1 Step 5. §3.4 new test file: Tasks 1 and 2. §3.5 workflow tests: Task 1 Steps 6-7.
- §4.1 tests 1-5: test 1 and 2 in Task 2 Step 2; tests 3-5 in Task 1 Step 2; review-focus test 6 `test_a_refused_locate_leaves_no_repository_located` in Task 1 Step 2. §4.1.1 every field non-default: `FULL_RUN`, with the field check in Task 2 Step 2; datetimes are constants, paths are constants.
- §4.2: Task 1 Steps 6-7 with today's values; story id passed to `record_subtask` is unchanged (`STORY`, `source.story`).
- §4.3 existing tests unedited: Task 1 Step 8 runs the workflow files; the `runs` integration tests are run by the verify step's full gate.
- §5 error paths: refusal fields (Task 1), not-located refusal with nothing sent (Task 1), drift (Task 2).
- §6 stop condition: Task 2 Step 3. Size: Task 1 Step 9, Task 2 Step 4.
- The stub is passed directly, as in `test_runstore_outbox_records.py`; the adapter's `_Runstore` is a `Protocol` and no type checker gate runs, so no `Any` cast is needed.
- Added beyond the spec (Review Focus): the later-`locate` row, the sorted-key JSON trip, and the helper test of `_without_descriptions`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 2e654532 -->
