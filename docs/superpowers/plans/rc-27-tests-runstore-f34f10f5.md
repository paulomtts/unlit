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

---

# RC.27 tests(runstore): logs run the real code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `tests/modules/runstore/application/test_logs.py` off the old rig (`helpers.controller` over `FakeLogsReader`, `FakeAttemptFiles`, `FakeRepoFolders`) onto `wired(...)` / `controller(...)`, so every row runs the real `RunstoreController.logs` over `LogsService`, `DbLogsReader`, `LocalAttemptFiles` and `LocalRepoFolders`, with real SQLite and real files under `SANDBOX`. `FakePolls` (an edge) still scripts what happens between two polls.

**Architecture:** Each row's `given` is a dict: `seed` (a `RecordedRunSeed` recorded through the real journal, default `TREE`; `None` records nothing), `texts`/`logs` (files written where the store keeps an attempt's artifacts, `UNLIT/runs/run-a/card-1/<phase>.<n>/`), `steps` (the `verify.N` folders made), `store` (a step run after seeding: `newer_store`, `_bogus`), and for follow rows `actions` (poll actions given to `FakePolls`). A poll action writes a real file, records a new status through another wired program over the same data folder (`record`, `_status`), deletes a store row the journal never removes (`drop_rows`, new in `wired.py`) or removes a folder. `then` stays a literal `Result` variant.

**Tech Stack:** Python 3.13, pytest, SQLite (`sqlite3`), pydantic, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-27-tests-runstore-f34f10f5.md` (prepended above, verbatim). Parent plan: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story D, Task 27, "The migration recipe"). Parent spec: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`. Precedent: commits `d06de19e` (RC.26, `test_watch.py`) and `14e53a76` (RC.25, `test_status.py`).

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

Card-specific (from the spec, section 2 and section 8):

- `uv run xarch where <path>` before editing a file. `test_logs.py` may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.
- Only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class. `FakePolls.waits` is an edge's record and may be asserted on.
- No wall clock in a test. Every test runs in under 1 s (`--durations=10`), or is named in the report.
- Not edited: anything under `unlit/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, `tests/architecture/test_rules.py`, `test_status.py` (its `BOGUS_REFUSAL` is copied, not moved).
- No fake, port test, `helpers.py` or `LEGACY_RUNSTORE` entry is deleted (spec 3.9): Task 28 does that.
- The card is one commit (spec section 9). Tasks 1-4 end with their own checks green and nothing committed; Task 5 runs the flips, the three gates, and commits everything. Between Task 2 and Task 3 the `scenario-coverage` guard (in `tests/architecture/test_rules.py` and `xarch check --strict`) may report that `LogsFollowing` or `LogsBroken` has no row: that is expected, because the follow rows come back in Task 3; from Task 3 on all three gates are green.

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

- Item 1: exactly three ids go (spec 3.1): Task 5 Step 2's `diff` shows them and nothing else; Task 5 Step 4's commit body names them. The `status-before-read` weakening (spec 3.2) is named in the commit body and map row (Task 4).
- Item 2: Task 5 Step 1 flips one row per `Result` variant and the unhandled-error test, and flips the *given* of each refusal row of spec 3.8 (`since-offset-without-follow-0`, `-negative`, `follow-since-offset-negative`, `repo-dir-not-a-folder`) so the failure reads `StoreSchemaError`: that proves the refusal wins before the folder is located and before the store is read.
- Item 3: the working folder changes only through `monkeypatch.chdir(SANDBOX)`, restored per test; the autouse `_empty_sandbox` fixture (`conftest.py`) moves the sandbox aside before each test, so the programs of one test share `RUNS_DB` and the run tree within that test only. Module-level constants are paths and seeds, never a store read.
- Item 4: the seam is not touched by this card.
- Item 5: Task 5 Step 2 runs `--durations=10`. The draft below ran 60 tests in about 33 s on a loaded machine; the slowest were the `ends-on-*` and `status-before-read` rows (two programs, two recordings) at 0.72-0.82 s. Name any row over 1 s in the report.

## Plan notes (checked against the real code before writing)

The code below was written and run in this worktree at `d06de19e`, then the worktree was restored. `test_logs.py`: 60 passed; `test_wired.py`: 10 passed; the full `uv run pytest -q`: 16050 passed; `uv run pytest -q tests/architecture`: 147 passed with the map edits of Task 4; `uv run xarch check --strict`: exit 0; `uv run ruff check`: clean; the collected-id `diff` showed exactly the three dropped ids. Each flip in Task 5 Step 1 was run and failed showing the real outcome. Facts that shape the code, and where this plan departs from the spec's sketch:

- **No `chdir` key.** The `scenario-coverage` guard refuses an `if` in a test body (`test_logs has an 'if' in its body`). So `test_logs` runs every row with `monkeypatch.chdir(SANDBOX)`; only `repo-dir-not-a-folder` types a relative path, and every other row's paths are absolute, so the other rows are unchanged by it.
- **Re-recording the seed keeps the phase order.** `record(_seed("ok"))` (a new `wired(runs=...)` over the same `DATA`) re-holds the released run and upserts every row; a later read still lists `recorded phases: spec, implement, verify, review`. No ids need spending.
- **`model_dump()` keeps `Path`s.** The seed's attempt paths are written as `str` (the journal takes JSON); the read gives `Path` values, so `_agent`/`_step` build `Path`s.
- **The record refusal.** `rewrite_run("run-a", status="bogus")` makes `DbLogsReader` (through `RunsDatabase.reading()`) raise `RefusedValueError` with kind `ValidationError` and the pydantic message `BOGUS_REFUSAL`, computed as `test_status.py:211-220` does.
- **Wiring does not touch `RUNS_DB`.** The unhandled-error test writes the non-database bytes first, then wires; `controller()` succeeds and `.logs(_show())` raises `sqlite3.DatabaseError` (`file is not a database`).
- **`step-folder-gone`** removes `verify.2` (and the followed `stdout.log` in it); the next round's status lookup fails first with `... has no attempt 2 any more; recorded attempts: 1`.
- **`repo-dir-gone`** removes `REPO`; `LocalRepoFolders.locate` still resolves it to `REPO`, so the text is `--repo-dir '{REPO}' is not a directory (resolved to {REPO})`.

---

## File Structure

- Modify `tests/modules/runstore/application/wired.py`: add `drop_rows` at the end (Task 1).
- Modify `tests/modules/runstore/application/test_wired.py`: two tests for `drop_rows` (Task 1).
- Rewrite `tests/modules/runstore/application/test_logs.py` (same path, same three function names, 60 of its 63 ids): Task 2 writes everything but the follow rows; Task 3 adds the follow part.
- Modify `docs/project/engine-test-map/test_cli.md` rows at lines 763, 793, 797, 808 (Task 4).

---

### Task 1: `drop_rows` deletes a row the journal never removes

**Files:**
- Modify: `tests/modules/runstore/application/wired.py` (append at the end, after `rewrite_run`)
- Test: `tests/modules/runstore/application/test_wired.py`

**Interfaces:**
- Consumes: `RUNS_DB`, `RecordedRunSeed`, `wired` (already in `wired.py`); `sqlite3` (already imported there).
- Produces: `drop_rows(table: str, **where: object) -> None` in `tests/modules/runstore/application/wired.py`. Task 3 calls it as `partial(drop_rows, "runs", id="run-a")` and with `table` `subtasks`, `phases`, `attempts`.

- [ ] **Step 1: Check where the files sit**

Run: `uv run xarch where tests/modules/runstore/application/wired.py && uv run xarch where tests/modules/runstore/application/test_wired.py`
Expected: both are integration-tier test code; they may import the runstore controller, `contract/`, `domain/`, `bootstrap/`, `tests/fakes/`.

- [ ] **Step 2: Write the failing tests**

In `tests/modules/runstore/application/test_wired.py`, change the import of `wired`'s names and add the controller import below it:

```python
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, drop_rows, newer_store, wired
from unlit.modules.runstore.application.controller import RunstoreController
```

Add `PhaseEntry` to the `unlit.modules.runstore.contract` import list (after `LoadRun`):

```python
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    ListCheckpointCards,
    LoadRun,
    PhaseEntry,
    ReadRecordedRun,
    ReadRefused,
    RunRecorded,
    SavedEntry,
    ShowRunCheckpoint,
)
```

After the line `ENTRY = CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None)`, add:

```python
DISPATCH = {"harness": "claude", "model": "m", "role": "implement", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r"}
TWO_ATTEMPTS = RecordedRunSeed(
    "r1",
    stories=(STORY,),
    subtasks=(("s1", SUBTASK),),
    phases=(("s1", "c1", PhaseEntry("implement", "agent", "started", NOW, None, None)),),
    attempts=(
        ("s1", "c1", "implement", {"n": 1, "status": "gate_failed", "dispatch": DISPATCH}),
        ("s1", "c1", "implement", {"n": 2, "status": "started", "dispatch": DISPATCH}),
    ),
)
```

At the end of the file, add:

```python
def _attempt_numbers(runstore: RunstoreController) -> list[int]:
    run = runstore.load_run(LoadRun(REPO, "r1")).run
    return [attempt["n"] for attempt in run["stories"][0]["subtasks"][0]["phases"][0]["attempts"]]


def test_dropped_rows_no_longer_read_back():
    runstore = wired(runs=[TWO_ATTEMPTS]).runstore
    drop_rows("attempts", run_id="r1", n=2)
    assert _attempt_numbers(runstore) == [1]


def test_dropping_rows_that_are_not_there_raises_and_deletes_nothing():
    runstore = wired(runs=[TWO_ATTEMPTS]).runstore
    with pytest.raises(LookupError, match="no attempts row has"):
        drop_rows("attempts", run_id="r9", n=2)
    assert _attempt_numbers(runstore) == [1, 2]
```

The second test's `where` matches `n=2` but not `run_id="r9"`: it proves every column of `where` must match, and that a miss deletes nothing.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/application/test_wired.py`
Expected: collection error, `ImportError: cannot import name 'drop_rows'`.

- [ ] **Step 4: Write `drop_rows`**

Append to `tests/modules/runstore/application/wired.py` (two blank lines after `rewrite_run`):

```python


def drop_rows(table: str, **where: object) -> None:
    """Delete every row of `RUNS_DB`'s `table` whose columns equal all of `where`, foreign keys off, writing no event,
    for a row the journal never removes. A `where` that matches no row raises `LookupError`, nothing deleted."""
    condition = " AND ".join(f"{column} = ?" for column in where)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        if connection.execute(f"SELECT 1 FROM {table} WHERE {condition}", tuple(where.values())).fetchone() is None:
            raise LookupError(f"no {table} row has {where!r}")
        connection.execute(f"DELETE FROM {table} WHERE {condition}", tuple(where.values()))
        connection.commit()
    finally:
        connection.close()
```

`table` and the column names come only from the test's own code, as in `rewrite_run`; the values are bound parameters.

- [ ] **Step 5: Run them to see them pass**

Run: `uv run pytest -q tests/modules/runstore/application/test_wired.py && uv run ruff check tests/modules/runstore/application/`
Expected: `10 passed`; `All checks passed!`

Do not commit (the card is one commit, Task 5).

---

### Task 2: `test_logs` and the unhandled-error test run the real code

**Files:**
- Rewrite: `tests/modules/runstore/application/test_logs.py`

**Interfaces:**
- Consumes: from `tests.modules.runstore.application.wired`: `NEWER_REFUSAL`, `RUNS_DB`, `UNLIT`, `RecordedRunSeed`, `Wired`, `controller`, `newer_store`, `rewrite_run`, `wired`; from `tests.fakes.edges`: `REPO`, `SANDBOX`; `FakePolls` from `tests.fakes.fake_polls`.
- Produces (Task 3 uses, all in `test_logs.py`): `RUN`, `CARD`, `REPO`, `ATT(phase: str, n: int) -> Path`, `STEP1`, `STEP2`, `OUT1`, `OUT2`, `STEP_OUT1`, `STEP_OUT2`, `COMPLETE`, `_seed(latest: str = "started", verify: str = "started", *, stdout: bool = True) -> RecordedRunSeed`, `TREE`, `_show(**given) -> ShowLogs`, `_follow(**given) -> ShowLogs`, `Step = Callable[[], None]`, `_idle() -> None`, `_wired(given: dict[str, object], polls: FakePolls | None = None) -> Wired`.

- [ ] **Step 1: Record the ids and check where the file sits (recipe steps 1-2)**

```bash
uv run pytest --collect-only -q tests/modules/runstore/application/test_logs.py > /tmp/before.txt
tail -1 /tmp/before.txt
uv run xarch where tests/modules/runstore/application/test_logs.py
```

Expected: `63 tests collected`; `test, integration tier`, may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/`, `tests/modules/runstore/`.

- [ ] **Step 2: Write the new file (everything but the follow rows)**

Replace the whole of `tests/modules/runstore/application/test_logs.py` with:

```python
"""Use case: show one attempt's artifacts, or follow its stdout."""
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    Wired,
    controller,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.modules.runstore.contract import (
    LogsRefused,
    LogsShown,
    PhaseEntry,
    ShowLogs,
)
from unlit.modules.runstore.domain.run_summary import RunStatus

RUN, STORY, CARD = "run-a", "story-1", "card-1"
RUN_DIR = UNLIT / "runs" / RUN / CARD
EXIT_CODES = {"started": None, "ok": 0}
NAMES = {"prompt": "prompt.txt", "result": "result.json", "stdout": "stdout.log"}
DISPATCH = {
    "harness": "claude", "model": "m", "role": "implement", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
}


def ATT(phase: str, n: int) -> Path:
    """The folder of attempt `n` of `phase` of `card-1` of `run-a`, where the store keeps it."""
    return RUN_DIR / f"{phase}.{n}"


STEP1, STEP2 = ATT("verify", 1), ATT("verify", 2)
OUT1, OUT2 = ATT("implement", 1) / "stdout.log", ATT("implement", 2) / "stdout.log"
STEP_OUT1, STEP_OUT2 = STEP1 / "stdout.log", STEP2 / "stdout.log"
COMPLETE = "first line\nsecond líne\n€uro\n"

SINCE_NEEDS_FOLLOW = "--since-offset needs --follow: it resumes a stream, and without --follow there is no stream"
UNKNOWN_RUN = f"run 'run-a' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"
UNKNOWN_CARD = "card 'card-9' is not in run 'run-a' (`unlit status run-a` lists the cards that are)"
UNKNOWN_PHASE = "card 'card-1' has no phase 'deploy'; recorded phases: spec, implement, verify, review"
UNKNOWN_ATTEMPT = "phase 'implement' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
STEP_NONE = "phase 'verify' of card 'card-1' has no recorded attempt yet"
STEP_UNKNOWN = "phase 'verify' of card 'card-1' has no attempt 7; recorded attempts: 1, 2"
NOWHERE = SANDBOX / "gone"


def _bogus_refusal() -> str:
    """Pydantic's message for a run record, `Run`, whose only bad field is the status `bogus`."""
    try:
        create_model("Run", status=(RunStatus, ...)).model_validate({"status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunStatus accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _attempt(phase: str, n: int, status: str, *, stdout: bool = True) -> dict[str, object]:
    folder = ATT(phase, n)
    return {
        "n": n, "status": status, "exit_code": EXIT_CODES.get(status, 1), "dispatch": DISPATCH,
        "prompt_path": str(folder / "prompt.txt"), "result_path": str(folder / "result.json"),
        "stdout_path": str(folder / "stdout.log") if stdout else None,
    }


def _seed(latest: str = "started", verify: str = "started", *, stdout: bool = True) -> RecordedRunSeed:
    """Run `run-a` in `REPO`: story `story-0` holding `card-0`, then story `story-1` holding `card-1`, whose phases are
    `spec` (done, attempt 1 `ok`), `implement` (attempt 1 `gate_failed`, attempt 2 `latest`, with no stdout path when
    `stdout` is false), `verify` (deterministic, status `verify`, no attempt row) and `review` (pending, no attempt)."""
    return RecordedRunSeed(
        RUN,
        stories=(
            {"card_id": "story-0", "title": "Story zero", "level": 0},
            {"card_id": STORY, "title": "Story one", "level": 0},
        ),
        subtasks=(
            ("story-0", {"card_id": "card-0", "branch": "t/card-0", "base_branch": "main"}),
            (STORY, {"card_id": CARD, "branch": "t/card-1", "base_branch": "main"}),
        ),
        phases=(
            (STORY, CARD, PhaseEntry("spec", "agent", "done", None, None, None)),
            (STORY, CARD, PhaseEntry("implement", "agent", "started", None, None, None)),
            (STORY, CARD, PhaseEntry("verify", "deterministic", verify, None, None, None)),
            (STORY, CARD, PhaseEntry("review", "agent", "pending", None, None, None)),
        ),
        attempts=(
            (STORY, CARD, "spec", _attempt("spec", 1, "ok")),
            (STORY, CARD, "implement", _attempt("implement", 1, "gate_failed")),
            (STORY, CARD, "implement", _attempt("implement", 2, latest, stdout=stdout)),
        ),
    )


TREE = _seed()


def _texts(phase: str, n: int, **texts: str) -> dict[Path, str]:
    return {ATT(phase, n) / NAMES[name]: text for name, text in texts.items()}


def _artifact(path: Path | None, text: str | None) -> dict[str, object]:
    return {"path": path, "present": text is not None, "text": text}


def _agent(phase: str, n: int, status: str, **texts: str) -> dict[str, object]:
    folder = ATT(phase, n)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": phase, "attempt": n, "status": status,
        "exit_code": EXIT_CODES.get(status, 1), "artifacts": {
            "prompt": _artifact(folder / "prompt.txt", texts.get("prompt")),
            "result": _artifact(folder / "result.json", texts.get("result")),
            "stdout": _artifact(folder / "stdout.log", texts.get("stdout")),
            "stderr": _artifact(None, None),
        },
    }


def _step(n: int, *, stdout: str | None = None, stderr: str | None = None) -> dict[str, object]:
    folder = ATT("verify", n)
    return {
        "run_id": RUN, "story_id": STORY, "card": CARD, "phase": "verify", "attempt": n, "status": None, "exit_code": None,
        "artifacts": {
            "prompt": _artifact(None, None), "result": _artifact(None, None),
            "stdout": _artifact(folder / "stdout.log", stdout), "stderr": _artifact(folder / "stderr.log", stderr),
        },
    }


def _show(**given: object) -> ShowLogs:
    """`logs run-a card-1 --repo-dir REPO`, with `given` replacing any field."""
    fields = {
        "run_id": RUN, "card": CARD, "phase": None, "attempt": None, "follow": False, "since_offset": None, "repo_dir": REPO,
        **given,
    }
    return ShowLogs(**fields)


def _follow(**given: object) -> ShowLogs:
    """`_show(**given)` with `--follow`."""
    return _show(follow=True, **given)


Step = Callable[[], None]


def _idle() -> None:
    return None


def _bogus() -> None:
    rewrite_run(RUN, status="bogus")


def _wired(given: dict[str, object], polls: FakePolls | None = None) -> Wired:
    """The program of one row: the `verify.N` folders of `given["steps"]` made, its texts and logs written, its seed
    recorded, then its `store` step run."""
    for n in given.get("steps", (1, 2)):
        ATT("verify", n).mkdir(parents=True, exist_ok=True)
    seed = given.get("seed", TREE)
    logs = {path: text.encode() for path, text in given.get("texts", {}).items()} | given.get("logs", {})
    program = wired(runs=() if seed is None else (seed,), logs=logs, logs_polls=polls)
    given.get("store", _idle)()
    return program


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2", stdout="o2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2", stdout="o2")), id="latest",
    ),
    pytest.param(
        {"texts": _texts("implement", 1, prompt="p1", result="{not json", stdout="o1")}, _show(phase="implement", attempt=1),
        LogsShown(_agent("implement", 1, "gate_failed", prompt="p1", result="{not json", stdout="o1")), id="earlier-attempt",
    ),
    pytest.param(
        {"texts": _texts("implement", 2, prompt="p2", result="r2")}, _show(),
        LogsShown(_agent("implement", 2, "started", prompt="p2", result="r2")), id="stdout-never-written",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2", STEP2 / "stderr.log": "err 2"}}, _show(phase="verify"),
        LogsShown(_step(2, stdout="out 2", stderr="err 2")), id="deterministic-highest",
    ),
    pytest.param(
        {"texts": {STEP1 / "stdout.log": "out 1", STEP1 / "stderr.log": "err 1"}}, _show(phase="verify", attempt=1),
        LogsShown(_step(1, stdout="out 1", stderr="err 1")), id="deterministic-earlier",
    ),
    pytest.param(
        {"texts": {STEP2 / "stdout.log": "out 2"}}, _show(phase="verify"), LogsShown(_step(2, stdout="out 2")),
        id="deterministic-missing-stderr",
    ),
    pytest.param(
        {"texts": {STEP_OUT2: "out 2"}}, _show(), LogsShown(_agent("implement", 2, "started")),
        id="no-flags-skips-deterministic",
    ),
    pytest.param(
        {"store": newer_store}, _show(since_offset=0, repo_dir=NOWHERE), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-0",
    ),
    pytest.param(
        {"store": newer_store}, _show(since_offset=-5, repo_dir=NOWHERE), LogsRefused("CliError", SINCE_NEEDS_FOLLOW),
        id="since-offset-without-follow-negative",
    ),
    pytest.param({"seed": None}, _show(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="unknown-run"),
    pytest.param({}, _show(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="unknown-card"),
    pytest.param({}, _show(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="unknown-phase"),
    pytest.param(
        {}, _show(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="unknown-attempt",
    ),
    pytest.param(
        {"store": newer_store}, _show(repo_dir=Path("gone")),
        LogsRefused("RepoDirError", f"--repo-dir 'gone' is not a directory (resolved to {NOWHERE})"),
        id="repo-dir-not-a-folder",
    ),
    pytest.param(
        {"steps": ()}, _show(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="deterministic-nothing-on-disk",
    ),
    pytest.param(
        {}, _show(phase="verify", attempt=7), LogsRefused("UnknownAttemptError", STEP_UNKNOWN), id="deterministic-unknown-attempt",
    ),
    pytest.param({"store": newer_store}, _show(), LogsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param({"store": _bogus}, _show(), LogsRefused("ValidationError", BOGUS_REFUSAL), id="validation"),
    pytest.param({"seed": None}, _follow(), LogsRefused("UnknownRunError", UNKNOWN_RUN), id="follow-unknown-run"),
    pytest.param({}, _follow(card="card-9"), LogsRefused("UnknownCardError", UNKNOWN_CARD), id="follow-unknown-card"),
    pytest.param({}, _follow(phase="deploy"), LogsRefused("UnknownPhaseError", UNKNOWN_PHASE), id="follow-unknown-phase"),
    pytest.param(
        {}, _follow(phase="implement", attempt=7), LogsRefused("UnknownAttemptError", UNKNOWN_ATTEMPT), id="follow-unknown-attempt",
    ),
    pytest.param(
        {"steps": ()}, _follow(phase="verify"), LogsRefused("UnknownAttemptError", STEP_NONE), id="follow-deterministic-none",
    ),
    pytest.param(
        {"seed": _seed(stdout=False)}, _follow(),
        LogsRefused(
            "CliError",
            "attempt 2 of phase 'implement' of card 'card-1' recorded no stdout path, so there is no file to follow",
        ),
        id="follow-no-stdout-path",
    ),
    pytest.param(
        {"store": newer_store}, _follow(since_offset=-1, repo_dir=NOWHERE),
        LogsRefused("CliError", "--since-offset must be 0 or more, got -1"), id="follow-since-offset-negative",
    ),
])
def test_logs(given, when, then, monkeypatch):
    monkeypatch.chdir(SANDBOX)
    result = _wired(given).runstore.logs(when)
    assert result == then


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().logs(_show())
```

What each row's `given` now means as real state (spec 4.1-4.2): `TREE` is recorded through the real journal; `texts` are files where the store keeps the attempt (`UNLIT/runs/run-a/card-1/<phase>.<n>/`); the `verify.1`/`verify.2` folders are made unless `steps` is `()`; `newer_store` marks `RUNS_DB` as written by a newer `unlit`, so any read would be refused; `_bogus` rewrites the run's status to one the model refuses. The since-offset rows and `repo-dir-not-a-folder` are given a store that would refuse every read, and the since-offset rows a `repo_dir` that is no folder: their expected refusal can only win if it comes before both.

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/runstore/application/test_logs.py && uv run ruff check tests/modules/runstore/application/test_logs.py`
Expected: `26 passed` (25 `test_logs` rows and the unhandled-error test); `All checks passed!`. A row that fails shows the real outcome: if it is not the outcome named in spec section 4.2, stop and compare with the spec (spec section 7, last bullet: the code wins, and the commit and report say so).

Do not commit.

---

### Task 3: `test_logs_follows` runs the real code

**Files:**
- Modify: `tests/modules/runstore/application/test_logs.py` (imports; insert the follow part between `test_logs` and `test_an_error_the_controller_does_not_handle_propagates`)

**Interfaces:**
- Consumes: everything Task 2 produced; `drop_rows(table: str, **where: object) -> None` from Task 1.
- Produces: `test_logs_follows` (34 rows); test-local poll steps `_append`, `_put`, `record`, `_status`, `_both`, `_gone_step`, `_no_folder`, `_raise`; helpers `_drained`, `_hello`, `_chunk`, `_end`.

- [ ] **Step 1: Extend the imports**

At the top of `test_logs.py`, the import block becomes:

```python
"""Use case: show one attempt's artifacts, or follow its stdout."""
import shutil
import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    Wired,
    controller,
    drop_rows,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.modules.runstore.contract import (
    LogsBroken,
    LogsFollowing,
    LogsRefused,
    LogsResult,
    LogsShown,
    PhaseEntry,
    ShowLogs,
)
from unlit.modules.runstore.domain.run_summary import RunStatus
```

- [ ] **Step 2: Insert the follow part**

Directly after `test_logs` (its last line is `    assert result == then`) and before `def test_an_error_the_controller_does_not_handle_propagates():`, insert (with two blank lines before and after):

```python
def _append(path: Path, data: bytes) -> Step:
    def act() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("ab") as handle:
            handle.write(data)
    return act


def _put(path: Path, data: bytes) -> Step:
    def act() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return act


def record(seed: RecordedRunSeed) -> Step:
    """A step in which another program over the same data folder holds the run again and records `seed`."""
    def act() -> None:
        wired(runs=(seed,))
    return act


def _status(latest: str) -> Step:
    return record(_seed(latest))


def _both(*acts: Step) -> Step:
    def act() -> None:
        for each in acts:
            each()
    return act


def _gone_step(n: int) -> Step:
    def act() -> None:
        shutil.rmtree(ATT("verify", n))
    return act


def _no_folder() -> None:
    shutil.rmtree(REPO)


def _raise(error: BaseException) -> Step:
    def act() -> None:
        raise error
    return act


def _drained(result: LogsResult) -> LogsResult:
    """`result` as it is, or for `LogsFollowing` the same with its lines drained into a list; a `KeyboardInterrupt`
    raised while draining ends the list with the text `"KeyboardInterrupt"`."""
    if not isinstance(result, LogsFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    return LogsFollowing(result.hello, lines)


def _hello(path: Path, offset: int = 0) -> dict[str, object]:
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def _chunk(offset: int, text: str) -> dict[str, object]:
    return {"offset": offset, "text": text}


def _end(status: str) -> dict[str, object]:
    return {"event": "end", "status": status}


@pytest.mark.parametrize("given, when, then, waits", [
    pytest.param(
        {"logs": {OUT2: b"line one\nline two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "line one\nline two\n")]), 1, id="hello-and-backlog",
    ),
    pytest.param(
        {"logs": {OUT2: b"caf\xc3"}, "actions": [_append(OUT2, b"\xa9 ok\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "é ok\n")]), 3, id="multibyte-not-split",
    ),
    pytest.param(
        {"logs": {OUT2: b"stdout of implement.2\n"}}, _follow(since_offset=10),
        LogsFollowing(_hello(OUT2, 10), [_chunk(10, "implement.2\n")]), 1, id="since-offset-resumes",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_append(OUT2, b"more\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "more\n")]), 3, id="picks-up-appended",
    ),
    pytest.param(
        {"actions": [_put(OUT2, b"late\n"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "late\n")]), 3, id="waits-for-missing-file",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"verify 2\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "verify 2\n")]), 1, id="deterministic-follows-stdout-log",
    ),
    pytest.param(
        {"logs": {OUT2: b"short\n"}, "actions": [_idle]}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), []), 2, id="since-offset-beyond-end-waits",
    ),
    pytest.param(
        {"logs": {OUT2: b"0123456789"}, "actions": [_put(OUT2, b"012"), _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "0123456789")]), 3, id="truncated-emits-nothing-new",
    ),
    pytest.param(
        {"logs": {OUT2: b"ok\xff\n"}, "actions": [_append(OUT2, b"next\n")]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "ok�\n"), _chunk(4, "next\n")]), 2, id="invalid-bytes-keep-offsets",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("ok"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("ok")]), 1,
        id="ends-on-ok",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("schema_invalid"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("schema_invalid")]), 1,
        id="ends-on-schema_invalid",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("gate_failed"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("gate_failed")]), 1,
        id="ends-on-gate_failed",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("harness_error"))]},
        _follow(), LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), _chunk(6, "last words\n"), _end("harness_error")]), 1,
        id="ends-on-harness_error",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_both(_append(OUT2, b"last words\n"), _status("ok"))]},
        _follow(since_offset=6),
        LogsFollowing(_hello(OUT2, 6), [_chunk(6, "last words\n"), _end("ok")]), 1, id="status-before-read",
    ),
    pytest.param(
        {"seed": _seed("gate_failed"), "logs": {OUT2: COMPLETE.encode()}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, COMPLETE), _end("gate_failed")]), 0, id="complete-file-ends-without-waiting",
    ),
    pytest.param(
        {"logs": {OUT2: b"x\n"}, "actions": [_idle, _idle]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "x\n")]), 3, id="started-never-ends-on-poll-bound",
    ),
    pytest.param(
        {"seed": _seed("ok")}, _follow(), LogsFollowing(_hello(OUT2), [_end("ok")]), 0, id="terminal-missing-file-ends",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"caf\xc3"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "caf"), _chunk(3, "�"), _end("ok")]), 0, id="terminal-flushes-partial-utf8",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"done\n"}}, _follow(since_offset=5),
        LogsFollowing(_hello(OUT2, 5), [_end("ok")]), 0, id="since-offset-at-eof",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"done\n"}}, _follow(since_offset=50),
        LogsFollowing(_hello(OUT2, 50), [_end("ok")]), 0, id="since-offset-past-eof",
    ),
    pytest.param(
        {"seed": _seed(verify="done"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("ok")]), 0, id="deterministic-latest-done",
    ),
    pytest.param(
        {"seed": _seed(verify="failed"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-latest-failed",
    ),
    pytest.param(
        {"seed": _seed(verify="started"), "logs": {STEP_OUT1: b"v\n"}}, _follow(phase="verify", attempt=1),
        LogsFollowing(_hello(STEP_OUT1), [_chunk(0, "v\n"), _end("gate_failed")]), 0, id="deterministic-superseded",
    ),
    pytest.param(
        {"seed": _seed(verify="pending"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-pending",
    ),
    pytest.param(
        {"seed": _seed(verify="started"), "logs": {STEP_OUT2: b"v\n"}}, _follow(phase="verify"),
        LogsFollowing(_hello(STEP_OUT2), [_chunk(0, "v\n")]), 1, id="deterministic-latest-started",
    ),
    pytest.param(
        {"logs": {OUT1: b"one\n"}}, _follow(phase="implement", attempt=1),
        LogsFollowing(_hello(OUT1), [_chunk(0, "one\n"), _end("gate_failed")]), 0, id="followed-older-attempt",
    ),
    pytest.param(
        {"seed": _seed("ok"), "logs": {OUT2: b"two\n"}}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "two\n"), _end("ok")]), 0, id="followed-latest-attempt",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "runs", id=RUN)]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownRunError", f"run 'run-a' is not in the projection for {REPO} any more")],
        ),
        1, id="run-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "subtasks", run_id=RUN, card_id=CARD)]}, _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownCardError", "card 'card-1' is not in run 'run-a' any more")]
        ),
        1, id="card-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [partial(drop_rows, "phases", run_id=RUN, card_id=CARD, name="implement")]},
        _follow(),
        LogsFollowing(
            _hello(OUT2), [_chunk(0, "first\n"), LogsBroken("UnknownPhaseError", "card 'card-1' has no phase 'implement' any more")]
        ),
        1, id="phase-gone",
    ),
    pytest.param(
        {
            "logs": {OUT2: b"first\n"},
            "actions": [partial(drop_rows, "attempts", run_id=RUN, card_id=CARD, phase="implement", n=2)],
        },
        _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("UnknownAttemptError", "phase 'implement' of card 'card-1' has no attempt 2 any more")],
        ),
        1, id="attempt-gone",
    ),
    pytest.param(
        {"logs": {STEP_OUT2: b"first\n"}, "actions": [_gone_step(2)]}, _follow(phase="verify"),
        LogsFollowing(
            _hello(STEP_OUT2),
            [
                _chunk(0, "first\n"),
                LogsBroken("UnknownAttemptError", "phase 'verify' of card 'card-1' has no attempt 2 any more; recorded attempts: 1"),
            ],
        ),
        1, id="step-folder-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_no_folder]}, _follow(),
        LogsFollowing(
            _hello(OUT2),
            [_chunk(0, "first\n"), LogsBroken("RepoDirError", f"--repo-dir '{REPO}' is not a directory (resolved to {REPO})")],
        ),
        1, id="repo-dir-gone",
    ),
    pytest.param(
        {"logs": {OUT2: b"first\n"}, "actions": [_raise(KeyboardInterrupt())]}, _follow(),
        LogsFollowing(_hello(OUT2), [_chunk(0, "first\n"), "KeyboardInterrupt"]), 1, id="ctrl-c-in-a-wait",
    ),
])
def test_logs_follows(given, when, then, waits):
    polls = FakePolls(*given.get("actions", ()))
    result = _wired(given, polls).runstore.logs(when)
    assert (_drained(result), polls.waits) == (then, waits)
```

How each old `given` is real now (spec 4.3): a status change is another program recording `_seed(<status>)` into the same store (`_status`); a terminal attempt from the start is `_seed(<status>)` as the row's `seed`; a run, card, phase or attempt that is gone is its store row deleted with `drop_rows`; a step folder that is gone is removed from disk; a repository folder that is gone is `REPO` removed. `status-before-read` now appends the bytes and records `ok` in its one wait (spec 3.2): it proves that bytes written in the interval the attempt went terminal are drained before `end`, with one wait.

- [ ] **Step 3: Run the file**

Run: `uv run pytest -q tests/modules/runstore/application/test_logs.py && uv run ruff check tests/modules/runstore/application/test_logs.py && uv run xarch check --strict`
Expected: `60 passed`; `All checks passed!`; `xarch` exit 0 (it prints the profile and `own check` lines; a violation would print `N violation(s)`).

- [ ] **Step 4: Check the old rig is gone from the file**

Run: `grep -nE '(^|[^"])\b(CliError|RefusedValueError|StoreBusyError|StoreSchemaError)\b($|[^"])|helpers|FakeLogsReader|FakeAttemptFiles|FakeRepoFolders|/w/repo|/runs/|/d/runs|^\s*#' tests/modules/runstore/application/test_logs.py`
Expected: no output. The error class names are matched only outside quotes: the kind strings `"CliError"` and `"StoreSchemaError"` in `LogsRefused(...)` are literal `Result` fields and stay; what must be gone is any import or use of the classes themselves.

Do not commit.

---

### Task 4: the map rows say what now proves them

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md:763`, `:793`, `:797`, `:808`

**Interfaces:**
- Consumes: the ids of Tasks 2-3 (`IL` is `tests/modules/runstore/application/test_logs.py`, `test_cli.md:453`).
- Produces: map rows that name no dropped `IL` id.

- [ ] **Step 1: Edit row 763 (`repo-dir-not-a-folder`)**

Replace

```
| row `repo-dir-not-a-folder` (the reader never asked); row `repo-dir-not-a-folder` |
```

with

```
| row `repo-dir-not-a-folder` (refused before a store that would refuse every read is read); row `repo-dir-not-a-folder` |
```

- [ ] **Step 2: Edit row 793 (`test_logs_follow_mid_stream_error_goes_to_stderr`)**

Replace the whole line

```
| `test_logs_follow_mid_stream_error_goes_to_stderr:7845` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `broken`; row `read-raises` |
```

with

```
| `test_logs_follow_mid_stream_error_goes_to_stderr:7845` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `broken`; rows `run-gone`, `repo-dir-gone` (a mid-stream error ends the stream as `LogsBroken`); a read error has no real path: `LocalAttemptFiles.read_bytes` raises nothing |
```

- [ ] **Step 3: Edit row 797 (`status-before-read`)**

Replace

```
| `logs` half: row `status-before-read`; no `watch` half: the test drives `logs` only |
```

with

```
| `logs` half: row `status-before-read` (bytes written in the interval the attempt went terminal are drained before `end`; the lookup-before-read order inside one round has no edge over real code); no `watch` half: the test drives `logs` only |
```

- [ ] **Step 4: Edit row 808 (`ctrl-c-during-drain`)**

Replace the whole line

```
| `test_logs_follow_ctrl_c_during_drain_exits_zero:8298` | reshaped | `CL::test_logs_streams`, `IL::test_logs_follows` | row `ctrl-c`; row `ctrl-c-during-drain` |
```

with

```
| `test_logs_follow_ctrl_c_during_drain_exits_zero:8298` | reshaped | `CL::test_logs_streams` | row `ctrl-c`; a drain runs no edge, so no interrupt is injected there over real code |
```

- [ ] **Step 5: Check no row names a dropped id**

```bash
grep -rn "read-raises\|ctrl-c-during-drain\|store-busy\|the reader never asked" docs/project/engine-test-map/ | grep "IL::"
grep -rn "FakeLogsReader\|FakeAttemptFiles" docs/project/engine-test-map/
uv run pytest -q tests/architecture
```

Expected: the two `grep`s print nothing (other `store-busy` rows name `CN`/`D` tests, not `IL`); `147 passed` (the map-row and Findings meta-tests included). Finding 19 (`test_cli.md:54`) names rows `unknown-run`, `unknown-card`, both kept, so it is unchanged; `test_cli_read_only.md:42` names `IL::test_logs` row `unknown-run`, kept.

Do not commit.

---

### Task 5: flips, ids, durations, gates and the one commit

**Files:**
- No new edits (flips are temporary and put back).

**Interfaces:**
- Consumes: everything from Tasks 1-4.
- Produces: the card's commit.

- [ ] **Step 1: See each test fail for the right reason (recipe step 4)**

First keep a copy: `cp tests/modules/runstore/application/test_logs.py /tmp/rc27-good.py`. For each line below, make the temporary edit in `test_logs.py`, run that one test with `-vv`, read that the failure shows the real outcome, then put the file back with `cp /tmp/rc27-good.py tests/modules/runstore/application/test_logs.py`. A flip that passes means the row does not reach its path: fix its `given`.

| Flip (temporary edit) | Run (`uv run pytest -q -vv "tests/modules/runstore/application/test_logs.py::<id>"`) | The failure must show |
|---|---|---|
| row `latest`: `stdout="o2")), id="latest"` → `stdout="oX")), id="latest"` | `test_logs[latest]` | `LogsShown` with `'text': 'o2'` |
| row `since-offset-without-follow-0`: `_show(since_offset=0, repo_dir=NOWHERE)` → `_show(since_offset=None, repo_dir=REPO)` | `test_logs[since-offset-without-follow-0]` | `kind='StoreSchemaError'` |
| row `since-offset-without-follow-negative`: `_show(since_offset=-5, repo_dir=NOWHERE)` → `_show(since_offset=None, repo_dir=REPO)` | `test_logs[since-offset-without-follow-negative]` | `kind='StoreSchemaError'` |
| row `follow-since-offset-negative`: `_follow(since_offset=-1, repo_dir=NOWHERE)` → `_follow(since_offset=0, repo_dir=REPO)` | `test_logs[follow-since-offset-negative]` | `kind='StoreSchemaError'` |
| row `repo-dir-not-a-folder`: `_show(repo_dir=Path("gone"))` → `_show(repo_dir=REPO)` | `test_logs[repo-dir-not-a-folder]` | `kind='StoreSchemaError'` |
| row `validation`: `LogsRefused("ValidationError", BOGUS_REFUSAL)` → `LogsRefused("ValueError", BOGUS_REFUSAL)` | `test_logs[validation]` | `kind='ValidationError'` |
| `test_an_error_the_controller_does_not_handle_propagates`: `match="not a database"` → `match="boom"` | `test_an_error_the_controller_does_not_handle_propagates` | `Actual message: 'file is not a database'` |
| row `hello-and-backlog`: waits `1` → `2` | `test_logs_follows[hello-and-backlog]` | `At index 1 diff: 1 != 2` |
| row `ends-on-ok`: drop `, _end("ok")` from its `then` | `test_logs_follows[ends-on-ok]` | the lines end with `{'event': 'end', 'status': 'ok'}` |
| row `run-gone`: `LogsBroken("UnknownRunError", f"run` → `LogsBroken("UnknownCardError", f"run` | `test_logs_follows[run-gone]` | `LogsBroken(kind='UnknownRunError', message="run 'run-a' is not in the projection for <REPO> any more")` |
| row `ctrl-c-in-a-wait`: drop `, "KeyboardInterrupt"` from its `then` | `test_logs_follows[ctrl-c-in-a-wait]` | the lines end with `'KeyboardInterrupt'` |

Spec section 6 reads `StoreSchemaError` on the four given-flips: with a valid `since_offset` alone the since-offset rows answer `RepoDirError` (the folder is located before the store is read), so both the offset and `repo_dir=REPO` change together.

Then `cp /tmp/rc27-good.py tests/modules/runstore/application/test_logs.py` once more; `git diff --stat` must show only `test_logs.py`, `test_wired.py`, `wired.py` and `test_cli.md`.

- [ ] **Step 2: Durations and ids (recipe step 8)**

```bash
uv run pytest -q --durations=10 tests/modules/runstore/application/test_logs.py tests/modules/runstore/application/test_wired.py
uv run pytest --collect-only -q tests/modules/runstore/application/test_logs.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

Expected:
- `70 passed`; every duration under 1 s, or named in the report (Review Focus item 5: the `ends-on-*` rows reached 0.82 s on a loaded machine).
- The `diff` shows the summary line (`63 tests` → `60 tests`) and exactly these three gone lines:

```
< tests/modules/runstore/application/test_logs.py::test_logs[store-busy]
< tests/modules/runstore/application/test_logs.py::test_logs_follows[read-raises]
< tests/modules/runstore/application/test_logs.py::test_logs_follows[ctrl-c-during-drain]
```

Then check the old fakes still have users, so nothing is deleted (spec 3.9):

```bash
grep -rlw "FakeLogsReader" tests
grep -rlw "FakeAttemptFiles" tests
grep -rlw "FakeRepoFolders" tests
```

Expected: `helpers.py`, `test_recording_reads.py` (and others for `FakeRepoFolders`) and the fakes' own files still name them; `test_logs.py` does not appear.

- [ ] **Step 3: The three gates**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 4: Commit (recipe step 9)**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runstore): logs run the real code" \
  -m "test_logs runs the real RunstoreController.logs over LogsService, DbLogsReader, LocalAttemptFiles and LocalRepoFolders, with real SQLite and files in the sandbox; FakePolls (an edge) still scripts the waits, and a wait's action now writes a real file, records into the real store through another wired program, deletes a store row (drop_rows, new in wired.py with two tests in test_wired.py) or removes a folder." \
  -m "Where the code and the plan disagree, the code wins:
- Three cases have no way through real code; dropped (below). store-busy: a busy read raises only after BUSY_TIMEOUT_SECONDS = 30. read-raises: LocalAttemptFiles.read_bytes returns b'' on every OSError and raises nothing; the broken-stream shape stays proved by the -gone rows. ctrl-c-during-drain: a terminal attempt drains with no wait, so no edge runs where an interrupt could come from; ctrl-c-in-a-wait stays.
- status-before-read is kept, weaker: its one poll action appends the bytes and records ok, so it proves bytes written in the interval the attempt went terminal are drained before end, with one wait. That the status is looked up before the read of its round has no seam over real code (map row test_cli.md:797 says so).
- The record refusal's kind is ValidationError: a runs row with status bogus (rewrite_run), the pydantic message.
- The schema refusal is the real one: newer_store(), NEWER_REFUSAL.
- The unhandled error is the real sqlite3.DatabaseError (file is not a database).
- Paths are the layout's: UNLIT/runs/run-a/card-1/<phase>.<n>; messages name REPO.
- card-gone, phase-gone, attempt-gone and run-gone delete one runs.db row with drop_rows: the journal only upserts them.
- The fakes' recorded reads go: the since-offset refusal rows and repo-dir-not-a-folder are given a store that refuses every read (and the since-offset rows a repo_dir that is no folder), so their refusal can only win if it comes first.
- Every test_logs row runs with the working folder at SANDBOX (monkeypatch): the scenario-coverage guard allows no if in a test body.
- No fake, port test or LEGACY_RUNSTORE entry goes: FakeLogsReader, FakeAttemptFiles and FakeRepoFolders are still named by helpers.py and test_recording_reads.py. Task 28 deletes them." \
  -m "Dropped: tests/modules/runstore/application/test_logs.py::test_logs[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_logs.py::test_logs_follows[read-raises]: fake-only
Dropped: tests/modules/runstore/application/test_logs.py::test_logs_follows[ctrl-c-during-drain]: fake-only"
```

The run's workflow adds the `Plan-Hash` trailer to card commits. If you commit by hand on this card branch, end the message with the `Plan-Hash` trailer that the plan commit carries: `git log -1 --format=%B -- docs/superpowers/plans/rc-27-tests-runstore-f34f10f5.md | grep Plan-Hash`.

---

## Self-review (run against the spec)

1. **Spec coverage.**
   - Section 1 (goal, 60 ids kept, `FakePolls` stays, no split): Tasks 2-3; Task 5 Step 2.
   - Section 2 (constraints): Global Constraints; Task 1 Step 1 and Task 2 Step 1 (`xarch where`); Task 3 Step 4 (no old rig, no `#`).
   - Section 3.1 (three ids dropped): Task 5 Steps 2 and 4. 3.2 (`status-before-read` weaker): row in Task 3, map row in Task 4, commit body. 3.3 (`ValidationError`, `BOGUS_REFUSAL` copied): `_bogus_refusal`, row `validation`, flip. 3.4 (`newer_store`): row `store-schema`. 3.5 (`sqlite3.DatabaseError`): the unhandled-error test and its flip. 3.6 (layout paths, `REPO` in texts): `ATT`, `UNKNOWN_RUN`, `run-gone`, `repo-dir-gone`. 3.7 (`drop_rows` for the four `-gone` rows): Task 1, Task 3 rows. 3.8 (refusal rows over a refusing store): Task 2 rows, Task 5 given-flips. 3.9 (nothing deleted): Task 5 Step 2's `grep`.
   - Section 4.1 (paths, seed, row keys, poll steps, `drop_rows` contract and its two tests): Tasks 1-3. The `chdir` key is replaced by an unconditional `monkeypatch.chdir(SANDBOX)` (Plan notes, first bullet). The spec's `_put` and `_append` create the attempt folder when missing, as `waits-for-missing-file` needs.
   - Section 4.2 (25 rows + unhandled test): Task 2. 4.3 (34 rows): Task 3.
   - Section 5 (map rows `:763`, `:793`, `:797`, `:808`; no dropped `IL` id named; Findings unchanged): Task 4.
   - Section 6 (tests, flips per variant and per refusal given, ids, durations): Task 5 Steps 1-2. Section 7 (re-record keeps order; orphans not read; `monkeypatch`): Plan notes; `phase-gone`/`card-gone` rows pass. Section 9 (task order, one commit, `Plan-Hash`): Tasks 1-5.
2. **Placeholder scan.** No "TBD", "TODO", "similar to", or code step without its code; every code step carries the full text.
3. **Type consistency.** `drop_rows(table, **where)` is defined in Task 1 and called with `partial(drop_rows, "<table>", ...)` in Task 3; `_wired(given, polls=None)` is defined in Task 2 and called with `polls` in Task 3; `_seed`, `ATT`, `OUT2`, `STEP_OUT2`, `Step`, `_idle` are defined in Task 2 before Task 3 uses them.
4. **Review Focus.** Items 1, 2, 3, 5 map to Task 5 Steps 1-2, the sandbox fixture and `monkeypatch`; item 4 (the seam) is not touched by this card. The refusal rows most likely to pass for the wrong reason each have a given-flip in Task 5 Step 1.
<!-- task-pipeline: validated -->
