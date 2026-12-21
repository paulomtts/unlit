# RC.20 tests(runstore): wired.py and locate_repo run the real code: design

Card `afce76b5` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 20 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).

## 1. Goal

This is the first card of Story D. It gives the runstore integration tests the same rig that RCT 5.3 gives every
module: a `wired(...)` that builds the real program over the edge fakes and writes the starting state through the real
runstore controller, and an autouse fixture that empties the sandbox before every test. It then moves the one smallest
file, `test_locate_repo.py`, onto that rig, so that its two rows run the real `LocalRepoFolders` against real folders
in the sandbox. Tasks 21 to 28 consume `wired.py`; this card proves that it works.

## 2. Inherited constraints

- RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW`, `HERE`, `fake_edges`, `wired_app`, `fresh_sandbox()`
  live in `tests/fakes/edges.py`. "Each module has its own `wired(**given)` and `controller(**given)` in
  `tests/modules/<module>/application/wired.py`. They call `wired_app`, write the starting state through the real
  controllers and `App.ports`" (lines 398-401). The file is new beside the old `helpers.py`; the old helpers go with
  the last batch (Task 28).
- RCT 4.4 (line 293): `FakeRepoFolders` is a disk fake; its real implementation is `LocalRepoFolders(files)`.
- RCT 3.1 and 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`. Disk and SQLite are real,
  in the sandbox. No new `Fake*` class (`tests/architecture/test_fakes_are_edges.py`).
- RCT 7 (lines 457-474): a test keeps its path, name and row ids; an id that goes is named under `Dropped:`; an
  assertion on an own-code fake becomes an assertion on the `Result` or a real read.
- RCT 8 (lines 476-493): every test over 1 s is fixed or named in the report; the suite budget is 300 s.
- Plan, Story D (interfaces paragraph): `wired(runs: Sequence[RecordedRunSeed] = (), now: datetime = NOW,
  alive: Mapping[int, bool] | None = None, host: str = HERE, logs_polls: FakePolls | None = None,
  watch_polls: FakePolls | None = None, logs: Mapping[Path, bytes] | None = None) -> Wired` and
  `controller(**given) -> RunstoreController`. `Wired` holds `runstore`, `app`, `fakes`. `RecordedRunSeed` names a
  run's id, repository, status, lease (host, pid), stories, subtasks, phases, events and checkpoints; `wired` records
  each through the real journal.
- Plan Global Constraints and the card's rules: no `#` comments; docstrings state the contract only; no wall clock
  in tests; `uv run xarch where <path>` before a new file; three gates green; the profile,
  `tests/architecture/test_rules.py`, `tests/scenario/` and `tests/soak/` are not edited.
- `xarch where tests/modules/runstore/application/wired.py` (checked): support, integration tier. It may import the
  runstore `application/controller.py`, `application/services/`, `application/logic/`, `application/ports/`,
  `contract/`, `domain/`, `kernel/`, `bootstrap/` and `tests/fakes/`; as test code, only `tests/modules/runstore/`.
  It may **not** import runstore `adapters/` or `unlit.modules.runs`. The same verdict holds for `conftest.py` and
  `test_wired.py`.

## 3. Where the code and the plan disagree (the code wins)

1. **Row mappings, not `Run` objects.** `RecordRun`, `RecordStory`, `RecordSubtaskRow` and `RecordAttempt`
   (`unlit/modules/runstore/contract/commands.py:216-249`) take a `Mapping` as `Run.model_dump(mode="json")` gives it.
   `Run` lives in `unlit.modules.runs`, which `wired.py` may not import. `RecordedRunSeed` builds these mappings as
   plain dicts.
2. **`NOW` differs from the old helper.** `tests/modules/runstore/application/helpers.py` uses 2026-10-07T12:00Z;
   `wired` uses `NOW` of `tests/fakes/edges.py` (2026-01-01Z). Later cards re-base their timestamps on `NOW` where a
   row depends on it.
3. **A hold needs a real folder.** `hold_run` goes through `RepoFolderService._root`
   (`application/services/repo_read_service.py:18`), which raises `RepoDirError` unless the folder exists. So `wired`
   makes `REPO` (and each seed's repository) before it records anything.
4. **`LocateRepo` of `~` is not tested.** The old `located` row used `~/repo`. Over real code, `~` is the real home
   folder, outside the sandbox. The `located` row keeps its id and proves the real resolution (a `..` collapsed)
   instead. The `~` expansion is proved by the adapter's unit test; it is not dropped from the suite.

The commit message and the report name each of these.

## 4. Observable behaviour

### 4.1 `tests/modules/runstore/application/conftest.py` (new)

An autouse fixture `_empty_sandbox` that calls `fresh_sandbox()`, so every runstore application test starts in an
empty `SANDBOX`. It is `tests/modules/runs/application/conftest.py` with "runstore" in its docstring. It also runs for
the files still on `helpers.py`; they use no sandbox path, so they are not affected (the full suite proves this).

### 4.2 `tests/modules/runstore/application/wired.py` (new)

- `RecordedRunSeed`: a frozen dataclass whose fields land in this card are exactly:
  - `id: str`; `repository: Path = REPO`; `status: str = "running"`;
  - `stories: tuple[Mapping[str, object], ...] = ()`: each a `StoryRun` row mapping (required keys `card_id`,
    `title`, `level`; `status` optional);
  - `subtasks: tuple[tuple[str, Mapping[str, object]], ...] = ()`: each `(story_id, subtask mapping)`, the mapping a
    `SubtaskRun` row (required keys `card_id`, `branch`, `base_branch`; `status` optional);
  - `checkpoints: tuple[tuple[str, CheckpointEntry], ...] = ()`: each `(card_id, entry)` for `SaveCheckpoint`
    (`CheckpointEntry` is in `unlit.modules.runstore.contract`).

  A method `run_row()` gives the `RecordRun` mapping: `id`, `workflow` (`"task"`), `repo_dir` (`str(repository)`),
  `base_branch` (`"main"`), `branch_prefix` (`"t"`), `status`. These are the keys `Run` requires (read
  `unlit/modules/runs/domain/models.py`, do not import it: the models forbid unknown keys). A small builder for a
  story or subtask mapping is allowed; the field types above stay.
  Deferred, not landed here, and named in the report and commit body: `lease` (to Task 23: `release_run` ends the
  hold's lease, so a lease set inside the seed's hold does not survive it; its write path is that card's question),
  `events` (to Task 24: the record commands write events themselves; there is no separate event write), `phases` (to
  Task 22, the first card with a `record_phase` test). No field is accepted and ignored.
- `Wired`: a frozen dataclass with `runstore: RunstoreController`, `app: App`, `fakes: FakeEdges`.
- `wired(...)`, with the plan's signature:
  1. Builds `fakes = fake_edges(now=now, ...)`: `processes=FakeProcesses(host, alive)` when `alive` is given or
     `host != HERE`, else the default; `logs_polls` / `watch_polls` when given.
  2. Builds `app = wired_app(fakes)`.
  3. Makes `REPO` (`mkdir(parents=True, exist_ok=True)`), and each seed's `repository`.
  4. Writes each `logs` entry's bytes to its path (parents made).
  5. Records each seed through `app.runstore`: `hold_run(HoldRun(seed.repository, seed.id))` gives a `RunHeld` token,
     then `record_run(RecordRun(seed.run_row()))`, `record_story` per story, `record_subtask_row` per subtask,
     `save_checkpoint` per checkpoint, then `release_run(ReleaseRun(token))`. Every call's result is checked: a result
     other than `RunHeld` / `Recorded()` raises `AssertionError` naming the seed and the result, so
     a bad seed never passes silently as an empty store. A mapping the run models refuse raises pydantic's
     `ValidationError` from `record_*` (it is not a `Result`); it is left to propagate.
  6. Returns `Wired(app.runstore, app, fakes)`.
- `controller(**given)` returns `wired(**given).runstore`.
- This seed path was checked against the real code while the spec was reviewed: hold, `record_run`, `record_story`,
  `record_subtask_row`, release, then both `read_recorded_run(ReadRecordedRun("r1"))` and
  `load_run(LoadRun(REPO, "r1"))` answer the run with its story and subtask.

### 4.3 `test_locate_repo.py` (migrated)

`test_locate_repo_result` keeps its name and both ids; it imports `controller` from `wired`, not `helpers`, and no
longer imports `FakeRepoFolders`.

| id | given | when | then |
|---|---|---|---|
| `located` | `REPO` exists (made by `wired`) | `LocateRepo(REPO / ".." / "repo")` | `RepoLocated(REPO.resolve())` |
| `refused` | `SANDBOX / "nowhere"` does not exist | `LocateRepo(SANDBOX / "nowhere")` | `ReadRefused("RepoDirError", f"--repo-dir '{p}' is not a directory (resolved to {p.resolve()})")` with `p = SANDBOX / "nowhere"` |

`.resolve()` is used because the system temp folder may be a symlink. The message text comes from `RepoDirError`
(`unlit/modules/runstore/domain/errors.py:188`); copy the landed text if it differs. Both ids survive: there is no
`Dropped:` list.

### 4.4 Nothing is deleted

`FakeRepoFolders` still has other users (about 14 files), so it, its port test and its `LEGACY_RUNSTORE` entry stay
(recipe step 7). `helpers.py` stays (27 other users).

## 5. Tests

| Test | File | Tier and why |
|---|---|---|
| `test_locate_repo_result[located]` | `tests/modules/runstore/application/test_locate_repo.py` | integration: drives `locate_repo` through the real controller and `LocalRepoFolders`, wired by `bootstrap/`, and asserts the `Result` |
| `test_locate_repo_result[refused]` | same | integration: the real condition (no folder) gives `ReadRefused` |
| `test_a_seeded_run_reads_back_through_the_real_store` | `tests/modules/runstore/application/test_wired.py` (new; `xarch where`: integration tier, mirrors the runstore controller) | integration: `wired(runs=[RecordedRunSeed("r1", status="done", stories=(...), subtasks=(...))])`, then `read_recorded_run(ReadRecordedRun("r1"))` (or `load_run(LoadRun(REPO, "r1"))`, whichever reads the rows back) answers the run with that status, story and subtask. It proves the seed path writes real rows, so Task 21 does not discover a broken rig |
| `test_a_seeded_checkpoint_shows_for_its_card` | same | integration: a seed with one checkpoint; `show_run_checkpoint(ShowRunCheckpoint("r1", card_id))` answers it, so the `checkpoints` field of 4.2 is reached |

Each test is first seen failing for the right reason (recipe step 4): swap the `then` of the two `locate_repo` rows
and see each fail on the real outcome; change the seeded status in `test_wired.py` and see it fail on the read.

Recipe step 8: `uv run pytest -q --durations=10` over the three files (none over 1 s expected; the runs wired test
takes 0.9 s with real `git`, this one has none); collect-only diff of `test_locate_repo.py` before and after is empty;
`uv run pytest -q tests/architecture`.

## 6. Error paths

- A seed the real store refuses (a missing folder, a status the store rejects) fails `wired` with `AssertionError`
  naming the seed and the result (4.2 step 5), never a quiet empty store.
- `wired(**given)` with a keyword it does not have raises `TypeError` (plain Python), so a later card that needs new
  state adds the keyword (recipe step 3).
- A missing repository folder is the real `RepoDirError` path, as the `refused` row shows.

## 7. Test map

`docs/project/engine-test-map/test_cli.md:180,217` and `README.md:1486` name `test_locate_repo.py` by file only.
Both ids are kept, so no row changes. `test_wired.py` adds rows to no map file unless a meta-test asks for it.

## 8. Out of scope

- Every other runstore test file (Tasks 21 to 27) and the deletions of Task 28: `helpers.py`, the eleven runstore
  fakes, `LEGACY_RUNSTORE`, `RunJournal` / `StoreFolders` in `LEGACY_MOCKS`.
- `tests/fakes/edges.py` and `tests/fakes/scripted_agent.py`, except a needed knob as its own small commit with a test
  in `tests/acceptance/test_edges.py`. `tests/fakes/fake_board_port.py` (RC.77).
- Every other module's tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
- Any change to `unlit/`, unless a real-code test here finds an obvious bug (then fixed with a test, and written up
  in `docs/project/engine-deviations.md` when it deviates from `am`).
- The profile, `test_rules.py`, `guards.dead-code.known`, `pytest-xdist`.

## 9. Commit

`tests(runstore): wired.py and locate_repo run the real code`, its body naming the disagreements of section 3 and any
seed field deferred under 4.2, with the `Plan-Hash` trailer the run requires. No `Dropped:` list.
