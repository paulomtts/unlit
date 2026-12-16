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
