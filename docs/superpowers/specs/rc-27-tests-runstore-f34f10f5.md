# RC.27 tests(runstore): logs run the real code: design

Card `f34f10f5` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 27 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.26 (`76f39c15`); its commit `d06de19e` (`test_watch.py`) and RC.25's `14e53a76` (`test_status.py`) are
the precedent to copy: seeds recorded through the real journal, a poll action that records through another wired
program (`test_watch.py::record`), `_drop_database` / `_corrupt`, `newer_store()`, `rewrite_run(..., status="bogus")`
and `BOGUS_REFUSAL` (`test_status.py:205-215`), a busy store dropped by name, literal `Result` variants as `then`.

## 1. Goal

Move `tests/modules/runstore/application/test_logs.py` (511 lines, 63 ids: `test_logs` 26 rows, `test_logs_follows`
36 rows, `test_an_error_the_controller_does_not_handle_propagates`) off the old rig (`helpers.controller` over
`FakeLogsReader`, `FakeAttemptFiles`, `FakeRepoFolders`, paths `/w/repo`, `/runs/...`, `/d/runs/...`) onto `wired(...)`
/ `controller(...)` of `tests/modules/runstore/application/wired.py`, so every row runs the real
`RunstoreController.logs` (`unlit/modules/runstore/application/controller.py:211-221`) over the real `LogsService`
(`application/services/logs_service.py`), `DbLogsReader`, `LocalAttemptFiles` (with `LocalRunTree`) and
`LocalRepoFolders`, with real SQLite and real files under `SANDBOX`. `FakePolls` stays: it is an edge (RCT 4.1) and
still scripts what happens between two polls; a poll action that changed a fake now writes a file, records into the
real store, or removes a folder. 60 ids are kept; 3 are dropped by name (section 3.1). The card is the size of RC.26
(439 lines, one sitting); no split.

## 2. Inherited constraints

- RCT 4.3 (line 270): `FakeLogsReader` is a fake of own code over SQLite, replaced by `DbLogsReader`. RCT 4.4 (lines
  292-293): `FakeAttemptFiles` and `FakeRepoFolders` are disk fakes, replaced by `LocalAttemptFiles(tree, layout)` and
  `LocalRepoFolders(files)`.
- RCT 3.1 / 4.1 (lines 53-91, 215-228): only the ten edge fakes (`FakePolls` among them) plus `Mock(spec=Reexec)`; no
  new `Fake*` class, no fake or spec mock of own code, disk or SQLite. `FakePolls.waits` is an edge's record and may be
  asserted on.
- RCT 5.3 (lines 364-401): paths under `SANDBOX` (`REPO`, `DATA` of `tests/fakes/edges.py`); `wired(**given)` writes the
  starting state through the real controller; a needed keyword or helper is added to the module's `wired.py`.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named in the
  commit body under `Dropped:`; an assertion on an own-code fake becomes one on the `Result`, on a real read, or on an
  edge fake.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report.
- Plan: the Story D interfaces paragraph, the recipe, the Global Constraints and the Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before editing a file; `tests/scenario/`, `tests/soak/`, the profile and `tests/architecture/test_rules.py`
  are not edited; the three gates green.
- `xarch where` (integration tier): `test_logs.py` may import `bootstrap/`, the runstore controller, `contract/`,
  `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.

## 3. Where the code and the plan disagree (the code wins)

1. **Three cases have no way through real code.** Dropped by name:
   - `test_logs.py::test_logs[store-busy]`: moved to
     `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]`.
     A busy read raises only after `BUSY_TIMEOUT_SECONDS = 30.0` (`adapters/runs_database.py:27`), as RC.24 to RC.26
     found.
   - `test_logs.py::test_logs_follows[read-raises]`: fake-only. `LocalAttemptFiles.read_bytes` returns `b""` on every
     `OSError` and raises nothing (`adapters/local_attempt_files.py:24-31`); a `CliError` from a read exists only in
     the fake. The broken-stream shape stays proved by the real `-gone` rows (section 4.3).
   - `test_logs.py::test_logs_follows[ctrl-c-during-drain]`: fake-only. A terminal attempt drains with no wait, so no
     edge runs between two reads where a `KeyboardInterrupt` could come from. `ctrl-c-in-a-wait` stays (the
     `FakePolls` action raises).

2. **`status-before-read` is kept, weaker.** The old row changed the file and the status in a hook that ran after the
   status lookup and before the byte read of the same round. Real code has no seam there. The row is kept with the
   change made by its one poll action (append `last words\n` and record attempt 2 `ok`, from offset 6): it proves that
   bytes written in the same interval the attempt went terminal are drained before `end`, with one wait. That the
   status is looked up *before* the read of its round is no longer visible; it is the order of `LogsService._stream`
   (`logs_service.py:87-104`). This weakening is named in the commit body, the report and map row `test_cli.md:797`
   (section 5), never kept alive by a fake.

3. **The record refusal's kind is `ValidationError`.** `RECORD_ERROR` (`RefusedValueError("ValueError", ...)`) is
   replaced by a real `runs` row the model refuses: `rewrite_run("run-a", status="bogus")`. The real refusal keeps the
   inner name (`controller.py` `_kind`), so row `validation` expects `LogsRefused("ValidationError", BOGUS_REFUSAL)`,
   with `BOGUS_REFUSAL` computed as `test_status.py:209-215` does (a test-local copy: `test_status.py` is not this
   card's file).

4. **The schema refusal is the real one.** `SCHEMA_ERROR` becomes `newer_store()`, message `NEWER_REFUSAL`.

5. **The unhandled error is real.** `sqlite3.DatabaseError` (`file is not a database`) replaces `RuntimeError("boom")` in
   `test_an_error_the_controller_does_not_handle_propagates`. Its name stays.

6. **Paths are the layout's.** The attempt rows record their artifacts where the store keeps them:
   `UNLIT / "runs" / "run-a" / "card-1" / "<phase>.<n>" / {prompt.txt, result.json, stdout.log}`
   (`StoreLayout.attempt_path`, `domain/store_layout.py:43-46`); the deterministic step folders are the same layout's
   `verify.1`, `verify.2`. Texts in messages name `REPO` (the real, resolved sandbox folder), not `/w/repo`.

7. **`card-gone`, `phase-gone`, `attempt-gone` and `run-gone` are rows that say so.** The journal only upserts
   subtasks, phases and attempts (`adapters/db_run_rows.py:114-186`) and deletes only a whole run during replay. The
   four rows delete one row of `RUNS_DB` with a new helper, `drop_rows` (section 4.1), beside `rewrite_run`.

8. **The fakes' recorded reads go.** The refusal rows `since-offset-without-follow-0`, `-negative`,
   `follow-since-offset-negative` and `repo-dir-not-a-folder` proved with `ASKS_NOTHING` / `NEVER_READ` that nothing
   was asked. Over real code they are given a store that would refuse every read (`newer_store()`) and, for the
   since-offset rows, a `repo_dir` that is no folder: the expected `CliError` (or `RepoDirError`) can only win if the
   refusal comes before the folder is located and before the store is read.

9. **No fake, port test or `LEGACY_RUNSTORE` entry goes.** `FakeLogsReader`, `FakeAttemptFiles` and `FakeRepoFolders`
   are still named by `tests/modules/runstore/application/helpers.py` and `test_recording_reads.py` (and
   `FakeRepoFolders` by others). Task 28 (RC.28) deletes them with `helpers.py`.

The commit message and the report name each of these.

## 4. Observable behaviour

`test_logs.py` imports from `tests.modules.runstore.application.wired` (`wired`, `controller`, `RecordedRunSeed`,
`newer_store`, `NEWER_REFUSAL`, `rewrite_run`, `drop_rows`, `RUNS_DB`, `UNLIT`), from `tests.fakes.edges` (`REPO`,
`SANDBOX`, `NOW`) and `tests.fakes.fake_polls` (`FakePolls`); never from `helpers`, and no longer imports
`FakeLogsReader`, `FakeAttemptFiles`, `FakeRepoFolders`, `CliError`, `RefusedValueError`, `StoreBusyError` or
`StoreSchemaError`. The sandbox is emptied before each test by the autouse fixture in `conftest.py`. Every `then`
stays a literal `Result` variant (`LogsShown(...)`, `LogsRefused(...)`, `LogsFollowing(...)`), built from the test's
own path and payload helpers, never from a read of the code under test.

### 4.1 Given state

Paths: `RUN_DIR = UNLIT / "runs" / "run-a" / "card-1"`; `ATT(phase, n) = RUN_DIR / f"{phase}.{n}"`;
`STEP1, STEP2 = ATT("verify", 1), ATT("verify", 2)`; `OUT1, OUT2 = ATT("implement", 1) / "stdout.log",
ATT("implement", 2) / "stdout.log"`; `STEP_OUT1, STEP_OUT2 = STEP1 / "stdout.log", STEP2 / "stdout.log"`.

The seed, `_seed(latest="started", verify="started", stdout=True) -> RecordedRunSeed`: run `run-a` in `REPO`; stories
`story-0` then `story-1` (`title`, `level` 0); subtasks `(story-0, card-0)` and `(story-1, card-1)` (`branch`,
`base_branch`); phases of `card-1`, in order: `spec` (agent, `done`), `implement` (agent, `started`), `verify`
(deterministic, status `verify`), `review` (agent, `pending`); attempts: `spec` 1 `ok`, `implement` 1 `gate_failed`,
`implement` 2 `latest` (with no `stdout_path` when `stdout` is false). Each attempt: `exit_code` `None` for `started`,
`0` for `ok`, `1` otherwise; `prompt_path`, `result_path`, `stdout_path` at `ATT(phase, n)`; a `dispatch` as
`test_status.py:57-59`. `TREE = _seed()`.

Row keys of `given` (a dict, as today):

- `seed`: the seed recorded, default `TREE`; `None` records nothing (old `trees: []`).
- `texts` / `logs`: `{path: text}` / `{path: bytes}` written through `wired(logs=...)` (texts encoded UTF-8).
- `steps`: the numbers of the `verify.N` folders made before wiring (`mkdir(parents=True)`), default `(1, 2)`; `()`
  makes none (old `steps: {}`).
- `store`: a zero-argument step run after wiring and seeding (`newer_store`, `_bogus`).
- `chdir`: true for a row whose `when` types a relative `repo_dir`; it runs with `monkeypatch.chdir(SANDBOX)`.
- `actions` (follow rows): zero-argument poll actions handed to `wired(logs_polls=FakePolls(*actions))`.

Poll actions and steps (test-local, zero-argument):

- `_append(path, data)`, `_put(path, data)`: real file writes (`_put` replaces the file).
- `record(seed)`: `wired(runs=(seed,))`, another program over the same `DATA` re-holding the released run and
  upserting its rows (`test_watch.py::record`). `_status(latest)` = `record(_seed(latest))`; `_verify(status)` likewise.
- `_both(*acts)`: runs each in order.
- `_gone_step(n)`: `shutil.rmtree(ATT("verify", n))`. `_no_folder`: `shutil.rmtree(REPO)`.
- `_raise(error)`: raises `error`. `_idle`: does nothing.
- `drop_rows(...)` partials for the four `-gone` rows.

New helper in `tests/modules/runstore/application/wired.py`, beside `rewrite_run`, with this contract:

> `drop_rows(table: str, **where: object) -> None`: delete every row of `RUNS_DB`'s `table` whose columns equal all of
> `where`, foreign keys off, writing no event, for a row the journal never removes. A `where` that matches no row
> raises `LookupError`, nothing deleted.

It gets two tests in `tests/modules/runstore/application/test_wired.py` (integration tier, where `wired.py`'s other
helpers are tested): `test_dropped_rows_no_longer_read_back` (seed a run with two attempts, `drop_rows("attempts",
run_id="run-a", n=2)`, the real `load_run` / status read shows attempt 1 only) and
`test_dropping_rows_that_are_not_there_raises_and_deletes_nothing` (`LookupError`, the run reads back unchanged).

### 4.2 `test_logs` (26 ids, 25 kept)

`then` unchanged in shape from today: `_agent(phase, n, status, **texts)` and `_step(n, stdout=, stderr=)` build the
payload with the section 4.1 paths (`Path` values, as `model_dump()` keeps them).

| Id | Given | Then |
|---|---|---|
| `latest`, `earlier-attempt`, `stdout-never-written` | `TREE`; `texts` at `ATT("implement", n)` as today | as today, new paths |
| `deterministic-highest`, `deterministic-earlier`, `deterministic-missing-stderr` | `TREE`; steps `(1, 2)`; `texts` at `STEP1`/`STEP2` | as today, new paths |
| `no-flags-skips-deterministic` | `TREE`; `STEP_OUT2` written | `_agent("implement", 2, "started")`: `verify` has no attempt row |
| `since-offset-without-follow-0`, `since-offset-without-follow-negative` | `newer_store`; `repo_dir=SANDBOX / "gone"` (no folder) | `LogsRefused("CliError", SINCE_NEEDS_FOLLOW)` (section 3.8) |
| `unknown-run`, `follow-unknown-run` | seed `None` | `LogsRefused("UnknownRunError", f"run 'run-a' is not in the projection for {REPO} (`unlit runs` lists the ones that are)")` |
| `unknown-card`, `unknown-phase`, `unknown-attempt`, and their `follow-` forms | `TREE` | texts unchanged (`recorded phases: spec, implement, verify, review`; `recorded attempts: 1, 2`) |
| `repo-dir-not-a-folder` | `newer_store`; `chdir(SANDBOX)`; `repo_dir=Path("gone")` | `LogsRefused("RepoDirError", f"--repo-dir 'gone' is not a directory (resolved to {SANDBOX / 'gone'})")`: located before the store is read |
| `deterministic-nothing-on-disk`, `follow-deterministic-none` | `TREE`; steps `()` | `STEP_NONE` |
| `deterministic-unknown-attempt` | `TREE`; steps `(1, 2)` | `STEP_UNKNOWN` |
| `store-schema` | `TREE`, then `newer_store` | `LogsRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `validation` | `TREE`, then `rewrite_run("run-a", status="bogus")` | `LogsRefused("ValidationError", BOGUS_REFUSAL)` (section 3.3) |
| `follow-no-stdout-path` | `_seed(stdout=False)` | the `CliError` text unchanged |
| `follow-since-offset-negative` | `newer_store`; `repo_dir=SANDBOX / "gone"` | `LogsRefused("CliError", "--since-offset must be 0 or more, got -1")` |
| `store-busy` | dropped (section 3.1) | |

`test_an_error_the_controller_does_not_handle_propagates`: `UNLIT` made and `RUNS_DB` written with
`b"not a database" * 100` (as `test_watch.py::_corrupt`); `controller().logs(_show())` raises `sqlite3.DatabaseError`
matching `not a database`.

### 4.3 `test_logs_follows` (36 ids, 34 kept)

Each row: `w = wired(runs=(seed,), logs=..., logs_polls=polls)` after the step folders are made; `result =
w.runstore.logs(when)`; assert `(_drained(result), polls.waits) == (then, waits)`. Lines and waits are as today, with
`OUT1`, `OUT2`, `STEP_OUT1`, `STEP_OUT2` of section 4.1. What changes is how each `given` is real:

| Rows | Given now |
|---|---|
| `hello-and-backlog`, `multibyte-not-split`, `since-offset-resumes`, `picks-up-appended`, `waits-for-missing-file`, `since-offset-beyond-end-waits`, `truncated-emits-nothing-new`, `invalid-bytes-keep-offsets`, `started-never-ends-on-poll-bound` | `TREE`; `logs` and file-write actions as today |
| `deterministic-follows-stdout-log` | `TREE`; steps `(1, 2)`; `STEP_OUT2` |
| `ends-on-ok`, `-schema_invalid`, `-gate_failed`, `-harness_error` | `TREE`; action `_both(_append(OUT2, b"last words\n"), _status(<status>))` |
| `status-before-read` | `TREE`; `OUT2 = b"first\n"`; actions `[_both(_append(OUT2, b"last words\n"), _status("ok"))]`; `since_offset=6`; lines and waits (1) unchanged (section 3.2) |
| `complete-file-ends-without-waiting`, `terminal-missing-file-ends`, `terminal-flushes-partial-utf8`, `since-offset-at-eof`, `since-offset-past-eof`, `followed-latest-attempt` | `_seed(<latest>)` recorded terminal from the start; zero waits |
| `followed-older-attempt` | `TREE`; `OUT1` |
| `deterministic-latest-done`, `-failed`, `-superseded`, `-pending`, `-started` | `_seed(verify=<status>)`; steps `(1, 2)` |
| `run-gone` | action `lambda: drop_rows("runs", id="run-a")`; the `LogsBroken` text names `REPO`: `f"run 'run-a' is not in the projection for {REPO} any more"` |
| `card-gone` | action `drop_rows("subtasks", run_id="run-a", card_id="card-1")` |
| `phase-gone` | action `drop_rows("phases", run_id="run-a", card_id="card-1", name="implement")` |
| `attempt-gone` | action `drop_rows("attempts", run_id="run-a", card_id="card-1", phase="implement", n=2)` |
| `step-folder-gone` | steps `(1, 2)`; action `_gone_step(2)`; text `... recorded attempts: 1` unchanged |
| `repo-dir-gone` | action `_no_folder`; `LogsBroken("RepoDirError", f"--repo-dir '{REPO}' is not a directory (resolved to {REPO})")` |
| `ctrl-c-in-a-wait` | action `_raise(KeyboardInterrupt())` |
| `read-raises`, `ctrl-c-during-drain` | dropped (section 3.1) |

`_world`, `_World`, `_on_read`, `_unhooked`, `NO_CARD`, `ONLY_ATTEMPT_1`, `ASKS_NOTHING`, `NOT_A_FOLDER`,
`NEVER_READ`, `SCHEMA_ERROR`, `BUSY_ERROR`, `RECORD_ERROR` go; `_drained`, `_hello`, `_chunk`, `_end`, `_show`,
`_follow` stay.

## 5. Map rows and Findings

`docs/project/engine-test-map/test_cli.md` names `IL::` (this file) at `:54` and `:757-808`;
`test_cli_read_only.md:42` names `IL::test_logs` row `unknown-run` (kept). Every function name stays, so
`tests/architecture/test_map_rows_name_real_tests.py` stays green. Edits:

- Row `:763` (`repo-dir-not-a-folder`, "(the reader never asked)"): becomes "(refused before a store that would refuse
  every read is read)".
- Row `:793` (`test_logs_follow_mid_stream_error_goes_to_stderr`): `IL::test_logs_follows` row `read-raises` is
  replaced by rows `run-gone`, `repo-dir-gone` (a mid-stream error ends the stream as `LogsBroken`); note that a read
  error has no real path (`read_bytes` raises nothing). `CL` row `broken` stays.
- Row `:797` (`status-before-read`): note reworded per section 3.2: "bytes written in the interval the attempt went
  terminal are drained before `end`; the lookup-before-read order inside one round has no edge over real code".
- Row `:808` (`ctrl-c-during-drain`): `IL::test_logs_follows` leaves the row; `CL::test_logs_streams` row `ctrl-c`
  stays; note: "a drain runs no edge, so no interrupt is injected there over real code".
- `grep -n "IL::\|store-busy" docs/project/engine-test-map/` after the edit: no row names a dropped `IL` id. If a
  Finding's text describes `FakeLogsReader` / `FakeAttemptFiles` reads, it is reworded and still ends with what closes
  it (`test_findings_name_their_closing.py`).

## 6. Tests that prove it (tier and why)

All are integration tier (`tests/modules/runstore/application/`): they drive the real controller through the real
program `bootstrap/` wires over the edge fakes, the tier the plan gives application use cases.

- `test_logs.py::test_logs[...]` 25 rows and `test_an_error_the_controller_does_not_handle_propagates` (4.2).
- `test_logs.py::test_logs_follows[...]` 34 rows (4.3).
- `test_wired.py::test_dropped_rows_no_longer_read_back`,
  `test_wired.py::test_dropping_rows_that_are_not_there_raises_and_deletes_nothing` (4.1): the new test-support
  helper's contract, integration tier because it is proved through the real store's read.

Recipe step 4 applies: flip one expected outcome per `Result` variant (`LogsShown`, `LogsRefused`, `LogsFollowing`
ending in `end`, ending in `LogsBroken`, ending in `"KeyboardInterrupt"`, and the unhandled-error test), read that the
failure shows the real outcome, put it back. Also flip the given of each refusal row of section 3.8 and read `StoreSchemaError`: that proves the given still
reaches the path its id names. For `repo-dir-not-a-folder` the flip is `repo_dir=REPO`. For the three since-offset rows
it is both a valid `since_offset` (`None` for the two without `--follow`, `0` for `follow-since-offset-negative`) and
`repo_dir=REPO` together: flipping only the `since_offset` gives `RepoDirError`, which proves the folder is located
before the store is read but is not the `StoreSchemaError` that this check reads.

Collected ids: 63 before, 60 after in `test_logs.py` (plus 2 new in `test_wired.py`); `diff /tmp/before.txt
/tmp/after.txt` over `test_logs.py` shows exactly the three ids of section 3.1. Every test under 1 s
(`--durations=10`; a follow row wires at most two programs).

## 7. Error paths and risks

- `record(...)` re-holds a released run through a new program; each program's `FakeIdSource` counts from 1. If the
  store refuses a repeated token, spend ids as RC.23 did (`program.fakes.ids.new()`).
- Re-recording the seed upserts every row; a phase keeps its `position`, so `recorded phases: spec, implement, verify,
  review` stays in order. If a re-record reorders or duplicates, record only the changed attempt or phase through a
  held run (`test_watch.py::_record_through` shape).
- `drop_rows` with foreign keys off leaves orphan child rows; `load_run` builds the tree top-down
  (`adapters/run_queries.py:160-188`), so orphans are not read.
- `chdir` and any environment change go through `monkeypatch`, restored per test (Review Focus 3).
- If a row's real outcome differs from the old fake's beyond sections 3.2-3.8, the code wins: the row takes the real
  outcome, and the commit and report say so; a bug the real code shows is fixed with a test and, if it deviates from
  `am`, written up in `docs/project/engine-deviations.md`.

## 8. Out of scope

- The other Story D files and Task 28's deletions (`helpers.py`, the three fakes, their `LEGACY_RUNSTORE` entries).
- Any change under `unlit/` (none expected); `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, `tests/architecture/test_rules.py`;
  `test_status.py` (its `BOGUS_REFUSAL` is copied, not moved).

## 9. For the planner

Small tasks, each green on its own: (1) `drop_rows` in `wired.py` with its two `test_wired.py` tests; (2) the seed,
paths, steps and the `test_logs` rows plus the unhandled-error test; (3) the `test_logs_follows` rows; (4) map rows
(section 5); then the recipe's steps 8-9 and one commit:

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runstore): logs run the real code" -m "<section 3 items>" \
  -m "Dropped: tests/modules/runstore/application/test_logs.py::test_logs[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_logs.py::test_logs_follows[read-raises]: fake-only
Dropped: tests/modules/runstore/application/test_logs.py::test_logs_follows[ctrl-c-during-drain]: fake-only"
```

The commit carries the `Plan-Hash` trailer as the recent card commits do. The plan carries the Global Constraints and
Review Focus of the parent plan verbatim.
