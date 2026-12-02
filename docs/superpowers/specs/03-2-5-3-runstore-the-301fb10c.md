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
