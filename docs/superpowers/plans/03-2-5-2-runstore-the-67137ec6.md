# 03.2.5.2 runstore: the `status` command — spec

Card `67137ec6`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.1 (`599ac420`,
`load_run` and the rebuild through the store) and on the readers of story S3 (`RunQueries`, `RunReplay`, `DbEvents`,
`DbLeases`, `DbProjects`, `RunsDatabase`), all done. Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`; `cli.py` is `src/agent_manager/cli.py`; `test_cli.py` is `tests/test_cli.py`;
`read_only.py` is `tests/test_cli_read_only.py`). Never edited, imported or installed.

This is the first card that names `test_cli.py` and `test_cli_read_only.py`, so it creates both maps, with a row for
every test of each file (648 and 32). Siblings that name the same files: 03.2.5.3 `runs` (`301fb10c`), 03.2.5.4
`events` (`957604eb`), 03.2.5.5 `logs` (`d47a4cd8`), 03.2.5.6 `watch` (`81e48b56`), 03.2.5.7 `backup` (`c9e05028`).

## Intent

`unlit status [RUN_ID] [--repo-dir PATH] [--pretty]` comes over from `am status` (`cli.py:2502-2527`), doing what it
does, printing what it prints, exiting as it exits. With it come:

1. **`status_rows`** (`cli.py:241-279`), **`RUN_IDENTITY`** (`cli.py:224-239`), **`status_payload`**
   (`cli.py:379-407`), **`control_view`** and **`_lease_fields`** (`cli.py:281-327`), **`integrity_view`**
   (`cli.py:330-376`): the payload's shape, as pure rules.
2. **`status_for`** (`cli.py:2416-2499`) with **`_project_run`** (`cli.py:2398-2413`): every read in one snapshot on one
   connection, then the payload.
3. **`resolve_repo_dir`**, **`RepoDirError`**, **`UnknownRunError`** (`am:src/agent_manager/runs.py:41-60, 94-107`),
   and from `HANDLED` (`cli.py:1567-1580`) the refusals `status` can meet.
4. **`render`**, **`ok_envelope`**, **`error_envelope`** (`cli.py:198-218`) and `EXIT_ERROR = 3` (`cli.py:108`): the
   engine's envelope as `am` prints it.

This is the first use case of `runstore`: the card creates the module's controller, contract, first service, first
logic file and first ports, and wires them in `bootstrap/`.

## Inherited constraints

| Constraint | Source |
|---|---|
| `status` is one of the eleven commands, at the top level, same name and options as in `am` | design §5 l. 97-98; §4 l. 86-87; card |
| `runstore` takes the read sides of `cli` (`status` among them); its database is `runs.db`, beside `unlit.db` | design §6 l. 144; card |
| Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §1 l. 18-20; §6 l. 161-162; card |
| The engine speaks as `unlit`: `am`'s own name in text a person sees becomes `unlit`; no other word changes | design §5 l. 112-116; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen | design §3 l. 66-68; card |
| A port lands in the card whose own application code first uses it; every port of this card is used by `StatusService` | card |
| `pydantic` only where the profile allows it (not in `adapters/`, not in `application/`); `pygents`, `grafo` unused | design §3 l. 57-59, §6 l. 152-154; card; `xarch where` |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened | design §3 l. 60; card |
| Tests reshaped into this repository's tiers; no private names; nothing skipped or xfailed; no wall-clock assertion (the clock is injected) | design §7 l. 177-181; card |
| The test map: every `am` test of the two files, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen; the outside proof (a recording's events loaded, `status` compared) is story S6's | design §7 l. 172, 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end | design §3 l. 54-56; card |

## Placement (each checked with `uv run xarch where`; run it again before creating a file)

| What | Goes to | Its test (tier) |
|---|---|---|
| `ShowStatus`, `StatusShown`, `StatusRefused`, `StatusResult` | `unlit/modules/runstore/contract/__init__.py` (+ `commands.py`, `results.py` as `profile` does) | through `I` |
| `RunstoreController.status` | `unlit/modules/runstore/application/controller.py` | `I` (integration) |
| `StatusService.status` | `unlit/modules/runstore/application/services/status_service.py` | `I` |
| `RUN_IDENTITY`, `status_rows`, `control_view`, `integrity_view`, `status_payload` | `unlit/modules/runstore/application/logic/status.py` | `L` (unit) |
| `StatusReader` port | `unlit/modules/runstore/application/ports/status_reader.py` | through `I` |
| `RepoFolders` port | `unlit/modules/runstore/application/ports/repo_folders.py` | through `I` |
| `Processes` port | `unlit/modules/runstore/application/ports/processes.py` | through `I` |
| `StatusRead`, `EventCheck` (values) | `unlit/modules/runstore/domain/status_read.py` | through `L`, `R`, `I` |
| `UnknownRunError`, `RepoDirError` | `unlit/modules/runstore/domain/errors.py` (modified) | `tests/modules/runstore/domain/test_errors.py` (unit) |
| `DbStatusReader` | `unlit/modules/runstore/adapters/db_status_reader.py` | `R` = `tests/modules/runstore/adapters/test_db_status_reader.py` (unit) |
| `LocalRepoFolders` | `unlit/modules/runstore/adapters/local_repo_folders.py` | `tests/modules/runstore/adapters/test_local_repo_folders.py` (unit) |
| `connection=` on seven readers | `db_events.py`, `run_queries.py`, `db_leases.py`, `db_projects.py` (modified) | their existing test files (unit) |
| `LocalFiles.expand_user` | `unlit/infra/files.py` (modified) | none of its own (`infra/` is tested through adapters): `LocalRepoFolders`' test |
| `engine_show`, `engine_fail`, `EXIT_ERROR` | `unlit/cli/terminal.py` (modified) | `T` = `tests/cli/test_terminal.py` (unit) |
| the `status` command and `register(cli)` | `unlit/cli/commands/status.py` | `C` = `tests/cli/commands/test_status.py` (rendering) |
| `runstore_controller(ctx)` | `unlit/cli/dependencies.py` (modified) | through `C` |
| `_runstore(...)`, `App.runstore`, `App.run_store`, `status_commands.register(cli)` | `unlit/bootstrap/app.py`; `main.py` closes `app.run_store` | `X` = `tests/acceptance/test_status.py` |
| fakes | `tests/fakes/fake_status_reader.py`, `fake_repo_folders.py`, `fake_processes.py` (`fake_clock.py` exists) | — |
| CLI harness | `tests/cli/conftest.py`: `status_commands.register(cli)` and a `runstore` attribute on `_Obj` | — |

Why the payload is built from a plain tree: the `Run` records live in `runs` (`unlit/modules/runs/domain/published.py`,
re-exported by `runs.contract`). `runstore`'s `application/` and `domain/` may not import another module's `contract/`;
its `adapters/` may. So `DbStatusReader` loads the `Run` and hands the application `run.model_dump()` — exactly the
dict `am`'s `status_payload` starts from (`tree = run.model_dump()`, `cli.py:394`) — and runs `RunReplay.diverging`
itself. `application/logic/status.py` works over that dict. Nothing goes to `kernel/`.

## Behaviour

### B1. Seven readers take a connection

`DbEvents.head`, `RunQueries.list_runs`, `RunQueries.latest_run_id`, `RunQueries.run_project_id`, `DbProjects.lookup`,
`DbLeases.read_lease`, `DbLeases.held_claims`, `DbLeases.control_requests` each gain a keyword-only
`connection: sqlite3.Connection | None = None` (eight methods, seven readers plus `list_runs`, which `latest_run_id`
passes it to). With it given the query runs on it: the client's connection is not opened, and the given one is neither
committed, rolled back nor closed. Without it, each behaves exactly as today and every existing test passes unchanged.
The shape is `run_lines` and `load_run`'s (card 03.2.5.1 B1); `DbProjects` gains the `_reading` helper the others have.

### B2. `LocalFiles.expand_user(path) -> Path` and `LocalRepoFolders`

`expand_user` is `path.expanduser()`: a leading `~` or `~user` becomes that home folder; any other path is returned as
it is. `RepoFolders.resolve(path: Path) -> tuple[Path, bool]` (`LocalRepoFolders`, over `LocalFiles`): `path` with `~`
expanded, made absolute against the current folder, symlinks followed and `..` collapsed (`real_path(expand_user(path))`),
and whether a folder exists there (`is_folder`). A file, or nothing, is `False`. Reads nothing else; creates nothing.

### B3. `StatusReader.read(run_id, project, is_live) -> StatusRead` (`DbStatusReader`)

```python
class StatusReader(Protocol):
    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead: ...
```

`project` is an already resolved folder, or `None` for the machine-wide lookup. `DbStatusReader(database: RunsDatabase,
queries: RunQueries, events: DbEvents, leases: DbLeases, projects: DbProjects, replay: RunReplay)` opens one connection
with `database.open_db_for_reading()` and, inside one `read_snapshot` on it, in this order (`cli.py:2452-2497`):

1. `as_of_seq = events.head(connection=c)`; `store_id = database.store_id(c)` (called on the instance, so a subclass
   can observe it).
2. `wanted = run_id`; when `None`: `wanted = queries.latest_run_id(project_id=projects.lookup(project, connection=c),
   connection=c)`; when that is `None`, return `StatusRead(as_of_seq, store_id, run_id=None, tree=None)`.
3. `run = queries.load_run(wanted, connection=c)`; when `project` is given and `run` is not `None`, `run` counts only if
   `queries.run_project_id(wanted, connection=c) == projects.lookup(project, connection=c)` (a folder with no
   `projects` row knows no run: `None != id`). No run: return `StatusRead(as_of_seq, store_id, run_id=wanted,
   tree=None)`.
4. `lease = leases.read_lease(wanted, connection=c)`; `live = lease is not None and is_live(lease)` (`is_live` called at
   most once, never without a lease).
5. `claims`: the keys of `leases.held_claims(wanted, lease.token, connection=c)`, in key order, when `live`; else `()`.
6. `requests = leases.control_requests(wanted, connection=c)`: every lease's rows, in `seq` order.
7. `events`: when `live`, `EventCheck("live")` and no event is read. Otherwise `lines = events.run_lines(wanted,
   connection=c)`; `[]` gives `EventCheck("no_events")`; else `EventCheck("compared", mismatches=tuple(replay.diverging(lines,
   run)))`. A `JournalError` or a `ValueError` (a record's `ValidationError`) from `run_lines` or `diverging` gives
   `EventCheck("unreadable", error=str(error))`.
8. Returns `StatusRead(as_of_seq, store_id, wanted, run.model_dump(), lease, live, claims, requests, events)`.

The connection is closed on every path: a return, a raise from any step, a raise from `open_db_for_reading` itself (it
closes its own). Errors not caught in step 7 propagate unchanged: `StoreSchemaError`, `StoreBusyError`, a record's
`ValidationError` from `load_run`, `sqlite3` errors. Nothing is written: no row, no `meta` row, no file, no folder. With
no `runs.db`, the in-memory database answers (`head` 0, `store_id` `None`, no run) and nothing is created on disk.

### B4. The values (`domain/status_read.py`)

```python
@dataclass(frozen=True)
class EventCheck:
    state: Literal["live", "no_events", "unreadable", "compared"]
    error: str | None = None
    mismatches: tuple[Mismatch, ...] = ()

@dataclass(frozen=True)
class StatusRead:
    as_of_seq: int
    store_id: str | None
    run_id: str | None
    tree: dict[str, object] | None
    lease: LeaseRow | None = None
    live: bool = False
    claims: tuple[str, ...] = ()
    requests: tuple[ControlRow, ...] = ()
    events: EventCheck | None = None
```

### B5. The errors (`domain/errors.py`, `RuntimeError`s as `am`'s `CliError`)

| Raised as | Message (`am` text, `agent-manager` → `unlit`) |
|---|---|
| `UnknownRunError(None, root)` | `no run has been recorded for {root}, so there is no most recent run to report on; pass a run id or start one with \`run --card\`` |
| `UnknownRunError(run_id, root)` | `run {run_id!r} is not in the projection for {root} (\`unlit runs\` lists the ones that are)` |
| `UnknownRunError(run_id, None)` | `run {run_id!r} is not in the projection (\`unlit runs --all-projects\` lists the ones that are)` |
| `RepoDirError(given, resolved)` | `--repo-dir {str(given)!r} is not a directory (resolved to {resolved})` |

`am` wrote `agent-manager runs` in two of these; design §5 l. 112-116 makes them `unlit runs`. That is the only text
this card changes.

### B6. The logic (`application/logic/status.py`, over the tree dict)

- `RUN_IDENTITY = ("id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at")`.
- `status_rows(tree) -> list[dict[str, object]]`: for each story, subtask, phase in tree order, one row per attempt
  `{"story": story.card_id, "subtask": subtask.card_id, "phase": phase.name, "attempt": attempt.n, "state":
  attempt.status}`, or, for a phase with no attempts, one row with `"attempt": None, "state": phase.status`. A run with no
  stories, or with stories but no phases, has no rows.
- `control_view(lease, live, requests, claims) -> dict`: `{"lease": None | {"pid", "host", "heartbeat_at" (ISO),
  "accepting", "live", "acquired_at" (ISO)}, "requests": [{"command", "requested_at" (ISO), "handled_at" (ISO or
  None)}...], "claims": [...]}`. `_lease_fields` (the five fields without `acquired_at`) is kept as its own function
  (`lease_fields(lease, live)`), because card 03.2.5.3 shows exactly those five in `runs`.
- `integrity_view(check) -> dict`: always `checked`, `reason`, `mismatches`: `live` → `False, "lease is live", []`;
  `no_events` → `False, "no events", []`; `unreadable` → `False, f"events unreadable: {error}", []`; `compared` →
  `True, None, [asdict(m) for m in mismatches]`.
- `status_payload(read) -> dict[str, object]`: keys `run` (the seven `RUN_IDENTITY` values from the tree plus
  `story_id` = `tree["config"]["story_id"]`; no `config`), `stories` (the tree's, as dumped), `rows`, `control`,
  `warnings` (`[tree["config"]["isolation_warning"]]`, or `[]` when it is `None`), `integrity`, `as_of_seq`,
  `store_id`. Values keep their `Path` and `datetime` objects: the renderer stringifies them (`cli.py:388-392`).

### B7. The service and the controller

`StatusService(reader: StatusReader, folders: RepoFolders, clock: Clock, processes: Processes)`;
`status(run_id: str | None, repo_dir: Path | None) -> dict[str, object]` (`cli.py:2449-2451`):

1. Machine-wide when `run_id` is given and `repo_dir` is not: `root = None`, and `folders` is never asked (the current
   folder plays no part). Otherwise `given = repo_dir or Path(".")`; `resolved, is_folder = folders.resolve(given)`;
   not a folder: `RepoDirError(given, resolved)`, before anything is read. `root = resolved`.
2. `now = clock.now()`, `here = processes.host()`; `is_live(lease) = lease.is_live(now=now, here=here,
   pid_alive=lease.host == here and processes.alive(lease.pid))` (the pid is probed only for a lease of this host).
3. `read = reader.read(run_id, root, is_live)`; `read.run_id is None` → `UnknownRunError(None, root)`; `read.tree is
   None` → `UnknownRunError(read.run_id, root)`.
4. Returns `status_payload(read)`.

`RunstoreController(status: StatusService)`; `status(cmd: ShowStatus) -> StatusResult`: the payload as
`StatusShown(data)`; `UnknownRunError`, `RepoDirError`, `StoreSchemaError`, `StoreBusyError`, `CorruptJournalError`
and `ValueError` (a record's `ValidationError` among them) as `StatusRefused(kind=type(error).__name__,
message=str(error))` — the members of `am`'s `HANDLED` that `status` can meet. Anything else propagates, as in `am`.

Contract: `ShowStatus(run_id: str | None, repo_dir: Path | None)`; `StatusShown(data: dict[str, object])`;
`StatusRefused(kind: str, message: str)`; `StatusResult = StatusShown | StatusRefused`.

### B8. The envelope and the command

`cli/terminal.py` gains `EXIT_ERROR = 3` and:

- `engine_show(data, *, pretty)`: prints `{"ok": true, "data": data}` as `json.dumps(..., separators=(",", ":"),
  sort_keys=True, default=str)` (one line), or under `pretty` `json.dumps(..., indent=2, sort_keys=True,
  default=str)`. Returns.
- `engine_fail(kind, message, *, pretty) -> NoReturn`: prints `{"ok": false, "error": {"type": kind, "message":
  message}}` the same way, then exits with `EXIT_ERROR`.

These are `am`'s `render` (`cli.py:208-218`); the board's `show`/`fail`/`render`/`refuse` are untouched (they print
differently and exit 1). The later read commands reuse the two.

`unlit/cli/commands/status.py`: the command `status`, registered at the top level by `register(cli)` (called at the end
of `bootstrap/app.py`'s `_cli()` and in `tests/cli/conftest.py`), with `am`'s argument, options, help strings and
docstring unchanged (`cli.py:2502-2520`; none names `am`): `RUN_ID` (`typer.Argument(None, metavar="[RUN_ID]",
help="The run to report on. Defaults to the most recent.")`), `--repo-dir` (`Path | None`, its two-sentence help),
`--pretty` (`"Indent the JSON envelope."`), the docstring `Report one run as story / subtask / phase / attempt / state.`
and its three-line paragraph. Its body: `match runstore_controller(ctx).status(ShowStatus(run_id, repo_dir))`;
`StatusShown(data)` → `engine_show(data, pretty=pretty)`; `StatusRefused(kind, message)` → `engine_fail(kind, message,
pretty=pretty)`. The path is passed as typed: no resolving in `cli/`.

### B9. The wiring

`bootstrap/app.py`: `_runstore(*, settings, files, clock, ids) -> tuple[RunstoreController, SqliteClient]` builds
`run_store = SqliteClient(StoreLayout(settings.data_dir).db_path, ())`, `RunsDatabase(that path, ids)`, the five
readers over `run_store`, `RunReplay()`, `DbStatusReader`, `LocalRepoFolders(files)`, `StatusService(reader=...,
folders=..., clock=clock, processes=LocalProcesses())`, `RunstoreController(status=...)`. `App` gains `runstore:
RunstoreController` and `run_store: SqliteClient`; `main.py` closes `app.run_store` beside `app.store` in its
`finally`. Building the app opens no file; `status` never calls `run_store.connect()`, so neither `runs.db` nor
`unlit.db` is created by it.

### B10. What the command shows, end to end

| Given | `unlit status ...` | Output | Exit |
|---|---|---|---|
| a run of `--repo-dir`'s project | `RUN_ID --repo-dir D` | `ok: true`, the payload (8 keys) | 0 |
| runs of the project | `--repo-dir D` | the project's most recent run (`list_runs`' head) | 0 |
| a run of any project, even one whose `projects` row is gone | `RUN_ID` | that run; the current folder plays no part | 0 |
| no `RUN_ID`, no `--repo-dir` | (none) | the current folder's most recent run | 0 |
| a run of another project, or none | `RUN_ID --repo-dir D` | `UnknownRunError`, scoped text naming the resolved `D` | 3 |
| no run of the project | `--repo-dir D` | `UnknownRunError`, `no run has been recorded for <D> ...` | 3 |
| no such run anywhere | `RUN_ID` | `UnknownRunError`, machine-wide text | 3 |
| `D` missing or a file | `[RUN_ID] --repo-dir D` | `RepoDirError` naming `D` and what it resolved to | 3 |
| `runs.db` of a newer schema | any | `StoreSchemaError` naming `runs.db`; file unchanged | 3 |
| a projection row the records refuse | `RUN_ID ...` | `ValidationError` | 3 |
| any of the above | `--pretty` | the same envelope, indented by 2, keys sorted | same |

In every row nothing is written: no row, no file, no folder; with no `runs.db`, none is created. An error envelope never
carries `as_of_seq` or `store_id`. The payload reflects every event up to `as_of_seq` and none after; a lease's `live`
and the claims and integrity it gates are judged at read time against the injected clock.

## Tests

`L` = `tests/modules/runstore/application/logic/test_status.py`; `R` = `tests/modules/runstore/adapters/test_db_status_reader.py`;
`I` = `tests/modules/runstore/application/test_status.py` (with `helpers.py` building the controller over the fakes, as
`tests/modules/profile/application/` does); `C` = `tests/cli/commands/test_status.py`; `T` = `tests/cli/test_terminal.py`;
`X` = `tests/acceptance/test_status.py`; `E`, `Q`, `LS`, `P` = `test_db_events.py`, `test_run_queries.py`,
`test_db_leases.py`, `test_db_projects.py`; `F` = `test_local_repo_folders.py`; `ER` = `tests/modules/runstore/domain/test_errors.py`.
Rules for all: no private name, no monkeypatching of a product module (`am`'s monkeypatched spies become collaborator
subclasses handed to `DbStatusReader`, as card 03.2.5.1 did); no wall-clock assertion; nothing skipped; rows of one
shape are one parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `L` | unit | pure functions; trees are hand-written dicts; no I/O, no fakes |
| `ER`, `F`, `R`, `E`, `Q`, `LS`, `P` | unit | `xarch where` gives `domain/` and `adapters/` tests this tier; `R` and the readers touch only real SQLite under `tmp_path`, `F` only folders under `tmp_path` |
| `I` | integration | one use case through the real controller, its ports faked; one `given`/`when`/`then` table, a row per path with an `id` |
| `C` | rendering | a fake controller injected; asserts the printed output only |
| `T` | unit | as its existing tests |
| `X` | acceptance | the app built by `bootstrap/`, one command, the parsed output and the exit code; seeds only files in `tmp_path` |

### `E`, `Q`, `LS`, `P`: the readers (B1)

1. One parametrized test per file, `test_<method>_reads_through_a_given_connection`, the shape of
   `test_db_leases.py::test_pending_controls_reads_through_a_given_connection`: rows planted in file `b`; the reader over
   a client of file `a`, given a connection to `b`, returns `b`'s answer; the connection is still open and not in a
   transaction; folder `a` does not exist. Rows: `head`; `list_runs`, `latest_run_id`, `run_project_id`; `lookup`;
   `read_lease`, `held_claims`, `control_requests`.

### `F`, `ER`

2. `F::test_resolve_names_the_real_folder_and_whether_it_is_one`, rows `absolute`, `relative` (`monkeypatch.chdir`),
   `home` (`~/a` with `HOME` set to `tmp_path`), `dotdot` (`a/../a`), `symlink`, `missing` (resolved path, `False`),
   `file` (`False`). Nothing is created.
3. `ER::test_unknown_run_and_repo_dir_messages`, rows for the four messages of B5, exact text.

### `L`: the payload (B6)

4. `test_status_rows_follow_the_tree` rows: `one-per-attempt-in-tree-order` (`test_cli.py:173`), `phase-without-attempts`
   (`:257`), `no-stories` (`:296`), `no-phases` (`:4874`, rows `[]`), `stopped-run-verbatim` (`:8479`).
5. `test_the_header_is_the_runs_identity_plus_story_id` (`:350`, `:365`, `:5089`, `:8479`): keys exactly the seven plus
   `story_id`; no `config`; `story_id` from the config, `None` for a card run.
6. `test_warnings_list_a_recorded_isolation_warning_or_are_empty` (`:383`, `:396`, `:5109`).
7. `test_control_view_shapes_the_lease_requests_and_claims`: rows `no-lease` (`:10799`), `live`, `stale` (`:10831`'s
   shape, ISO strings, requests in the given order, `handled_at` `None`), `claims`; and `lease_fields` is the lease
   without `acquired_at` (`:5623`'s status half).
8. `test_integrity_view_has_three_keys_for_every_check`: rows `live`, `no-events`, `unreadable`, `compared-clean`,
   `compared-foreign` (`asdict` of a `Mismatch`).
9. `test_the_payload_has_eight_keys_and_survives_json_with_its_paths` (`:300`, `:4654`'s key set): `json.dumps(payload,
   default=str)` holds the `Path` and `datetime` as `str()` gives them.

### `R`: one snapshot on one connection (B3)

Helpers: record runs with `DbRunStore.open` as `test_db_run_store.py` does (`_record(tmp_path, run_id, repo, *,
started_at, status, with_phases, story_id, isolation_warning)`), `_reader(tmp_path, **subclasses)`, `_tables`, `_files`,
`_plant_lease`, `_plant_control`, `_plant_event`, `_plant_raw`, `_hand_edit_run_status`. `ALIVE = lambda lease: True`,
`DEAD = lambda lease: False`, and a `_Calls` predicate recording what it was asked.

10. `test_a_run_reads_as_its_dumped_tree_at_the_events_head` (`:4538`, `:4654`, `:4681`, `:15467`): `tree ==
    load_run(...).model_dump()`; `as_of_seq == head > 0`; `store_id` is the 32-hex `meta` value.
11. `test_the_default_run_is_the_projects_most_recent` (`:4562`, `read_only.py:324`, `:4982` status half): another
    project's newer run is not chosen.
12. `test_a_project_sees_only_its_own_runs`, rows `own` (found), `other-projects-run` (`run_id` set, `tree` `None`),
    `stranger-folder` (no `projects` row), `no-such-run`, `machine-wide-finds-any` (`read_only.py:540`, `:563`),
    `machine-wide-without-a-projects-row` (`read_only.py:703`) — `read_only.py:262`, `:351` status row.
13. `test_with_no_database_nothing_is_created`, rows `latest` and `by-id`, both `project` and machine-wide: no run,
    `as_of_seq` 0, `store_id` `None`, `_files(tmp_path)` unchanged (`read_only.py:105`, `:120`, `:578`).
14. `test_a_database_without_a_store_id_reads_none_and_is_not_written` (`read_only.py:148` status half): bytes unchanged.
15. `test_a_newer_schema_is_refused_and_left_alone`: `StoreSchemaError` naming the path; bytes unchanged.
16. `test_nothing_committed_after_the_head_is_seen` (`:4756`): a `DbEvents` subclass whose `head` returns and then,
    once, commits on another store a run status change, a phase and a lease; that read shows the state before, `lease`
    `None`, the same `events`; the next read shows the new state with a larger `as_of_seq`.
17. `test_the_default_run_is_chosen_inside_the_snapshot` (`:4805`): the same subclass records a newer run; that read
    reports the older; the next the newer.
18. `test_one_connection_is_opened_and_store_id_is_read_inside_its_transaction` (`:4729`): a `RunsDatabase` subclass
    noting what `open_db_for_reading` returned and `(connection, in_transaction)` at `store_id`.
19. `test_the_connection_is_closed_on_every_path` (`:4840`): rows `found`, `no-latest`, `unknown`, `a-reader-raises` (a
    `RunQueries` subclass raising in `load_run`): afterwards `connection.execute` raises `ProgrammingError`.
20. `test_a_writer_holding_a_write_transaction_does_not_hide_the_run` (`read_only.py:227` status half): uncommitted
    `UPDATE` under `BEGIN IMMEDIATE` on another connection; the read shows the committed status.
21. `test_store_id_is_stable_in_one_file_and_differs_across_files` (`:4699`, `:4716`).
22. `test_the_lease_requests_and_claims_are_read_as_stored` (`:10831`, `:12044`): rows `no-lease` (predicate never
    called), `live` (claims in key order, called once with the lease row), `stale` (claims `()`); requests of every
    lease in `seq` order.
23. `test_the_events_are_checked_unless_the_lease_is_live`, rows: `clean` (`:15380`), `hand-edited-cancelled`
    (`:15410`, one `foreign` run mismatch), `no-events` (`:15446`), `payload-not-json` (`:15480`, error names `run_seq
    <n>` and `not JSON`), `no-run-upsert` (`:15498`, exact `am` text), `validation-error` (`:15521`, `validation error`
    in the text), `other-kind-skipped` (`:15537`), `live` (`:15562`, `:15577`: a `DbEvents` subclass whose `run_lines`
    raises `AssertionError` is never reached), `stale` (`:15562`).
24. `test_reading_writes_nothing` (`:15429`, `:12064` status half, `read_only.py:351` status row): after reads that found a
    mismatch, a lease and claims, `_tables` and `_files` are unchanged; no `runs/` folder, no journal file.
25. `test_a_projection_the_records_refuse_raises_and_closes`: `runs.status = 'bogus'` by hand; `ValueError`; the
    connection closed.

### `I`: the use case (B5, B7)

26. `test_status`, one table. `given`: the fake reader's runs and lease, the fake folders, the fake host and live pids,
    the clock; `when`: `ShowStatus(...)`; `then`: the `Result`. Rows (each `then` a full `StatusShown` payload or a
    `StatusRefused` with the exact text):
    `by-id-in-project` (`:4538`, `:15380`), `latest-of-project` (`:4562`, `:10807`), `machine-wide-asks-no-folder`
    (fake folders answer every path "not a folder"; `read_only.py:540`, `:563`, `:703`), `no-id-no-folder-is-the-current-folder`
    (folders asked for `.`; `read_only.py:653`), `died-before-first-phase` (`:4874`), `story-run` (`:5089`),
    `isolation-warning` (`:5109`), `live-local-lease` (`:10831` live, `:12044` live, `:15562` live),
    `stale-lease-claims-hidden` (`:12044` stale, `:15562` stale), `fresh-lease-of-another-host-is-live-without-a-probe`,
    `heartbeat-exactly-30s-is-live`, `unknown-in-project` (`:4582`, `read_only.py:666` own/other),
    `no-run-in-project` (`:4599`), `unknown-machine-wide` (`read_only.py:578`), `repo-dir-missing`
    (`:5826` status half), `repo-dir-is-a-file` (`:5839` status half), `repo-dir-refused-even-with-a-run-id`
    (`read_only.py:689`), `store-schema` / `store-busy` / `corrupt-journal` / `validation` (the fake reader raises;
    `kind` is the class name).
27. The fakes: `FakeStatusReader(runs, *, as_of_seq, store_id, raises=None)`, each run `(run_id, project, tree, lease,
    claims, requests, events)`, latest per project the last given; it applies B3 steps 2-7 over those (including
    calling `is_live` once, only with a lease, and returning `EventCheck("live")` when it answers `True`).
    `FakeRepoFolders(folders: dict[Path, Path], real: set[Path])`; `FakeProcesses(host, alive: set[int])`.

### `C`, `T`: rendering (B8)

28. `C::test_status_renders_the_controllers_answer`, rows `shown` (one line, compact, sorted, a `Path` and a `datetime`
    as `str()`), `shown-pretty` (indent 2), `refused`, `refused-pretty`; the fake controller's answer echoes the
    `ShowStatus` it got (`run_id`, `repo_dir`), so the output proves `RUN_ID` and `--repo-dir` reach it unresolved.
29. `T`: `test_engine_show_prints_am_s_envelope` (compact/indented, `sort_keys`, `default=str`, `ensure_ascii`);
    `test_engine_fail_prints_the_error_envelope_and_exits_with_3`.

### `X`: through the wiring (B9, B10)

30. `test_status`, a table over an empty data folder (`settings.data_dir` tree compared before and after, and neither
    `runs.db` nor `unlit.db` created): `unknown-in-project` (exit 3, exact scoped text with the resolved folder;
    `read_only.py:105`), `no-run-in-project` (`read_only.py:120`), `unknown-machine-wide` (`read_only.py:578`),
    `no-arguments-from-an-empty-folder` (`chdir`; text names the resolved cwd; `read_only.py:653`),
    `relative-repo-dir` and `home-repo-dir` (`a`, `~/a` with `HOME` set; the text names `a`'s real path;
    `read_only.py:666`), `repo-dir-missing`, `repo-dir-is-a-file`, `repo-dir-missing-with-run-id` (`RepoDirError`;
    `:5826`, `:5839`, `read_only.py:689`), `pretty` (`read_only.py:729`, `:4906`: indented, same JSON), and
    `newer-runs-db` (a `runs.db` the test writes with `PRAGMA user_version = 1000`: `StoreSchemaError` naming
    `<data>/runs.db`, bytes unchanged). Every error output is `{"ok", "error"}` only (`:4840`).
31. `test_status_help_is_am_s_with_unlit`: `unlit status --help` shows the docstring, `[RUN_ID]`, the three option helps;
    `unlit --help` lists `status`; neither shows `am ` or `agent-manager`.

## The test maps

### `test_cli.md` (new, 648 rows) and `test_cli_read_only.md` (new, 32 rows)

Layout per `docs/project/engine-test-map/README.md`: `Source:` line (`am` path, card `67137ec6`), `## Findings`,
`## Where each name went`, `## Tests` (`am test | verdict | unlit test | note`). Count test functions with `ast` (a
`def test_` inside a string does not count). Every row names the `am` test as `name:line`.

The 45 rows of this card in `test_cli.md`: `:173`, `:257`, `:296`, `:300`, `:350`, `:365`, `:383`, `:396`, `:4538`,
`:4562`, `:4582`, `:4599`, `:4654`, `:4681`, `:4699`, `:4716`, `:4729`, `:4756`, `:4805`, `:4840`, `:4874`, `:4906`,
`:5089`, `:5109`, `:8479`, `:10799`, `:10807`, `:10831`, `:12044`, `:15380`, `:15410`, `:15429`, `:15446`, `:15467`,
`:15480`, `:15498`, `:15521`, `:15537`, `:15562`, `:15577` (`reshaped` or `moved` to the tests named above), and the
shared `:4982`, `:5623`, `:5826`, `:5839`, `:12064`, which are `left` naming this card's tests for the status half, note
"the `runs` half: card 03.2.5.3" (`:12064` adds "`logs`: card 03.2.5.5; the dry run: milestone 5").

The rows of this card in `test_cli_read_only.md`: `:105`, `:120`, `:262`, `:540`, `:563`, `:578`, `:653`, `:666`,
`:689`, `:703`, `:729` mapped; `:148`, `:227`, `:324` `left` naming the status tests, "the `runs` half: card 03.2.5.3";
`:351` `left` naming its status row, "`logs`: card 03.2.5.5; `resume`, `reset`, `cancel`, `pause`: milestone 5";
`:477`, `:634` `left`, "`migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100)"; `:496`, `:513`
`left`, "`export` is not brought over".

Every other row is `left`, the note naming who brings it: `card 03.2.5.3` (`runs`), `card 03.2.5.4` (`events`), `card
03.2.5.5` (`logs`), `card 03.2.5.6` (`watch`), `card 03.2.5.7` (`backup`), `milestone 3` / `milestone 4` (code of
`harness` / `steps`, `runtime`, `workflow`), `milestone 5` (`run`, `resume`, `pause`, `cancel`, `reset`, `orchestrate`,
`runs.py`), or "not brought over" (`export`, `migrate`). Decide each by the command or the `cli`/`runs` function the
test drives; a test driving several names each. `read_only.py:251` (a writer creates the database): map it to the
`test_runs_database.py` test that proves `open_db` creates the file, if one does, else `left`, milestone 5.

`## Where each name went`: `status_rows`, `status_payload`, `RUN_IDENTITY`, `control_view`, `_lease_fields` →
`application/logic/status.py` (`lease_fields` public); `integrity_view` → split: the reading in `DbStatusReader`, the
sentences in `integrity_view`; `status_for`, `_project_run` → `StatusService.status` + `DbStatusReader.read`;
`resolve_repo_dir` → `StatusService` + `LocalRepoFolders`; `UnknownRunError`, `RepoDirError` → `runstore/domain/errors.py`;
`render`, `ok_envelope`, `error_envelope`, `EXIT_ERROR` → `cli/terminal.py`; `HANDLED` → the controller's except list.

### Findings to write (numbered on in each file; `README.md` indexes them)

1. Both refusal texts that named `agent-manager runs` now name `unlit runs` (design §5). None, by design.
2. The `Run` records belong to `runs`, so `DbStatusReader` hands the application `run.model_dump()`; `L` works over
   hand-written dicts. That the reader's dict equals `status_payload`'s input is proved by `R` 10. None, by design.
3. `now` is taken once, before the snapshot, not after the lease read; under an injected clock this is the same
   instant. None, by design.
4. Liveness reaches the adapter as a predicate (`is_live`), so the adapter still reads no claims and no events for a
   live lease (`R` 22, 23). None, by design.
5. The adapter catches `ValueError` where `am` caught `pydantic.ValidationError` (pydantic is not allowed in
   `adapters/`); every `ValueError` the replay raises is a `ValidationError`. None, by design.
6. `MigrationRequiredError` rows (`read_only.py:477`, `:634`) are `left`: no legacy database exists in `unlit`.
7. No acceptance test shows a recorded run through the real wiring (no command writes `runs.db` until milestone 5, and
   an acceptance test may import only `bootstrap/`); the wiring is proved by `X` 30's `newer-runs-db` row and the
   success path by `R` and `I`. Story S6's outside proof closes it.
8. `am`'s "never opens a journal" (`:15446`, `:15467`) is "no file under the data folder is read or created" here:
   `unlit`'s store has no journal-file reader on this path.

### `README.md`

Add the two maps to the milestone 2 table (Tests / Mapped / Left / Added, counted as the README says) and their
findings to the milestone 2 findings index.

## Out of scope

- `runs`, `events`, `logs`, `watch`, `backup` and their halves of the shared tests (cards 03.2.5.3-03.2.5.7); the
  write commands and everything `orchestrate` (milestone 5); the outside proof against recordings (story S6).
- `migrate`, `export`, `MigrationRequiredError`, `store/legacy.py`.
- Any change to the SQL of the readers, `RunReplay`, `RunsDatabase`, `SqliteClient`, `read_snapshot`, the board's
  `show`/`fail`/`render`/`refuse`, the profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`
  or the `am` checkout.

## Calls flagged for the maintainer

1. **The envelope helpers are new** (`engine_show`, `engine_fail`, `EXIT_ERROR = 3`): the board's helpers print
   `json.dumps` defaults and exit 1; `am`'s engine envelope is compact, sorted, `default=str`, and refuses with 3.
2. **`StatusShown.data` is a `dict[str, object]`**, the payload as `am` builds it, not a typed DTO: the output is
   `am`'s byte for byte only if the keys and the `Path`/`datetime` values reach the renderer untouched.
3. **`StatusRefused.kind` is the exception's class name**, as `am`'s `error_envelope` does.
4. **One port reads the whole snapshot** (`StatusReader.read`), because every read must share one connection and one
   transaction; the liveness rule stays in the service and reaches it as a predicate.
5. **`LocalFiles.expand_user`** is added, because `adapters/` may not call `.expanduser()`.
6. **`App.run_store`** is a second `SqliteClient`, on `runs.db`, closed by `main.py`; `status` never connects it.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green.

1. B1: the eight `connection=` parameters, with `E`/`Q`/`LS`/`P` 1.
2. B2, B5: `expand_user`, `RepoFolders` + `LocalRepoFolders`, the two errors; `F` 2, `ER` 3. (The port has no user until
   task 4: if the dead-code guard refuses it here, land it in task 4.)
3. B4, B6: the values and the logic; `L` 4-9.
4. B3, B7: `StatusReader`, `Processes`, `DbStatusReader`, the service, the controller, the contract, the fakes; `R`
   10-25, `I` 26-27.
5. B8, B9: the terminal helpers, the command, `dependencies.py`, `conftest.py`, `bootstrap/`, `main.py`; `T` 29, `C` 28,
   `X` 30-31.
6. The maps and `README.md`.

If a guard refuses a value (`dict[str, object]` in `contract/`, a `Callable` in a port), stop and say so; do not move
code to escape it.

### Review focus candidates

1. Nothing is written and nothing is created by `status`, on any path, with or without `runs.db` (`R` 13, 14, 24; `X` 30).
2. Every read shares one snapshot: no state after `as_of_seq`, the default run chosen inside it (`R` 16-18).
3. A live lease hides nothing it should show and reads no events; a stale one's claims are hidden (`R` 22-23; `I` 26).
4. `--repo-dir` is resolved (`~`, relative, `..`, symlink) and refused before anything is read; without it a `RUN_ID`
   ignores the current folder (`F` 2; `I` 26; `X` 30).
5. Output is `am`'s: compact sorted one line, indent 2 under `--pretty`, exit 3 on every refusal, `Path`/`datetime` as
   `str()` (`T` 29; `C` 28; `X` 30).

---

# 03.2.5.2 runstore: the `status` command — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am status [RUN_ID] [--repo-dir PATH] [--pretty]` over as `unlit status`, printing what `am` prints
and exiting as it exits, as `runstore`'s first use case (contract, controller, service, logic, ports, adapters,
wiring), and write the `test_cli.md` / `test_cli_read_only.md` maps.

**Architecture:** Eight reader methods gain a keyword-only `connection`, so one adapter, `DbStatusReader`, reads a
whole run (head, store id, run tree as a dumped dict, lease, claims, requests, event check) on one connection inside
one `read_snapshot`. `StatusService` resolves `--repo-dir` through the `RepoFolders` port, builds the liveness
predicate from the `Clock` and `Processes` ports, asks the `StatusReader` port, raises `UnknownRunError` /
`RepoDirError`, and hands the read to pure `application/logic/status.py`, which builds `am`'s eight-key payload.
`RunstoreController` turns the handled errors into `StatusRefused`; `cli/commands/status.py` prints `am`'s envelope
through two new terminal helpers (`engine_show`, `engine_fail`, exit 3). `bootstrap/app.py` wires it over a second
`SqliteClient` on `runs.db` that `status` never connects.

**Tech Stack:** Python 3.13, SQLite (`sqlite3`), Typer, pydantic records of `unlit.modules.runs.contract` (adapters
and tests only), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-2-5-2-runstore-the-67137ec6.md` (prepended above; section names such as "B3" and
test numbers such as "`R` 16" below are the spec's).

## Global Constraints

- `status` is a top-level command with `am`'s name, argument, options, help strings and docstring; none names `am`.
- `runstore` takes the read side of `cli` for `status`; its database is `runs.db` (`StoreLayout(settings.data_dir).db_path`), beside `unlit.db`.
- Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller.
- A move may change layout, never behaviour.
- The engine speaks as `unlit`: the two refusal texts that said `agent-manager runs` say `unlit runs`; no other word changes.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen.
- A port lands in the card whose own application code first uses it; every port of this card is used by `StatusService`.
- `pydantic` only where the profile allows it (not in `adapters/`, not in `application/`); `pygents`, `grafo` unused.
- No `#` comments; contract-only docstrings (no card ids, no `am` spec pointers); no guard, gate, profile entry or existing test loosened; `tests/architecture/test_rules.py` untouched.
- Tests reshaped into this repository's tiers; no private product names; no monkeypatching of a product module (`am`'s monkeypatched spies become collaborator subclasses handed to `DbStatusReader`); nothing skipped or xfailed; no wall-clock assertion (the clock is injected).
- Rows of one shape are one parametrized test with `pytest.param(..., id=...)`; parametrize names are one comma-separated string, values a list, rows tuples (ruff `PT`); line length 140; no lambda assigned to a name (ruff `E731`).
- `tests/scenario/` is frozen; the outside proof (recordings) is story S6's.
- Out of scope: the SQL of the readers, `RunReplay`, `RunsDatabase`, `SqliteClient`, `read_snapshot`, the board's `show`/`fail`/`render`/`refuse`, the profile, `pyproject.toml`, the `am` checkout; `runs`, `events`, `logs`, `watch`, `backup`, `migrate`, `export`.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file. If a guard refuses a value (`dict[str, object]` in `contract/`, a `Callable` in a port), stop and report it; never move code to escape a guard.
- Never run `pkill`/`killall`; bound a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **A `--repo-dir` path that is relative, under `~`, holds `..`, or goes through a symlink** — it is resolved to the
   same real folder `am` names in its messages, and a missing folder or a file is refused before any read. Pinned by
   `F` rows `relative`, `home`, `dotdot`, `symlink`, `missing`, `file` (Task 2), `I` rows `repo-dir-*` with a reader
   that raises if asked (Task 5), and `X` rows `relative-repo-dir`, `home-repo-dir`, `repo-dir-*` (Task 6).
2. **`status` on a machine with no `runs.db`, or one written by a newer `unlit`** — nothing is created (neither
   `runs.db` nor `unlit.db`, no folder) and the newer file's bytes are unchanged. Pinned by `R` 13-15 (Task 4) and the
   `X` table's before/after snapshot of the data folder on every row (Task 6).
3. **A writer committing while `status` reads** — the payload never shows state after `as_of_seq`, and the default
   run is chosen inside the same snapshot. Pinned by `R` 16-17, which hold an idle connection open so the reader reads
   live (`mode=ro`), not an immutable copy (Task 4).
4. **A local lease whose pid is dead, a lease of another host, and a heartbeat exactly 30 s old** — dead local pid is
   not live (claims hidden, events checked); another host's fresh lease is live without probing a pid; exactly 30 s is
   live. Pinned by `I` rows `dead-pid-local-lease-is-not-live`, `fresh-lease-of-another-host-is-live-without-a-probe`
   (the fake raises `KeyError` on an unknown pid), `heartbeat-exactly-30s-is-live` (Task 5).
5. **Output a script parses** — compact sorted one-line JSON, indent 2 under `--pretty`, `Path`/`datetime` as `str()`,
   non-ASCII escaped, exit 3 and only `{"ok", "error"}` on every refusal. Pinned by `T` (Task 6), `C` (Task 6) and the
   `X` table comparing the whole stdout byte for byte (Task 6).

---

## File map

| File | Task | What |
|---|---|---|
| `unlit/modules/runstore/adapters/db_events.py` | 1 | `head(*, connection=None)` |
| `unlit/modules/runstore/adapters/run_queries.py` | 1 | `list_runs`, `latest_run_id`, `run_project_id` take `connection` |
| `unlit/modules/runstore/adapters/db_leases.py` | 1 | `read_lease`, `held_claims`, `control_requests` take `connection` |
| `unlit/modules/runstore/adapters/db_projects.py` | 1 | `lookup(..., *, connection=None)`, `_reading` |
| `tests/modules/runstore/adapters/test_db_events.py`, `test_run_queries.py`, `test_db_leases.py`, `test_db_projects.py` | 1 | one "reads through a given connection" test each |
| `unlit/infra/files.py` | 2 | `LocalFiles.expand_user` |
| `unlit/modules/runstore/adapters/local_repo_folders.py` (new) | 2 | `LocalRepoFolders` |
| `unlit/modules/runstore/domain/errors.py` | 2 | `UnknownRunError`, `RepoDirError` |
| `tests/modules/runstore/adapters/test_local_repo_folders.py` (new) | 2 | `F` 2 |
| `tests/modules/runstore/domain/test_errors.py` | 2 | `ER` 3 |
| `unlit/modules/runstore/domain/status_read.py` (new) | 3 | `EventCheck`, `StatusRead` |
| `unlit/modules/runstore/application/logic/status.py` (new) | 3 | `RUN_IDENTITY`, `status_rows`, `lease_fields`, `control_view`, `integrity_view`, `status_payload` |
| `tests/modules/runstore/application/__init__.py`, `tests/modules/runstore/application/logic/__init__.py` (new, empty) | 3 | packages |
| `tests/modules/runstore/application/logic/test_status.py` (new) | 3 | `L` 4-9 |
| `unlit/modules/runstore/adapters/db_status_reader.py` (new) | 4 | `DbStatusReader` |
| `tests/modules/runstore/adapters/test_db_status_reader.py` (new) | 4 | `R` 10-25 |
| `unlit/modules/runstore/application/ports/{status_reader,repo_folders,processes}.py` (new) | 5 | the three ports |
| `unlit/modules/runstore/application/services/status_service.py` (new) | 5 | `StatusService` |
| `unlit/modules/runstore/application/controller.py` (empty today) | 5 | `RunstoreController` |
| `unlit/modules/runstore/contract/{commands,results}.py` (new), `contract/__init__.py` | 5 | `ShowStatus`, `StatusShown`, `StatusRefused`, `StatusResult` |
| `tests/fakes/fake_status_reader.py`, `fake_repo_folders.py`, `fake_processes.py` (new) | 5 | fakes |
| `tests/modules/runstore/application/helpers.py`, `test_status.py` (new) | 5 | `I` 26-27 |
| `unlit/cli/terminal.py` | 6 | `EXIT_ERROR`, `engine_show`, `engine_fail` |
| `unlit/cli/commands/status.py` (new) | 6 | the command, `register` |
| `unlit/cli/dependencies.py` | 6 | `runstore_controller` |
| `tests/cli/conftest.py` | 6 | `status_commands.register(cli)`, `runstore` on `_Obj` |
| `unlit/bootstrap/app.py`, `unlit/bootstrap/main.py` | 6 | `_runstore`, `App.runstore`, `App.run_store`, close |
| `tests/cli/test_terminal.py`, `tests/cli/commands/test_status.py` (new), `tests/acceptance/test_status.py` (new) | 6 | `T` 29, `C` 28, `X` 30-31 |
| `docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md` (new), `README.md` | 7 | the maps |

---

### Task 1: Eight reader methods take a connection (B1)

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_events.py` (class docstring; `head`, lines 141-144)
- Modify: `unlit/modules/runstore/adapters/run_queries.py` (class docstring; `list_runs` 45-116, `latest_run_id` 118-124, `run_project_id` 126-130)
- Modify: `unlit/modules/runstore/adapters/db_leases.py` (class docstring; `read_lease` 27-31, `held_claims` 68-74, `control_requests` 76-88)
- Modify: `unlit/modules/runstore/adapters/db_projects.py` (whole file)
- Test: `tests/modules/runstore/adapters/test_db_events.py`, `test_run_queries.py`, `test_db_leases.py`, `test_db_projects.py`

**Interfaces:**
- Consumes: nothing new.
- Produces (every later task relies on these exact signatures):
  - `DbEvents.head(self, *, connection: sqlite3.Connection | None = None) -> int`
  - `RunQueries.list_runs(self, *, project_id, limit=None, before=None, connection: sqlite3.Connection | None = None) -> list[RunSummary]`
  - `RunQueries.latest_run_id(self, *, project_id: int | None, connection: sqlite3.Connection | None = None) -> str | None`
  - `RunQueries.run_project_id(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> int | None`
  - `DbProjects.lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None`
  - `DbLeases.read_lease(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> LeaseRow | None`
  - `DbLeases.held_claims(self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None) -> list[ClaimRow]`
  - `DbLeases.control_requests(self, run_id: str, *, lease: str | None = None, connection: sqlite3.Connection | None = None) -> list[ControlRow]`

With `connection` given the query runs on it: the client's connection is not opened, and the given one is neither
committed, rolled back nor closed. Without it nothing changes.

- [ ] **Step 1: Write the four failing tests**

Append to `tests/modules/runstore/adapters/test_db_events.py` (it already imports `sqlite3`, `closing`, `Path`,
`DbEvents`, and defines `_client`, `_projects`, `_raw_insert`, `P`):

```python
def test_head_reads_through_a_given_connection(tmp_path: Path):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _raw_insert(connection, P, run_seq=1)
        _raw_insert(connection, P, run_seq=2, kind="phase_upsert")
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        head = DbEvents(_client(tmp_path / "a" / "runs.db")).head(connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (head, after, (tmp_path / "a").exists()) == (2, (False, 1), False)
```

Append to `tests/modules/runstore/adapters/test_run_queries.py` (it already imports `sqlite3`, `closing`, `pytest`,
`RunQueries`, and defines `_client(folder)`, `_seed`, `_a_run_with_a_tree`, `_ids`, `P`, `Q`):

```python
@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda queries, given: _ids(queries.list_runs(project_id=P, connection=given)), ["run-a"], id="list_runs"),
    pytest.param(lambda queries, given: queries.latest_run_id(project_id=Q, connection=given), "run-b", id="latest_run_id"),
    pytest.param(lambda queries, given: queries.run_project_id("run-b", connection=given), Q, id="run_project_id"),
])
def test_each_reader_reads_through_a_given_connection(tmp_path, read, expected):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(RunQueries(_client(tmp_path / "a")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
```

Append to `tests/modules/runstore/adapters/test_db_leases.py` (it already imports `sqlite3`, `closing`, `pytest`,
`Path`, `DbLeases`, `LeaseRow`, and defines `_client`, `_projects`, `_seed_lease`, `_seed_claim`, `_seed_control`,
`RUN`, `NOW`):

```python
@pytest.mark.parametrize("read, expected", [
    pytest.param(
        lambda leases, given: leases.read_lease(RUN, connection=given),
        LeaseRow(run_id=RUN, token="t1", pid=1, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True),
        id="read_lease",
    ),
    pytest.param(
        lambda leases, given: [claim.key for claim in leases.held_claims(RUN, "t1", connection=given)],
        ["branch:b-1", "card:c-1"],
        id="held_claims",
    ),
    pytest.param(
        lambda leases, given: [(row.seq, row.lease) for row in leases.control_requests(RUN, connection=given)],
        [(0, "t1"), (1, "t0")],
        id="control_requests",
    ),
])
def test_each_reader_reads_through_a_given_connection(tmp_path: Path, read, expected):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _seed_lease(connection)
        _seed_claim(connection, "card:c-1", RUN, "t1")
        _seed_claim(connection, "branch:b-1", RUN, "t1")
        _seed_claim(connection, "card:old", RUN, "t0")
        _seed_control(connection, 0)
        _seed_control(connection, 1, lease="t0", handled_at=NOW)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(DbLeases(_client(tmp_path / "a" / "runs.db")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
```

Append to `tests/modules/runstore/adapters/test_db_projects.py` (it already imports `sqlite3`, `pytest`, `Path`,
`LocalFiles`, `DbProjects`, and defines `_client(path)`, `_repo`, `NOW`); add `from contextlib import closing` to its
imports:

```python
@pytest.mark.parametrize("folder, expected", [
    pytest.param("repo", 1, id="registered"),
    pytest.param("stranger", None, id="unknown"),
])
def test_lookup_reads_through_a_given_connection(tmp_path: Path, folder, expected):
    repo = _repo(tmp_path)
    (tmp_path / "stranger").mkdir()
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        DbProjects(theirs, LocalFiles()).register(repo, NOW)
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = DbProjects(_client(tmp_path / "a" / "runs.db"), LocalFiles()).lookup(tmp_path / folder, connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_db_events.py::test_head_reads_through_a_given_connection tests/modules/runstore/adapters/test_run_queries.py::test_each_reader_reads_through_a_given_connection tests/modules/runstore/adapters/test_db_leases.py::test_each_reader_reads_through_a_given_connection tests/modules/runstore/adapters/test_db_projects.py::test_lookup_reads_through_a_given_connection`
Expected: every row FAILS with `TypeError: ... got an unexpected keyword argument 'connection'`.

- [ ] **Step 3: `DbEvents.head`**

In `unlit/modules/runstore/adapters/db_events.py`, in the class docstring replace
`` `run_lines` given `connection` runs its query on that connection instead`` with
`` `head` and `run_lines` given `connection` run their query on that connection instead``. Replace `head`:

```python
    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        """The largest `seq` in `events`, or 0 when it has no rows. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            return reading.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]
```

- [ ] **Step 4: `RunQueries`**

In `unlit/modules/runstore/adapters/run_queries.py`, in the class docstring replace
`` `load_run` given
    `connection` runs its queries on that connection instead`` with
`` `list_runs`,
    `latest_run_id`, `run_project_id` and `load_run` given `connection` run their queries on that connection instead``
(re-wrap the paragraph to 120 columns). Change `list_runs`'s signature to

```python
    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
```

append the sentence `` On `connection` when given.`` to the end of its docstring's last paragraph, and replace its
last three lines (`with self._store.connect() as connection: ... return [_summary(connection, row) for row in rows]`)
with

```python
        with self._reading(connection) as reading:
            rows = reading.execute(sql, params).fetchall()
            return [_summary(reading, row) for row in rows]
```

Replace `latest_run_id` and `run_project_id`:

```python
    def latest_run_id(self, *, project_id: int | None, connection: sqlite3.Connection | None = None) -> str | None:
        """The id of the first run `list_runs(project_id=project_id)` lists, or `None` when it lists none.

        Scoped exactly as `list_runs`: `None` gives `None`, and a newer run of another project is never returned. On
        `connection` when given.
        """
        summaries = self.list_runs(project_id=project_id, connection=connection)
        return summaries[0].id if summaries else None

    def run_project_id(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> int | None:
        """`runs.project_id` of `run_id`, or `None` when the run has no `runs` row. On `connection` when given."""
        with self._reading(connection) as reading:
            row = reading.execute("SELECT project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else row["project_id"]
```

- [ ] **Step 5: `DbLeases`**

In `unlit/modules/runstore/adapters/db_leases.py`, in the class docstring replace
`` `pending_controls` given `connection` runs its query on that connection instead`` with
`` `read_lease`, `held_claims`, `control_requests` and `pending_controls` given `connection` run their query on that
    connection instead`` (re-wrap to 120 columns). Replace the three methods:

```python
    def read_lease(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> LeaseRow | None:
        """The lease row of `run_id`, or `None` if no process holds one. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            row = reading.execute("SELECT * FROM run_leases WHERE run_id = ?", (run_id,)).fetchone()
        return None if row is None else _lease_from_row(row)
```

```python
    def held_claims(self, run_id: str, token: str, *, connection: sqlite3.Connection | None = None) -> list[ClaimRow]:
        """Every claim `run_id` holds under `token`, in key order. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT * FROM run_claims WHERE run_id = ? AND token = ? ORDER BY key", (run_id, token)
            ).fetchall()
        return [_claim_from_row(row) for row in rows]

    def control_requests(
        self, run_id: str, *, lease: str | None = None, connection: sqlite3.Connection | None = None
    ) -> list[ControlRow]:
        """Every control request of `run_id` in `seq` order, handled or not.

        With `lease=None` every lease's rows are returned; otherwise only the rows addressed to that token. Read-only; on
        `connection` when given.
        """
        with self._reading(connection) as reading:
            if lease is None:
                rows = reading.execute("SELECT * FROM run_controls WHERE run_id = ? ORDER BY seq", (run_id,)).fetchall()
            else:
                rows = reading.execute(
                    "SELECT * FROM run_controls WHERE run_id = ? AND lease = ? ORDER BY seq", (run_id, lease)
                ).fetchall()
        return [_control_from_row(row) for row in rows]
```

`claim_conflicts` keeps calling `self.read_lease(claim["run_id"])` unchanged.

- [ ] **Step 6: `DbProjects`**

Replace `unlit/modules/runstore/adapters/db_projects.py` with:

```python
import sqlite3
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import SqliteClient


class DbProjects:
    """The `projects` rows of the run database: one per repository folder, keyed by the folder's real path.

    Both methods work on the calling thread's connection, so inside a caller's `connect()` block they share its
    transaction. Neither commits. `lookup` given `connection` runs its query on that connection instead: the client's
    connection is not opened, and the given one is neither committed, rolled back nor closed.
    """

    def __init__(self, store: SqliteClient, files: LocalFiles) -> None:
        self._store = store
        self._files = files

    def register(self, repo_dir: Path, now: datetime) -> int:
        """The id of `repo_dir`'s row, inserted with `now` when there is none.

        A row already there, from any connection, is kept with its `created_at`. Spellings of one folder share one row,
        and a folder that does not exist is stored too. Called outside a caller's block, the insert is rolled back when
        the block this call opens ends.
        """
        key = str(self._files.real_path(repo_dir))
        with self._store.connect() as connection:
            connection.execute(
                "INSERT INTO projects (repo_dir, created_at) VALUES (?, ?) ON CONFLICT(repo_dir) DO NOTHING",
                (key, now.isoformat()),
            )
            return connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (key,)).fetchone()["id"]

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        """The id of `repo_dir`'s row, or `None`; opens no transaction and writes nothing. On `connection` when given."""
        key = str(self._files.real_path(repo_dir))
        with self._reading(connection) as reading:
            row = reading.execute("SELECT id FROM projects WHERE repo_dir = ?", (key,)).fetchone()
        return None if row is None else row["id"]

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)
```

- [ ] **Step 7: Run the four tests, then the four files whole**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_db_events.py tests/modules/runstore/adapters/test_run_queries.py tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/adapters/test_db_projects.py`
Expected: all PASS (the new rows and every existing test, unchanged).

- [ ] **Step 8: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore/adapters/db_events.py unlit/modules/runstore/adapters/run_queries.py \
  unlit/modules/runstore/adapters/db_leases.py unlit/modules/runstore/adapters/db_projects.py \
  tests/modules/runstore/adapters/test_db_events.py tests/modules/runstore/adapters/test_run_queries.py \
  tests/modules/runstore/adapters/test_db_leases.py tests/modules/runstore/adapters/test_db_projects.py
git commit -m "runstore: head, list_runs, latest_run_id, run_project_id, lookup and the lease readers take a connection (67137ec6)"
```

---

### Task 2: `expand_user`, `LocalRepoFolders`, `UnknownRunError`, `RepoDirError` (B2, B5)

**Files:**
- Modify: `unlit/infra/files.py` (add `expand_user` after `real_path`, line 78-80)
- Create: `unlit/modules/runstore/adapters/local_repo_folders.py`
- Modify: `unlit/modules/runstore/domain/errors.py` (append two classes)
- Test: `tests/modules/runstore/adapters/test_local_repo_folders.py` (new), `tests/modules/runstore/domain/test_errors.py`

**Interfaces:**
- Consumes: `LocalFiles.real_path(path) -> Path`, `LocalFiles.is_folder(path) -> bool`.
- Produces:
  - `LocalFiles.expand_user(self, path: Path) -> Path`
  - `LocalRepoFolders(files: LocalFiles)`, `.resolve(self, path: Path) -> tuple[Path, bool]`
  - `UnknownRunError(run_id: str | None, root: Path | None)` (a `RuntimeError`, attributes `run_id`, `root`)
  - `RepoDirError(given: Path, resolved: Path)` (a `RuntimeError`, attributes `given`, `resolved`)

The `RepoFolders` port lands in Task 5, where `StatusService` first uses it: a port no test reaches would fail
`xarch check --strict`'s dead-code guard here.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/modules/runstore/adapters/local_repo_folders.py && uv run xarch where tests/modules/runstore/adapters/test_local_repo_folders.py`
Expected: `adapters/ in module 'runstore'`, tested by `tests/modules/runstore/adapters/test_local_repo_folders.py` (unit).

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_local_repo_folders.py`:

```python
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.local_repo_folders import LocalRepoFolders

Case = Callable[[Path, pytest.MonkeyPatch], tuple[Path, Path, bool]]


def _absolute(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    return tmp / "a", tmp.resolve() / "a", True


def _relative(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    monkeypatch.chdir(tmp)
    return Path("a"), tmp.resolve() / "a", True


def _home(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    monkeypatch.setenv("HOME", str(tmp))
    return Path("~/a"), tmp.resolve() / "a", True


def _dotdot(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    return tmp / "a" / ".." / "a", tmp.resolve() / "a", True


def _symlink(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "a").mkdir()
    (tmp / "link").symlink_to(tmp / "a", target_is_directory=True)
    return tmp / "link", tmp.resolve() / "a", True


def _missing(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    return tmp / "nope", tmp.resolve() / "nope", False


def _file(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, bool]:
    (tmp / "f").write_text("x", encoding="utf-8")
    return tmp / "f", tmp.resolve() / "f", False


@pytest.mark.parametrize("case", [
    pytest.param(_absolute, id="absolute"),
    pytest.param(_relative, id="relative"),
    pytest.param(_home, id="home"),
    pytest.param(_dotdot, id="dotdot"),
    pytest.param(_symlink, id="symlink"),
    pytest.param(_missing, id="missing"),
    pytest.param(_file, id="file"),
])
def test_resolve_names_the_real_folder_and_whether_it_is_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: Case):
    given, real, is_folder = case(tmp_path, monkeypatch)
    before = sorted(tmp_path.rglob("*"))
    found = LocalRepoFolders(LocalFiles()).resolve(given)
    assert (found, sorted(tmp_path.rglob("*"))) == ((real, is_folder), before)
```

Append to `tests/modules/runstore/domain/test_errors.py`, and add `RepoDirError, UnknownRunError` to its import from
`unlit.modules.runstore.domain.errors` (keep the list sorted):

```python
@pytest.mark.parametrize("error, message", [
    pytest.param(
        UnknownRunError(None, Path("/w/repo")),
        "no run has been recorded for /w/repo, so there is no most recent run to report on; pass a run id or start one"
        " with `run --card`",
        id="no-latest",
    ),
    pytest.param(
        UnknownRunError("run-a", Path("/w/repo")),
        "run 'run-a' is not in the projection for /w/repo (`unlit runs` lists the ones that are)",
        id="scoped",
    ),
    pytest.param(
        UnknownRunError("run-a", None),
        "run 'run-a' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
        id="machine-wide",
    ),
    pytest.param(
        RepoDirError(Path("~/x"), Path("/home/u/x")),
        "--repo-dir '~/x' is not a directory (resolved to /home/u/x)",
        id="repo-dir",
    ),
])
def test_unknown_run_and_repo_dir_messages(error, message):
    assert (str(error), isinstance(error, RuntimeError)) == (message, True)
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_local_repo_folders.py tests/modules/runstore/domain/test_errors.py`
Expected: collection ERRORS: `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.local_repo_folders'`
and `ImportError: cannot import name 'RepoDirError'`.

- [ ] **Step 4: `LocalFiles.expand_user`**

In `unlit/infra/files.py`, after `real_path`, add:

```python
    def expand_user(self, path: Path) -> Path:
        """`path` with a leading `~` or `~user` replaced by that user's home folder; any other path as it is."""
        return path.expanduser()
```

- [ ] **Step 5: `LocalRepoFolders`**

Create `unlit/modules/runstore/adapters/local_repo_folders.py`:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles


class LocalRepoFolders:
    """Repository folders on this machine. Reads only whether a folder is there; creates nothing."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def resolve(self, path: Path) -> tuple[Path, bool]:
        """`path` with `~` expanded, made absolute against the current folder, its symlinks followed and its `..`
        collapsed, and whether a folder exists there; a file, or nothing, is `False`."""
        resolved = self._files.real_path(self._files.expand_user(path))
        return resolved, self._files.is_folder(resolved)
```

- [ ] **Step 6: The two errors**

Append to `unlit/modules/runstore/domain/errors.py`:

```python
class UnknownRunError(RuntimeError):
    """A run the projection does not hold was asked for.

    `run_id` `None` means the most recent run of `root`'s project was asked for and it has none. `root` is the resolved
    repository folder the lookup was scoped to, or `None` for a lookup by id across every project. The message says
    which.
    """

    def __init__(self, run_id: str | None, root: Path | None) -> None:
        if run_id is None:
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


class RepoDirError(RuntimeError):
    """`--repo-dir` names no folder: `given` as typed, `resolved` what it resolved to."""

    def __init__(self, given: Path, resolved: Path) -> None:
        super().__init__(f"--repo-dir {str(given)!r} is not a directory (resolved to {resolved})")
        self.given = given
        self.resolved = resolved
```

- [ ] **Step 7: Run the tests**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_local_repo_folders.py tests/modules/runstore/domain/test_errors.py`
Expected: all PASS (7 `F` rows, 4 `ER` rows, the existing error tests).

- [ ] **Step 8: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `--strict` reports `LocalFiles.expand_user` as "a method that only forwards", do not change the
profile: report it (spec "Calls flagged" 5 names this method as needed because `adapters/` may not call
`.expanduser()`).

- [ ] **Step 9: Commit**

```bash
git add unlit/infra/files.py unlit/modules/runstore/adapters/local_repo_folders.py unlit/modules/runstore/domain/errors.py \
  tests/modules/runstore/adapters/test_local_repo_folders.py tests/modules/runstore/domain/test_errors.py
git commit -m "runstore: LocalRepoFolders over LocalFiles.expand_user; UnknownRunError and RepoDirError (67137ec6)"
```

---

### Task 3: The values and the payload logic (B4, B6)

**Files:**
- Create: `unlit/modules/runstore/domain/status_read.py`
- Create: `unlit/modules/runstore/application/logic/status.py`
- Create: `tests/modules/runstore/application/__init__.py` (empty), `tests/modules/runstore/application/logic/__init__.py` (empty)
- Test: `tests/modules/runstore/application/logic/test_status.py` (new)

**Interfaces:**
- Consumes: `LeaseRow`, `ControlRow` (`domain/lease_row.py`), `Mismatch` (`domain/mismatch.py`).
- Produces:
  - `EventCheck(state: Literal["live", "no_events", "unreadable", "compared"], error: str | None = None, mismatches: tuple[Mismatch, ...] = ())`
  - `StatusRead(as_of_seq: int, store_id: str | None, run_id: str | None, tree: dict[str, object] | None, lease: LeaseRow | None = None, live: bool = False, claims: tuple[str, ...] = (), requests: tuple[ControlRow, ...] = (), events: EventCheck | None = None)`
  - `RUN_IDENTITY: tuple[str, ...]`; `status_rows(tree) -> list[dict[str, object]]`; `lease_fields(lease: LeaseRow, live: bool) -> dict[str, object]`;
    `control_view(lease: LeaseRow | None, live: bool, requests: Sequence[ControlRow], claims: Sequence[str]) -> dict[str, object]`;
    `integrity_view(check: EventCheck) -> dict[str, object]`; `status_payload(read: StatusRead) -> dict[str, object]`

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/modules/runstore/domain/status_read.py && uv run xarch where unlit/modules/runstore/application/logic/status.py && uv run xarch where tests/modules/runstore/application/logic/test_status.py`
Expected: `domain/`, `application/logic/` (may import its own `application/logic/` and `domain/`, `kernel/`), and a
unit-tier test.

- [ ] **Step 2: Write the failing tests**

Create the two empty `__init__.py` files, then `tests/modules/runstore/application/logic/test_status.py`:

```python
import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.status import (
    RUN_IDENTITY,
    control_view,
    integrity_view,
    lease_fields,
    status_payload,
    status_rows,
)
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

STORE_ID = "0123456789abcdef0123456789abcdef"

LEASE = LeaseRow(
    run_id="run-a", token="t1", pid=41, host="h", acquired_at=NOW - timedelta(minutes=5),
    heartbeat_at=NOW - timedelta(seconds=5), accepting=True,
)

REQUESTS = (
    ControlRow(run_id="run-a", seq=0, lease="t0", command="pause", requested_at=NOW - timedelta(minutes=9), handled_at=NOW),
    ControlRow(run_id="run-a", seq=1, lease="t1", command="cancel", requested_at=NOW - timedelta(minutes=1), handled_at=None),
)

FOREIGN = Mismatch(
    node={"story": None, "card": None, "phase": None, "attempt": None}, field="status", journal="started",
    projection="canceled", kind="foreign",
)


def _attempt(n: int, status: str) -> dict[str, object]:
    return {"n": n, "status": status}


def _phase(name: str, status: str, *attempts: dict[str, object]) -> dict[str, object]:
    return {"name": name, "status": status, "attempts": list(attempts)}


def _subtask(card_id: str, *phases: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "phases": list(phases)}


def _story(card_id: str, *subtasks: dict[str, object]) -> dict[str, object]:
    return {"card_id": card_id, "subtasks": list(subtasks)}


def _tree(
    *stories: dict[str, object], status: str = "started", story_id: str | None = None, isolation_warning: str | None = None
) -> dict[str, object]:
    return {
        "id": "run-a", "workflow": "milestone", "repo_dir": Path("/repo"), "base_branch": "main", "branch_prefix": "m1/",
        "status": status, "started_at": NOW, "milestone_id": "m-1",
        "config": {"max_concurrent_stories": 4, "story_id": story_id, "isolation_warning": isolation_warning},
        "stories": list(stories),
    }


def _read(tree: dict[str, object], events: EventCheck = EventCheck("no_events")) -> StatusRead:
    return StatusRead(as_of_seq=7, store_id=STORE_ID, run_id="run-a", tree=tree, events=events)


@pytest.mark.parametrize("tree, rows", [
    pytest.param(
        _tree(
            _story("s-1", _subtask("c-1", _phase("spec", "done", _attempt(1, "gate_failed"), _attempt(2, "ok")),
                                   _phase("plan", "started", _attempt(1, "started")))),
            _story("s-2", _subtask("c-2", _phase("spec", "started", _attempt(1, "harness_error")))),
        ),
        [
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 1, "state": "gate_failed"},
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 2, "state": "ok"},
            {"story": "s-1", "subtask": "c-1", "phase": "plan", "attempt": 1, "state": "started"},
            {"story": "s-2", "subtask": "c-2", "phase": "spec", "attempt": 1, "state": "harness_error"},
        ],
        id="one-per-attempt-in-tree-order",
    ),
    pytest.param(
        _tree(_story("s-1", _subtask("c-1", _phase("spec", "done", _attempt(1, "ok")), _phase("plan", "pending")))),
        [
            {"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": 1, "state": "ok"},
            {"story": "s-1", "subtask": "c-1", "phase": "plan", "attempt": None, "state": "pending"},
        ],
        id="phase-without-attempts",
    ),
    pytest.param(_tree(), [], id="no-stories"),
    pytest.param(_tree(_story("s-1", _subtask("c-1"))), [], id="no-phases"),
    pytest.param(
        _tree(_story("s-1", _subtask("c-1", _phase("spec", "stopped"))), status="stopped"),
        [{"story": "s-1", "subtask": "c-1", "phase": "spec", "attempt": None, "state": "stopped"}],
        id="stopped-run-verbatim",
    ),
])
def test_status_rows_follow_the_tree(tree, rows):
    assert status_rows(tree) == rows


@pytest.mark.parametrize("tree, story_id, status", [
    pytest.param(_tree(), None, "started", id="card-run"),
    pytest.param(_tree(story_id="story-9"), "story-9", "started", id="story-run"),
    pytest.param(_tree(status="stopped"), None, "stopped", id="stopped"),
])
def test_the_header_is_the_runs_identity_plus_story_id(tree, story_id, status):
    header = status_payload(_read(tree))["run"]
    assert RUN_IDENTITY == ("id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at")
    assert header == {
        "id": "run-a", "workflow": "milestone", "repo_dir": Path("/repo"), "base_branch": "main", "branch_prefix": "m1/",
        "status": status, "started_at": NOW, "story_id": story_id,
    }


@pytest.mark.parametrize("warning, warnings", [
    pytest.param("isolation fell back to direct: bwrap is missing", ["isolation fell back to direct: bwrap is missing"], id="recorded"),
    pytest.param(None, [], id="none"),
])
def test_warnings_list_a_recorded_isolation_warning_or_are_empty(warning, warnings):
    assert status_payload(_read(_tree(isolation_warning=warning)))["warnings"] == warnings


_LEASE_VIEW = {
    "pid": 41, "host": "h", "heartbeat_at": (NOW - timedelta(seconds=5)).isoformat(), "accepting": True,
    "acquired_at": (NOW - timedelta(minutes=5)).isoformat(),
}

_REQUEST_VIEWS = [
    {"command": "pause", "requested_at": (NOW - timedelta(minutes=9)).isoformat(), "handled_at": NOW.isoformat()},
    {"command": "cancel", "requested_at": (NOW - timedelta(minutes=1)).isoformat(), "handled_at": None},
]


@pytest.mark.parametrize("lease, live, requests, claims, view", [
    pytest.param(None, False, (), (), {"lease": None, "requests": [], "claims": []}, id="no-lease"),
    pytest.param(
        LEASE, True, REQUESTS, (), {"lease": {**_LEASE_VIEW, "live": True}, "requests": _REQUEST_VIEWS, "claims": []}, id="live"
    ),
    pytest.param(
        LEASE, False, REQUESTS, (), {"lease": {**_LEASE_VIEW, "live": False}, "requests": _REQUEST_VIEWS, "claims": []}, id="stale"
    ),
    pytest.param(
        LEASE, True, (), ("branch:m1/task-c-1", "card:c-1"),
        {"lease": {**_LEASE_VIEW, "live": True}, "requests": [], "claims": ["branch:m1/task-c-1", "card:c-1"]},
        id="claims",
    ),
])
def test_control_view_shapes_the_lease_requests_and_claims(lease, live, requests, claims, view):
    assert control_view(lease, live, requests, claims) == view


def test_lease_fields_are_the_lease_without_acquired_at():
    assert lease_fields(LEASE, False) == {
        "pid": 41, "host": "h", "heartbeat_at": (NOW - timedelta(seconds=5)).isoformat(), "accepting": True, "live": False,
    }


@pytest.mark.parametrize("check, view", [
    pytest.param(EventCheck("live"), {"checked": False, "reason": "lease is live", "mismatches": []}, id="live"),
    pytest.param(EventCheck("no_events"), {"checked": False, "reason": "no events", "mismatches": []}, id="no-events"),
    pytest.param(
        EventCheck("unreadable", error="event run_seq 6 of run 'run-a' has a payload that is not JSON: x"),
        {"checked": False, "reason": "events unreadable: event run_seq 6 of run 'run-a' has a payload that is not JSON: x",
         "mismatches": []},
        id="unreadable",
    ),
    pytest.param(EventCheck("compared"), {"checked": True, "reason": None, "mismatches": []}, id="compared-clean"),
    pytest.param(
        EventCheck("compared", mismatches=(FOREIGN,)),
        {"checked": True, "reason": None, "mismatches": [{
            "node": {"story": None, "card": None, "phase": None, "attempt": None}, "field": "status", "journal": "started",
            "projection": "canceled", "kind": "foreign",
        }]},
        id="compared-foreign",
    ),
])
def test_integrity_view_has_three_keys_for_every_check(check, view):
    assert integrity_view(check) == view and view["mismatches"] == [asdict(m) for m in check.mismatches]


def test_the_payload_has_eight_keys_and_survives_json_with_its_paths():
    tree = _tree(_story("s-1", _subtask("c-1", _phase("spec", "started", _attempt(1, "ok")))))
    payload = status_payload(StatusRead(
        as_of_seq=7, store_id=STORE_ID, run_id="run-a", tree=tree, lease=LEASE, live=True, claims=("card:c-1",),
        requests=REQUESTS, events=EventCheck("live"),
    ))
    rendered = json.loads(json.dumps(payload, default=str))
    assert set(payload) == {"run", "stories", "rows", "control", "warnings", "integrity", "as_of_seq", "store_id"}
    assert (payload["stories"] is tree["stories"], payload["as_of_seq"], payload["store_id"]) == (True, 7, STORE_ID)
    assert (payload["control"]["claims"], payload["integrity"]["reason"]) == (["card:c-1"], "lease is live")
    assert (rendered["run"]["repo_dir"], rendered["run"]["started_at"]) == ("/repo", "2026-10-07 12:00:00+00:00")
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/application/logic/test_status.py`
Expected: collection ERROR: `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.logic.status'`.

- [ ] **Step 4: The values**

Create `unlit/modules/runstore/domain/status_read.py`:

```python
from dataclasses import dataclass
from typing import Literal

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch


@dataclass(frozen=True)
class EventCheck:
    """What comparing a run's events with its projection found.

    `live`: the run's lease is live, so no event was read. `no_events`: the run has no node event. `unreadable`: the
    events could not be read or replayed, and `error` says why. `compared`: they were compared, and `mismatches` holds
    every disagreement in tree-walk order (empty when they agree).
    """

    state: Literal["live", "no_events", "unreadable", "compared"]
    error: str | None = None
    mismatches: tuple[Mismatch, ...] = ()


@dataclass(frozen=True)
class StatusRead:
    """One snapshot of the run database, as `status` reads it.

    `as_of_seq` is the events' head and `store_id` the database's id, both read first. `run_id` is the run asked for, or
    the default one, or `None` when there was no run to default to; `tree` is the run's tree as a plain dict (`None`
    when the run is not there). The rest is set only with a `tree`: the run's lease row and whether it is `live`; the
    `claims` the live lease holds, in key order (empty unless `live`); every control request, in `seq` order; and the
    event check.
    """

    as_of_seq: int
    store_id: str | None
    run_id: str | None
    tree: dict[str, object] | None
    lease: LeaseRow | None = None
    live: bool = False
    claims: tuple[str, ...] = ()
    requests: tuple[ControlRow, ...] = ()
    events: EventCheck | None = None
```

- [ ] **Step 5: The logic**

Create `unlit/modules/runstore/application/logic/status.py`:

```python
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from typing import Any

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

RUN_IDENTITY = ("id", "workflow", "repo_dir", "base_branch", "branch_prefix", "status", "started_at")
"""The run's own fields the `status` header shows, in order, before `story_id`; `config` and the tree below the run
are not among them."""

_UNCHECKED = {"live": "lease is live", "no_events": "no events"}


def status_rows(tree: Mapping[str, Any]) -> list[dict[str, object]]:
    """The run's table: one row per attempt, in tree order, with the story, subtask and phase it belongs to, its `n` as
    `attempt` and its status as `state`; a phase with no attempts is one row of its own, with `attempt` `None` and the
    phase's status as `state`. A run with no phases has no rows."""
    rows: list[dict[str, object]] = []
    for story in tree["stories"]:
        for subtask in story["subtasks"]:
            for phase in subtask["phases"]:
                where = {"story": story["card_id"], "subtask": subtask["card_id"], "phase": phase["name"]}
                if not phase["attempts"]:
                    rows.append({**where, "attempt": None, "state": phase["status"]})
                for attempt in phase["attempts"]:
                    rows.append({**where, "attempt": attempt["n"], "state": attempt["status"]})
    return rows


def lease_fields(lease: LeaseRow, live: bool) -> dict[str, object]:
    """The lease fields `status` and `runs` both show: `pid`, `host`, `heartbeat_at` as ISO text, `accepting`, and
    `live` as given."""
    return {
        "pid": lease.pid,
        "host": lease.host,
        "heartbeat_at": lease.heartbeat_at.isoformat(),
        "accepting": lease.accepting,
        "live": live,
    }


def control_view(
    lease: LeaseRow | None, live: bool, requests: Sequence[ControlRow], claims: Sequence[str]
) -> dict[str, object]:
    """The `control` key: the lease (`lease_fields` plus `acquired_at` as ISO text) or `None`, every request in the
    order given with its times as ISO text, and `claims` as given."""
    return {
        "lease": None if lease is None else {**lease_fields(lease, live), "acquired_at": lease.acquired_at.isoformat()},
        "requests": [
            {
                "command": row.command,
                "requested_at": row.requested_at.isoformat(),
                "handled_at": None if row.handled_at is None else row.handled_at.isoformat(),
            }
            for row in requests
        ],
        "claims": list(claims),
    }


def integrity_view(check: EventCheck) -> dict[str, object]:
    """The `integrity` key, always `checked`, `reason` and `mismatches`: a comparison is checked with no reason and
    every mismatch as a dict; anything else is unchecked, with the reason why and no mismatch."""
    if check.state == "compared":
        return {"checked": True, "reason": None, "mismatches": [asdict(mismatch) for mismatch in check.mismatches]}
    reason = f"events unreadable: {check.error}" if check.state == "unreadable" else _UNCHECKED[check.state]
    return {"checked": False, "reason": reason, "mismatches": []}


def status_payload(read: StatusRead) -> dict[str, Any]:
    """`status`'s payload for a run `read` found (its `tree` and `events` set): the header (`RUN_IDENTITY` plus the
    config's `story_id`), the tree's stories, the rows, the control, the warnings (the config's recorded
    `isolation_warning`, or none), the integrity, `as_of_seq` and `store_id`. Values keep their `Path` and `datetime`
    objects."""
    tree: Mapping[str, Any] = read.tree
    config = tree["config"]
    warning = config["isolation_warning"]
    return {
        "run": {**{field: tree[field] for field in RUN_IDENTITY}, "story_id": config["story_id"]},
        "stories": tree["stories"],
        "rows": status_rows(tree),
        "control": control_view(read.lease, read.live, read.requests, read.claims),
        "warnings": [] if warning is None else [warning],
        "integrity": integrity_view(read.events),
        "as_of_seq": read.as_of_seq,
        "store_id": read.store_id,
    }
```

- [ ] **Step 6: Run the tests**

Run: `uv run pytest -q tests/modules/runstore/application/logic/test_status.py`
Expected: all PASS (5 + 3 + 2 + 4 + 1 + 5 + 1 rows).

- [ ] **Step 7: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `typing.Any` is allowed in `application/logic/` (only `contract/` never uses it); if `xarch`
disagrees, stop and report.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/status_read.py unlit/modules/runstore/application/logic/status.py \
  tests/modules/runstore/application/__init__.py tests/modules/runstore/application/logic/__init__.py \
  tests/modules/runstore/application/logic/test_status.py
git commit -m "runstore: StatusRead and EventCheck; the status payload as pure rules over the run tree (67137ec6)"
```

---

### Task 4: `DbStatusReader`: one snapshot on one connection (B3)

**Files:**
- Create: `unlit/modules/runstore/adapters/db_status_reader.py`
- Test: `tests/modules/runstore/adapters/test_db_status_reader.py` (new)

**Interfaces:**
- Consumes: Task 1's eight `connection=` methods; `RunsDatabase.open_db_for_reading()`, `RunsDatabase.store_id(connection)`;
  `read_snapshot(connection)` (`unlit/infra/sql/transactions.py`); `RunQueries.load_run(run_id, *, connection)`;
  `DbEvents.run_lines(run_id, *, connection)`; `RunReplay.diverging(lines, run)`; Task 3's `StatusRead`, `EventCheck`.
- Produces: `DbStatusReader(database: RunsDatabase, queries: RunQueries, events: DbEvents, leases: DbLeases, projects: DbProjects, replay: RunReplay)`
  with `read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead`
  (Task 5's `StatusReader` port has exactly this method; Task 6 builds it in `bootstrap/`).

`project` `None` with `run_id` `None` (no caller does this; Task 5's service always passes a folder then) reads as "no
run to default to": `latest_run_id(project_id=None)` is `None`.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_status_reader.py && uv run xarch where tests/modules/runstore/adapters/test_db_status_reader.py`
Expected: `adapters/ in module 'runstore'` (may import `infra/`, any `contract/`); unit-tier test.

- [ ] **Step 2: Write the test file's helpers**

Create `tests/modules/runstore/adapters/test_db_status_reader.py` starting with:

```python
import json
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
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
EARLIER = NOW - timedelta(hours=1)
LATER = NOW + timedelta(hours=1)

LEASE = LeaseRow(run_id=RUN_A, token="t1", pid=41, host="h", acquired_at=NOW, heartbeat_at=NOW, accepting=True)

FOREIGN = Mismatch(
    node={"story": None, "card": None, "phase": None, "attempt": None}, field="status", journal="started",
    projection="canceled", kind="foreign",
)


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
    leases: Callable[[SqliteClient], DbLeases] = DbLeases,
) -> DbStatusReader:
    """A reader of `root`'s database whose client is never connected; `database`, `queries`, `events` and `leases`
    replace the real collaborators."""
    client = _client(root)
    return DbStatusReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        leases=leases(client),
        projects=DbProjects(client, LocalFiles()),
        replay=RunReplay(),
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


def _record(root: Path, run_id: str, repo: Path, *, started_at: datetime = NOW) -> None:
    """Record `run_id` of `repo` through the store, node by node: the run, story `story-1`, subtask `card-1`, phase
    `implement` and its attempt 1 (five events)."""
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


def _advance(root: Path, repo: Path) -> None:
    """Through another store: `RUN_A` becomes `done` and gains phase `review`; then a lease row of `RUN_A` lands."""
    store = _open_store(root, repo, RUN_A)
    try:
        store.record_run(_run(repo, RUN_A, status="done"))
        store.record_phase("story-1", "card-1", PhaseRun(name="review", kind="agent", status="pending"))
    finally:
        store.close()
    _plant_lease(root, RUN_A, repo)


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _value(root: Path, sql: str, params: tuple[object, ...] = ()) -> object:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute(sql, params).fetchone()[0]


def _project_id(root: Path, repo: Path) -> int:
    return _value(root, "SELECT id FROM projects WHERE repo_dir = ?", (str(repo.resolve()),))


def _head(root: Path) -> int:
    return _value(root, "SELECT MAX(seq) FROM events")


def _meta_store_id(root: Path) -> str:
    return _value(root, "SELECT value FROM meta WHERE key = 'store_id'")


def _loaded(root: Path, run_id: str) -> dict[str, object]:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.row_factory = sqlite3.Row
        run = RunQueries(_client(root)).load_run(run_id, connection=connection)
    assert run is not None
    return run.model_dump()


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


def _plant_lease(root: Path, run_id: str, repo: Path, *, heartbeat_at: datetime = NOW) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (_project_id(root, repo), run_id, NOW.isoformat(), heartbeat_at.isoformat()),
    )


def _plant_claim(root: Path, run_id: str, repo: Path, key: str, *, token: str = "t1") -> None:
    _execute(
        root,
        "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, ?, ?, ?, ?)",
        (_project_id(root, repo), key, run_id, token, NOW.isoformat()),
    )


def _plant_control(root: Path, run_id: str, repo: Path, seq: int, *, lease: str, handled_at: datetime | None = None) -> None:
    _execute(
        root,
        "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at, handled_at)"
        " VALUES (?, ?, ?, ?, 'pause', ?, ?)",
        (_project_id(root, repo), run_id, seq, lease, NOW.isoformat(), None if handled_at is None else handled_at.isoformat()),
    )


def _plant_event(root: Path, run_id: str, repo: Path, kind: str, payload: str, *, story: str | None = None) -> int:
    """Insert one event of `run_id` with `payload` as stored text, one past the run's highest `run_seq`; return that
    `run_seq`."""
    run_seq = _value(root, "SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?", (run_id,))
    _execute(
        root,
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, story_id, payload, source)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'live')",
        (_project_id(root, repo), run_id, run_seq, JournalLine.ts_text(NOW), kind, story, payload),
    )
    return run_seq


def _drop_events(root: Path, run_id: str) -> None:
    """Delete every event of `run_id`; the append-only trigger is dropped first so the rows can go."""
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute("DROP TRIGGER events_no_delete")
        connection.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
        connection.commit()


def _hand_edit_run_status(root: Path, run_id: str, status: str) -> None:
    _execute(root, "UPDATE runs SET status = ? WHERE id = ?", (status, run_id))


def _drop_project(root: Path, repo: Path) -> None:
    _execute(root, "DELETE FROM projects WHERE repo_dir = ?", (str(repo.resolve()),))


def _nothing(root: Path) -> None:
    return None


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


class _NoRunLines(DbEvents):
    """`DbEvents` whose `run_lines` must never be reached."""

    def run_lines(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> list[JournalLine]:
        raise AssertionError("a live lease's events were read")


class _LoadRaises(RunQueries):
    """`RunQueries` whose `load_run` raises."""

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        raise RuntimeError("load_run failed")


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
```

- [ ] **Step 3: Write the failing tests (`R` 10-25)**

Append to the same file:

```python
def test_a_run_reads_as_its_dumped_tree_at_the_events_head(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    read = _reader(tmp_path).read(RUN_A, repo, _dead)
    assert (read.run_id, read.tree, read.as_of_seq, read.store_id) == (
        RUN_A, _loaded(tmp_path, RUN_A), _head(tmp_path), _meta_store_id(tmp_path)
    )
    assert read.as_of_seq > 0 and re.fullmatch(r"[0-9a-f]{32}", read.store_id) is not None


def test_the_default_run_is_the_projects_most_recent(tmp_path):
    repo, other = tmp_path / "repo", tmp_path / "other"
    _record(tmp_path, RUN_A, repo, started_at=NOW)
    _record(tmp_path, RUN_B, other, started_at=LATER)
    _record(tmp_path, RUN_C, repo, started_at=EARLIER)
    reader = _reader(tmp_path)
    assert (reader.read(None, repo, _dead).run_id, reader.read(None, other, _dead).run_id) == (RUN_A, RUN_B)


@pytest.mark.parametrize("run_id, folder, setup, expected", [
    pytest.param(RUN_A, "repo", _nothing, (RUN_A, True), id="own"),
    pytest.param(RUN_B, "repo", _nothing, (RUN_B, False), id="other-projects-run"),
    pytest.param(RUN_A, "stranger", _nothing, (RUN_A, False), id="stranger-folder"),
    pytest.param("run-nope", "repo", _nothing, ("run-nope", False), id="no-such-run"),
    pytest.param(RUN_B, None, _nothing, (RUN_B, True), id="machine-wide-finds-any"),
    pytest.param(RUN_B, None, lambda root: _drop_project(root, root / "other"), (RUN_B, True), id="machine-wide-without-a-projects-row"),
])
def test_a_project_sees_only_its_own_runs(tmp_path, run_id, folder, setup, expected):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    _record(tmp_path, RUN_B, tmp_path / "other", started_at=LATER)
    (tmp_path / "stranger").mkdir()
    setup(tmp_path)
    read = _reader(tmp_path).read(run_id, None if folder is None else tmp_path / folder, _dead)
    assert (read.run_id, read.tree is not None) == expected


@pytest.mark.parametrize("run_id, scoped, expected_id", [
    pytest.param(None, True, None, id="latest"),
    pytest.param(RUN_A, True, RUN_A, id="by-id"),
    pytest.param(None, False, None, id="latest-machine-wide"),
    pytest.param(RUN_A, False, RUN_A, id="by-id-machine-wide"),
])
def test_with_no_database_nothing_is_created(tmp_path, run_id, scoped, expected_id):
    repo = tmp_path / "repo"
    repo.mkdir()
    before = _files(tmp_path)
    read = _reader(tmp_path).read(run_id, repo if scoped else None, _alive)
    assert (read, _files(tmp_path)) == (StatusRead(as_of_seq=0, store_id=None, run_id=expected_id, tree=None), before)


def test_a_database_without_a_store_id_reads_none_and_is_not_written(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _execute(tmp_path, "DELETE FROM meta WHERE key = 'store_id'")
    before = _db(tmp_path).read_bytes()
    read = _reader(tmp_path).read(RUN_A, repo, _dead)
    assert (read.store_id, read.tree is not None, _db(tmp_path).read_bytes()) == (None, True, before)


def test_a_newer_schema_is_refused_and_left_alone(tmp_path):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        _reader(tmp_path).read(RUN_A, None, _dead)
    assert _db(tmp_path).read_bytes() == before


def test_nothing_committed_after_the_head_is_seen(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with _held_open(tmp_path):
        before = _reader(tmp_path).read(RUN_A, repo, _dead)
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, lambda: _advance(tmp_path, repo))).read(RUN_A, repo, _dead)
        after = _reader(tmp_path).read(RUN_A, repo, _dead)
    phases = [phase["name"] for phase in after.tree["stories"][0]["subtasks"][0]["phases"]]
    assert (during == before, during.lease, during.tree["status"]) == (True, None, "started")
    assert (after.tree["status"], phases, after.lease is not None, after.as_of_seq > during.as_of_seq) == (
        "done", ["implement", "review"], True, True
    )


def test_the_default_run_is_chosen_inside_the_snapshot(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo, started_at=NOW)
    with _held_open(tmp_path):
        during = _reader(
            tmp_path, events=lambda client: _AfterHead(client, lambda: _record(tmp_path, RUN_B, repo, started_at=LATER))
        ).read(None, repo, _dead)
        after = _reader(tmp_path).read(None, repo, _dead)
    assert (during.run_id, after.run_id, after.as_of_seq > during.as_of_seq) == (RUN_A, RUN_B, True)


def test_one_connection_is_opened_and_store_id_is_read_inside_its_transaction(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    database = _Watched(_db(tmp_path))
    read = _reader(tmp_path, database=database).read(RUN_A, repo, _dead)
    assert len(database.opened) == 1
    assert (database.asked, read.store_id) == ([(database.opened[0], True)], _meta_store_id(tmp_path))


@pytest.mark.parametrize("run_id, folder, queries, outcome", [
    pytest.param(RUN_A, "repo", RunQueries, nullcontext(), id="found"),
    pytest.param(None, "empty", RunQueries, nullcontext(), id="no-latest"),
    pytest.param("run-nope", "repo", RunQueries, nullcontext(), id="unknown"),
    pytest.param(RUN_A, "repo", _LoadRaises, pytest.raises(RuntimeError, match="load_run failed"), id="a-reader-raises"),
])
def test_the_connection_is_closed_on_every_path(tmp_path, run_id, folder, queries, outcome):
    _record(tmp_path, RUN_A, tmp_path / "repo")
    (tmp_path / "empty").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        _reader(tmp_path, database=database, queries=queries).read(run_id, tmp_path / folder, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")


def test_a_writer_holding_a_write_transaction_does_not_hide_the_run(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    with closing(sqlite3.connect(_db(tmp_path))) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("UPDATE runs SET status = 'done' WHERE id = ?", (RUN_A,))
        read = _reader(tmp_path).read(RUN_A, repo, _dead)
        writer.rollback()
    assert (read.run_id, read.tree["status"]) == (RUN_A, "started")


def test_store_id_is_stable_in_one_file_and_differs_across_files(tmp_path):
    x, y = tmp_path / "x", tmp_path / "y"
    _record(x, RUN_A, x / "repo")
    _record(y, RUN_A, y / "repo")
    first = _reader(x).read(RUN_A, None, _dead).store_id
    again = _reader(x).read(RUN_A, None, _dead).store_id
    other = _reader(y).read(RUN_A, None, _dead).store_id
    assert (first is not None, first == again, first != other) == (True, True, True)


def _held_lease(root: Path, repo: Path) -> None:
    _plant_lease(root, RUN_A, repo)
    _plant_claim(root, RUN_A, repo, "card:card-1")
    _plant_claim(root, RUN_A, repo, "branch:m1/task-card-1")
    _plant_claim(root, RUN_A, repo, "card:old", token="t0")


def _no_lease(root: Path, repo: Path) -> None:
    return None


@pytest.mark.parametrize("plant, answer, expected", [
    pytest.param(_no_lease, True, (None, False, (), []), id="no-lease"),
    pytest.param(_held_lease, True, (LEASE, True, ("branch:m1/task-card-1", "card:card-1"), [LEASE]), id="live"),
    pytest.param(_held_lease, False, (LEASE, False, (), [LEASE]), id="stale"),
])
def test_the_lease_requests_and_claims_are_read_as_stored(tmp_path, plant, answer, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    plant(tmp_path, repo)
    _plant_control(tmp_path, RUN_A, repo, 1, lease="t1")
    _plant_control(tmp_path, RUN_A, repo, 0, lease="t0", handled_at=NOW)
    predicate = _Calls(answer)
    read = _reader(tmp_path).read(RUN_A, repo, predicate)
    assert (read.lease, read.live, read.claims, predicate.asked) == expected
    assert read.requests == (
        ControlRow(run_id=RUN_A, seq=0, lease="t0", command="pause", requested_at=NOW, handled_at=NOW),
        ControlRow(run_id=RUN_A, seq=1, lease="t1", command="pause", requested_at=NOW, handled_at=None),
    )


def _clean(root: Path, repo: Path) -> None:
    return None


def _cancelled_by_hand(root: Path, repo: Path) -> None:
    _hand_edit_run_status(root, RUN_A, "cancelled")


def _no_events(root: Path, repo: Path) -> None:
    _drop_events(root, RUN_A)


def _story_without_run(root: Path, repo: Path) -> None:
    _drop_events(root, RUN_A)
    story = {"card_id": "story-1", "title": "The CLI", "level": 0, "status": "started", "tip_branch": None}
    _plant_event(root, RUN_A, repo, "story_upsert", json.dumps(story), story="story-1")


def _other_kind(root: Path, repo: Path) -> None:
    _plant_event(root, RUN_A, repo, "from_the_future", json.dumps({"anything": "at all"}))


def _live_and_unreadable(root: Path, repo: Path) -> None:
    _cancelled_by_hand(root, repo)
    _plant_event(root, RUN_A, repo, "story_upsert", "{not json")
    _plant_lease(root, RUN_A, repo, heartbeat_at=NOW - timedelta(seconds=5))


def _stale_and_cancelled(root: Path, repo: Path) -> None:
    _cancelled_by_hand(root, repo)
    _plant_lease(root, RUN_A, repo, heartbeat_at=NOW - timedelta(seconds=31))


@pytest.mark.parametrize("plant, is_live, events, expected", [
    pytest.param(_clean, _dead, DbEvents, EventCheck("compared"), id="clean"),
    pytest.param(_cancelled_by_hand, _dead, DbEvents, EventCheck("compared", mismatches=(FOREIGN,)), id="hand-edited-cancelled"),
    pytest.param(_no_events, _dead, DbEvents, EventCheck("no_events"), id="no-events"),
    pytest.param(
        _story_without_run, _dead, DbEvents,
        EventCheck(
            "unreadable",
            error="journal line 1 is a story_upsert but no run_upsert preceded it: the head of the journal is missing",
        ),
        id="no-run-upsert",
    ),
    pytest.param(_other_kind, _dead, DbEvents, EventCheck("compared"), id="other-kind-skipped"),
    pytest.param(_live_and_unreadable, _alive, _NoRunLines, EventCheck("live"), id="live"),
    pytest.param(_stale_and_cancelled, _dead, DbEvents, EventCheck("compared", mismatches=(FOREIGN,)), id="stale"),
])
def test_the_events_are_checked_unless_the_lease_is_live(tmp_path, plant, is_live, events, expected):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    plant(tmp_path, repo)
    assert _reader(tmp_path, events=events).read(RUN_A, repo, is_live).events == expected


@pytest.mark.parametrize("kind, payload, needles", [
    pytest.param("story_upsert", "{not json", ("run_seq {run_seq}", "not JSON"), id="payload-not-json"),
    pytest.param("run_upsert", json.dumps({"id": RUN_A, "status": "not-a-status"}), ("validation error",), id="validation-error"),
])
def test_unreadable_events_say_why(tmp_path, kind, payload, needles):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    run_seq = _plant_event(tmp_path, RUN_A, repo, kind, payload)
    check = _reader(tmp_path).read(RUN_A, repo, _dead).events
    missing = [needle.format(run_seq=run_seq) for needle in needles if needle.format(run_seq=run_seq) not in check.error]
    assert (check.state, check.mismatches, missing) == ("unreadable", (), [])


def test_reading_writes_nothing(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _cancelled_by_hand(tmp_path, repo)
    _plant_lease(tmp_path, RUN_A, repo)
    _plant_claim(tmp_path, RUN_A, repo, "card:card-1")
    _plant_control(tmp_path, RUN_A, repo, 0, lease="t1")
    tables, files = _tables(tmp_path), _files(tmp_path)
    live, stale = (_reader(tmp_path).read(RUN_A, repo, is_live) for is_live in (_alive, _dead))
    assert (live.claims, stale.events) == (("card:card-1",), EventCheck("compared", mismatches=(FOREIGN,)))
    assert (_tables(tmp_path), _files(tmp_path), (tmp_path / "data" / "runs").exists()) == (tables, files, False)


def test_a_projection_the_records_refuse_raises_and_closes(tmp_path):
    repo = tmp_path / "repo"
    _record(tmp_path, RUN_A, repo)
    _hand_edit_run_status(tmp_path, RUN_A, "bogus")
    database = _Watched(_db(tmp_path))
    with pytest.raises(ValueError, match="validation error"):
        _reader(tmp_path, database=database).read(RUN_A, repo, _dead)
    with pytest.raises(sqlite3.ProgrammingError):
        database.opened[0].execute("SELECT 1")
```

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/adapters/test_db_status_reader.py`
Expected: collection ERROR: `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_status_reader'`.

- [ ] **Step 5: Write `DbStatusReader`**

Create `unlit/modules/runstore/adapters/db_status_reader.py`:

```python
import sqlite3
from collections.abc import Callable
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runs.contract import Run
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead


class DbStatusReader:
    """`status`'s reads of the run database: one connection from `database.open_db_for_reading()`, every read inside
    one `read_snapshot` on it, and the connection closed on every path, a raise included. Nothing is written; with no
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
        replay: RunReplay,
    ) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._leases = leases
        self._projects = projects
        self._replay = replay

    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        """One run as `status` shows it, read in one snapshot whose first read is the events' head (`as_of_seq`).

        `run_id` `None` is `project`'s most recent run (`RunQueries.latest_run_id`); none gives a read with no `run_id`.
        With `project` given, a run of another project, or any run when `project` has no `projects` row, reads as
        absent: `run_id` set, no `tree`. `project` `None` finds the run whichever project recorded it. For a run found:
        `tree` is the loaded run's `model_dump()`; `is_live` is asked once, about the lease row, and never without one;
        a live lease's claims (key order) are read and its events are not; every control request is read in `seq`
        order; otherwise the events are compared with the tree, and a `JournalError` or `ValueError` while reading or
        replaying them is an `unreadable` check. Any other error propagates unchanged, a record's `ValueError` from
        loading the run among them.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._read(connection, run_id, project, is_live)
        finally:
            connection.close()

    def _read(
        self, connection: sqlite3.Connection, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]
    ) -> StatusRead:
        as_of_seq = self._events.head(connection=connection)
        store_id = self._database.store_id(connection)
        wanted = run_id
        if wanted is None:
            project_id = None if project is None else self._projects.lookup(project, connection=connection)
            wanted = self._queries.latest_run_id(project_id=project_id, connection=connection)
            if wanted is None:
                return StatusRead(as_of_seq=as_of_seq, store_id=store_id, run_id=None, tree=None)
        run = self._queries.load_run(wanted, connection=connection)
        if run is not None and project is not None:
            owner = self._queries.run_project_id(wanted, connection=connection)
            if owner != self._projects.lookup(project, connection=connection):
                run = None
        if run is None:
            return StatusRead(as_of_seq=as_of_seq, store_id=store_id, run_id=wanted, tree=None)
        lease = self._leases.read_lease(wanted, connection=connection)
        live = lease is not None and is_live(lease)
        claims = ()
        if lease is not None and live:
            claims = tuple(claim.key for claim in self._leases.held_claims(wanted, lease.token, connection=connection))
        return StatusRead(
            as_of_seq=as_of_seq,
            store_id=store_id,
            run_id=wanted,
            tree=run.model_dump(),
            lease=lease,
            live=live,
            claims=claims,
            requests=tuple(self._leases.control_requests(wanted, connection=connection)),
            events=EventCheck("live") if live else self._check(connection, wanted, run),
        )

    def _check(self, connection: sqlite3.Connection, run_id: str, run: Run) -> EventCheck:
        try:
            lines = self._events.run_lines(run_id, connection=connection)
            if not lines:
                return EventCheck("no_events")
            return EventCheck("compared", mismatches=tuple(self._replay.diverging(lines, run)))
        except (JournalError, ValueError) as error:
            return EventCheck("unreadable", error=str(error))
```

Note the order of B3 is kept: head, store id, (default run), load, ownership, lease, liveness, claims, requests,
events.

- [ ] **Step 6: Run the tests**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_status_reader.py`
Expected: all PASS. If `hand-edited-cancelled` or `stale` fails on the `Mismatch` value only, print
`_reader(...).read(...).events` and compare against `am`'s `RUN_CANCELLED_BY_HAND` (`test_cli.py`, search for it): the
expected value must be `am`'s, translated to `unlit`'s `Mismatch` fields; do not change `RunReplay`.

- [ ] **Step 7: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/adapters/db_status_reader.py tests/modules/runstore/adapters/test_db_status_reader.py
git commit -m "runstore: DbStatusReader reads a run's status in one snapshot on one connection (67137ec6)"
```

---

### Task 5: The ports, the service, the controller, the contract, the fakes (B5, B7)

**Files:**
- Create: `unlit/modules/runstore/application/ports/status_reader.py`, `repo_folders.py`, `processes.py`
- Create: `unlit/modules/runstore/application/services/status_service.py`
- Modify: `unlit/modules/runstore/application/controller.py` (empty today)
- Create: `unlit/modules/runstore/contract/commands.py`, `unlit/modules/runstore/contract/results.py`
- Modify: `unlit/modules/runstore/contract/__init__.py` (empty today)
- Create: `tests/fakes/fake_status_reader.py`, `tests/fakes/fake_repo_folders.py`, `tests/fakes/fake_processes.py`
- Create: `tests/modules/runstore/application/helpers.py`
- Test: `tests/modules/runstore/application/test_status.py` (new)

**Interfaces:**
- Consumes: Task 2's `UnknownRunError`, `RepoDirError`; Task 3's `StatusRead`, `EventCheck`, `status_payload`;
  `Clock` (`unlit/kernel/time.py`, `now() -> datetime`); `LeaseRow.is_live(*, now, here, pid_alive)`;
  `StoreSchemaError`, `StoreBusyError`, `CorruptJournalError` (`domain/errors.py`); `FakeClock(now)` (`tests/fakes/fake_clock.py`).
- Produces:
  - `StatusReader.read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead`
  - `RepoFolders.resolve(self, path: Path) -> tuple[Path, bool]`
  - `Processes.host(self) -> str`, `Processes.alive(self, pid: int) -> bool`
  - `StatusService(reader: StatusReader, folders: RepoFolders, clock: Clock, processes: Processes)`, `.status(run_id: str | None, repo_dir: Path | None) -> dict[str, object]`
  - `RunstoreController(status: StatusService)`, `.status(cmd: ShowStatus) -> StatusResult`
  - `ShowStatus(run_id: str | None, repo_dir: Path | None)`, `StatusShown(data: dict[str, object])`,
    `StatusRefused(kind: str, message: str)`, `StatusResult = StatusShown | StatusRefused`, all from `unlit.modules.runstore.contract`
  - `FakeStatusReader(runs=(), *, as_of_seq=0, store_id=None, raises=None)` with `StoredRun(run_id, project, tree, lease=None, claims=(), requests=(), events=EventCheck("no_events"))`;
    `FakeRepoFolders(folders: dict[Path, Path], real: set[Path])`; `FakeProcesses(host: str, alive: Mapping[int, bool])`

- [ ] **Step 1: Check the placements**

Run each: `uv run xarch where unlit/modules/runstore/application/ports/status_reader.py`,
`... ports/repo_folders.py`, `... ports/processes.py`, `... application/services/status_service.py`,
`... application/controller.py`, `... contract/results.py`, `uv run xarch where tests/fakes/fake_status_reader.py`,
`uv run xarch where tests/modules/runstore/application/test_status.py`.
Expected: ports may import `domain/` and `kernel/`; the service its `logic/`, `domain/`, `ports/`, `contract/`,
`kernel/`; the controller its services, `domain/`, `contract/`; `contract/` only itself, `domain/published`,
`kernel/`, and never uses `typing.Any`; the test is integration tier and may import `tests/fakes/`.

- [ ] **Step 2: The fakes**

Create `tests/fakes/fake_status_reader.py`:

```python
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead


@dataclass(frozen=True)
class StoredRun:
    """One run the fake holds: `project` is the folder of its `projects` row, `None` when that row is gone."""

    run_id: str
    project: Path | None
    tree: dict[str, object]
    lease: LeaseRow | None = None
    claims: tuple[str, ...] = ()
    requests: tuple[ControlRow, ...] = ()
    events: EventCheck = EventCheck("no_events")


class FakeStatusReader:
    """`StatusReader` over `runs`; a project's most recent run is the last of its runs given. With `raises`, every
    read raises it."""

    def __init__(
        self,
        runs: Iterable[StoredRun] = (),
        *,
        as_of_seq: int = 0,
        store_id: str | None = None,
        raises: BaseException | None = None,
    ) -> None:
        self.runs = list(runs)
        self.as_of_seq = as_of_seq
        self.store_id = store_id
        self.raises = raises

    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        if self.raises is not None:
            raise self.raises
        wanted = run_id
        if wanted is None:
            own = [run.run_id for run in self.runs if project is not None and run.project == project]
            if not own:
                return StatusRead(as_of_seq=self.as_of_seq, store_id=self.store_id, run_id=None, tree=None)
            wanted = own[-1]
        found = next(
            (run for run in self.runs if run.run_id == wanted and (project is None or run.project == project)), None
        )
        if found is None:
            return StatusRead(as_of_seq=self.as_of_seq, store_id=self.store_id, run_id=wanted, tree=None)
        live = found.lease is not None and is_live(found.lease)
        return StatusRead(
            as_of_seq=self.as_of_seq,
            store_id=self.store_id,
            run_id=wanted,
            tree=found.tree,
            lease=found.lease,
            live=live,
            claims=found.claims if live else (),
            requests=found.requests,
            events=EventCheck("live") if live else found.events,
        )
```

Create `tests/fakes/fake_repo_folders.py`:

```python
from pathlib import Path


class FakeRepoFolders:
    """`RepoFolders`: `folders` maps a path as given to what it resolves to (a path not in it resolves to itself);
    only the resolved paths in `real` are folders."""

    def __init__(self, folders: dict[Path, Path], real: set[Path]) -> None:
        self.folders = folders
        self.real = real

    def resolve(self, path: Path) -> tuple[Path, bool]:
        resolved = self.folders.get(path, path)
        return resolved, resolved in self.real
```

Create `tests/fakes/fake_processes.py`:

```python
from collections.abc import Mapping


class FakeProcesses:
    """`Processes` of a machine named `host`: `alive` answers only for the pids it was given and raises `KeyError` for
    any other, so a probe nobody expected fails the test."""

    def __init__(self, host: str, alive: Mapping[int, bool]) -> None:
        self._host = host
        self._alive = dict(alive)

    def host(self) -> str:
        return self._host

    def alive(self, pid: int) -> bool:
        return self._alive[pid]
```

- [ ] **Step 3: The helpers and the failing table**

Create `tests/modules/runstore/application/helpers.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.status_service import StatusService

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

HERE = "this-host"


def controller(
    reader: FakeStatusReader, folders: FakeRepoFolders | None = None, processes: FakeProcesses | None = None
) -> RunstoreController:
    return RunstoreController(
        status=StatusService(
            reader=reader,
            folders=FakeRepoFolders({}, set()) if folders is None else folders,
            clock=FakeClock(NOW),
            processes=FakeProcesses(HERE, {}) if processes is None else processes,
        )
    )
```

Create `tests/modules/runstore/application/test_status.py`:

```python
"""Use case: show one run's status."""
from datetime import timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown
from unlit.modules.runstore.domain.errors import CorruptJournalError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow
from unlit.modules.runstore.domain.status_read import EventCheck

REPO = Path("/work/repo")
OTHER = Path("/work/other")
STORE_ID = "0123456789abcdef0123456789abcdef"
AS_OF = 7

STORY = {
    "card_id": "story-1", "title": "The CLI", "level": 0, "status": "started", "tip_branch": None,
    "subtasks": [{
        "card_id": "card-1", "branch": "m1/task-card-1", "base_branch": "main", "status": "started", "worktree_path": None,
        "phases": [{
            "name": "implement", "kind": "agent", "status": "started", "started_at": NOW, "ended_at": None, "detail": None,
            "attempts": [{"n": 1, "status": "ok"}],
        }],
    }],
}
ROWS = [{"story": "story-1", "subtask": "card-1", "phase": "implement", "attempt": 1, "state": "ok"}]

REQUEST = ControlRow(run_id="run-a", seq=0, lease="t1", command="pause", requested_at=NOW - timedelta(minutes=1), handled_at=None)
REQUEST_VIEW = {"command": "pause", "requested_at": (NOW - timedelta(minutes=1)).isoformat(), "handled_at": None}

NO_EVENTS = {"checked": False, "reason": "no events", "mismatches": []}
CLEAN = {"checked": True, "reason": None, "mismatches": []}
LIVE = {"checked": False, "reason": "lease is live", "mismatches": []}
NO_CONTROL = {"lease": None, "requests": [], "claims": []}


def _tree(run_id: str, *, stories: tuple[dict, ...] = (STORY,), story_id: str | None = None,
          isolation_warning: str | None = None) -> dict[str, object]:
    return {
        "id": run_id, "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
        "status": "started", "started_at": NOW, "milestone_id": "m-1",
        "config": {"max_concurrent_stories": 4, "story_id": story_id, "isolation_warning": isolation_warning},
        "stories": list(stories),
    }


def _lease(*, host: str = HERE, pid: int = 41, age: float = 5.0) -> LeaseRow:
    return LeaseRow(
        run_id="run-a", token="t1", pid=pid, host=host, acquired_at=NOW - timedelta(minutes=5),
        heartbeat_at=NOW - timedelta(seconds=age), accepting=True,
    )


def _lease_view(lease: LeaseRow, live: bool) -> dict[str, object]:
    return {
        "pid": lease.pid, "host": lease.host, "heartbeat_at": lease.heartbeat_at.isoformat(), "accepting": True,
        "live": live, "acquired_at": lease.acquired_at.isoformat(),
    }


def _shown(tree: dict[str, object], *, rows: list[dict] = ROWS, control: dict = NO_CONTROL, integrity: dict = NO_EVENTS,
           warnings: list[str] | None = None) -> StatusShown:
    config = tree["config"]
    return StatusShown({
        "run": {
            "id": tree["id"], "workflow": "milestone", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m1/",
            "status": "started", "started_at": NOW, "story_id": config["story_id"],
        },
        "stories": tree["stories"],
        "rows": rows,
        "control": control,
        "warnings": [] if warnings is None else warnings,
        "integrity": integrity,
        "as_of_seq": AS_OF,
        "store_id": STORE_ID,
    })


def _reader(*runs: StoredRun) -> FakeStatusReader:
    return FakeStatusReader(runs, as_of_seq=AS_OF, store_id=STORE_ID)


def _raising(error: BaseException) -> FakeStatusReader:
    return FakeStatusReader(raises=error)


IN_REPO = FakeRepoFolders({REPO: REPO}, {REPO})
NOWHERE = FakeRepoFolders({}, set())
CWD = FakeRepoFolders({Path("."): REPO}, {REPO})
MISSING = FakeRepoFolders({Path("missing"): Path("/work/missing")}, set())
A_FILE = FakeRepoFolders({}, set())

A = _tree("run-a")
LIVE_LEASE, STALE_LEASE, AT_30, FOREIGN_HOST = _lease(), _lease(age=31), _lease(age=30), _lease(host="other-host", pid=99)
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
CORRUPT_ERROR = CorruptJournalError("journal line 3 is not JSON")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, events=EventCheck("compared"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), _shown(A, integrity=CLEAN), id="by-id-in-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A), StoredRun("run-b", OTHER, _tree("run-b")),
                           StoredRun("run-c", REPO, _tree("run-c"))), "folders": IN_REPO},
        ShowStatus(None, REPO), _shown(_tree("run-c")), id="latest-of-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": NOWHERE},
        ShowStatus("run-b", None), _shown(_tree("run-b")), id="machine-wide-asks-no-folder",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", None, _tree("run-b"))), "folders": NOWHERE},
        ShowStatus("run-b", None), _shown(_tree("run-b")), id="machine-wide-without-a-projects-row",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A)), "folders": CWD},
        ShowStatus(None, None), _shown(A), id="no-id-no-folder-is-the-current-folder",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", stories=()))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), _shown(_tree("run-a", stories=()), rows=[]), id="died-before-first-phase",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", story_id="story-1"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), _shown(_tree("run-a", story_id="story-1")), id="story-run",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, _tree("run-a", isolation_warning="fell back to direct"))), "folders": IN_REPO},
        ShowStatus("run-a", REPO), _shown(_tree("run-a", isolation_warning="fell back to direct"), warnings=["fell back to direct"]),
        id="isolation-warning",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, LIVE_LEASE, ("card:card-1",), (REQUEST,), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        _shown(A, control={"lease": _lease_view(LIVE_LEASE, True), "requests": [REQUEST_VIEW], "claims": ["card:card-1"]},
               integrity=LIVE),
        id="live-local-lease",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, STALE_LEASE, ("card:card-1",), (REQUEST,), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        _shown(A, control={"lease": _lease_view(STALE_LEASE, False), "requests": [REQUEST_VIEW], "claims": []}, integrity=CLEAN),
        id="stale-lease-claims-hidden",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, LIVE_LEASE, ("card:card-1",), (), EventCheck("compared"))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: False})},
        ShowStatus("run-a", REPO),
        _shown(A, control={"lease": _lease_view(LIVE_LEASE, False), "requests": [], "claims": []}, integrity=CLEAN),
        id="dead-pid-local-lease-is-not-live",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, FOREIGN_HOST, ("card:card-1",))),
         "folders": IN_REPO, "processes": FakeProcesses(HERE, {})},
        ShowStatus("run-a", REPO),
        _shown(A, control={"lease": _lease_view(FOREIGN_HOST, True), "requests": [], "claims": ["card:card-1"]}, integrity=LIVE),
        id="fresh-lease-of-another-host-is-live-without-a-probe",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-a", REPO, A, AT_30)), "folders": IN_REPO, "processes": FakeProcesses(HERE, {41: True})},
        ShowStatus("run-a", REPO),
        _shown(A, control={"lease": _lease_view(AT_30, True), "requests": [], "claims": []}, integrity=LIVE),
        id="heartbeat-exactly-30s-is-live",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": IN_REPO},
        ShowStatus("run-b", REPO),
        StatusRefused("UnknownRunError", "run 'run-b' is not in the projection for /work/repo (`unlit runs` lists the ones that are)"),
        id="unknown-in-project",
    ),
    pytest.param(
        {"reader": _reader(StoredRun("run-b", OTHER, _tree("run-b"))), "folders": IN_REPO},
        ShowStatus(None, REPO),
        StatusRefused("UnknownRunError", "no run has been recorded for /work/repo, so there is no most recent run to report on;"
                                         " pass a run id or start one with `run --card`"),
        id="no-run-in-project",
    ),
    pytest.param(
        {"reader": _reader(), "folders": NOWHERE},
        ShowStatus("run-x", None),
        StatusRefused("UnknownRunError", "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"),
        id="unknown-machine-wide",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": MISSING},
        ShowStatus(None, Path("missing")),
        StatusRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-missing",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": A_FILE},
        ShowStatus(None, Path("/work/file")),
        StatusRefused("RepoDirError", "--repo-dir '/work/file' is not a directory (resolved to /work/file)"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        {"reader": _raising(AssertionError("read before the folder was checked")), "folders": MISSING},
        ShowStatus("run-a", Path("missing")),
        StatusRefused("RepoDirError", "--repo-dir 'missing' is not a directory (resolved to /work/missing)"),
        id="repo-dir-refused-even-with-a-run-id",
    ),
    pytest.param({"reader": _raising(SCHEMA_ERROR)}, ShowStatus("run-a", None), StatusRefused("StoreSchemaError", str(SCHEMA_ERROR)),
                 id="store-schema"),
    pytest.param({"reader": _raising(BUSY_ERROR)}, ShowStatus("run-a", None), StatusRefused("StoreBusyError", str(BUSY_ERROR)),
                 id="store-busy"),
    pytest.param({"reader": _raising(CORRUPT_ERROR)}, ShowStatus("run-a", None),
                 StatusRefused("CorruptJournalError", "journal line 3 is not JSON"), id="corrupt-journal"),
    pytest.param({"reader": _raising(ValueError("1 validation error for Run"))}, ShowStatus("run-a", None),
                 StatusRefused("ValueError", "1 validation error for Run"), id="validation"),
])
def test_status(given, when, then):
    assert controller(**given).status(when) == then


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(_raising(RuntimeError("boom"))).status(ShowStatus("run-a", None))
```

The last test pins "anything else propagates, as in `am`" (B7). `AssertionError` in the `repo-dir-*` rows is not a
member of the handled list, so a read before the folder check fails the row loudly.

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest -q tests/modules/runstore/application/test_status.py`
Expected: collection ERROR: `ImportError: cannot import name 'RunstoreController'` (or `ModuleNotFoundError` for
`status_service`).

- [ ] **Step 5: The ports**

Create `unlit/modules/runstore/application/ports/status_reader.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.status_read import StatusRead


class StatusReader(Protocol):
    def read(self, run_id: str | None, project: Path | None, is_live: Callable[[LeaseRow], bool]) -> StatusRead:
        """Everything `status` shows of one run, read in one snapshot of the run database.

        `run_id` `None` is `project`'s most recent run. `project` is a resolved folder, and a run of another project
        reads as absent; `None` finds the run whichever project recorded it. `is_live` is asked at most once, about the
        run's lease row: a live lease's claims are read and its events are not. Writes nothing.
        """
        ...
```

Create `unlit/modules/runstore/application/ports/repo_folders.py`:

```python
from pathlib import Path
from typing import Protocol


class RepoFolders(Protocol):
    def resolve(self, path: Path) -> tuple[Path, bool]:
        """`path` with `~` expanded, made absolute, its symlinks followed and its `..` collapsed, and whether a folder
        exists there. Creates nothing."""
        ...
```

Create `unlit/modules/runstore/application/ports/processes.py`:

```python
from typing import Protocol


class Processes(Protocol):
    def host(self) -> str:
        """This machine's host name."""
        ...

    def alive(self, pid: int) -> bool:
        """Whether process `pid` exists on this machine."""
        ...
```

- [ ] **Step 6: The contract**

Create `unlit/modules/runstore/contract/commands.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ShowStatus:
    """Show one run: `run_id`, or the most recent run of `repo_dir`. `repo_dir` as typed; `None` with a `run_id` looks
    the run up across every project, and with no `run_id` means the current folder."""

    run_id: str | None
    repo_dir: Path | None
```

Create `unlit/modules/runstore/contract/results.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class StatusShown:
    """The run's status payload: `run`, `stories`, `rows`, `control`, `warnings`, `integrity`, `as_of_seq`,
    `store_id`, its values keeping their `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class StatusRefused:
    """`status` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


StatusResult = StatusShown | StatusRefused
```

Replace `unlit/modules/runstore/contract/__init__.py` (empty today) with:

```python
from unlit.modules.runstore.contract.commands import ShowStatus
from unlit.modules.runstore.contract.results import StatusRefused, StatusResult, StatusShown

__all__ = [
    "ShowStatus",
    "StatusShown",
    "StatusRefused",
    "StatusResult",
]
```

- [ ] **Step 7: The service**

Create `unlit/modules/runstore/application/services/status_service.py`:

```python
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runstore.application.logic.status import status_payload
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.status_reader import StatusReader
from unlit.modules.runstore.domain.errors import RepoDirError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class StatusService:
    def __init__(self, reader: StatusReader, folders: RepoFolders, clock: Clock, processes: Processes) -> None:
        self._reader = reader
        self._folders = folders
        self._clock = clock
        self._processes = processes

    def status(self, run_id: str | None, repo_dir: Path | None) -> dict[str, object]:
        """The status payload of `run_id`, or of `repo_dir`'s most recent run.

        A `run_id` with no `repo_dir` is looked up across every project and no folder is resolved. Otherwise `repo_dir`
        (the current folder when `None`) is resolved first, and `RepoDirError` raised before anything is read when it is
        no folder. A lease is live by the clock's `now` on this host, its pid probed only when the lease is this host's.
        No run to default to, or a run the read did not find, raises `UnknownRunError`.
        """
        root = None if run_id is not None and repo_dir is None else self._root(repo_dir or Path("."))
        now, here = self._clock.now(), self._processes.host()

        def is_live(lease: LeaseRow) -> bool:
            return lease.is_live(now=now, here=here, pid_alive=lease.host == here and self._processes.alive(lease.pid))

        read = self._reader.read(run_id, root, is_live)
        if read.run_id is None:
            raise UnknownRunError(None, root)
        if read.tree is None:
            raise UnknownRunError(read.run_id, root)
        return status_payload(read)

    def _root(self, given: Path) -> Path:
        resolved, is_folder = self._folders.resolve(given)
        if not is_folder:
            raise RepoDirError(given, resolved)
        return resolved
```

- [ ] **Step 8: The controller**

Write `unlit/modules/runstore/application/controller.py` (empty today):

```python
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusResult, StatusShown
from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    RepoDirError,
    StoreBusyError,
    StoreSchemaError,
    UnknownRunError,
)

_REFUSED = (UnknownRunError, RepoDirError, StoreSchemaError, StoreBusyError, CorruptJournalError, ValueError)


class RunstoreController:
    def __init__(self, status: StatusService) -> None:
        self._status = status

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=type(error).__name__, message=str(error))
        return StatusShown(data)
```

- [ ] **Step 9: Run the table**

Run: `uv run pytest -q tests/modules/runstore/application/test_status.py`
Expected: all PASS (22 rows + the propagation test).

- [ ] **Step 10: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` refuses `dict[str, object]` in `contract/` or the `Callable` parameter of the
`StatusReader` port, stop and report it to the maintainer (spec hand-off): do not move code or reshape the value to
escape the guard. If `--strict` says a fake is unused or a port's stand-in is missing, the fake's file name must be
`fake_<port in snake case>.py` with class `Fake<Port>`: check the names above against the message.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runstore/application unlit/modules/runstore/contract tests/fakes/fake_status_reader.py \
  tests/fakes/fake_repo_folders.py tests/fakes/fake_processes.py tests/modules/runstore/application/helpers.py \
  tests/modules/runstore/application/test_status.py
git commit -m "runstore: the status use case: StatusService, RunstoreController, contract and ports (67137ec6)"
```

---

### Task 6: The envelope, the command and the wiring (B8, B9, B10)

**Files:**
- Modify: `unlit/cli/terminal.py` (append)
- Create: `unlit/cli/commands/status.py`
- Modify: `unlit/cli/dependencies.py` (append)
- Modify: `tests/cli/conftest.py`
- Modify: `unlit/bootstrap/app.py` (imports, `App`, `build_app`, new `_runstore`, `_cli`)
- Modify: `unlit/bootstrap/main.py` (`finally`)
- Test: `tests/cli/test_terminal.py`, `tests/cli/commands/test_status.py` (new), `tests/acceptance/test_status.py` (new)

**Interfaces:**
- Consumes: Task 5's `RunstoreController`, `ShowStatus`, `StatusShown`, `StatusRefused`, `StatusService`, ports;
  Task 4's `DbStatusReader`; Task 2's `LocalRepoFolders`; `StoreLayout(data_dir).db_path`; `LocalProcesses` (`unlit/infra/processes.py`).
- Produces: `EXIT_ERROR = 3`, `engine_show(data: object, *, pretty: bool) -> None`,
  `engine_fail(kind: str, message: str, *, pretty: bool) -> NoReturn` in `unlit.cli.terminal` (the later read commands
  reuse them); `unlit.cli.commands.status.register(cli: typer.Typer) -> None`;
  `unlit.cli.dependencies.runstore_controller(ctx) -> RunstoreController`; `App.runstore`, `App.run_store`.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/cli/commands/status.py && uv run xarch where tests/cli/commands/test_status.py && uv run xarch where tests/acceptance/test_status.py`
Expected: `cli/` (may import any module's `application/controller.py` and `contract/`); rendering tier; acceptance
tier (imports only `bootstrap/`, no fakes).

- [ ] **Step 2: Write the failing `T` tests**

In `tests/cli/test_terminal.py`, change the imports to

```python
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import typer

from unlit.cli.terminal import EXIT_ERROR, engine_fail, engine_show, fail, refuse, render, show
```

and append:

```python
WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize("pretty, printed", [
    pytest.param(False, '{"data":{"a":"caf\\u00e9","b":"/r","t":"2026-10-07 12:00:00+00:00"},"ok":true}\n', id="compact"),
    pytest.param(
        True,
        '{\n  "data": {\n    "a": "caf\\u00e9",\n    "b": "/r",\n    "t": "2026-10-07 12:00:00+00:00"\n  },\n  "ok": true\n}\n',
        id="indented",
    ),
])
def test_engine_show_prints_am_s_envelope(capsys, pretty, printed):
    engine_show({"t": WHEN, "b": Path("/r"), "a": "café"}, pretty=pretty)
    assert capsys.readouterr().out == printed


@pytest.mark.parametrize("pretty, printed", [
    pytest.param(False, '{"error":{"message":"caf\\u00e9","type":"T"},"ok":false}\n', id="compact"),
    pytest.param(True, '{\n  "error": {\n    "message": "caf\\u00e9",\n    "type": "T"\n  },\n  "ok": false\n}\n', id="indented"),
])
def test_engine_fail_prints_the_error_envelope_and_exits_with_3(capsys, pretty, printed):
    with pytest.raises(typer.Exit) as caught:
        engine_fail("T", "café", pretty=pretty)
    assert (capsys.readouterr().out, caught.value.exit_code, EXIT_ERROR) == (printed, 3, 3)
```

Run: `uv run pytest -q tests/cli/test_terminal.py`
Expected: collection ERROR: `ImportError: cannot import name 'EXIT_ERROR'`.

- [ ] **Step 3: The terminal helpers**

Append to `unlit/cli/terminal.py`:

```python
EXIT_ERROR = 3
"""The exit code of an engine command that refused; `2` is Typer's usage error and `1` a board command's refusal."""


def _engine_text(envelope: dict[str, object], pretty: bool) -> str:
    if pretty:
        return json.dumps(envelope, indent=2, sort_keys=True, default=str)
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)


def engine_show(data: object, *, pretty: bool) -> None:
    """Show an engine command's answer: `{"ok": true, "data": data}` as one line of compact JSON with sorted keys, or
    indented by 2 with `pretty`; a value JSON has no type for (a `Path`, a `datetime`) is printed as its `str()`."""
    typer.echo(_engine_text({"ok": True, "data": data}, pretty))


def engine_fail(kind: str, message: str, *, pretty: bool) -> NoReturn:
    """Show an engine command's refusal, `{"ok": false, "error": {"type": kind, "message": message}}`, as
    `engine_show` prints; then exit with `EXIT_ERROR`."""
    typer.echo(_engine_text({"ok": False, "error": {"type": kind, "message": message}}, pretty))
    raise typer.Exit(EXIT_ERROR)
```

Run: `uv run pytest -q tests/cli/test_terminal.py`
Expected: all PASS (the existing board tests unchanged).

- [ ] **Step 4: Write the failing `C` test and wire the harness**

In `tests/cli/conftest.py`: add `from unlit.cli.commands import status as status_commands` (sorted, after
`snapshot`) and `from unlit.modules.runstore.application.controller import RunstoreController` (after `projects`);
give `_Obj.__init__` a last parameter `runstore: RunstoreController | None` stored as `self.runstore = runstore`; give
`build` a last keyword `runstore: RunstoreController | None = None`; add `status_commands.register(cli)` after
`cli.add_typer(refs_commands.app, name="ref")`; and pass it:
`return partial(CliRunner().invoke, cli, obj=_Obj(version, profile, projects, board, runstore))`.

Create `tests/cli/commands/test_status.py`:

```python
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown

WHEN = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)


def _shown(cmd: ShowStatus) -> StatusShown:
    return StatusShown({"run_id": cmd.run_id, "repo_dir": cmd.repo_dir, "at": WHEN})


def _refused(cmd: ShowStatus) -> StatusRefused:
    return StatusRefused("UnknownRunError", f"run {cmd.run_id!r} is not in the projection for {cmd.repo_dir}")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _shown, ["status", "run-a", "--repo-dir", "rel/dir"], 0,
        '{"data":{"at":"2026-10-07 12:00:00+00:00","repo_dir":"rel/dir","run_id":"run-a"},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _shown, ["status"], 0, '{"data":{"at":"2026-10-07 12:00:00+00:00","repo_dir":null,"run_id":null},"ok":true}\n',
        id="shown-without-arguments",
    ),
    pytest.param(
        _shown, ["status", "--pretty"], 0,
        '{\n  "data": {\n    "at": "2026-10-07 12:00:00+00:00",\n    "repo_dir": null,\n    "run_id": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--repo-dir", "~/x"], 3,
        '{"error":{"message":"run \'run-a\' is not in the projection for ~/x","type":"UnknownRunError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["status", "run-a", "--pretty"], 3,
        '{\n  "error": {\n    "message": "run \'run-a\' is not in the projection for None",\n    "type": "UnknownRunError"\n  },'
        '\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
])
def test_status_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(status=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)
```

`rel/dir` and `~/x` reach the controller as typed: the command resolves nothing.

Run: `uv run pytest -q tests/cli/commands/test_status.py`
Expected: collection ERROR: `ImportError: cannot import name 'status' from 'unlit.cli.commands'`.

- [ ] **Step 5: The command and its dependency**

Append to `unlit/cli/dependencies.py` (and add `from unlit.modules.runstore.application.controller import RunstoreController`
to its imports, sorted):

```python
def runstore_controller(ctx: typer.Context) -> RunstoreController:
    return ctx.obj.runstore
```

Create `unlit/cli/commands/status.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown


def status(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(None, metavar="[RUN_ID]", help="The run to report on. Defaults to the most recent."),
    repo_dir: Path | None = typer.Option(
        None,
        "--repo-dir",
        help="The repository whose projection is read (default: the current"
        " directory). Without it, a RUN_ID is looked up across every project.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Report one run as story / subtask / phase / attempt / state.

    With RUN_ID and no --repo-dir the run is found by id alone, whichever
    repository recorded it; with --repo-dir it must be that repository's.
    With no RUN_ID it is the most recent run of --repo-dir (default `.`).
    """
    match runstore_controller(ctx).status(ShowStatus(run_id, repo_dir)):
        case StatusShown(data):
            engine_show(data, pretty=pretty)
        case StatusRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `status` to `cli` as a top-level command."""
    cli.command()(status)
```

Run: `uv run pytest -q tests/cli`
Expected: all PASS.

- [ ] **Step 6: Write the failing acceptance tests (`X` 30-31)**

Create `tests/acceptance/test_status.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest


def _repo(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp / "repo").mkdir()


def _in_repo(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.chdir(tmp / "repo")


def _in_tmp(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.chdir(tmp)


def _home(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(tmp, monkeypatch)
    monkeypatch.setenv("HOME", str(tmp))


def _a_file(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp / "f").write_text("x", encoding="utf-8")


def _nothing(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    return None


def _newer_runs_db(tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _scoped(run_id: str, folder: Path) -> dict[str, object]:
    return _refused("UnknownRunError", f"run {run_id!r} is not in the projection for {folder} (`unlit runs` lists the ones that are)")


def _none_recorded(folder: Path) -> dict[str, object]:
    return _refused(
        "UnknownRunError",
        f"no run has been recorded for {folder}, so there is no most recent run to report on; pass a run id or start one"
        " with `run --card`",
    )


def _machine_wide(run_id: str) -> dict[str, object]:
    return _refused("UnknownRunError", f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)")


def _not_a_folder(given: str, resolved: Path) -> dict[str, object]:
    return _refused("RepoDirError", f"--repo-dir {given!r} is not a directory (resolved to {resolved})")


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, pretty, expected", [
    pytest.param(_repo, lambda t: ["status", "run-x", "--repo-dir", str(t / "repo")], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="unknown-in-project"),
    pytest.param(_repo, lambda t: ["status", "--repo-dir", str(t / "repo")], False,
                 lambda t: _none_recorded(t.resolve() / "repo"), id="no-run-in-project"),
    pytest.param(_nothing, lambda t: ["status", "run-x"], False, lambda t: _machine_wide("run-x"), id="unknown-machine-wide"),
    pytest.param(_in_repo, lambda t: ["status"], False, lambda t: _none_recorded(t.resolve() / "repo"),
                 id="no-arguments-from-an-empty-folder"),
    pytest.param(_in_tmp, lambda t: ["status", "run-x", "--repo-dir", "repo"], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="relative-repo-dir"),
    pytest.param(_home, lambda t: ["status", "run-x", "--repo-dir", "~/repo"], False,
                 lambda t: _scoped("run-x", t.resolve() / "repo"), id="home-repo-dir"),
    pytest.param(_nothing, lambda t: ["status", "--repo-dir", str(t / "missing")], False,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing"),
    pytest.param(_a_file, lambda t: ["status", "--repo-dir", str(t / "f")], False,
                 lambda t: _not_a_folder(str(t / "f"), t.resolve() / "f"), id="repo-dir-is-a-file"),
    pytest.param(_nothing, lambda t: ["status", "run-x", "--repo-dir", str(t / "missing")], False,
                 lambda t: _not_a_folder(str(t / "missing"), t.resolve() / "missing"), id="repo-dir-missing-with-run-id"),
    pytest.param(_nothing, lambda t: ["status", "run-x", "--pretty"], True, lambda t: _machine_wide("run-x"), id="pretty"),
    pytest.param(
        _newer_runs_db, lambda t: ["status", "run-x"], False,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_status(client, settings, tmp_path, monkeypatch, prepare, args, pretty, expected):
    prepare(tmp_path, monkeypatch)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (3, printed + "\n")
    assert set(json.loads(result.stdout)) == {"ok", "error"}
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


HELP = (
    "Report one run as story / subtask / phase / attempt / state.",
    "With RUN_ID and no --repo-dir the run is found by id alone, whichever repository recorded it; with --repo-dir it must be"
    " that repository's.",
    "[RUN_ID]",
    "The run to report on. Defaults to the most recent.",
    "The repository whose projection is read (default: the current directory). Without it, a RUN_ID is looked up across"
    " every project.",
    "Indent the JSON envelope.",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_status_help_is_am_s_with_unlit(client):
    own, root = _flat(client(["status", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bstatus\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
```

`_newer_runs_db` writes to `tmp/data/unlit/runs.db` because the acceptance `settings` fixture is
`Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")})`, whose `data_dir` is `XDG_DATA_HOME/unlit`.

Run: `uv run pytest -q tests/acceptance/test_status.py`
Expected: every row FAILS: the built app has no `status` command (`No such command 'status'`, exit 2).

- [ ] **Step 7: The wiring**

In `unlit/bootstrap/app.py`:

Add imports (sorted into the existing blocks):

```python
from unlit.cli.commands import status as status_commands
from unlit.infra.processes import LocalProcesses
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.local_repo_folders import LocalRepoFolders
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

Give `App` two more fields after `store: SqliteClient`:

```python
    runstore: RunstoreController
    run_store: SqliteClient
```

In `build_app`, after the `board = _board(...)` line add
`runstore, run_store = _runstore(settings=settings, files=files, clock=clock, ids=ids)`, and pass
`runstore=runstore, run_store=run_store,` to `App(...)` after `store=store,`.

Add after `_board`:

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds
) -> tuple[RunstoreController, SqliteClient]:
    db_path = StoreLayout(settings.data_dir).db_path
    run_store = SqliteClient(db_path, ())
    status_reader = DbStatusReader(
        database=RunsDatabase(db_path, ids),
        queries=RunQueries(run_store),
        events=DbEvents(run_store),
        leases=DbLeases(run_store),
        projects=DbProjects(run_store, files),
        replay=RunReplay(),
    )

    status_service = StatusService(
        reader=status_reader,
        folders=LocalRepoFolders(files),
        clock=clock,
        processes=LocalProcesses(),
    )

    return RunstoreController(status=status_service), run_store
```

In `_cli()`, add `status_commands.register(cli)` after `cli.add_typer(refs_commands.app, name="ref")`.

In `unlit/bootstrap/main.py`, make the `finally` close both stores:

```python
    finally:
        app.store.close()
        app.run_store.close()
```

- [ ] **Step 8: Run the acceptance tests and the CLI tests**

Run: `uv run pytest -q tests/acceptance/test_status.py tests/acceptance/test_app.py tests/cli`
Expected: all PASS. If `test_status_help_is_am_s_with_unlit` fails, print `client(["status", "--help"]).stdout` and
compare: Typer's rich help may wrap differently, but the words must be `am`'s; adjust only `_flat`'s set of removed
box characters, never the help text.

- [ ] **Step 9: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add unlit/cli/terminal.py unlit/cli/commands/status.py unlit/cli/dependencies.py unlit/bootstrap/app.py \
  unlit/bootstrap/main.py tests/cli/conftest.py tests/cli/test_terminal.py tests/cli/commands/test_status.py \
  tests/acceptance/test_status.py
git commit -m "status: the command, am's engine envelope with exit 3, and runstore wired over runs.db (67137ec6)"
```

---

### Task 7: The test maps and the README

**Files:**
- Create: `docs/project/engine-test-map/test_cli.md` (648 rows), `docs/project/engine-test-map/test_cli_read_only.md` (32 rows)
- Modify: `docs/project/engine-test-map/README.md` (milestone 2 table, milestone 2 findings, "Not yet brought over")

**Interfaces:**
- Consumes: the test names of Tasks 1-6, exactly as written there.
- Produces: the two maps the sibling cards 03.2.5.3-03.2.5.7 edit (they turn `left` rows into mapped ones).

Abbreviations both maps define in their `## Tests` intro: `L` is `tests/modules/runstore/application/logic/test_status.py`;
`R` is `tests/modules/runstore/adapters/test_db_status_reader.py`; `I` is `tests/modules/runstore/application/test_status.py`;
`C` is `tests/cli/commands/test_status.py`; `T` is `tests/cli/test_terminal.py`; `X` is `tests/acceptance/test_status.py`;
`F` is `tests/modules/runstore/adapters/test_local_repo_folders.py`; `ER` is `tests/modules/runstore/domain/test_errors.py`;
`D` is `tests/modules/runstore/adapters/test_runs_database.py`.

- [ ] **Step 1: Count the `am` tests and draft every row**

Save this script outside the worktree as `/tmp/draft_map.py` (it is a tool, not a deliverable; do not commit it):

```python
import ast
import sys
from pathlib import Path

OWNERS = {
    "status": "card 03.2.5.2", "runs": "card 03.2.5.3", "events": "card 03.2.5.4", "logs": "card 03.2.5.5",
    "watch": "card 03.2.5.6", "backup": "card 03.2.5.7", "export": "not brought over", "migrate": "not brought over",
    "run": "milestone 5", "resume": "milestone 5", "pause": "milestone 5", "cancel": "milestone 5",
    "reset": "milestone 5", "orchestrate": "milestone 5",
}
ATTRIBUTES = {
    "status_for": "status", "status_rows": "status", "status_payload": "status", "control_view": "status",
    "integrity_view": "status", "runs_for": "runs", "events_for": "events", "escalations_for": "events",
    "events": "events", "logs_for": "logs", "logs_payload": "logs", "select_logs": "logs", "_read_log_bytes": "logs",
    "LogsSelection": "logs", "logs_end_status": "logs", "_utf8_complete_length": "logs", "WATCH_POLL_SECONDS": "watch",
    "_emit_stream_line": "watch", "resume_run": "resume", "run_card": "run", "dry_run_payload": "run",
    "request_control": "pause", "select_resumable": "resume", "select_attempt": "resume", "mint_run_id": "run",
    "worktree_for": "run", "find_subtask": "resume", "orphan_attempts": "resume", "checkpoint_resume_phase": "resume",
    "drive_subtask": "run", "drive_subtask_async": "run", "launcher": "run", "_check_run_targets": "run",
    "run_detached_child": "run", "detach_card": "run", "preflight_card": "run", "refuse_claimed": "run",
}


def direct(node: ast.AST) -> list[str]:
    found: list[str] = []
    for child in ast.walk(node):
        word = None
        if isinstance(child, ast.List) and child.elts and isinstance(child.elts[0], ast.Constant):
            word = child.elts[0].value if child.elts[0].value in OWNERS else None
        if isinstance(child, ast.Attribute) and child.attr in ATTRIBUTES:
            word = ATTRIBUTES[child.attr]
        if word is not None and word not in found:
            found.append(word)
    return found


def called(node: ast.AST) -> set[str]:
    return {c.func.id for c in ast.walk(node) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}


tree = ast.parse(Path(sys.argv[1]).read_text())
helpers = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("test_")}


def commands(node: ast.AST, seen: set[str]) -> list[str]:
    found = direct(node)
    for name in sorted(called(node) & helpers.keys() - seen):
        seen.add(name)
        for word in commands(helpers[name], seen):
            if word not in found:
                found.append(word)
    return found


tests = sorted(
    (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")),
    key=lambda n: n.lineno,
)
for test in tests:
    found = commands(test, set())
    note = "; ".join(f"`{word}`: {OWNERS[word]}" for word in found) or "CHECK"
    print(f"| `{test.name}:{test.lineno}` | left | | {note} |")
```

Run:
`python3 /tmp/draft_map.py /home/mtts/Code/agent-manager-pin/tests/test_cli.py > /tmp/test_cli_rows.md && wc -l < /tmp/test_cli_rows.md && grep -c CHECK /tmp/test_cli_rows.md`
Expected: `648`, then `66` (the drafts the script could not place).
Run: `python3 /tmp/draft_map.py /home/mtts/Code/agent-manager-pin/tests/test_cli_read_only.py | wc -l`
Expected: `32`. The `ast` walk counts only real `def test_` functions, never one inside a string.

The draft is a starting point, not the map: every row is decided by reading the `am` test's body (which command or
`cli`/`runs` function it drives), and the note says who brings each name it drives.

- [ ] **Step 2: Write `test_cli.md`**

Create `docs/project/engine-test-map/test_cli.md` with this head:

```markdown
# Test map: `am` `tests/test_cli.py`

Source: `am` at `74cc2a0`, `tests/test_cli.py`. Card `67137ec6`.

## Findings

1. Both refusal texts that named `agent-manager runs` now name `unlit runs` (`ER::test_unknown_run_and_repo_dir_messages`
   rows `scoped`, `machine-wide`). None, by design.
2. The `Run` records belong to `runs`, so `DbStatusReader` hands the application `run.model_dump()`, and `L` works over
   hand-written dicts. That the reader's dict equals `status_payload`'s input is proved by
   `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head`. None, by design.
3. `now` is taken once, before the snapshot, not after the lease read; under an injected clock this is the same
   instant. None, by design.
4. Liveness reaches the adapter as a predicate (`is_live`), so the adapter still reads no claims and no events for a
   live lease (`R::test_the_lease_requests_and_claims_are_read_as_stored`,
   `R::test_the_events_are_checked_unless_the_lease_is_live` row `live`). None, by design.
5. The adapter catches `ValueError` where `am` caught `pydantic.ValidationError` (pydantic is not allowed in
   `adapters/`); every `ValueError` the replay raises is a `ValidationError`. None, by design.
6. `MigrationRequiredError` rows are `left`: no legacy database exists in `unlit`. None, by design.
7. No acceptance test shows a recorded run through the real wiring: no command writes `runs.db` until milestone 5, and
   an acceptance test may import only `bootstrap/`. The wiring is proved by `X::test_status` row `newer-runs-db`, the
   success path by `R` and `I`. Story S6's outside proof closes it.
8. `am`'s "never opens a journal" (`:15446`, `:15467`) is "no file under the data folder is read or created" here
   (`R::test_reading_writes_nothing`): `unlit`'s store has no journal-file reader on this path. None, by design.
9. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir` come over with this card, so their unit tests
   (`:82`, `:88`, `:94`, `:98`, `:106`, `:132`, `:141`) are mapped here, beside the 40 status rows the card names.
   None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `status_rows`, `status_payload`, `RUN_IDENTITY`, `control_view` | `unlit/modules/runstore/application/logic/status.py` |
| `_lease_fields` | `lease_fields` (public) in `application/logic/status.py` |
| `integrity_view` | split: the reading in `DbStatusReader` (`EventCheck`), the sentences in `integrity_view` |
| `status_for`, `_project_run` | `StatusService.status` + `DbStatusReader.read` |
| `resolve_repo_dir` | `StatusService` + `LocalRepoFolders` (+ `LocalFiles.expand_user`) |
| `UnknownRunError`, `RepoDirError` | `unlit/modules/runstore/domain/errors.py` |
| `render`, `ok_envelope`, `error_envelope`, `EXIT_ERROR` | `engine_show`, `engine_fail`, `EXIT_ERROR` in `unlit/cli/terminal.py` |
| `HANDLED` (for `status`) | `RunstoreController.status`'s refused errors |
| `status` (the command) | `unlit/cli/commands/status.py` |

## Tests
```

then the abbreviation paragraph above, then the table header `| \`am\` test | verdict | \`unlit\` test | note |` and
`|---|---|---|---|`, then all 648 rows in `am` line order. Use these rows verbatim for this card's 52 tests (they
replace the drafts of the same `name:line`):

```markdown
| `test_render_is_one_line_of_json_by_default:82` | reshaped | `T::test_engine_show_prints_am_s_envelope` | row `compact`; `render` is `engine_show` |
| `test_render_indents_under_pretty:88` | reshaped | `T::test_engine_show_prints_am_s_envelope` | row `indented` |
| `test_ok_envelope_matches_brds_shape:94` | reshaped | `T::test_engine_show_prints_am_s_envelope` | `{"ok": true, "data"}` as `engine_show` prints it |
| `test_error_envelope_carries_the_exception_class_name_and_message:98` | reshaped | `T::test_engine_fail_prints_the_error_envelope_and_exits_with_3`, `I::test_status` | the class name is `StatusRefused.kind` (rows `store-schema`, `store-busy`, `corrupt-journal`, `validation`) |
| `test_render_survives_a_path_in_the_payload:106` | reshaped | `T::test_engine_show_prints_am_s_envelope` | a `Path` and a `datetime` as `str()` |
| `test_resolve_repo_dir_returns_an_absolute_path:132` | reshaped | `F::test_resolve_names_the_real_folder_and_whether_it_is_one` | rows `absolute`, `relative`, `home`, `dotdot`, `symlink` |
| `test_resolve_repo_dir_refuses_a_path_that_is_not_a_directory:141` | reshaped | `F::test_resolve_names_the_real_folder_and_whether_it_is_one`, `ER::test_unknown_run_and_repo_dir_messages`, `I::test_status` | rows `missing`, `file`; row `repo-dir`; rows `repo-dir-missing`, `repo-dir-is-a-file` |
| `test_status_rows_are_one_row_per_attempt_in_tree_order:173` | reshaped | `L::test_status_rows_follow_the_tree` | row `one-per-attempt-in-tree-order`; a hand-written tree dict for the `Run` |
| `test_status_rows_show_a_phase_that_has_no_attempts_yet:257` | reshaped | `L::test_status_rows_follow_the_tree` | row `phase-without-attempts` |
| `test_status_rows_of_a_run_with_no_stories_are_empty:296` | reshaped | `L::test_status_rows_follow_the_tree` | row `no-stories` |
| `test_the_status_payload_survives_render_with_its_paths:300` | reshaped | `L::test_the_payload_has_eight_keys_and_survives_json_with_its_paths` | `json.dumps(..., default=str)` for `render` |
| `test_the_status_header_is_the_runs_identity_plus_story_id_and_not_its_config:350` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id` | row `card-run` |
| `test_the_status_header_of_a_story_run_carries_its_story_id_through_render:365` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id`, `I::test_status` | row `story-run`; row `story-run` |
| `test_the_status_payload_shows_a_recorded_isolation_warning_at_the_top_level:383` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty` | row `recorded` |
| `test_the_status_payload_of_a_run_without_a_warning_has_empty_warnings:396` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty` | row `none` |
| `test_status_prints_a_row_for_every_recorded_attempt:4538` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head`, `I::test_status` | row `by-id-in-project` |
| `test_status_with_no_run_id_renders_the_most_recent_run:4562` | reshaped | `R::test_the_default_run_is_the_projects_most_recent`, `I::test_status` | row `latest-of-project` |
| `test_status_for_an_unknown_run_id_is_an_envelope:4582` | reshaped | `I::test_status`, `X::test_status` | rows `unknown-in-project` |
| `test_status_with_no_run_id_against_a_project_with_no_runs_is_an_envelope:4599` | reshaped | `I::test_status`, `X::test_status` | rows `no-run-in-project` |
| `test_status_as_of_seq_is_the_events_head:4654` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head` | the key set: `L::test_the_payload_has_eight_keys_and_survives_json_with_its_paths` |
| `test_status_store_id_is_the_meta_store_id:4681` | reshaped | `R::test_a_run_reads_as_its_dumped_tree_at_the_events_head` | 32 hex, the `meta` value |
| `test_status_store_id_is_stable:4699` | reshaped | `R::test_store_id_is_stable_in_one_file_and_differs_across_files` | |
| `test_status_store_id_differs_across_databases:4716` | reshaped | `R::test_store_id_is_stable_in_one_file_and_differs_across_files` | |
| `test_status_reads_store_id_inside_the_snapshot:4729` | reshaped | `R::test_one_connection_is_opened_and_store_id_is_read_inside_its_transaction` | a `RunsDatabase` subclass for the spy |
| `test_status_never_shows_state_ahead_of_as_of_seq:4756` | reshaped | `R::test_nothing_committed_after_the_head_is_seen` | a `DbEvents` subclass commits after `head` |
| `test_status_default_run_is_chosen_inside_the_snapshot:4805` | reshaped | `R::test_the_default_run_is_chosen_inside_the_snapshot` | |
| `test_status_error_paths_are_unchanged_and_close_the_snapshot:4840` | reshaped | `R::test_the_connection_is_closed_on_every_path`, `X::test_status` | every error output is `{"ok", "error"}` only |
| `test_status_of_a_run_that_died_before_its_first_phase_is_ok_with_no_rows:4874` | reshaped | `L::test_status_rows_follow_the_tree`, `I::test_status` | row `no-phases`; row `died-before-first-phase` |
| `test_pretty_renders_through_the_cli:4906` | reshaped | `X::test_status`, `C::test_status_renders_the_controllers_answer` | row `pretty`; row `shown-pretty` |
| `test_runs_agrees_with_status_about_the_most_recent_run:4982` | left | `R::test_the_default_run_is_the_projects_most_recent` | the status half; the `runs` half: card 03.2.5.3 |
| `test_status_on_a_story_run_shows_its_story_id_and_no_config:5089` | reshaped | `L::test_the_header_is_the_runs_identity_plus_story_id`, `I::test_status` | rows `story-run` |
| `test_am_status_shows_a_recorded_isolation_warning:5109` | reshaped | `L::test_warnings_list_a_recorded_isolation_warning_or_are_empty`, `I::test_status` | row `recorded`; row `isolation-warning` |
| `test_runs_lease_is_status_control_lease_without_acquired_at:5623` | left | `L::test_lease_fields_are_the_lease_without_acquired_at` | the status half; the `runs` half: card 03.2.5.3 |
| `test_a_missing_repo_dir_is_an_envelope_for_both_read_commands:5826` | left | `I::test_status`, `X::test_status` | the status half (rows `repo-dir-missing`); the `runs` half: card 03.2.5.3 |
| `test_a_repo_dir_that_is_a_file_is_an_envelope_for_both_commands:5839` | left | `I::test_status`, `X::test_status` | the status half (rows `repo-dir-is-a-file`); the `runs` half: card 03.2.5.3 |
| `test_status_rows_and_header_show_a_stopped_run_verbatim:8479` | reshaped | `L::test_status_rows_follow_the_tree`, `L::test_the_header_is_the_runs_identity_plus_story_id` | row `stopped-run-verbatim`; row `stopped` |
| `test_the_status_payload_defaults_to_an_empty_control:10799` | reshaped | `L::test_control_view_shapes_the_lease_requests_and_claims` | row `no-lease` |
| `test_status_of_a_run_with_no_lease_shows_an_empty_control:10807` | reshaped | `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | row `no-lease`; row `latest-of-project` |
| `test_status_shows_the_lease_and_every_lifes_requests_in_seq_order:10831` | reshaped | `L::test_control_view_shapes_the_lease_requests_and_claims`, `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | rows `live`, `stale`; requests of every lease in `seq` order; row `live-local-lease` |
| `test_status_lists_the_claims_of_the_live_lease:12044` | reshaped | `R::test_the_lease_requests_and_claims_are_read_as_stored`, `I::test_status` | rows `live`, `stale`; rows `live-local-lease`, `stale-lease-claims-hidden` |
| `test_readers_never_take_a_lease_or_a_lock:12064` | left | `R::test_reading_writes_nothing` | the status half; the `runs` half: card 03.2.5.3; `logs`: card 03.2.5.5; the dry run: milestone 5 |
| `test_status_of_a_clean_run_is_checked_and_otherwise_unchanged:15380` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live`, `I::test_status` | row `clean`; row `by-id-in-project` |
| `test_status_reports_a_run_hand_edited_to_cancelled_as_one_foreign_mismatch:15410` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `hand-edited-cancelled` |
| `test_the_integrity_check_writes_no_row_and_no_file:15429` | reshaped | `R::test_reading_writes_nothing` | |
| `test_status_of_a_run_with_no_events_says_so_and_never_opens_a_journal:15446` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `no-events`; Finding 8 |
| `test_status_of_a_clean_run_with_its_journal_file_gone_is_still_checked_clean:15467` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `clean`: no journal file exists; Finding 8 |
| `test_an_event_payload_that_is_not_json_makes_the_events_unreadable:15480` | reshaped | `R::test_unreadable_events_say_why` | row `payload-not-json` |
| `test_events_without_a_run_upsert_are_unreadable_not_a_traceback:15498` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `no-run-upsert`, `am`'s exact text |
| `test_an_event_payload_that_fails_validation_is_unreadable:15521` | reshaped | `R::test_unreadable_events_say_why` | row `validation-error` |
| `test_an_event_of_another_kind_is_skipped_by_the_check:15537` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `other-kind-skipped` |
| `test_a_live_lease_is_not_checked_and_a_stale_one_is:15562` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live`, `I::test_status` | rows `live`, `stale`; rows `live-local-lease`, `stale-lease-claims-hidden` |
| `test_a_live_lease_never_reads_the_events:15577` | reshaped | `R::test_the_events_are_checked_unless_the_lease_is_live` | row `live`: a `DbEvents` subclass whose `run_lines` raises is never reached |
```

For every other row, decide by the test's body and write `left` with a note naming who brings each name it drives,
in this vocabulary only: `` `runs`: card 03.2.5.3``, `` `events`: card 03.2.5.4``, `` `logs`: card 03.2.5.5``,
`` `watch`: card 03.2.5.6``, `` `backup`: card 03.2.5.7``, `milestone 3` (`harness`), `milestone 4` (`steps`,
`runtime`, `workflow`), `milestone 5` (`run`, `resume`, `pause`, `cancel`, `reset`, `orchestrate`, `runs.py`),
`` `export` is not brought over``, `` `migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100)``.
For the 66 `CHECK` drafts, these are the usual answers (confirm each against its body):

- `mint_run_id`, `worktree_for`, `find_subtask`, `select_resumable`, `select_attempt`, `orphan_attempts`,
  `board_prefix_of`, `step_end_status`, `continuable_checkpoint`, `already_done*`, `dry_run_*`, `run_lease`,
  `request_*`/pause-cancel no-ops, `NotResumableError`, `not_resettable`, the `run --help` examples, the default lane
  count, `cli` and `orchestrate` importing cleanly: `milestone 5`.
- `test_handled_takes_a_corrupt_journal_but_not_every_journal_error:15170` and `test_handled_takes_store_busy_error:15178`:
  `left`, naming `I::test_status` rows `corrupt-journal` and `store-busy`, note "`status`'s members of `HANDLED`
  proved; `HANDLED` itself: milestone 5".
- `test_logs_hello_stays_schema_1:12701`: `` `logs`: card 03.2.5.5``. The `watch_follow_*` tests: `` `watch`: card 03.2.5.6``.

No row may keep `CHECK`, and every row's note must name an owner from the list above.

- [ ] **Step 3: Write `test_cli_read_only.md`**

Create `docs/project/engine-test-map/test_cli_read_only.md`:

```markdown
# Test map: `am` `tests/test_cli_read_only.py`

Source: `am` at `74cc2a0`, `tests/test_cli_read_only.py`. Card `67137ec6`.

## Findings

1. `:477`, `:634` (`MigrationRequiredError`) and `:496`, `:513` (`export`) are `left`: `migrate`, the migration marker
   and `export` are not brought over, and no legacy database exists in `unlit`. None, by design.
2. No acceptance test shows a recorded run through the real wiring; see [test_cli.md, Finding 7](test_cli.md#findings).

## Where each name went

As in [test_cli.md](test_cli.md#where-each-name-went).

## Tests

(the abbreviation paragraph of `test_cli.md`)

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_runs_on_an_unknown_repo_is_empty_and_creates_nothing:83` | left | | `runs`: card 03.2.5.3 |
| `test_status_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing:105` | reshaped | `X::test_status`, `R::test_with_no_database_nothing_is_created` | row `unknown-in-project`; row `by-id` |
| `test_status_without_a_run_id_on_an_unknown_repo_refuses_and_creates_nothing:120` | reshaped | `X::test_status`, `R::test_with_no_database_nothing_is_created` | row `no-run-in-project`; row `latest` |
| `test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing:148` | left | `R::test_a_database_without_a_store_id_reads_none_and_is_not_written` | the status half; the `runs` half: card 03.2.5.3 |
| `test_logs_on_an_unknown_repo_refuses_and_creates_nothing:174` | left | | `logs`: card 03.2.5.5 |
| `test_watch_of_an_unknown_run_refuses_and_creates_nothing:186` | left | | `watch`: card 03.2.5.6 |
| `test_watch_all_creates_nothing:193` | left | | `watch`: card 03.2.5.6 |
| `test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing:200` | left | | `run`: milestone 5 |
| `test_readers_see_a_run_while_a_writer_holds_a_write_transaction:227` | left | `R::test_a_writer_holding_a_write_transaction_does_not_hide_the_run` | the status half; the `runs` half: card 03.2.5.3 |
| `test_a_writer_still_creates_the_projection:251` | reshaped | `D::test_open_db_creates_runs_db_in_wal_mode_and_no_projects_folder` | the writer's `open_db` creates the file |
| `test_project_run_hides_a_run_another_project_recorded_in_the_same_file:262` | reshaped | `R::test_a_project_sees_only_its_own_runs` | row `other-projects-run` |
| `test_runs_and_status_of_one_repo_never_show_another_repos_run:324` | left | `R::test_the_default_run_is_the_projects_most_recent` | the status half; the `runs` half: card 03.2.5.3 |
| `test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written:351` | left | `R::test_a_project_sees_only_its_own_runs`, `R::test_reading_writes_nothing` | the status row; `logs`: card 03.2.5.5; `resume`, `reset`, `cancel`, `pause`: milestone 5 |
| `test_runs_all_projects_lists_every_repos_runs_and_writes_nothing:372` | left | | `runs`: card 03.2.5.3 |
| `test_runs_all_projects_ignores_a_repo_dir_that_does_not_exist:389` | left | | `runs`: card 03.2.5.3 |
| `test_runs_before_another_repos_run_is_unknown_unless_all_projects:401` | left | | `runs`: card 03.2.5.3 |
| `test_runs_all_projects_with_no_database_is_empty_and_creates_nothing:423` | left | | `runs`: card 03.2.5.3 |
| `test_runs_on_a_newer_machine_database_is_a_store_schema_error:437` | left | | `runs`: card 03.2.5.3 |
| `test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing:477` | left | | `migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100) |
| `test_export_refuses_an_unmigrated_machine_and_writes_nothing:496` | left | | `export` is not brought over |
| `test_export_of_an_unknown_run_creates_nothing:513` | left | | `export` is not brought over |
| `test_status_of_another_repos_run_without_repo_dir_reports_it_and_writes_nothing:540` | reshaped | `R::test_a_project_sees_only_its_own_runs`, `I::test_status` | row `machine-wide-finds-any`; row `machine-wide-asks-no-folder` |
| `test_status_run_without_repo_dir_from_a_cwd_with_no_project_reports_it:563` | reshaped | `I::test_status`, `R::test_a_project_sees_only_its_own_runs` | row `machine-wide-asks-no-folder`: the current folder plays no part; row `machine-wide-finds-any` |
| `test_status_of_an_unknown_run_without_repo_dir_refuses_and_creates_nothing:578` | reshaped | `X::test_status`, `I::test_status`, `R::test_with_no_database_nothing_is_created` | rows `unknown-machine-wide`; row `by-id-machine-wide` |
| `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing:592` | left | | `events`: card 03.2.5.4 |
| `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing:608` | left | | `events`: card 03.2.5.4 |
| `test_status_run_without_repo_dir_refuses_an_unmigrated_machine:634` | left | | `migrate` and the migration marker are not brought over (design §2 l. 37, §5 l. 100) |
| `test_status_without_run_id_or_repo_dir_reports_the_cwd_repos_latest:653` | reshaped | `X::test_status`, `I::test_status` | row `no-arguments-from-an-empty-folder`; row `no-id-no-folder-is-the-current-folder` |
| `test_status_run_with_a_relative_or_home_repo_dir_stays_scoped:666` | reshaped | `X::test_status`, `F::test_resolve_names_the_real_folder_and_whether_it_is_one`, `I::test_status` | rows `relative-repo-dir`, `home-repo-dir`; rows `relative`, `home`; row `unknown-in-project` |
| `test_status_run_with_a_repo_dir_that_is_not_a_directory_is_a_repo_dir_error:689` | reshaped | `X::test_status`, `I::test_status` | row `repo-dir-missing-with-run-id`; row `repo-dir-refused-even-with-a-run-id` |
| `test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing:703` | reshaped | `R::test_a_project_sees_only_its_own_runs`, `I::test_status` | row `machine-wide-without-a-projects-row`; same-named row |
| `test_status_of_an_unknown_run_without_repo_dir_honours_pretty:729` | reshaped | `X::test_status` | row `pretty` |
```

Before writing each read-only row, open the `am` test and confirm its note; a row whose `am` assertion is not covered
by the named `unlit` rows becomes `left` and a finding.

- [ ] **Step 4: Check both maps mechanically**

Run:

```bash
python3 - <<'EOF'
import ast, re
from pathlib import Path
pin = Path("/home/mtts/Code/agent-manager-pin/tests")
maps = Path("docs/project/engine-test-map")
for source, target in (("test_cli.py", "test_cli.md"), ("test_cli_read_only.py", "test_cli_read_only.md")):
    tree = ast.parse((pin / source).read_text())
    wanted = {f"{n.name}:{n.lineno}" for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")}
    rows = re.findall(r"^\| `(test_\w+:\d+)` \| (\w+) \| (.*?) \| (.*?) \|$", (maps / target).read_text(), re.M)
    names = [row[0] for row in rows]
    mapped = sum(1 for row in rows if row[1] != "left")
    assert set(names) == wanted and len(names) == len(wanted), (target, wanted ^ set(names))
    assert not any("CHECK" in row[3] or not row[3].strip() for row in rows if row[1] == "left"), target
    print(target, len(names), mapped, len(names) - mapped)
EOF
```

Expected: `test_cli.md 648 47 601` and `test_cli_read_only.md 32 12 20`. If a count differs because a row's verdict
changed while confirming it, use the printed numbers in Step 5. Then check every `unlit` test the maps name exists:

```bash
grep -ohE '`(L|R|I|C|T|X|F|ER|D)::test_[a-z0-9_]+`' docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md | sort -u
```

and for each name, `grep -n "def <name>" <its file>` finds it.

- [ ] **Step 5: The README**

In `docs/project/engine-test-map/README.md`:

1. Add two rows at the end of the "Milestone 2: the files mapped" table (after `test_queries.md`):

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6` | 648 | 47 | 601 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6` | 32 | 12 | 20 | 0 |
```

2. Append to "### Milestone 2 findings", after item 116:

```markdown
**test_cli.md (card `67137ec6`)**

117. The two refusal texts that named `agent-manager runs` name `unlit runs`. None, by design.
    [test_cli.md, Finding 1](test_cli.md#findings)
118. `DbStatusReader` hands the application `run.model_dump()`; the logic works over plain dicts. None, by design.
    [test_cli.md, Finding 2](test_cli.md#findings)
119. `now` is read once, before the snapshot. None, by design. [test_cli.md, Finding 3](test_cli.md#findings)
120. Liveness reaches the adapter as a predicate. None, by design. [test_cli.md, Finding 4](test_cli.md#findings)
121. The adapter catches `ValueError` for pydantic's `ValidationError`. None, by design.
    [test_cli.md, Finding 5](test_cli.md#findings)
122. `MigrationRequiredError` rows are left. None, by design. [test_cli.md, Finding 6](test_cli.md#findings)
123. No acceptance test shows a recorded run through the real wiring. Story S6.
    [test_cli.md, Finding 7](test_cli.md#findings)
124. "Never opens a journal" is "no file under the data folder is read or created". None, by design.
    [test_cli.md, Finding 8](test_cli.md#findings)
125. `render`, `ok_envelope`, `error_envelope` and `resolve_repo_dir`'s tests are mapped with `status`. None, by
    design. [test_cli.md, Finding 9](test_cli.md#findings)

**test_cli_read_only.md (card `67137ec6`)**

126. `migrate`, the migration marker and `export` rows are left. None, by design.
    [test_cli_read_only.md, Finding 1](test_cli_read_only.md#findings)
127. As item 123. [test_cli_read_only.md, Finding 2](test_cli_read_only.md#findings)
```

3. Under "## Not yet brought over", in the `2, runstore` row replace
   `` the read side of `cli.py` (`status`, `runs`, `events`, `watch`, `logs`, `backup`)`` with
   `` the read side of `cli.py` (`runs`, `events`, `watch`, `logs`, `backup`)``, and at the end of the paragraph that
   lists what milestone 2 brought over, before `` and `paths.py`
in part.``, add `` `cli.py`'s `status` (with `status_rows`, `status_payload`, `RUN_IDENTITY`, `control_view`,
   `_lease_fields`, `integrity_view`, `status_for`, `_project_run`, `render`, `ok_envelope`, `error_envelope`,
   `EXIT_ERROR`), `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`,``.

- [ ] **Step 6: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (the docs change no code; this confirms the branch end state).

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md \
  docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_cli.md and test_cli_read_only.md created; status rows mapped (67137ec6)"
```

---

## Self-review against the spec

- **B1** → Task 1 (eight methods, four tests; `DbProjects._reading`). **B2** → Task 2 (`expand_user`,
  `LocalRepoFolders`) + Task 5 (`RepoFolders` port, landed with its first user as the spec's hand-off allows).
  **B3** → Task 4. **B4** → Task 3. **B5** → Task 2 (errors), Task 5 (`I` rows with exact text). **B6** → Task 3.
  **B7** → Task 5. **B8** → Task 6 (`T`, `C`, command). **B9** → Task 6 (wiring, `main.py`, `X`). **B10** → Task 6's
  `X` table (refusal rows) + Task 5's `I` table (success rows); the success path through the real wiring is
  Finding 7 (story S6). **Maps / README** → Task 7.
- **Tests 1-31**: `E`/`Q`/`LS`/`P` 1 (Task 1; `E` is a single test, `P` two rows), `F` 2 and `ER` 3 (Task 2), `L` 4-9
  (Task 3; 7 adds `test_lease_fields_are_the_lease_without_acquired_at` for `lease_fields`), `R` 10-25 (Task 4; 23's
  two loose-text rows are the separate `test_unreadable_events_say_why`), `I` 26-27 (Task 5; adds rows
  `machine-wide-without-a-projects-row`, `dead-pid-local-lease-is-not-live` and the propagation test), `C` 28, `T` 29,
  `X` 30-31 (Task 6).
- **Deviations from the spec, flagged:** (1) the `RepoFolders` port lands in Task 5, not Task 2 (spec hand-off
  allows it); (2) `test_cli.md` maps seven more rows than the spec's 45 (`:82`-`:141`, the unit tests of `render`,
  `ok_envelope`, `error_envelope`, `resolve_repo_dir`, which this card brings over), so its counts are 47 mapped / 601
  left, recorded as Finding 9; (3) the spec's `_record` helper keywords `status`, `with_phases`, `story_id`,
  `isolation_warning` are dropped because no `R` test needs them (story id and warning are proved in `L` and `I`).
- **Placeholders:** none; the only drafted content is the 596 non-card rows of `test_cli.md`, which Task 7 drafts
  with a script and decides by a closed vocabulary, checked mechanically in Step 4.
- **Types:** `StatusRead`/`EventCheck` fields, `read(run_id, project, is_live)`, `status(run_id, repo_dir)`,
  `ShowStatus(run_id, repo_dir)`, `StatusShown(data)`, `StatusRefused(kind, message)`, `engine_show(data, *, pretty)`,
  `engine_fail(kind, message, *, pretty)` are spelled the same in every task.
- **Review Focus:** each of the five lines names the rows that pin it.
<!-- task-pipeline: validated -->
