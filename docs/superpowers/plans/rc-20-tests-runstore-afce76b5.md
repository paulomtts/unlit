# RC.20 tests(runstore): wired.py and locate_repo run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the runstore integration tests a `wired(...)` rig that builds the real program over the edge fakes and
records its starting runs through the real runstore controller, and move `test_locate_repo.py` onto it.

**Architecture:** A new `tests/modules/runstore/application/wired.py` calls `fake_edges` and `wired_app` of
`tests/fakes/edges.py`, makes `REPO`, writes log files, and records each `RecordedRunSeed` with `hold_run`,
`record_run`, `record_story`, `record_subtask_row`, `save_checkpoint` and `release_run` of the real controller. A new
autouse `conftest.py` empties the sandbox before every runstore application test. `test_wired.py` proves the rig;
`test_locate_repo.py` then runs the real `LocalRepoFolders` against real sandbox folders.

**Tech Stack:** Python 3.13, pytest, pydantic (only as the error a refused row raises), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-20-tests-runstore-afce76b5.md` (prepended in full below, under "The spec").

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No test asserts on the wall clock; never `time.sleep` in a test.
- Only the ten edge fakes plus `Mock(spec=Reexec)`; disk and SQLite are real, in the sandbox. No new `Fake*` class.
- A test keeps its path, name and row ids. This card drops no id: no `Dropped:` list.
- Every test over 1 s is fixed or named in the report; the suite budget is 300 s.
- `uv run xarch where <path>` before a new file. `wired.py`, `conftest.py` and `test_wired.py` may import runstore
  `application/controller.py`, `application/services/`, `application/logic/`, `application/ports/`, `contract/`,
  `domain/`, `kernel/`, `bootstrap/` and `tests/fakes/`; as test code only `tests/modules/runstore/`. Never runstore
  `adapters/` or `unlit.modules.runs`.
- Never edit the profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`, `tests/fakes/edges.py`.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long commands with `timeout` (for example `timeout 900 uv run pytest -q`). Never `pkill`/`killall`/`kill` by
  pattern.
- Commits made by hand on this card branch need the `Plan-Hash` trailer (`Plan-Hash: <hash>`, the 8-hex hash the run's
  `docs_commit` step recorded for this plan; read it with
  `git log -1 --format=%B -- docs/superpowers/plans/rc-20-tests-runstore-afce76b5.md`).
- Final commit title: `tests(runstore): wired.py and locate_repo run the real code`; its body names the disagreements
  of spec section 3 plus the two found while planning (D5, D6 below), and the deferred seed fields `lease` (Task 23),
  `events` (Task 24), `phases` (Task 22).

## Where the code and the spec disagree (found while planning; the code wins)

Both were checked by running the seed path against the real code on this branch.

- **D5. The default seed status is `"started"`, not `"running"`.** Spec 4.2 gives `status: str = "running"`. The run
  models' `Status` (`unlit/modules/runs/domain/models.py:17`) allows only `pending`, `started`, `done`, `failed`,
  `escalated`, `stopped`, `canceled`; `record_run` with `"running"` raises pydantic's `ValidationError`. The live status
  is `"started"`, so that is the default. A test pins that `"running"` is refused.
- **D6. A subtask under a story the seed does not have is refused by `wired`.** The real `record_subtask_row` answers
  `Recorded()` for a `story_id` no story row has, but the journal is then unreadable
  (`RecordedUnreadable("JournalError: journal line 3 names story 'nostory', which no earlier line created")`). That is
  the "bad seed passes silently" case spec 6 forbids, so `wired` checks it before anything is written and raises
  `AssertionError` naming the seed and the stray story ids.
- **`refused` message.** `RepoDirError` formats `given` with `{str(given)!r}` (`unlit/modules/runstore/domain/errors.py:191`).
  The test builds the expected text the same way (`{str(NOWHERE)!r}`), which equals the spec's `'{p}'` for every
  sandbox path and stays right if the temp path ever holds a quote.

## Review Focus

1. **A seed with no `status`** — a person writes `RecordedRunSeed("r1")` and expects a live run that reads back, not a
   pydantic error. Pinned in Task 1 (`test_a_seed_without_a_status_is_a_started_run_of_its_repository`), with a second
   seed in another repository to prove `repository` is honoured and made.
2. **A subtask under a story the seed does not list** — must fail inside `wired` naming the seed, never leave an
   unreadable store for a later read to trip on. Pinned in Task 1
   (`test_a_seed_with_a_subtask_under_a_story_it_does_not_have_fails_naming_the_seed`).
3. **A row the run models refuse** (`status="running"`) — must raise the models' `ValidationError`, not be swallowed.
   Pinned in Task 1 (`test_a_seed_whose_status_the_run_model_refuses_raises_its_validation_error`).
4. **The `logs`, `host`, `alive` and `now` knobs** — no migrated test uses them yet; Tasks 21 to 27 will. Each must
   reach the edge it names (a log file with its parents made, `FakeProcesses(host, alive)`, the clock), and the default
   must stay `HERE`. Pinned in Task 1 (`test_wired_writes_each_log_and_builds_the_processes_of_its_host`).
5. **A repository path that goes through `..`, and a system temp folder that is a symlink** — `located` must answer the
   resolved real folder. Pinned in Task 2 (`test_locate_repo_result[located]` compares with `REPO.resolve()`).

---

## The spec

The spec `docs/superpowers/specs/rc-20-tests-runstore-afce76b5.md`, copied verbatim. Where this plan names a landed
contract name, it was checked against the code on this branch.

> # RC.20 tests(runstore): wired.py and locate_repo run the real code: design
>
> Card `afce76b5` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 20 of
> `docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
> `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
> tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
>
> ## 1. Goal
>
> This is the first card of Story D. It gives the runstore integration tests the same rig that RCT 5.3 gives every
> module: a `wired(...)` that builds the real program over the edge fakes and writes the starting state through the real
> runstore controller, and an autouse fixture that empties the sandbox before every test. It then moves the one smallest
> file, `test_locate_repo.py`, onto that rig, so that its two rows run the real `LocalRepoFolders` against real folders
> in the sandbox. Tasks 21 to 28 consume `wired.py`; this card proves that it works.
>
> ## 2. Inherited constraints
>
> - RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW`, `HERE`, `fake_edges`, `wired_app`, `fresh_sandbox()`
>   live in `tests/fakes/edges.py`. "Each module has its own `wired(**given)` and `controller(**given)` in
>   `tests/modules/<module>/application/wired.py`. They call `wired_app`, write the starting state through the real
>   controllers and `App.ports`" (lines 398-401). The file is new beside the old `helpers.py`; the old helpers go with
>   the last batch (Task 28).
> - RCT 4.4 (line 293): `FakeRepoFolders` is a disk fake; its real implementation is `LocalRepoFolders(files)`.
> - RCT 3.1 and 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`. Disk and SQLite are real,
>   in the sandbox. No new `Fake*` class (`tests/architecture/test_fakes_are_edges.py`).
> - RCT 7 (lines 457-474): a test keeps its path, name and row ids; an id that goes is named under `Dropped:`; an
>   assertion on an own-code fake becomes an assertion on the `Result` or a real read.
> - RCT 8 (lines 476-493): every test over 1 s is fixed or named in the report; the suite budget is 300 s.
> - Plan, Story D (interfaces paragraph): `wired(runs: Sequence[RecordedRunSeed] = (), now: datetime = NOW,
>   alive: Mapping[int, bool] | None = None, host: str = HERE, logs_polls: FakePolls | None = None,
>   watch_polls: FakePolls | None = None, logs: Mapping[Path, bytes] | None = None) -> Wired` and
>   `controller(**given) -> RunstoreController`. `Wired` holds `runstore`, `app`, `fakes`. `RecordedRunSeed` names a
>   run's id, repository, status, lease (host, pid), stories, subtasks, phases, events and checkpoints; `wired` records
>   each through the real journal.
> - Plan Global Constraints and the card's rules: no `#` comments; docstrings state the contract only; no wall clock
>   in tests; `uv run xarch where <path>` before a new file; three gates green; the profile,
>   `tests/architecture/test_rules.py`, `tests/scenario/` and `tests/soak/` are not edited.
> - `xarch where tests/modules/runstore/application/wired.py` (checked): support, integration tier. It may import the
>   runstore `application/controller.py`, `application/services/`, `application/logic/`, `application/ports/`,
>   `contract/`, `domain/`, `kernel/`, `bootstrap/` and `tests/fakes/`; as test code, only `tests/modules/runstore/`.
>   It may **not** import runstore `adapters/` or `unlit.modules.runs`. The same verdict holds for `conftest.py` and
>   `test_wired.py`.
>
> ## 3. Where the code and the plan disagree (the code wins)
>
> 1. **Row mappings, not `Run` objects.** `RecordRun`, `RecordStory`, `RecordSubtaskRow` and `RecordAttempt`
>    (`unlit/modules/runstore/contract/commands.py:216-249`) take a `Mapping` as `Run.model_dump(mode="json")` gives it.
>    `Run` lives in `unlit.modules.runs`, which `wired.py` may not import. `RecordedRunSeed` builds these mappings as
>    plain dicts.
> 2. **`NOW` differs from the old helper.** `tests/modules/runstore/application/helpers.py` uses 2026-10-07T12:00Z;
>    `wired` uses `NOW` of `tests/fakes/edges.py` (2026-01-01Z). Later cards re-base their timestamps on `NOW` where a
>    row depends on it.
> 3. **A hold needs a real folder.** `hold_run` goes through `RepoFolderService._root`
>    (`application/services/repo_read_service.py:18`), which raises `RepoDirError` unless the folder exists. So `wired`
>    makes `REPO` (and each seed's repository) before it records anything.
> 4. **`LocateRepo` of `~` is not tested.** The old `located` row used `~/repo`. Over real code, `~` is the real home
>    folder, outside the sandbox. The `located` row keeps its id and proves the real resolution (a `..` collapsed)
>    instead. The `~` expansion is proved by the adapter's unit test; it is not dropped from the suite.
>
> The commit message and the report name each of these.
>
> ## 4. Observable behaviour
>
> ### 4.1 `tests/modules/runstore/application/conftest.py` (new)
>
> An autouse fixture `_empty_sandbox` that calls `fresh_sandbox()`, so every runstore application test starts in an
> empty `SANDBOX`. It is `tests/modules/runs/application/conftest.py` with "runstore" in its docstring. It also runs for
> the files still on `helpers.py`; they use no sandbox path, so they are not affected (the full suite proves this).
>
> ### 4.2 `tests/modules/runstore/application/wired.py` (new)
>
> - `RecordedRunSeed`: a frozen dataclass whose fields land in this card are exactly:
>   - `id: str`; `repository: Path = REPO`; `status: str = "running"`;
>   - `stories: tuple[Mapping[str, object], ...] = ()`: each a `StoryRun` row mapping (required keys `card_id`,
>     `title`, `level`; `status` optional);
>   - `subtasks: tuple[tuple[str, Mapping[str, object]], ...] = ()`: each `(story_id, subtask mapping)`, the mapping a
>     `SubtaskRun` row (required keys `card_id`, `branch`, `base_branch`; `status` optional);
>   - `checkpoints: tuple[tuple[str, CheckpointEntry], ...] = ()`: each `(card_id, entry)` for `SaveCheckpoint`
>     (`CheckpointEntry` is in `unlit.modules.runstore.contract`).
>
>   A method `run_row()` gives the `RecordRun` mapping: `id`, `workflow` (`"task"`), `repo_dir` (`str(repository)`),
>   `base_branch` (`"main"`), `branch_prefix` (`"t"`), `status`. These are the keys `Run` requires (read
>   `unlit/modules/runs/domain/models.py`, do not import it: the models forbid unknown keys). A small builder for a
>   story or subtask mapping is allowed; the field types above stay.
>   Deferred, not landed here, and named in the report and commit body: `lease` (to Task 23: `release_run` ends the
>   hold's lease, so a lease set inside the seed's hold does not survive it; its write path is that card's question),
>   `events` (to Task 24: the record commands write events themselves; there is no separate event write), `phases` (to
>   Task 22, the first card with a `record_phase` test). No field is accepted and ignored.
> - `Wired`: a frozen dataclass with `runstore: RunstoreController`, `app: App`, `fakes: FakeEdges`.
> - `wired(...)`, with the plan's signature:
>   1. Builds `fakes = fake_edges(now=now, ...)`: `processes=FakeProcesses(host, alive)` when `alive` is given or
>      `host != HERE`, else the default; `logs_polls` / `watch_polls` when given.
>   2. Builds `app = wired_app(fakes)`.
>   3. Makes `REPO` (`mkdir(parents=True, exist_ok=True)`), and each seed's `repository`.
>   4. Writes each `logs` entry's bytes to its path (parents made).
>   5. Records each seed through `app.runstore`: `hold_run(HoldRun(seed.repository, seed.id))` gives a `RunHeld` token,
>      then `record_run(RecordRun(seed.run_row()))`, `record_story` per story, `record_subtask_row` per subtask,
>      `save_checkpoint` per checkpoint, then `release_run(ReleaseRun(token))`. Every call's result is checked: a result
>      other than `RunHeld` / `Recorded()` raises `AssertionError` naming the seed and the result, so
>      a bad seed never passes silently as an empty store. A mapping the run models refuse raises pydantic's
>      `ValidationError` from `record_*` (it is not a `Result`); it is left to propagate.
>   6. Returns `Wired(app.runstore, app, fakes)`.
> - `controller(**given)` returns `wired(**given).runstore`.
> - This seed path was checked against the real code while the spec was reviewed: hold, `record_run`, `record_story`,
>   `record_subtask_row`, release, then both `read_recorded_run(ReadRecordedRun("r1"))` and
>   `load_run(LoadRun(REPO, "r1"))` answer the run with its story and subtask.
>
> ### 4.3 `test_locate_repo.py` (migrated)
>
> `test_locate_repo_result` keeps its name and both ids; it imports `controller` from `wired`, not `helpers`, and no
> longer imports `FakeRepoFolders`.
>
> | id | given | when | then |
> |---|---|---|---|
> | `located` | `REPO` exists (made by `wired`) | `LocateRepo(REPO / ".." / "repo")` | `RepoLocated(REPO.resolve())` |
> | `refused` | `SANDBOX / "nowhere"` does not exist | `LocateRepo(SANDBOX / "nowhere")` | `ReadRefused("RepoDirError", f"--repo-dir '{p}' is not a directory (resolved to {p.resolve()})")` with `p = SANDBOX / "nowhere"` |
>
> `.resolve()` is used because the system temp folder may be a symlink. The message text comes from `RepoDirError`
> (`unlit/modules/runstore/domain/errors.py:188`); copy the landed text if it differs. Both ids survive: there is no
> `Dropped:` list.
>
> ### 4.4 Nothing is deleted
>
> `FakeRepoFolders` still has other users (about 14 files), so it, its port test and its `LEGACY_RUNSTORE` entry stay
> (recipe step 7). `helpers.py` stays (27 other users).
>
> ## 5. Tests
>
> | Test | File | Tier and why |
> |---|---|---|
> | `test_locate_repo_result[located]` | `tests/modules/runstore/application/test_locate_repo.py` | integration: drives `locate_repo` through the real controller and `LocalRepoFolders`, wired by `bootstrap/`, and asserts the `Result` |
> | `test_locate_repo_result[refused]` | same | integration: the real condition (no folder) gives `ReadRefused` |
> | `test_a_seeded_run_reads_back_through_the_real_store` | `tests/modules/runstore/application/test_wired.py` (new; `xarch where`: integration tier, mirrors the runstore controller) | integration: `wired(runs=[RecordedRunSeed("r1", status="done", stories=(...), subtasks=(...))])`, then `read_recorded_run(ReadRecordedRun("r1"))` (or `load_run(LoadRun(REPO, "r1"))`, whichever reads the rows back) answers the run with that status, story and subtask. It proves the seed path writes real rows, so Task 21 does not discover a broken rig |
> | `test_a_seeded_checkpoint_shows_for_its_card` | same | integration: a seed with one checkpoint; `show_run_checkpoint(ShowRunCheckpoint("r1", card_id))` answers it, so the `checkpoints` field of 4.2 is reached |
>
> Each test is first seen failing for the right reason (recipe step 4): swap the `then` of the two `locate_repo` rows
> and see each fail on the real outcome; change the seeded status in `test_wired.py` and see it fail on the read.
>
> Recipe step 8: `uv run pytest -q --durations=10` over the three files (none over 1 s expected; the runs wired test
> takes 0.9 s with real `git`, this one has none); collect-only diff of `test_locate_repo.py` before and after is empty;
> `uv run pytest -q tests/architecture`.
>
> ## 6. Error paths
>
> - A seed the real store refuses (a missing folder, a status the store rejects) fails `wired` with `AssertionError`
>   naming the seed and the result (4.2 step 5), never a quiet empty store.
> - `wired(**given)` with a keyword it does not have raises `TypeError` (plain Python), so a later card that needs new
>   state adds the keyword (recipe step 3).
> - A missing repository folder is the real `RepoDirError` path, as the `refused` row shows.
>
> ## 7. Test map
>
> `docs/project/engine-test-map/test_cli.md:180,217` and `README.md:1486` name `test_locate_repo.py` by file only.
> Both ids are kept, so no row changes. `test_wired.py` adds rows to no map file unless a meta-test asks for it.
>
> ## 8. Out of scope
>
> - Every other runstore test file (Tasks 21 to 27) and the deletions of Task 28: `helpers.py`, the eleven runstore
>   fakes, `LEGACY_RUNSTORE`, `RunJournal` / `StoreFolders` in `LEGACY_MOCKS`.
> - `tests/fakes/edges.py` and `tests/fakes/scripted_agent.py`, except a needed knob as its own small commit with a test
>   in `tests/acceptance/test_edges.py`. `tests/fakes/fake_board_port.py` (RC.77).
> - Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
> - Any change to `unlit/`, unless a real-code test here finds an obvious bug (then fixed with a test, and written up
>   in `docs/project/engine-deviations.md` when it deviates from `am`).
> - The profile, `test_rules.py`, `guards.dead-code.known`, `pytest-xdist`.
>
> ## 9. Commit
>
> `tests(runstore): wired.py and locate_repo run the real code`, its body naming the disagreements of section 3 and any
> seed field deferred under 4.2, with the `Plan-Hash` trailer the run requires. No `Dropped:` list.


---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/runstore/application/conftest.py` | create | autouse `_empty_sandbox`: every runstore application test starts in an empty `SANDBOX` |
| `tests/modules/runstore/application/wired.py` | create | `RecordedRunSeed`, `Wired`, `wired(...)`, `controller(**given)`: the real program over the edge fakes, with its starting runs recorded through the real runstore controller |
| `tests/modules/runstore/application/test_wired.py` | create | proves the rig: a seed reads back through the real store; each knob reaches its edge; a bad seed fails loudly |
| `tests/modules/runstore/application/test_locate_repo.py` | modify (whole file) | `test_locate_repo_result[located]` and `[refused]` over the real `LocalRepoFolders` |

Not touched: `tests/modules/runstore/application/helpers.py` (27 other users), `tests/fakes/fake_repo_folders.py` and its port test and its
`LEGACY_RUNSTORE` entry (about 14 other users), `tests/fakes/edges.py`, anything in `unlit/`.

Facts the engineer can rely on (all checked on this branch):

- `tests/fakes/edges.py` gives `SANDBOX`, `DATA`, `REPO = SANDBOX / "repo"` (nothing makes it), `NOW =
  datetime(2026, 1, 1, tzinfo=UTC)`, `HERE = "this-host"`, `fresh_sandbox()`, `FakeEdges` (fields `clock`, `ids`,
  `sleeper`, `logs_polls`, `watch_polls`, `git`, `commands`, `launcher`, `probes`, `detacher`, `processes`, `reexec`),
  `fake_edges(*, now=NOW, real_git=False, **fakes) -> FakeEdges` (a keyword that names no field raises `TypeError`) and
  `wired_app(fakes=None, *, author="alice") -> App`.
- `App` is `unlit.bootstrap.app.App`; `app.runstore` is the real `RunstoreController`.
- `FakeProcesses(host: str, alive: Mapping[int, bool] | None = None, *, pid=None)` in
  `tests/fakes/fake_processes.py`; `host()` answers `host`, `alive(pid)` answers `alive[pid]`.
- Controller results (all in `unlit.modules.runstore.contract`): `hold_run(HoldRun(repo_dir, run_id))` answers
  `RunHeld(token)` (or `LeaseHeld`, `ClaimHeld`, `HoldRefused`); `record_run(RecordRun(mapping))`,
  `record_story(RecordStory(mapping))`, `record_subtask_row(RecordSubtaskRow(story_id, mapping))`,
  `save_checkpoint(SaveCheckpoint(card_id, CheckpointEntry))` answer `Recorded()` or `RecordRefused`; a mapping the run
  models refuse raises pydantic's `ValidationError` out of them; `release_run(ReleaseRun(token))` answers `Applied()`.
- `read_recorded_run(ReadRecordedRun("r1"))` answers `RunRecorded(run=<dict>)`; `load_run(LoadRun(repo, "r1"))`
  answers `RunLoaded(run=<dict or None>)`; both dicts are `Run.model_dump(mode="json")`, with `run["stories"][i]
  ["subtasks"]` nested. `show_run_checkpoint(ShowRunCheckpoint("r1", "c1"))` answers
  `CheckpointShown(SavedEntry("r1", "c1", 0, entry))` for the first checkpoint of a card (`seq` starts at 0).
- `CheckpointEntry(workflow, digest, reason, agent, saved_at, floor)`; `SavedEntry(run_id, card_id, seq, checkpoint)`.

---

### Task 1: The runstore `wired` rig, proved by `test_wired.py`

**Files:**
- Create: `tests/modules/runstore/application/conftest.py`
- Create: `tests/modules/runstore/application/wired.py`
- Test: `tests/modules/runstore/application/test_wired.py` (create)

**Interfaces:**
- Consumes: `tests.fakes.edges` (`HERE`, `NOW`, `REPO`, `SANDBOX`, `FakeEdges`, `fake_edges`, `wired_app`,
  `fresh_sandbox`), `tests.fakes.fake_polls.FakePolls`, `tests.fakes.fake_processes.FakeProcesses`,
  `unlit.bootstrap.app.App`, `unlit.modules.runstore.application.controller.RunstoreController`, the commands and
  results named above.
- Produces (Task 2 and Tasks 21 to 28 rely on these exact names):
  - `RecordedRunSeed(id: str, repository: Path = REPO, status: str = "started", stories: tuple[Mapping[str, object],
    ...] = (), subtasks: tuple[tuple[str, Mapping[str, object]], ...] = (), checkpoints: tuple[tuple[str,
    CheckpointEntry], ...] = ())`, frozen, with `run_row() -> dict[str, object]`.
  - `Wired(runstore: RunstoreController, app: App, fakes: FakeEdges)`, frozen.
  - `wired(runs: Sequence[RecordedRunSeed] = (), now: datetime = NOW, alive: Mapping[int, bool] | None = None, host:
    str = HERE, logs_polls: FakePolls | None = None, watch_polls: FakePolls | None = None, logs: Mapping[Path, bytes] |
    None = None) -> Wired`.
  - `controller(**given: Any) -> RunstoreController`.

- [ ] **Step 1: Check where the new files go**

Run: `uv run xarch where tests/modules/runstore/application/wired.py; uv run xarch where tests/modules/runstore/application/test_wired.py; uv run xarch where tests/modules/runstore/application/conftest.py`
Expected: each says `integration tier`, mirrors `application/controller.py` in module `runstore`; `may import` lists
`bootstrap/` and `contract/` and not `adapters/`.

- [ ] **Step 2: Write the sandbox fixture**

Create `tests/modules/runstore/application/conftest.py` with exactly:

```python
"""Every test of `runstore`'s integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

- [ ] **Step 3: Write the failing tests**

Create `tests/modules/runstore/application/test_wired.py` with exactly:

```python
"""`wired` records each seed through the real runstore, so a later test reads it back as the program would."""
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import RecordedRunSeed, wired
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    LoadRun,
    ReadRecordedRun,
    RunRecorded,
    SavedEntry,
    ShowRunCheckpoint,
)

STORY = {"card_id": "s1", "title": "Story one", "level": 0}
SUBTASK = {"card_id": "c1", "branch": "t/c1", "base_branch": "main"}
ENTRY = CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None)


def test_a_seeded_run_reads_back_through_the_real_store():
    runstore = wired(runs=[RecordedRunSeed("r1", status="done", stories=(STORY,), subtasks=(("s1", SUBTASK),))]).runstore
    answer = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(answer, RunRecorded)
    assert (answer.run["status"], [story["card_id"] for story in answer.run["stories"]]) == ("done", ["s1"])
    assert [subtask["card_id"] for subtask in answer.run["stories"][0]["subtasks"]] == ["c1"]


def test_a_seeded_checkpoint_shows_for_its_card():
    runstore = wired(runs=[RecordedRunSeed("r1", checkpoints=(("c1", ENTRY),))]).runstore
    assert runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1")) == CheckpointShown(SavedEntry("r1", "c1", 0, ENTRY))


def test_a_seed_without_a_status_is_a_started_run_of_its_repository():
    runstore = wired(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=SANDBOX / "other")]).runstore
    first = runstore.load_run(LoadRun(REPO, "r1"))
    second = runstore.load_run(LoadRun(SANDBOX / "other", "r2"))
    assert (first.run["status"], second.run["repo_dir"]) == ("started", str(SANDBOX / "other"))


def test_a_seed_with_a_subtask_under_a_story_it_does_not_have_fails_naming_the_seed():
    with pytest.raises(AssertionError, match="seed 'r1' has subtasks under stories it does not have: \\['s9'\\]"):
        wired(runs=[RecordedRunSeed("r1", stories=(STORY,), subtasks=(("s9", SUBTASK),))])


def test_a_seed_whose_status_the_run_model_refuses_raises_its_validation_error():
    with pytest.raises(ValidationError, match="status"):
        wired(runs=[RecordedRunSeed("r1", status="running")])


def test_wired_writes_each_log_and_builds_the_processes_of_its_host():
    log = SANDBOX / "logs" / "deep" / "run.log"
    done = wired(host="elsewhere", alive={7: False}, logs={log: b"line\n"}, now=datetime(2026, 3, 4, tzinfo=UTC))
    assert (log.read_bytes(), done.fakes.processes.host(), done.fakes.processes.alive(7)) == (b"line\n", "elsewhere", False)
    assert (done.fakes.clock.now(), wired().fakes.processes.host()) == (datetime(2026, 3, 4, tzinfo=UTC), HERE)
```

- [ ] **Step 4: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_wired.py`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.modules.runstore.application.wired'`.

- [ ] **Step 5: Write the rig**

Create `tests/modules/runstore/application/wired.py` with exactly:

```python
"""The real program over the edge fakes, with the starting state of a runstore test written through the real runstore
controller."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from tests.fakes.edges import HERE, NOW, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_processes import FakeProcesses
from unlit.bootstrap.app import App
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    HoldRun,
    Recorded,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RunHeld,
    SaveCheckpoint,
)


@dataclass(frozen=True)
class RecordedRunSeed:
    """One run `wired` records before the test starts: its row, its stories, each subtask under its story's
    `card_id`, and each checkpoint under its card's id, all in `repository`."""

    id: str
    repository: Path = REPO
    status: str = "started"
    stories: tuple[Mapping[str, object], ...] = ()
    subtasks: tuple[tuple[str, Mapping[str, object]], ...] = ()
    checkpoints: tuple[tuple[str, CheckpointEntry], ...] = ()

    def run_row(self) -> dict[str, object]:
        """The run's row as `RecordRun` takes it: `id`, `workflow` `task`, `repo_dir`, `base_branch` `main`,
        `branch_prefix` `t` and `status`."""
        return {
            "id": self.id,
            "workflow": "task",
            "repo_dir": str(self.repository),
            "base_branch": "main",
            "branch_prefix": "t",
            "status": self.status,
        }


@dataclass(frozen=True)
class Wired:
    """The wired program, its runstore controller, and the edge fakes it runs over."""

    runstore: RunstoreController
    app: App
    fakes: FakeEdges


def _recorded(seed: RecordedRunSeed, result: object) -> None:
    if not isinstance(result, Recorded):
        raise AssertionError(f"seed {seed.id!r} was not recorded: {result!r}")


def _record(app: App, seed: RecordedRunSeed) -> None:
    story_ids = {story["card_id"] for story in seed.stories}
    strays = [story_id for story_id, _ in seed.subtasks if story_id not in story_ids]
    if strays:
        raise AssertionError(f"seed {seed.id!r} has subtasks under stories it does not have: {strays!r}")
    seed.repository.mkdir(parents=True, exist_ok=True)
    held = app.runstore.hold_run(HoldRun(seed.repository, seed.id))
    if not isinstance(held, RunHeld):
        raise AssertionError(f"seed {seed.id!r} was not held: {held!r}")
    try:
        _recorded(seed, app.runstore.record_run(RecordRun(seed.run_row())))
        for story in seed.stories:
            _recorded(seed, app.runstore.record_story(RecordStory(story)))
        for story_id, subtask in seed.subtasks:
            _recorded(seed, app.runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask)))
        for card_id, entry in seed.checkpoints:
            _recorded(seed, app.runstore.save_checkpoint(SaveCheckpoint(card_id, entry)))
    finally:
        app.runstore.release_run(ReleaseRun(held.token))


def wired(
    runs: Sequence[RecordedRunSeed] = (),
    now: datetime = NOW,
    alive: Mapping[int, bool] | None = None,
    host: str = HERE,
    logs_polls: FakePolls | None = None,
    watch_polls: FakePolls | None = None,
    logs: Mapping[Path, bytes] | None = None,
) -> Wired:
    """The program as `wired_app` wires it over new edge fakes whose clock reads `now`, with `REPO` made, each `logs`
    entry's bytes written at its path, and each of `runs` recorded through the real runstore controller.

    `FakeProcesses(host, alive)` replaces the default processes when `alive` is given or `host` is not `HERE`;
    `logs_polls` and `watch_polls` replace their defaults when given. A seed the store does not record raises
    `AssertionError` naming the seed, a seed with a subtask under a story it does not have included; a row the run
    models refuse raises their `ValidationError`."""
    given: dict[str, Any] = {}
    if alive is not None or host != HERE:
        given["processes"] = FakeProcesses(host, alive)
    if logs_polls is not None:
        given["logs_polls"] = logs_polls
    if watch_polls is not None:
        given["watch_polls"] = watch_polls
    fakes = fake_edges(now=now, **given)
    app = wired_app(fakes)
    REPO.mkdir(parents=True, exist_ok=True)
    for path, data in (logs or {}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for seed in runs:
        _record(app, seed)
    return Wired(app.runstore, app, fakes)


def controller(**given: Any) -> RunstoreController:
    """The runstore controller of `wired(**given)`."""
    return wired(**given).runstore
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runstore/application/test_wired.py`
Expected: `6 passed`, every test well under 1 s (about 0.3 s each on this machine).

- [ ] **Step 7: See each test fail for the right reason (recipe step 4)**

One flip at a time, run `timeout 300 uv run pytest -q tests/modules/runstore/application/test_wired.py`, read the failure, then put it back:

1. In `test_a_seeded_run_reads_back_through_the_real_store`, change `status="done"` to `status="failed"`. Expected:
   FAIL, the assertion shows `('failed', ['s1']) == ('done', ['s1'])`: the status came from the real read.
2. In `test_a_seeded_checkpoint_shows_for_its_card`, change the seed's `"c1"` to `"c2"`. Expected: FAIL, the left side
   is `CheckpointShown(saved=None)`.
3. In `wired.py`, delete the three lines of the `strays` check (`strays = ...`, `if strays:`, `raise ...`). Expected:
   `test_a_seed_with_a_subtask_under_a_story_it_does_not_have_fails_naming_the_seed` FAILS with `DID NOT RAISE`.
4. In `wired.py`, change `given["processes"] = FakeProcesses(host, alive)` to
   `given["processes"] = FakeProcesses(HERE, alive)`. Expected:
   `test_wired_writes_each_log_and_builds_the_processes_of_its_host` FAILS showing `'this-host'` where `'elsewhere'`
   is expected.

Put every flip back and rerun Step 6: `6 passed`.

- [ ] **Step 8: Lint and architecture check**

Run: `uv run ruff check tests/modules/runstore/application && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. If `xarch` reports a finding, follow its `fix:` line; never edit
the profile or a guard.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runstore/application/conftest.py tests/modules/runstore/application/wired.py tests/modules/runstore/application/test_wired.py
git commit -m "$(cat <<'MSG'
tests(runstore): wired records seeds through the real runstore

RecordedRunSeed defaults to status "started": the run models refuse
"running". A subtask under a story the seed does not list fails wired,
since the real store records it and leaves an unreadable journal.

Plan-Hash: <hash from git log -1 --format=%B -- docs/superpowers/plans/rc-20-tests-runstore-afce76b5.md>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
)"
```

---

### Task 2: `test_locate_repo.py` runs the real `LocalRepoFolders`

**Files:**
- Modify: `tests/modules/runstore/application/test_locate_repo.py` (whole file, 20 lines today)

**Interfaces:**
- Consumes: `controller(**given) -> RunstoreController` from Task 1; `REPO`, `SANDBOX` from `tests.fakes.edges`;
  `LocateRepo`, `RepoLocated`, `ReadRefused` from `unlit.modules.runstore.contract`.
- Produces: nothing new. `test_locate_repo_result[located]` and `test_locate_repo_result[refused]` keep their ids.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runstore/application/test_locate_repo.py > /tmp/rc20-before.txt; cat /tmp/rc20-before.txt`
Expected: the two lines `tests/modules/runstore/application/test_locate_repo.py::test_locate_repo_result[located]` and `...[refused]`.

- [ ] **Step 2: Write the new test (it replaces the file)**

Replace the whole of `tests/modules/runstore/application/test_locate_repo.py` with:

```python
"""Use case: locate a repository."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import controller
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated

NOWHERE = SANDBOX / "nowhere"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, LocateRepo(REPO / ".." / "repo"), RepoLocated(REPO.resolve()), id="located"),
    pytest.param(
        {},
        LocateRepo(NOWHERE),
        ReadRefused("RepoDirError", f"--repo-dir {str(NOWHERE)!r} is not a directory (resolved to {NOWHERE.resolve()})"),
        id="refused",
    ),
])
def test_locate_repo_result(given, when, then):
    assert controller(**given).locate_repo(when) == then
```

`REPO` exists because `wired` makes it; `SANDBOX / "nowhere"` does not, because `conftest.py` empties the sandbox.
The `~/repo` case of the old `located` row is no longer here: `~` is the real home folder, outside the sandbox. Its
expansion is proved by the adapter's unit test (`tests/modules/runstore/adapters/`), so no id is dropped.

- [ ] **Step 3: See each row fail for the right reason (recipe step 4)**

Swap the two `then` values (put `RepoLocated(REPO.resolve())` in the `refused` row and the `ReadRefused(...)` in the
`located` row) and run `timeout 300 uv run pytest -q tests/modules/runstore/application/test_locate_repo.py`.
Expected: `2 failed`; `[located]` shows the left side `RepoLocated(root=PosixPath('.../now/repo'))`, `[refused]`
shows the left side `ReadRefused(kind='RepoDirError', message="--repo-dir '.../now/nowhere' is not a directory
...")`. Put the two `then` values back.

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runstore/application/test_locate_repo.py tests/modules/runstore/application/test_wired.py`
Expected: `8 passed`, none over 1 s.

- [ ] **Step 5: The ids did not change**

Run: `uv run pytest --collect-only -q tests/modules/runstore/application/test_locate_repo.py > /tmp/rc20-after.txt; diff /tmp/rc20-before.txt /tmp/rc20-after.txt`
Expected: no output (the last line `2 tests collected in ...s` may differ only in its time; if it does, compare with
`diff <(grep :: /tmp/rc20-before.txt) <(grep :: /tmp/rc20-after.txt)`, which must print nothing).

- [ ] **Step 6: Nothing is deleted (recipe step 7)**

Run: `grep -rlw FakeRepoFolders tests | wc -l; grep -rl "runstore.application.helpers" tests | wc -l`
Expected: both counts above 0 (about 14 and 27). So `tests/fakes/fake_repo_folders.py`, its port test, its
`LEGACY_RUNSTORE` entry and `tests/modules/runstore/application/helpers.py` all stay.

- [ ] **Step 7: The three gates**

Run: `timeout 900 uv run pytest -q; uv run ruff check; uv run xarch check --strict; uv run pytest -q tests/architecture`
Expected: all pass, `All checks passed!`, `OK: no violations`. The test map rows that name `test_locate_repo.py`
(`docs/project/engine-test-map/test_cli.md`, `README.md`) name the file only and both ids stay, so no map row changes.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runstore/application/test_locate_repo.py
git commit -m "$(cat <<'MSG'
tests(runstore): wired.py and locate_repo run the real code

test_locate_repo runs the real LocalRepoFolders against real sandbox
folders through wired.py. Both ids stay.

Where the code and the plan disagree, the code wins:
- RecordRun, RecordStory and RecordSubtaskRow take row mappings, not
  Run objects; wired.py may not import unlit.modules.runs, so
  RecordedRunSeed builds plain dicts.
- wired uses NOW of tests/fakes/edges.py (2026-01-01), not the
  2026-10-07 of helpers.py; later cards re-base where a row needs it.
- A hold needs a real folder (RepoFolderService._root), so wired makes
  REPO and each seed's repository first.
- LocateRepo of "~" is not tested here: "~" is the real home folder.
  The located row proves a ".." collapsed instead; the adapter's unit
  test proves the "~" expansion.
- The default seed status is "started": the run models refuse
  "running".
- A subtask under a story the seed does not list fails wired: the real
  store records it and leaves an unreadable journal.

Seed fields deferred: lease (Task 23), events (Task 24), phases
(Task 22).

Plan-Hash: <hash from git log -1 --format=%B -- docs/superpowers/plans/rc-20-tests-runstore-afce76b5.md>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
)"
```

The report names the measured durations of Step 4 and states that no test is over 1 s.

---

## Self-review (done while planning)

1. **Spec coverage.** 4.1 conftest: Task 1 Step 2. 4.2 `RecordedRunSeed` fields, `run_row()`, `Wired`, `wired` steps
   1 to 6, `controller`: Task 1 Step 5. 4.3 both rows: Task 2. 4.4 nothing deleted: Task 2 Step 6. Section 5 tests:
   `test_a_seeded_run_reads_back_through_the_real_store`, `test_a_seeded_checkpoint_shows_for_its_card` (Task 1),
   `test_locate_repo_result[located|refused]` (Task 2); fail-first checks: Task 1 Step 7, Task 2 Step 3. Recipe step 8
   (durations, collect-only diff, `tests/architecture`): Task 2 Steps 4, 5, 7. Section 6 error paths: AssertionError
   for a bad seed (Task 1 test 4 and the `_recorded`/`held` checks), `TypeError` for an unknown keyword (plain Python,
   no code), `RepoDirError` (Task 2 `refused`). Section 7 test map: Task 2 Step 7. Section 9 commit: Task 2 Step 8.
2. **Placeholders.** None; the `Plan-Hash` value is read at commit time by the command given, as the run requires.
3. **Type consistency.** `wired`, `controller`, `RecordedRunSeed`, `Wired` have the same names and signatures in the
   Interfaces block, the code, and both test files. The drafted files were run on this branch: `8 passed`, `ruff`
   and `xarch check --strict` clean.
4. **Review Focus.** Five lines, each with its test in Task 1 or Task 2.
<!-- task-pipeline: validated -->
