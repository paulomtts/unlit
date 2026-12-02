# 03.2.5.3 runstore: the `runs` command — spec

Card `301fb10c`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.2 (`67137ec6`, the
`status` command: `RunstoreController`, `StatusService`, `DbStatusReader`, `RepoFolders`, `Processes`, `lease_fields`,
`engine_show`/`engine_fail`, the wiring), and on the readers of story S3 (`RunQueries`, `DbEvents`, `DbLeases`,
`DbProjects`, `RunsDatabase`), all done. Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`; `cli.py` is `src/agent_manager/cli.py`; `test_cli.py` is `tests/test_cli.py`;
`read_only.py` is `tests/test_cli_read_only.py`). Never edited, imported or installed.

Card 03.2.5.2 created both maps (`docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`) with a row for
every test; this card replaces the rows whose note names `card 03.2.5.3`.

## Intent

`unlit runs [--repo-dir PATH] [--all-projects] [--limit N] [--before X] [--pretty]` comes over from `am runs`
(`cli.py:2642-2665`), doing what it does, printing what it prints, exiting as it exits. With it come:

1. **`runs_for`** (`cli.py:2564-2640`): the checks of `--limit` and `--before` before anything is opened, then every read
   in one snapshot on one connection, each run with its lease, judged by one `now`.
2. **`_runs_before`** (`cli.py:2529-2561`): `--before` as a run id first, then as an ISO 8601 timestamp.
3. **`CliError`** (`am:src/agent_manager/runs.py:37-38`): the refusal type of the two argument checks, whose class name
   is the envelope's `type`.

It is the second use case of `runstore`: it adds a method to the existing controller, a service, a port, an adapter, a
logic file and a command, and wires them where `status` is wired.

## Inherited constraints

| Constraint | Source |
|---|---|
| `runs` is one of the eleven commands, at the top level, same name and options as in `am` | design §5 l. 97-98; card |
| `runstore` takes the read sides of `cli` (`runs` among them); its database is `runs.db`, beside `unlit.db` | design §6 l. 144; card |
| Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit`: `am`'s own name in text a person sees becomes `unlit` (`agent-manager runs` → `unlit runs`); no other word changes | design §5 l. 112-116; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen | design §3; card |
| A port lands in the card whose own application code first uses it: `RunsReader` is used by `RunsService` in this card | card |
| `pydantic` only where the profile allows it (`domain/`); `pygents`, `grafo` unused | design §6 l. 152-154; card; `xarch where` |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened | card |
| Tests reshaped into this repository's tiers; no private names; nothing skipped or xfailed; no wall-clock assertion (the clock is injected) | design §7 l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen; the outside proof (a recording loaded, `runs` compared) is story S6's | design §7 l. 172, 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end | card |

## Placement (each checked with `uv run xarch where`; run it again before creating a file)

| What | Goes to | Its test (tier) |
|---|---|---|
| `ListRuns`, `RunsShown`, `RunsRefused`, `RunsResult` | `unlit/modules/runstore/contract/commands.py`, `results.py`, exported from `contract/__init__.py` | through `I` |
| `RunstoreController.runs` | `unlit/modules/runstore/application/controller.py` (modified) | `I` (integration) |
| `RunsService.runs` | `unlit/modules/runstore/application/services/runs_service.py` | `I` |
| `runs_payload` | `unlit/modules/runstore/application/logic/runs.py` | `L` (unit) |
| `RunsReader` port | `unlit/modules/runstore/application/ports/runs_reader.py` | through `I` |
| `RunsRead`, `RunsEntry` (values) | `unlit/modules/runstore/domain/runs_read.py` | through `L`, `R` |
| `CliError`; `UnknownRunError`'s cursor form | `unlit/modules/runstore/domain/errors.py` (modified) | `ER` = `tests/modules/runstore/domain/test_errors.py` (unit) |
| `DbRunsReader` | `unlit/modules/runstore/adapters/db_runs_reader.py` | `R` = `tests/modules/runstore/adapters/test_db_runs_reader.py` (unit) |
| `connection=` on `RunQueries.run_cursor` | `unlit/modules/runstore/adapters/run_queries.py` (modified) | `Q` = `tests/modules/runstore/adapters/test_run_queries.py` (unit) |
| the `runs` command and `register(cli)` | `unlit/cli/commands/runs.py` | `C` = `tests/cli/commands/test_runs.py` (rendering) |
| `_runstore(...)` builds `DbRunsReader` + `RunsService`; `_cli()` registers `runs` | `unlit/bootstrap/app.py` (modified) | `X` = `tests/acceptance/test_runs.py` |
| fakes | `tests/fakes/fake_runs_reader.py` (new); `tests/fakes/fake_clock.py` gains a read counter (additive) | — |
| test helpers | `tests/modules/runstore/application/helpers.py`: `controller(...)` builds both services; `tests/cli/conftest.py`: `runs_commands.register(cli)` | — |

Why the cursor is resolved in the adapter: `am` resolves `--before` inside the snapshot (`test_cli.py:5383`), and a
value is a run id first and a timestamp only when no run has that id, so the lookup and the parse must share the
snapshot's connection. That is `DbStatusReader`'s precedent for the project check (card 03.2.5.2 B3 step 3).

## Behaviour

### B1. `RunQueries.run_cursor(run_id, *, connection=None)`

`run_cursor` gains the keyword-only `connection: sqlite3.Connection | None = None`, shaped as `load_run`'s (through
the existing `_reading` helper). With it given the query runs on it: the client's connection is not opened, and the
given one is neither committed, rolled back nor closed. Without it, it behaves exactly as today and every existing test
passes unchanged. Nothing else in `run_queries.py` changes.

### B2. The errors (`domain/errors.py`)

| Raised as | `type` | Message (`am` text, `agent-manager` → `unlit`) |
|---|---|---|
| `CliError(f"--limit must be at least 1, got {limit}")` | `CliError` | as given |
| `CliError("--before requires --limit")` | `CliError` | as given |
| `UnknownRunError(before, root)` (existing form) | `UnknownRunError` | ``run {before!r} is not in the projection for {root} (`unlit runs` lists the ones that are)`` |
| `UnknownRunError(before, None, cursor=True)` (new keyword) | `UnknownRunError` | ``--before {before!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)`` |

`CliError(RuntimeError)` is new: "a command's arguments were refused before anything was read". Its class name must be
exactly `CliError`, because the frozen envelope's `type` is the class name and `am` printed `"CliError"`
(`test_cli.py:5305`, `:5328`). `UnknownRunError` gains a keyword-only `cursor: bool = False`; with `True` the message is
the fourth row whatever `root` is, and `run_id` holds the value given. The three existing messages do not change.

### B3. The values (`domain/runs_read.py`)

```python
@dataclass(frozen=True)
class RunsEntry:
    summary: RunSummary
    lease: LeaseRow | None
    live: bool

@dataclass(frozen=True)
class RunsRead:
    as_of_seq: int
    store_id: str | None
    entries: tuple[RunsEntry, ...]
```

### B4. `RunsReader.read(project, limit, before, is_live) -> RunsRead` (`DbRunsReader`)

```python
class RunsReader(Protocol):
    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead: ...
```

`project` is an already resolved folder, or `None` for every project. `DbRunsReader(database: RunsDatabase, queries:
RunQueries, events: DbEvents, leases: DbLeases, projects: DbProjects)` opens one connection with
`database.open_db_for_reading()` and, inside one `read_snapshot` on it, in this order (`cli.py:2610-2638`):

1. `as_of_seq = events.head(connection=c)`; `store_id = database.store_id(c)` (on the instance).
2. `scope = ALL_PROJECTS` when `project` is `None`, else `projects.lookup(project, connection=c)` (an `int`, or `None`
   for a folder with no `projects` row: such a folder lists no run).
3. `start`: `None` when `before` is `None`. Else `found = queries.run_cursor(before, connection=c)`; found as `(cursor,
   project_id)`: `cursor` when `scope` is `ALL_PROJECTS` or `project_id == scope`, else `UnknownRunError(before,
   project)` (a run of another project, or any run when the folder has no `projects` row). Not found:
   `datetime.fromisoformat(before)` (a date alone is midnight; `list_runs` reads a naive value as UTC); a `ValueError`
   from it is `UnknownRunError(before, None, cursor=True)`. The empty string is not found and not a timestamp.
4. `summaries = queries.list_runs(project_id=scope, limit=limit, before=start, connection=c)`: newest first, ties by id
   descending, `progress` and `project` filled, `lease` `None`.
5. For each summary in that order: `lease = leases.read_lease(summary.id, connection=c)`; `live = lease is not None and
   is_live(lease)` (`is_live` called once per lease row, never without one); `RunsEntry(summary, lease, live)`.
6. Returns `RunsRead(as_of_seq, store_id, tuple(entries))`.

The connection is closed on every path: a return, a raise from any step (`UnknownRunError` included), a raise from
`open_db_for_reading` itself. Other errors propagate unchanged: `StoreSchemaError`, `StoreBusyError`, a record's
`ValidationError`, `sqlite3` errors. Nothing is written: no row, no `meta` row (no `store_id` is minted), no file, no
folder. With no `runs.db` the in-memory database answers (`head` 0, `store_id` `None`, no run) and nothing is created
on disk. `as_of_seq` is the machine-wide head, so it can be above 0 on an empty listing.

### B5. The logic (`application/logic/runs.py`)

`runs_payload(read: RunsRead) -> dict[str, object]` = `{"runs": [...], "as_of_seq": read.as_of_seq, "store_id":
read.store_id}`, each entry, in `read.entries` order, `summary.model_copy(update={"lease": shown}).model_dump()` where
`shown` is `None` without a lease row, else `RunLease(**lease_fields(lease, live))` (`lease_fields` from
`application/logic/status.py`, so `runs`' lease is `status`' `control.lease` minus `acquired_at`). An entry has exactly
the 13 keys `id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, milestone_id, card_id, story_id,
lease, progress, project` (`test_cli.py:5004-5018`); a lease exactly `live, pid, host, heartbeat_at, accepting`.
Values keep their `Path` and `datetime` objects; the renderer stringifies them.

### B6. The service and the controller

`RunsService(reader: RunsReader, folders: RepoFolders, clock: Clock, processes: Processes)`;
`runs(repo_dir: Path, all_projects: bool, limit: int | None, before: str | None) -> dict[str, object]`
(`cli.py:2600-2609`):

1. `limit is not None and limit < 1` → `CliError("--limit must be at least 1, got {limit}")`; then `before is not None
   and limit is None` → `CliError("--before requires --limit")`. Both before any port is called.
2. `all_projects`: `project = None`, and `folders` is never asked (a missing `--repo-dir` is no `RepoDirError`).
   Otherwise `resolved, is_folder = folders.locate(repo_dir)`; not a folder → `RepoDirError(repo_dir, resolved)`, before
   anything is read; `project = resolved`.
3. `now = clock.now()` exactly once per call, `here = processes.host()`; `is_live(lease) = lease.is_live(now=now,
   here=here, pid_alive=lease.host == here and processes.alive(lease.pid))`, as `StatusService` judges it. The two
   services may share this rule through one helper in `application/services/`, provided `StatusService`'s behaviour and
   tests are unchanged.
4. Returns `runs_payload(reader.read(project, limit, before, is_live))`. An empty listing is an empty list, not a
   refusal.

`RunstoreController(status: StatusService, runs: RunsService)`; `runs(cmd: ListRuns) -> RunsResult`: the payload as
`RunsShown(data)`; `CliError`, `UnknownRunError`, `RepoDirError`, `StoreSchemaError`, `StoreBusyError`,
`CorruptJournalError` and `ValueError` as `RunsRefused(kind=type(error).__name__, message=str(error))`. `CliError`
joins the controller's refused list; `status` never raises it, so `status` is unchanged. Anything else propagates.

Contract: `ListRuns(repo_dir: Path, all_projects: bool, limit: int | None, before: str | None)`; `RunsShown(data:
dict[str, object])`; `RunsRefused(kind: str, message: str)`; `RunsResult = RunsShown | RunsRefused`.

### B7. The command

`unlit/cli/commands/runs.py`: the command `runs`, registered at the top level by `register(cli)` (called in
`bootstrap/app.py`'s `_cli()` after `status`, and in `tests/cli/conftest.py`), with `am`'s options, help strings and
docstring (`cli.py:2643-2659`; none names `am`):

- `--repo-dir`: `Path`, default `Path(".")`, help `The repository whose projection is read.`
- `--all-projects`: `bool`, default `False`, help `List every project's runs; --repo-dir is ignored.`
- `--limit`: `int | None`, help `List at most this many runs (at least 1).`
- `--before`: `str | None`, help `Start the page after this run: pass the last run id of the previous page. An ISO 8601
  timestamp lists runs started strictly before it. Needs --limit.`
- `--pretty`: help `Indent the JSON envelope.`
- docstring: `List this project's run history, or every project's, newest first.`

Body: `match runstore_controller(ctx).runs(ListRuns(repo_dir, all_projects, limit, before))`; `RunsShown(data)` →
`engine_show(data, pretty=pretty)`; `RunsRefused(kind, message)` → `engine_fail(kind, message, pretty=pretty)` (exit 3).
The path is passed as typed. A non-integer `--limit` is typer's own usage error (exit 2), as in `am`.

### B8. The wiring

`bootstrap/app.py` `_runstore`: also builds `DbRunsReader(database=RunsDatabase(db_path, ids), queries=RunQueries(run_store),
events=DbEvents(run_store), leases=DbLeases(run_store), projects=DbProjects(run_store, files))` and `RunsService(reader=...,
folders=LocalRepoFolders(files), clock=clock, processes=LocalProcesses())`, and returns
`RunstoreController(status=..., runs=...)`. Readers and collaborators may be shared between the two services. Building
the app opens no file; `runs` never calls `run_store.connect()`.

### B9. What the command shows, end to end

| Given | `unlit runs ...` | Output | Exit |
|---|---|---|---|
| runs of the project | `--repo-dir D` | `ok: true`, `runs` newest first (ties by id descending), `as_of_seq`, `store_id` | 0 |
| no run of the project, or a folder with no `projects` row, or no `runs.db` | `--repo-dir D` | `runs: []` | 0 |
| runs of several projects | `--all-projects [--repo-dir anything]` | every project's runs in one order; `--repo-dir` never resolved | 0 |
| | `--limit N` | the first `N` | 0 |
| | `--limit N --before RUN_ID` | the runs strictly after `RUN_ID` in listing order | 0 |
| | `--limit N --before TIMESTAMP` | the runs started strictly before it (`Z`, offset, naive = UTC, date = midnight UTC) | 0 |
| | `--limit 0` or `-1` | `CliError` `--limit must be at least 1, got N`; nothing opened | 3 |
| | `--before X` without `--limit` | `CliError` `--before requires --limit`; nothing opened | 3 |
| | `--before` neither run id nor timestamp (`""` included) | `UnknownRunError`, cursor text | 3 |
| a run of another project, scoped | `--repo-dir D --limit N --before RUN_ID` | `UnknownRunError`, scoped text naming the resolved `D` | 3 |
| the same | `... --all-projects` | the page after it | 0 |
| `D` missing or a file, not `--all-projects` | `--repo-dir D` | `RepoDirError` | 3 |
| `runs.db` of a newer schema | any | `StoreSchemaError` naming `runs.db`; file unchanged | 3 |
| any of the above | `--pretty` | the same envelope, indented by 2, keys sorted | same |

In every row nothing is written; with no `runs.db`, none is created. Each entry's `lease` is `null` with no lease row,
else the five fields with `live` judged against one `now` for the whole listing; a dead lease keeps its fields. The
listing, the cursor and every lease reflect every event up to `as_of_seq` and none after.

## Tests

`L` = `tests/modules/runstore/application/logic/test_runs.py`; `R` = `tests/modules/runstore/adapters/test_db_runs_reader.py`;
`I` = `tests/modules/runstore/application/test_runs.py` (with `helpers.py`); `C` = `tests/cli/commands/test_runs.py`;
`X` = `tests/acceptance/test_runs.py`; `Q` = `test_run_queries.py`; `ER` = `tests/modules/runstore/domain/test_errors.py`.
Rules for all: no private name, no monkeypatching of a product module (`am`'s monkeypatched spies become collaborator
subclasses handed to `DbRunsReader`, as `test_db_status_reader.py` does); no wall-clock assertion; nothing skipped;
rows of one shape are one parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `L` | unit | a pure function; `RunSummary` and `LeaseRow` values built by hand; no I/O |
| `ER`, `Q`, `R` | unit | `xarch where` gives `domain/` and `adapters/` tests this tier; `Q` and `R` touch only real SQLite under `tmp_path` |
| `I` | integration | one use case through the real controller, its ports faked; one `given`/`when`/`then` table, a row per path with an `id` |
| `C` | rendering | a fake controller injected; asserts the printed output and exit code only |
| `X` | acceptance | the app built by `bootstrap/`, one command, the parsed output and exit code; seeds only files in `tmp_path` |

### `Q`, `ER`

1. `Q::test_run_cursor_reads_through_a_given_connection`: rows planted in file `b`; the queries over a client of file
   `a`, given a connection to `b`, return `b`'s cursor and project id; the connection is still open and not in a
   transaction; folder `a` does not exist.
2. `ER::test_cli_error_and_the_cursor_message`: `type(CliError("x")).__name__ == "CliError"` and its text; the cursor
   form's exact text for `"no-such-thing"` and `""`, with and without a `root`.

### `L`: the payload (B5)

3. `test_an_entry_is_the_summary_with_its_lease`: rows `no-lease` (`lease` `None`; `test_cli.py:5608`), `live-lease`,
   `dead-lease-fields-still-filled` (`:5586`): the entry equals `summary.model_dump()` with `lease` replaced, and the
   lease equals `lease_fields(lease, live)` (`:5623` runs half).
4. `test_entries_have_exactly_their_keys` (`:5124`, `:5646`, `:5750`): 13 entry keys, 5 lease keys, `progress`' keys
   and counts as `int`; `story_id`, `milestone_id`, `card_id` carried (`:5031`, `:5043`, `:5067`).
5. `test_the_payload_keeps_entry_order_and_the_snapshot_values`: three keys, entries in the read's order, `as_of_seq`
   and `store_id` as given (`None` kept); `json.dumps(payload, default=str)` gives `str()` of the `Path` and `datetime`.

### `R`: one snapshot on one connection (B4)

Helpers as `test_db_status_reader.py`'s (record runs with `DbRunStore.open`, `_plant_lease`, `_tables`, `_files`,
collaborator subclasses that commit a write once after a chosen read). `ALIVE`, `DEAD`, and a predicate recording the
leases it was asked about.

6. `test_a_projects_runs_newest_first_with_progress_and_project` (`:4927`, `:4956`, `:5785`, `read_only.py:324` runs
   half including `a/../a` resolved by the caller): order, `project == RunProject(id, repo_dir)`, the fixture progress
   values (in flight, finished, bare).
7. `test_a_folder_lists_only_its_projects_runs`, rows `own`, `stranger-folder` (no `projects` row → `[]`),
   `all-projects` (both repos' runs in one order; `read_only.py:372`).
8. `test_paging`, rows `by-last-run-id-through-equal-start-times` (`:5276`), `limit-beyond-the-listing` (`:5291`),
   `timestamp-z` / `offset` / `naive` / `date` (`:5370`), `another-projects-run-all-projects` (`read_only.py:401`
   second half).
9. `test_a_before_that_is_no_run_of_the_scope_is_unknown`, rows `another-projects-run` (`read_only.py:401`, scoped
   text naming the resolved folder), `folder-with-no-project` (`:5415`), `neither-id-nor-timestamp`, `empty-string`
   (`:5346`): the exact `UnknownRunError` text, and the connection closed.
10. `test_with_no_database_nothing_is_created`, rows `scoped`, `all-projects` (`read_only.py:83`, `:423`): `runs` `()`,
    `as_of_seq` 0, `store_id` `None`, `_files(tmp_path)` unchanged.
11. `test_a_database_without_a_store_id_reads_none_and_is_not_written` (`read_only.py:148` runs half): bytes unchanged.
12. `test_a_newer_schema_is_refused_and_left_alone` (`read_only.py:437`): `StoreSchemaError` naming the path; bytes
    unchanged.
13. `test_store_id` rows `is-the-meta-value` (`:5434`), `stable` (`:5452`), `differs-across-files` (`:5469`),
    `on-an-empty-listing` (`:5509`, `as_of_seq` > 0 when another project's events exist).
14. `test_nothing_committed_after_the_head_is_seen` (`:5184`): a `DbEvents` subclass whose `head` returns and then, once,
    commits a run status change; that read shows the state before and `as_of_seq` equal to the head before; the next
    read shows the change with a larger `as_of_seq`.
15. `test_every_lease_is_read_inside_the_snapshot` (`:5211`): a `RunQueries` subclass whose `list_runs` returns and
    then, once, commits a status change and a lease; that read's leases are all `None`; the next shows the lease.
16. `test_the_before_cursor_is_read_inside_the_snapshot` (`:5383`): the `head` subclass moves the cursor run's
    `started_at` earlier; that read lists the older run; the next lists none.
17. `test_store_id_is_read_inside_the_transaction_of_the_one_connection` (`:5482`): a `RunsDatabase` subclass noting what
    `open_db_for_reading` returned and `(connection, in_transaction)` at `store_id`.
18. `test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease` (`:5669`, `:5548`, `:5586`): a run without a
    lease row gets `None` and the predicate is never asked about it; one with a row gets that row and the predicate's
    answer.
19. `test_the_connection_is_closed_on_every_path`: rows `listed`, `empty`, `unknown-cursor`, `a-reader-raises`.
20. `test_a_writer_holding_a_write_transaction_does_not_hide_the_runs` (`read_only.py:227` runs half).
21. `test_reading_writes_nothing` (`:12064` runs half, `read_only.py:372` writes-nothing half): after reads with leases
    and a cursor, `_tables` and `_files` unchanged.

### `I`: the use case (B2, B6)

22. `test_runs`, one table. `given`: the fake reader's runs (each `(summary, project, lease)`), as_of_seq, store_id,
    the fake folders, host and live pids, the clock; `when`: `ListRuns(...)`; `then`: the `Result`. Rows (each `then` a
    full `RunsShown` payload or a `RunsRefused` with the exact text):
    `project-listing` (`:4927`), `empty-project` (`:4972`), `most-recent-agrees-with-status` (`:4982` runs half: the
    first entry is the run `status` would default to, both through the same controller),
    `all-projects-asks-no-folder` (fake folders answer every path "not a folder"; `read_only.py:389`),
    `live-lease-fresh-here`, `live-lease-boundary-30s`, `live-lease-other-host-unprobed`, `live-lease-not-accepting`
    (`:5548`), `dead-lease-stale`, `dead-lease-dead-pid-here` (`:5586`), `one-now-for-the-listing` (`:5669`: the
    `FakeClock` read once; two leases judged against it), `limit-zero`, `limit-negative` (`:5328`),
    `before-without-limit` (`:5305`), both refused with the fake reader never called, `repo-dir-missing` (`:5826` runs
    half), `repo-dir-is-a-file` (`:5839` runs half), `unknown-cursor`, `store-schema`, `store-busy`, `validation`
    (the fake reader raises; `kind` the class name).
23. `FakeRunsReader(runs, *, as_of_seq=0, store_id=None, raises=None)`: applies B4 steps 2-6 over its runs (scope by
    project; `before` as a run id of the scope, else `datetime.fromisoformat`, else the cursor `UnknownRunError`; the
    predicate asked once per lease); records each call so a row can say it was never called. `FakeClock` gains
    `reads: int`, counting `now()` calls; its existing behaviour is unchanged.

### `C`: rendering (B7)

24. `C::test_runs_renders_the_controllers_answer`, rows `shown`, `shown-pretty`, `refused`, `refused-pretty` (exit 3),
    and `options-reach-the-controller`: the fake controller's answer echoes the `ListRuns` it got, proving
    `--repo-dir` (unresolved, default `.`), `--all-projects`, `--limit`, `--before` reach it as typed.

### `X`: through the wiring (B8, B9)

25. `test_runs`, a table over an empty data folder (`settings.data_dir` compared before and after; neither `runs.db` nor
    `unlit.db` created): `empty-project` (`{"runs": [], "as_of_seq": 0, "store_id": null}`; `read_only.py:83`),
    `all-projects-no-database` (`read_only.py:423`), `all-projects-missing-repo-dir` (`read_only.py:389`),
    `limit-zero`, `before-without-limit`, `before-not-a-cursor`, `repo-dir-missing`, `repo-dir-is-a-file`, `pretty`
    (indented, same JSON), `newer-runs-db` (`StoreSchemaError` naming `<data>/runs.db`, bytes unchanged;
    `read_only.py:437`). Every error output is `{"ok", "error"}` only.
26. `test_runs_help_is_am_s_with_unlit`: `unlit runs --help` shows the docstring and the five option helps (`Needs
    --limit.` among them); `unlit --help` lists `runs`; neither shows `am ` or `agent-manager`.

## The test maps

### `test_cli.md`

Replace the 35 rows noted `runs: card 03.2.5.3` (`:4927` to `:5785`, map lines 218-250 except the two status rows at 225-226, plus `:5826`, `:5839`, `:12064`, `:15597`) with the tests above,
`reshaped` or `moved`. The shared rows: `:4982` and `:5623` become `reshaped`, naming the status test already there
and this card's (`I` 22 `most-recent-agrees-with-status`; `L` 3); `:5826`, `:5839` name `I::test_status`,
`X::test_status` and this card's `I` 22 / `X` 25 rows and become `reshaped`; `:12064` keeps `left` naming both
`R::test_reading_writes_nothing` tests, note "`logs`: card 03.2.5.5; the dry run: milestone 5"; `:15597` stays `left`,
its note dropping `runs: card 03.2.5.3` and saying "the listing it reads is `R` 6's; the detached run: milestone 5;
`events`: card 03.2.5.4".

`## Where each name went` gains: `runs_for` → `RunsService.runs` + `DbRunsReader.read` + `runs_payload`;
`_runs_before` → `DbRunsReader` (step 3); `runs` command → `unlit/cli/commands/runs.py`; `CliError` →
`runstore/domain/errors.py`. The abbreviation list gains this card's `L`, `R`, `I`, `C`, `X` names, disambiguated from
the status ones (for example `LR`, `RR`, `IR`, `CR`, `XR`).

### `test_cli_read_only.md`

Replace the 9 rows noted `card 03.2.5.3`: `:83`, `:372`, `:389`, `:401`, `:423`, `:437` mapped; `:148`, `:227`, `:324`
become `reshaped`, naming both halves' tests.

### `test_queries.md`

Under `## Added`: `Q::test_run_cursor_reads_through_a_given_connection`.

### Findings to write (numbered on in each file; `README.md` indexes them)

1. `--before`'s scoped refusal names `unlit runs` where `am` named `agent-manager runs` (design §5). None, by design.
2. `now` is taken once in the service, before the snapshot, where `am` took it inside it after the cursor; under an
   injected clock this is the same instant, and the listing is still judged by one `now` (`I` 22). None, by design.
3. `CliError` is defined in `runstore` and named as `am` named it, because the envelope's `type` is the class name.
4. No acceptance test lists a recorded run through the real wiring (no command writes `runs.db` until milestone 5);
   `X` 25 proves the wiring on empty and refusal paths, `R` and `I` the listing. Story S6's outside proof closes it
   (as Finding 7 of the status card).

### `README.md`

Update the milestone 2 table's Mapped / Left / Added counts of `test_cli.md`, `test_cli_read_only.md` and
`test_queries.md`, and the findings index.

## Out of scope

- `events`, `logs`, `watch`, `backup` and their rows (cards 03.2.5.4-03.2.5.7); the write commands, `orchestrate` and
  the detached run (milestone 5); the outside proof against recordings (story S6).
- `RunQueries.run_known`'s `connection=` (card 03.2.5.4), any change to `list_runs`' SQL or ordering, `RunSummary`'s
  fields, `status`' behaviour, `lease_fields`, `engine_show`/`engine_fail`.
- `migrate`, `export`, `MigrationRequiredError`, `store/legacy.py`.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`, the `am` checkout.

## Calls flagged for the maintainer

1. **`CliError` lives in `runstore/domain/errors.py`** with `am`'s class name, so the frozen envelope says `"type":
   "CliError"`. `RepoDirError` and `UnknownRunError` do not become its subclasses (no behaviour depends on it).
2. **`UnknownRunError` gains `cursor=True`** for the `--before` parse refusal, so its `type` stays `UnknownRunError`.
3. **The cursor is resolved in `DbRunsReader`**, a run id first then a timestamp, because both must run in the
   snapshot; the scope rule there mirrors `DbStatusReader`'s project check.
4. **`RunsShown.data` is a `dict[str, object]`**, as `StatusShown.data` is.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green.

1. B1, B2: `run_cursor(connection=)`, `CliError`, the cursor form; `Q` 1, `ER` 2.
2. B3, B5: the values and `runs_payload`; `L` 3-5. (`RunsRead` has no reader until task 3; if the dead-code guard
   refuses it here, land it in task 3.)
3. B4, B6: `RunsReader`, `DbRunsReader`, `RunsService`, the controller method, the contract, `FakeRunsReader`,
   `FakeClock.reads`, `helpers.py`; `R` 6-21, `I` 22-23.
4. B7, B8: the command, `conftest.py`, `bootstrap/`; `C` 24, `X` 25-26.
5. The maps and `README.md`.

If a guard refuses something (`dict[str, object]` in `contract/`, a `Callable` in a port, the name `CliError`), stop
and say so; do not move code to escape it.

### Review focus candidates

1. `--limit` and `--before` are checked before any port is called, and `--all-projects` never resolves `--repo-dir`
   (`I` 22; `X` 25).
2. Every read shares one snapshot: no state after `as_of_seq`, the cursor and every lease read inside it (`R` 14-17).
3. A `--before` run id outside the scope is refused with the scoped text; a folder with no `projects` row refuses
   every run id; `--all-projects` accepts any (`R` 8-9).
4. Nothing is written or created on any path, with or without `runs.db`, and `store_id` is never minted (`R` 10-11,
   21; `X` 25).
5. Each run's lease is its own, `null` without a row, live judged by one `now`, dead leases keep their fields (`R` 18;
   `I` 22; `L` 3).

---

# 03.2.5.3 runstore: the `runs` command — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am runs [--repo-dir PATH] [--all-projects] [--limit N] [--before X] [--pretty]` over as `unlit runs`.
It prints what `am` prints and exits as `am` exits. It becomes `runstore`'s second use case, and this card updates the
`test_cli.md`, `test_cli_read_only.md` and `test_queries.md` maps to match.

**Architecture:** `RunQueries.run_cursor` gains a keyword-only `connection`, so `DbRunsReader` can do every step on one
connection inside one `read_snapshot`: the head, the store id, the project scope, the `--before` cursor (a run id first,
then an ISO 8601 timestamp), the listing and each run's lease. `RunsService` checks `--limit`/`--before` before it calls
any port. It then resolves `--repo-dir` through `RepoFolders` (unless `--all-projects`), builds the liveness predicate
from one `now`, asks the `RunsReader` port, and hands the read to the pure `runs_payload`.
`RunstoreController.runs` turns `CliError`, `UnknownRunError`, `RepoDirError`, `StoreSchemaError`, `StoreBusyError`,
`CorruptJournalError` and `ValueError` into `RunsRefused`. `cli/commands/runs.py` prints `am`'s envelope through
`engine_show`/`engine_fail`, and `bootstrap/app.py` wires it beside `status`.

**Tech Stack:** Python 3.13, SQLite (`sqlite3`), Typer, pydantic (`domain/` only), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-2-5-3-runstore-the-301fb10c.md` (prepended above). Section names such as "B4" and
test numbers such as "`R` 14" below are the spec's.

## Global Constraints

- `runs` is a top-level command with `am`'s name, options, help strings and docstring; none of them names `am`.
- `runstore` takes the read side of `cli` for `runs`; its database is `runs.db` (`StoreLayout(settings.data_dir).db_path`), beside `unlit.db`.
- Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller.
- A move may change layout, never behaviour.
- The engine speaks as `unlit`: `agent-manager runs` → `unlit runs`; no other word changes.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen; the `type` is the error's class name, so `CliError` must be named exactly `CliError`.
- A port lands in the card whose own application code first uses it: `RunsReader` is used by `RunsService` in this card.
- `pydantic` only where the profile allows it (`domain/`); `pygents`, `grafo` unused.
- No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened; `tests/architecture/test_rules.py` untouched.
- Tests reshaped into this repository's tiers; no private product names; no monkeypatching of a product module (`am`'s spies become collaborator subclasses handed to `DbRunsReader`); nothing skipped or xfailed; no wall-clock assertion (the clock is injected).
- Rows of one shape are one parametrized test with `pytest.param(..., id=...)`; parametrize names are one comma-separated string, values a list (ruff `PT`); line length 140; no lambda assigned to a name (ruff `E731`).
- `tests/scenario/` is frozen; the outside proof (a recording loaded, `runs` compared) is story S6's.
- Out of scope: `events`, `logs`, `watch`, `backup`; the write commands; `RunQueries.run_known`'s `connection=`; `list_runs`' SQL or ordering; `RunSummary`'s fields; `status`' behaviour; `lease_fields`; `engine_show`/`engine_fail`; `migrate`, `export`; the profile, `pyproject.toml`, the `am` checkout.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file. If a guard refuses something (`dict[str, object]` in `contract/`, a `Callable` in a port, the name `CliError`), stop and report it; never move code to escape a guard.
- Never run `pkill`/`killall`; bound a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **`--limit 0`, `--limit -1`, `--before` without `--limit`, and `--all-projects` with a `--repo-dir` that does not
   exist.** The two argument checks refuse before any port is called, and `--all-projects` never resolves the folder.
   Pinned by `IR::test_runs` rows `limit-zero`, `limit-negative`, `before-without-limit`, which use folders that answer
   "not a folder" and a reader that raises if asked, and row `all-projects-asks-no-folder` (Task 4). Also pinned by
   `XR::test_runs` rows `limit-zero`, `before-without-limit`, `all-projects-missing-repo-dir` (Task 5).
2. **A writer committing while `runs` reads.** Nothing after `as_of_seq` shows. The `--before` cursor and every lease
   are read inside the snapshot. Pinned by `RR` 14-17, which hold an idle connection open so the reader reads live
   (Task 3).
3. **`--before` naming another project's run, a run while the folder has no `projects` row, or `""`.** Each is refused
   with the exact `UnknownRunError` text, while `--all-projects` pages after any run. Pinned by `RR::test_paging` row
   `another-projects-run-all-projects` and `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown` (Task 3).
4. **Nothing written or created on any path, with or without `runs.db`.** No `store_id` is minted. Pinned by `RR` 10,
   11, 21 (Task 3) and by the `XR` table, which compares the data folder before and after on every row (Task 5).
5. **Each run's lease is its own.** A run with no lease row shows `null`. Liveness is judged by one `now`, read once,
   and a dead lease keeps its fields. Pinned by `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease`
   (Task 3), `LR::test_an_entry_is_the_summary_with_its_lease` (Task 2), the `IR::test_runs` lease rows and
   `IR::test_one_now_judges_the_whole_listing` (Task 4).

Also pinned, beyond the five: a `--limit` that is not an integer is typer's usage error (exit 2) and never reaches the
controller (`CR::test_a_limit_that_is_no_integer_is_a_usage_error`, Task 5).

## Deviations from the spec's wording, and why

- `I` 22's `most-recent-agrees-with-status` is a standalone test,
  `IR::test_the_first_run_listed_is_the_one_status_defaults_to`, not a row of `test_runs`. Its outcome is not one
  `Result`: it compares two answers from one controller. `test_runs` stays one Given/When/Then table of `Result`s
  (AGENTS.md).
- `I` 22's `one-now-for-the-listing` stays a row: two leases, one 30 s old and one 31 s old, judged against one `now`.
  The standalone `IR::test_one_now_judges_the_whole_listing` adds `FakeClock.reads == 1`, which a `Result` row cannot
  state.
- `StatusService` and `RunsService` share one generic base, `RepoReadService[Reader]`
  (`application/services/repo_read_service.py`): the constructor, `_root` and the liveness predicate. The spec allows
  a shared helper (B6 step 3). It is required, not optional: with the two classes written apart, `xarch check --strict`
  fails with `no-duplicates` on `StatusService.__init__`/`RunsService.__init__` and on `_root` (verified by building the
  plan). `StatusService`'s behaviour, constructor arguments and tests are unchanged.
- The `_runstore` wiring (B8) lands in Task 4, not Task 5. `RunstoreController`'s constructor gains `runs` in Task 4,
  and `bootstrap/app.py` must build it there, or Task 4's gates fail.

---

## File map

| File | Task | What |
|---|---|---|
| `unlit/modules/runstore/adapters/run_queries.py` | 1 | `run_cursor(run_id, *, connection=None)` |
| `unlit/modules/runstore/domain/errors.py` | 1 | `CliError`; `UnknownRunError(..., *, cursor=False)` |
| `tests/modules/runstore/adapters/test_run_queries.py` | 1 | `Q` 1 |
| `tests/modules/runstore/domain/test_errors.py` | 1 | `ER` 2 |
| `unlit/modules/runstore/domain/runs_read.py` (new) | 2 | `RunsEntry`, `RunsRead` |
| `unlit/modules/runstore/application/logic/runs.py` (new) | 2 | `runs_payload` |
| `tests/modules/runstore/application/logic/test_runs.py` (new) | 2 | `L` 3-5 (`LR`) |
| `unlit/modules/runstore/adapters/db_runs_reader.py` (new) | 3 | `DbRunsReader` |
| `tests/modules/runstore/adapters/test_db_runs_reader.py` (new) | 3 | `R` 6-21 (`RR`) |
| `unlit/modules/runstore/application/ports/runs_reader.py` (new) | 4 | `RunsReader` |
| `unlit/modules/runstore/application/services/repo_read_service.py` (new) | 4 | `RepoReadService[Reader]`: shared constructor, `_root`, `_liveness` |
| `unlit/modules/runstore/application/services/status_service.py` | 4 | `StatusService(RepoReadService[StatusReader])`, behaviour unchanged |
| `unlit/modules/runstore/application/services/runs_service.py` (new) | 4 | `RunsService` |
| `unlit/modules/runstore/application/controller.py` | 4 | `RunstoreController(status, runs)`, `.runs` |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` | 4 | `ListRuns`, `RunsShown`, `RunsRefused`, `RunsResult` |
| `tests/fakes/fake_runs_reader.py` (new), `tests/fakes/fake_clock.py` | 4 | `FakeRunsReader`, `ListedRun`; `FakeClock.reads` |
| `tests/modules/runstore/application/helpers.py` | 4 | `controller(...)` builds both services |
| `tests/modules/runstore/application/test_runs.py` (new) | 4 | `I` 22-23 (`IR`) |
| `unlit/bootstrap/app.py` | 4, 5 | `_runstore` builds `RunsService` (4); `_cli` registers `runs` (5) |
| `unlit/cli/commands/runs.py` (new) | 5 | the command, `register` |
| `tests/cli/conftest.py` | 5 | `runs_commands.register(cli)` |
| `tests/cli/commands/test_runs.py` (new) | 5 | `C` 24 (`CR`) |
| `tests/acceptance/test_runs.py` (new) | 5 | `X` 25-26 (`XR`) |
| `docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`, `test_queries.md`, `README.md` | 6 | the maps |

Abbreviations used from here on: `Q` is `tests/modules/runstore/adapters/test_run_queries.py`; `ER` is
`tests/modules/runstore/domain/test_errors.py`; `LR` is `tests/modules/runstore/application/logic/test_runs.py`; `RR` is
`tests/modules/runstore/adapters/test_db_runs_reader.py`; `IR` is `tests/modules/runstore/application/test_runs.py`;
`CR` is `tests/cli/commands/test_runs.py`; `XR` is `tests/acceptance/test_runs.py`. The `status` card's `L`, `R`, `I`,
`C`, `X` keep their meaning in the maps.

---

### Task 1: `run_cursor` takes a connection; `CliError` and the cursor refusal (B1, B2)

**Files:**
- Modify: `unlit/modules/runstore/adapters/run_queries.py:31-40` (class docstring), `:147-157` (`run_cursor`)
- Modify: `unlit/modules/runstore/domain/errors.py:126-146` (`UnknownRunError`), and append `CliError` after `RepoDirError`
- Test: `tests/modules/runstore/adapters/test_run_queries.py` (append one test)
- Test: `tests/modules/runstore/domain/test_errors.py` (append one test, extend the import)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `RunQueries.run_cursor(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> tuple[RunCursor, int] | None`
  - `class CliError(RuntimeError)` in `unlit.modules.runstore.domain.errors`
  - `UnknownRunError(run_id: str | None, root: Path | None, *, cursor: bool = False)`. With `cursor=True` the message is
    ``--before {run_id!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)``.

- [ ] **Step 1: Write the failing `Q` test**

Append to `tests/modules/runstore/adapters/test_run_queries.py` (every name used is already imported or defined in
that file: `closing`, `sqlite3`, `RunQueries`, `RunCursor`, `_client`, `_seed`, `_a_run_with_a_tree`, `T2`, `Q`).
`_a_run_with_a_tree` inserts `run-b` in project `Q` (= 2) with `started_at` `T2`:

```python
def test_run_cursor_reads_through_a_given_connection(tmp_path):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = RunQueries(_client(tmp_path / "a")).run_cursor("run-b", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == ((RunCursor(started_at=T2, id="run-b"), Q), (False, 1), False)
```

- [ ] **Step 2: Write the failing `ER` test**

In `tests/modules/runstore/domain/test_errors.py`, add `CliError,` to the `from unlit.modules.runstore.domain.errors
import (...)` list, keeping it sorted: it goes right after `ClaimHeldError` and before `CorruptJournalError` (`Cla` sorts
before `Cli`; the other order fails ruff `I001`). Then append:

```python
@pytest.mark.parametrize("before, root", [
    pytest.param("no-such-thing", None, id="a-word"),
    pytest.param("no-such-thing", Path("/w/repo"), id="a-word-with-a-root"),
    pytest.param("", None, id="empty"),
    pytest.param("", Path("/w/repo"), id="empty-with-a-root"),
])
def test_cli_error_and_the_cursor_message(before, root):
    refused = CliError("--before requires --limit")
    error = UnknownRunError(before, root, cursor=True)
    assert (type(refused).__name__, str(refused), isinstance(refused, RuntimeError)) == (
        "CliError", "--before requires --limit", True
    )
    assert (str(error), error.run_id, error.root) == (
        f"--before {before!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        before,
        root,
    )
```

- [ ] **Step 3: Run both to see them fail**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_run_queries.py::test_run_cursor_reads_through_a_given_connection tests/modules/runstore/domain/test_errors.py`
Expected: FAIL. Collecting `test_errors.py` fails with `ImportError: cannot import name 'CliError'`, and the `Q` test
fails with `TypeError: RunQueries.run_cursor() got an unexpected keyword argument 'connection'`.

- [ ] **Step 4: Implement `run_cursor(connection=)`**

In `unlit/modules/runstore/adapters/run_queries.py`, replace `run_cursor` (lines 147-157) with:

```python
    def run_cursor(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> tuple[RunCursor, int] | None:
        """`run_id` as a `list_runs` `before` cursor, with its `runs.project_id`, or `None` when the run has no `runs` row.

        The cursor holds the stored `started_at` text, so the keyset compares exactly the value the listing sorted. The
        project id lets a caller scoped to one repository refuse a run of another project. On `connection` when given.
        """
        with self._reading(connection) as reading:
            row = reading.execute("SELECT started_at, id, project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        return RunCursor(started_at=row["started_at"], id=row["id"]), row["project_id"]
```

In the class docstring (lines 37-39), change the sentence
`` `list_runs`,
    `latest_run_id`, `run_project_id` and `load_run` given `connection` run their queries on that connection instead``
to
`` `list_runs`,
    `latest_run_id`, `run_project_id`, `run_cursor` and `load_run` given `connection` run their queries on that connection
    instead`` and re-wrap the paragraph at 120 characters. Nothing else in the file changes.

- [ ] **Step 5: Implement `CliError` and the cursor form**

In `unlit/modules/runstore/domain/errors.py`, replace `UnknownRunError` (lines 126-146) with:

```python
class UnknownRunError(RuntimeError):
    """A run the projection does not hold was asked for.

    `run_id` `None` means the most recent run of `root`'s project was asked for and it has none. `root` is the resolved
    repository folder the lookup was scoped to, or `None` for a lookup by id across every project. With `cursor`,
    `run_id` is a `--before` value that is neither a run id nor an ISO 8601 timestamp, whatever `root` is. The message
    says which.
    """

    def __init__(self, run_id: str | None, root: Path | None, *, cursor: bool = False) -> None:
        if cursor:
            message = (
                f"--before {run_id!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous"
                " page)"
            )
        elif run_id is None:
            message = (
                f"no run has been recorded for {root}, so there is no most recent run to report on; pass a run id or start"
                " one with `run --card`"
            )
        elif root is None:
            message = f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"
        else:
            message = f"run {run_id!r} is not in the projection for {root} (`unlit runs` lists the ones that are)"
        super().__init__(message)
        self.run_id = run_id
        self.root = root
```

Append at the end of the file, after `RepoDirError`:

```python
class CliError(RuntimeError):
    """A command's arguments were refused before anything was read."""
```

- [ ] **Step 6: Run the two tests, then every gate**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_run_queries.py tests/modules/runstore/domain/test_errors.py`
Expected: PASS. The three existing `UnknownRunError` rows of `test_unknown_run_and_repo_dir_messages` must still pass unchanged.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `CliError` as unused (a `weak` strict finding), stop and report
it; do not move the class.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/run_queries.py unlit/modules/runstore/domain/errors.py \
  tests/modules/runstore/adapters/test_run_queries.py tests/modules/runstore/domain/test_errors.py
git commit -m "runstore: run_cursor reads through a given connection; CliError and the --before cursor refusal (301fb10c)"
```

---

### Task 2: The values and `runs_payload` (B3, B5)

**Files:**
- Create: `unlit/modules/runstore/domain/runs_read.py`
- Create: `unlit/modules/runstore/application/logic/runs.py`
- Test: `tests/modules/runstore/application/logic/test_runs.py` (the package `tests/modules/runstore/application/logic/__init__.py` already exists)

**Interfaces:**
- Consumes: `RunSummary`, `RunLease`, `RunProgress`, `ProgressCount`, `ProgressCurrent`, `RunProject` from
  `unlit.modules.runstore.domain.run_summary`; `LeaseRow` from `unlit.modules.runstore.domain.lease_row`;
  `lease_fields(lease: LeaseRow, live: bool) -> dict[str, object]` from `unlit.modules.runstore.application.logic.status`.
- Produces:
  - `RunsEntry(summary: RunSummary, lease: LeaseRow | None, live: bool)`, a frozen dataclass
  - `RunsRead(as_of_seq: int, store_id: str | None, entries: tuple[RunsEntry, ...])`, a frozen dataclass
  - `runs_payload(read: RunsRead) -> dict[str, object]`, which returns `{"runs": [...], "as_of_seq": ..., "store_id": ...}`

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runstore/domain/runs_read.py && uv run xarch where unlit/modules/runstore/application/logic/runs.py`
Expected: `domain/ in module 'runstore'` (libraries: pydantic) and `application/logic/ in module 'runstore'` (may import
its own `application/logic/` and `domain/`).

- [ ] **Step 2: Write the failing `LR` tests**

Create `tests/modules/runstore/application/logic/test_runs.py`:

```python
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.runs import runs_payload
from unlit.modules.runstore.application.logic.status import lease_fields
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
REPO = Path("/work/repo")

PROGRESS = RunProgress(
    stories=ProgressCount(done=1, total=2),
    subtasks=ProgressCount(done=0, total=3),
    current=ProgressCurrent(card="card-1", phase="implement", attempt=2),
)

LEASE = LeaseRow(
    run_id="run-a", token="t1", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

ENTRY_KEYS = [
    "id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at", "milestone_id", "card_id",
    "story_id", "lease", "progress", "project",
]


def _summary(**fields: object) -> RunSummary:
    return RunSummary(**{
        "id": "run-a", "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1", "progress": PROGRESS,
        "project": RunProject(id=1, repo_dir=REPO), **fields,
    })


def _read(*entries: RunsEntry, as_of_seq: int = 3, store_id: str | None = "s") -> RunsRead:
    return RunsRead(as_of_seq=as_of_seq, store_id=store_id, entries=entries)


@pytest.mark.parametrize("lease, live, shown", [
    pytest.param(None, False, None, id="no-lease"),
    pytest.param(LEASE, True, lease_fields(LEASE, True), id="live-lease"),
    pytest.param(LEASE, False, lease_fields(LEASE, False), id="dead-lease-fields-still-filled"),
])
def test_an_entry_is_the_summary_with_its_lease(lease, live, shown):
    summary = _summary()
    assert runs_payload(_read(RunsEntry(summary, lease, live)))["runs"] == [{**summary.model_dump(), "lease": shown}]


@pytest.mark.parametrize("summary, carried", [
    pytest.param(
        _summary(workflow="task", milestone_id=None, card_id="card-1"),
        {"milestone_id": None, "card_id": "card-1", "story_id": None},
        id="card-run",
    ),
    pytest.param(_summary(), {"milestone_id": "m-1", "card_id": None, "story_id": None}, id="milestone-run"),
    pytest.param(
        _summary(story_id="story-1"), {"milestone_id": "m-1", "card_id": None, "story_id": "story-1"}, id="story-run"
    ),
])
def test_entries_have_exactly_their_keys(summary, carried):
    entry = runs_payload(_read(RunsEntry(summary, LEASE, True)))["runs"][0]
    progress = entry["progress"]
    counts = [progress[level][count] for level in ("stories", "subtasks") for count in ("done", "total")]
    assert (list(entry), sorted(entry["lease"]), {key: entry[key] for key in carried}) == (
        ENTRY_KEYS, ["accepting", "heartbeat_at", "host", "live", "pid"], carried
    )
    assert (list(progress), list(progress["current"]), [type(count) for count in counts]) == (
        ["stories", "subtasks", "current"], ["card", "phase", "attempt"], [int, int, int, int]
    )


def test_the_payload_keeps_entry_order_and_the_snapshot_values():
    payload = runs_payload(_read(
        RunsEntry(_summary(id="run-b"), None, False), RunsEntry(_summary(id="run-a"), None, False), as_of_seq=9,
        store_id=None,
    ))
    printed = json.loads(json.dumps(payload, default=str))["runs"][0]
    assert (list(payload), [entry["id"] for entry in payload["runs"]], payload["as_of_seq"], payload["store_id"]) == (
        ["runs", "as_of_seq", "store_id"], ["run-b", "run-a"], 9, None
    )
    assert (printed["repo_dir"], printed["started_at"], printed["project"]["repo_dir"]) == (
        "/work/repo", "2026-10-07 12:00:00+00:00", "/work/repo"
    )
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/application/logic/test_runs.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.logic.runs'`.

- [ ] **Step 4: Write the values**

Create `unlit/modules/runstore/domain/runs_read.py`:

```python
from dataclasses import dataclass

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import RunSummary


@dataclass(frozen=True)
class RunsEntry:
    """One run of a `runs` listing: its summary as listed (`lease` unset), its lease row (`None` when it has none), and
    whether that lease is live (`False` without one)."""

    summary: RunSummary
    lease: LeaseRow | None
    live: bool


@dataclass(frozen=True)
class RunsRead:
    """One snapshot of the run database, as `runs` reads it: the events' head (`as_of_seq`), the database's id
    (`store_id`, `None` when it has none), and the listed runs in listing order (newest first)."""

    as_of_seq: int
    store_id: str | None
    entries: tuple[RunsEntry, ...]
```

- [ ] **Step 5: Write the logic**

Create `unlit/modules/runstore/application/logic/runs.py`:

```python
from unlit.modules.runstore.application.logic.status import lease_fields
from unlit.modules.runstore.domain.run_summary import RunLease
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


def runs_payload(read: RunsRead) -> dict[str, object]:
    """`runs`' payload: `runs`, one entry per run in the read's order, then `as_of_seq` and `store_id` as read.

    An entry is the run's summary dumped with `lease` set: `None` without a lease row, else `lease_fields` of it (so
    `status`' `control.lease` without `acquired_at`). Values keep their `Path` and `datetime` objects.
    """
    return {"runs": [_entry(entry) for entry in read.entries], "as_of_seq": read.as_of_seq, "store_id": read.store_id}


def _entry(entry: RunsEntry) -> dict[str, object]:
    shown = None if entry.lease is None else RunLease(**lease_fields(entry.lease, entry.live))
    return entry.summary.model_copy(update={"lease": shown}).model_dump()
```

- [ ] **Step 6: Run the tests, then every gate**

Run: `uv run pytest -q tests/modules/runstore/application/logic/test_runs.py`
Expected: PASS (7 tests).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `--strict` reports `runs_read.py` or `runs.py` as a file no product code reaches yet, move this
task's two files and tests into Task 3's commit and go on (the spec's hand-off allows it). Do not change any guard.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/domain/runs_read.py unlit/modules/runstore/application/logic/runs.py \
  tests/modules/runstore/application/logic/test_runs.py
git commit -m "runstore: RunsRead and RunsEntry; the runs payload as a pure rule (301fb10c)"
```

---

### Task 3: `DbRunsReader`: one snapshot on one connection (B4)

**Files:**
- Create: `unlit/modules/runstore/adapters/db_runs_reader.py`
- Test: `tests/modules/runstore/adapters/test_db_runs_reader.py`

**Interfaces:**
- Consumes: `RunQueries.run_cursor(run_id, *, connection=)` (Task 1); `UnknownRunError(..., cursor=True)` (Task 1);
  `RunsRead`, `RunsEntry` (Task 2); the existing `RunsDatabase.open_db_for_reading() -> sqlite3.Connection`,
  `RunsDatabase.store_id(connection) -> str | None`, `DbEvents.head(*, connection=) -> int`,
  `DbProjects.lookup(repo_dir, *, connection=) -> int | None`,
  `RunQueries.list_runs(*, project_id, limit, before, connection) -> list[RunSummary]`,
  `DbLeases.read_lease(run_id, *, connection=) -> LeaseRow | None`, `read_snapshot(connection)` from `unlit.infra.sql.transactions`,
  `ALL_PROJECTS`, `AllProjects`, `RunCursor` from `unlit.modules.runstore.domain.run_cursor`.
- Produces: `DbRunsReader(database: RunsDatabase, queries: RunQueries, events: DbEvents, leases: DbLeases, projects: DbProjects)`
  with `read(self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]) -> RunsRead`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_runs_reader.py`
Expected: `adapters/ in module 'runstore'`; tested by `unit tier: tests/modules/runstore/adapters/test_db_runs_reader.py`.

- [ ] **Step 2: Write the failing `RR` tests**

Create `tests/modules/runstore/adapters/test_db_runs_reader.py`. The helpers follow `test_db_status_reader.py`'s. The
runs are recorded through `DbRunStore`. Leases are planted with plain SQL. Collaborator subclasses commit a write once,
after a chosen read.

```python
import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager, nullcontext
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.runs_read import RunsRead

RUN_A, RUN_B, RUN_C, RUN_D = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03", "run-2026-10-07-04"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(hours=1)
LATER = NOW + timedelta(hours=1)
DAY_BEFORE = NOW - timedelta(days=1)

LEASE = LeaseRow(run_id=RUN_A, token="t1", pid=41, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


class _Calls:
    """A liveness predicate answering `answer`, keeping every lease row it was asked about."""

    def __init__(self, answer: bool) -> None:
        self.answer = answer
        self.asked: list[LeaseRow] = []

    def __call__(self, lease: LeaseRow) -> bool:
        self.asked.append(lease)
        return self.answer


def _alive(lease: LeaseRow) -> bool:
    return True


def _dead(lease: LeaseRow) -> bool:
    return False


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _reader(
    root: Path,
    *,
    database: RunsDatabase | None = None,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
) -> DbRunsReader:
    """A reader of `root`'s database whose client is never connected; `database`, `queries` and `events` replace the
    real collaborators."""
    client = _client(root)
    return DbRunsReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        leases=DbLeases(client),
        projects=DbProjects(client, LocalFiles()),
    )


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _run(repo: Path, run_id: str, *, status: str = "started", started_at: datetime = NOW) -> Run:
    return Run(
        id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status=status,
        started_at=started_at, config=RunConfig(),
    )


def _record_bare(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store: the run alone, no tree."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(_run(repo, run_id, started_at=started_at))
    finally:
        store.close()


def _record(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store, node by node: the run, story `story-1`, subtask `card-1`, phase
    `implement` (started) and its attempt 1."""
    repo.mkdir(parents=True, exist_ok=True)
    store = _open_store(root, repo, run_id)
    try:
        store.record_run(_run(repo, run_id, started_at=started_at))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
        store.record_phase("story-1", "card-1", PhaseRun(name="implement", kind="agent", status="started", started_at=started_at))
        store.record_attempt("story-1", "card-1", "implement", Attempt(n=1, dispatch=Dispatch(
            harness="claude", model="sonnet", role="coder", cwd=repo, prompt_path=repo / "prompt.txt",
            result_path=repo / "result.json",
        )))
    finally:
        store.close()


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _value(root: Path, sql: str, params: tuple[object, ...] = ()) -> object:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute(sql, params).fetchone()[0]


def _project_id(root: Path, repo: Path) -> int:
    return _value(root, "SELECT id FROM projects WHERE repo_dir = ?", (str(repo),))


def _head(root: Path) -> int:
    return _value(root, "SELECT MAX(seq) FROM events")


def _meta_store_id(root: Path) -> str:
    return _value(root, "SELECT value FROM meta WHERE key = 'store_id'")


def _finish(root: Path, run_id: str) -> None:
    """Mark every story, subtask and phase of `run_id` `done`, by hand."""
    for table in ("stories", "subtasks", "phases"):
        _execute(root, f"UPDATE {table} SET status = 'done' WHERE run_id = ?", (run_id,))


def _plant_lease(root: Path, run_id: str, repo: Path, *, heartbeat_at: datetime = NOW) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), heartbeat_at.isoformat()),
    )


def _advance(root: Path, repo: Path) -> None:
    """Through another store: `RUN_A` becomes `done` and gains phase `review`; then a lease row of `RUN_A` lands."""
    store = _open_store(root, repo, RUN_A)
    try:
        store.record_run(_run(repo, RUN_A, status="done"))
        store.record_phase("story-1", "card-1", PhaseRun(name="review", kind="agent", status="pending"))
    finally:
        store.close()
    _plant_lease(root, RUN_A, repo)


def _tables(root: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows in one stable order."""
    with closing(sqlite3.connect(_db(root))) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}


def _files(root: Path) -> list[Path]:
    """Every path under `root`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in root.rglob("*") if not path.name.endswith(("-wal", "-shm")))


@contextmanager
def _held_open(root: Path) -> Iterator[None]:
    """Keep one idle connection on the database, so its `-wal` and `-shm` files stay and a reader reads it live."""
    with closing(sqlite3.connect(_db(root))) as holder:
        holder.execute("SELECT COUNT(*) FROM meta").fetchone()
        yield


def _ids(read: RunsRead) -> list[str]:
    return [entry.summary.id for entry in read.entries]


class _AfterHead(DbEvents):
    """`DbEvents` whose first `head` reads the head, then runs `then` once, then returns what it read."""

    def __init__(self, store: SqliteClient, then: Callable[[], None]) -> None:
        super().__init__(store)
        self._then = then
        self._pending = True

    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        seen = super().head(connection=connection)
        if self._pending:
            self._pending = False
            self._then()
        return seen


class _AfterList(RunQueries):
    """`RunQueries` whose first `list_runs` lists, then runs `then` once, then returns what it listed."""

    def __init__(self, store: SqliteClient, then: Callable[[], None]) -> None:
        super().__init__(store)
        self._then = then
        self._pending = True

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
        listed = super().list_runs(project_id=project_id, limit=limit, before=before, connection=connection)
        if self._pending:
            self._pending = False
            self._then()
        return listed


class _ListRaises(RunQueries):
    """`RunQueries` whose `list_runs` raises."""

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
        raise RuntimeError("list_runs failed")


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned, and each `store_id` call's connection
    with whether a transaction was open on it."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []
        self.asked: list[tuple[sqlite3.Connection, bool]] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection

    def store_id(self, connection: sqlite3.Connection) -> str | None:
        self.asked.append((connection, connection.in_transaction))
        return RunsDatabase.store_id(connection)


def test_a_projects_runs_newest_first_with_progress_and_project(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record(tmp_path, RUN_B, repo, started_at=NOW)
    _record(tmp_path, RUN_C, repo, started_at=LATER)
    _finish(tmp_path, RUN_C)
    read = _reader(tmp_path).read(repo, None, None, _dead)
    project = RunProject(id=_project_id(tmp_path, repo), repo_dir=repo)
    assert [(entry.summary.id, entry.summary.repo_dir, entry.summary.project, entry.summary.progress) for entry in read.entries] == [
        (RUN_C, repo, project, RunProgress(stories=ProgressCount(done=1, total=1), subtasks=ProgressCount(done=1, total=1), current=None)),
        (
            RUN_B, repo, project,
            RunProgress(
                stories=ProgressCount(done=0, total=1), subtasks=ProgressCount(done=0, total=1),
                current=ProgressCurrent(card="card-1", phase="implement", attempt=1),
            ),
        ),
        (RUN_A, repo, project, RunProgress(stories=ProgressCount(done=0, total=0), subtasks=ProgressCount(done=0, total=0), current=None)),
    ]


@pytest.mark.parametrize("folder, expected", [
    pytest.param("repo", [RUN_A], id="own"),
    pytest.param("stranger", [], id="stranger-folder"),
    pytest.param(None, [RUN_D, RUN_A], id="all-projects"),
])
def test_a_folder_lists_only_its_projects_runs(tmp_path, folder, expected):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo", started_at=NOW)
    _record_bare(tmp_path, RUN_D, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    assert _ids(_reader(tmp_path).read(None if folder is None else tmp_path / folder, None, None, _dead)) == expected


def _paging_runs(root: Path) -> None:
    _record_bare(root, RUN_A, root / "repo", started_at=DAY_BEFORE)
    _record_bare(root, RUN_B, root / "repo", started_at=NOW)
    _record_bare(root, RUN_C, root / "repo", started_at=NOW)
    _record_bare(root, RUN_D, root / "other", started_at=LATER)


@pytest.mark.parametrize("folder, limit, before, expected", [
    pytest.param("repo", 1, RUN_C, [RUN_B], id="by-last-run-id-through-equal-start-times"),
    pytest.param("repo", 10, None, [RUN_C, RUN_B, RUN_A], id="limit-beyond-the-listing"),
    pytest.param("repo", 10, RUN_A, [], id="the-page-after-the-last-run-is-empty"),
    pytest.param("repo", 10, "2026-10-07T12:00:00Z", [RUN_A], id="timestamp-z"),
    pytest.param("repo", 10, "2026-10-07T14:00:00+02:00", [RUN_A], id="timestamp-offset"),
    pytest.param("repo", 10, "2026-10-07T12:00:01", [RUN_C, RUN_B, RUN_A], id="timestamp-naive"),
    pytest.param("repo", 10, "2026-10-07", [RUN_A], id="timestamp-date"),
    pytest.param(None, 10, RUN_D, [RUN_C, RUN_B, RUN_A], id="another-projects-run-all-projects"),
])
def test_paging(tmp_path, folder, limit, before, expected):
    _paging_runs(tmp_path)
    assert _ids(_reader(tmp_path).read(None if folder is None else tmp_path / folder, limit, before, _dead)) == expected


def _scoped_text(run_id: str, folder: Path) -> str:
    return f"run {run_id!r} is not in the projection for {folder} (`unlit runs` lists the ones that are)"


def _cursor_text(before: str) -> str:
    return f"--before {before!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)"


@pytest.mark.parametrize("folder, before, message", [
    pytest.param("repo", RUN_D, lambda root: _scoped_text(RUN_D, root / "repo"), id="another-projects-run"),
    pytest.param("stranger", RUN_A, lambda root: _scoped_text(RUN_A, root / "stranger"), id="folder-with-no-project"),
    pytest.param("repo", "yesterday", lambda root: _cursor_text("yesterday"), id="neither-id-nor-timestamp"),
    pytest.param("repo", "", lambda root: _cursor_text(""), id="empty-string"),
])
def test_a_before_that_is_no_run_of_the_scope_is_unknown(tmp_path, folder, before, message):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo")
    _record_bare(tmp_path, RUN_D, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    database = _Watched(_db(tmp_path))
    with pytest.raises(UnknownRunError) as caught:
        _reader(tmp_path, database=database).read(tmp_path / folder, 5, before, _dead)
    assert str(caught.value) == message(tmp_path)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


@pytest.mark.parametrize("scoped", [pytest.param(True, id="scoped"), pytest.param(False, id="all-projects")])
def test_with_no_database_nothing_is_created(tmp_path, scoped):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    read = _reader(tmp_path).read(repo if scoped else None, None, None, _alive)
    assert (read, _files(tmp_path)) == (RunsRead(as_of_seq=0, store_id=None, entries=()), before)


def test_a_database_without_a_store_id_reads_none_and_is_not_written(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    _execute(tmp_path, "DELETE FROM meta WHERE key = 'store_id'")
    before = _db(tmp_path).read_bytes()
    read = _reader(tmp_path).read(repo, None, None, _dead)
    assert (read.store_id, _ids(read), _db(tmp_path).read_bytes()) == (None, [RUN_A], before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).read(None, None, None, _dead)
    assert _db(tmp_path).read_bytes() == before


def _is_the_meta_value(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_A, root / "repo")
    return _reader(root).read(root / "repo", None, None, _dead).store_id, _meta_store_id(root)


def _stable(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_A, root / "repo")
    first, again = (_reader(root).read(None, None, None, _dead).store_id for _ in range(2))
    return (first is not None, first == again), (True, True)


def _differs_across_files(root: Path) -> tuple[object, object]:
    x, y = root / "x", root / "y"
    _record_bare(x, RUN_A, x / "repo")
    _record_bare(y, RUN_A, y / "repo")
    return _reader(x).read(None, None, None, _dead).store_id != _reader(y).read(None, None, None, _dead).store_id, True


def _on_an_empty_listing(root: Path) -> tuple[object, object]:
    _record_bare(root, RUN_D, root / "other")
    (root / "repo").mkdir()
    read = _reader(root).read(root / "repo", None, None, _dead)
    return (read.entries, read.as_of_seq, read.store_id, read.as_of_seq > 0), ((), _head(root), _meta_store_id(root), True)


@pytest.mark.parametrize("case", [
    pytest.param(_is_the_meta_value, id="is-the-meta-value"),
    pytest.param(_stable, id="stable"),
    pytest.param(_differs_across_files, id="differs-across-files"),
    pytest.param(_on_an_empty_listing, id="on-an-empty-listing"),
])
def test_store_id(tmp_path, case):
    found, expected = case(tmp_path)
    assert found == expected


def test_nothing_committed_after_the_head_is_seen(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        before = _reader(tmp_path).read(repo, None, None, _alive)
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, lambda: _advance(tmp_path, repo))).read(
            repo, None, None, _alive
        )
        after = _reader(tmp_path).read(repo, None, None, _alive)
    assert (during == before, during.entries[0].summary.status, during.entries[0].lease) == (True, "started", None)
    assert (after.entries[0].summary.status, after.entries[0].lease, after.as_of_seq > during.as_of_seq) == ("done", LEASE, True)


def test_every_lease_is_read_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        during = _reader(tmp_path, queries=lambda client: _AfterList(client, lambda: _advance(tmp_path, repo))).read(
            repo, None, None, _alive
        )
        after = _reader(tmp_path).read(repo, None, None, _alive)
    assert ([entry.lease for entry in during.entries], during.entries[0].summary.status) == ([None], "started")
    assert ([entry.lease for entry in after.entries], after.entries[0].live) == ([LEASE], True)


def test_the_before_cursor_is_read_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)

    def move_b_before_a() -> None:
        _execute(tmp_path, "UPDATE runs SET started_at = ? WHERE id = ?", ((EARLIER - timedelta(hours=1)).isoformat(), RUN_B))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, move_b_before_a)).read(repo, 5, RUN_B, _dead)
        after = _reader(tmp_path).read(repo, 5, RUN_B, _dead)
    assert (_ids(during), _ids(after)) == ([RUN_A], [])


def test_store_id_is_read_inside_the_transaction_of_the_one_connection(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    database = _Watched(_db(tmp_path))
    read = _reader(tmp_path, database=database).read(repo, 5, None, _dead)
    assert len(database.opened) == 1
    assert (database.asked, read.store_id) == ([(database.opened[0], True)], _meta_store_id(tmp_path))


def test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)
    _plant_lease(tmp_path, RUN_A, repo)
    predicate = _Calls(True)
    read = _reader(tmp_path).read(repo, None, None, predicate)
    assert [(entry.summary.id, entry.lease, entry.live) for entry in read.entries] == [(RUN_B, None, False), (RUN_A, LEASE, True)]
    assert predicate.asked == [LEASE]


@pytest.mark.parametrize("folder, before, queries, outcome", [
    pytest.param("repo", None, RunQueries, nullcontext(), id="listed"),
    pytest.param("stranger", None, RunQueries, nullcontext(), id="empty"),
    pytest.param("repo", "nope", RunQueries, pytest.raises(UnknownRunError), id="unknown-cursor"),
    pytest.param("repo", None, _ListRaises, pytest.raises(RuntimeError, match="list_runs failed"), id="a-reader-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, folder, before, queries, outcome):
    _record_bare(tmp_path, RUN_A, tmp_path / "repo")
    (tmp_path / "stranger").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).read(tmp_path / folder, 1, before, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


def test_a_writer_holding_a_write_transaction_does_not_hide_the_runs(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo)
    with closing(sqlite3.connect(_db(tmp_path))) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE runs SET status = 'done' WHERE id = ?", (RUN_A,))
        read = _reader(tmp_path).read(repo, None, None, _dead)
        writer.rollback()
    assert [(entry.summary.id, entry.summary.status) for entry in read.entries] == [(RUN_A, "started")]


def test_reading_writes_nothing(tmp_path):
    repo = tmp_path / "repo"
    _record_bare(tmp_path, RUN_A, repo, started_at=EARLIER)
    _record_bare(tmp_path, RUN_B, repo, started_at=NOW)
    _plant_lease(tmp_path, RUN_A, repo)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reads = [
        _reader(tmp_path).read(project, 5, before, is_live)
        for project, before, is_live in ((repo, RUN_B, _alive), (repo, None, _dead), (None, "2026-10-08", _alive))
    ]
    assert [_ids(read) for read in reads] == [[RUN_A], [RUN_B, RUN_A], [RUN_B, RUN_A]]
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_db_runs_reader.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_runs_reader'`.

- [ ] **Step 4: Write `DbRunsReader`**

Create `unlit/modules/runstore/adapters/db_runs_reader.py`:

```python
import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


class DbRunsReader:
    """`runs`' reads of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
    database file the in-memory one answers and nothing is created on disk.

    `queries`, `events`, `leases` and `projects` are only ever given that connection, so their client is never opened.
    """

    def __init__(
        self,
        database: RunsDatabase,
        queries: RunQueries,
        events: DbEvents,
        leases: DbLeases,
        projects: DbProjects,
    ) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._leases = leases
        self._projects = projects

    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        """`project`'s runs (every project's when `None`), newest first, each with its lease, read in one snapshot whose
        first read is the events' head (`as_of_seq`, machine-wide), then the database's `store_id`.

        `project` is a resolved folder; one with no `projects` row lists no run. `limit` keeps at most that many runs.
        `before` starts the page after a run: a run id of the scope first (any run when `project` is `None`); a run of
        another project, or any run when `project` has no `projects` row, raises the scoped `UnknownRunError`. A value
        that is no run id is read by `datetime.fromisoformat` (a date alone is midnight, a naive value UTC) and keeps
        the runs started strictly before it; one that is neither raises the cursor `UnknownRunError`. `is_live` is asked
        once per lease row, and never for a run without one. Any other error propagates unchanged.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._read(connection, project, limit, before, is_live)
        finally:
            connection.close()

    def _read(
        self,
        connection: sqlite3.Connection,
        project: Path | None,
        limit: int | None,
        before: str | None,
        is_live: Callable[[LeaseRow], bool],
    ) -> RunsRead:
        as_of_seq = self._events.head(connection=connection)
        store_id = self._database.store_id(connection)
        scope = ALL_PROJECTS if project is None else self._projects.lookup(project, connection=connection)
        start = None if before is None else self._start(connection, before, scope, project)
        entries = []
        for summary in self._queries.list_runs(project_id=scope, limit=limit, before=start, connection=connection):
            lease = self._leases.read_lease(summary.id, connection=connection)
            entries.append(RunsEntry(summary, lease, lease is not None and is_live(lease)))
        return RunsRead(as_of_seq=as_of_seq, store_id=store_id, entries=tuple(entries))

    def _start(
        self, connection: sqlite3.Connection, before: str, scope: int | None | AllProjects, project: Path | None
    ) -> RunCursor | datetime:
        found = self._queries.run_cursor(before, connection=connection)
        if found is not None:
            cursor, project_id = found
            if isinstance(scope, AllProjects) or (scope is not None and project_id == scope):
                return cursor
            raise UnknownRunError(before, project)
        try:
            return datetime.fromisoformat(before)
        except ValueError:
            raise UnknownRunError(before, None, cursor=True) from None
```

- [ ] **Step 5: Run the tests, then every gate**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_runs_reader.py`
Expected: PASS (all rows). If `test_nothing_committed_after_the_head_is_seen` sees the advanced state, check that
`_held_open` wraps all three reads. Without it the reader opens an immutable copy, not a live WAL reader.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff` flags `DTZ007` on `datetime.fromisoformat`, report it and stop. The rule only covers
`strptime`, so it should not fire. If `xarch` refuses `datetime.fromisoformat` in `adapters/`, also report it and stop.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/db_runs_reader.py tests/modules/runstore/adapters/test_db_runs_reader.py
git commit -m "runstore: DbRunsReader lists runs with their leases in one snapshot on one connection (301fb10c)"
```

---

### Task 4: The `runs` use case: port, service, controller, contract, fakes, wiring (B6, B8)

**Files:**
- Create: `unlit/modules/runstore/application/ports/runs_reader.py`
- Create: `unlit/modules/runstore/application/services/repo_read_service.py`
- Modify: `unlit/modules/runstore/application/services/status_service.py` (now built on `RepoReadService`)
- Create: `unlit/modules/runstore/application/services/runs_service.py`
- Modify: `unlit/modules/runstore/application/controller.py` (whole file, 23 lines)
- Modify: `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py`
- Create: `tests/fakes/fake_runs_reader.py`
- Modify: `tests/fakes/fake_clock.py` (whole file, 9 lines)
- Modify: `tests/modules/runstore/application/helpers.py` (whole file)
- Modify: `unlit/bootstrap/app.py` (imports near the other `runstore` imports, and `_runstore`, `:232-253`)
- Test: `tests/modules/runstore/application/test_runs.py`

**Interfaces:**
- Consumes: `DbRunsReader` (Task 3); `RunsRead`, `RunsEntry`, `runs_payload` (Task 2); `CliError`,
  `UnknownRunError(..., cursor=True)` (Task 1); the existing `RepoFolders.locate(path) -> tuple[Path, bool]`,
  `Processes.host() -> str`, `Processes.alive(pid) -> bool`, `Clock.now() -> datetime` (`unlit.kernel.time`),
  `RepoDirError(given, resolved)`, `StatusService`, `FakeStatusReader`, `StoredRun`, `FakeRepoFolders`, `FakeProcesses`.
- Produces:
  - `class RunsReader(Protocol)` with `read(self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]) -> RunsRead`
  - `RunsService(reader: RunsReader, folders: RepoFolders, clock: Clock, processes: Processes)` with
    `runs(self, repo_dir: Path, all_projects: bool, limit: int | None, before: str | None) -> dict[str, object]`
  - `RunstoreController(status: StatusService, runs: RunsService)` with `runs(self, cmd: ListRuns) -> RunsResult`
  - `ListRuns(repo_dir: Path, all_projects: bool, limit: int | None, before: str | None)`; `RunsShown(data: dict[str, object])`;
    `RunsRefused(kind: str, message: str)`; `RunsResult = RunsShown | RunsRefused`, all exported from
    `unlit.modules.runstore.contract`
  - `tests/fakes/fake_runs_reader.py`: `ListedRun(summary: RunSummary, project: Path | None, lease: LeaseRow | None = None)`,
    `FakeRunsReader(runs: Iterable[ListedRun] = (), *, as_of_seq: int = 0, store_id: str | None = None, raises: BaseException | None = None)`
    with `.calls: list[tuple[Path | None, int | None, str | None]]`
  - `FakeClock.reads: int`
  - `tests/modules/runstore/application/helpers.py`: `controller(reader: FakeStatusReader | None = None, folders: FakeRepoFolders | None = None, processes: FakeProcesses | None = None, runs_reader: FakeRunsReader | None = None, clock: FakeClock | None = None) -> RunstoreController`

- [ ] **Step 1: Check placement**

Run each of these and read the `part:` line:
`uv run xarch where unlit/modules/runstore/application/ports/runs_reader.py`
(`application/ports/`), `uv run xarch where unlit/modules/runstore/application/services/runs_service.py`
(`application/services/`).

- [ ] **Step 2: Give `FakeClock` its read counter**

Replace `tests/fakes/fake_clock.py` with:

```python
from datetime import datetime


class FakeClock:
    """A clock that always reads `now`; `reads` counts the `now()` calls."""

    def __init__(self, now: datetime) -> None:
        self._now = now
        self.reads = 0

    def now(self) -> datetime:
        self.reads += 1
        return self._now
```

Run: `uv run pytest -q tests/modules` and expect PASS, because every current `FakeClock` user only calls `now()`.

- [ ] **Step 3: Write the fake reader**

Create `tests/fakes/fake_runs_reader.py`:

```python
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import RunSummary
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead


@dataclass(frozen=True)
class ListedRun:
    """One run the fake lists: `project` is the folder of its `projects` row, `None` when that row is gone."""

    summary: RunSummary
    project: Path | None
    lease: LeaseRow | None = None


class FakeRunsReader:
    """`RunsReader` over `runs`, listed in the order given (newest first).

    `project` keeps the runs of that folder (`None`: every run). `before` is a run id of that scope first (the page after
    it); a run id outside the scope raises the scoped `UnknownRunError`; otherwise it is an ISO 8601 timestamp (naive is
    UTC) keeping the runs started strictly before it, or else the cursor `UnknownRunError`. `limit` keeps the first
    runs. `is_live` is asked once per lease. Every call's `(project, limit, before)` is kept in `calls`. With `raises`,
    every read raises it.
    """

    def __init__(
        self,
        runs: Iterable[ListedRun] = (),
        *,
        as_of_seq: int = 0,
        store_id: str | None = None,
        raises: BaseException | None = None,
    ) -> None:
        self.runs = list(runs)
        self.as_of_seq = as_of_seq
        self.store_id = store_id
        self.raises = raises
        self.calls: list[tuple[Path | None, int | None, str | None]] = []

    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        self.calls.append((project, limit, before))
        if self.raises is not None:
            raise self.raises
        scope = [run for run in self.runs if project is None or run.project == project]
        if before is not None:
            scope = self._after(scope, project, before)
        kept = scope if limit is None else scope[:limit]
        entries = tuple(RunsEntry(run.summary, run.lease, run.lease is not None and is_live(run.lease)) for run in kept)
        return RunsRead(as_of_seq=self.as_of_seq, store_id=self.store_id, entries=entries)

    def _after(self, scope: list[ListedRun], project: Path | None, before: str) -> list[ListedRun]:
        ids = [run.summary.id for run in scope]
        if before in ids:
            return scope[ids.index(before) + 1:]
        if any(run.summary.id == before for run in self.runs):
            raise UnknownRunError(before, project)
        try:
            instant = datetime.fromisoformat(before)
        except ValueError:
            raise UnknownRunError(before, None, cursor=True) from None
        instant = instant.replace(tzinfo=UTC) if instant.tzinfo is None else instant
        return [run for run in scope if run.summary.started_at is not None and run.summary.started_at < instant]
```

- [ ] **Step 4: Rewrite the helpers to build both services**

Replace `tests/modules/runstore/application/helpers.py` with:

```python
from datetime import UTC, datetime

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"


def controller(
    reader: FakeStatusReader | None = None,
    folders: FakeRepoFolders | None = None,
    processes: FakeProcesses | None = None,
    runs_reader: FakeRunsReader | None = None,
    clock: FakeClock | None = None,
) -> RunstoreController:
    folders = FakeRepoFolders({}, set()) if folders is None else folders
    processes = FakeProcesses(HERE, {}) if processes is None else processes
    clock = FakeClock(NOW) if clock is None else clock
    return RunstoreController(
        status=StatusService(
            reader=FakeStatusReader() if reader is None else reader, folders=folders, clock=clock, processes=processes
        ),
        runs=RunsService(
            reader=FakeRunsReader() if runs_reader is None else runs_reader, folders=folders, clock=clock, processes=processes
        ),
    )
```

`test_status.py` calls `controller(**given)` with the keys `reader`, `folders` and `processes`, and also
`controller(_raising(...))` with the reader as the first positional argument. Both still work unchanged.

- [ ] **Step 5: Write the failing `IR` tests**

Create `tests/modules/runstore/application/test_runs.py`:

```python
"""Use case: list a project's runs, or every project's."""
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader, ListedRun
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown, ShowStatus
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.run_summary import ProgressCount, RunProgress, RunProject, RunSummary

REPO = Path("/work/repo")
OTHER = Path("/work/other")
STORE_ID = "0123456789abcdef0123456789abcdef"
AS_OF = 7


def _summary(run_id: str, started_at: datetime, repo: Path, project_id: int) -> RunSummary:
    return RunSummary(
        id=run_id, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
        started_at=started_at, milestone_id="m-1",
        progress=RunProgress(stories=ProgressCount(done=0, total=1), subtasks=ProgressCount(done=0, total=1), current=None),
        project=RunProject(id=project_id, repo_dir=repo),
    )


A = _summary("run-a", NOW - timedelta(days=1), REPO, 1)
B = _summary("run-b", NOW - timedelta(hours=1), OTHER, 2)
C = _summary("run-c", NOW, REPO, 1)


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0, accepting: bool = True) -> LeaseRow:
    return LeaseRow(
        run_id="run-c", token="t1", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=accepting,
    )


FRESH, AT_30, STALE = _lease(), _lease(age=30), _lease(age=31)
FOREIGN_HOST, NOT_ACCEPTING = _lease(host="other-host", pid=99), _lease(accepting=False)


def _lease_view(lease: LeaseRow, live: bool) -> dict[str, object]:
    return {
        "live": live, "pid": lease.pid, "host": lease.host, "heartbeat_at": lease.heartbeat_at.isoformat(),
        "accepting": lease.accepting,
    }


def _entry(summary: RunSummary, lease: dict[str, object] | None = None) -> dict[str, object]:
    return {**summary.model_dump(), "lease": lease}


def _data(*entries: dict[str, object]) -> dict[str, object]:
    return {"runs": list(entries), "as_of_seq": AS_OF, "store_id": STORE_ID}


def _reader(*runs: ListedRun) -> FakeRunsReader:
    return FakeRunsReader(runs, as_of_seq=AS_OF, store_id=STORE_ID)


def _all() -> FakeRunsReader:
    return _reader(ListedRun(C, REPO), ListedRun(B, OTHER), ListedRun(A, REPO))


def _raising(error: BaseException) -> FakeRunsReader:
    return FakeRunsReader(raises=error)


def _refusing() -> FakeRunsReader:
    return _raising(AssertionError("read before the arguments and the folder were checked"))


IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})
NOWHERE = FakeRepoFolders({}, set())
MISSING = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())
A_FILE = FakeRepoFolders({}, set())

SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
ALIVE_41 = FakeProcesses(HERE, {41: True})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"runs_reader": _all(), "folders": IN_REPO}, ListRuns(REPO, False, None, None),
        RunsShown(_data(_entry(C), _entry(A))), id="project-listing",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(B, OTHER)), "folders": IN_REPO}, ListRuns(REPO, False, None, None),
        RunsShown(_data()), id="empty-project",
    ),
    pytest.param(
        {"runs_reader": _all(), "folders": NOWHERE}, ListRuns(Path("missing"), True, None, None),
        RunsShown(_data(_entry(C), _entry(B), _entry(A))), id="all-projects-asks-no-folder",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FRESH)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FRESH, True)))), id="live-lease-fresh-here",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, AT_30)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(AT_30, True)))), id="live-lease-boundary-30s",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FOREIGN_HOST)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {})},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FOREIGN_HOST, True)))),
        id="live-lease-other-host-unprobed",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, NOT_ACCEPTING)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(NOT_ACCEPTING, True)))),
        id="live-lease-not-accepting",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, STALE)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(STALE, False)))), id="dead-lease-stale",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, FRESH)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: False})},
        ListRuns(REPO, False, None, None), RunsShown(_data(_entry(C, _lease_view(FRESH, False)))),
        id="dead-lease-dead-pid-here",
    ),
    pytest.param(
        {"runs_reader": _reader(ListedRun(C, REPO, AT_30), ListedRun(A, REPO, STALE)), "folders": IN_REPO, "processes": ALIVE_41},
        ListRuns(REPO, False, None, None),
        RunsShown(_data(_entry(C, _lease_view(AT_30, True)), _entry(A, _lease_view(STALE, False)))),
        id="one-now-for-the-listing",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, 0, None),
        RunsRefused("CliError", "--limit must be at least 1, got 0"), id="limit-zero",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, -1, None),
        RunsRefused("CliError", "--limit must be at least 1, got -1"), id="limit-negative",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": NOWHERE}, ListRuns(REPO, False, None, "run-a"),
        RunsRefused("CliError", "--before requires --limit"), id="before-without-limit",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": MISSING}, ListRuns(Path("missing"), False, None, None),
        RunsRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"runs_reader": _refusing(), "folders": A_FILE}, ListRuns(Path("/work/file"), False, None, None),
        RunsRefused("RepoDirError", "--repo-dir '/work/file' is not a directory (resolved to /work/file)"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        {"runs_reader": _all(), "folders": IN_REPO}, ListRuns(REPO, False, 1, "yesterday"),
        RunsRefused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="unknown-cursor",
    ),
    pytest.param(
        {"runs_reader": _raising(SCHEMA_ERROR)}, ListRuns(REPO, True, None, None),
        RunsRefused("StoreSchemaError", str(SCHEMA_ERROR)), id="store-schema",
    ),
    pytest.param(
        {"runs_reader": _raising(BUSY_ERROR)}, ListRuns(REPO, True, None, None),
        RunsRefused("StoreBusyError", str(BUSY_ERROR)), id="store-busy",
    ),
    pytest.param(
        {"runs_reader": _raising(ValueError("1 validation error for RunSummary"))}, ListRuns(REPO, True, None, None),
        RunsRefused("ValueError", "1 validation error for RunSummary"), id="validation",
    ),
])
def test_runs(given, when, then):
    assert controller(**given).runs(when) == then


def test_one_now_judges_the_whole_listing():
    clock = FakeClock(NOW)
    reader = _reader(ListedRun(C, REPO, AT_30), ListedRun(A, REPO, STALE))
    shown = controller(runs_reader=reader, folders=IN_REPO, processes=ALIVE_41, clock=clock).runs(ListRuns(REPO, False, None, None))
    assert (clock.reads, reader.calls, [entry["lease"]["live"] for entry in shown.data["runs"]]) == (
        1, [(REPO, None, None)], [True, False]
    )


def _tree(run_id: str) -> dict[str, object]:
    return {
        "id": run_id, "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1",
        "config": {"story_id": None, "isolation_warning": None}, "stories": [],
    }


def test_the_first_run_listed_is_the_one_status_defaults_to():
    status_reader = FakeStatusReader(
        (StoredRun("run-a", REPO, _tree("run-a")), StoredRun("run-c", REPO, _tree("run-c"))), as_of_seq=AS_OF, store_id=STORE_ID
    )
    both = controller(reader=status_reader, runs_reader=_reader(ListedRun(C, REPO), ListedRun(A, REPO)), folders=IN_REPO)
    listed, shown = both.runs(ListRuns(REPO, False, None, None)), both.status(ShowStatus(None, REPO))
    assert (listed.data["runs"][0]["id"], shown.data["run"]["id"]) == ("run-c", "run-c")


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(runs_reader=_raising(RuntimeError("boom"))).runs(ListRuns(REPO, True, None, None))
```

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/application/test_runs.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.services.runs_service'`.
The error is raised through `helpers.py`.

- [ ] **Step 7: Write the port**

Create `unlit/modules/runstore/application/ports/runs_reader.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.runs_read import RunsRead


class RunsReader(Protocol):
    def read(
        self, project: Path | None, limit: int | None, before: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> RunsRead:
        """`project`'s runs, newest first, each with its lease, read in one snapshot of the run database.

        `project` is a resolved folder (one with no `projects` row lists no run), or `None` for every project. `limit`
        keeps at most that many runs. `before` starts the page after a run of the scope, or keeps the runs started
        strictly before an ISO 8601 timestamp; a run outside the scope, or a value that is neither, raises
        `UnknownRunError`. `is_live` is asked once per lease row. Writes nothing.
        """
        ...
```

- [ ] **Step 8: Write the shared base and the two services**

`StatusService` and `RunsService` have the same constructor, the same `_root` and the same liveness rule. Written apart
they fail `xarch check --strict` (`no-duplicates`), so both stand on one generic base. Run
`uv run xarch where unlit/modules/runstore/application/services/repo_read_service.py` first (`application/services/`).

Create `unlit/modules/runstore/application/services/repo_read_service.py`:

```python
from collections.abc import Callable
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.domain.errors import RepoDirError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RepoReadService[Reader]:
    """What the read commands share: a `Reader` port, the repository folder check and the liveness of a lease."""

    def __init__(self, reader: Reader, folders: RepoFolders, clock: Clock, processes: Processes) -> None:
        self._reader = reader
        self._folders = folders
        self._clock = clock
        self._processes = processes

    def _root(self, given: Path) -> Path:
        resolved, is_folder = self._folders.locate(given)
        if not is_folder:
            raise RepoDirError(given, resolved)
        return resolved

    def _liveness(self) -> Callable[[LeaseRow], bool]:
        now, here = self._clock.now(), self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        return is_live
```

Replace `unlit/modules/runstore/application/services/status_service.py` with the following. Only the base class
changes: the constructor, `_root` and the `is_live` closure moved to `RepoReadService`, and `status` still resolves the
folder first, then reads `now` once. `StatusService(reader=, folders=, clock=, processes=)` is built as before.

```python
from pathlib import Path

from unlit.modules.runstore.application.logic.status import status_payload
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.errors import UnknownRunError


class StatusService(RepoReadService[StatusReader]):
    def status(self, run_id: str | None, repo_dir: Path | None) -> dict[str, object]:
        """The status payload of `run_id`, or of `repo_dir`'s most recent run.

        A `run_id` with no `repo_dir` is looked up across every project and no folder is resolved. Otherwise `repo_dir`
        (the current folder when `None`) is resolved first, and `RepoDirError` raised before anything is read when it is
        no folder. A lease is live by the clock's `now` on this host, its pid probed only when the lease is this host's.
        No run to default to, or a run the read did not find, raises `UnknownRunError`.
        """
        root = None if run_id is not None and repo_dir is None else self._root(repo_dir or Path("."))
        read = self._reader.read(run_id, root, self._liveness())
        if read.run_id is None:
            raise UnknownRunError(None, root)
        if read.tree is None:
            raise UnknownRunError(read.run_id, root)
        return status_payload(read)
```

Create `unlit/modules/runstore/application/services/runs_service.py`:

```python
from pathlib import Path

from unlit.modules.runstore.application.logic.runs import runs_payload
from unlit.modules.runstore.application.ports.runs_reader import RunsReader
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.domain.errors import CliError


class RunsService(RepoReadService[RunsReader]):
    def runs(self, repo_dir: Path, all_projects: bool, limit: int | None, before: str | None) -> dict[str, object]:
        """The `runs` payload: `repo_dir`'s runs, or every project's with `all_projects`, newest first.

        A `limit` below 1, then a `before` without a `limit`, raise `CliError` before anything is asked. With
        `all_projects`, `repo_dir` is never resolved; otherwise it is, and `RepoDirError` is raised before anything is
        read when it is no folder. Every lease is judged live by one `now` on this host, its pid probed only when the
        lease is this host's. An empty listing is an empty list.
        """
        if limit is not None and limit < 1:
            raise CliError(f"--limit must be at least 1, got {limit}")
        if before is not None and limit is None:
            raise CliError("--before requires --limit")
        project = None if all_projects else self._root(repo_dir)
        return runs_payload(self._reader.read(project, limit, before, self._liveness()))
```

Step 12 runs `test_status.py` (both tiers) to show `StatusService` still behaves as before.


- [ ] **Step 9: Write the contract**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class ListRuns:
    """List `repo_dir`'s runs, or every project's with `all_projects` (then `repo_dir` is ignored), newest first.
    `repo_dir` as typed. `limit` keeps at most that many; `before` (which needs `limit`) starts the page after a run id,
    or before an ISO 8601 timestamp."""

    repo_dir: Path
    all_projects: bool
    limit: int | None
    before: str | None
```

Append to `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class RunsShown:
    """The `runs` payload: `runs` (one entry per run, newest first), `as_of_seq` and `store_id`, its values keeping their
    `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class RunsRefused:
    """`runs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RunsResult = RunsShown | RunsRefused
```

Replace `unlit/modules/runstore/contract/__init__.py` with:

```python
from unlit.modules.runstore.contract.commands import ListRuns, ShowStatus
from unlit.modules.runstore.contract.results import (
    RunsRefused,
    RunsResult,
    RunsShown,
    StatusRefused,
    StatusResult,
    StatusShown,
)

__all__ = [
    "ShowStatus",
    "StatusShown",
    "StatusRefused",
    "StatusResult",
    "ListRuns",
    "RunsShown",
    "RunsRefused",
    "RunsResult",
]
```

- [ ] **Step 10: Write the controller**

Replace `unlit/modules/runstore/application/controller.py` with:

```python
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.contract import (
    ListRuns,
    RunsRefused,
    RunsResult,
    RunsShown,
    ShowStatus,
    StatusRefused,
    StatusResult,
    StatusShown,
)
from unlit.modules.runstore.domain.errors import (
    CliError,
    CorruptJournalError,
    RepoDirError,
    StoreBusyError,
    StoreSchemaError,
    UnknownRunError,
)

_REFUSED = (CliError, UnknownRunError, RepoDirError, StoreSchemaError, StoreBusyError, CorruptJournalError, ValueError)


class RunstoreController:
    def __init__(self, status: StatusService, runs: RunsService) -> None:
        self._status = status
        self._runs = runs

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=type(error).__name__, message=str(error))
        return StatusShown(data)

    def runs(self, cmd: ListRuns) -> RunsResult:
        try:
            data = self._runs.runs(cmd.repo_dir, cmd.all_projects, cmd.limit, cmd.before)
        except _REFUSED as error:
            return RunsRefused(kind=type(error).__name__, message=str(error))
        return RunsShown(data)
```

- [ ] **Step 11: Wire `RunsService` in `bootstrap/app.py`**

In `unlit/bootstrap/app.py`, add these two imports in sorted position (after `db_projects` and after `status_service`):

```python
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.application.services.runs_service import RunsService
```

Replace the whole `_runstore` function (lines 232-253, up to the blank lines before `_cli`) with:

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds
) -> tuple[RunstoreController, SqliteClient]:
    db_path = StoreLayout(settings.data_dir).db_path
    run_store = SqliteClient(db_path, ())
    database = RunsDatabase(db_path, ids)
    queries = RunQueries(run_store)
    events = DbEvents(run_store)
    leases = DbLeases(run_store)
    projects = DbProjects(run_store, files)
    status_reader = DbStatusReader(
        database=database,
        queries=queries,
        events=events,
        leases=leases,
        projects=projects,
        replay=RunReplay(),
    )
    runs_reader = DbRunsReader(
        database=database,
        queries=queries,
        events=events,
        leases=leases,
        projects=projects,
    )
    folders = LocalRepoFolders(files)
    processes = LocalProcesses()

    status_service = StatusService(
        reader=status_reader,
        folders=folders,
        clock=clock,
        processes=processes,
    )
    runs_service = RunsService(
        reader=runs_reader,
        folders=folders,
        clock=clock,
        processes=processes,
    )

    return RunstoreController(status=status_service, runs=runs_service), run_store
```

- [ ] **Step 12: Run the tests, then every gate**

Run: `uv run pytest -q tests/modules/runstore/application tests/acceptance/test_status.py`
Expected: PASS. All `IR` rows and the three standalone tests pass, and `test_status.py`'s rows are unchanged and pass.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (this plan's code was built end to end in a scratch copy: 5804 tests pass, `ruff` and `xarch check
--strict` are clean). `xarch` requires a `FakeRunsReader` class in `tests/fakes/` for the new read port, which Step 3
created. If it refuses `dict[str, object]` in `contract/` or the `Callable` in the port, stop and report it.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/runstore/application/ports/runs_reader.py unlit/modules/runstore/application/services/runs_service.py \
  unlit/modules/runstore/application/services/repo_read_service.py unlit/modules/runstore/application/services/status_service.py \
  unlit/modules/runstore/application/controller.py unlit/modules/runstore/contract/commands.py \
  unlit/modules/runstore/contract/results.py unlit/modules/runstore/contract/__init__.py unlit/bootstrap/app.py \
  tests/fakes/fake_runs_reader.py tests/fakes/fake_clock.py tests/modules/runstore/application/helpers.py \
  tests/modules/runstore/application/test_runs.py
git commit -m "runstore: the runs use case: RunsService, RunstoreController.runs, contract, port and wiring (301fb10c)"
```

---

### Task 5: The `runs` command (B7, B8, B9)

**Files:**
- Create: `unlit/cli/commands/runs.py`
- Modify: `unlit/bootstrap/app.py` (`_cli`, and one import)
- Modify: `tests/cli/conftest.py` (one import, one `register` call)
- Test: `tests/cli/commands/test_runs.py`
- Test: `tests/acceptance/test_runs.py`

**Interfaces:**
- Consumes: `RunstoreController.runs(cmd: ListRuns) -> RunsResult`, `ListRuns`, `RunsShown`, `RunsRefused` (Task 4);
  `runstore_controller(ctx)` from `unlit.cli.dependencies`; `engine_show(data, *, pretty)`,
  `engine_fail(kind, message, *, pretty) -> NoReturn` (exit 3) from `unlit.cli.terminal`.
- Produces: `unlit.cli.commands.runs.runs` (the command) and `register(cli: typer.Typer) -> None`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/cli/commands/runs.py`
Expected: `cli/`; libraries `typer`; tested by `rendering tier: tests/cli/commands/test_runs.py`.

- [ ] **Step 2: Write the failing `CR` tests**

Create `tests/cli/commands/test_runs.py`:

```python
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown

WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


def _echo(cmd: ListRuns) -> RunsShown:
    return RunsShown({
        "repo_dir": cmd.repo_dir, "all_projects": cmd.all_projects, "limit": cmd.limit, "before": cmd.before, "at": WHEN,
    })


def _refused(cmd: ListRuns) -> RunsRefused:
    return RunsRefused("CliError", "--before requires --limit")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["runs"], 0,
        '{"data":{"all_projects":false,"at":"2026-10-07 12:00:00+00:00","before":null,"limit":null,"repo_dir":"."},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["runs", "--pretty"], 0,
        '{\n  "data": {\n    "all_projects": false,\n    "at": "2026-10-07 12:00:00+00:00",\n    "before": null,\n'
        '    "limit": null,\n    "repo_dir": "."\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["runs", "--before", "run-a"], 3,
        '{"error":{"message":"--before requires --limit","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["runs", "--before", "run-a", "--pretty"], 3,
        '{\n  "error": {\n    "message": "--before requires --limit",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["runs", "--repo-dir", "~/x", "--all-projects", "--limit", "2", "--before", "run-a"], 0,
        '{"data":{"all_projects":true,"at":"2026-10-07 12:00:00+00:00","before":"run-a","limit":2,"repo_dir":"~/x"},"ok":true}\n',
        id="options-reach-the-controller",
    ),
])
def test_runs_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(runs=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


def test_a_limit_that_is_no_integer_is_a_usage_error(client):
    runstore = Mock()
    result = client(runstore=runstore)(["runs", "--limit", "many"])
    assert (result.exit_code, runstore.runs.called) == (2, False)
```

- [ ] **Step 3: Write the failing `XR` tests**

Create `tests/acceptance/test_runs.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _a_file(tmp: Path) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _nothing(tmp: Path) -> None:
    return None


def _newer_runs_db(tmp: Path) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _empty(tmp: Path) -> dict[str, object]:
    return {"ok": True, "data": {"runs": [], "as_of_seq": 0, "store_id": None}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _not_a_folder(given: str, resolved: Path) -> dict[str, object]:
    return _refused("RepoDirError", f"--repo-dir {given!r} is not a directory (resolved to {resolved})")


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, code, expected", [
    pytest.param(_repo, lambda t: ["runs", "--repo-dir", str(t / "repo")], False, 0, _empty, id="empty-project"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects"], False, 0, _empty, id="all-projects-no-database"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects", "--repo-dir", str(t / "missing")], False, 0, _empty,
                 id="all-projects-missing-repo-dir"),
    pytest.param(_nothing, lambda t: ["runs", "--limit", "0"], False, 3,
                 lambda t: _refused("CliError", "--limit must be at least 1, got 0"), id="limit-zero"),
    pytest.param(_nothing, lambda t: ["runs", "--before", "run-x"], False, 3,
                 lambda t: _refused("CliError", "--before requires --limit"), id="before-without-limit"),
    pytest.param(
        _repo, lambda t: ["runs", "--repo-dir", str(t / "repo"), "--limit", "1", "--before", "yesterday"], False, 3,
        lambda t: _refused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="before-not-a-cursor",
    ),
    pytest.param(_nothing, lambda t: ["runs", "--repo-dir", str(t / "missing")], False, 3,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing"),
    pytest.param(_a_file, lambda t: ["runs", "--repo-dir", str(t / "f")], False, 3,
                 lambda t: _not_a_folder(str(t / "f"), t.resolve() / "f"), id="repo-dir-is-a-file"),
    pytest.param(_nothing, lambda t: ["runs", "--all-projects", "--pretty"], True, 0, _empty, id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: ["runs", "--all-projects"], False, 3,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_runs(client, settings, tmp_path, prepare, args, pretty, code, expected):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (code, printed + "\n")
    assert set(json.loads(result.stdout)) == ({"ok", "data"} if code == 0 else {"ok", "error"})
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


HELP = (
    "List this project's run history, or every project's, newest first.",
    "The repository whose projection is read.",
    "List every project's runs; --repo-dir is ignored.",
    "List at most this many runs (at least 1).",
    "Start the page after this run: pass the last run id of the previous page. An ISO 8601 timestamp lists runs started"
    " strictly before it. Needs --limit.",
    "Indent the JSON envelope.",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_runs_help_is_am_s_with_unlit(client):
    own, root = _flat(client(["runs", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bruns\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
```

`_flat` replaces box characters including `─`, which is not a hyphen, so `--repo-dir` and `--limit` in the help
survive. `settings.data_dir` is `tmp_path / "data" / "unlit"` (see `tests/acceptance/conftest.py`), and that is where
`_newer_runs_db` writes.

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest -q tests/cli/commands/test_runs.py tests/acceptance/test_runs.py`
Expected: FAIL. `CR` rows exit 2 with `No such command 'runs'`. `XR` rows also exit 2, and the help test finds no `runs`
in `unlit --help`.

- [ ] **Step 5: Write the command**

Create `unlit/cli/commands/runs.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown


def runs(
    ctx: typer.Context,
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is read."),
    all_projects: bool = typer.Option(False, "--all-projects", help="List every project's runs; --repo-dir is ignored."),
    limit: int | None = typer.Option(None, "--limit", help="List at most this many runs (at least 1)."),
    before: str | None = typer.Option(
        None,
        "--before",
        help="Start the page after this run: pass the last run id of the previous"
        " page. An ISO 8601 timestamp lists runs started strictly before it."
        " Needs --limit.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """List this project's run history, or every project's, newest first."""
    match runstore_controller(ctx).runs(ListRuns(repo_dir, all_projects, limit, before)):
        case RunsShown(data):
            engine_show(data, pretty=pretty)
        case RunsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `runs` to `cli` as a top-level command."""
    cli.command()(runs)
```

- [ ] **Step 6: Register it in the test client and the app**

In `tests/cli/conftest.py`, add `from unlit.cli.commands import runs as runs_commands` after the `refs` import (sorted),
and add `runs_commands.register(cli)` on the line after `status_commands.register(cli)`.

In `unlit/bootstrap/app.py`, add `from unlit.cli.commands import runs as runs_commands` after the `refs` import (sorted),
and in `_cli()` add `runs_commands.register(cli)` on the line after `status_commands.register(cli)`.

- [ ] **Step 7: Run the tests, then every gate**

Run: `uv run pytest -q tests/cli tests/acceptance/test_runs.py tests/acceptance/test_status.py`
Expected: PASS.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/runs.py unlit/bootstrap/app.py tests/cli/conftest.py tests/cli/commands/test_runs.py \
  tests/acceptance/test_runs.py
git commit -m "runs: the command, am's options and envelope, wired beside status (301fb10c)"
```

---

### Task 6: The test maps and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (Findings, Where each name went, Tests abbreviations, 35 rows)
- Modify: `docs/project/engine-test-map/test_cli_read_only.md` (Findings, 9 rows)
- Modify: `docs/project/engine-test-map/test_queries.md` (line 81 counts, `## Added`)
- Modify: `docs/project/engine-test-map/README.md` (milestone 2 table, findings index, "Not yet brought over")

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1-5 exactly as written above.
- Produces: documentation only.

- [ ] **Step 1: `test_cli.md` findings**

In `docs/project/engine-test-map/test_cli.md`, append after Finding 10 (end of `## Findings`):

```markdown
11. `--before`'s scoped refusal names `unlit runs` where `am` named `agent-manager runs` (design §5)
    (`RR::test_a_before_that_is_no_run_of_the_scope_is_unknown` row `another-projects-run`). None, by design.
12. `runs` takes `now` once in `RunsService`, before the snapshot, where `am` took it inside the snapshot after the
    cursor. Under an injected clock this is the same instant, and one `now` still judges the whole listing
    (`IR::test_one_now_judges_the_whole_listing`). None, by design.
13. `CliError` is defined in `runstore/domain/errors.py` and keeps `am`'s name, because the envelope's `type` is the class
    name (`ER::test_cli_error_and_the_cursor_message`). Flagged for the maintainer.
14. No acceptance test lists a recorded run through the real wiring, because no command writes `runs.db` until
    milestone 5. `XR::test_runs` proves the wiring on the empty and refusal paths, and `RR` and `IR` prove the listing.
    Story S6's outside proof closes it, as it closes Finding 7.
```

- [ ] **Step 2: `test_cli.md` names and abbreviations**

Append these rows to the `## Where each name went` table:

```markdown
| `runs_for` | `RunsService.runs` + `DbRunsReader.read` + `runs_payload` (`application/logic/runs.py`) |
| `_runs_before` | `DbRunsReader` (the cursor: a run id of the scope, then `datetime.fromisoformat`) |
| `HANDLED` (for `runs`) | `RunstoreController.runs`'s refused errors (`CliError` added) |
| `runs` (the command) | `unlit/cli/commands/runs.py` |
| `CliError` | `unlit/modules/runstore/domain/errors.py` |
```

Replace the `Abbreviations:` paragraph under `## Tests` with:

```markdown
Abbreviations: `L` is `tests/modules/runstore/application/logic/test_status.py`;
`R` is `tests/modules/runstore/adapters/test_db_status_reader.py`; `I` is `tests/modules/runstore/application/test_status.py`;
`C` is `tests/cli/commands/test_status.py`; `T` is `tests/cli/test_terminal.py`; `X` is `tests/acceptance/test_status.py`;
`F` is `tests/modules/runstore/adapters/test_local_repo_folders.py`; `ER` is `tests/modules/runstore/domain/test_errors.py`;
`D` is `tests/modules/runstore/adapters/test_runs_database.py`. For `runs`: `LR` is
`tests/modules/runstore/application/logic/test_runs.py`; `RR` is `tests/modules/runstore/adapters/test_db_runs_reader.py`;
`IR` is `tests/modules/runstore/application/test_runs.py`; `CR` is `tests/cli/commands/test_runs.py`; `XR` is
`tests/acceptance/test_runs.py`.
```

- [ ] **Step 3: `test_cli.md` rows**

Replace each row below, matching it by the `am` test name in its first cell, with the row given. 35 rows change. Each
old row says `card 03.2.5.3` in its note.

```markdown
| `test_runs_lists_the_projects_history_newest_first:4927` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project`, `IR::test_runs` | the order and the stored fields; row `project-listing` |
| `test_runs_entries_carry_the_project_id_and_its_repo_dir:4956` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project` | `project` is `RunProject(id, repo_dir)` beside the run's own `repo_dir` |
| `test_runs_on_a_project_that_has_never_been_run_is_ok_and_empty:4972` | reshaped | `IR::test_runs`, `XR::test_runs`, `RR::test_a_folder_lists_only_its_projects_runs` | row `empty-project`; row `empty-project`; row `stranger-folder` |
| `test_runs_agrees_with_status_about_the_most_recent_run:4982` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `IR::test_the_first_run_listed_is_the_one_status_defaults_to` | the status half; the `runs` half: the first entry is the run `status` defaults to, through one controller |
| `test_runs_shows_a_card_runs_card_id_and_a_null_milestone_id:5031` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `card-run` |
| `test_runs_shows_a_milestone_runs_milestone_id_and_a_null_card_id:5043` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `milestone-run` |
| `test_runs_shows_a_story_runs_story_id_its_milestone_id_and_no_card_id:5067` | reshaped | `LR::test_entries_have_exactly_their_keys` | row `story-run` |
| `test_runs_entries_have_exactly_the_old_keys_plus_milestone_id_card_id_story_id_lease_and_progress:5124` | reshaped | `LR::test_entries_have_exactly_their_keys` | the 13 keys, in order |
| `test_runs_never_shows_state_ahead_of_as_of_seq:5184` | reshaped | `RR::test_nothing_committed_after_the_head_is_seen` | a `DbEvents` subclass commits once after `head` |
| `test_runs_reads_every_lease_inside_the_snapshot:5211` | reshaped | `RR::test_every_lease_is_read_inside_the_snapshot` | a `RunQueries` subclass commits once after `list_runs` |
| `test_runs_pages_by_last_run_id_through_equal_start_times:5276` | reshaped | `RR::test_paging` | row `by-last-run-id-through-equal-start-times` |
| `test_runs_limit_beyond_the_listing_returns_it_all_and_the_next_page_is_empty:5291` | reshaped | `RR::test_paging` | rows `limit-beyond-the-listing`, `the-page-after-the-last-run-is-empty` |
| `test_runs_before_without_limit_is_refused_before_the_database_is_opened:5305` | reshaped | `IR::test_runs`, `XR::test_runs` | rows `before-without-limit`: the reader is never asked; nothing is created |
| `test_runs_limit_below_one_is_refused:5328` | reshaped | `IR::test_runs`, `XR::test_runs` | rows `limit-zero`, `limit-negative`; row `limit-zero` |
| `test_runs_before_neither_a_run_id_nor_a_timestamp_is_an_unknown_run:5346` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown`, `IR::test_runs`, `XR::test_runs` | rows `neither-id-nor-timestamp`, `empty-string`; row `unknown-cursor`; row `before-not-a-cursor` |
| `test_runs_before_a_timestamp_lists_runs_started_strictly_before_it:5370` | reshaped | `RR::test_paging` | rows `timestamp-z`, `timestamp-offset`, `timestamp-naive`, `timestamp-date` |
| `test_runs_reads_the_before_cursor_inside_the_snapshot:5383` | reshaped | `RR::test_the_before_cursor_is_read_inside_the_snapshot` | |
| `test_runs_before_a_run_on_a_repo_with_no_project_is_unknown:5415` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown` | row `folder-with-no-project` |
| `test_runs_store_id_is_the_meta_store_id:5434` | reshaped | `RR::test_store_id` | row `is-the-meta-value` |
| `test_runs_store_id_is_stable:5452` | reshaped | `RR::test_store_id` | row `stable` |
| `test_runs_store_id_differs_across_databases:5469` | reshaped | `RR::test_store_id` | row `differs-across-files` |
| `test_runs_reads_store_id_inside_the_snapshot:5482` | reshaped | `RR::test_store_id_is_read_inside_the_transaction_of_the_one_connection` | |
| `test_runs_store_id_on_an_empty_listing:5509` | reshaped | `RR::test_store_id` | row `on-an-empty-listing` |
| `test_runs_shows_a_live_lease:5548` | reshaped | `IR::test_runs` | rows `live-lease-fresh-here`, `live-lease-boundary-30s`, `live-lease-other-host-unprobed`, `live-lease-not-accepting` |
| `test_runs_shows_a_dead_lease_with_its_fields_still_filled:5586` | reshaped | `IR::test_runs`, `LR::test_an_entry_is_the_summary_with_its_lease`, `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease` | rows `dead-lease-stale`, `dead-lease-dead-pid-here`; row `dead-lease-fields-still-filled`; the predicate's answer is shown |
| `test_runs_shows_a_null_lease_for_a_run_with_no_lease_row:5608` | reshaped | `LR::test_an_entry_is_the_summary_with_its_lease`, `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease` | row `no-lease`; a run with no lease row, never asked about |
| `test_runs_lease_is_status_control_lease_without_acquired_at:5623` | reshaped | `L::test_lease_fields_are_the_lease_without_acquired_at`, `LR::test_an_entry_is_the_summary_with_its_lease` | the status half; the `runs` half: rows `live-lease`, `dead-lease-fields-still-filled` |
| `test_runs_lease_has_exactly_the_five_keys_plain_and_pretty:5646` | reshaped | `LR::test_entries_have_exactly_their_keys`, `XR::test_runs` | the five keys; `--pretty` is the same JSON indented (row `pretty`) |
| `test_runs_attaches_each_runs_own_lease_and_reads_the_clock_once:5669` | reshaped | `RR::test_each_run_gets_its_own_lease_and_is_live_is_asked_once_per_lease`, `IR::test_one_now_judges_the_whole_listing`, `IR::test_runs` | each run its own lease; the clock read once; row `one-now-for-the-listing` |
| `test_runs_progress_has_exactly_its_keys_plain_and_pretty:5750` | reshaped | `LR::test_entries_have_exactly_their_keys`, `XR::test_runs` | `progress`' keys and `int` counts; row `pretty` |
| `test_runs_shows_a_fixture_runs_progress:5785` | reshaped | `RR::test_a_projects_runs_newest_first_with_progress_and_project` | in flight, finished, bare |
| `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands:5826` | reshaped | `I::test_status`, `X::test_status`, `IR::test_runs`, `XR::test_runs` | rows `repo-dir-missing` in each |
| `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands:5839` | reshaped | `I::test_status`, `X::test_status`, `IR::test_runs`, `XR::test_runs` | rows `repo-dir-is-a-file` in each |
| `test_readers_never_take_a_lease_or_a_lock:12064` | left | `R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing` | the status and `runs` halves; `logs`: card 03.2.5.5; the dry run: milestone 5 |
| `test_a_detached_card_run_prints_one_envelope_and_leaves_the_lease_to_the_child:15597` | left | | the listing it reads is `RR::test_a_projects_runs_newest_first_with_progress_and_project`'s; the detached run: milestone 5; `events`: card 03.2.5.4 |
```

Run: `grep -c "03.2.5.3" docs/project/engine-test-map/test_cli.md`
Expected: `0`.

- [ ] **Step 4: `test_cli_read_only.md`**

Append to its `## Findings`:

```markdown
3. No acceptance test lists a recorded run through the real wiring; see [test_cli.md, Finding 14](test_cli.md#findings).
```

Replace these 9 rows, matching each by the name in its first cell:

```markdown
| `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing:83` | reshaped | `XR::test_runs`, `RR::test_with_no_database_nothing_is_created` | row `empty-project`; row `scoped` |
| `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing:148` | reshaped | `R::test_a_database_without_a_store_id_reads_none_and_is_not_written`, `RR::test_a_database_without_a_store_id_reads_none_and_is_not_written` | the status half; the `runs` half |
| `test_readers_see_a_run_while_a_writer_holds_a_write_transaction:227` | reshaped | `R::test_a_writer_holding_a_write_transaction_does_not_hide_the_run`, `RR::test_a_writer_holding_a_write_transaction_does_not_hide_the_runs` | the status half; the `runs` half |
| `test_runs_and_status_of_one_repo_never_show_another_repos_run:324` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `RR::test_a_folder_lists_only_its_projects_runs` | the status half; the `runs` half: row `own` (an `a/../a` folder is resolved by `RepoFolders.locate` before the read, as for `status`) |
| `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing:372` | reshaped | `RR::test_a_folder_lists_only_its_projects_runs`, `RR::test_reading_writes_nothing` | row `all-projects`; the writes-nothing half |
| `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist:389` | reshaped | `IR::test_runs`, `XR::test_runs` | row `all-projects-asks-no-folder`; row `all-projects-missing-repo-dir` |
| `test_runs_before_another_repos_run_is_unknown_unless_all_projects:401` | reshaped | `RR::test_a_before_that_is_no_run_of_the_scope_is_unknown`, `RR::test_paging` | row `another-projects-run`; row `another-projects-run-all-projects` |
| `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing:423` | reshaped | `XR::test_runs`, `RR::test_with_no_database_nothing_is_created` | row `all-projects-no-database`; row `all-projects` |
| `test_runs_on_a_newer_machine_database_is_a_store_schema_error:437` | reshaped | `RR::test_a_newer_schema_is_refused_and_left_alone`, `XR::test_runs` | row `newer-runs-db` |
```

Run: `grep -c "03.2.5.3" docs/project/engine-test-map/test_cli_read_only.md`
Expected: `0`.

- [ ] **Step 5: `test_queries.md`**

Change line 81 from `Tests 27, mapped 22, left 5. Added 17.` to `Tests 27, mapped 22, left 5. Added 18.` Append to the
end of `## Added`:

```markdown
- `Q::test_run_cursor_reads_through_a_given_connection`: the cursor and project id from a given connection, which is
  left open and outside a transaction; the client's own file is never created (card `301fb10c`).
```

- [ ] **Step 6: Count the rows and update the README**

Run:
```bash
cd docs/project/engine-test-map
for f in test_cli.md test_cli_read_only.md; do
  total=$(grep -cE '^\| `test_[^|]*:[0-9]+` \|' $f); left=$(grep -cE '^\| `test_[^|]*:[0-9]+` \| left \|' $f)
  echo "$f tests=$total mapped=$((total-left)) left=$left"
done
cd -
```
Expected: `test_cli.md tests=648 mapped=80 left=568` and `test_cli_read_only.md tests=32 mapped=21 left=11`. If the
numbers differ, use the printed ones below and say why in the commit message.

In `docs/project/engine-test-map/README.md`, in the `## Milestone 2: the files mapped` table, replace the three rows
with:

```markdown
| [test_queries.md](test_queries.md) | `tests/store/test_queries.py` | `4f9f6e54`, `301fb10c` | 27 | 22 | 5 | 18 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c` | 648 | 80 | 568 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c` | 32 | 21 | 11 | 0 |
```

After item 128 (`128. As item 123. [test_cli_read_only.md, Finding 2](...)`), insert:

```markdown

**test_cli.md (card `301fb10c`)**

129. `--before`'s scoped refusal names `unlit runs`. None, by design. [test_cli.md, Finding 11](test_cli.md#findings)
130. `runs` reads `now` once in the service, before the snapshot. None, by design.
    [test_cli.md, Finding 12](test_cli.md#findings)
131. `CliError` is defined in `runstore` with `am`'s class name, because the envelope's `type` is the class name.
    Flagged for the maintainer. [test_cli.md, Finding 13](test_cli.md#findings)
132. No acceptance test lists a recorded run through the real wiring. Story S6.
    [test_cli.md, Finding 14](test_cli.md#findings)

**test_cli_read_only.md (card `301fb10c`)**

133. As item 132. [test_cli_read_only.md, Finding 3](test_cli_read_only.md#findings)
```

In `## Not yet brought over`, change the cell `` the read side of `cli.py` (`runs`, `events`, `watch`, `logs`, `backup`) ``
to `` the read side of `cli.py` (`events`, `watch`, `logs`, `backup`) ``.

- [ ] **Step 7: Run every gate**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. These are documentation edits, so this step confirms that nothing else moved.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md \
  docs/project/engine-test-map/test_queries.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: runs rows of test_cli.md and test_cli_read_only.md mapped; run_cursor added (301fb10c)"
```

---

## Self-review against the spec

**Spec coverage.**
- B1 → Task 1, Steps 1 and 4 (`Q` 1).
- B2 → Task 1, Steps 2 and 5 (`ER` 2).
- B3 → Task 2, Step 4.
- B4 → Task 3: steps 1-6 of B4 in `_read`/`_start`. The connection closed on every path is `RR` 19 and the
  `_Watched` assertion in `RR` 9. Writing nothing is `RR` 10, 11, 21. Errors propagating is `RR` 12 and `RR` 19
  `a-reader-raises`.
- B5 → Task 2, Step 5 (`LR` 3-5).
- B6 → Task 4, Steps 7-10 (`IR` 22-23).
- B7 → Task 5, Step 5 (`CR` 24, plus the usage-error test).
- B8 → Task 4, Step 11 (`_runstore`) and Task 5, Step 6 (`_cli`).
- B9 → `XR` 25-26.
- The test maps → Task 6, which carries Findings 1-4, the names, the abbreviations, the 35 + 9 rows, `test_queries.md`
  `## Added`, and the README counts and index.

**Placeholder scan.** Every code step shows the full code. Every map row is written out.

**Type consistency.** These names are spelled the same in every task: `RunsRead(as_of_seq, store_id, entries)`,
`RunsEntry(summary, lease, live)`, `DbRunsReader.read(project, limit, before, is_live)`,
`RunsReader.read(project, limit, before, is_live)`, `FakeRunsReader.read(project, limit, before, is_live)`,
`RunsService.runs(repo_dir, all_projects, limit, before)`, `ListRuns(repo_dir, all_projects, limit, before)`,
`RunsShown(data)`, `RunsRefused(kind, message)`, `controller(reader, folders, processes, runs_reader, clock)`,
`ListedRun(summary, project, lease)` and `UnknownRunError(run_id, root, *, cursor=False)`.

**Review Focus.** Each of the five lines names the test that pins it and the task that owns that test.
<!-- task-pipeline: validated -->
