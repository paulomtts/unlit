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
