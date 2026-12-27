STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 2.5 tests: the run records adapter's writes and reads — design spec

Card `999f5fc5` (Plan-Key `bootstrap-untangle/records-rows`), child of `ec4f159d`, blocked by `03c486c6` (2.4, the
holds and controls, done). Kind: refactor (tests only).

## 1. Goal

Each method of `RunstoreRunRecords` (`unlit/modules/runs/adapters/runstore_run_records.py`) that writes or reads a
record gets a unit test that pins its observable behaviour: the answer it gives (or the error it raises, with its
fields) and the exact command it sends to the `runstore` controller. With this card, every variant of every `Result`
the adapter matches has a row in `tests/modules/runs/adapters/test_runstore_run_records.py`. No product code changes.

## 2. Inherited constraints

- Parent spec `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` (branch `docs/bootstrap-untangle-spec`):
  - line 49, `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` "with a row for every
    variant of every `Result` it matches".
  - §D5, lines 241–250: the test hands the adapter "a small private class, written in the test file, that answers a
    `Result` of the provider's contract and keeps the commands it was sent"; "a unit test may import neither
    `bootstrap/` nor another module's controller"; "Nothing is added to `tests/fakes/`".
  - §5.3, lines 322–323: "one case for every variant of every `Result` the adapter matches, asserting the port's answer,
    or the raised error with its fields, and the command sent".
- Parent plan `docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`:
  - section `records-rows` (lines 183–191): the list of methods this card covers, estimate 230.
  - "Rules that bind every task" (lines 66–79): new tests written first; a private stub class in the test file; no
    `#` comments; docstrings state the contract only; `architecture/unlit/unlit.yaml`, `tests/architecture/`,
    `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched; the only edits to existing tests are the ones the task
    names; every task leaves the three gates green on its own; a met stop condition stops the task.
- `CLAUDE.md`: a card changes at most about 300 lines (`git diff -M --numstat`); temp files only through `tempfile` or
  `tmp_path`; tests run real code, only an edge is faked.
- Where the card and the plan differ, the card is right (card text).

## 3. Files

- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (428 lines now; about +230). Nothing else.
- Every existing test function stays byte-for-byte as it is. Only these existing parts change:
  - the module docstring (lines 1–7) grows to name the writes and reads (contract only, see §7);
  - the import block (lines 8–47) gains the names in §4;
  - the stub `_Answering` (lines 54–97) gains the methods in §5.
- The existing fixtures are reused, not redefined: `REPO_DIR`, `ROOT`, `STARTED`, `FULL_RUN`, `HOLDER`, `LEASE`, and the
  helper `_located(result)` (line 249), which locates `REPO_DIR` (answered `ROOT`), then sets `runstore.result`; its
  `asked` starts with `LocateRepo(REPO_DIR)`.

## 4. Imports the tests need

- `unlit.modules.runs.domain.errors`: `ControlRefusedError` (added to the existing import line).
- `unlit.modules.runs.domain.resume`: `CheckpointFloor`, `RunCheckpoint`.
- `unlit.modules.runs.domain.control_request`: `ControlRequest`.
- `unlit.modules.runstore.contract` (added to the existing block, kept sorted for ruff): `CheckpointCardsShown`,
  `CheckpointEntry`, `CheckpointShown`, `ClaimFound`, `ControlRecord`, `ControlRecorded`, `ControlRequestRefused`,
  `FindLiveClaim`, `FloorEntry`, `LeaseShown`, `ListCheckpointCards`, `LoadRun`, `RecordAttempt`, `RecordNotice`,
  `Recorded`, `RecordRefused`, `RecordRun`, `RecordStory`, `RecordSubtaskRow`, `RequestControl`, `RunLoaded`,
  `SavedEntry`, `ShowCheckpoint`, `ShowLiveLease`, `ShowOpenCheckpoint`, `ShowRunCheckpoint`.
- Nothing from `unlit.modules.runstore.domain` and nothing from `bootstrap/`. `ControlRecord.row` is typed as runstore's
  `ControlRow`, which the contract does not export; the adapter reads only `row.requested_at`, and `ControlRecord` is a
  plain frozen dataclass, so the test builds it with a stand-in row `types.SimpleNamespace(requested_at=...)`.

## 5. The stub

`_Answering(result)` stands for `runstore`'s controller: each method appends its command to `asked` and answers
`self.result`. This card adds, in the same style (`def name(self, cmd: <Command>) -> Any`):

`record_run`, `record_story`, `record_subtask_row`, `record_attempt`, `record_notice`, `load_run`, `show_checkpoint`,
`show_run_checkpoint`, `show_open_checkpoint`, `find_live_claim`, `show_live_lease`, `list_checkpoint_cards`,
`request_control`.

The stub has no other behaviour. Note the store's method for subtasks is `record_subtask_row` with the command
`RecordSubtaskRow`, while the port's method is `record_subtask`.

## 6. Behaviour to pin, and the tests that prove it

All tests are **unit tier**: they drive one adapter class against a stub of another module's controller and check what
it translates (§D5, line 249); no child process, git, clock, file system or real store is involved. Every case asserts
the port's answer, or the raised error's `kind` and `message`, together with the full `runstore.asked` list, in one
tuple comparison, in the file's existing style. Names below are the suggested test names; tables are
`pytest.mark.parametrize` with `ids`.

### 6.1 The four record writes (adapter lines 197–209, `_written` 271–273; `RecordRowResult = Recorded | RecordRefused`)

None of the four needs a repository: they are called on an adapter with no `locate`, and `asked` holds exactly the one
command. One table of four rows names, per method: the call, and the command it must send:

| id | call | command sent |
|---|---|---|
| `run` | `record_run(FULL_RUN)` | `RecordRun(FULL_RUN.model_dump(mode="json"))` |
| `story` | `record_story(story)` | `RecordStory(story.model_dump(mode="json"))` |
| `subtask` | `record_subtask("story-3", subtask)` | `RecordSubtaskRow("story-3", subtask.model_dump(mode="json"))` |
| `attempt` | `record_attempt("story-3", "card-7", "explore", attempt)` | `RecordAttempt("story-3", "card-7", "explore", attempt.model_dump(mode="json"))` |

with `story = FULL_RUN.stories[0]`, `subtask = story.subtasks[0]`, `attempt = subtask.phases[0].attempts[0]`.

- `test_each_write_sends_the_records_json_dump` (table × `Recorded()`): the answer is `None`; `asked == [command]`.
- `test_a_refused_write_raises_records_refused_error` (table × `RecordRefused("StoreBusyError", "busy")`): raises
  `RecordsRefusedError` with `kind == "StoreBusyError"`, `message == "busy"`; `asked == [command]`.

The JSON dump matters: `mode="json"` turns `Path` and `datetime` into strings, so the expected command is built from the
dump, and a dump without `mode="json"` would not compare equal (`FULL_RUN` carries paths and datetimes).

### 6.2 `record_notice` (adapter lines 211–214; result ignored)

- `test_record_notice_sends_the_payload_as_a_plain_dict`: `record_notice("limit", MappingProxyType({"wait": 5}),
  story_id="story-3", card_id="card-7")` answered `Recorded()` returns `None` and sends
  `RecordNotice("limit", {"wait": 5}, "story-3", "card-7")` (its `phase` stays `None`). Because a `MappingProxyType`
  compares equal to a `dict`, the test also asserts `type(runstore.asked[0].payload) is dict`.
- `test_a_refused_notice_is_dropped`: the same call answered `RecordRefused("StoreBusyError", "busy")` returns `None`
  without raising, with the same single command sent.
- Neither needs a `locate`.

### 6.3 `load_run` (adapter lines 216–221; `LoadRunResult = RunLoaded | ReadRefused`)

Through `_located(...)`; the command is `LoadRun(ROOT, "run-1")`, after `LocateRepo(REPO_DIR)`.

- `test_load_run_answers_the_stored_run`: `RunLoaded(FULL_RUN.model_dump(mode="json"))` → the answer equals
  `FULL_RUN` (validated back as `runs.Run`).
- `test_load_run_answers_none_for_an_unknown_run`: `RunLoaded(None)` → `None`.
- `test_a_refused_load_raises_records_refused_error`: `ReadRefused("StoreReadError", "unreadable")` →
  `RecordsRefusedError("StoreReadError", "unreadable")`.

### 6.4 The three checkpoint reads (adapter lines 223–230, `_shown` 276–281, `_checkpoint` 284–297)

None needs a `locate`. Calls and commands:

| id | call | command sent |
|---|---|---|
| `latest` | `latest_checkpoint("card-7")` | `ShowCheckpoint("card-7", False)` |
| `run-all` | `run_checkpoint("run-1", "card-7")` | `ShowRunCheckpoint("run-1", "card-7", False)` |
| `run-turn` | `run_checkpoint("run-1", "card-7", turn_only=True)` | `ShowRunCheckpoint("run-1", "card-7", True)` |
| `open` | `latest_open_checkpoint("card-7", "task")` | `ShowOpenCheckpoint("card-7", "task")` |

Fixtures: `SAVED = SavedEntry("run-1", "card-7", 3, CheckpointEntry("task", "d1", "turn", {"turn": 2}, STARTED,
FloorEntry("explore", 1, "run-0", 2)))`, and `SAVED_NO_FLOOR`, the same with `floor=None`. Expected
`RunCheckpoint(run_id="run-1", card_id="card-7", seq=3, workflow="task", digest="d1", reason="turn",
agent={"turn": 2}, saved_at=STARTED, floor=CheckpointFloor("explore", 1, "run-0", 2))`, and the same with
`floor=None`.

- `test_a_checkpoint_read_answers_the_checkpoint_with_its_floor` (table × `CheckpointShown(SAVED)`): every field of the
  saved entry, the floor's four included, arrives in the `RunCheckpoint`; `asked == [command]`.
- `test_a_checkpoint_read_without_a_floor_answers_floor_none` (table × `CheckpointShown(SAVED_NO_FLOOR)`).
- `test_a_checkpoint_read_answers_none_when_nothing_is_saved` (table × `CheckpointShown(None)`).
- `test_a_refused_checkpoint_read_raises_records_refused_error`: each method answered its declared refusal —
  `latest` with `RecordRefused(...)` (`ShowCheckpointResult = CheckpointShown | RecordRefused`), and `run-all`,
  `run-turn`, `open` with `ReadRefused(...)` (their results are `CheckpointShown | ReadRefused`) — raises
  `RecordsRefusedError` with the refusal's `kind` and `message`. Both arms of `_shown`'s `case RecordRefused | ReadRefused`
  thus get a row, and no method is answered a variant its `Result` does not declare.

### 6.5 `live_claim` (adapter lines 232–237; `FindLiveClaimResult = ClaimFound | ReadRefused`)

Through `_located(...)`; the keys are given as a list (`["card:c1", "branch:b"]`) and must be sent as a tuple:
`FindLiveClaim(ROOT, ("card:c1", "branch:b"), "run-1")` (called with `excluding="run-1"`).

- found: `ClaimFound(ClaimEntry("card:c1", HOLDER))` → `ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED)`.
- none: `ClaimFound(None)` → `None`.
- refused: `ReadRefused(...)` → `RecordsRefusedError` with its kind and message.

### 6.6 `live_lease` (adapter lines 251–256; `ShowLiveLeaseResult = LeaseShown | ReadRefused`)

Through `_located(...)`; the command is `ShowLiveLease(ROOT, "run-1")`.

- found: `LeaseShown(HOLDER)` → `LEASE`. none: `LeaseShown(None)` → `None`. refused: `ReadRefused(...)` →
  `RecordsRefusedError`.

§6.5 and §6.6 may share one found/none table and one refused table, or be separate tests; either way each of the six
outcomes is one row.

### 6.7 `checkpoint_cards` (adapter lines 258–263; `ListCheckpointCardsResult = CheckpointCardsShown | ReadRefused`)

No `locate`; the command is `ListCheckpointCards("run-1")`.

- `CheckpointCardsShown((("c1", "task"), ("c2", "step")))` → `[("c1", "task"), ("c2", "step")]`, and the answer is a
  `list` (asserted with `type(answer) is list`, since a tuple would not compare equal to a list but the type is the
  contract).
- `ReadRefused(...)` → `RecordsRefusedError` with its kind and message.

### 6.8 `request_control` (adapter lines 239–249; `RequestControlResult = ControlRecorded | ControlRequestRefused`)

No `locate`: `repo_dir` is sent as given. The command is `RequestControl("run-1", "pause", REPO_DIR)`.

- `test_request_control_answers_what_the_store_recorded`, two rows, `already` true and false, the asked command
  differing from the effective one so the two fields cannot be confused: `ControlRecorded(ControlRecord(row,
  already, "cancel"))` with `row = SimpleNamespace(requested_at=STARTED)` (row `already`) or `ENDED` (row `new`) →
  `ControlRequest(command="pause", effective="cancel", requested_at=<the row's time>, already_requested=already)`.
  Every field of `ControlRequest` is checked by the equality.
- `test_a_refused_control_request_raises_control_refused_error`: `ControlRequestRefused("LeaseLostError", "no live
  lease")` → `ControlRefusedError` with `kind == "LeaseLostError"`, `message == "no live lease"`; not a
  `RecordsRefusedError`.

## 7. Module docstring

The docstring keeps everything it says now and adds, in the same register (contract only, no history): the four
record writes send the record's JSON dump with no repository needed and raise a store refusal as `RecordsRefusedError`;
a notice is sent with its payload as a plain `dict` and its refusal is dropped; the reads answer the stored run,
checkpoint (with its floor or none), claim, lease or card pairs, or `None` when nothing is stored, and raise a refusal
as `RecordsRefusedError`; a control request answers what the store recorded and raises its refusal as
`ControlRefusedError`.

## 8. The coverage check at the end

After writing, read every `match` and `isinstance` in the adapter against the file. Every arm needs a row:

| Adapter site | Arms | Covered by |
|---|---|---|
| `locate` 132–137 | `RepoLocated`, `ReadRefused` | existing |
| `_held` 144–152 | `RunHeld`, `LeaseHeld`, `ClaimHeld`, `HoldRefused` | existing |
| `_adopted` 168–172 | `RunAdopted`, `LeaseNotHeld`, `HoldRefused` | existing |
| `took_over` 186–188 | holder, `None` | existing |
| `_written` 271–273 | `Recorded`, `RecordRefused` | §6.1 |
| `record_notice` 214 | `Recorded`, `RecordRefused` (dropped) | §6.2 |
| `load_run` 217–221 | `RunLoaded(run)`, `RunLoaded(None)`, `ReadRefused` | §6.3 |
| `_shown` 277–281 | `CheckpointShown(saved)` with and without floor, `CheckpointShown(None)`, `RecordRefused`, `ReadRefused` | §6.4 |
| `live_claim` 233–237 | `ClaimFound(claim)`, `ClaimFound(None)`, `ReadRefused` | §6.5 |
| `request_control` 240–249 | `ControlRecorded`, `ControlRequestRefused` | §6.8 |
| `live_lease` 252–256 | `LeaseShown(holder)`, `LeaseShown(None)`, `ReadRefused` | §6.6 |
| `checkpoint_cards` 259–263 | `CheckpointCardsShown`, `ReadRefused` | §6.7 |

A variant with no row is missing work, not something to skip.

## 9. Error paths summary

| Store answer | Port behaviour |
|---|---|
| `RecordRefused` to a record write | raises `RecordsRefusedError(kind, message)` |
| `RecordRefused` to `record_notice` | returns `None`, nothing raised |
| `RecordRefused` / `ReadRefused` to a checkpoint read | raises `RecordsRefusedError(kind, message)` |
| `ReadRefused` to `load_run`, `live_claim`, `live_lease`, `checkpoint_cards` | raises `RecordsRefusedError(kind, message)` |
| `ControlRequestRefused` | raises `ControlRefusedError(kind, message)` |

## 10. Out of scope

- The holds, adoptions, hand-on and control calls (`hold`, `adopt`, `hand_off`, `set_holder`, `release_handed_off`,
  `took_over`, `controlled`, `controlled_async`): card 2.4 (`03c486c6`), already in the file.
- The "before any `locate`" refusal: already covered by the existing `locate` tests (lines 133–152); not repeated per
  read.
- Any change to the adapter or any other product code. If a row reveals an adapter bug, stop and report it; do not
  change the adapter in this card.
- The tests that reach the adapters through `bootstrap/` (parent spec §5.4) and the other adapters' moves (S3 onward):
  sibling cards.
- Anything in `tests/fakes/`, `tests/architecture/`, `tests/recordings/`, `architecture/unlit/unlit.yaml`, `ruff.toml`,
  `pyproject.toml`.

## 11. Stop conditions

- The change passes 300 changed lines (`git diff -M --numstat`): stop and say so. The tables in §6 are the lever to
  stay under it (about 230 expected).
- An existing assertion turns red: a mistake to find, not a test to change.
- A row can only be written by importing `runstore`'s domain or `bootstrap/`, or by adding to `tests/fakes/`: stop
  and say so.

## 12. Gates

All green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
`guards.no-comments` holds: no `#` comments in the test file.

---

# 2.5 tests: the run records adapter's writes and reads — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin, with unit tests, what every write and read of `RunstoreRunRecords` answers (or raises, with its fields)
and the exact command it sends to the `runstore` controller, so every variant of every `Result` the adapter matches has
a row.

**Architecture:** Tests only. One file grows: `tests/modules/runs/adapters/test_runstore_run_records.py`. Its private
stub `_Answering` (the stand-in for `runstore`'s controller: every method appends its command to `asked` and answers
`self.result`) gains one method per store call. The new tests are tables (`pytest.mark.parametrize`): each row names
a call on the adapter (a `lambda records: ...`) and the command it must send, so one test body covers several methods.

**Tech Stack:** Python 3.13, pytest (sync tests only), ruff, xarch.

**Spec:** `docs/superpowers/specs/2-5-tests-the-run-999f5fc5.md` (prepended above).

## Global Constraints

- No product code changes. Only `tests/modules/runs/adapters/test_runstore_run_records.py` changes.
- Card ≤ 300 changed lines (`git diff -M --numstat` against the branch base). This plan adds 284 lines and changes 2
  (checked: Task 1 +80, Task 2 +159, Task 3 +46/−3). Do not add lines the plan does not show; the budget is tight.
- No `#` comments in `tests/` (tool directives like `# noqa` excepted; none are needed). Docstrings state the contract
  only.
- The stub stays private to the test file; nothing is added to `tests/fakes/`. Import nothing from
  `unlit.modules.runstore.domain` and nothing from `unlit/bootstrap/`; `ControlRecord`, `SavedEntry`, `CheckpointEntry`,
  `FloorEntry`, `ClaimEntry` come from `unlit.modules.runstore.contract`, which re-exports them.
- `ControlRecord.row` is typed as runstore's `ControlRow`, which the contract does not export; the tests build it with
  `types.SimpleNamespace(requested_at=...)`, since the adapter reads only `row.requested_at`.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched.
- Every existing test function stays byte-for-byte. An existing assertion that turns red is a mistake to find, not a
  test to change.
- A new test that fails against the current adapter (after its stub method exists) shows a fault: stop and report it
  in the card's result; do not change the adapter or the assertion.
- Run only the named test file, `uv run ruff check`, and `uv run xarch check --strict`; never the whole suite.
- Ruff selects `PT` (`parametrize-names-type = "csv"`, `parametrize-values-type = "list"`,
  `parametrize-values-row-type = "tuple"`) and `I` (import sorting, case-insensitive). The import edits below are
  already in sorted position; if ruff still reports `I001`, run
  `uv run ruff check --fix tests/modules/runs/adapters/test_runstore_run_records.py` (it only reorders imports).
- Line length is 140.

## Review Focus

1. Claim keys given as a generator, and no excluded run, must arrive as a tuple and `None` in `FindLiveClaim` — Task 2
   adds `test_live_claim_sends_keys_given_as_a_generator_as_a_tuple`.
2. A notice given without coordinates must send `None` for `story_id`, `card_id`, `phase` and `attempt` — Task 1 adds
   `test_a_notice_without_coordinates_sends_none_for_each`.
3. A control request on an adapter that has located a repository must still send the `repo_dir` it was given, not the
   located store root — Task 3 adds `test_request_control_sends_the_repository_as_given_after_a_locate`.
4. A run that saved no checkpoint card must answer an empty `list`, not a tuple — Task 2's
   `test_checkpoint_cards_answers_the_pairs_as_a_list` has the row `none` (`()` → `[]`, type `list`).
5. A refused notice must be dropped while a refused row write raises — Task 1 pins both in neighbouring tests over the
   same `RecordRefused("StoreBusyError", "busy")`, so a change that makes notices raise, or writes swallow, turns red.

---

### Task 1: The stub answers record writes; the write and notice rows

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (imports at lines 8–47, stub `_Answering` at
  lines 54–97, new tests appended after the last line, 428)

**Interfaces:**
- Consumes (already in the file): `_Answering(result)` with `.result` and `.asked: list[object]`; `FULL_RUN`
  (`runs.Run`, one story `story-3` → one subtask `card-7` → one phase `explore` → one attempt); `RunstoreRunRecords`;
  `RecordsRefusedError` (fields `kind`, `message`).
- Produces: stub methods `record_run(cmd: RecordRun)`, `record_story(cmd: RecordStory)`,
  `record_subtask_row(cmd: RecordSubtaskRow)`, `record_attempt(cmd: RecordAttempt)`, `record_notice(cmd: RecordNotice)`,
  each `-> Any`; module constants `STORY`, `SUBTASK`, `ATTEMPT`, `WRITES`, `WRITE_IDS`; the import of
  `collections.abc.Callable` that Task 2 reuses.

- [ ] **Step 1: Add the imports**

In the standard-library block, after `import json` add:

```python
from collections.abc import Callable
```

and after `from pathlib import Path` add:

```python
from types import MappingProxyType
```

In `from unlit.modules.runstore.contract import (...)`, between `    ReadRefused,` and `    ReleaseHandedOff,` insert:

```python
    RecordAttempt,
    Recorded,
    RecordNotice,
    RecordRefused,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
```

- [ ] **Step 2: Write the failing tests**

Append to the end of the file (after `test_controlled_async_hands_back_the_value_of_the_work`), keeping two blank lines
before the first new line:

```python
STORY = FULL_RUN.stories[0]
SUBTASK = STORY.subtasks[0]
ATTEMPT = SUBTASK.phases[0].attempts[0]
WRITES = [
    (lambda records: records.record_run(FULL_RUN), RecordRun(FULL_RUN.model_dump(mode="json"))),
    (lambda records: records.record_story(STORY), RecordStory(STORY.model_dump(mode="json"))),
    (lambda records: records.record_subtask("story-3", SUBTASK), RecordSubtaskRow("story-3", SUBTASK.model_dump(mode="json"))),
    (lambda records: records.record_attempt("story-3", "card-7", "explore", ATTEMPT),
     RecordAttempt("story-3", "card-7", "explore", ATTEMPT.model_dump(mode="json"))),
]
WRITE_IDS = ["run", "story", "subtask", "attempt"]


@pytest.mark.parametrize("write, sent", WRITES, ids=WRITE_IDS)
def test_each_write_sends_the_records_json_dump(write: Callable[[RunstoreRunRecords], None], sent: object):
    runstore = _Answering(Recorded())

    answer = write(RunstoreRunRecords(runstore))

    assert (answer, runstore.asked) == (None, [sent])


@pytest.mark.parametrize("write, sent", WRITES, ids=WRITE_IDS)
def test_a_refused_write_raises_records_refused_error(write: Callable[[RunstoreRunRecords], None], sent: object):
    runstore = _Answering(RecordRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        write(RunstoreRunRecords(runstore))

    assert (raised.value.kind, raised.value.message, runstore.asked) == ("StoreBusyError", "busy", [sent])


@pytest.mark.parametrize("result", [Recorded(), RecordRefused("StoreBusyError", "busy")], ids=["recorded", "refused"])
def test_record_notice_sends_the_payload_as_a_plain_dict_and_drops_a_refusal(result: Recorded | RecordRefused):
    runstore = _Answering(result)

    answer = RunstoreRunRecords(runstore).record_notice(
        "limit", MappingProxyType({"wait": 5}), story_id="story-3", card_id="card-7")

    assert (answer, runstore.asked, [type(cmd.payload) for cmd in runstore.asked]) == (
        None, [RecordNotice("limit", {"wait": 5}, "story-3", "card-7")], [dict])


def test_a_notice_without_coordinates_sends_none_for_each():
    runstore = _Answering(Recorded())

    RunstoreRunRecords(runstore).record_notice("warning", {"text": "bwrap is missing"})

    assert runstore.asked == [RecordNotice("warning", {"text": "bwrap is missing"}, None, None, None, None)]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: the 11 new tests FAIL with `AttributeError: '_Answering' object has no attribute 'record_run'` (and
`record_story`, `record_subtask_row`, `record_attempt`, `record_notice`); the 35 existing tests pass.

- [ ] **Step 4: Extend the stub**

In `class _Answering`, after the last method (`apply_controls_async`, ending `return ControlsApplied(await cmd.work)`),
add:

```python
    def record_run(self, cmd: RecordRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_story(self, cmd: RecordStory) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_attempt(self, cmd: RecordAttempt) -> Any:
        self.asked.append(cmd)
        return self.result

    def record_notice(self, cmd: RecordNotice) -> Any:
        self.asked.append(cmd)
        return self.result
```

(One blank line between methods, two blank lines between the class and `test_a_located_repository_is_the_store_root`.)

- [ ] **Step 5: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: 46 passed.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "tests(runs): the run records' writes send the record's JSON dump and a refused notice is dropped"
```

(The commit message needs the `Plan-Hash:` trailer of this plan, as the earlier card commits carry; copy it from the
`docs:` commit that added this plan.)

---

### Task 2: The stub answers reads; the read rows

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (imports, stub `_Answering`, new tests appended
  after Task 1's last test)

**Interfaces:**
- Consumes: Task 1's `Callable` import and the stub methods; existing `_located(result) -> tuple[_Answering,
  RunstoreRunRecords]` (sends `LocateRepo(REPO_DIR)`, answered `RepoLocated(ROOT)`, then sets `runstore.result`);
  existing `CLAIMS = ["card:c1", "branch:b"]`, `HOLDER = HolderEntry("run-0", 7, "host-a", STARTED)`,
  `LEASE = LeaseHolder("run-0", 7, "host-a", STARTED)`, `STARTED`, `ROOT`, `REPO_DIR`, `FULL_RUN`, `ClaimHolder`.
- Produces: stub methods `load_run`, `show_checkpoint`, `show_run_checkpoint`, `show_open_checkpoint`,
  `find_live_claim`, `show_live_lease`, `list_checkpoint_cards`, each `(self, cmd: <Command>) -> Any`; constants
  `FIND`, `LOCATED_READS`, `SAVED`, `CHECKPOINT`, `UNLOCATED_READS`, `CHECKPOINT_READS`.

- [ ] **Step 1: Add the imports**

In the standard-library block, between `from collections.abc import Callable` and `from datetime import UTC, datetime`
add:

```python
from dataclasses import replace
```

After `from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError, RecordsRefusedError` add:

```python
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
```

In `from unlit.modules.runstore.contract import (...)` insert, each at its sorted place:

- after `    ApplyControlsAsync,`:

```python
    CheckpointCardsShown,
    CheckpointEntry,
    CheckpointShown,
```

- after `    ClaimEntry,`: `    ClaimFound,`
- after `    ControlsApplied,` (before `    HandOffRun,`):

```python
    FindLiveClaim,
    FloorEntry,
```

- after `    LeaseNotHeld,`:

```python
    LeaseShown,
    ListCheckpointCards,
    LoadRun,
```

- after `    RunHeld,`:

```python
    RunLoaded,
    SavedEntry,
```

- after `    SetLeaseHolder,`:

```python
    ShowCheckpoint,
    ShowLiveLease,
    ShowOpenCheckpoint,
    ShowRunCheckpoint,
```

- [ ] **Step 2: Write the failing tests**

Append to the end of the file (after `test_a_notice_without_coordinates_sends_none_for_each`), two blank lines first:

```python
FIND = FindLiveClaim(ROOT, ("card:c1", "branch:b"), "run-1")
LOCATED_READS = {
    "load-run": (lambda records: records.load_run("run-1"), LoadRun(ROOT, "run-1")),
    "live-claim": (lambda records: records.live_claim(CLAIMS, excluding="run-1"), FIND),
    "live-lease": (lambda records: records.live_lease("run-1"), ShowLiveLease(ROOT, "run-1")),
}


@pytest.mark.parametrize(
    "read, result, expected",
    [
        ("load-run", RunLoaded(FULL_RUN.model_dump(mode="json")), FULL_RUN),
        ("load-run", RunLoaded(None), None),
        ("live-claim", ClaimFound(ClaimEntry("card:c1", HOLDER)), ClaimHolder("card:c1", "run-0", 7, "host-a", STARTED)),
        ("live-claim", ClaimFound(None), None),
        ("live-lease", LeaseShown(HOLDER), LEASE),
        ("live-lease", LeaseShown(None), None),
    ],
    ids=["run-stored", "run-unknown", "claim-held", "claim-free", "lease-live", "lease-none"],
)
def test_a_located_read_answers_what_the_store_holds(read: str, result: object, expected: object):
    call, sent = LOCATED_READS[read]
    runstore, records = _located(result)

    answer = call(records)

    assert (answer, runstore.asked) == (expected, [LocateRepo(REPO_DIR), sent])


@pytest.mark.parametrize("read", list(LOCATED_READS))
def test_a_refused_located_read_raises_records_refused_error(read: str):
    call, sent = LOCATED_READS[read]
    runstore, records = _located(ReadRefused("StoreReadError", "unreadable"))

    with pytest.raises(RecordsRefusedError) as raised:
        call(records)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "StoreReadError", "unreadable", [LocateRepo(REPO_DIR), sent])


def test_live_claim_sends_keys_given_as_a_generator_as_a_tuple():
    runstore, records = _located(ClaimFound(None))

    records.live_claim((key for key in CLAIMS), excluding=None)

    assert runstore.asked == [LocateRepo(REPO_DIR), FindLiveClaim(ROOT, ("card:c1", "branch:b"), None)]


SAVED = SavedEntry("run-1", "card-7", 3, CheckpointEntry("task", "d1", "turn", {"turn": 2}, STARTED,
                                                         FloorEntry("explore", 1, "run-0", 2)))
CHECKPOINT = RunCheckpoint(run_id="run-1", card_id="card-7", seq=3, workflow="task", digest="d1", reason="turn",
                           agent={"turn": 2}, saved_at=STARTED, floor=CheckpointFloor("explore", 1, "run-0", 2))
UNLOCATED_READS = {
    "latest": (lambda records: records.latest_checkpoint("card-7"), ShowCheckpoint("card-7", False)),
    "run-all": (lambda records: records.run_checkpoint("run-1", "card-7"), ShowRunCheckpoint("run-1", "card-7", False)),
    "run-turn": (lambda records: records.run_checkpoint("run-1", "card-7", turn_only=True),
                 ShowRunCheckpoint("run-1", "card-7", True)),
    "open": (lambda records: records.latest_open_checkpoint("card-7", "task"), ShowOpenCheckpoint("card-7", "task")),
    "checkpoint-cards": (lambda records: records.checkpoint_cards("run-1"), ListCheckpointCards("run-1")),
}
CHECKPOINT_READS = ["latest", "run-all", "run-turn", "open"]


@pytest.mark.parametrize(
    "saved, expected",
    [
        (SAVED, CHECKPOINT),
        (replace(SAVED, checkpoint=replace(SAVED.checkpoint, floor=None)), replace(CHECKPOINT, floor=None)),
        (None, None),
    ],
    ids=["with-floor", "without-floor", "nothing-saved"],
)
@pytest.mark.parametrize("read", CHECKPOINT_READS)
def test_a_checkpoint_read_answers_the_saved_checkpoint(read: str, saved: SavedEntry | None, expected: RunCheckpoint | None):
    call, sent = UNLOCATED_READS[read]
    runstore = _Answering(CheckpointShown(saved))

    answer = call(RunstoreRunRecords(runstore))

    assert (answer, runstore.asked) == (expected, [sent])


@pytest.mark.parametrize(
    "pairs, expected", [((("c1", "task"), ("c2", "step")), [("c1", "task"), ("c2", "step")]), ((), [])], ids=["two", "none"])
def test_checkpoint_cards_answers_the_pairs_as_a_list(pairs: tuple[tuple[str, str], ...], expected: list[tuple[str, str]]):
    runstore = _Answering(CheckpointCardsShown(pairs))

    answer = RunstoreRunRecords(runstore).checkpoint_cards("run-1")

    assert (answer, type(answer), runstore.asked) == (expected, list, [ListCheckpointCards("run-1")])


@pytest.mark.parametrize(
    "read, refusal",
    [
        ("latest", RecordRefused("StoreBusyError", "busy")),
        ("run-all", ReadRefused("StoreReadError", "unreadable")),
        ("run-turn", ReadRefused("StoreReadError", "unreadable")),
        ("open", ReadRefused("StoreReadError", "unreadable")),
        ("checkpoint-cards", ReadRefused("StoreReadError", "unreadable")),
    ],
    ids=["latest", "run-all", "run-turn", "open", "checkpoint-cards"],
)
def test_a_refused_read_raises_records_refused_error(read: str, refusal: RecordRefused | ReadRefused):
    call, sent = UNLOCATED_READS[read]
    runstore = _Answering(refusal)

    with pytest.raises(RecordsRefusedError) as raised:
        call(RunstoreRunRecords(runstore))

    assert (raised.value.kind, raised.value.message, runstore.asked) == (refusal.kind, refusal.message, [sent])
```

What the tables pin, per spec section: `test_a_located_read_answers_what_the_store_holds` covers §6.3 (stored and
unknown run), §6.5 (claim held and free) and §6.6 (lease live and none); `test_a_refused_located_read_raises_records_refused_error`
the `ReadRefused` arm of all three. `test_a_checkpoint_read_answers_the_saved_checkpoint` is 4 reads × 3 answers
(§6.4 with floor, without floor, nothing saved); `test_a_refused_read_raises_records_refused_error` answers `latest`
with `RecordRefused` (its declared refusal) and `run-all`, `run-turn`, `open`, `checkpoint-cards` with `ReadRefused`
(§6.4, §6.7). `test_checkpoint_cards_answers_the_pairs_as_a_list` asserts the answer's type is `list` (§6.7).

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: the 29 new tests FAIL with `AttributeError: '_Answering' object has no attribute ...` (`load_run`,
`find_live_claim`, `show_live_lease`, `show_checkpoint`, `show_run_checkpoint`, `show_open_checkpoint`,
`list_checkpoint_cards`); the 46 earlier tests pass.

- [ ] **Step 4: Extend the stub**

In `class _Answering`, after `record_notice` (Task 1), add:

```python
    def load_run(self, cmd: LoadRun) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_checkpoint(self, cmd: ShowCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> Any:
        self.asked.append(cmd)
        return self.result

    def find_live_claim(self, cmd: FindLiveClaim) -> Any:
        self.asked.append(cmd)
        return self.result

    def show_live_lease(self, cmd: ShowLiveLease) -> Any:
        self.asked.append(cmd)
        return self.result

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> Any:
        self.asked.append(cmd)
        return self.result
```

- [ ] **Step 5: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: 75 passed.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "tests(runs): the run records' reads answer what the store holds or raise its refusal"
```

(With this plan's `Plan-Hash:` trailer, as in Task 1.)

---

### Task 3: The stub answers control requests; the control rows; the module docstring

**Files:**
- Modify: `tests/modules/runs/adapters/test_runstore_run_records.py` (module docstring line 7, imports, stub
  `_Answering`, new tests appended after Task 2's last test)

**Interfaces:**
- Consumes: Task 1's `MappingProxyType` import line; existing `_located`, `STARTED`, `ENDED`, `REPO_DIR`, `LocateRepo`.
- Produces: stub method `request_control(self, cmd: RequestControl) -> Any`. Nothing later depends on this task.

- [ ] **Step 1: Add the imports**

Replace `from types import MappingProxyType` with:

```python
from types import MappingProxyType, SimpleNamespace
```

Replace `from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError, RecordsRefusedError` with:

```python
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
```

In `from unlit.modules.runstore.contract import (...)`: after `    ClaimHeld,` insert

```python
    ControlRecord,
    ControlRecorded,
    ControlRequestRefused,
```

and after `    RepoLocated,` insert `    RequestControl,`.

- [ ] **Step 2: Write the failing tests**

Append to the end of the file (after `test_a_refused_read_raises_records_refused_error`), two blank lines first:

```python
@pytest.mark.parametrize("requested_at, already", [(STARTED, True), (ENDED, False)], ids=["already", "new"])
def test_request_control_answers_what_the_store_recorded(requested_at: datetime, already: bool):
    runstore = _Answering(ControlRecorded(ControlRecord(SimpleNamespace(requested_at=requested_at), already, "cancel")))

    answer = RunstoreRunRecords(runstore).request_control("run-1", "pause", REPO_DIR)

    assert (answer, runstore.asked) == (
        ControlRequest(command="pause", effective="cancel", requested_at=requested_at, already_requested=already),
        [RequestControl("run-1", "pause", REPO_DIR)])


def test_a_refused_control_request_raises_control_refused_error():
    runstore = _Answering(ControlRequestRefused("LeaseLostError", "no live lease"))

    with pytest.raises(ControlRefusedError) as raised:
        RunstoreRunRecords(runstore).request_control("run-1", "pause", REPO_DIR)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "LeaseLostError", "no live lease", [RequestControl("run-1", "pause", REPO_DIR)])


def test_request_control_sends_the_repository_as_given_after_a_locate():
    runstore, records = _located(ControlRecorded(ControlRecord(SimpleNamespace(requested_at=STARTED), False, "pause")))

    records.request_control("run-1", "pause", REPO_DIR)

    assert runstore.asked == [LocateRepo(REPO_DIR), RequestControl("run-1", "pause", REPO_DIR)]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: the 4 new tests FAIL with `AttributeError: '_Answering' object has no attribute 'request_control'`; the 75
earlier tests pass.

- [ ] **Step 4: Extend the stub**

In `class _Answering`, after `list_checkpoint_cards` (Task 2), add:

```python
    def request_control(self, cmd: RequestControl) -> Any:
        self.asked.append(cmd)
        return self.result
```

- [ ] **Step 5: Extend the module docstring**

Replace line 7 of the module docstring,

```python
`runstore` have the same schema and a full run survives the store and back."""
```

with:

```python
`runstore` have the same schema and a full run survives the store and back. The four record writes need no repository,
send the record's JSON dump and raise a store refusal as `RecordsRefusedError`; a notice is sent with its payload as a
plain `dict` and its refusal is dropped. The reads answer the stored run, the checkpoint with its floor or none, the
holder of a claim or a lease, or the card pairs as a list, or `None` when nothing is stored, and raise a store refusal as
`RecordsRefusedError`; a control request sends the repository as given, answers what the store recorded and raises its
refusal as `ControlRefusedError`."""
```

Lines 1–6 stay as they are.

- [ ] **Step 6: Run the tests and the linters**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_runstore_run_records.py`
Expected: 79 passed.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

Run: `git diff -M --numstat $(git merge-base HEAD dev) -- tests/` (or against the branch the card started from)
Expected: about `284	2	tests/modules/runs/adapters/test_runstore_run_records.py`; stop and say so if it is over 300 in total.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/adapters/test_runstore_run_records.py
git commit -m "tests(runs): a run records control request answers what the store recorded or raises its refusal"
```

(With this plan's `Plan-Hash:` trailer, as in Task 1.)

---

## Self-review against the spec

- §1/§8 coverage, every arm has a row: `_written` `Recorded`/`RecordRefused` → Task 1 (two tables × 4 writes);
  `record_notice` `Recorded`/`RecordRefused` dropped → Task 1; `load_run` `RunLoaded(run)`/`RunLoaded(None)`/`ReadRefused`
  → Task 2 (located answers + located refusals); `_shown` `CheckpointShown(saved)` with and without floor,
  `CheckpointShown(None)`, `RecordRefused` (latest), `ReadRefused` (run-all, run-turn, open) → Task 2; `live_claim`
  `ClaimFound(claim)`/`ClaimFound(None)`/`ReadRefused` → Task 2; `live_lease` `LeaseShown(holder)`/`LeaseShown(None)`/
  `ReadRefused` → Task 2; `checkpoint_cards` `CheckpointCardsShown`/`ReadRefused` → Task 2; `request_control`
  `ControlRecorded` (already and new)/`ControlRequestRefused` → Task 3. Existing arms (`locate`, `_held`, `_adopted`,
  `took_over`) untouched.
- §3 files: one file; existing tests unchanged; docstring, import block and stub grow; `REPO_DIR`, `ROOT`, `STARTED`,
  `FULL_RUN`, `HOLDER`, `LEASE`, `CLAIMS`, `_located` reused, not redefined.
- §4 imports: all listed names imported, from the modules listed; `SimpleNamespace` stands in for `ControlRow`. Added
  beyond the list, all standard library: `Callable` (table annotations), `replace` (the no-floor fixtures),
  `MappingProxyType`.
- §5 stub: the 13 methods, same style, no other behaviour; `record_subtask_row` takes `RecordSubtaskRow`.
- §6 tests: every case asserts the answer or the error's `kind` and `message` together with the full `asked` in one
  tuple. Spec test names are kept where a test maps one-to-one; where the spec allows tables (§6.5/§6.6 shared; §11
  "the tables are the lever") the three checkpoint answer tests are one 4 × 3 table and load-run/claim/lease share one
  answer table and one refusal table, with one row per outcome. The notice's two spec tests are one table with rows
  `recorded` and `refused`, and assert the sent payload's type is `dict`.
- §7 docstring: Task 3 Step 5, contract only.
- §11 stop conditions: 286 changed lines, measured on a draft of exactly this code; no runstore domain, bootstrap or
  fakes import.
- §12 gates: the draft passes ruff (the tests ignore list applies) and all 79 tests of the file pass against the current
  adapter.
- Placeholder scan: none. Names are consistent across tasks (`LOCATED_READS`, `UNLOCATED_READS`, `CHECKPOINT_READS`,
  `WRITES`, `WRITE_IDS`, `FIND`, `SAVED`, `CHECKPOINT`).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 4ad9b309 -->
