# RC.26 tests(runstore): watch runs the real code: design

Card `76f39c15` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 26 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.25 (`c2a9ebf5`); its commit `14e53a76` and RC.24's `aac7c0d5` are the precedent to copy:
`test_events.py` for given-functions that write the store, `HOME=SANDBOX` so `~/repo` is `REPO`, expectations taken
from a real read, `bad_event`, `newer_store()`, and `RUNS_DB` holding bytes that are not a database;
`test_runs.py::running(...)` for a second wired program writing into the same store.

## 1. Goal

Move `tests/modules/runstore/application/test_watch.py` (439 lines, 72 ids) off the old rig (`helpers.controller` over
`FakeWatchReader`, `FakeRepoFolders`, `FakePolls`, paths `/w/repo`, `/d/runs.db`, `helpers.VERSION`, `helpers.RUNS_DIR`)
onto `wired(...)` / `controller(...)` of `tests/modules/runstore/application/wired.py`, so every row runs the real
`RunstoreController.watch` over the real `WatchService`, `DbWatchReader` and `LocalRepoFolders`, with real SQLite and
real folders under `SANDBOX`. `FakePolls` stays: it is an edge (RCT 4.1), and it still scripts what happens between two
polls; a poll action that changed the fake reader now records into the real store. 69 ids are kept; 3 are dropped by
name (section 3.1). The card fits one sitting (RC.25 moved 453 lines the same way); no split.

## 2. Inherited constraints

- RCT 4.2-4.4 (lines 230-298): `FakeWatchReader` is a fake of own code over SQLite; `FakeRepoFolders` is a disk fake.
  Their real implementations run.
- RCT 4.1 / 3.1 (lines 53-91, 215-228): only the ten edge fakes (`FakePolls` among them) plus `Mock(spec=Reexec)`; no
  new `Fake*` class, no fake or spec mock of own code, disk or SQLite. `FakePolls.waits` is an edge's record and may be
  asserted on.
- RCT 5.3 (lines 364-401): paths under `SANDBOX` (`REPO`, `DATA` of `tests/fakes/edges.py`); `wired(**given)` writes
  the starting state through the real controller; a needed keyword or helper is added to the module's `wired.py`.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named in the
  commit body under `Dropped:`; an assertion on an own-code fake becomes one on the `Result`, on a real read, or on an
  edge fake.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report.
- Plan: Story D interfaces paragraph, the recipe, the Global Constraints and Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before editing; `tests/scenario/`, `tests/soak/`, the profile and `tests/architecture/test_rules.py` are not
  edited; the three gates green.
- `xarch where` (integration tier): the file may import `bootstrap/`, the runstore controller, `contract/`, `domain/`,
  `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.

## 3. Where the code and the plan disagree (the code wins)

1. **A busy read cannot be made fast.** A read's `StoreBusyError` comes only after the SQLite busy timeout
   (`BUSY_TIMEOUT_SECONDS = 30.0`, `unlit/modules/runstore/adapters/runs_database.py:27`). Dropped, as RC.24 and RC.25
   did:
   - `test_watch.py::test_watch[store-busy]`: moved to
     `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]`
   - `test_watch.py::test_watch[store-busy-on-start]`: moved to the same adapter test.
   - `test_watch.py::test_watch_follows[busy-mid-stream]`: moved to the same adapter test.

2. **The empty string is an unknown run.** `empty-run-id-is-a-run-id` (`run_id=""`) answered `WatchShown([])` from the
   fake. The real `DbWatchReader.read` checks the run first (`db_watch_reader.py:50-51`), and no `events` or `runs` row
   knows `""`, so the answer is `WatchRefused("UnknownRunError", <text for "">)`. `am` does the same (`watch_for`'s
   docstring, `cli.py:3266-3267` of the pinned checkout: "A run with no `events` row and no `runs` row is
   `UnknownRunError`"), so this is no deviation and `engine-deviations.md` gains nothing. The id keeps its name: the
   empty string still is a run id (`check_watch_request` does not refuse it as "not given"); the store does not know it.
3. **The hello's `am` and `runs_dir` are the wired program's.** `bootstrap/app.py:241` hands `WatchService`
   `importlib.metadata.version("unlit")` and `layout.runs_path`. The test computes `VERSION =
   importlib.metadata.version("unlit")` and `RUNS_DIR = UNLIT / "runs"` (assert the latter once against a real hello;
   if `layout.runs_path` is elsewhere, use the landed path). Neither is hard-coded.
4. **The store id is minted by `FakeIdSource`.** A fresh database's `store_id` is `UUID(int=n).hex` for the program's
   n-th id; two programs that each count from 1 mint the same id. The hello's `store_id` is checked against the
   database's own `meta` row (`_store_id()`, section 4.1), never a literal; `store-id-tells-replaced-database` makes its
   second database with a program that spends one id first (section 4.3).
5. **The decode refusal's kind is `JSONDecodeError`.** A payload that is not JSON is refused with kind
   `JSONDecodeError` (as `test_events.py::test_events[json-decode]`), not the fake's `ValueError`. Rows `validation` and
   `mid-stream-error` expect `JSONDecodeError` and the real message.
6. **The unhandled error is real.** `sqlite3.DatabaseError` (`file is not a database`) replaces `RuntimeError("boom")`
   in both unhandled-error tests. Their names stay.
7. **The reader's recorded calls go.** Every `calls` column and `reader.calls` assertion was on an own-code fake. What
   it proved is moved onto the answer (section 4.4): which rows a stream shows is compared with an independent one-shot
   read after the stream ends, so a cursor that skipped or repeated a row that passes the filters fails the row. Rows
   `filtered-rows-advance-cursor`, `filtered-quiet` and part of `one-cursor-across-runs` proved that the cursor moves
   past rows the `since` filter drops. Over the real store a cursor that did not move would only re-read rows the
   filter drops again, which no line shows; those rows now prove only "no line repeated, none missed, waits counted".
   This weakening is named in the commit body and the report; it is not kept alive by a fake. The cursor's movement
   past filtered rows stays proved where it is pure logic (`WatchService._stream`; the adapter's `poll` is tested in
   `tests/modules/runstore/adapters/test_db_watch_reader.py`).
8. **No fake, port test or `LEGACY_RUNSTORE` entry goes.** `FakeWatchReader` is still imported by
   `tests/modules/runstore/application/helpers.py`; `FakeRepoFolders` by `test_logs.py` and others. Task 28 (RC.28)
   deletes them with `helpers.py`. There is no port test for either.

9. **A legacy `cancelled` row is written raw.** The real `record_run` turns a `status` of `"cancelled"` into
   `"canceled"` (checked: `RecordedRunSeed("run-old", status="cancelled")` journals `"status": "canceled"`), so a seed
   cannot hold the legacy spelling. `legacy-cancelled-unchanged` records a bare `run-old` and appends the legacy
   `run_upsert` with `bad_event` (a row the journal never writes); the watch replays its payload unchanged (checked:
   the one-shot read shows `{"id": "run-old", "status": "cancelled"}`).

The commit message and the report name each of these.

## 4. Observable behaviour

`test_watch.py` imports from `tests.modules.runstore.application.wired` (`wired`, `controller`, `RecordedRunSeed`,
`newer_store`, `NEWER_REFUSAL`, `RUNS_DB`, `UNLIT`, `bad_event`) and from `tests.fakes.edges` (`REPO`, `SANDBOX`),
`tests.fakes.fake_polls` (`FakePolls`), never from `helpers`, and no longer imports `FakeWatchReader`,
`FakeRepoFolders`, `StoreBusyError`, `StoreSchemaError`, `WatchPoll` or `WatchStart`. `EventRow` stays only to build
`INVALID` (as `test_events.py::_invalid_line`). The sandbox is emptied before each test by the autouse fixture in
`conftest.py`.

### 4.1 Given state and oracles

Paths: `REPO` (of `edges.py`), `OTHER = SANDBOX / "other"`, `TYPED = Path("~/repo")`, `A_FILE = SANDBOX / "notes.txt"`.
Every row that types `TYPED` runs with `monkeypatch.setenv("HOME", str(SANDBOX))`, so `TYPED` locates to `REPO`.

Seeds (all bare `RecordedRunSeed`s unless said; a bare seed records `lease_acquired` and `run_upsert`, 2 events; its
release writes none):

- `SEED_A = RecordedRunSeed("run-a", stories=(STORY_1,))` in `REPO` (3 events), `SEED_B = RecordedRunSeed("run-b",
  repository=OTHER, stories=(STORY_1,))` (3 events), `SEED_C = RecordedRunSeed("run-c")` in `REPO`, `SEED_D =
  RecordedRunSeed("run-d", repository=OTHER)`. `STORY_1`, `STORY_2` as in `test_events.py`.
- `more(run_id, repository=REPO)`: a poll action (or a step) that runs `wired(runs=(RecordedRunSeed(run_id,
  repository, stories=(STORY_2,)),))`, a second program re-holding the released run and appending its `lease_acquired`,
  `run_upsert` and `story_upsert` (3 rows, `run_seq` continuing the run's). If the real store refuses to re-hold a
  released run, the step is the RC.25 `running(...)` sequence plus `record_story`; the rows' meaning is unchanged.
- `record(*seeds)`: a poll action or step that runs `wired(runs=seeds)`.

Oracles (test-local functions over a fresh `controller()` reading the same store):

- `_shown(**given) -> list[dict]`: the lines of `controller().watch(_watch(**given))`, asserted `WatchShown`.
- `ALL` check (`_all()`): with `SEED_A, SEED_B` recorded in that order, `_shown(all_runs=True)` has `gseq` 1 to 6
  ascending, `run_id` `run-a` three times then `run-b` three times, and each run's lines equal that run's
  `controller().events(ShowEvents("run-x", ...))` lines (the events read is an independent path over the same rows).
- `_store_id() -> str | None`: `SELECT value FROM meta WHERE key = 'store_id'` on `RUNS_DB` with `sqlite3`, `None`
  when `RUNS_DB` does not exist.
- `_hello(head, store_id, reset=False)`: `{"event": "watch", "schema": 2, "am": VERSION, "head": head,
  "cursor_reset": reset, "store_id": store_id, "runs_dir": str(RUNS_DIR)}`.
- Stream oracle: a drained stream's lines equal `_shown(<same selector and since>, since_seq=<cursor start>)` read
  after the stream ended, where the cursor start is 0, the given `since_seq`, or the hello's `head` (with `from_now` or
  a reset). This one check replaces the `after_seq` calls: a skipped or repeated row that passes the filters fails it.
  Each row also asserts its lines are not empty where the id names lines, so the oracle never compares two empties by
  accident. A row whose stream ends broken (`mid-stream-error`, `validation-mid-poll`, and the standalone
  `..._ends_the_stream_unchanged`) takes its expected lines with `_shown` *before* the breaking write (inside the
  action, before `bad_event` or `corrupt`; for `validation-mid-poll`, after `SEED_A` and before its `bad_event`): after
  it, the one-shot read itself refuses (`JSONDecodeError`, `ValidationError`, `DatabaseError`).

### 4.2 `test_watch` (one-shot and refusals; 39 ids, 37 kept)

`then` is computed from the oracles, not hand-written. Unless said, given is `SEED_A, SEED_B` and `HOME=SANDBOX`.

| Id | When | Then |
|---|---|---|
| `run` | `run_id="run-a"` | `WatchShown` of `ALL`'s `run-a` lines (3) |
| `all` | `all_runs=True` | `WatchShown(ALL)` |
| `project-located` | `project=TYPED` | `run-a`'s lines: a typed `~/repo` has no `projects` row and would read `[]` |
| `project-not-a-folder-still-read` | `A_FILE` written as a file, `monkeypatch.chdir(SANDBOX)`, `project=Path("notes.txt")` | `WatchShown({"events": []})`, not a refusal |
| `since` | `all_runs, since=1` | lines of `ALL` with `seq > 1` (4) |
| `since-zero` | `all_runs, since=0` | `ALL` |
| `since-seq` | `all_runs, since_seq=3` | lines of `ALL` with `gseq > 3` (`run-b`'s 3) |
| `since-seq-zero` | `all_runs, since_seq=0` | `ALL` |
| `since-and-since-seq` | `all_runs, since=2, since_seq=1` | lines with `gseq > 1` and `seq > 2` (`run-a`'s 3rd and `run-b`'s 3rd) |
| `no-hello-fields` | `run_id="run-b"` | `run-b`'s lines; the payload has the one key `events` |
| `empty` | given `SEED_C` first, then `SEED_A, SEED_B`; `run_id="run-c", since_seq=2` | `WatchShown({"events": []})`: a run the store knows, nothing of it above the cursor while other runs have rows there (see note) |
| `empty-run-id-is-a-run-id` | `run_id=""` | `WatchRefused("UnknownRunError", <text for "">)` (section 3.2) |
| the 15 `CliError` rows (`project-with-run` to `from-now-without-follow`, and their `-follow` forms) | as today | as today (`WatchRefused("CliError", ...)`), given nothing at all: no seed, no database |
| `unknown-run`, `unknown-run-follow`, `unknown-run-follow-from-now` | `run_id="no-such-run"` (as today) | `WatchRefused("UnknownRunError", UNKNOWN)`, text unchanged |
| `store-schema` | `newer_store()`; `all_runs` | `WatchRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `store-schema-on-start` | `newer_store()`; `run_id="run-a", follow` | same refusal (the real run check meets the newer schema before the start read; the outcome is the same) |
| `store-schema-on-start-all` | `newer_store()`; `all_runs, follow` | same refusal, from the start read |
| `validation` | `SEED_A`, then `bad_event("run-a", payload="not json")`; `all_runs` | `WatchRefused("JSONDecodeError", str(json.JSONDecodeError("Expecting value", "not json", 0)))` |
| `journal-line-refused` | `SEED_A`, then `bad_event("run-a", kind="no_such_kind")`; `run_id="run-a"` | `WatchRefused("ValidationError", str(INVALID))` |

Note on `empty`: every run the controller records has events, so "a known run with no rows to show" is a known run
whose rows all sit at or below the cursor. Map row `test_cli.md:940` names this row for `am`'s "known run with no events
is empty"; the known-by-runs-row-only case stays proved by `RW::test_check_run` row `known-by-runs-row-only`. The row's
text in the map is reworded to say so (section 5).

The refusal rows lose their "folders were not asked" check (`NOTHING`, an assertion on an own-code fake). What stays
real: they are given no store at all, and the `CliError` wins.

`test_an_error_the_controller_does_not_handle_propagates`: `UNLIT` made and `RUNS_DB` written with
`b"not a database" * 100` (as `test_events.py`); `controller().watch(_watch(all_runs=True))` raises
`sqlite3.DatabaseError` matching `not a database`.

### 4.3 `test_watch_follows` (30 ids, 29 kept)

Each row: given (seeds recorded by the watching program `w = wired(runs=..., watch_polls=FakePolls(*actions))`), an
optional `after_start` step run after `w.runstore.watch(when)` returns and before draining, the drained result, and
`polls.waits`. `then` is `WatchFollowing(_hello(...), lines)` with `lines` from the stream oracle (section 4.1) and the
hello's `head` the start's head (the last `gseq` recorded before `watch` was called, 0 with no database), `store_id`
`_store_id()` read before `watch` (`None` with no database). `_idle` is an action that does nothing.

| Id | Given / actions / after_start | When (`follow=True`) | Lines; waits |
|---|---|---|---|
| `hello-run` | A, B | `run_id="run-a"` | `run-a`'s 3; 1 |
| `hello-all` | A, B | `all_runs` | `ALL`; 1 |
| `hello-project` | A, B; `HOME` | `project=TYPED` | `run-a`'s 3; 1 |
| `hello-since` | A, B | `run_id="run-a", since=1` | `run-a`'s with `seq > 1`; 1 |
| `hello-from-now` | A, B | `all_runs, from_now` | `[]`; 1 |
| `backlog-then-new` | A; actions `[more("run-a"), _idle]` | `run_id="run-a"` | `run-a`'s 6 (3 backlog, 3 new); 3 |
| `one-cursor-across-runs` | A, B; actions `[lambda: (more("run-a"), more("run-b", OTHER))]` | `all_runs` | all 12, each once; 2 |
| `filtered-rows-advance-cursor` | A; actions `[more("run-a"), _idle, _idle]` | `run_id="run-a", since=2` | `run-a`'s with `seq > 2` (4); 4 (section 3.7) |
| `filtered-quiet` | A; actions `[more("run-a"), _idle]` | `run_id="run-a", since=99` | `[]`; 3 (section 3.7) |
| `database-created-later` | nothing; actions `[record(SEED_A, SEED_B)]` | `all_runs` | hello head 0, store id `None`; `ALL`; 2 |
| `project-appears-later` | nothing; `HOME`; actions `[record(SEED_A), more("run-a")]` | `project=TYPED` | hello head 0, `None`; `run-a`'s 6; 3 |
| `empty-machine` | nothing; actions `[_idle]` | `all_runs` | hello `(0, None)`; `[]`; 2 |
| `from-now-starts-at-head` | A, B; actions `[lambda: (more("run-a"), more("run-b", OTHER))]` | `all_runs, from_now` | the 6 new lines (`gseq > 6`); 2 |
| `from-now-skips-backlog` | A; actions `[_idle, more("run-a")]` | `run_id="run-a", from_now` | the 3 new; 3 |
| `all-from-now-runs-created-later` | A, B; actions `[record(SEED_C)]` | `all_runs, from_now` | `run-c`'s 2, `seq` from 1; 2 |
| `from-now-empty-machine` | nothing; actions `[record(SEED_A, SEED_B)]` | `all_runs, from_now` | hello `(0, None)`; `ALL`; 2 |
| `since-seq-resumes-run` | A, B; actions `[more("run-a")]` | `run_id="run-a", since_seq=1` | `run-a`'s with `gseq > 1`; 2 |
| `since-seq-resumes-all` | A, B; actions `[more("run-a")]` | `all_runs, since_seq=2` | everything with `gseq > 2`; 2 |
| `since-seq-resumes-project` | A, B; `HOME`; actions `[more("run-a")]` | `project=TYPED, since_seq=2` | `run-a`'s with `gseq > 2`; 2 |
| `since-seq-at-head-no-reset` | A, B | `all_runs, since_seq=6` | hello reset False; `[]`; 1 |
| `since-seq-above-head-resets` | A, B; after_start `record(SEED_C)` | `all_runs, since_seq=9` | hello head 6, reset True; `run-c`'s 2 (committed after the start, read by the backlog poll); 1 |
| `reset-keeps-filters` | C, A, B; after_start `more("run-c")` | `run_id="run-c", since=3, since_seq=99` | reset True; `run-c`'s new rows with `seq > 3` (non-empty, and fewer than the 3 new: the filter ran); 1 |
| `reset-keeps-project` | A, B; `HOME`; after_start `record(SEED_C, SEED_D)` | `project=TYPED, since_seq=99` | reset True; `run-c`'s 2 only (`run-d` is in `OTHER`); 1 |
| `store-id-tells-replaced-database` | see below | `all_runs, since_seq=2` | reset False; store id the new database's; lines `gseq > 2` of the new database; 1 |
| `since-and-since-seq-both-filter` | A, B | `all_runs, since=2, since_seq=1` | `gseq > 1` and `seq > 2`; 1 |
| `since-seq-project-created-later` | B (in `OTHER`, head 3); `HOME`; actions `[record(SEED_A)]` | `project=TYPED, since_seq=3` | `run-a`'s 3 (`gseq` 4-6); 2 |
| `legacy-cancelled-unchanged` | `RecordedRunSeed("run-old")`, then `bad_event("run-old", kind="run_upsert", payload=json.dumps({"id": "run-old", "status": "cancelled"}))` (section 3.9) | `run_id="run-old"` | its 3 lines, the last a `run_upsert` whose `payload` is exactly `{"id": "run-old", "status": "cancelled"}`; 1 |
| `mid-stream-error` | A, B; actions `[more("run-a"), lambda: bad_event("run-a", payload="not json")]` | `all_runs` | `ALL` + `run-a`'s 3 new, then `WatchBroken("JSONDecodeError", DECODE_TEXT)`; 2 |
| `validation-mid-poll` | A, then `bad_event("run-a", kind="no_such_kind")`, then `more("run-a")` | `run_id="run-a"` | `run-a`'s 3 seed lines, then `WatchBroken("ValidationError", str(INVALID))` (the good rows after the bad one are not shown); 0 |
| `ctrl-c-in-a-wait` | A, B; actions `[_raise(KeyboardInterrupt())]` | `all_runs` | `ALL`, then `"KeyboardInterrupt"`; 1 |

`project-appears-later`: the backlog poll finds no database, the next finds the project and `run-a`'s 3 lines, the
next the 3 new ones (the project id found is kept); the third wait returns `False`.

`store-id-tells-replaced-database`: (1) `wired(runs=(SEED_A, SEED_B))` makes database one; `old = _store_id()`.
(2) `RUNS_DB` and its `-wal` / `-shm` files are removed. (3) `p = wired()`; `p.fakes.ids.new()` (one id spent, so the
new database mints a different id); the RC.25 `running`-style sequence on `p.runstore` (or `_record` semantics: hold,
`record_run`, `record_story`, release) records `SEED_A` again, making database two with head 3. `new = _store_id()`;
assert `new != old`. (4) `w = wired(watch_polls=FakePolls())`; follow `all_runs, since_seq=2`: hello head 3, reset
False (2 is at or below head), `store_id == new`; lines `gseq > 2` of database two (1 line); waits 1. The `store_id`
change is what tells a client its cursor 2 belongs to another database, though no reset happened.

`after_start` and the actions record through other programs over the same `DATA`, as `test_runs.py::running` does.

### 4.4 The two standalone stream tests

`test_nothing_of_the_stream_runs_until_it_is_iterated`: `w = wired(runs=(SEED_A,), watch_polls=polls)`, `polls =
FakePolls(_idle)`; `result = w.runstore.watch(_follow(all_runs=True))`; then `record(SEED_B)`. Assert `type(result)
is WatchFollowing`, `result.hello["head"] == 3` (the start was read at `watch`), `polls.waits == 0`; then drain: the
lines are `ALL` (6, `run-b`'s included: the backlog was read at the first iteration, not at `watch`), waits 2.

`test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged`: `SEED_A`; actions `[corrupt]`, where
`corrupt` removes `RUNS_DB`'s `-wal` / `-shm` and writes `b"not a database" * 100` to `RUNS_DB`. `lines =
iter(result.lines)`; the first three `next(lines)` are `run-a`'s 3 lines (read before corrupting: `_shown` is taken
first); the next `next(lines)` raises `sqlite3.DatabaseError` matching `not a database`.

## 5. Map rows and Findings

`docs/project/engine-test-map/test_cli.md` names `IW::` (this file). Every function name stays, so
`test_map_rows_name_real_tests.py` stays green; the texts that describe the fake are reworded:

- Finding 27 (`test_cli.md:76-78`) and its README mirror (`README.md` entry 143, lines 711-712): "the reads `am` spied
  on (`store_events.read` `after_seq`, `store_events.head` count) are `FakeWatchReader`'s recorded calls" becomes: the
  reads are checked by their outcome: a stream's lines equal a one-shot read of the same selector after it ends, so a
  skipped or repeated row fails (`IW::test_watch_follows`); the cursor's step past rows `since` drops is not visible
  over a real store and is proved by the adapter's `RW::test_poll` and the service's loop. It must still end with what
  closes it (`test_findings_name_their_closing.py`): "None, by design."
- Row `:957` (`filtered-rows-advance-cursor`, `filtered-quiet`: "the polls' `after_seq` are the reader's recorded
  calls"): reworded to "no line repeated or missed, waits counted (Finding 27)".
- Row `:960` (`mid-stream-error`, `validation-mid-poll`, `busy-mid-stream`): `busy-mid-stream` is replaced by
  `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error`
  row `busy`.
- Row `:965` (`from-now-starts-at-head` "(`start` asked once, no backlog poll)"): reworded to "(the hello's head is the
  cursor; only rows above it are shown)".
- Row `:940` (`empty`): reworded per section 4.2's note.
- Any row naming `store-busy` or `store-busy-on-start` of `IW::test_watch` (grep): the moved adapter test replaces it.
- `grep -n "IW::" docs/project/engine-test-map/` once more after the edit; no other row names a dropped id.

## 6. Tests that prove it (tier and why)

All are integration tier (`tests/modules/runstore/application/`): they drive the real controller through the real
program wired by `bootstrap/` over the edge fakes, the tier the plan assigns to application use cases.

- `test_watch.py::test_watch[...]` 37 rows and `test_an_error_the_controller_does_not_handle_propagates` (4.2).
- `test_watch.py::test_watch_follows[...]` 29 rows (4.3).
- `test_nothing_of_the_stream_runs_until_it_is_iterated`,
  `test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged` (4.4).
- No new test: the oracles and `more` / `record` are test-local support whose only users are these rows, each seen
  failing with its outcome flipped (recipe step 4).

Recipe step 4 applies to every row: flip one expected outcome per `Result` variant and per standalone test (for the
stream rows: drop one expected line, and change `waits` by one), read that the failure shows the real outcome, put it
back. A row that passes flipped does not reach its path: fix its given.

Collected ids: 72 before, 69 after; `diff /tmp/before.txt /tmp/after.txt` shows exactly the three ids of section 3.1.
Every test under 1 s (`--durations=10`; a row wires up to four programs at about 0.15 s each).

## 7. Error paths and risks

- `more(...)` re-holds a released run through a new program; each program's `FakeIdSource` counts from 1, so a hold
  token may repeat a released one. If the store refuses that, spend ids as RC.23 did (`program.fakes.ids.new()`).
- Replacing or corrupting `RUNS_DB` must remove its `-wal` and `-shm` files too, or SQLite may read the old pages.
- With no database, `wired()` creates none (`DbWatchReader` reads an in-memory one); the rows `database-created-later`,
  `empty-machine`, `from-now-empty-machine`, `project-appears-later` rely on it. If wiring does create `RUNS_DB`, the
  hello's `store_id` is `_store_id()` and the rows keep their meaning (head 0).
- `HOME` and the working directory change only through `monkeypatch`, restored per test (Review Focus 3).

## 8. Out of scope

- The other Story D files: `test_logs.py` (RC.27) and Task 28's deletions (`helpers.py`, `FakeWatchReader`,
  `FakeRepoFolders`, the `LEGACY_RUNSTORE` entries).
- Any change under `unlit/` (none is expected; a bug the real code shows is fixed with a test and, if it deviates from
  `am`, written up in `docs/project/engine-deviations.md`); any new keyword on `wired(...)` (none is needed).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
  `tests/cli/`, the profile, `tests/architecture/test_rules.py`.

## 9. For the planner

Small tasks, each green on its own: (1) the oracles, `more`, `record`, `_store_id` and the one-shot rows of
`test_watch` plus its unhandled-error test; (2) `test_watch_follows` rows; (3) the two standalone stream tests; (4) map
rows and Finding 27 (section 5); then the recipe's steps 8-9 and one commit:

```bash
git add -A tests docs/project
git commit -m "tests(runstore): watch runs the real code" -m "<section 3 items>" \
  -m "Dropped: tests/modules/runstore/application/test_watch.py::test_watch[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_watch.py::test_watch[store-busy-on-start]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_watch.py::test_watch_follows[busy-mid-stream]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]"
```

The commit carries the `Plan-Hash` trailer as the recent card commits do. The plan carries the Global Constraints and
Review Focus of the parent plan verbatim.

---

# RC.26 tests(runstore): watch runs the real code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `tests/modules/runstore/application/test_watch.py` off the old rig (`helpers.controller` over `FakeWatchReader` and `FakeRepoFolders`) onto `wired(...)` / `controller(...)`, so every row runs the real `RunstoreController.watch` over the real `WatchService`, `DbWatchReader` and `LocalRepoFolders`, with real SQLite and real folders under `SANDBOX`; `FakePolls` (an edge) still scripts what happens between two polls.

**Architecture:** Each row has a `given` callable that writes the store through real programs (`wired(runs=...)`, `bad_event`, `newer_store`), a `when` command and a literal `then` variant. A shown or streamed line stands in `then` as its key `(gseq, run_id, seq)`; `_placed` swaps a line for its key only when the line is exactly what the real `events` read gives for that run at that `gseq` (an independent read path), so the literal key list pins which rows show, in which order, none skipped or repeated, and the per-line check pins their content. Poll actions and `after_start` steps record through other wired programs over the same `DATA` (`record(...)`, `more(...)`). The hello's `store_id` stands as `STORE_ID` when it is the one `RUNS_DB`'s `meta` row held before the watch.

**Tech Stack:** Python 3.13, pytest, SQLite (`sqlite3`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-26-tests-runstore-76f39c15.md` (prepended above, verbatim). Parent plan: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story D, Task 26, "The migration recipe"). Parent spec: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`. Precedent: commits `14e53a76` (RC.25) and `aac7c0d5` (RC.24), and `tests/modules/runstore/application/test_events.py`.

## Global Constraints

Copied verbatim from the parent plan:

- Base branch `dev`; the run uses `--branch-prefix m09`.
- Each task leaves all three gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/` and `tests/soak/` are not edited. Nothing imports from `tests/scenario/`.
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`) is read, never edited.
- The profile `architecture/unlit/unlit.yaml` is edited in Task 1 and in no other task. No guard, gate or existing test
  is loosened; `tests/architecture/test_rules.py` is not edited.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `fake-only` or `moved to <test id>` (spec, section 7).
- A fake is never added for `unlit`'s own code, disk or SQLite. The edges are the ten of the spec's section 4.1.
- A task is one sitting: every step (explore, spec, plan, implement, review) fits well inside 30 minutes. A task that
  turns out larger is split, and the split is reported; it is never finished by dropping cases.
- A row of `docs/project/engine-test-map/` that names a test a task renames or removes is updated in that task.
- An obvious bug the real code shows is fixed in the task, with a test, and written up in
  `docs/project/engine-deviations.md` when it deviates from `am`.

Card-specific (from the spec, section 2):

- `uv run xarch where tests/modules/runstore/application/test_watch.py` before editing it. The file may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.
- Only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class. `FakePolls.waits` is an edge's record and may be asserted on.
- No wall clock in a test. Every test runs in under 1 s (`--durations=10`), or is named in the report.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile and `tests/architecture/test_rules.py` are not edited. Nothing under `unlit/` changes, and `wired.py` gains nothing.
- The card is one commit (spec, section 9). Tasks 1-4 end with their own checks green but uncommitted; Task 5 runs the three gates and commits everything. Between Task 1 and Task 2 the `scenario-coverage` guard (in `tests/architecture/test_rules.py` and `xarch check --strict`) reports `WatchFollowing has no row`: that is expected, because the follow rows come back in Task 2; from Task 2 on all three gates are green.

## Review Focus

Copied verbatim from the parent plan:

1. A case that was scripted on a fake and has no way through real code: it must be dropped by name (`Dropped:` in the
   commit body), never silently, and never kept alive by a new fake. Owned by every batch task (recipe step 6).
2. A test that passes over real code for the wrong reason: its `given` no longer reaches the path its id names (the
   real preflight refuses earlier than the fake did). Owned by every batch task (recipe step 4: the test is first seen
   failing with the outcome flipped).
3. State leaking between tests through the sandbox folder or a module-level edge fake. Owned by Task 8
   (`test_the_sandbox_is_empty_before_every_test`).
4. `build_app(settings)` behaving differently after the seam: a real edge built twice, or a clock an adapter still
   builds for itself. Owned by Task 4 (`test_an_app_built_without_edges_runs_on_the_real_ones`).
5. The suite growing slow one batch at a time. Owned by every batch task (recipe step 8) and by Task 79.

For this card, each item maps to a step:

- Item 1: exactly three ids go (spec section 3.1): Task 5 Step 2's `diff` shows them and nothing else; Task 5 Step 4's commit body names them.
- Item 2: Task 5 Step 1 flips one row per `Result` variant and each standalone test. The givens most likely to reach the wrong path, each with a named flip: `empty` (a known run with nothing above the cursor, not an unknown run), `project-not-a-folder-still-read` (a file, read as a project, not refused), `empty-run-id-is-a-run-id` (the real run check, not a `CliError`), `legacy-cancelled-unchanged` (the raw payload replayed, not the journal's `canceled`), `store-id-tells-replaced-database` (no reset, a new store id).
- Item 3: `HOME` and the working folder change only through `monkeypatch`, restored per test; the autouse `_empty_sandbox` fixture (`conftest.py`) moves the sandbox aside before each test, so the programs of one test share `RUNS_DB` within that test only. `BEFORE`-style module state is not used: every expectation is a literal.
- Item 5: Task 5 Step 2 runs `--durations=10`. The draft of this file ran 69 tests in 16-29 s on this machine (the sandbox's SQLite commits go to disk under `~/.local/share/unlit/tmp`); the slowest, `store-id-tells-replaced-database` (four programs, three recordings), took 0.56 s in a quiet run and 0.98-1.07 s while other runs loaded the machine. Name it in the report if it is over 1 s.

## Plan notes (checked against the real code before writing)

The file below was written and run in this worktree at `14e53a76`: 69 passed; the full `uv run pytest -q` passed (16051); `ruff check` clean; `xarch check --strict` exit 0; `uv run pytest -q tests/architecture` 147 passed with the doc edits of Task 4; the collected-id `diff` showed exactly the three dropped ids. Each flip of Task 5 Step 1 was run and failed showing the real outcome. Then the worktree was restored. Real-code facts that shape the code, and where this plan departs from the spec's sketch:

- **The counts per test.** Before: `test_watch` 38 rows, `test_watch_follows` 31 rows, 3 standalone (72). After: 36, 30, 3 (69). The spec's "39 ids, 37 kept" and "30 ids, 29 kept" are off by one each; the totals and the three dropped ids are right.
- **`then` is a literal variant, not computed by an oracle.** The `scenario-coverage` guard requires every row's `then` to name a `Result` variant (`WatchShown`, `WatchFollowing`, `WatchRefused`) literally; a `lambda` in that column fails the guard (`row 'run' names no variant in its then column`). So the spec's `_shown`/`_all()`/stream-oracle comparison (section 4.1) is replaced by literal `(gseq, run_id, seq)` keys plus `_placed`/`_key`, which checks each line against the real `events` read of its run at its `gseq`. This proves more than the spec's oracle: the key list catches a skipped, repeated or reordered row, and the per-line `events` read (a different service over the same rows) catches a wrong line. It needs no read after the stream ends, so the broken-stream rows need no "read before the breaking write" either.
- **The oracle read is windowed.** `ShowEvents(run_id, False, None, after_seq, 1, None, None)`: `events`' `after_seq` is the global `gseq` (not the per-run `seq`), and a windowed read decodes only the row it returns, so a bad row later in the run (`mid-stream-error`, `validation-mid-poll`) does not refuse it.
- **The oracle reuses the watching program.** `_placed(result, store_id, runstore)` reads `events` through the same `RunstoreController` that ran the watch: `events` is a different service and reader over the same `RUNS_DB`, and each program costs about 0.15 s to wire.
- **The hello's `head` is a literal.** 6 for `SEED_A, SEED_B`; 3 for `SEED_A` (or `SEED_B`) alone; 8 for `SEED_C, SEED_A, SEED_B`; 7 for `validation-mid-poll` (`SEED_A`'s 3, the bad row, `more`'s 3); 3 for the replaced database and the legacy run; 0 with no database. The `store_id` is `None` with no database (the watching `wired()` creates no `RUNS_DB`: checked), else `STORE_ID`.
- **`RUNS_DIR` is `UNLIT / "runs"`** (`StoreLayout.runs_path`, `bootstrap/app.py:534`); the draft's hello compared equal. `VERSION` is `importlib.metadata.version("unlit")`.
- **`more(...)` is `wired(runs=(RecordedRunSeed(run_id, repository, stories=(STORY_2,)),))`.** A new program re-holds the released run with no ids spent: it appends `lease_acquired`, `run_upsert`, `story_upsert` with `seq` continuing the run's (4, 5, 6) and `gseq` continuing the store's.
- **The replaced database mints a new id.** `wired(runs=(SEED_A, SEED_B))` makes database one; after `_drop_database()`, `program = wired(); program.fakes.ids.new()` spends one id, and `_record_through(program.runstore, SEED_A)` makes database two (store id `...0002`), head 3.
- **`legacy-cancelled-unchanged`** records `RecordedRunSeed("run-old")` (2 events) and appends with `bad_event("run-old", payload=json.dumps(LEGACY))` (kind `run_upsert` by default) the third row; its given asserts `events` reads that last payload as exactly `{"id": "run-old", "status": "cancelled"}`, and `_key` proves the stream's line equals that read.
- **The refusals.** `run_id=""` answers `WatchRefused("UnknownRunError", "run '' is not in the projection (`unlit runs --all-projects` lists the ones that are)")`. A payload that is not JSON: kind `JSONDecodeError`, text `str(json.JSONDecodeError("Expecting value", "not json", 0))` = `Expecting value: line 1 column 1 (char 0)`. A kind outside `EventKind`: `ValidationError`, `str(INVALID)`. A newer store: `StoreSchemaError`, `NEWER_REFUSAL`, for `store-schema`, `store-schema-on-start` and `store-schema-on-start-all`.
- **`validation-mid-poll` waits 0.** The backlog poll yields `run-a`'s three lines, then the bad row raises inside the same poll, so no wait is reached.
- **The unhandled error.** `RUNS_DB` holding `b"not a database" * 100` raises `sqlite3.DatabaseError` (`file is not a database`) from a one-shot read, and from the next poll of a stream once `_corrupt` runs in a wait.

---

## File Structure

- Rewrite `tests/modules/runstore/application/test_watch.py` (same path, same three function names plus `test_watch` and `test_watch_follows`, 69 of its 72 ids). Tasks 1-3 build it in three parts, in file order.
- Modify `docs/project/engine-test-map/test_cli.md` (Finding 27 at lines 76-78; rows at lines 940, 957, 960, 965) and `docs/project/engine-test-map/README.md` (entry 143, lines 711-712).

Nothing under `unlit/` changes; `wired.py` is not edited. No fake, port test or `LEGACY_RUNSTORE` entry is deleted (spec section 3.8): `FakeWatchReader` is still named by `helpers.py`, `FakeRepoFolders` by `test_logs.py` and others.

---

### Task 1: the support code and `test_watch` (one-shot and refusals) run the real code

**Files:**
- Rewrite: `tests/modules/runstore/application/test_watch.py` (the whole file is replaced by the code below; the follow rows and the stream tests come back in Tasks 2 and 3)

**Interfaces:**
- Consumes: `tests/modules/runstore/application/wired.py`: `wired(runs=..., watch_polls=...) -> Wired` (`.runstore`, `.fakes.ids`), `controller(**given) -> RunstoreController`, `RecordedRunSeed(id, repository=REPO, status="started", stories=())`, `newer_store()`, `NEWER_REFUSAL`, `RUNS_DB`, `UNLIT`, `bad_event(run_id, *, kind="run_upsert", payload="{}")`. `tests/fakes/edges.py`: `SANDBOX`, `REPO` (`SANDBOX / "repo"`).
- Produces (used by Tasks 2 and 3, same file): constants `VERSION`, `RUNS_DIR`, `OTHER`, `TYPED`, `STORY_1`, `STORY_2`, `SEED_A`, `SEED_B`, `SEED_C`, `SEED_D`, `LEGACY`, `UNKNOWN`, `DECODE_TEXT`, `INVALID`, `STORE_ID`, `A_1_3`, `B_4_6`, `ALL`, `A_MORE_7_9`, `B_MORE_10_12`, `C_7_8`; functions `_watch(**given) -> WatchEvents`, `_follow(**given) -> WatchEvents`, `_hello(head: int, store_id: str | None = STORE_ID, reset: bool = False) -> dict[str, object]`, `_ids(gseqs: range, run_id: str, seqs: range) -> list[tuple[int, str, int]]`, `_store_id() -> str | None`, `_key(line: object, runstore: RunstoreController) -> object`, `_placed(result: WatchResult, store_id: str | None, runstore: RunstoreController) -> WatchResult`, `_nothing()`, `_a_b()`, `_c_then_a_b()`, `_no_such_kind()`.

- [ ] **Step 1: Record the ids and read the file's rules**

```bash
uv run pytest --collect-only -q tests/modules/runstore/application/test_watch.py > /tmp/before.txt
tail -1 /tmp/before.txt
uv run xarch where tests/modules/runstore/application/test_watch.py
```

Expected: `72 tests collected`; `xarch where` says integration tier, may import `bootstrap/`, the controller, `contract/`, `domain/`, `tests/fakes/`, test code from `tests/modules/runstore/` only.

- [ ] **Step 2: Replace the whole file with the support code and `test_watch`**

Write `tests/modules/runstore/application/test_watch.py` with exactly this content:

```python
"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
import importlib.metadata
import json
import sqlite3
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    EventsShown,
    ShowEvents,
    WatchEvents,
    WatchFollowing,
    WatchRefused,
    WatchResult,
    WatchShown,
)
from unlit.modules.runstore.domain.event_row import EventRow

VERSION = importlib.metadata.version("unlit")
RUNS_DIR = UNLIT / "runs"
OTHER = SANDBOX / "other"
TYPED = Path("~/repo")
A_FILE = SANDBOX / "notes.txt"
STORY_1 = {"card_id": "s-1", "title": "Story", "level": 0}
STORY_2 = {"card_id": "s-2", "title": "Story 2", "level": 0}
SEED_A = RecordedRunSeed("run-a", stories=(STORY_1,))
SEED_B = RecordedRunSeed("run-b", repository=OTHER, stories=(STORY_1,))
SEED_C = RecordedRunSeed("run-c")
SEED_D = RecordedRunSeed("run-d", repository=OTHER)
LEGACY = {"id": "run-old", "status": "cancelled"}

WITH_RUN = "--project cannot be combined with RUN"
WITH_ALL = "--project cannot be combined with --all or --all-projects"
EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)
SINCE_NEGATIVE = "--since must be 0 or more, got -1"
SINCE_SEQ_NEGATIVE = "--since-seq must be 0 or more, got -1"
FROM_NOW_SINCE = (
    "--from-now and --since are exclusive: --from-now skips the whole"
    " backlog, --since picks where in it to start; give one of them"
)
FROM_NOW_SINCE_SEQ = (
    "--from-now and --since-seq are exclusive: --from-now starts at head,"
    " --since-seq resumes after a cursor you already hold; give one of them"
)
NEEDS_FOLLOW = (
    "--from-now needs --follow: it skips the backlog of a stream,"
    " and without --follow there is only the backlog"
)
UNKNOWN = "run 'no-such-run' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
UNKNOWN_EMPTY = "run '' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
DECODE_TEXT = str(json.JSONDecodeError("Expecting value", "not json", 0))


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for a kind outside `EventKind`."""
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-01-01T00:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    try:
        unknown.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()


def _watch(**given: object) -> WatchEvents:
    """`watch` with nothing given, with `given` replacing any field."""
    fields = {
        "run_id": None, "all_runs": False, "project": None, "since": None, "follow": False, "since_seq": None,
        "from_now": False, **given,
    }
    return WatchEvents(**fields)


def _follow(**given: object) -> WatchEvents:
    """`_watch(**given)` with `--follow`."""
    return _watch(follow=True, **given)


STORE_ID = "the store id RUNS_DB's meta row held when watch was called"
"""Stands for the store id the hello reports, wherever that is the one `_store_id` read before the watch."""


def _hello(head: int, store_id: str | None = STORE_ID, reset: bool = False) -> dict[str, object]:
    return {
        "event": "watch", "schema": 2, "am": VERSION, "head": head, "cursor_reset": reset, "store_id": store_id,
        "runs_dir": str(RUNS_DIR),
    }


def _ids(gseqs: range, run_id: str, seqs: range) -> list[tuple[int, str, int]]:
    return [(gseq, run_id, seq) for gseq, seq in zip(gseqs, seqs, strict=True)]


A_1_3 = _ids(range(1, 4), "run-a", range(1, 4))
B_4_6 = _ids(range(4, 7), "run-b", range(1, 4))
ALL = [*A_1_3, *B_4_6]
A_MORE_7_9 = _ids(range(7, 10), "run-a", range(4, 7))
B_MORE_10_12 = _ids(range(10, 13), "run-b", range(4, 7))
C_7_8 = _ids(range(7, 9), "run-c", range(1, 3))


def _store_id() -> str | None:
    """`RUNS_DB`'s store id as its `meta` row holds it; `None` with no `RUNS_DB`."""
    if not RUNS_DB.exists():
        return None
    connection = sqlite3.connect(RUNS_DB)
    try:
        return connection.execute("SELECT value FROM meta WHERE key = 'store_id'").fetchone()[0]
    finally:
        connection.close()


def _key(line: object, runstore: RunstoreController) -> object:
    """`(gseq, run_id, seq)` of `line` when it is exactly the one line `runstore`'s `events` reads for its run from just
    below its `gseq`; `line` itself otherwise."""
    if not isinstance(line, dict):
        return line
    read = runstore.events(ShowEvents(str(line["run_id"]), False, None, int(line["gseq"]) - 1, 1, None, None))
    if isinstance(read, EventsShown) and read.data["events"] == [line]:
        return (line["gseq"], line["run_id"], line["seq"])
    return line


def _placed(result: WatchResult, store_id: str | None, runstore: RunstoreController) -> WatchResult:
    """`result` with each of its lines `_key`ed over `runstore`. A `WatchFollowing`'s lines are drained first (a `KeyboardInterrupt`
    raised while draining ends them with the text `"KeyboardInterrupt"`), and its hello's `store_id` stands as
    `STORE_ID` when it is `store_id` and not `None`. A refusal is left as it is."""
    if isinstance(result, WatchShown):
        return WatchShown({**result.data, "events": [_key(line, runstore) for line in result.data["events"]]})
    if not isinstance(result, WatchFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    hello = dict(result.hello)
    if store_id is not None and hello["store_id"] == store_id:
        hello["store_id"] = STORE_ID
    return WatchFollowing(hello, [_key(line, runstore) for line in lines])


def _nothing() -> None:
    return None


def _a_b() -> None:
    wired(runs=(SEED_A, SEED_B))


def _c_then_a_b() -> None:
    wired(runs=(SEED_C, SEED_A, SEED_B))


def _a_file() -> None:
    _a_b()
    A_FILE.write_text("not a folder")


def _not_json() -> None:
    wired(runs=(SEED_A,))
    bad_event("run-a", payload="not json")


def _no_such_kind() -> None:
    wired(runs=(SEED_A,))
    bad_event("run-a", kind="no_such_kind")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_a_b, _watch(run_id="run-a"), WatchShown({"events": A_1_3}), id="run"),
    pytest.param(_a_b, _watch(all_runs=True), WatchShown({"events": ALL}), id="all"),
    pytest.param(_a_b, _watch(project=TYPED), WatchShown({"events": A_1_3}), id="project-located"),
    pytest.param(_a_file, _watch(project=Path("notes.txt")), WatchShown({"events": []}), id="project-not-a-folder-still-read"),
    pytest.param(_a_b, _watch(all_runs=True, since=1), WatchShown({"events": [*A_1_3[1:], *B_4_6[1:]]}), id="since"),
    pytest.param(_a_b, _watch(all_runs=True, since=0), WatchShown({"events": ALL}), id="since-zero"),
    pytest.param(_a_b, _watch(all_runs=True, since_seq=3), WatchShown({"events": B_4_6}), id="since-seq"),
    pytest.param(_a_b, _watch(all_runs=True, since_seq=0), WatchShown({"events": ALL}), id="since-seq-zero"),
    pytest.param(
        _a_b, _watch(all_runs=True, since=2, since_seq=1), WatchShown({"events": [A_1_3[2], B_4_6[2]]}),
        id="since-and-since-seq",
    ),
    pytest.param(_a_b, _watch(run_id="run-b"), WatchShown({"events": B_4_6}), id="no-hello-fields"),
    pytest.param(_c_then_a_b, _watch(run_id="run-c", since_seq=2), WatchShown({"events": []}), id="empty"),
    pytest.param(_a_b, _watch(run_id=""), WatchRefused("UnknownRunError", UNKNOWN_EMPTY), id="empty-run-id-is-a-run-id"),
    pytest.param(_nothing, _watch(run_id="run-a", project=TYPED), WatchRefused("CliError", WITH_RUN), id="project-with-run"),
    pytest.param(_nothing, _watch(all_runs=True, project=TYPED), WatchRefused("CliError", WITH_ALL), id="project-with-all"),
    pytest.param(_nothing, _watch(), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-nothing"),
    pytest.param(
        _nothing, _watch(run_id="run-a", all_runs=True), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-run-and-all",
    ),
    pytest.param(_nothing, _watch(run_id="run-a", since=-1), WatchRefused("CliError", SINCE_NEGATIVE), id="since-negative"),
    pytest.param(
        _nothing, _watch(run_id="run-a", since_seq=-1), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), id="since-seq-negative",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", from_now=True, since=0), WatchRefused("CliError", FROM_NOW_SINCE),
        id="from-now-with-since",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, from_now=True, since_seq=0), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        id="from-now-with-since-seq",
    ),
    pytest.param(
        _nothing, _watch(project=TYPED, from_now=True), WatchRefused("CliError", NEEDS_FOLLOW), id="from-now-without-follow",
    ),
    pytest.param(_a_b, _watch(run_id="no-such-run"), WatchRefused("UnknownRunError", UNKNOWN), id="unknown-run"),
    pytest.param(newer_store, _watch(all_runs=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_not_json, _watch(all_runs=True), WatchRefused("JSONDecodeError", DECODE_TEXT), id="validation"),
    pytest.param(
        _no_such_kind, _watch(run_id="run-a"), WatchRefused("ValidationError", str(INVALID)), id="journal-line-refused",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", project=TYPED, follow=True), WatchRefused("CliError", WITH_RUN),
        id="project-with-run-follow",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, project=TYPED, follow=True), WatchRefused("CliError", WITH_ALL),
        id="project-with-all-follow",
    ),
    pytest.param(_nothing, _watch(follow=True), WatchRefused("CliError", EXACTLY_ONE), id="exactly-one-follow"),
    pytest.param(
        _nothing, _watch(run_id="run-a", since=-1, follow=True), WatchRefused("CliError", SINCE_NEGATIVE),
        id="since-negative-follow",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", since_seq=-1, follow=True), WatchRefused("CliError", SINCE_SEQ_NEGATIVE),
        id="since-seq-negative-follow",
    ),
    pytest.param(
        _nothing, _watch(run_id="run-a", from_now=True, since=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE),
        id="from-now-with-since-follow",
    ),
    pytest.param(
        _nothing, _watch(all_runs=True, from_now=True, since_seq=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        id="from-now-with-since-seq-follow",
    ),
    pytest.param(
        _a_b, _watch(run_id="no-such-run", follow=True), WatchRefused("UnknownRunError", UNKNOWN), id="unknown-run-follow",
    ),
    pytest.param(
        _a_b, _watch(run_id="no-such-run", from_now=True, follow=True), WatchRefused("UnknownRunError", UNKNOWN),
        id="unknown-run-follow-from-now",
    ),
    pytest.param(
        newer_store, _watch(run_id="run-a", follow=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema-on-start",
    ),
    pytest.param(
        newer_store, _watch(all_runs=True, follow=True), WatchRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema-on-start-all",
    ),
])
def test_watch(given, when, then, monkeypatch):
    """`given` writes the store; a shown line stands as its `(gseq, run_id, seq)` when it is the line `events` reads
    for its run at its gseq. `~` is `SANDBOX`, so `~/repo` is `REPO`, and the working folder is `SANDBOX`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    monkeypatch.chdir(SANDBOX)
    given()
    runstore = controller()
    assert _placed(runstore.watch(when), None, runstore) == then


def test_an_error_the_controller_does_not_handle_propagates():
    runstore = controller()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        runstore.watch(_watch(all_runs=True))
```

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/runstore/application/test_watch.py && uv run ruff check tests/modules/runstore/application/test_watch.py`
Expected: `37 passed` (36 rows of `test_watch` and `test_an_error_the_controller_does_not_handle_propagates`); `All checks passed!`.

If a row fails, read the real outcome before touching the row: the row's `given` must reach the path its id names (spec section 4.2). Do not change a `then` to match a wrong outcome; a real bug is fixed under `unlit/` with a test and, if it deviates from `am`, a section in `docs/project/engine-deviations.md`.

- [ ] **Step 4: No commit yet**

The card is one commit (Task 5). Leave the change in the working tree.

---

### Task 2: `test_watch_follows` runs the real code

**Files:**
- Modify: `tests/modules/runstore/application/test_watch.py` (the import block is replaced; code is appended at the end of the file)

**Interfaces:**
- Consumes: everything Task 1 produced; `FakePolls(*actions)` (`tests/fakes/fake_polls.py`: wait `i` runs `actions[i]` and returns `True`, then `False`; `waits` counts every call); the runstore contract's `HoldRun`, `RecordRun`, `RecordStory`, `ReleaseRun`, `RunHeld`, `Recorded`, `Applied`, `WatchBroken`.
- Produces (used by Task 3): `record(*seeds: RecordedRunSeed) -> Callable[[], None]`, `_drop_database() -> None`, `_idle() -> None`.

- [ ] **Step 1: Replace the import block**

Replace everything from the module docstring down to (not including) the line `VERSION = importlib.metadata.version("unlit")` with this block, followed by one blank line:

```python
"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
import importlib.metadata
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    EventsShown,
    HoldRun,
    Recorded,
    RecordRun,
    RecordStory,
    ReleaseRun,
    RunHeld,
    ShowEvents,
    WatchBroken,
    WatchEvents,
    WatchFollowing,
    WatchRefused,
    WatchResult,
    WatchShown,
)
from unlit.modules.runstore.domain.event_row import EventRow
```

- [ ] **Step 2: Append the follow support and `test_watch_follows`**

Append to the end of `tests/modules/runstore/application/test_watch.py`, after `test_an_error_the_controller_does_not_handle_propagates`, two blank lines and then:

```python
def _drop_database() -> None:
    """Remove `RUNS_DB` with its `-wal` and `-shm` files."""
    for path in (RUNS_DB, RUNS_DB.with_name("runs.db-wal"), RUNS_DB.with_name("runs.db-shm")):
        path.unlink(missing_ok=True)


def _record_through(runstore: RunstoreController, seed: RecordedRunSeed) -> None:
    """Hold `seed`'s run through `runstore`, record its row and its stories, and release it."""
    held = runstore.hold_run(HoldRun(seed.repository, seed.id))
    assert isinstance(held, RunHeld), held
    assert isinstance(runstore.record_run(RecordRun(seed.run_row())), Recorded)
    for story in seed.stories:
        assert isinstance(runstore.record_story(RecordStory(story)), Recorded)
    assert runstore.release_run(ReleaseRun(held.token)) == Applied()


def record(*seeds: RecordedRunSeed) -> Callable[[], None]:
    """A step that records `seeds` through another program over the same data folder."""
    def act() -> None:
        wired(runs=seeds)
    return act


def more(run_id: str, repository: Path = REPO) -> Callable[[], None]:
    """A step in which another program holds the recorded run `run_id` again and appends its `lease_acquired`, its
    `run_upsert` and the `story_upsert` of `STORY_2`."""
    return record(RecordedRunSeed(run_id, repository=repository, stories=(STORY_2,)))


def _both_more() -> None:
    more("run-a")()
    more("run-b", OTHER)()


def _idle() -> None:
    return None


def _raise(error: BaseException) -> Callable[[], None]:
    def act() -> None:
        raise error
    return act


def _bad_payload() -> None:
    bad_event("run-a", payload="not json")


def _bad_kind_then_more() -> None:
    _no_such_kind()
    more("run-a")()


def _legacy_cancelled() -> None:
    wired(runs=(RecordedRunSeed("run-old"),))
    bad_event("run-old", payload=json.dumps(LEGACY))
    read = controller().events(ShowEvents("run-old", False, None, None, None, None, None))
    assert isinstance(read, EventsShown) and read.data["events"][-1]["payload"] == LEGACY, read


def _replaced_database() -> None:
    wired(runs=(SEED_A, SEED_B))
    old = _store_id()
    _drop_database()
    program = wired()
    program.fakes.ids.new()
    _record_through(program.runstore, SEED_A)
    assert _store_id() not in (old, None)


@pytest.mark.parametrize("given, actions, after_start, when, then, waits", [
    pytest.param(_a_b, (), _idle, _follow(run_id="run-a"), WatchFollowing(_hello(6), A_1_3), 1, id="hello-run"),
    pytest.param(_a_b, (), _idle, _follow(all_runs=True), WatchFollowing(_hello(6), ALL), 1, id="hello-all"),
    pytest.param(_a_b, (), _idle, _follow(project=TYPED), WatchFollowing(_hello(6), A_1_3), 1, id="hello-project"),
    pytest.param(
        _a_b, (), _idle, _follow(run_id="run-a", since=1), WatchFollowing(_hello(6), A_1_3[1:]), 1, id="hello-since",
    ),
    pytest.param(_a_b, (), _idle, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(6), []), 1, id="hello-from-now"),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle), _idle, _follow(run_id="run-a"),
        WatchFollowing(_hello(3), [*A_1_3, *_ids(range(4, 7), "run-a", range(4, 7))]), 3, id="backlog-then-new",
    ),
    pytest.param(
        _a_b, (_both_more,), _idle, _follow(all_runs=True), WatchFollowing(_hello(6), [*ALL, *A_MORE_7_9, *B_MORE_10_12]), 2,
        id="one-cursor-across-runs",
    ),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle, _idle), _idle, _follow(run_id="run-a", since=2),
        WatchFollowing(_hello(3), [A_1_3[2], *_ids(range(4, 7), "run-a", range(4, 7))]), 4, id="filtered-rows-advance-cursor",
    ),
    pytest.param(
        record(SEED_A), (more("run-a"), _idle), _idle, _follow(run_id="run-a", since=99), WatchFollowing(_hello(3), []), 3,
        id="filtered-quiet",
    ),
    pytest.param(
        _nothing, (record(SEED_A, SEED_B),), _idle, _follow(all_runs=True), WatchFollowing(_hello(0, None), ALL), 2,
        id="database-created-later",
    ),
    pytest.param(
        _nothing, (record(SEED_A), more("run-a")), _idle, _follow(project=TYPED),
        WatchFollowing(_hello(0, None), [*A_1_3, *_ids(range(4, 7), "run-a", range(4, 7))]), 3, id="project-appears-later",
    ),
    pytest.param(_nothing, (_idle,), _idle, _follow(all_runs=True), WatchFollowing(_hello(0, None), []), 2, id="empty-machine"),
    pytest.param(
        _a_b, (_both_more,), _idle, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(6), [*A_MORE_7_9, *B_MORE_10_12]), 2, id="from-now-starts-at-head",
    ),
    pytest.param(
        record(SEED_A), (_idle, more("run-a")), _idle, _follow(run_id="run-a", from_now=True),
        WatchFollowing(_hello(3), _ids(range(4, 7), "run-a", range(4, 7))), 3, id="from-now-skips-backlog",
    ),
    pytest.param(
        _a_b, (record(SEED_C),), _idle, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(6), C_7_8), 2,
        id="all-from-now-runs-created-later",
    ),
    pytest.param(
        _nothing, (record(SEED_A, SEED_B),), _idle, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(0, None), ALL), 2, id="from-now-empty-machine",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(run_id="run-a", since_seq=1),
        WatchFollowing(_hello(6), [*A_1_3[1:], *A_MORE_7_9]), 2, id="since-seq-resumes-run",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(6), [*ALL[2:], *A_MORE_7_9]), 2, id="since-seq-resumes-all",
    ),
    pytest.param(
        _a_b, (more("run-a"),), _idle, _follow(project=TYPED, since_seq=2),
        WatchFollowing(_hello(6), [A_1_3[2], *A_MORE_7_9]), 2, id="since-seq-resumes-project",
    ),
    pytest.param(
        _a_b, (), _idle, _follow(all_runs=True, since_seq=6), WatchFollowing(_hello(6), []), 1,
        id="since-seq-at-head-no-reset",
    ),
    pytest.param(
        _a_b, (), record(SEED_C), _follow(all_runs=True, since_seq=9), WatchFollowing(_hello(6, reset=True), C_7_8), 1,
        id="since-seq-above-head-resets",
    ),
    pytest.param(
        _c_then_a_b, (), more("run-c"), _follow(run_id="run-c", since=3, since_seq=99),
        WatchFollowing(_hello(8, reset=True), _ids(range(10, 12), "run-c", range(4, 6))), 1, id="reset-keeps-filters",
    ),
    pytest.param(
        _a_b, (), record(SEED_C, SEED_D), _follow(project=TYPED, since_seq=99), WatchFollowing(_hello(6, reset=True), C_7_8),
        1, id="reset-keeps-project",
    ),
    pytest.param(
        _replaced_database, (), _idle, _follow(all_runs=True, since_seq=2), WatchFollowing(_hello(3), [A_1_3[2]]), 1,
        id="store-id-tells-replaced-database",
    ),
    pytest.param(
        _a_b, (), _idle, _follow(all_runs=True, since=2, since_seq=1), WatchFollowing(_hello(6), [A_1_3[2], B_4_6[2]]), 1,
        id="since-and-since-seq-both-filter",
    ),
    pytest.param(
        record(SEED_B), (record(SEED_A),), _idle, _follow(project=TYPED, since_seq=3),
        WatchFollowing(_hello(3), _ids(range(4, 7), "run-a", range(1, 4))), 2, id="since-seq-project-created-later",
    ),
    pytest.param(
        _legacy_cancelled, (), _idle, _follow(run_id="run-old"),
        WatchFollowing(_hello(3), _ids(range(1, 4), "run-old", range(1, 4))), 1, id="legacy-cancelled-unchanged",
    ),
    pytest.param(
        _a_b, (more("run-a"), _bad_payload), _idle, _follow(all_runs=True),
        WatchFollowing(_hello(6), [*ALL, *A_MORE_7_9, WatchBroken("JSONDecodeError", DECODE_TEXT)]), 2,
        id="mid-stream-error",
    ),
    pytest.param(
        _bad_kind_then_more, (), _idle, _follow(run_id="run-a"),
        WatchFollowing(_hello(7), [*A_1_3, WatchBroken("ValidationError", str(INVALID))]), 0, id="validation-mid-poll",
    ),
    pytest.param(
        _a_b, (_raise(KeyboardInterrupt()),), _idle, _follow(all_runs=True),
        WatchFollowing(_hello(6), [*ALL, "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
])
def test_watch_follows(given, actions, after_start, when, then, waits, monkeypatch):
    """`given` writes the store before the watching program is wired; `actions` run in its waits, `after_start` once
    `watch` has answered and before the stream is drained. A streamed line stands as its `(gseq, run_id, seq)` when it
    is the line `events` reads for its run at its gseq, and the hello's store id as `STORE_ID` when it is the one
    `RUNS_DB` held before the watch. `~` is `SANDBOX`, so `~/repo` is `REPO`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    given()
    polls = FakePolls(*actions)
    runstore = wired(watch_polls=polls).runstore
    store_id = _store_id()
    result = runstore.watch(when)
    after_start()
    assert (_placed(result, store_id, runstore), polls.waits) == (then, waits)
```

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/runstore/application/test_watch.py && uv run ruff check tests/modules/runstore/application/test_watch.py && uv run pytest -q tests/architecture/test_rules.py`
Expected: `67 passed`; `All checks passed!`; `1 passed` (the `scenario-coverage` guard sees a `WatchFollowing` row again).

What each new row proves over the real store (spec section 4.3), for the reader of a failure:

| Rows | Given, then the watching program | Lines (keys) | Waits |
|---|---|---|---|
| `hello-run`, `hello-all`, `hello-project`, `hello-since`, `hello-from-now` | `SEED_A, SEED_B` (head 6) | the backlog through the selector (`since` keeps `seq > 1`); `from_now` none | 1 |
| `backlog-then-new` | `SEED_A` (head 3); wait 1 runs `more("run-a")` | `run-a` gseq 1-6 | 3 |
| `one-cursor-across-runs` | A, B; wait 1 runs `more` of both runs | all 12, each once, in gseq order | 2 |
| `filtered-rows-advance-cursor`, `filtered-quiet` | `SEED_A`; wait 1 `more("run-a")` | `seq > 2`: gseq 3-6; `seq > 99`: none | 4; 3 |
| `database-created-later`, `empty-machine`, `from-now-empty-machine` | no database (hello `(0, None)`) | what a wait records, or none | 2 |
| `project-appears-later` | no database; waits record `SEED_A`, then `more` | `run-a` gseq 1-6 | 3 |
| `from-now-starts-at-head`, `from-now-skips-backlog`, `all-from-now-runs-created-later` | head 6 or 3 | only rows above the head | 2; 3; 2 |
| `since-seq-resumes-run/-all/-project` | A, B; wait 1 `more("run-a")` | rows above the given cursor through the selector | 2 |
| `since-seq-at-head-no-reset`, `since-seq-above-head-resets`, `reset-keeps-filters`, `reset-keeps-project` | `after_start` records after `watch` answered | reset only above head; the filters and the project still apply after a reset | 1 |
| `store-id-tells-replaced-database` | database two (head 3, a new store id) | gseq 3 | 1 |
| `since-and-since-seq-both-filter`, `since-seq-project-created-later` | A, B; or B then wait 1 records A | both filters; the project found later | 1; 2 |
| `legacy-cancelled-unchanged` | `run-old` plus the raw legacy `run_upsert` | gseq 1-3, the last replayed as written | 1 |
| `mid-stream-error`, `validation-mid-poll`, `ctrl-c-in-a-wait` | a bad row, or `KeyboardInterrupt` in a wait | the good lines, then `WatchBroken` (or the text `"KeyboardInterrupt"`) | 2; 0; 1 |

- [ ] **Step 4: No commit yet**

---

### Task 3: the two standalone stream tests run the real code

**Files:**
- Modify: `tests/modules/runstore/application/test_watch.py` (code appended at the end)

**Interfaces:**
- Consumes: `record`, `_drop_database`, `_idle`, `_key`, `_placed`, `SEED_A`, `SEED_B`, `A_1_3`, `ALL`, `_follow`, `RUNS_DB` (Tasks 1 and 2).
- Produces: nothing new.

- [ ] **Step 1: Append the two tests**

Append to the end of the file, after `test_watch_follows`, two blank lines and then:

```python
def _corrupt() -> None:
    """Replace `RUNS_DB` with bytes that are not a database."""
    _drop_database()
    RUNS_DB.write_bytes(b"not a database" * 100)


def test_nothing_of_the_stream_runs_until_it_is_iterated():
    wired(runs=(SEED_A,))
    polls = FakePolls(_idle)
    runstore = wired(watch_polls=polls).runstore
    result = runstore.watch(_follow(all_runs=True))
    record(SEED_B)()
    assert (type(result), result.hello["head"], polls.waits) == (WatchFollowing, 3, 0)
    assert (_placed(result, None, runstore).lines, polls.waits) == (ALL, 2)


def test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged():
    wired(runs=(SEED_A,))
    runstore = wired(watch_polls=FakePolls(_corrupt)).runstore
    lines = iter(runstore.watch(_follow(all_runs=True)).lines)
    assert [_key(next(lines), runstore) for _ in range(3)] == A_1_3
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        next(lines)
```

`test_nothing_of_the_stream_runs_until_it_is_iterated` proves the start is read at `watch` (head 3) and the backlog at the first iteration (`run-b`'s rows, recorded after `watch` answered, are in it), with no wait before iterating. `test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged` proves the three backlog lines come out, then the next poll's real `sqlite3.DatabaseError` leaves the iteration unchanged (not as `WatchBroken`).

- [ ] **Step 2: Run the file and the whole architecture suite**

Run: `uv run pytest -q tests/modules/runstore/application/test_watch.py && uv run ruff check && uv run xarch check --strict`
Expected: `69 passed`; `All checks passed!`; `xarch` exits 0.

- [ ] **Step 3: Check the old rig is gone from the file**

```bash
grep -nE "helpers|FakeWatchReader|FakeRepoFolders|StoreBusyError|StoreSchemaError|WatchPoll|WatchStart|/w/repo|/d/runs.db|\.calls" tests/modules/runstore/application/test_watch.py
grep -n "#" tests/modules/runstore/application/test_watch.py
```

Expected: no output from either.

- [ ] **Step 4: No commit yet**

---

### Task 4: map rows and Finding 27 say what now proves them

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (Finding 27, lines 76-78; rows at lines 940, 957, 960, 965)
- Modify: `docs/project/engine-test-map/README.md` (entry 143, lines 711-712)

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1-3; `D` is the map's alias for `tests/modules/runstore/adapters/test_runs_database.py` (`test_cli.md:441`), already used by RC.25's rows.
- Produces: nothing new.

- [ ] **Step 1: Write the edit script**

Create `/tmp/rc26-docs.py` with exactly this content. Each old text must match exactly once, or the script stops and writes nothing for that file:

```python
from pathlib import Path

CLI = Path("docs/project/engine-test-map/test_cli.md")
README = Path("docs/project/engine-test-map/README.md")

CLI_EDITS = [
    (
        "27. The polls are counted through `Polls` (`FakePolls`/`SleepingPolls`), and the reads `am` spied on\n"
        "    (`store_events.read` `after_seq`, `store_events.head` count) are `FakeWatchReader`'s recorded calls\n"
        "    (`IW::test_watch_follows`). None, by design.\n",
        "27. The polls are counted through `Polls` (`FakePolls`/`SleepingPolls`). The reads `am` spied on\n"
        "    (`store_events.read` `after_seq`, `store_events.head` count) are checked by their outcome: a stream's lines\n"
        "    are listed by their `(gseq, run_id, seq)`, each equal to the `events` read of its run at its gseq, so a\n"
        "    skipped or repeated row fails (`IW::test_watch_follows`). The cursor's step past rows `since` drops shows in no line\n"
        "    over a real store; it is proved by `RW::test_poll` and the loop of `WatchService`. None, by design.\n",
    ),
    (
        "| `test_watch_known_run_with_no_events_is_empty:12407` | reshaped | `RW::test_check_run`, `IW::test_watch` |"
        " row `known-by-runs-row-only`; row `empty` |\n",
        "| `test_watch_known_run_with_no_events_is_empty:12407` | reshaped | `RW::test_check_run`, `IW::test_watch` |"
        " row `known-by-runs-row-only` (a run known by its `runs` row only); row `empty` (a known run with no row above"
        " the cursor) |\n",
    ),
    (
        "rows `filtered-rows-advance-cursor`, `filtered-quiet`: the polls' `after_seq` are the reader's recorded calls"
        " (Finding 27) |\n",
        "rows `filtered-rows-advance-cursor`, `filtered-quiet`: no line repeated or missed, waits counted (Finding 27) |\n",
    ),
    (
        "| `IW::test_watch_follows`, `CW::test_watch_streams`, `RW::test_an_undecodable_row_raises` |"
        " rows `mid-stream-error`, `validation-mid-poll`, `busy-mid-stream`; row `broken`; rows `read`, `poll` |\n",
        "| `IW::test_watch_follows`, `CW::test_watch_streams`, `RW::test_an_undecodable_row_raises`,"
        " `D::test_reading_turns_an_operational_error_into_a_store_error` |"
        " rows `mid-stream-error`, `validation-mid-poll`; row `broken`; rows `read`, `poll`; a busy read is row `busy`"
        " of `D` |\n",
    ),
    (
        "row `from-now-starts-at-head` (`start` asked once, no backlog poll); row `from-now` |\n",
        "row `from-now-starts-at-head` (the hello's head is the cursor; only rows above it are shown); row `from-now` |\n",
    ),
]

README_EDITS = [
    (
        "143. The polls are counted through `Polls`; the reads `am` spied on are `FakeWatchReader`'s recorded calls. None, by\n"
        "     design. [test_cli.md, Finding 27](test_cli.md#findings)\n",
        "143. The polls are counted through `Polls`; the reads `am` spied on are checked by their outcome, a stream's lines\n"
        "     by their gseq keys, each equal to the `events` read at its gseq; the cursor's step past rows `since` drops is proved by the adapter's\n"
        "     poll and the service's loop. None, by design. [test_cli.md, Finding 27](test_cli.md#findings)\n",
    ),
]

for path, edits in ((CLI, CLI_EDITS), (README, README_EDITS)):
    text = path.read_text()
    for old, new in edits:
        if text.count(old) != 1:
            raise SystemExit(f"{path}: expected exactly one match for {old[:70]!r}, found {text.count(old)}")
        text = text.replace(old, new)
    path.write_text(text)
print("edited")
```

- [ ] **Step 2: Run it**

Run: `uv run python /tmp/rc26-docs.py`
Expected: `edited`.

- [ ] **Step 3: No dropped id is still named, and the meta-tests pass**

```bash
grep -rn "busy-mid-stream\|store-busy-on-start\|filtered-quiet\`: the polls\|FakeWatchReader's recorded" docs/project/engine-test-map/
grep -n "IW::" docs/project/engine-test-map/test_cli.md | grep -n "store-busy"
uv run pytest -q tests/architecture
```

Expected: no output from the two `grep`s (the only `store-busy` rows left in the map are `CN`'s `records-refused-store-busy`, which do not name `IW`); `tests/architecture` all pass (`test_map_rows_name_real_tests.py` and `test_findings_name_their_closing.py` included; Finding 27 still ends with "None, by design.").

- [ ] **Step 4: No commit yet**

---

### Task 5: flips, ids, durations, gates and the one commit

**Files:**
- No new edits (flips are temporary and put back).

**Interfaces:**
- Consumes: everything from Tasks 1-4.
- Produces: the card's commit.

- [ ] **Step 1: See each test fail for the right reason (recipe step 4)**

First keep a copy: `cp tests/modules/runstore/application/test_watch.py /tmp/rc26-good.py`. For each line below, make the temporary edit in `test_watch.py`, run that one test with `-vv`, read that the failure shows the real outcome, then put the file back with `cp /tmp/rc26-good.py tests/modules/runstore/application/test_watch.py`. A flip that passes means the row does not reach its path: fix its `given`.

| Flip (temporary edit) | Run (`uv run pytest -q -vv "tests/modules/runstore/application/test_watch.py::<id>"`) | The failure must show |
|---|---|---|
| row `run`: `WatchShown({"events": A_1_3})` → `WatchShown({"events": A_1_3[:2]})` | `test_watch[run]` | the real keys, `(3, 'run-a', 3)` included |
| row `empty`: `WatchShown({"events": []})` → `WatchShown({"events": C_7_8})` | `test_watch[empty]` | `'events': []` |
| row `project-not-a-folder-still-read`: `[]` → `A_1_3` | `test_watch[project-not-a-folder-still-read]` | `'events': []`, not a refusal |
| row `empty-run-id-is-a-run-id`: `WatchRefused("UnknownRunError", UNKNOWN_EMPTY)` → `WatchShown({"events": []})` | `test_watch[empty-run-id-is-a-run-id]` | `WatchRefused(kind='UnknownRunError', message="run '' is not in the projection ...")` |
| row `validation`: kind `"JSONDecodeError"` → `"ValueError"` | `test_watch[validation]` | `kind='JSONDecodeError'` |
| row `project-with-run`: `WITH_RUN` → `WITH_ALL` | `test_watch[project-with-run]` | `--project cannot be combined with RUN` |
| `test_an_error_the_controller_does_not_handle_propagates`: `match="not a database"` → `match="boom"` | `test_an_error_the_controller_does_not_handle_propagates` | `Actual message: 'file is not a database'` |
| row `filtered-quiet`: waits `3` → `2` | `test_watch_follows[filtered-quiet]` | waits `3` |
| row `store-id-tells-replaced-database`: `_hello(3)` → `_hello(3, reset=True)` | `test_watch_follows[store-id-tells-replaced-database]` | `'cursor_reset': False` and `store_id` `STORE_ID` |
| row `empty-machine`: `_hello(0, None)` → `_hello(0)` | `test_watch_follows[empty-machine]` | `'store_id': None` |
| row `mid-stream-error`: `*A_MORE_7_9` → `*A_MORE_7_9[:2]` | `test_watch_follows[mid-stream-error]` | keys through `(9, 'run-a', 6)`, then `WatchBroken(kind='JSONDecodeError', ...)` |
| row `ctrl-c-in-a-wait`: `[*ALL, "KeyboardInterrupt"]` → `[*ALL]` | `test_watch_follows[ctrl-c-in-a-wait]` | the lines end with `'KeyboardInterrupt'` |
| `_legacy_cancelled`: `payload=json.dumps(LEGACY)` → `payload=json.dumps({"id": "run-old", "status": "canceled"})` | `test_watch_follows[legacy-cancelled-unchanged]` | the given's assertion: the read payload is not `LEGACY` |
| `test_nothing_of_the_stream_runs_until_it_is_iterated`: `(WatchFollowing, 3, 0)` → `(WatchFollowing, 6, 0)` | `test_nothing_of_the_stream_runs_until_it_is_iterated` | head `3` |
| `test_an_error_..._ends_the_stream_unchanged`: `== A_1_3` → `== ALL[:2]` | `test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged` | the three keys `(1..3, 'run-a', 1..3)` |
| same test: `match="not a database"):` (the last one) → `match="boom"):` | same | `Actual message: 'file is not a database'` |

Then `cp /tmp/rc26-good.py tests/modules/runstore/application/test_watch.py` once more and `git diff --stat` must show only `test_watch.py`, `test_cli.md` and `README.md`.

- [ ] **Step 2: Durations and ids (recipe step 8)**

```bash
uv run pytest -q --durations=10 tests/modules/runstore/application/test_watch.py
uv run pytest --collect-only -q tests/modules/runstore/application/test_watch.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

Expected:
- `69 passed`; every duration under 1 s, or named in the report (see Review Focus item 5: `store-id-tells-replaced-database` reached 0.98-1.07 s on a loaded machine).
- The `diff` shows the summary line (`72 tests` → `69 tests`) and exactly these three gone lines:

```
< tests/modules/runstore/application/test_watch.py::test_watch[store-busy]
< tests/modules/runstore/application/test_watch.py::test_watch[store-busy-on-start]
< tests/modules/runstore/application/test_watch.py::test_watch_follows[busy-mid-stream]
```

Then check the old fakes still have users, so nothing is deleted (spec section 3.8):

```bash
grep -rlw "FakeWatchReader" tests
grep -rlw "FakeRepoFolders" tests
```

Expected: `helpers.py` and the fakes' own files (and `test_logs.py` and others for `FakeRepoFolders`) still name them; `test_watch.py` does not appear.

- [ ] **Step 3: The three gates**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 4: Commit (recipe step 9)**

```bash
git add -A tests docs/project
git commit -m "tests(runstore): watch runs the real code" \
  -m "test_watch runs the real RunstoreController.watch over WatchService, DbWatchReader and LocalRepoFolders, with real SQLite and folders in the sandbox; FakePolls (an edge) still scripts the waits, and a wait's action now records into the real store through another wired program (record, more). A line stands in then as its (gseq, run_id, seq) key once it equals the real events read of its run at its gseq." \
  -m "Where the code and the plan disagree, the code wins:
- A busy read cannot be made fast: StoreBusyError comes only after BUSY_TIMEOUT_SECONDS = 30. store-busy, store-busy-on-start and busy-mid-stream are dropped (below).
- The empty string is an unknown run: empty-run-id-is-a-run-id answers UnknownRunError, as am's watch_for does; no deviation.
- The hello's am and runs_dir are the wired program's: importlib.metadata.version('unlit') and UNLIT / 'runs'.
- The store id is minted by FakeIdSource: the hello's store_id is checked against RUNS_DB's meta row; the replaced database is made by a program that spends one id first.
- The decode refusal's kind is JSONDecodeError (validation, mid-stream-error), not the fake's ValueError.
- The unhandled error is the real sqlite3.DatabaseError (file is not a database), in both unhandled-error tests.
- The reader's recorded calls go (an own-code fake). What they proved is moved onto the answer: the exact keys of the lines shown, each line equal to the events read at its gseq, and the waits. filtered-rows-advance-cursor, filtered-quiet and part of one-cursor-across-runs now prove only no line repeated, none missed, waits counted: a cursor that did not move past rows since drops shows in no line over a real store. That step stays proved by RW::test_poll and WatchService's loop (Finding 27 reworded).
- A legacy cancelled row is written raw with bad_event: record_run turns cancelled into canceled.
- then is a literal variant (the scenario-coverage guard): the spec's after-the-stream one-shot oracle is replaced by literal keys plus the per-line events check.
- No fake, port test or LEGACY_RUNSTORE entry goes: FakeWatchReader is still named by helpers.py, FakeRepoFolders by test_logs.py and others. Task 28 deletes them." \
  -m "Dropped: tests/modules/runstore/application/test_watch.py::test_watch[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_watch.py::test_watch[store-busy-on-start]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_watch.py::test_watch_follows[busy-mid-stream]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]"
```

The run's workflow adds the `Plan-Hash` trailer to card commits. If you commit by hand on this card branch, end the message with the `Plan-Hash` trailer that the plan commit carries: `git log -1 --format=%B -- docs/superpowers/plans/rc-26-tests-runstore-76f39c15.md | grep Plan-Hash`.

---

## Self-review (run against the spec)

1. **Spec coverage.**
   - Section 1 (goal, 69 ids, `FakePolls` stays): Tasks 1-3; Task 5 Step 2.
   - Section 2 (constraints): Global Constraints; Task 1 Step 1 (`xarch where`); Task 3 Step 3 (no old rig, no `#`).
   - Section 3.1 (three busy ids dropped): Task 5 Steps 2 and 4. 3.2 (`""` is unknown): row `empty-run-id-is-a-run-id`, flip in Task 5. 3.3 (`VERSION`, `RUNS_DIR` computed): Task 1 constants; every `_hello` compares them. 3.4 (store id from the `meta` row; second database spends an id): `_store_id`, `STORE_ID`, `_replaced_database`. 3.5 (`JSONDecodeError`): rows `validation`, `mid-stream-error`. 3.6 (real `DatabaseError`): both unhandled-error tests. 3.7 (recorded calls go; weakening named): Plan notes, Task 4 (Finding 27, row 957), commit body. 3.8 (nothing deleted): Task 5 Step 2's `grep`. 3.9 (legacy row written raw): `_legacy_cancelled`.
   - Section 4.1 (paths, seeds, `more`, `record`, oracles, `HOME`): Task 1 constants and `test_watch`'s `monkeypatch`; `more`/`record` in Task 2. The `_shown`/`_all()`/stream oracle is replaced, with the reason, by literal keys plus `_key` (Plan notes, second bullet); `_store_id` and `_hello` are as specified.
   - Section 4.2 (36 rows + unhandled test): Task 1. 4.3 (30 rows): Task 2. 4.4 (two standalone tests): Task 3.
   - Section 5 (map rows, Finding 27 and README 143): Task 4. Section 6 (tests, flips, ids, durations): Task 5. Section 7 (risks: re-hold, `-wal`/`-shm`, no database, `monkeypatch`): `more` (checked, no ids spent), `_drop_database`, the `(0, None)` rows, `monkeypatch`. Section 9 (task order, one commit, `Plan-Hash`): Tasks 1-5.
2. **Placeholder scan.** No "TBD", "TODO", "similar to", or step without its code. Every code step carries the full text.
3. **Type consistency.** `_placed(result, store_id, runstore)` and `_key(line, runstore)` are called with those arguments in Tasks 1-3; `record`, `more`, `_idle`, `_drop_database` are defined in Task 2 before Task 3 uses them; `_hello(head, store_id=STORE_ID, reset=False)` everywhere.
4. **Review Focus.** Items 1, 2, 3, 5 map to Task 5 Steps 1-2 and the fixture; item 4 (the seam) is not touched by this card. The likeliest wrong-path givens each have a flip in Task 5 Step 1.
<!-- task-pipeline: validated -->
