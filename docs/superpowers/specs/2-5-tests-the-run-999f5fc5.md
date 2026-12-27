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
