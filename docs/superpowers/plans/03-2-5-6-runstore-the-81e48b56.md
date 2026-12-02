# 03.2.5.6 runstore: the `watch` command — spec

Card `81e48b56`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.5 (`d47a4cd8`, `logs`:
`Polls`, `SleepingPolls`, `stream_line`, `silence_stdout`, `stream_fail`, the `LogsFollowing`/`LogsBroken` pattern),
03.2.5.4 (`957604eb`, `events`: `event_line`, `DbEventsReader`, `RepoFolders.locate` for `--project`), 03.2.5.3 (`runs`:
`CliError`), 03.2.5.2 (`status`: `RunstoreController`, `engine_show`/`engine_fail`) and the readers of story S3
(`RunsDatabase`, `DbEvents`, `DbProjects`, `RunQueries`, `StoreLayout`), all done. Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source: `am` at `74cc2a0`,
the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`; `cli.py` is
`src/agent_manager/cli.py`; `test_cli.py` is `tests/test_cli.py`; `read_only.py` is `tests/test_cli_read_only.py`).
Never edited, imported or installed.

Card 03.2.5.2 created both maps (`docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`); this card
replaces every row, or part of a shared row, whose note names `card 03.2.5.6`.

## Intent

`unlit watch [RUN_ID] [--all] [--all-projects] [--project PATH] [--since SEQ] [--follow] [--since-seq GSEQ] [--from-now]
[--pretty]` comes over from `am watch` (`cli.py:3694-3790`), doing what it does, printing what it prints, exiting as it
exits. It is the fifth use case of `runstore`. What comes with it:

1. **One-shot**: `_check_watch_form` (`cli.py:3233-3250`), `watch_for` (`:3253-3343`).
2. **Follow**: `_watch_hello` (`:3365-3393`), `_WatchCursor` and `_watch_start` (`:3405-3415`), `_poll_watch`
   (`:3418-3451`), `_follow_watch` (`:3454-3500`), `_stream_watch` (`:3503-3558`). `WATCH_POLL_SECONDS`,
   `WATCH_MAX_POLLS`, `_watch_sleep`, `_emit_stream_line` and `_silence_stdout` came over with `logs` as `SleepingPolls`,
   `POLL_SECONDS`, `stream_line`, `silence_stdout` (`test_cli.md` Findings 21, 22). This card reuses them and adds no
   terminal helper.

What this card adds: a controller method, a service, one port with its adapter, a logic file, a domain value file, a
command, and the wiring, all where `logs` put the same things.

## Inherited constraints

| Constraint | Source |
|---|---|
| `watch` is one of the eleven commands, top level, same name, arguments and options as in `am` | design §5 l. 97-98; card |
| `runstore` takes the read sides of `cli` (`watch` among them); its database is `runs.db`, beside `unlit.db` | design §6 l. 131, 144; card |
| Pure code goes to `domain/` or `application/logic/`, outside access to `adapters/` behind a port, sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit`: `am watch` in a message becomes `unlit watch`, and the stderr prefix `am watch:` becomes `unlit watch:`; no other word changes | design §5 l. 112-116; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0, 1 and 3, and the event line with `gseq` are frozen | design §3, §5; card |
| The watch hello keeps `schema` 2 and its seven keys `event`, `schema`, `am`, `head`, `cursor_reset`, `store_id`, `runs_dir`. These are frozen by milestone 0's scenario checks, which no card may edit (`tests/scenario/feed_contract.py:41`, `:193`; `tests/scenario/detached_pause_resume.py:92`) | design §7 l. 192; card |
| A port lands in the card whose application code first uses it. `WatchReader` is used by `WatchService` here, and `Polls` already has a user | card |
| `pydantic` only where the profile allows it (`domain/`); `pygents` and `grafo` are not used | design §6 l. 152-154; card |
| Code that reads the database or sleeps is not pure, so it goes behind a port with an adapter | card |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test is loosened | card |
| Tests are reshaped into this repository's tiers: no private names, no monkeypatching of a product module, nothing skipped or xfailed, and no wall-clock assertion (polls are counted through an injected `Polls`) | design §7 l. 177-181; card |
| The test map: each `am` test this card names maps to the `unlit` test that proves the same thing, or is `left` with the reason; a behaviour no test proves is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are all green at the end of every task | card |

## Placement

Each row was checked with `uv run xarch where`. Run it again before creating each file.

| What | Goes to | Its test (tier) |
|---|---|---|
| `WatchStart`, `WatchPoll` (values) | `unlit/modules/runstore/domain/watch_read.py` | through `R`, `I` |
| `check_watch_request`, `watch_hello`, `start_cursor`, `watch_lines` | `unlit/modules/runstore/application/logic/watch.py` | `L` = `tests/modules/runstore/application/logic/test_watch.py` (unit) |
| `WatchReader` port | `unlit/modules/runstore/application/ports/watch_reader.py` | through `I` |
| `DbWatchReader` | `unlit/modules/runstore/adapters/db_watch_reader.py` | `R` = `tests/modules/runstore/adapters/test_db_watch_reader.py` (unit) |
| `WatchService` | `unlit/modules/runstore/application/services/watch_service.py` | `I` |
| `RunstoreController.watch` | `unlit/modules/runstore/application/controller.py` (modified) | `I` = `tests/modules/runstore/application/test_watch.py` (integration) |
| `WatchEvents`, `WatchShown`, `WatchFollowing`, `WatchBroken`, `WatchRefused`, `WatchResult` | `contract/commands.py`, `contract/results.py`, exported from `contract/__init__.py` | through `I`, `C` |
| the `watch` command and `register(cli)` | `unlit/cli/commands/watch.py` | `C` = `tests/cli/commands/test_watch.py` (rendering) |
| `_runstore(...)` builds the watch reader, polls and service; `_cli()` registers `watch` after `logs` | `unlit/bootstrap/app.py` (modified) | `X` = `tests/acceptance/test_watch.py` (acceptance) |
| fake | `tests/fakes/fake_watch_reader.py` (new); `FakePolls` reused | — |
| helpers | `tests/modules/runstore/application/helpers.py`: `controller(...)` gains `watch_reader=`, `watch_polls=`; `tests/cli/conftest.py`: `watch_commands.register(cli)` after `logs` | — |

`xarch where` lets `application/logic/` import only `runstore`'s own `logic/` and `domain/` and `kernel/`, so
`logic/watch.py` imports `event_line` from `logic/events.py`. `adapters/` may not call `.expanduser()` or `.resolve()`,
so `--project` is located by `RepoFolders.locate` in the service, as `EventsService` does (`test_cli.md` Finding 16), and
the adapter's `DbProjects.lookup` takes the located path. If `xarch check` refuses a placement, the planner follows
its `fix:` line, not another folder.

## Behaviour

### B1. Values (`domain/watch_read.py`)

```python
@dataclass(frozen=True)
class WatchStart:
    head: int
    store_id: str | None

@dataclass(frozen=True)
class WatchPoll:
    project_id: int | None
    rows: tuple[EventRow, ...]
```

`WatchStart` is the read a stream starts from: the machine-wide head and the database's store id (`0, None` with no
`runs.db`). `WatchPoll` is one poll: the rows above the cursor in `seq` order, and the `--project` id the poll knew,
`None` while the project has no `projects` row.

### B2. The rules (`application/logic/watch.py`)

- `check_watch_request(run_id: str | None, all_runs: bool, project: Path | None, since: int | None, since_seq: int |
  None, from_now: bool, follow: bool) -> None` raises the first failing check as `CliError`. The order is `am`'s
  (`cli.py:3233-3250`, `:3301-3324`):
  1. `project` and `run_id` both given: `--project cannot be combined with RUN`.
  2. `project` and `all_runs`: `--project cannot be combined with --all or --all-projects`.
  3. Not exactly one of `run_id`, `all_runs` and `project` given: `give exactly one of RUN_ID, --all (or --all-projects)
     or --project: `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every project, `unlit watch
     --project PATH` one repository's runs`. This is the only text that changes from `am`'s (design §5).
  4. `since` below 0: `--since must be 0 or more, got {since}`.
  5. `since_seq` below 0: `--since-seq must be 0 or more, got {since_seq}`.
  6. `from_now` with `since` given, `0` included: `--from-now and --since are exclusive: --from-now skips the whole
     backlog, --since picks where in it to start; give one of them`.
  7. `from_now` with `since_seq` given, `0` included: `--from-now and --since-seq are exclusive: --from-now starts at
     head, --since-seq resumes after a cursor you already hold; give one of them`.
  8. `from_now` without `follow`: `--from-now needs --follow: it skips the backlog of a stream, and without --follow
     there is only the backlog`.

  `None` means "not given". The empty string is a `run_id`.
- `start_cursor(head: int, from_now: bool, since_seq: int | None) -> tuple[int, bool]` returns `(start_gseq,
  cursor_reset)` (`cli.py:3533-3537`). `cursor_reset` is `since_seq is not None and since_seq > head`. `start_gseq` is
  `head` when `from_now` or `cursor_reset`, and `since_seq or 0` otherwise. A `since_seq` equal to `head` is no reset.
- `watch_hello(version: str, start: WatchStart, cursor_reset: bool, runs_dir: Path) -> dict[str, object]` returns
  `{"event": "watch", "schema": 2, "am": version, "head": start.head, "cursor_reset": cursor_reset, "store_id":
  start.store_id, "runs_dir": str(runs_dir)}`. These are the seven keys exactly. `schema` and `head` are `int`s.
- `watch_lines(rows: Sequence[EventRow], since: int) -> list[dict[str, object]]` returns `event_line(row)` for each row
  whose `run_seq > since`, in the given order. A row the journal line refuses raises its `ValidationError`.

### B3. The port and its adapter

```python
class WatchReader(Protocol):
    def start(self) -> WatchStart: ...
    def check_run(self, run_id: str) -> None: ...
    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]: ...
    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll: ...
```

**`DbWatchReader(database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects)`** works like
`DbEventsReader`. Each method opens its own connection from `database.open_db_for_reading()` and makes all its reads
inside one `read_snapshot`. The connection is closed on every path, a raise included. Nothing is written. With no
`runs.db`, the in-memory database answers and nothing is created on disk.

- `start`: `WatchStart(events.head(connection=c), RunsDatabase.store_id(c))`. With no `runs.db` this is `(0, None)`
  (`cli.py:3405-3415`).
- `check_run`: raises `UnknownRunError(run_id, None)` unless `queries.run_known(run_id, connection=c)`. A run is
  known by an `events` row or a `runs` row. A path-like id such as `../escape`, `a/b`, `.`, `..` or `""` is never
  joined onto a path, so it is simply unknown (`cli.py:2700-2705`).
- `read` (the one-shot, `cli.py:3328-3343`): within one snapshot, with `run_id` given, `check_run`'s refusal comes
  first. With `project` given, `projects.lookup(project, connection=c)`, and `None` → `()`. Then `events.read(after_seq=
  after_seq, run_id=run_id, project_id=…, connection=c)` as a tuple.
- `poll` (`cli.py:3418-3451`): within one snapshot, when `project` is given and `project_id` is `None`, look the
  project up, and if it is still `None` return `WatchPoll(None, ())` without reading rows. Otherwise read the rows
  above `after_seq`, narrowed by `run_id` and the project id, and return them with that id.

An uncommitted write held by another connection neither blocks a read nor shows in it (`:12551`). `StoreSchemaError`,
`StoreBusyError` and a row's decoding `ValueError` propagate.

### B4. The service (`WatchService(reader, folders, polls, version: str, runs_dir: Path)`)

`version` and `runs_dir` are given when the service is built (B7): `version` is the installed `unlit` version, and
`runs_dir` is `StoreLayout(settings.data_dir).runs_path`.

**`show(run_id, all_runs, project, since: int | None, since_seq: int | None) -> dict[str, object]`**, with `from_now`
false and `follow` false for the check:

1. `check_watch_request(...)` runs before anything is asked: no folder is located and no database is opened.
2. `located = folders.locate(project)[0]` when `project` is given. `~` is expanded and the path resolved. A path that is
   missing, a file, or a symlink is never refused.
3. `rows = reader.read(run_id, located, since_seq or 0)`.
4. Returns `{"events": watch_lines(rows, since or 0)}`. There is no `head` and no hello field (`:13158`).

**`follow(run_id, all_runs, project, since, since_seq, from_now) -> tuple[dict[str, object], Iterator[dict[str,
object]]]`**, in this order (`cli.py:3770-3790`):

1. `check_watch_request(..., follow=True)`.
2. `located` as in `show`.
3. With `run_id`: `reader.check_run(run_id)`. This short snapshot is the only read before the start read, and `--all`
   and `--project` skip it.
4. `start = reader.start()`. Its failure (a newer schema, a busy database) is a refusal, made before any stream line.
5. `start_gseq, reset = start_cursor(start.head, from_now, since_seq)`.
6. Returns `(watch_hello(version, start, reset, runs_dir), stream)`. Nothing of the stream runs until it is iterated.

**The stream** (`_follow_watch`, `cli.py:3454-3500`). One cursor spans every poll. It holds the `gseq` (starting at
`start_gseq`) and the project id (starting at `None`). In this order:

1. Unless `from_now`, one poll at once: the backlog.
2. Then, while `polls.wait()` is `True`, one poll after each wait. When it returns `False`, the stream stops with no
   further line.

One poll: `read = reader.poll(gseq, run_id, located, project_id)`, then `project_id = read.project_id`. For each row in
order, `gseq = row.seq`, whether or not the row is emitted. The row is yielded as `event_line(row)` when `run_seq >
since` (`since` is `0` when not given).

As a result:

- No row is emitted twice, and none committed above the cursor is skipped, however runs interleave.
- A row `--since` filters out still moves the cursor, so the next poll reads after it (`:12872`).
- A `runs.db` created after the start is read by the next poll (`:12927`).
- A `--project` with no row is looked up on every poll until it has one (`:12954`, `:13769`).
- `--from-now` and a reset each start at `head`, so every row committed after the start is emitted, and a run created
  later is emitted from its first event (`:13361`, `:13606`).
- A reset changes only where the cursor starts: `RUN`, `--project` and `--since` still filter (`:13652`).
- A row that fails to decode, or a busy or replaced-with-newer-schema database met mid-stream, raises out of the
  iteration after the lines before it.

### B5. The controller and the contract

`RunstoreController(status, runs, events, logs, watch: WatchService)`; `watch(cmd: WatchEvents) -> WatchResult`:

1. `cmd.follow` → `WatchFollowing(hello, lines)`. `lines` is the service's stream wrapped so that a `_REFUSED` error
   raised while iterating ends it with one `WatchBroken(kind=type(error).__name__, message=str(error))` item. Other
   exceptions (`KeyboardInterrupt`, `BrokenPipeError`) propagate unchanged.
2. Otherwise `WatchShown(data)`.
3. A `_REFUSED` error raised before the return in 1, or in 2, → `WatchRefused(kind, message)`. `pydantic`'s
   `ValidationError` is a `ValueError`, so it is in `_REFUSED`.

The planner may generalise `_until_refused` to take the broken-item type, provided `logs` yields exactly what it does
now.

Contract:

- `WatchEvents(run_id: str | None, all_runs: bool, project: Path | None, since: int | None, follow: bool, since_seq:
  int | None, from_now: bool)`. `all_runs` is `--all` or `--all-projects`. `project` is as typed, and each `None` means
  "not given".
- `WatchShown(data: dict[str, object])`.
- `WatchFollowing(hello: dict[str, object], lines: Iterator[dict[str, object] | WatchBroken])`.
- `WatchBroken(kind: str, message: str)` and `WatchRefused(kind: str, message: str)`.
- `WatchResult = WatchShown | WatchFollowing | WatchRefused`.

All of them are added to `__all__`.

### B6. The command (`unlit/cli/commands/watch.py`)

`register(cli)` registers it at the top level as `watch`, with `am`'s arguments, options, help strings and docstring
verbatim (`cli.py:3694-3755`; none of them names `am`):

- `RUN_ID`: `run_id: str | None`, default `None`, `metavar="[RUN_ID]"`, help `The run whose events are read. Omit it
  and pass --all, --all-projects or --project.`
- `--all` (`all_runs`): `Read every run's events, of every project.`
- `--all-projects`: `Read every run's events, of every project (the same as --all).`
- `--project` (`Path | None`, `metavar="PATH"`): `Read only the runs of this repository. A path that never ran has no
  events.`
- `--since` (`int | None`, `metavar="SEQ"`): `Only events whose per-run seq is greater than SEQ (default 0); across
  runs, each run's own seq.`
- `--follow`: `Keep printing events, one JSON object per line, until interrupted.`
- `--since-seq` (`int | None`, `metavar="GSEQ"`): `Only events whose global gseq is greater than GSEQ: resume after the
  last gseq you read. Exclusive with --from-now.`
- `--from-now`: `With --follow, skip the backlog: print only events appended after the command starts. Exclusive with
  --since and --since-seq.`
- `--pretty`: `Indent the JSON envelope.`
- The docstring is `am`'s two paragraphs (`cli.py:3741-3751`), verbatim.

Body: `match runstore_controller(ctx).watch(WatchEvents(run_id, all_runs or all_projects, project, since, follow,
since_seq, from_now))`:

- `WatchShown(data)` → `engine_show(data, pretty=pretty)`.
- `WatchRefused(kind, message)` → `engine_fail(kind, message, pretty=pretty)`, which is one envelope at exit 3.
- `WatchFollowing(hello, lines)` → inside one `try`: `stream_line(hello)`, then for each item, a `WatchBroken` →
  `stream_fail("watch", message)`, so stderr gets `unlit watch: …` and the exit is 3; any other item →
  `stream_line(item)`.
  - `except KeyboardInterrupt` → return: exit 0, nothing on stderr.
  - `except BrokenPipeError` → `silence_stdout()`, then return: exit 0, nothing on stderr.

`--pretty` never changes a stream byte. A non-integer `--since` or `--since-seq` and an unknown option are typer's
usage error (exit 2, no envelope).

### B7. The wiring

`bootstrap/app.py`:

- `build_app` reads `importlib.metadata.version("unlit")` once and hands it both to `App.version` and to
  `_runstore(..., version=...)`.
- `_runstore` also builds `DbWatchReader(database=database, queries=queries, events=events, projects=projects)` and
  `WatchService(reader=..., folders=folders, polls=SleepingPolls(), version=version, runs_dir=layout.runs_path)`. This
  is a `SleepingPolls` of its own, not the one `logs` uses. It passes `watch=` to `RunstoreController`.
- `_cli()` calls `watch_commands.register(cli)` after `logs`.
- Building the app opens no file.

### B8. What the command shows, end to end

| Given | `unlit watch ...` | Output | Exit |
|---|---|---|---|
| events of several runs and projects | `RUN` | `{"ok": true, "data": {"events": [...]}}`: that run's lines, ascending `gseq`, each a journal line plus `gseq` | 0 |
| | `--all` / `--all-projects` / both | every project's lines in `gseq` order | 0 |
| | `--project P` (any spelling of one folder: absolute, `~/…`, `../`, relative, a symlink) | that project's runs only | 0 |
| | `--project` naming a missing path, a file, or a folder that never ran | `{"events": []}`; no `projects` row added | 0 |
| | `--since N` | only rows with `run_seq > N`, per run | 0 |
| | `--since-seq G` | only rows with `gseq > G`; `G` at or above head gives `[]`; `0` is the same as not given | 0 |
| a run known only by its `runs` row, or only by lease events | `RUN` | `[]` / those events | 0 |
| no `runs.db` | `--all`, `--project P` | `{"events": []}`; nothing created | 0 |
| | `RUN` (unknown, or path-like) | `UnknownRunError`, `` run 'X' is not in the projection (`unlit runs --all-projects` lists the ones that are) ``; nothing created | 3 |
| | a form, value or `--from-now` refusal (B2) | `CliError`, one envelope, no hello, no poll, database never opened | 3 |
| | `--follow` | the hello, then the backlog lines (unless `--from-now`), then each later line | 0 on Ctrl-C or a closed pipe |
| | `--follow --since-seq G`, `G` > head | hello `cursor_reset: true`, every line after head | 0 |
| `runs.db` of a newer schema | any form, `--follow` included | `StoreSchemaError` envelope; no hello; file unchanged | 3 |
| a row that cannot be decoded is committed mid-stream | `--follow` | the lines so far; one line `unlit watch: <message>` on stderr | 3 |
| any envelope | `--pretty` | the same envelope, indented | same |

In every row nothing is written: no row, lease, lock, file or folder.

## Tests

The test files are:

- `L` `tests/modules/runstore/application/logic/test_watch.py`
- `R` `tests/modules/runstore/adapters/test_db_watch_reader.py`
- `I` `tests/modules/runstore/application/test_watch.py`
- `C` `tests/cli/commands/test_watch.py`
- `X` `tests/acceptance/test_watch.py`

Rules for all of them:

- No private name.
- No monkeypatching of a product module. `am`'s patched `_watch_sleep`, `WATCH_MAX_POLLS`, `_emit_stream_line`,
  `store_events.read` and `store_events.head` become `FakePolls`, a lines iterator that raises, and `FakeWatchReader`'s
  recorded calls.
- No wall-clock assertion, and nothing skipped.
- Rows of one shape are one parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `L` | unit | pure functions; rows built by hand as `EventRow`s; no I/O |
| `R` | unit | `xarch where` gives `adapters/` tests this tier; real SQLite under `tmp_path`, rows written with `DbEvents`/`DbProjects` as `test_db_events_reader.py` does |
| `I` | integration | one use case through the real controller with its ports faked; one `given`/`when`/`then` table per Result shape, a row per path with an `id` |
| `C` | rendering | terminal output and exit codes only; injects a fake controller through `tests/cli/conftest.py` |
| `X` | acceptance | the app built by `bootstrap/`, one command, output and exit code; seeds only files under `tmp_path`. A `--follow` that reaches the stream would never end under the unbounded `SleepingPolls`, so `X` drives only paths that end before the hello or never stream |

### `L`

1. `test_check_watch_request_refuses_in_am_s_order` has one row per check with its exact text. These are the 11 rows of
   `:12590` (`WATCH_*` texts with `unlit watch`). They also include `since-negative` (`:12386`), `since-seq-negative`
   (`:13507`), and the ordering rows of `:13523`:
   - `since-before-since-seq`
   - `since-seq-before-from-now`
   - `from-now-since-before-since-seq`
   - `from-now-since-seq-before-no-follow`
   - `form-first`

   It ends with the `--from-now` rows `from-now-since-0`, `from-now-since-2` and `from-now-since-and-no-follow`
   (`:13235`), `from-now-without-follow` (`:13262`), and `from-now-since-seq-0`, `-2` (`:13481`).
2. `test_check_watch_request_accepts`: `since=0` without `from_now` (`:13274`); `since_seq=0`; each selector alone; the
   empty-string `run_id`.
3. `test_start_cursor` has these rows:
   - `no-since-seq` → `(0, False)`
   - `since-seq-below-head` → `(g, False)`
   - `since-seq-at-head` → `(head, False)` (`:13606`)
   - `since-seq-above-head` → `(head, True)`
   - `from-now` → `(head, False)`
   - `empty-machine-from-now` → `(0, False)` (`:13399`)
4. `test_watch_hello_is_schema_2` (`:12657`): the exact dict; `type(schema) is int`; seven keys; `store_id` `None`
   kept.
5. `test_watch_lines`: `since` filters by each run's own `run_seq` (`:12358`); a line is `event_line(row)` with
   `EVENT_LINE_KEYS` (`:12327`); a legacy `cancelled` payload passes unchanged (`:12707`); a row whose kind the journal
   line refuses raises `ValidationError`.

### `R`

6. `test_start_reads_head_and_store_id`: rows `recorded` (head, the database's store id) and `no-database` (`(0,
   None)`; nothing created, `:13071`).
7. `test_check_run`: rows `known-by-events`, `known-by-runs-row-only` (`:12407`), `known-by-lease-events` (`:12423`),
   `unknown` (`:12395`), and path-like ids `../escape`, `a/b`, `.`, `..`, `""` (`:12459`, with a bad journal planted
   one level above `runs/` that is never read).
8. `test_read`: rows `one-run` (`:12327`), `every-project-in-gseq-order` (`:12472`), `one-project`, `project-unknown`
   (`:12497`), `after-seq` (`:13435`), `after-seq-at-head`, `after-seq-above-head`, `unknown-run-refused`. A run with
   no journal file is served from the database (`:12434`).
9. `test_poll`: rows `above-cursor`, `project-not-yet-recorded` (returns `(None, ())`, no rows asked), `project-found`,
   `project-id-kept` (with an id given, no lookup), `database-created-later` (`:12927`: the first `poll` on no file is
   empty, then rows once one is written).
10. `test_reads_past_a_writer_holding_a_write_transaction` (`:12551`): with another connection inside `BEGIN IMMEDIATE`
    after an insert, `read` and `poll` return only the committed row and do not block.
11. `test_with_no_database_nothing_is_created` (`:12541`, `read_only.py:186`, `:193`): `start`, `check_run`, `read`,
    `poll` leave `tmp_path`'s files unchanged and no `runs.db`.
12. `test_a_newer_schema_is_refused_and_left_alone` (`:13130`): each method raises `StoreSchemaError`; bytes are
    unchanged.
13. `test_each_call_one_connection_one_snapshot` and `test_the_connection_is_closed_on_every_path`, shaped as
    `test_db_events_reader.py`'s (rows `found`, `none`, `a-query-raises`). A poll holds no connection after it
    returns.
14. `test_reading_writes_nothing`: with a lease row planted, every table and file is unchanged after reads of every
    kind.
15. `test_an_undecodable_row_raises` (`:12989`): a row whose payload is not JSON raises `ValueError` from `read` and
    `poll`.

### `I`: the use case (B4, B5)

16. `test_watch`, one table for `WatchShown` and `WatchRefused`. `given` is the fake reader (its answers and raises)
    and the fake folders; `when` is a `WatchEvents`; `then` is the exact `Result` plus the reader's calls. Rows:
    - shown: `run` (`:12327`), `all` (`:12472`), `project-located` (`:12497`, `:12519`: the reader is asked with the
      located path), `project-not-a-folder-still-read` (`:12519` file row), `since` (`:12358`), `since-seq` (`:13435`:
      `after_seq` reaches the reader), `since-and-since-seq` (`:13729`), `no-hello-fields` (`:13158`: only `events`),
      `empty` (`:12541`).
    - refused, with the reader and the folders never asked: one row per `CliError` class of `L` 1 (form, values,
      `from-now`) in one-shot and in `follow` (`:12590`, `:12755`, `:13235`, `:13262`, `:13274`, `:13481`, `:13507`,
      `:13523`).
    - refused through the reader: `unknown-run` (`:12395`), `unknown-run-follow` (`:12755`, `:13274`, `:13435`; `start`
      never asked), `store-schema-on-start` (`:13130`: `check_run` passed, `start` raises), `store-busy`,
      `validation`.
17. `test_watch_follows`, one table for `WatchFollowing`. `given` is the fake reader's `start` and its poll answers in
    order (each may be a raise), with `FakePolls` actions that may change the reader. `when` is a `WatchEvents` with
    `follow`. `then` is the hello, the drained lines (with a trailing `WatchBroken`), the wait count, and the
    `after_seq`/`project_id` of each `poll` call. Rows:
    - `hello` (`:12657`, `:12726`): every selector, `--since`, `--from-now`; `cursor_reset` false; `runs_dir` and
      `version` as given.
    - `backlog-then-new` (`:12812`): two waits, no repeat.
    - `one-cursor-across-runs` (`:12838`).
    - `filtered-rows-advance-cursor` (`:12872`: poll `after_seq`s `[0, 2, 3, 4]` in `am`'s order; the quiet half
      `[0, 4, 5]`).
    - `database-created-later` (`:12927`).
    - `project-appears-later` (`:12954`: `project_id` `None` until found, then kept).
    - `empty-machine` (`:13071`: head 0, `store_id` `None`, one wait, no line).
    - `from-now-starts-at-head` (`:13088`: `start` asked once, no backlog poll, the first poll's `after_seq` is the
      head).
    - `from-now-skips-backlog` (`:13312`).
    - `all-from-now-runs-created-later` (`:13361`).
    - `from-now-empty-machine` (`:13399`).
    - `since-seq-resumes` (`:13555`, three selectors).
    - `since-seq-at-head-no-reset`, `since-seq-above-head-resets` (`:13606`).
    - `reset-keeps-filters` (`:13652`).
    - `store-id-tells-replaced-database` (`:13696`).
    - `since-and-since-seq-both-filter` (`:13729`).
    - `since-seq-project-created-later` (`:13769`).
    - `legacy-cancelled-unchanged` (`:12707`).
    - `mid-stream-error` (`:12989`: the third poll raises `ValueError`; the lines so far, then
      `WatchBroken("ValueError", …)`; two waits).
    - `ctrl-c-in-a-wait` (`:13018`: a `FakePolls` action raises `KeyboardInterrupt`; draining raises it after the
      backlog lines).
18. `test_an_error_the_controller_does_not_handle_propagates`, as in `test_logs.py`.
19. `FakeWatchReader(start=WatchStart(0, None), rows=(), polls=(), *, unknown=(), raises=None, start_raises=None)`:
    - `check_run` raises `UnknownRunError(run_id, None)` for an id in `unknown`.
    - `read` returns `rows` filtered as `DbWatchReader` would (by `run_id`, the project path as given, `after_seq`).
    - `poll` returns the next of `polls` (each a `WatchPoll` or an exception to raise), or `WatchPoll(project_id, ())`
      once they run out.
    - Every call is kept in `calls`. The answers are mutable so a poll action may change them.

### `C`: rendering (B6)

20. `test_watch_renders_the_controllers_answer` has these rows: `shown`, `shown-pretty` (`:12327`), `refused`,
    `refused-pretty` (`:12755`, `:13235`), and `arguments-reach-the-controller`. In that last row, `--all` and
    `--all-projects` each, and both, give `all_runs=True`; `--since 0` is kept as `0` and `--since-seq 0` as `0`;
    `--project` is as typed; the defaults are `None`, `False`, `None`, `False`, `None`, `False`.
21. `test_a_usage_error_never_reaches_the_controller`: `--since abc`, `--since-seq abc` (`:13507`), an unknown option;
    each exits 2 with no envelope.
22. `test_watch_streams` has these rows:
    - `hello-then-lines` (`:12726`): each line is compact with sorted keys, there is no `ok`, stdout ends with a
      newline, stderr is empty, and the exit is 0.
    - `pretty-changes-no-stream-byte` (`:12726`).
    - `broken` (`:12989`): the lines so far, then stderr `unlit watch: …` as one line, and exit 3.
    - `ctrl-c` (`:13018`): the iterator raises `KeyboardInterrupt`; exit 0 and stderr empty.
    - `closed-pipe-after-hello` (`:13036`): the iterator raises `BrokenPipeError`; exit 0, stderr empty, the hello
      printed.

### `X`: through the wiring (B7, B8)

23. `test_watch` is a table over an empty data folder. `settings.data_dir` is compared before and after; neither
    `runs.db` nor `unlit.db` is created unless the row plants one. Rows:
    - `all-empty`, `all-projects-empty`, `project-empty` (`:12541`, `read_only.py:193`): `{"ok": true, "data":
      {"events": []}}`.
    - `unknown-run`, `unknown-run-follow` (`read_only.py:186`, `:12755`): the machine-wide text.
    - `path-like-run` (`:12459`).
    - `exactly-one` (with `unlit watch` in the text).
    - `from-now-without-follow`.
    - `since-negative-follow`.
    - `pretty`.
    - `newer-runs-db-follow` and `newer-runs-db` (`:13130`): a `StoreSchemaError` envelope naming `<data>/runs.db`, no
      hello, stderr empty, and the bytes unchanged.

    Every error is one line of `{"ok", "error"}` only.
24. `test_watch_usage_errors`: `--since abc`, `--since-seq abc` exit 2.
25. `test_watch_help_is_am_s`: `unlit watch --help` shows the docstring, the metavars `[RUN_ID]`, `PATH`, `SEQ` and
    `GSEQ`, and every option's help text. `unlit --help` lists `watch`. Neither shows `am ` or `agent-manager`.

## The test maps

### `test_cli.md`

Replace each row noted `watch: card 03.2.5.6`. The verdict is `reshaped` unless the test moved as it is:

| `am` test | `unlit` |
|---|---|
| `:12327` | `RW` 8 `one-run`, `LW` 5, `IW` 16 `run`, `CW` 20 `shown-pretty` |
| `:12358`, `:12386` | `LW` 1, 5; `IW` 16 `since` |
| `:12395` | `RW` 7 `unknown`, 11; `IW` 16 `unknown-run`; `XW` 23 `unknown-run` |
| `:12407`, `:12423` | `RW` 7 |
| `:12434` | the row keeps `left` (`export` is not brought over); its note's `watch` part becomes "`watch` half: `RW` 8" |
| `:12459` | `RW` 7 path-like rows, `XW` 23 `path-like-run` |
| `:12472`, `:12497`, `:12519` | `RW` 8; `IW` 16 `all`, `project-located`, `project-not-a-folder-still-read` |
| `:12541` | `RW` 11, `XW` 23 `*-empty` |
| `:12551` | `RW` 10 |
| `:12590` | `LW` 1 (`moved`: the 11 rows), `IW` 16 refused rows |
| `:12657`, `:12726` | `LW` 4; `IW` 17 `hello`; `CW` 22 `hello-then-lines`, `pretty-changes-no-stream-byte` |
| `:12707` | `LW` 5, `IW` 17 `legacy-cancelled-unchanged` |
| `:12755` | `IW` 16 refused rows, `CW` 20 `refused-pretty`, `XW` 23 |
| `:12812` to `:12954`, `:13071` to `:13088`, `:13312` to `:13399`, `:13555` to `:13769` | `IW` 17 rows of those lines; `LW` 3 where a start cursor is chosen |
| `:12989` | `IW` 17 `mid-stream-error`, `CW` 22 `broken`, `RW` 15 |
| `:13018` | `IW` 17 `ctrl-c-in-a-wait`, `CW` 22 `ctrl-c` |
| `:13036` | `CW` 22 `closed-pipe-after-hello` (Finding 22) |
| `:13056`, `:13167` | `TL::test_silence_stdout` rows `a-pipe`, `no-descriptor` (that test landed with card 03.2.5.5; no new test) |
| `:13130` | `RW` 12, `IW` 16 `store-schema-on-start`, `XW` 23 `newer-runs-db-follow` |
| `:13158` | `IW` 16 `no-hello-fields` |
| `:13235`, `:13262`, `:13274`, `:13481`, `:13507`, `:13523` | `LW` 1, 2; `IW` 16 refused rows; `CW` 21 for `abc` |
| `:13435` | `RW` 8, `IW` 16 `since-seq`, `IW` 16 `unknown-run-follow` |

The nine shared `logs` rows (`:7541`, `:7605`, `:7824`, `:7980`, `:8008`, `:8072`, `:8152`, `:8180`, `:8276`) drive
`logs` only. Their "watch" part named the poll and emit helpers they patch, which are now `SleepingPolls` and
`stream_line` (Findings 21, 22). Each becomes `reshaped`, with its `logs` half kept and the `watch: card 03.2.5.6`
text replaced by "no `watch` half: the test drives `logs` only".

`## Where each name went` gains these rows:

- `_check_watch_form` and `watch_for`'s value and `--from-now` checks → `check_watch_request`.
- `_watch_hello` → `watch_hello`.
- `_stream_watch`'s start choice → `start_cursor`.
- `_poll_watch`'s filter and `_event_line` → `watch_lines`.
- `_WatchCursor`, `_follow_watch`, `_stream_watch` → `WatchService.follow` and its stream.
- `watch_for` → `WatchService.show`.
- `_watch_start`, `_poll_watch`'s read, `_refuse_unknown_run` (for `watch`) → `DbWatchReader`.
- `watch` (the command) → `unlit/cli/commands/watch.py`.
- `_stream_watch`'s stderr line → `stream_fail("watch", …)`.

The abbreviations `LW`, `RW`, `IW`, `CW` and `XW` stand for this card's files. Before finishing, `grep -rn 'card
03.2.5.6' docs/project/engine-test-map/` must find nothing.

### `test_cli_read_only.md`

`:186` → `XW` 23 `unknown-run`, `RW` 11 (`reshaped`). `:193` → `XW` 23 `all-empty`, `RW` 11 (`reshaped`). Add Finding 6:
"No acceptance test shows a watch stream through the real wiring; see test_cli.md Finding 28."

### Findings to write (numbered from 25 in `test_cli.md`; `README.md` indexes them)

25. `watch`'s "exactly one" text names `unlit watch`, and its stderr prefix is `unlit watch:`, where `am` named `am`
    (design §5) (`LW` 1, `CW` 22). None, by design.
26. The hello keeps the key `am`. Its value is `unlit`'s installed version, handed to `WatchService` by `bootstrap/`.
    The key is part of the frozen stream shape (`tests/scenario/feed_contract.py:41`), and design §5 renames only text.
    Flagged for the maintainer: milestone 5's replay compares this value with `am`'s `0.2.0`, which the recordings
    hold unmasked.
27. The polls are counted through `Polls` (`FakePolls`/`SleepingPolls`), and the reads `am` spied on (`store_events.read`
    `after_seq`, `store_events.head` count) are `FakeWatchReader`'s recorded calls (`IW` 17). None, by design.
28. No acceptance test shows a recorded event or a stream through the real wiring, because no command writes `runs.db`
    until milestone 5, and an unbounded `--follow` never ends under `CliRunner`. `XW` 23 proves the wiring on the empty,
    refusal and start-failure paths; `RW`, `IW` and `CW` prove the rest. Story S6's outside proof closes it, as it closes
    Findings 7, 14, 18 and 23.
29. `--project` is located by `RepoFolders.locate` in `WatchService` once, before the stream, where `am` expanded `~`
    once and let `lookup` resolve on every poll. The working folder does not change during a stream, so it is the same
    folder. None, by design.

### `README.md`

Update the milestone 2 table's Tests / Mapped / Left / Added counts and the cards of `test_cli.md` (add `81e48b56`) and
`test_cli_read_only.md`. Add Findings 25-29, and `test_cli_read_only.md`'s Finding 6, to the findings index, as the
`logs` card did.

## Out of scope

- `backup` (card 03.2.5.7); the outside proof (story S6); the write commands and `orchestrate` (milestones 4-5).
- `export`, `migrate`, `store/legacy.py`.
- Any change to `status`', `runs`', `events`' or `logs`' behaviour, to `engine_show`/`engine_fail`/`stream_line`/
  `silence_stdout`/`stream_fail`, `SleepingPolls`, `DbEvents`, `DbProjects`, `RunQueries`, or the existing error texts.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`, the `am` checkout.

## Calls flagged for the maintainer

1. **The hello's `am` key stays, with `unlit`'s version as its value** (Finding 26).
2. **One new port, `WatchReader`, and `DbWatchReader` beside `DbEventsReader`**, rather than widening `EventsReader`.
   `watch` needs a start read, a lone run check and a per-poll read with a project cursor, none of which `events` uses.
3. **`WatchService` takes `version` and `runs_dir` as plain values** from `bootstrap/`. Neither is a read: the
   version is fixed for the process, and `runs_dir` is a name (`StoreLayout.runs_path`) that is never touched.
4. **`watch` has its own `SleepingPolls()`** in `bootstrap/`, so a bound set on one stream never touches the other.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green. A port, its adapter and its
first user land together, because the dead-code guard refuses a port no application file names.

1. B1, B2: `domain/watch_read.py` and `logic/watch.py`; `L` 1-5.
2. B3-B5: `WatchReader`, `DbWatchReader`, `WatchService` (`show` and `follow` with the stream), the controller method,
   the contract, `FakeWatchReader`, and `helpers.py`; `R` 6-15, `I` 16-19. If this is too large for one reviewer, split
   the one-shot (`read`, `check_run`, `show`) from the follow task (`start`, `poll`, `follow`), keeping `Polls`'s use in
   the follow task.
3. B6, B7: the command, `conftest.py`, `bootstrap/`; `C` 20-22, `X` 23-25.
4. The maps and `README.md`.

If a guard refuses something (an `Iterator` in `contract/`, a `CliError` raised from `logic/`, plain-value constructor
arguments of a service), stop and say so; do not move code to escape it.

### Review focus candidates

1. The cursor: every row read moves it, filtered or not; none repeats across polls and runs; `--from-now` and a reset
   start at the one head read; a `--since-seq` equal to head is no reset (`IW` 17; `LW` 3).
2. Refusal order and timing: the form, then `--since`, `--since-seq`, then the three `--from-now` rules, all before any
   folder or database is touched; the unknown-run check and the start read after them, still before the hello; each
   refusal one envelope at exit 3 (`LW` 1; `IW` 16; `XW` 23).
3. `--project`: every spelling of one folder matches; a missing path, a file, or a folder never recorded is empty, not
   refused, and adds no `projects` row; a project recorded after the start is found by a later poll (`RW` 8-9; `IW` 16-17).
4. Nothing is written or created on any path: no `runs.db` with no database, no `runs/` folder for an unknown or
   path-like run, no row (`RW` 11, 14; `XW` 23).
5. After the hello: a decoding error ends the stream with one stderr line `unlit watch: …` at exit 3; Ctrl-C and a
   closed pipe exit 0 with nothing on stderr; `--pretty` changes no stream byte (`CW` 22; `IW` 17).

---

# 03.2.5.6 runstore: the `watch` command Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am watch` over as `unlit watch [RUN_ID] [--all] [--all-projects] [--project PATH] [--since SEQ] [--follow] [--since-seq GSEQ] [--from-now] [--pretty]`, one-shot and streaming, with `am`'s output, texts (speaking as `unlit`) and exit codes.

**Architecture:** The fifth `runstore` use case, built the way `logs` was. Pure rules in `application/logic/watch.py` (`check_watch_request`, `start_cursor`, `watch_hello`, `watch_lines`) over two domain values (`WatchStart`, `WatchPoll`). `WatchService` reads through one new port, `WatchReader` → `DbWatchReader` (one connection and one `read_snapshot` per call), locates `--project` through the existing `RepoFolders`, and for `--follow` returns the hello plus a lazy generator that polls through the existing `Polls` port with one cursor. `RunstoreController.watch` turns refusals into `WatchRefused`, and a refusal raised mid-stream into one trailing `WatchBroken`. The command prints with the existing `engine_show`/`engine_fail`/`stream_line`/`stream_fail`/`silence_stdout`.

**Tech Stack:** Python 3.13, typer, SQLite (`sqlite3` via `RunsDatabase`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-2-5-6-runstore-the-81e48b56.md` (prepended above; read it first).

## Global Constraints

- Gates, green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- The engine speaks as `unlit`: `am watch` in a message becomes `unlit watch`, and the stderr prefix `am watch:` becomes `unlit watch:`; no other word changes.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`, exit codes 0, 1 and 3, and the event line with `gseq` are frozen.
- The watch hello keeps `schema` 2 and exactly its seven keys `event`, `schema`, `am`, `head`, `cursor_reset`, `store_id`, `runs_dir` (`tests/scenario/feed_contract.py:41`, `:193`; `tests/scenario/detached_pause_resume.py:92`).
- Pure code goes to `domain/` or `application/logic/`, outside access to `adapters/` behind a port, sequences to `application/services/`; failures become results in the controller. Code that reads the database or sleeps is not pure.
- `pydantic` only where the profile allows it (`domain/`); `pygents` and `grafo` are not used.
- No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test is loosened.
- Tests: no private names imported from product code; no monkeypatching of a product module; nothing skipped or xfailed; no wall-clock assertion (polls are counted through an injected `Polls`); rows of one shape are one parametrized test with `pytest.param(..., id=...)`; no `if`/`for`/`try` in a test body (testing.md 5.3; put branches in module-level helpers).
- `tests/scenario/`, the profile (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `pyproject.toml` and the `am` checkout are never edited.
- Run `uv run xarch where <path>` before creating each file. If `xarch check` refuses something (an `Iterator` in `contract/`, a `CliError` raised from `logic/`, the plain-value constructor arguments `version`/`runs_dir` of `WatchService`), stop and report it; do not move code to escape it.
- The guards that bit the `logs` card and bite here too: `scenario-coverage` (every row of the `I` tables is a literal `pytest.param` whose `then` is written as a literal `WatchShown(...)`, `WatchRefused(...)` or `WatchFollowing(...)` call, and the table test bodies have no branch); `no-duplicates` (no two product functions of 4+ statements with the same code); `pass-through` (no service, controller or adapter method that only forwards one call).
- Never `cd` out of the worktree; never use `pkill`/`killall`; wrap long runs in `timeout`.

## Review Focus

1. **The cursor.** Every row a poll reads moves it, filtered by `--since` or not; none repeats across polls and runs; `--from-now` and a reset start at the one head the start read; a `--since-seq` equal to head is no reset; a row a poll read before a row that fails is still emitted. Pinned in Task 3 by `IW::test_watch_follows` rows `filtered-rows-advance-cursor`, `filtered-quiet`, `one-cursor-across-runs`, `from-now-starts-at-head`, `since-seq-at-head-no-reset`, `since-seq-above-head-resets`, `validation-mid-poll`, and in Task 1 by `LW::test_start_cursor`.
2. **Refusal order and timing.** The form, then `--since`, `--since-seq`, then the three `--from-now` rules, all before any folder is located or the database opened; then the unknown-run check and the start read, still before the hello; each one envelope at exit 3. Pinned in Task 1 by `LW::test_check_watch_request_refuses_in_am_s_order`, in Tasks 2 and 3 by the `IW::test_watch` refused rows (the folders fake raises if asked, and the reader's `calls` are compared), and in Task 4 by `XW::test_watch`.
3. **`--project`.** Every spelling of one folder matches; a missing path, a file, or a folder never recorded reads as no events, never refused, and adds no `projects` row; a project recorded after the start is found by a later poll and its id is kept. Pinned in Task 2 by `RW::test_read` rows `one-project`, `one-project-dotdot-spelling`, `project-unknown`, `project-missing`, `IW::test_watch` rows `project-located`, `project-not-a-folder-still-read`; in Task 3 by `RW::test_poll` and `IW::test_watch_follows` rows `project-appears-later`, `since-seq-project-created-later`.
4. **Nothing is written or created.** No `runs.db` with no database, no `runs/` folder for an unknown or path-like run, no row of any table. Pinned in Task 2 by `RW::test_with_no_database_nothing_is_created`, `RW::test_check_run` (files compared), `RW::test_reading_writes_nothing` (Task 3 widens both to `start`/`poll`), and in Task 4 by `XW::test_watch`'s data-folder snapshot.
5. **After the hello.** A decoding error, a busy database or a row the journal line refuses ends the stream with one stderr line `unlit watch: …` at exit 3 after the lines before it; Ctrl-C and a closed pipe exit 0 with nothing on stderr; `--pretty` changes no stream byte. Pinned in Task 3 by `IW::test_watch_follows` rows `mid-stream-error`, `busy-mid-stream`, `validation-mid-poll`, `ctrl-c-in-a-wait`, and in Task 4 by `CW::test_watch_streams`.

## Where this plan departs from the spec, and why

1. `WatchService.show` takes `from_now` too (`show(run_id, all_runs, project, since, since_seq, from_now)`). The spec's B4 signature has none, but B2's `--from-now` refusals (`--from-now` with `--since`, with `--since-seq`, without `--follow`) must be raised on the one-shot path (B8 table, `I` 16 refused rows, `am:13262`). `show` passes `follow=False` to `check_watch_request`.
2. `FakeWatchReader` takes one more keyword, `projects: Mapping[Path, int]`, so `read` can narrow by "the project path as given" the way `DbWatchReader` does (a path not in it reads no row). Its constructor keeps every argument the spec names.
3. `FakePolls.waits` counts every call, the final `False` included (as in `logs`), so a stream that drained with `n` idle actions shows `n + 1` waits. The spec's "two waits" for `mid-stream-error` is the case where the stream raises before a third wait, so it is `2`.
4. The fake world's `gseq`s are this plan's own; the spec's "`[0, 2, 3, 4]`" for `filtered-rows-advance-cursor` is `am`'s `[0, a_rows[1].seq, a_rows[2].seq, a_rows[3].seq]`, which in `am`'s data is `[0, 2, 3, 5]`; this plan's row uses the same shape, `[0, 2, 3, 5]`.
5. `RW` 8's "a run with no journal file" and `unknown-run-refused`, and `RW` 9's `database-created-later`, are their own test functions (`test_a_run_with_no_journal_file_is_served_from_the_database`, `test_read_of_an_unknown_run_is_refused`, `test_poll_reads_a_database_created_later`), since their bodies differ from the table's.
6. `DbWatchReader` and `DbEventsReader` share a new base, `DbSnapshotReader` (`adapters/db_snapshot_reader.py`), which the spec does not name. `uv run xarch check --strict` refuses `DbWatchReader.__init__` as a copy of `DbEventsReader.__init__`, and the open/snapshot/close block of a public read as a copy of `DbStatusReader.read` (`no-duplicates`, found by running this plan's code); its `fix:` is to keep one and import it. This is the move the `logs` card made with `RepoFolderService`; `DbEventsReader` only loses its `__init__`, so `events` is unchanged (`RE` passes as it is).

---

## File Structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/watch_read.py` (create) | 1 | `WatchStart`, `WatchPoll` |
| `unlit/modules/runstore/application/logic/watch.py` (create) | 1 | `check_watch_request`, `start_cursor`, `watch_hello`, `watch_lines` |
| `tests/modules/runstore/application/logic/test_watch.py` (create) | 1 | `LW` |
| `unlit/modules/runstore/application/ports/watch_reader.py` (create, Task 3 extends) | 2, 3 | `WatchReader` |
| `unlit/modules/runstore/adapters/db_snapshot_reader.py` (create) | 2 | `DbSnapshotReader`: the four collaborators and `_snapshot`, shared so the `no-duplicates` guard has no second copy |
| `unlit/modules/runstore/adapters/db_events_reader.py` (modify) | 2 | `DbEventsReader` extends `DbSnapshotReader` (its own `__init__` goes); no behaviour change |
| `unlit/modules/runstore/adapters/db_watch_reader.py` (create, Task 3 extends) | 2, 3 | `DbWatchReader` |
| `unlit/modules/runstore/application/services/watch_service.py` (create, Task 3 extends) | 2, 3 | `WatchService` |
| `unlit/modules/runstore/application/controller.py` (modify) | 2, 3 | `RunstoreController.watch`; `_until_refused` takes the broken item's type |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (modify) | 2, 3 | `WatchEvents`, `WatchShown`, `WatchRefused`, `WatchResult`; then `WatchFollowing`, `WatchBroken` |
| `tests/fakes/fake_watch_reader.py` (create) | 2 | `FakeWatchReader` |
| `tests/modules/runstore/application/helpers.py` (modify) | 2, 3 | `controller(...)` gains `watch_reader=`, then `watch_polls=` and `VERSION`, `RUNS_DIR` |
| `tests/modules/runstore/adapters/test_db_watch_reader.py` (create, Task 3 extends) | 2, 3 | `RW` |
| `tests/modules/runstore/application/test_watch.py` (create, Task 3 extends) | 2, 3 | `IW` |
| `unlit/bootstrap/app.py` (modify) | 2, 3, 4 | wiring |
| `unlit/cli/commands/watch.py` (create) | 4 | the command |
| `tests/cli/conftest.py` (modify) | 4 | registers `watch` |
| `tests/cli/commands/test_watch.py` (create) | 4 | `CW` |
| `tests/acceptance/test_watch.py` (create) | 4 | `XW` |
| `docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`, `README.md` (modify) | 5 | the maps |

Abbreviations (also written into the map): `LW` `tests/modules/runstore/application/logic/test_watch.py`; `RW` `tests/modules/runstore/adapters/test_db_watch_reader.py`; `IW` `tests/modules/runstore/application/test_watch.py`; `CW` `tests/cli/commands/test_watch.py`; `XW` `tests/acceptance/test_watch.py`.

---

### Task 1: The values and the pure rules (B1, B2)

**Files:**
- Create: `unlit/modules/runstore/domain/watch_read.py`
- Create: `unlit/modules/runstore/application/logic/watch.py`
- Create: `tests/modules/runstore/application/logic/test_watch.py`

**Interfaces:**
- Consumes: `CliError` (`unlit/modules/runstore/domain/errors.py`), `EventRow` (`domain/event_row.py`), `event_line(row: EventRow) -> dict[str, object]` (`application/logic/events.py`).
- Produces:
  - `WatchStart(head: int, store_id: str | None)` and `WatchPoll(project_id: int | None, rows: tuple[EventRow, ...])`, frozen dataclasses in `unlit.modules.runstore.domain.watch_read`.
  - `check_watch_request(run_id: str | None, all_runs: bool, project: Path | None, since: int | None, since_seq: int | None, from_now: bool, follow: bool) -> None`
  - `start_cursor(head: int, from_now: bool, since_seq: int | None) -> tuple[int, bool]`
  - `watch_hello(version: str, start: WatchStart, cursor_reset: bool, runs_dir: Path) -> dict[str, object]`
  - `watch_lines(rows: Sequence[EventRow], since: int) -> list[dict[str, object]]`
  - all four in `unlit.modules.runstore.application.logic.watch`.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/modules/runstore/domain/watch_read.py && uv run xarch where unlit/modules/runstore/application/logic/watch.py && uv run xarch where tests/modules/runstore/application/logic/test_watch.py`
Expected: `domain/ in module 'runstore'`, `application/logic/ in module 'runstore'` (may import its own `logic/` and `domain/`), and a unit-tier test path.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/application/logic/test_watch.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.watch import check_watch_request, start_cursor, watch_hello, watch_lines
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchStart

HERE = Path(".")
TS = "2026-10-07T12:00:00Z"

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


def _request(**given: object) -> dict[str, object]:
    """`check_watch_request`'s arguments, nothing given, with `given` replacing any of them."""
    return {
        "run_id": None, "all_runs": False, "project": None, "since": None, "since_seq": None, "from_now": False,
        "follow": False, **given,
    }


@pytest.mark.parametrize("request_, message", [
    pytest.param(_request(run_id="no-such-run", project=HERE), WITH_RUN, id="run-project"),
    pytest.param(_request(run_id="no-such-run", project=HERE, all_runs=True), WITH_RUN, id="run-project-all"),
    pytest.param(_request(run_id="no-such-run", project=HERE, since=-1), WITH_RUN, id="run-project-since-negative"),
    pytest.param(_request(project=HERE, all_runs=True), WITH_ALL, id="project-all"),
    pytest.param(_request(project=HERE, all_runs=True, follow=True), WITH_ALL, id="project-all-projects"),
    pytest.param(_request(project=HERE, all_runs=True, since=-1), WITH_ALL, id="project-all-since-negative"),
    pytest.param(_request(run_id="run-a", all_runs=True, follow=True), EXACTLY_ONE, id="run-all-projects"),
    pytest.param(_request(run_id="run-a", all_runs=True), EXACTLY_ONE, id="run-all"),
    pytest.param(_request(), EXACTLY_ONE, id="nothing"),
    pytest.param(_request(since=-1), EXACTLY_ONE, id="since-negative-alone"),
    pytest.param(_request(since=3), EXACTLY_ONE, id="since-alone"),
    pytest.param(_request(run_id="run-a", since=-1), SINCE_NEGATIVE, id="since-negative"),
    pytest.param(_request(run_id="run-a", since_seq=-1), SINCE_SEQ_NEGATIVE, id="since-seq-negative"),
    pytest.param(_request(all_runs=True, since=-1, since_seq=-1), SINCE_NEGATIVE, id="since-before-since-seq"),
    pytest.param(
        _request(all_runs=True, since_seq=-1, from_now=True, follow=True), SINCE_SEQ_NEGATIVE, id="since-seq-before-from-now",
    ),
    pytest.param(
        _request(all_runs=True, from_now=True, follow=True, since=1, since_seq=1), FROM_NOW_SINCE,
        id="from-now-since-before-since-seq",
    ),
    pytest.param(_request(all_runs=True, from_now=True, since_seq=1), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-before-no-follow"),
    pytest.param(_request(run_id="run-a", all_runs=True, since_seq=-1), EXACTLY_ONE, id="form-first"),
    pytest.param(_request(run_id="run-a", from_now=True, follow=True, since=0), FROM_NOW_SINCE, id="from-now-since-0"),
    pytest.param(_request(run_id="run-a", from_now=True, follow=True, since=2), FROM_NOW_SINCE, id="from-now-since-2"),
    pytest.param(_request(run_id="run-a", from_now=True, since=2), FROM_NOW_SINCE, id="from-now-since-and-no-follow"),
    pytest.param(_request(run_id="run-a", from_now=True), NEEDS_FOLLOW, id="from-now-without-follow"),
    pytest.param(_request(all_runs=True, from_now=True), NEEDS_FOLLOW, id="from-now-without-follow-all"),
    pytest.param(_request(project=HERE, from_now=True), NEEDS_FOLLOW, id="from-now-without-follow-project"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True, since_seq=0), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-0"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True, since_seq=2), FROM_NOW_SINCE_SEQ, id="from-now-since-seq-2"),
])
def test_check_watch_request_refuses_in_am_s_order(request_, message):
    with pytest.raises(CliError) as caught:
        check_watch_request(**request_)
    assert str(caught.value) == message


@pytest.mark.parametrize("request_", [
    pytest.param(_request(run_id="run-a", since=0), id="since-zero-without-from-now"),
    pytest.param(_request(run_id="run-a", since_seq=0), id="since-seq-zero"),
    pytest.param(_request(run_id="run-a"), id="run-alone"),
    pytest.param(_request(all_runs=True), id="all-alone"),
    pytest.param(_request(project=HERE), id="project-alone"),
    pytest.param(_request(run_id=""), id="empty-run-id"),
    pytest.param(_request(all_runs=True, from_now=True, follow=True), id="from-now-with-follow"),
    pytest.param(_request(project=HERE, since=2, since_seq=7, follow=True), id="project-since-since-seq-follow"),
])
def test_check_watch_request_accepts(request_):
    assert check_watch_request(**request_) is None


@pytest.mark.parametrize("head, from_now, since_seq, expected", [
    pytest.param(5, False, None, (0, False), id="no-since-seq"),
    pytest.param(5, False, 0, (0, False), id="since-seq-zero"),
    pytest.param(5, False, 3, (3, False), id="since-seq-below-head"),
    pytest.param(5, False, 5, (5, False), id="since-seq-at-head"),
    pytest.param(5, False, 9, (5, True), id="since-seq-above-head"),
    pytest.param(5, True, None, (5, False), id="from-now"),
    pytest.param(0, True, None, (0, False), id="empty-machine-from-now"),
    pytest.param(0, False, 3, (0, True), id="empty-machine-since-seq-above"),
])
def test_start_cursor(head, from_now, since_seq, expected):
    assert start_cursor(head, from_now, since_seq) == expected


@pytest.mark.parametrize("start, reset, expected", [
    pytest.param(
        WatchStart(7, "abc"), True,
        {
            "event": "watch", "schema": 2, "am": "1.2.3", "head": 7, "cursor_reset": True, "store_id": "abc",
            "runs_dir": "/d/unlit/runs",
        },
        id="recorded",
    ),
    pytest.param(
        WatchStart(0, None), False,
        {
            "event": "watch", "schema": 2, "am": "1.2.3", "head": 0, "cursor_reset": False, "store_id": None,
            "runs_dir": "/d/unlit/runs",
        },
        id="no-database-keeps-store-id-none",
    ),
])
def test_watch_hello_is_schema_2(start, reset, expected):
    hello = watch_hello("1.2.3", start, reset, Path("/d/unlit/runs"))
    assert hello == expected
    assert (type(hello["schema"]), type(hello["head"]), list(hello)) == (
        int, int, ["event", "schema", "am", "head", "cursor_reset", "store_id", "runs_dir"],
    )


def _row(seq: int, run_seq: int, run_id: str, kind: str = "phase_upsert", payload: dict[str, object] | None = None) -> EventRow:
    return EventRow(
        seq=seq, project_id=1, run_id=run_id, run_seq=run_seq, ts=TS, kind=kind, story_id=None, card_id=None, phase=None,
        attempt=None, schema=1, payload={} if payload is None else payload, source="live",
    )


def _line(row: EventRow) -> dict[str, object]:
    """`row`'s line written out: the journal line's keys in order, then `gseq`."""
    return {
        "seq": row.run_seq, "ts": TS, "run_id": row.run_id, "event": row.kind, "story": None, "card": None, "phase": None,
        "attempt": None, "payload": row.payload, "gseq": row.seq,
    }


A1, B1, A2, B2, A3 = _row(1, 1, "run-a"), _row(2, 1, "run-b"), _row(3, 2, "run-a"), _row(4, 2, "run-b"), _row(5, 3, "run-a")
OLD = _row(9, 1, "run-old", "run_upsert", {"run_id": "run-old", "status": "cancelled"})


@pytest.mark.parametrize("rows, since, expected", [
    pytest.param((A1, B1, A2, B2, A3), 0, [_line(A1), _line(B1), _line(A2), _line(B2), _line(A3)], id="since-zero-keeps-every-row"),
    pytest.param((A1, B1, A2, B2, A3), 1, [_line(A2), _line(B2), _line(A3)], id="since-filters-each-runs-own-seq"),
    pytest.param((A3, A1), 0, [_line(A3), _line(A1)], id="the-given-order"),
    pytest.param((A1, A2), 9, [], id="since-above-every-seq"),
    pytest.param((OLD,), 0, [_line(OLD)], id="legacy-cancelled-unchanged"),
    pytest.param((), 0, [], id="no-row"),
])
def test_watch_lines(rows, since, expected):
    assert watch_lines(rows, since) == expected


def test_a_lines_keys_are_the_journal_lines_then_gseq():
    assert list(watch_lines((A1,), 0)[0]) == ["seq", "ts", "run_id", "event", "story", "card", "phase", "attempt", "payload", "gseq"]


def test_watch_lines_raise_for_a_row_the_journal_line_refuses():
    with pytest.raises(ValueError, match="validation error"):
        watch_lines((A1, _row(6, 4, "run-a", "no_such_kind")), 0)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/application/logic/test_watch.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.logic.watch'`.

- [ ] **Step 4: Write the values**

Create `unlit/modules/runstore/domain/watch_read.py`:

```python
from dataclasses import dataclass

from unlit.modules.runstore.domain.event_row import EventRow


@dataclass(frozen=True)
class WatchStart:
    """Where a `watch --follow` stream starts: the events' machine-wide head and the run database's store id, read in one
    snapshot; `0` and `None` with no database file."""

    head: int
    store_id: str | None


@dataclass(frozen=True)
class WatchPoll:
    """One poll of a `watch --follow` stream: the rows above its cursor, ascending by `seq`, and the `--project` id the
    poll knew, `None` while that project has no `projects` row or when no project was asked for."""

    project_id: int | None
    rows: tuple[EventRow, ...]
```

- [ ] **Step 5: Write the rules**

Create `unlit/modules/runstore/application/logic/watch.py`:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.modules.runstore.application.logic.events import event_line
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchStart


def check_watch_request(
    run_id: str | None,
    all_runs: bool,
    project: Path | None,
    since: int | None,
    since_seq: int | None,
    from_now: bool,
    follow: bool,
) -> None:
    """`watch`'s checks: raises the first failing one as `CliError`, else returns.

    In this order: `project` with a `run_id`; `project` with `all_runs`; anything but exactly one of `run_id`,
    `all_runs` and `project`; `since` below 0; `since_seq` below 0; `from_now` with `since` given; `from_now` with
    `since_seq` given; `from_now` without `follow`. `None` means "not given"; any other value is given, so an explicit 0
    counts and the empty string is a `run_id`.
    """
    refusals = (
        (project is not None and run_id is not None, "--project cannot be combined with RUN"),
        (project is not None and all_runs, "--project cannot be combined with --all or --all-projects"),
        (
            sum((run_id is not None, all_runs, project is not None)) != 1,
            "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
            " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
            " project, `unlit watch --project PATH` one repository's runs",
        ),
        (since is not None and since < 0, f"--since must be 0 or more, got {since}"),
        (since_seq is not None and since_seq < 0, f"--since-seq must be 0 or more, got {since_seq}"),
        (
            from_now and since is not None,
            "--from-now and --since are exclusive: --from-now skips the whole"
            " backlog, --since picks where in it to start; give one of them",
        ),
        (
            from_now and since_seq is not None,
            "--from-now and --since-seq are exclusive: --from-now starts at head,"
            " --since-seq resumes after a cursor you already hold; give one of them",
        ),
        (
            from_now and not follow,
            "--from-now needs --follow: it skips the backlog of a stream,"
            " and without --follow there is only the backlog",
        ),
    )
    for refused, message in refusals:
        if refused:
            raise CliError(message)


def start_cursor(head: int, from_now: bool, since_seq: int | None) -> tuple[int, bool]:
    """Where a stream's cursor starts, and whether that is a reset: a `since_seq` above `head` belongs to another
    database, so the cursor resets to `head`; `from_now` also starts at `head`; otherwise it starts at `since_seq`, 0
    when `None`. A `since_seq` equal to `head` is no reset."""
    reset = since_seq is not None and since_seq > head
    if from_now or reset:
        return head, reset
    return since_seq or 0, False


def watch_hello(version: str, start: WatchStart, cursor_reset: bool, runs_dir: Path) -> dict[str, object]:
    """The first line of `watch --follow`, under `schema` 2, with exactly these seven keys in this order: `event`,
    `schema`, `am` (the installed version), `head` and `store_id` (as the start read them), `cursor_reset`, and
    `runs_dir` as text."""
    return {
        "event": "watch",
        "schema": 2,
        "am": version,
        "head": start.head,
        "cursor_reset": cursor_reset,
        "store_id": start.store_id,
        "runs_dir": str(runs_dir),
    }


def watch_lines(rows: Sequence[EventRow], since: int) -> list[dict[str, object]]:
    """`event_line(row)` for each row whose per-run `run_seq` is above `since`, in the given order. A row the journal
    line refuses raises its `ValidationError`."""
    return [event_line(row) for row in rows if row.run_seq > since]
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/application/logic/test_watch.py -q`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`OK: no violations`).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/watch_read.py unlit/modules/runstore/application/logic/watch.py tests/modules/runstore/application/logic/test_watch.py
git commit -m "runstore: watch's values and rules: WatchStart, WatchPoll, check_watch_request, start_cursor, watch_hello, watch_lines (81e48b56)"
```

---
### Task 2: The one-shot `watch` use case: the port, `DbWatchReader`, `WatchService.show`, the controller, the contract, the wiring (B3 `check_run`/`read`, B4 `show`, B5 one-shot, B7 part)

**Files:**
- Create: `unlit/modules/runstore/application/ports/watch_reader.py`
- Create: `unlit/modules/runstore/adapters/db_snapshot_reader.py`
- Modify: `unlit/modules/runstore/adapters/db_events_reader.py` (it inherits its `__init__` from `DbSnapshotReader`)
- Create: `unlit/modules/runstore/adapters/db_watch_reader.py`
- Create: `unlit/modules/runstore/application/services/watch_service.py`
- Modify: `unlit/modules/runstore/application/controller.py` (imports, `__init__`, new method `watch`)
- Modify: `unlit/modules/runstore/contract/commands.py` (append `WatchEvents`), `contract/results.py` (append `WatchShown`, `WatchRefused`, `WatchResult`), `contract/__init__.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore`)
- Create: `tests/fakes/fake_watch_reader.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Create: `tests/modules/runstore/adapters/test_db_watch_reader.py`
- Create: `tests/modules/runstore/application/test_watch.py`

**Interfaces:**
- Consumes (Task 1): `WatchStart`, `WatchPoll` (`domain/watch_read.py`); `check_watch_request`, `watch_lines` (`application/logic/watch.py`). Existing: `RepoFolders.locate(path) -> tuple[Path, bool]`; `RunsDatabase.open_db_for_reading()`; `read_snapshot(connection)` (`unlit/infra/sql/transactions.py`); `RunQueries.run_known(run_id, *, connection)`; `DbProjects.lookup(repo_dir, *, connection) -> int | None`; `DbEvents.read(*, after_seq, run_id, project_id, connection) -> list[EventRow]`; `UnknownRunError(run_id, None)`; `FakeRepoFolders(folders, real, *, raises=None)`.
- Produces:
  - `WatchReader` Protocol with `check_run(self, run_id: str) -> None` and `read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]` (Task 3 adds `start` and `poll`).
  - `DbSnapshotReader(database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects)` (`adapters/db_snapshot_reader.py`): holds the four as `_database`, `_queries`, `_events`, `_projects`, and `_snapshot[T](self, read: Callable[[sqlite3.Connection], T]) -> T` runs `read` on a fresh `open_db_for_reading()` connection inside one `read_snapshot`, closing it on every path. `DbEventsReader` and `DbWatchReader` extend it.
  - `DbWatchReader(database, queries, events, projects)` (inherited constructor) with those two methods.
  - `WatchService(reader: WatchReader, folders: RepoFolders)` with `show(self, run_id: str | None, all_runs: bool, project: Path | None, since: int | None, since_seq: int | None, from_now: bool) -> dict[str, object]` (Task 3 adds `polls`, `version`, `runs_dir` and `follow`).
  - `RunstoreController(status, runs, events, logs, watch: WatchService)`; `watch(self, cmd: WatchEvents) -> WatchResult`.
  - `WatchEvents(run_id: str | None, all_runs: bool, project: Path | None, since: int | None, follow: bool, since_seq: int | None, from_now: bool)`; `WatchShown(data: dict[str, object])`; `WatchRefused(kind: str, message: str)`; `WatchResult = WatchShown | WatchRefused` (Task 3 adds `WatchFollowing`).
  - `FakeWatchReader(start=WatchStart(0, None), rows=(), polls=(), *, projects=None, unknown=(), raises=None, start_raises=None)` with attributes `start_read`, `rows`, `polls`, `projects`, `unknown`, `raises`, `start_raises`, `calls`; methods `start()`, `check_run(run_id)`, `read(run_id, project, after_seq)`, `poll(after_seq, run_id, project, project_id)`. Calls are kept as `("start",)`, `("check_run", run_id)`, `("read", run_id, project, after_seq)`, `("poll", after_seq, run_id, project, project_id)`.
  - `controller(..., watch_reader: FakeWatchReader | None = None)` in `tests/modules/runstore/application/helpers.py`.

- [ ] **Step 1: Check the placements**

Run each: `uv run xarch where unlit/modules/runstore/application/ports/watch_reader.py`, `uv run xarch where unlit/modules/runstore/adapters/db_snapshot_reader.py`, `uv run xarch where unlit/modules/runstore/adapters/db_watch_reader.py`, `uv run xarch where unlit/modules/runstore/application/services/watch_service.py`, `uv run xarch where tests/fakes/fake_watch_reader.py`, `uv run xarch where tests/modules/runstore/adapters/test_db_watch_reader.py`, `uv run xarch where tests/modules/runstore/application/test_watch.py`.
Expected: ports / adapters / services of module `runstore`, a fake, a unit-tier adapter test and an integration-tier use-case test.

- [ ] **Step 2: Write the fake**

Create `tests/fakes/fake_watch_reader.py`:

```python
from collections.abc import Iterable, Mapping
from pathlib import Path

from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart


class FakeWatchReader:
    """`WatchReader`. `start` answers `start_read`, or raises `start_raises`. `check_run` and `read` raise `raises` when
    given, then `UnknownRunError(run_id, None)` for a `run_id` in `unknown`; `read` answers `rows` narrowed as
    `DbWatchReader` narrows them: by `run_id`, by the project id `projects` maps the path to as given (a path it does not
    map reads no row), and above `after_seq`. Each `poll` answers the next of `polls`, raising it when it is an
    exception, and once they are used up `WatchPoll(project_id, ())`. Every call is kept in `calls`; every answer is a
    plain attribute a test may change between calls."""

    def __init__(
        self,
        start: WatchStart = WatchStart(0, None),
        rows: Iterable[EventRow] = (),
        polls: Iterable[WatchPoll | BaseException] = (),
        *,
        projects: Mapping[Path, int] | None = None,
        unknown: Iterable[str] = (),
        raises: BaseException | None = None,
        start_raises: BaseException | None = None,
    ) -> None:
        self.start_read = start
        self.rows = list(rows)
        self.polls = list(polls)
        self.projects = dict(projects or {})
        self.unknown = set(unknown)
        self.raises = raises
        self.start_raises = start_raises
        self.calls: list[tuple[object, ...]] = []

    def start(self) -> WatchStart:
        self.calls.append(("start",))
        if self.start_raises is not None:
            raise self.start_raises
        return self.start_read

    def check_run(self, run_id: str) -> None:
        self.calls.append(("check_run", run_id))
        self._check(run_id)

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        self.calls.append(("read", run_id, project, after_seq))
        self._check(run_id)
        if project is not None and project not in self.projects:
            return ()
        project_id = None if project is None else self.projects[project]
        return tuple(
            row for row in self.rows
            if row.seq > after_seq and run_id in (None, row.run_id) and project_id in (None, row.project_id)
        )

    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        self.calls.append(("poll", after_seq, run_id, project, project_id))
        if not self.polls:
            return WatchPoll(project_id, ())
        answer = self.polls.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def _check(self, run_id: str | None) -> None:
        if self.raises is not None:
            raise self.raises
        if run_id is not None and run_id in self.unknown:
            raise UnknownRunError(run_id, None)
```

- [ ] **Step 3: Give the test helper its watch reader**

In `tests/modules/runstore/application/helpers.py`, add the two imports (keep the import block sorted):

```python
from tests.fakes.fake_watch_reader import FakeWatchReader
from unlit.modules.runstore.application.services.watch_service import WatchService
```

add the keyword `watch_reader: FakeWatchReader | None = None,` after `polls: FakePolls | None = None,` in `controller(...)`, and add this argument after the `logs=LogsService(...)` argument of `RunstoreController(...)`:

```python
        watch=WatchService(reader=FakeWatchReader() if watch_reader is None else watch_reader, folders=folders),
```

- [ ] **Step 4: Write the failing use-case test**

Create `tests/modules/runstore/application/test_watch.py`:

```python
"""Use case: read one run's, every run's or one repository's events, once or as a stream."""
from pathlib import Path

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_watch_reader import FakeWatchReader
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import WatchEvents, WatchRefused, WatchShown
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.event_row import EventRow

RUN_A, RUN_B, RUN_C = "run-a", "run-b", "run-c"
TS = "2026-10-07T12:00:00Z"
REPO, OTHER = Path("/w/repo"), Path("/w/other")
TYPED, A_FILE = Path("~/repo"), Path("/w/notes.txt")
PROJECTS = {REPO: 1, OTHER: 2}
FOLDERS = FakeRepoFolders({TYPED: REPO, Path("notes.txt"): A_FILE}, {REPO, OTHER})
NOTHING = {"folders": FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))}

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
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
DECODE_ERROR = ValueError("Expecting value: line 1 column 1 (char 0)")


def _row(
    seq: int, run_seq: int, run_id: str = RUN_A, project_id: int = 1, kind: str = "phase_upsert",
    payload: dict[str, object] | None = None,
) -> EventRow:
    return EventRow(
        seq=seq, project_id=project_id, run_id=run_id, run_seq=run_seq, ts=TS, kind=kind, story_id=None, card_id=None,
        phase=None, attempt=None, schema=1, payload={} if payload is None else payload, source="live",
    )


def _line(row: EventRow) -> dict[str, object]:
    """`row`'s line written out: the journal line plus `gseq`."""
    return {
        "seq": row.run_seq, "ts": TS, "run_id": row.run_id, "event": row.kind, "story": None, "card": None, "phase": None,
        "attempt": None, "payload": row.payload, "gseq": row.seq,
    }


def _lines(*rows: EventRow) -> list[dict[str, object]]:
    return [_line(row) for row in rows]


A1, B1, A2, B2, A3 = _row(1, 1), _row(2, 1, RUN_B, 2), _row(3, 2), _row(4, 2, RUN_B, 2), _row(5, 3)
ROWS = (A1, B1, A2, B2, A3)
BAD = _row(6, 4, kind="no_such_kind")


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for `BAD`, whose kind is outside `EventKind`."""
    try:
        BAD.journal_line()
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


def _read(run_id: str | None = None, project: Path | None = None, after_seq: int = 0) -> list[tuple[object, ...]]:
    return [("read", run_id, project, after_seq)]


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param({}, _watch(run_id=RUN_A), WatchShown({"events": _lines(A1, A2, A3)}), _read(RUN_A), id="run"),
    pytest.param({}, _watch(all_runs=True), WatchShown({"events": _lines(*ROWS)}), _read(), id="all"),
    pytest.param({}, _watch(project=TYPED), WatchShown({"events": _lines(A1, A2, A3)}), _read(project=REPO), id="project-located"),
    pytest.param(
        {}, _watch(project=Path("notes.txt")), WatchShown({"events": []}), _read(project=A_FILE),
        id="project-not-a-folder-still-read",
    ),
    pytest.param({}, _watch(all_runs=True, since=1), WatchShown({"events": _lines(A2, B2, A3)}), _read(), id="since"),
    pytest.param({}, _watch(all_runs=True, since=0), WatchShown({"events": _lines(*ROWS)}), _read(), id="since-zero"),
    pytest.param(
        {}, _watch(all_runs=True, since_seq=3), WatchShown({"events": _lines(B2, A3)}), _read(after_seq=3), id="since-seq",
    ),
    pytest.param({}, _watch(all_runs=True, since_seq=0), WatchShown({"events": _lines(*ROWS)}), _read(), id="since-seq-zero"),
    pytest.param(
        {}, _watch(all_runs=True, since=2, since_seq=1), WatchShown({"events": _lines(A3)}), _read(after_seq=1),
        id="since-and-since-seq",
    ),
    pytest.param({}, _watch(run_id=RUN_B), WatchShown({"events": [_line(B1), _line(B2)]}), _read(RUN_B), id="no-hello-fields"),
    pytest.param({}, _watch(run_id=RUN_C), WatchShown({"events": []}), _read(RUN_C), id="empty"),
    pytest.param({}, _watch(run_id=""), WatchShown({"events": []}), _read(""), id="empty-run-id-is-a-run-id"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, project=TYPED), WatchRefused("CliError", WITH_RUN), [], id="project-with-run"),
    pytest.param(NOTHING, _watch(all_runs=True, project=TYPED), WatchRefused("CliError", WITH_ALL), [], id="project-with-all"),
    pytest.param(NOTHING, _watch(), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-nothing"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, all_runs=True), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-run-and-all"),
    pytest.param(NOTHING, _watch(run_id=RUN_A, since=-1), WatchRefused("CliError", SINCE_NEGATIVE), [], id="since-negative"),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since_seq=-1), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), [], id="since-seq-negative",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, from_now=True, since=0), WatchRefused("CliError", FROM_NOW_SINCE), [],
        id="from-now-with-since",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, from_now=True, since_seq=0), WatchRefused("CliError", FROM_NOW_SINCE_SEQ), [],
        id="from-now-with-since-seq",
    ),
    pytest.param(
        NOTHING, _watch(project=TYPED, from_now=True), WatchRefused("CliError", NEEDS_FOLLOW), [], id="from-now-without-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run"), WatchRefused("UnknownRunError", UNKNOWN),
        _read("no-such-run"), id="unknown-run",
    ),
    pytest.param(
        {"raises": SCHEMA_ERROR}, _watch(all_runs=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)), _read(),
        id="store-schema",
    ),
    pytest.param(
        {"raises": BUSY_ERROR}, _watch(all_runs=True), WatchRefused("StoreBusyError", str(BUSY_ERROR)), _read(), id="store-busy",
    ),
    pytest.param(
        {"raises": DECODE_ERROR}, _watch(all_runs=True), WatchRefused("ValueError", str(DECODE_ERROR)), _read(),
        id="validation",
    ),
    pytest.param(
        {"rows": (*ROWS, BAD)}, _watch(run_id=RUN_A), WatchRefused("ValidationError", str(INVALID)), _read(RUN_A),
        id="journal-line-refused",
    ),
])
def test_watch(given, when, then, calls):
    reader = FakeWatchReader(
        rows=given.get("rows", ROWS), projects=PROJECTS, unknown=given.get("unknown", ()), raises=given.get("raises"),
        start_raises=given.get("start_raises"),
    )
    result = controller(watch_reader=reader, folders=given.get("folders", FOLDERS)).watch(when)
    assert (result, reader.calls) == (then, calls)


def test_an_error_the_controller_does_not_handle_propagates():
    reader = FakeWatchReader(raises=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        controller(watch_reader=reader, folders=FOLDERS).watch(_watch(all_runs=True))
```

- [ ] **Step 5: Write the failing adapter test**

Create `tests/modules/runstore/adapters/test_db_watch_reader.py`:

```python
import re
import sqlite3
from collections.abc import Callable
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.db_watch_reader import DbWatchReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JOURNAL_NAME

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

Planted = tuple[str, str, str, dict[str, object]]

Notes = list[tuple[str, sqlite3.Connection | None, bool]]


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _projects_of(client: SqliteClient) -> DbProjects:
    return DbProjects(client, LocalFiles())


def _reader(
    root: Path,
    *,
    database: RunsDatabase | None = None,
    queries: Callable[[SqliteClient], RunQueries] = RunQueries,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
    projects: Callable[[SqliteClient], DbProjects] = _projects_of,
) -> DbWatchReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbWatchReader(
        database=RunsDatabase(_db(root), RandomIds()) if database is None else database,
        queries=queries(client),
        events=events(client),
        projects=projects(client),
    )


def _plant(root: Path, planted: list[Planted]) -> list[EventRow]:
    """Register the projects of folders `root / "repo"` and `root / "other"` (both created), then insert one event per
    `(run, folder name, kind, payload)`, in the order given, committed; the rows as stored."""
    client = _client(root)
    projects, events = _projects_of(client), DbEvents(client)
    with client.connect() as connection:
        ids = {}
        for name in ("repo", "other"):
            (root / name).mkdir(exist_ok=True)
            ids[name] = projects.register(root / name, NOW)
        rows = [
            events.insert(project_id=ids[folder], run_id=run, ts=TS, kind=kind, payload=payload, source="live")
            for run, folder, kind, payload in planted
        ]
        connection.commit()
    client.close()
    return rows


def _interleaved(root: Path) -> tuple[list[EventRow], list[EventRow]]:
    """Five `RUN_A` events in `repo`, each followed by a `RUN_B` event in `other`: `RUN_A`'s rows hold the odd `seq`s 1
    to 9, `RUN_B`'s the even ones, and the head, 10, is `RUN_B`'s."""
    planted: list[Planted] = []
    for n in range(5):
        planted += [(RUN_A, "repo", "phase_upsert", {"n": n}), (RUN_B, "other", "run_upsert", {"n": n})]
    rows = _plant(root, planted)
    return rows[0::2], rows[1::2]


def _in_seq_order(a_rows: list[EventRow], b_rows: list[EventRow]) -> tuple[EventRow, ...]:
    return tuple(sorted(a_rows + b_rows, key=lambda row: row.seq))


def _execute(root: Path, sql: str, params: tuple[object, ...] = ()) -> None:
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(sql, params)
        connection.commit()


def _runs_row(root: Path, run_id: str) -> None:
    """A `runs` row of `run_id` in the first project, with no event."""
    _execute(
        root,
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config)"
        " VALUES ((SELECT MIN(id) FROM projects), ?, 'milestone', '/runs-repo', 'main', 'm1/', 'started', ?, '{}')",
        (run_id, NOW.isoformat()),
    )


def _plant_lease(root: Path, project_id: int) -> None:
    _execute(
        root,
        "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
        " VALUES (?, ?, 't1', 41, 'h', ?, ?, 1)",
        (project_id, RUN_A, NOW.isoformat(), NOW.isoformat()),
    )


def _plant_undecodable(root: Path, project_id: int) -> None:
    """A committed `RUN_A` row whose payload is not JSON."""
    _execute(
        root,
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
        " VALUES (?, ?, 99, ?, 'phase_upsert', 'not json', 'live')",
        (project_id, RUN_A, TS),
    )


def _known_by_runs_row(root: Path) -> None:
    _plant(root, [])
    _runs_row(root, RUN_C)


def _known_by_lease_events(root: Path) -> None:
    _plant(root, [(RUN_C, "repo", "lease_acquired", {"token": "t1"}), (RUN_C, "repo", "lease_taken_over", {"token": "t2"})])


def _escape_journal(root: Path) -> None:
    """`_interleaved`, and a journal one level above the runs folder, which a path-like id would reach if it were ever
    joined onto a path."""
    _interleaved(root)
    folder = root / "data" / "escape"
    folder.mkdir()
    (folder / JOURNAL_NAME).write_text("not json\n", encoding="utf-8")


def _tables(root: Path) -> dict[str, list[tuple]]:
    """Every row of every table, each table's rows in one stable order."""
    with closing(sqlite3.connect(_db(root))) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {name: sorted((tuple(row) for row in connection.execute(f"SELECT * FROM {name}")), key=repr) for name in names}


def _files(root: Path) -> list[Path]:
    """Every path under `root`, but SQLite's `-wal` and `-shm` files, which come and go with connections."""
    return sorted(path for path in root.rglob("*") if not path.name.endswith(("-wal", "-shm")))


def _closed(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def _unknown(run_id: str) -> str:
    return f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


class _ReadRaises(DbEvents):
    """`DbEvents` whose forward read raises."""

    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        raise RuntimeError("read failed")


def _note(notes: Notes, name: str, connection: sqlite3.Connection | None) -> None:
    notes.append((name, connection, connection is not None and connection.in_transaction))


class _NotedEvents(DbEvents):
    """`DbEvents` noting, for each read, its name, the connection it was given and whether a transaction was open on it."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def head(self, *, connection: sqlite3.Connection | None = None) -> int:
        _note(self.notes, "head", connection)
        return super().head(connection=connection)

    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read", connection)
        return super().read(after_seq=after_seq, limit=limit, run_id=run_id, project_id=project_id, connection=connection)


class _NotedQueries(RunQueries):
    """`RunQueries` noting each `run_known` as `_NotedEvents` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store)
        self.notes = notes

    def run_known(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> bool:
        _note(self.notes, "run_known", connection)
        return super().run_known(run_id, connection=connection)


class _NotedProjects(DbProjects):
    """`DbProjects` noting each `lookup` as `_NotedEvents` notes its reads."""

    def __init__(self, store: SqliteClient, notes: Notes) -> None:
        super().__init__(store, LocalFiles())
        self.notes = notes

    def lookup(self, repo_dir: Path, *, connection: sqlite3.Connection | None = None) -> int | None:
        _note(self.notes, "lookup", connection)
        return super().lookup(repo_dir, connection=connection)


class _Watched(RunsDatabase):
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned, and noting each `store_id` call as
    `_NotedEvents` notes its reads."""

    def __init__(self, path: Path, notes: Notes) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []
        self.notes = notes

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection

    def store_id(self, connection: sqlite3.Connection) -> str | None:
        _note(self.notes, "store_id", connection)
        return RunsDatabase.store_id(connection)


def _noted(root: Path, notes: Notes) -> tuple[DbWatchReader, _Watched]:
    """A reader whose every collaborator notes its reads into `notes`, and its watched database."""
    database = _Watched(_db(root), notes)
    reader = _reader(
        root,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        events=lambda client: _NotedEvents(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    return reader, database


@pytest.mark.parametrize("seed, run_id, outcome", [
    pytest.param(_interleaved, RUN_A, nullcontext(), id="known-by-events"),
    pytest.param(_known_by_runs_row, RUN_C, nullcontext(), id="known-by-runs-row-only"),
    pytest.param(_known_by_lease_events, RUN_C, nullcontext(), id="known-by-lease-events"),
    pytest.param(_interleaved, RUN_C, pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_C))), id="unknown"),
    pytest.param(_escape_journal, "../escape", pytest.raises(UnknownRunError, match=re.escape(_unknown("../escape"))), id="dotdot-escape"),
    pytest.param(_escape_journal, "a/b", pytest.raises(UnknownRunError, match=re.escape(_unknown("a/b"))), id="slash"),
    pytest.param(_escape_journal, ".", pytest.raises(UnknownRunError, match=re.escape(_unknown("."))), id="dot"),
    pytest.param(_escape_journal, "..", pytest.raises(UnknownRunError, match=re.escape(_unknown(".."))), id="dotdot"),
    pytest.param(_escape_journal, "", pytest.raises(UnknownRunError, match=re.escape(_unknown(""))), id="empty"),
])
def test_check_run(tmp_path, seed, run_id, outcome):
    seed(tmp_path)
    before = _files(tmp_path)
    with outcome:
        _reader(tmp_path).check_run(run_id)
    assert _files(tmp_path) == before


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 0), lambda a, b: tuple(a), id="one-run"),
    pytest.param(lambda reader, root: reader.read(None, None, 0), _in_seq_order, id="every-project-in-gseq-order"),
    pytest.param(lambda reader, root: reader.read(None, root / "other", 0), lambda a, b: tuple(b), id="one-project"),
    pytest.param(
        lambda reader, root: reader.read(None, root / "repo" / ".." / "other", 0), lambda a, b: tuple(b),
        id="one-project-dotdot-spelling",
    ),
    pytest.param(lambda reader, root: reader.read(None, root / "never", 0), lambda a, b: (), id="project-unknown"),
    pytest.param(lambda reader, root: reader.read(None, root / "missing", 0), lambda a, b: (), id="project-missing"),
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 5), lambda a, b: tuple(a[3:]), id="after-seq"),
    pytest.param(lambda reader, root: reader.read(None, None, 10), lambda a, b: (), id="after-seq-at-head"),
    pytest.param(lambda reader, root: reader.read(None, None, 999), lambda a, b: (), id="after-seq-above-head"),
])
def test_read(tmp_path, read, expected):
    a_rows, b_rows = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    assert read(_reader(tmp_path), tmp_path) == expected(a_rows, b_rows)


def test_read_of_an_unknown_run_is_refused(tmp_path):
    _interleaved(tmp_path)
    with pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_C))):
        _reader(tmp_path).read(RUN_C, None, 0)


def test_a_run_with_no_journal_file_is_served_from_the_database(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    store = _open_store(tmp_path, repo, RUN_A)
    try:
        store.record_run(Run(
            id=RUN_A, workflow="milestone", repo_dir=repo, base_branch="main", branch_prefix="m1/", status="started",
            started_at=NOW, config=RunConfig(),
        ))
        store.record_story(StoryRun(card_id="story-1", title="The CLI", level=0, status="started"))
        store.record_subtask("story-1", SubtaskRun(card_id="card-1", branch="m1/task-card-1", base_branch="main", status="started"))
    finally:
        store.close()
    journals_before = sorted(tmp_path.rglob(JOURNAL_NAME))
    rows = _reader(tmp_path).read(RUN_A, None, 0)
    assert [(row.run_seq, row.kind) for row in rows] == [(1, "run_upsert"), (2, "story_upsert"), (3, "subtask_upsert")]
    assert (journals_before, sorted(tmp_path.rglob(JOURNAL_NAME))) == ([], [])


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader: reader.read(None, None, 0), lambda rows: tuple(rows), id="read"),
])
def test_reads_past_a_writer_holding_a_write_transaction(tmp_path, read, expected):
    rows = _plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"n": 0})])
    with closing(sqlite3.connect(_db(tmp_path), isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (?, ?, 2, ?, 'story_upsert', '{}', 'live')",
            (rows[0].project_id, RUN_A, TS),
        )
        found = read(_reader(tmp_path))
        writer.execute("ROLLBACK")
    assert found == expected(rows)


@pytest.mark.parametrize("read, outcome, expected", [
    pytest.param(
        lambda reader, root: reader.check_run(RUN_A), pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None,
        id="check-run",
    ),
    pytest.param(
        lambda reader, root: reader.read(RUN_A, None, 0), pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None,
        id="read-run",
    ),
    pytest.param(lambda reader, root: reader.read(None, None, 0), nullcontext(), (), id="read-all"),
    pytest.param(lambda reader, root: reader.read(None, root / "repo", 3), nullcontext(), (), id="read-project"),
])
def test_with_no_database_nothing_is_created(tmp_path, read, outcome, expected):
    (tmp_path / "repo").mkdir()
    before = _files(tmp_path)
    found = None
    with outcome:
        found = read(_reader(tmp_path), tmp_path)
    assert (found, _files(tmp_path)) == (expected, before)


@pytest.mark.parametrize("read", [
    pytest.param(lambda reader: reader.check_run(RUN_A), id="check-run"),
    pytest.param(lambda reader: reader.read(None, None, 0), id="read"),
])
def test_a_newer_schema_is_refused_and_left_alone(tmp_path, read):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        read(_reader(tmp_path))
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("call, expected", [
    pytest.param(lambda reader, root, a: reader.check_run(RUN_A), ["run_known"], id="check-run"),
    pytest.param(lambda reader, root, a: reader.read(RUN_A, None, 0), ["run_known", "read"], id="read-run"),
    pytest.param(lambda reader, root, a: reader.read(None, None, 0), ["read"], id="read-all"),
    pytest.param(lambda reader, root, a: reader.read(None, root / "other", 0), ["lookup", "read"], id="read-project"),
    pytest.param(lambda reader, root, a: reader.read(None, root / "never", 0), ["lookup"], id="read-project-unrecorded"),
])
def test_each_call_one_connection_one_snapshot(tmp_path, call, expected):
    a_rows, _ = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    notes: Notes = []
    reader, database = _noted(tmp_path, notes)
    call(reader, tmp_path, a_rows)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("call, events, outcome", [
    pytest.param(lambda reader, root: reader.read(RUN_A, None, 0), DbEvents, nullcontext(), id="found"),
    pytest.param(lambda reader, root: reader.read(None, root / "never", 0), DbEvents, nullcontext(), id="none"),
    pytest.param(lambda reader, root: reader.check_run(RUN_C), DbEvents, pytest.raises(UnknownRunError), id="unknown-run"),
    pytest.param(
        lambda reader, root: reader.read(RUN_A, None, 0), _ReadRaises, pytest.raises(RuntimeError, match="read failed"),
        id="a-query-raises",
    ),
])
def test_the_connection_is_closed_on_every_path(tmp_path, call, events, outcome):
    _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    database = _Watched(_db(tmp_path), [])
    with outcome:
        call(_reader(tmp_path, database=database, events=events), tmp_path)
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    _plant_lease(tmp_path, a_rows[0].project_id)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    checked = [reader.check_run(RUN_A), reader.check_run(RUN_C)]
    reads = [
        reader.read(RUN_A, None, 0),
        reader.read(None, None, a_rows[2].seq),
        reader.read(None, tmp_path / "other", 0),
        reader.read(RUN_C, None, 0),
    ]
    assert (checked, [len(read) for read in reads]) == ([None, None], [5, 5, 5, 0])
    assert (_tables(tmp_path), _files(tmp_path)) == (tables, files)


@pytest.mark.parametrize("read", [
    pytest.param(lambda reader: reader.read(RUN_A, None, 0), id="read"),
])
def test_an_undecodable_row_raises(tmp_path, read):
    a_rows, _ = _interleaved(tmp_path)
    _plant_undecodable(tmp_path, a_rows[0].project_id)
    with pytest.raises(ValueError, match="Expecting value"):
        read(_reader(tmp_path))
```

- [ ] **Step 6: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_watch_reader.py tests/modules/runstore/application/test_watch.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_watch_reader'` and an `ImportError` for `WatchEvents` from `unlit.modules.runstore.contract` (or for `watch_service` via `helpers.py`).

- [ ] **Step 7: Write the contract**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class WatchEvents:
    """Read the events of `run_id`, of every run of every project with `all_runs` (`--all` or `--all-projects`), or of
    the repository `project` (as typed), in `gseq` order. `None` means "not given": `since` keeps the rows whose per-run
    seq is above it, `since_seq` those whose `gseq` is above it. With `follow`, stream them, the backlog first unless
    `from_now`."""

    run_id: str | None
    all_runs: bool
    project: Path | None
    since: int | None
    follow: bool
    since_seq: int | None
    from_now: bool
```

Append to `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class WatchShown:
    """The one-shot `watch` payload: `events`, one line per event (its journal line plus `gseq`), ascending by `gseq`;
    nothing else."""

    data: dict[str, object]


@dataclass(frozen=True)
class WatchRefused:
    """`watch` refused, before any stream line: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


WatchResult = WatchShown | WatchRefused
```

In `unlit/modules/runstore/contract/__init__.py`, import `WatchEvents` beside the other commands (`from unlit.modules.runstore.contract.commands import ListRuns, ShowEvents, ShowLogs, ShowStatus, WatchEvents`), add `WatchRefused`, `WatchResult`, `WatchShown` to the `results` import (keep it sorted), and append to `__all__`, after `"LogsResult",`:

```python
    "WatchEvents",
    "WatchShown",
    "WatchRefused",
    "WatchResult",
```

- [ ] **Step 8: Write the port**

Create `unlit/modules/runstore/application/ports/watch_reader.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.event_row import EventRow


class WatchReader(Protocol):
    def check_run(self, run_id: str) -> None:
        """Return when an `events` row or a `runs` row knows `run_id`, read in one snapshot of the run database; else
        `UnknownRunError(run_id, None)`. The id is never joined onto a path. Writes nothing."""
        ...

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """Every event whose `seq` is above `after_seq`, ascending by `seq`, narrowed to `run_id` and to the resolved
        folder `project` when given, read in one snapshot of the run database. A `run_id` no event and no `runs` row
        knows raises `UnknownRunError` first; a `project` with no `projects` row reads as no row. Writes nothing."""
        ...
```

- [ ] **Step 9: Write the adapter, on a base it shares with `DbEventsReader`**

`DbWatchReader` needs the same four collaborators as `DbEventsReader`, and the `no-duplicates` guard refuses a second copy of `DbEventsReader.__init__` (and of the open/snapshot/close block, which `DbStatusReader.read` also has). So both readers extend one base, and `DbWatchReader` runs each read through the base's `_snapshot`. `DbEventsReader`'s behaviour does not change.

Create `unlit/modules/runstore/adapters/db_snapshot_reader.py`:

```python
import sqlite3
from collections.abc import Callable

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase


class DbSnapshotReader:
    """The base of a reader of the run database that holds `database`, `queries`, `events` and `projects`, and gives
    them only the connection of the call they serve, so their client is never opened."""

    def __init__(self, database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._projects = projects

    def _snapshot[T](self, read: Callable[[sqlite3.Connection], T]) -> T:
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return read(connection)
        finally:
            connection.close()
```

In `unlit/modules/runstore/adapters/db_events_reader.py`:

1. Replace the four imports of `DbEvents`, `DbProjects`, `RunQueries` and `RunsDatabase` with `from unlit.modules.runstore.adapters.db_snapshot_reader import DbSnapshotReader`.
2. Change `class DbEventsReader:` to `class DbEventsReader(DbSnapshotReader):`.
3. Delete its `__init__` (the five lines from `def __init__(self, database: RunsDatabase, ...` to `self._projects = projects`, and the blank line after them). Nothing else in the file changes.

Create `unlit/modules/runstore/adapters/db_watch_reader.py`:

```python
import sqlite3
from pathlib import Path

from unlit.modules.runstore.adapters.db_snapshot_reader import DbSnapshotReader
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow


class DbWatchReader(DbSnapshotReader):
    """`watch`'s reads of the run database: each call opens its own connection from `database.open_db_for_reading()`,
    makes every read inside one `read_snapshot` on it, and closes it on every path, a raise included. Nothing is written;
    with no database file the in-memory one answers and nothing is created on disk.

    `queries`, `events` and `projects` are only ever given that connection, so their client is never opened. Any error
    of theirs (`StoreSchemaError`, `StoreBusyError`, a row's decoding `ValueError`) propagates unchanged.
    """

    def check_run(self, run_id: str) -> None:
        """`UnknownRunError(run_id, None)` unless an `events` row or a `runs` row knows `run_id`."""
        self._snapshot(lambda connection: self._check(connection, run_id))

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """The rows above `after_seq`, ascending by `seq`: `run_id`'s only when given (checked first, as `check_run`),
        `project`'s only when given (looked up by `DbProjects.lookup`; none when it has no `projects` row)."""
        return self._snapshot(lambda connection: self._rows(connection, run_id, project, after_seq))

    def _check(self, connection: sqlite3.Connection, run_id: str) -> None:
        if not self._queries.run_known(run_id, connection=connection):
            raise UnknownRunError(run_id, None)

    def _rows(
        self, connection: sqlite3.Connection, run_id: str | None, project: Path | None, after_seq: int
    ) -> tuple[EventRow, ...]:
        if run_id is not None:
            self._check(connection, run_id)
        project_id = None
        if project is not None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return ()
        return tuple(self._events.read(after_seq=after_seq, run_id=run_id, project_id=project_id, connection=connection))
```

- [ ] **Step 10: Write the service**

Create `unlit/modules/runstore/application/services/watch_service.py`:

```python
from pathlib import Path

from unlit.modules.runstore.application.logic.watch import check_watch_request, watch_lines
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader


class WatchService:
    def __init__(self, reader: WatchReader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def show(
        self,
        run_id: str | None,
        all_runs: bool,
        project: Path | None,
        since: int | None,
        since_seq: int | None,
        from_now: bool,
    ) -> dict[str, object]:
        """The one-shot `watch` payload, `{"events": [...]}`: the selected events above `since_seq` (0 when `None`), in
        `gseq` order, keeping those whose per-run seq is above `since` (0 when `None`).

        `check_watch_request`'s `CliError` (with no `follow`) is raised before anything is asked. `project` is located
        (`~` expanded, made absolute, symlinks and `..` collapsed) and read whether or not a folder is there. A `run_id`
        the run database does not know raises `UnknownRunError`.
        """
        check_watch_request(run_id, all_runs, project, since, since_seq, from_now, False)
        rows = self._reader.read(run_id, self._located(project), since_seq or 0)
        return {"events": watch_lines(rows, since or 0)}

    def _located(self, project: Path | None) -> Path | None:
        return None if project is None else self._folders.locate(project)[0]
```

- [ ] **Step 11: Write the controller method**

In `unlit/modules/runstore/application/controller.py`:

1. Add the import `from unlit.modules.runstore.application.services.watch_service import WatchService` after the `status_service` import.
2. Add `WatchEvents`, `WatchRefused`, `WatchResult`, `WatchShown` to the `contract` import list (keep it sorted: they go after `StatusShown`).
3. Change `__init__` to:

```python
    def __init__(
        self, status: StatusService, runs: RunsService, events: EventsService, logs: LogsService, watch: WatchService
    ) -> None:
        self._status = status
        self._runs = runs
        self._events = events
        self._logs = logs
        self._watch = watch
```

4. Add this method after `logs`:

```python
    def watch(self, cmd: WatchEvents) -> WatchResult:
        try:
            data = self._watch.show(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
        except _REFUSED as error:
            return WatchRefused(kind=type(error).__name__, message=str(error))
        return WatchShown(data)
```

- [ ] **Step 12: Wire it**

In `unlit/bootstrap/app.py`:

1. Add the imports `from unlit.modules.runstore.adapters.db_watch_reader import DbWatchReader` (after the `db_status_reader` import) and `from unlit.modules.runstore.application.services.watch_service import WatchService` (after the `status_service` import).
2. In `_runstore`, after the `logs_reader = DbLogsReader(...)` block, add:

```python
    watch_reader = DbWatchReader(
        database=database,
        queries=queries,
        events=events,
        projects=projects,
    )
```

3. After the `logs_service = LogsService(...)` block, add:

```python
    watch_service = WatchService(
        reader=watch_reader,
        folders=folders,
    )
```

4. Change the controller line to:

```python
        RunstoreController(status=status_service, runs=runs_service, events=events_service, logs=logs_service, watch=watch_service),
```

- [ ] **Step 13: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_watch_reader.py tests/modules/runstore/application/test_watch.py -q`
Expected: all pass. `tests/modules/runstore/adapters/test_db_events_reader.py` must pass unchanged too: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_events_reader.py -q`.

- [ ] **Step 14: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `scenario-coverage` reports a `WatchResult` variant with no row, check that every `then` is written as a literal `WatchShown(...)`/`WatchRefused(...)` call.

- [ ] **Step 15: Commit**

```bash
git add unlit/modules/runstore/application/ports/watch_reader.py unlit/modules/runstore/adapters/db_watch_reader.py \
  unlit/modules/runstore/adapters/db_snapshot_reader.py unlit/modules/runstore/adapters/db_events_reader.py \
  unlit/modules/runstore/application/services/watch_service.py unlit/modules/runstore/application/controller.py \
  unlit/modules/runstore/contract/commands.py unlit/modules/runstore/contract/results.py unlit/modules/runstore/contract/__init__.py \
  unlit/bootstrap/app.py tests/fakes/fake_watch_reader.py tests/modules/runstore/application/helpers.py \
  tests/modules/runstore/adapters/test_db_watch_reader.py tests/modules/runstore/application/test_watch.py
git commit -m "runstore: the watch use case, one-shot: DbWatchReader, WatchService.show, RunstoreController.watch, contract and wiring (81e48b56)"
```

---
### Task 3: `--follow`: the start read, the polls, `WatchService.follow` and its stream, `WatchFollowing`/`WatchBroken` (B3 `start`/`poll`, B4 `follow` and the stream, B5 follow, B7 version)

**Files:**
- Modify: `unlit/modules/runstore/application/ports/watch_reader.py` (two methods)
- Modify: `unlit/modules/runstore/adapters/db_watch_reader.py` (two methods, one helper)
- Modify: `unlit/modules/runstore/application/services/watch_service.py` (constructor, `follow`, `_stream`)
- Modify: `unlit/modules/runstore/application/controller.py` (`watch`, `logs`, `_until_refused`)
- Modify: `unlit/modules/runstore/contract/results.py`, `contract/__init__.py`
- Modify: `unlit/bootstrap/app.py` (`build_app`, `_runstore`)
- Modify: `tests/modules/runstore/application/helpers.py`
- Modify: `tests/modules/runstore/adapters/test_db_watch_reader.py`
- Modify: `tests/modules/runstore/application/test_watch.py`

**Interfaces:**
- Consumes (Tasks 1, 2): `start_cursor`, `watch_hello`, `watch_lines`; `WatchStart`, `WatchPoll`; `WatchReader`, `DbWatchReader`, `WatchService`, `FakeWatchReader` as Task 2 left them. Existing: `Polls.wait() -> bool` (`application/ports/polls.py`), `SleepingPolls()` (`adapters/sleeping_polls.py`), `FakePolls(*actions)` with `.waits`, `RunsDatabase.store_id(connection)`, `DbEvents.head(*, connection)`, `StoreLayout(data_dir).runs_path`.
- Produces:
  - `WatchReader.start(self) -> WatchStart`, `WatchReader.poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll`, and the same on `DbWatchReader`.
  - `WatchService(reader: WatchReader, folders: RepoFolders, polls: Polls, version: str, runs_dir: Path)`; `follow(self, run_id: str | None, all_runs: bool, project: Path | None, since: int | None, since_seq: int | None, from_now: bool) -> tuple[dict[str, object], Iterator[dict[str, object]]]`.
  - `WatchBroken(kind: str, message: str)`, `WatchFollowing(hello: dict[str, object], lines: Iterator[dict[str, object] | WatchBroken])`, `WatchResult = WatchShown | WatchFollowing | WatchRefused`.
  - `controller(..., watch_polls: FakePolls | None = None)`, `VERSION = "1.2.3"`, `RUNS_DIR = Path("/d/unlit/runs")` in `tests/modules/runstore/application/helpers.py`.

- [ ] **Step 1: Give the test helper the polls, the version and the runs folder**

In `tests/modules/runstore/application/helpers.py`, add `from pathlib import Path` to the imports, these two constants after `HERE = "this-host"`:

```python
VERSION = "1.2.3"

RUNS_DIR = Path("/d/unlit/runs")
```

the keyword `watch_polls: FakePolls | None = None,` after `watch_reader: FakeWatchReader | None = None,`, and replace the `watch=WatchService(...)` argument with:

```python
        watch=WatchService(
            reader=FakeWatchReader() if watch_reader is None else watch_reader,
            folders=folders,
            polls=FakePolls() if watch_polls is None else watch_polls,
            version=VERSION,
            runs_dir=RUNS_DIR,
        ),
```

- [ ] **Step 2: Write the failing use-case tests**

In `tests/modules/runstore/application/test_watch.py`:

1. Replace the import block with:

```python
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_watch_reader import FakeWatchReader
from tests.modules.runstore.application.helpers import RUNS_DIR, VERSION, controller
from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchResult, WatchShown
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart
```

2. Add these rows at the end of `test_watch`'s parameter list (before its closing `])`):

```python
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, project=TYPED, follow=True), WatchRefused("CliError", WITH_RUN), [],
        id="project-with-run-follow",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, project=TYPED, follow=True), WatchRefused("CliError", WITH_ALL), [],
        id="project-with-all-follow",
    ),
    pytest.param(NOTHING, _watch(follow=True), WatchRefused("CliError", EXACTLY_ONE), [], id="exactly-one-follow"),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since=-1, follow=True), WatchRefused("CliError", SINCE_NEGATIVE), [],
        id="since-negative-follow",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, since_seq=-1, follow=True), WatchRefused("CliError", SINCE_SEQ_NEGATIVE), [],
        id="since-seq-negative-follow",
    ),
    pytest.param(
        NOTHING, _watch(run_id=RUN_A, from_now=True, since=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE), [],
        id="from-now-with-since-follow",
    ),
    pytest.param(
        NOTHING, _watch(all_runs=True, from_now=True, since_seq=0, follow=True), WatchRefused("CliError", FROM_NOW_SINCE_SEQ),
        [], id="from-now-with-since-seq-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run", follow=True), WatchRefused("UnknownRunError", UNKNOWN),
        [("check_run", "no-such-run")], id="unknown-run-follow",
    ),
    pytest.param(
        {"unknown": {"no-such-run"}}, _watch(run_id="no-such-run", from_now=True, follow=True),
        WatchRefused("UnknownRunError", UNKNOWN), [("check_run", "no-such-run")], id="unknown-run-follow-from-now",
    ),
    pytest.param(
        {"start_raises": SCHEMA_ERROR}, _watch(run_id=RUN_A, follow=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)),
        [("check_run", RUN_A), ("start",)], id="store-schema-on-start",
    ),
    pytest.param(
        {"start_raises": SCHEMA_ERROR}, _watch(all_runs=True, follow=True), WatchRefused("StoreSchemaError", str(SCHEMA_ERROR)),
        [("start",)], id="store-schema-on-start-all",
    ),
    pytest.param(
        {"start_raises": BUSY_ERROR}, _watch(project=TYPED, follow=True), WatchRefused("StoreBusyError", str(BUSY_ERROR)),
        [("start",)], id="store-busy-on-start",
    ),
```

3. Append to the end of the file:

```python
START = WatchStart(5, "s-1")
C1, C2 = _row(6, 1, RUN_C), _row(7, 2, RUN_C)
F1, F2, F3, F5, F6 = _row(1, 1), _row(2, 2), _row(3, 3), _row(5, 4), _row(6, 5)
OLD1 = _row(1, 1, "run-old", kind="run_upsert", payload={"run_id": "run-old", "status": "cancelled"})
OLD2 = _row(2, 2, "run-old", payload={"status": "started"})


def _follow(**given: object) -> WatchEvents:
    """`_watch(**given)` with `--follow`."""
    return _watch(follow=True, **given)


def _hello(head: int = 5, store_id: str | None = "s-1", reset: bool = False) -> dict[str, object]:
    return {
        "event": "watch", "schema": 2, "am": VERSION, "head": head, "cursor_reset": reset, "store_id": store_id,
        "runs_dir": str(RUNS_DIR),
    }


def _stream(*cursors: tuple[int, int | None], run_id: str | None = None, project: Path | None = None) -> list[tuple[object, ...]]:
    """The reader's calls for one stream: `check_run` when `run_id` is given, `start`, then one `poll` per
    `(after_seq, project_id)` cursor."""
    checked: list[tuple[object, ...]] = [] if run_id is None else [("check_run", run_id)]
    return [*checked, ("start",), *(("poll", after, run_id, project, known) for after, known in cursors)]


def _idle() -> None:
    return None


def _raise(error: BaseException) -> Callable[[], None]:
    def act() -> None:
        raise error
    return act


def _drained(result: WatchResult) -> WatchResult:
    """`result` as it is, or for `WatchFollowing` the same with its lines drained into a list; a `KeyboardInterrupt`
    raised while draining ends the list with the text `"KeyboardInterrupt"`."""
    if not isinstance(result, WatchFollowing):
        return result
    lines: list[object] = []
    try:
        for line in result.lines:
            lines.append(line)
    except KeyboardInterrupt:
        lines.append("KeyboardInterrupt")
    return WatchFollowing(result.hello, lines)


@pytest.mark.parametrize("given, when, then, waits, calls", [
    pytest.param(
        {"polls": [WatchPoll(None, (A1, A2, A3))]}, _follow(run_id=RUN_A),
        WatchFollowing(_hello(), _lines(A1, A2, A3)), 1, _stream((0, None), run_id=RUN_A), id="hello-run",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, ROWS)]}, _follow(all_runs=True),
        WatchFollowing(_hello(), _lines(*ROWS)), 1, _stream((0, None)), id="hello-all",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (A1, A2, A3))]}, _follow(project=TYPED),
        WatchFollowing(_hello(), _lines(A1, A2, A3)), 1, _stream((0, None), project=REPO), id="hello-project",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, A2, A3))]}, _follow(run_id=RUN_A, since=1),
        WatchFollowing(_hello(), _lines(A2, A3)), 1, _stream((0, None), run_id=RUN_A), id="hello-since",
    ),
    pytest.param({}, _follow(all_runs=True, from_now=True), WatchFollowing(_hello(), []), 1, _stream(), id="hello-from-now"),
    pytest.param(
        {"start": WatchStart(1, "s-1"), "polls": [WatchPoll(None, (A1,)), WatchPoll(None, (A2,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A),
        WatchFollowing(_hello(1), _lines(A1, A2)), 3, _stream((0, None), (1, None), (3, None), run_id=RUN_A), id="backlog-then-new",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, B1)), WatchPoll(None, (A2, B2, A3))], "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(), _lines(*ROWS)), 2, _stream((0, None), (2, None)), id="one-cursor-across-runs",
    ),
    pytest.param(
        {
            "start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (F1, F2)), WatchPoll(None, (F3,)), WatchPoll(None, (F5,))],
            "actions": [_idle, _idle, _idle],
        },
        _follow(run_id=RUN_A, since=2),
        WatchFollowing(_hello(2), _lines(F3, F5)), 4, _stream((0, None), (2, None), (3, None), (5, None), run_id=RUN_A),
        id="filtered-rows-advance-cursor",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (F1, F2, F3, F5)), WatchPoll(None, (F6,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A, since=99),
        WatchFollowing(_hello(), []), 3, _stream((0, None), (5, None), (6, None), run_id=RUN_A), id="filtered-quiet",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "polls": [WatchPoll(None, ()), WatchPoll(None, (A1, B1))], "actions": [_idle]},
        _follow(all_runs=True),
        WatchFollowing(_hello(0, None), _lines(A1, B1)), 2, _stream((0, None), (0, None)), id="database-created-later",
    ),
    pytest.param(
        {
            "start": WatchStart(0, None), "polls": [WatchPoll(None, ()), WatchPoll(1, (A1,)), WatchPoll(1, (A2,))],
            "actions": [_idle, _idle],
        },
        _follow(project=TYPED),
        WatchFollowing(_hello(0, None), _lines(A1, A2)), 3, _stream((0, None), (0, None), (1, 1), project=REPO),
        id="project-appears-later",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(0, None), []), 2, _stream((0, None), (0, None)), id="empty-machine",
    ),
    pytest.param(
        {"start": WatchStart(3, "s-1"), "polls": [WatchPoll(None, (B2, A3))], "actions": [_idle]},
        _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(3), _lines(B2, A3)), 2, _stream((3, None)), id="from-now-starts-at-head",
    ),
    pytest.param(
        {"start": WatchStart(3, "s-1"), "polls": [WatchPoll(None, ()), WatchPoll(None, (A3,))], "actions": [_idle, _idle]},
        _follow(run_id=RUN_A, from_now=True),
        WatchFollowing(_hello(3), _lines(A3)), 3, _stream((3, None), (3, None), run_id=RUN_A), id="from-now-skips-backlog",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1, C2))], "actions": [_idle]}, _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(), _lines(C1, C2)), 2, _stream((5, None)), id="all-from-now-runs-created-later",
    ),
    pytest.param(
        {"start": WatchStart(0, None), "polls": [WatchPoll(None, (A1, B1))], "actions": [_idle]},
        _follow(all_runs=True, from_now=True),
        WatchFollowing(_hello(0, None), _lines(A1, B1)), 2, _stream((0, None)), id="from-now-empty-machine",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A2, A3))], "actions": [_idle]}, _follow(run_id=RUN_A, since_seq=1),
        WatchFollowing(_hello(), _lines(A2, A3)), 2, _stream((1, None), (5, None), run_id=RUN_A), id="since-seq-resumes-run",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A2, B2, A3))], "actions": [_idle]}, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(), _lines(A2, B2, A3)), 2, _stream((2, None), (5, None)), id="since-seq-resumes-all",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (A2, A3))], "actions": [_idle]}, _follow(project=TYPED, since_seq=2),
        WatchFollowing(_hello(), _lines(A2, A3)), 2, _stream((2, None), (5, 1), project=REPO), id="since-seq-resumes-project",
    ),
    pytest.param(
        {}, _follow(all_runs=True, since_seq=5), WatchFollowing(_hello(), []), 1, _stream((5, None)),
        id="since-seq-at-head-no-reset",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1,))]}, _follow(all_runs=True, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C1)), 1, _stream((5, None)), id="since-seq-above-head-resets",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (C1, C2))]}, _follow(run_id=RUN_C, since=1, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C2)), 1, _stream((5, None), run_id=RUN_C), id="reset-keeps-filters",
    ),
    pytest.param(
        {"polls": [WatchPoll(1, (C1,))]}, _follow(project=TYPED, since_seq=9),
        WatchFollowing(_hello(reset=True), _lines(C1)), 1, _stream((5, None), project=REPO), id="reset-keeps-project",
    ),
    pytest.param(
        {"start": WatchStart(2, "s-2")}, _follow(all_runs=True, since_seq=2),
        WatchFollowing(_hello(2, "s-2"), []), 1, _stream((2, None)), id="store-id-tells-replaced-database",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (B1, A2, B2, A3))]}, _follow(all_runs=True, since=2, since_seq=1),
        WatchFollowing(_hello(), _lines(A3)), 1, _stream((1, None)), id="since-and-since-seq-both-filter",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, ()), WatchPoll(1, (C1,))], "actions": [_idle]}, _follow(project=TYPED, since_seq=3),
        WatchFollowing(_hello(), _lines(C1)), 2, _stream((3, None), (3, None), project=REPO), id="since-seq-project-created-later",
    ),
    pytest.param(
        {"start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (OLD1, OLD2))]}, _follow(run_id="run-old"),
        WatchFollowing(_hello(2), _lines(OLD1, OLD2)), 1, _stream((0, None), run_id="run-old"), id="legacy-cancelled-unchanged",
    ),
    pytest.param(
        {
            "start": WatchStart(2, "s-1"), "polls": [WatchPoll(None, (A1, B1)), WatchPoll(None, (A2,)), DECODE_ERROR],
            "actions": [_idle, _idle],
        },
        _follow(all_runs=True),
        WatchFollowing(_hello(2), [*_lines(A1, B1, A2), WatchBroken("ValueError", str(DECODE_ERROR))]), 2,
        _stream((0, None), (2, None), (3, None)), id="mid-stream-error",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, BAD, A2))]}, _follow(run_id=RUN_A),
        WatchFollowing(_hello(), [_line(A1), WatchBroken("ValidationError", str(INVALID))]), 0,
        _stream((0, None), run_id=RUN_A), id="validation-mid-poll",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1,)), BUSY_ERROR], "actions": [_idle]}, _follow(all_runs=True),
        WatchFollowing(_hello(), [_line(A1), WatchBroken("StoreBusyError", str(BUSY_ERROR))]), 1,
        _stream((0, None), (1, None)), id="busy-mid-stream",
    ),
    pytest.param(
        {"polls": [WatchPoll(None, (A1, B1))], "actions": [_raise(KeyboardInterrupt())]}, _follow(all_runs=True),
        WatchFollowing(_hello(), [*_lines(A1, B1), "KeyboardInterrupt"]), 1, _stream((0, None)), id="ctrl-c-in-a-wait",
    ),
])
def test_watch_follows(given, when, then, waits, calls):
    reader = FakeWatchReader(given.get("start", START), polls=given.get("polls", ()), projects=PROJECTS)
    polls = FakePolls(*given.get("actions", ()))
    result = controller(watch_reader=reader, watch_polls=polls, folders=FOLDERS).watch(when)
    assert (_drained(result), polls.waits, reader.calls) == (then, waits, calls)


def test_nothing_of_the_stream_runs_until_it_is_iterated():
    reader = FakeWatchReader(START, polls=[WatchPoll(None, (A1,))])
    polls = FakePolls(_idle)
    result = controller(watch_reader=reader, watch_polls=polls, folders=FOLDERS).watch(_follow(all_runs=True))
    assert (type(result), reader.calls, polls.waits) == (WatchFollowing, [("start",)], 0)


def test_an_error_the_controller_does_not_handle_ends_the_stream_unchanged():
    reader = FakeWatchReader(START, polls=[WatchPoll(None, (A1,)), RuntimeError("boom")])
    result = controller(watch_reader=reader, watch_polls=FakePolls(_idle), folders=FOLDERS).watch(_follow(all_runs=True))
    lines = iter(result.lines)
    assert next(lines) == _line(A1)
    with pytest.raises(RuntimeError, match="boom"):
        next(lines)
```

Keep every line within 140 characters (`uv run ruff check` says which); wrap a long `pytest.param(...)` over more lines, never by moving its `then` into a helper.

- [ ] **Step 3: Write the failing adapter tests**

In `tests/modules/runstore/adapters/test_db_watch_reader.py`:

1. Add `from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart` to the imports.
2. Add after `_unknown`:

```python
def _meta_store_id(root: Path) -> str:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute("SELECT value FROM meta WHERE key = 'store_id'").fetchone()[0]


def _stamped(root: Path) -> list[EventRow]:
    """A database stamped by `open_db` (so it has a store id), then one event in each project."""
    RunsDatabase(_db(root), RandomIds()).open_db().close()
    return _plant(root, [(RUN_A, "repo", "run_upsert", {}), (RUN_B, "other", "run_upsert", {})])


def _no_database(root: Path) -> list[EventRow]:
    return []
```

3. Add these tests after `test_a_run_with_no_journal_file_is_served_from_the_database`:

```python
@pytest.mark.parametrize("seed, expected", [
    pytest.param(_stamped, lambda root, rows: WatchStart(rows[-1].seq, _meta_store_id(root)), id="recorded"),
    pytest.param(_no_database, lambda root, rows: WatchStart(0, None), id="no-database"),
])
def test_start_reads_head_and_store_id(tmp_path, seed, expected):
    rows = seed(tmp_path)
    before = _files(tmp_path)
    assert (_reader(tmp_path).start(), _files(tmp_path)) == (expected(tmp_path, rows), before)


@pytest.mark.parametrize("poll, expected, asked", [
    pytest.param(
        lambda reader, root, a: reader.poll(a[1].seq, RUN_A, None, None), lambda a, b: WatchPoll(None, tuple(a[2:])), ["read"],
        id="above-cursor",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", None), lambda a, b: WatchPoll(None, ()), ["lookup"],
        id="project-not-yet-recorded",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "other", None), lambda a, b: WatchPoll(b[0].project_id, tuple(b)),
        ["lookup", "read"], id="project-found",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", a[0].project_id),
        lambda a, b: WatchPoll(a[0].project_id, tuple(a)), ["read"], id="project-id-kept",
    ),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, None, None), lambda a, b: WatchPoll(None, _in_seq_order(a, b)), ["read"],
        id="every-project",
    ),
])
def test_poll(tmp_path, poll, expected, asked):
    a_rows, b_rows = _interleaved(tmp_path)
    (tmp_path / "never").mkdir()
    notes: Notes = []
    reader, _ = _noted(tmp_path, notes)
    found = poll(reader, tmp_path, a_rows)
    assert (found, [name for name, _, _ in notes]) == (expected(a_rows, b_rows), asked)


def test_poll_reads_a_database_created_later(tmp_path):
    reader = _reader(tmp_path)
    first = reader.poll(0, None, None, None)
    absent = not _db(tmp_path).exists()
    rows = _plant(tmp_path, [(RUN_A, "repo", "run_upsert", {})])
    assert (first, absent, reader.poll(0, None, None, None)) == (WatchPoll(None, ()), True, WatchPoll(None, tuple(rows)))
```

4. Add one row to each of these parameter lists (before the closing `])`):

`test_reads_past_a_writer_holding_a_write_transaction`:

```python
    pytest.param(lambda reader: reader.poll(0, None, None, None), lambda rows: WatchPoll(None, tuple(rows)), id="poll"),
```

`test_with_no_database_nothing_is_created`:

```python
    pytest.param(lambda reader, root: reader.start(), nullcontext(), WatchStart(0, None), id="start"),
    pytest.param(lambda reader, root: reader.poll(0, None, None, None), nullcontext(), WatchPoll(None, ()), id="poll-all"),
    pytest.param(
        lambda reader, root: reader.poll(2, None, root / "repo", None), nullcontext(), WatchPoll(None, ()), id="poll-project",
    ),
```

`test_a_newer_schema_is_refused_and_left_alone`:

```python
    pytest.param(lambda reader: reader.start(), id="start"),
    pytest.param(lambda reader: reader.poll(0, None, None, None), id="poll"),
```

`test_each_call_one_connection_one_snapshot`:

```python
    pytest.param(lambda reader, root, a: reader.start(), ["head", "store_id"], id="start"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, None, None), ["read"], id="poll-all"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, root / "never", None), ["lookup"], id="poll-project-unrecorded"),
    pytest.param(lambda reader, root, a: reader.poll(0, None, root / "other", None), ["lookup", "read"], id="poll-project-found"),
    pytest.param(
        lambda reader, root, a: reader.poll(0, None, root / "never", a[0].project_id), ["read"], id="poll-project-id-kept",
    ),
```

`test_the_connection_is_closed_on_every_path`:

```python
    pytest.param(lambda reader, root: reader.start(), DbEvents, nullcontext(), id="start"),
    pytest.param(lambda reader, root: reader.poll(0, RUN_A, None, None), DbEvents, nullcontext(), id="poll-found"),
    pytest.param(
        lambda reader, root: reader.poll(0, None, None, None), _ReadRaises, pytest.raises(RuntimeError, match="read failed"),
        id="poll-a-query-raises",
    ),
```

`test_an_undecodable_row_raises`:

```python
    pytest.param(lambda reader: reader.poll(0, None, None, None), id="poll"),
```

5. Replace `test_reading_writes_nothing` with:

```python
def test_reading_writes_nothing(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    _plant_lease(tmp_path, a_rows[0].project_id)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    checked = [reader.check_run(RUN_A), reader.check_run(RUN_C)]
    reads = [
        reader.read(RUN_A, None, 0),
        reader.read(None, None, a_rows[2].seq),
        reader.read(None, tmp_path / "other", 0),
        reader.read(RUN_C, None, 0),
    ]
    polls = [
        reader.poll(0, None, None, None),
        reader.poll(a_rows[2].seq, RUN_A, None, None),
        reader.poll(0, None, tmp_path / "other", None),
        reader.poll(0, None, tmp_path / "never-recorded", None),
    ]
    assert (checked, [len(read) for read in reads], [len(poll.rows) for poll in polls]) == ([None, None], [5, 5, 5, 0], [10, 2, 5, 0])
    assert reader.start().head == a_rows[-1].seq + 1
    assert (_tables(tmp_path), _files(tmp_path)) == (tables, files)
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_watch_reader.py tests/modules/runstore/application/test_watch.py -q`
Expected: `ImportError: cannot import name 'WatchBroken' from 'unlit.modules.runstore.contract'` for `IW`, and in `RW` the new rows fail with `AttributeError: 'DbWatchReader' object has no attribute 'start'` (or `'poll'`).

- [ ] **Step 5: Widen the contract**

In `unlit/modules/runstore/contract/results.py`, add `from collections.abc import Iterator` if it is not imported yet (it is, for `LogsFollowing`), and replace `WatchResult = WatchShown | WatchRefused` with:

```python
@dataclass(frozen=True)
class WatchBroken:
    """A refusal that ended a `watch --follow` stream after its hello: `kind` is the refusing error's class name,
    `message` its text. Always the stream's last item."""

    kind: str
    message: str


@dataclass(frozen=True)
class WatchFollowing:
    """`watch --follow` accepted: `hello` is the first line; `lines` the rest, produced as they are iterated: each event
    as its journal line plus `gseq`, the backlog first unless `--from-now`, or a `WatchBroken` last when a refusal ends
    the stream. Ctrl-C and a closed pipe propagate out of the iteration unchanged."""

    hello: dict[str, object]
    lines: Iterator[dict[str, object] | WatchBroken]


WatchResult = WatchShown | WatchFollowing | WatchRefused
```

In `contract/__init__.py`, add `WatchBroken` and `WatchFollowing` to the `results` import (sorted) and to `__all__` after `"WatchShown",`:

```python
    "WatchFollowing",
    "WatchBroken",
```

- [ ] **Step 6: Widen the port**

Replace `unlit/modules/runstore/application/ports/watch_reader.py` with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart


class WatchReader(Protocol):
    def start(self) -> WatchStart:
        """The machine-wide head of the events and the run database's store id, read in one snapshot; `WatchStart(0,
        None)` with no database file. Writes nothing."""
        ...

    def check_run(self, run_id: str) -> None:
        """Return when an `events` row or a `runs` row knows `run_id`, read in one snapshot of the run database; else
        `UnknownRunError(run_id, None)`. The id is never joined onto a path. Writes nothing."""
        ...

    def read(self, run_id: str | None, project: Path | None, after_seq: int) -> tuple[EventRow, ...]:
        """Every event whose `seq` is above `after_seq`, ascending by `seq`, narrowed to `run_id` and to the resolved
        folder `project` when given, read in one snapshot of the run database. A `run_id` no event and no `runs` row
        knows raises `UnknownRunError` first; a `project` with no `projects` row reads as no row. Writes nothing."""
        ...

    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        """One poll, read in one snapshot on a connection of its own, closed before it returns: with a `project` whose
        `project_id` is still `None`, the project is looked up first, and while it has no `projects` row the poll is
        `WatchPoll(None, ())` with no row read; otherwise the rows above `after_seq`, ascending by `seq`, narrowed to
        `run_id` and to the project id when given, with that id. Writes nothing."""
        ...
```

- [ ] **Step 7: Widen the adapter**

In `unlit/modules/runstore/adapters/db_watch_reader.py`, add the import `from unlit.modules.runstore.domain.watch_read import WatchPoll, WatchStart` (after the `event_row` import), and add these methods to `DbWatchReader`. `start` goes before `check_run`; `poll` and `_start` after `read`, before `_check`; `_poll` at the end of the class:

```python
    def start(self) -> WatchStart:
        """The events' machine-wide head and the database's store id, both read in one snapshot."""
        return self._snapshot(self._start)
```

```python
    def poll(self, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None) -> WatchPoll:
        """One poll above `after_seq`: `project` is looked up only while `project_id` is `None`, and while it has no
        `projects` row no row is read."""
        return self._snapshot(lambda connection: self._poll(connection, after_seq, run_id, project, project_id))

    def _start(self, connection: sqlite3.Connection) -> WatchStart:
        return WatchStart(self._events.head(connection=connection), self._database.store_id(connection))
```

```python
    def _poll(
        self, connection: sqlite3.Connection, after_seq: int, run_id: str | None, project: Path | None, project_id: int | None
    ) -> WatchPoll:
        if project is not None and project_id is None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return WatchPoll(None, ())
        rows = self._events.read(after_seq=after_seq, run_id=run_id, project_id=project_id, connection=connection)
        return WatchPoll(project_id, tuple(rows))
```

`self._database.store_id(connection)` must be called on the instance (not `RunsDatabase.store_id`), so `RW`'s `_Watched` can note it.

- [ ] **Step 8: Write the stream**

Replace `unlit/modules/runstore/application/services/watch_service.py` with:

```python
from collections.abc import Iterator
from pathlib import Path

from unlit.modules.runstore.application.logic.watch import check_watch_request, start_cursor, watch_hello, watch_lines
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.ports.watch_reader import WatchReader


class WatchService:
    def __init__(self, reader: WatchReader, folders: RepoFolders, polls: Polls, version: str, runs_dir: Path) -> None:
        self._reader = reader
        self._folders = folders
        self._polls = polls
        self._version = version
        self._runs_dir = runs_dir

    def show(
        self,
        run_id: str | None,
        all_runs: bool,
        project: Path | None,
        since: int | None,
        since_seq: int | None,
        from_now: bool,
    ) -> dict[str, object]:
        """The one-shot `watch` payload, `{"events": [...]}`: the selected events above `since_seq` (0 when `None`), in
        `gseq` order, keeping those whose per-run seq is above `since` (0 when `None`).

        `check_watch_request`'s `CliError` (with no `follow`) is raised before anything is asked. `project` is located
        (`~` expanded, made absolute, symlinks and `..` collapsed) and read whether or not a folder is there. A `run_id`
        the run database does not know raises `UnknownRunError`.
        """
        check_watch_request(run_id, all_runs, project, since, since_seq, from_now, False)
        rows = self._reader.read(run_id, self._located(project), since_seq or 0)
        return {"events": watch_lines(rows, since or 0)}

    def follow(
        self,
        run_id: str | None,
        all_runs: bool,
        project: Path | None,
        since: int | None,
        since_seq: int | None,
        from_now: bool,
    ) -> tuple[dict[str, object], Iterator[dict[str, object]]]:
        """The hello line and the stream of the selected events.

        Refused, in this order, before the hello: `check_watch_request`'s `CliError` (with `follow`), before anything is
        asked; with a `run_id`, `UnknownRunError` from the run check; any error of the start read. The start read gives
        the head and store id the hello reports, and with `start_cursor` where the cursor starts. Nothing of the stream
        runs until it is iterated. The stream polls once at once (the backlog) unless `from_now`, then once after each
        `Polls.wait` that returns `True`, and stops with no further line when one returns `False`. One cursor spans every
        poll: each row a poll reads moves it, whether or not `since` (0 when `None`) lets it through, and the project id
        a poll found is kept for the next. A row that fails, or a failing poll, raises out of the iteration after the
        lines before it.
        """
        check_watch_request(run_id, all_runs, project, since, since_seq, from_now, True)
        located = self._located(project)
        if run_id is not None:
            self._reader.check_run(run_id)
        start = self._reader.start()
        start_gseq, reset = start_cursor(start.head, from_now, since_seq)
        hello = watch_hello(self._version, start, reset, self._runs_dir)
        return hello, self._stream(run_id, located, since or 0, start_gseq, not from_now)

    def _located(self, project: Path | None) -> Path | None:
        return None if project is None else self._folders.locate(project)[0]

    def _stream(self, run_id: str | None, project: Path | None, since: int, gseq: int, backlog: bool) -> Iterator[dict[str, object]]:
        project_id = None
        polling = backlog or self._polls.wait()
        while polling:
            read = self._reader.poll(gseq, run_id, project, project_id)
            project_id = read.project_id
            for row in read.rows:
                gseq = row.seq
                yield from watch_lines((row,), since)
            polling = self._polls.wait()
```

- [ ] **Step 9: Write the controller's follow branch**

In `unlit/modules/runstore/application/controller.py`:

1. Change `from collections.abc import Iterator` to `from collections.abc import Callable, Iterator`.
2. Add `WatchBroken` and `WatchFollowing` to the `contract` import list (sorted).
3. In `logs`, change `return LogsFollowing(hello, _until_refused(lines))` to `return LogsFollowing(hello, _until_refused(lines, LogsBroken))`.
4. Replace `watch` with:

```python
    def watch(self, cmd: WatchEvents) -> WatchResult:
        try:
            if cmd.follow:
                hello, lines = self._watch.follow(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
                return WatchFollowing(hello, _until_refused(lines, WatchBroken))
            data = self._watch.show(cmd.run_id, cmd.all_runs, cmd.project, cmd.since, cmd.since_seq, cmd.from_now)
        except _REFUSED as error:
            return WatchRefused(kind=type(error).__name__, message=str(error))
        return WatchShown(data)
```

5. Replace `_until_refused` with:

```python
def _until_refused[B](lines: Iterator[dict[str, object]], broken: Callable[[str, str], B]) -> Iterator[dict[str, object] | B]:
    try:
        yield from lines
    except _REFUSED as error:
        yield broken(type(error).__name__, str(error))
```

`logs` yields exactly what it yielded before: `LogsBroken(kind, message)` built from the same two values (`IL::test_logs_follows` still passes unchanged).

- [ ] **Step 10: Wire the version, the runs folder and the polls**

In `unlit/bootstrap/app.py`:

1. In `build_app`, add `version = importlib.metadata.version("unlit")` as its first line, change the `_runstore` call to `_runstore(settings=settings, files=files, clock=clock, ids=ids, version=version)`, and change `version=importlib.metadata.version("unlit"),` in `App(...)` to `version=version,`.
2. Change `_runstore`'s signature to:

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, version: str
) -> tuple[RunstoreController, SqliteClient]:
```

3. Replace the `watch_service = WatchService(...)` block with:

```python
    watch_service = WatchService(
        reader=watch_reader,
        folders=folders,
        polls=SleepingPolls(),
        version=version,
        runs_dir=layout.runs_path,
    )
```

This `SleepingPolls()` is the stream's own, not the one `logs_service` holds.

- [ ] **Step 11: Run the new tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runstore/adapters/test_db_watch_reader.py tests/modules/runstore/application/test_watch.py tests/modules/runstore/application/test_logs.py -q`
Expected: all pass.

- [ ] **Step 12: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check` refuses `WatchService`'s plain `version`/`runs_dir` arguments or the `Iterator` in `contract/`, stop and report it (Global Constraints).

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/runstore/application/ports/watch_reader.py unlit/modules/runstore/adapters/db_watch_reader.py \
  unlit/modules/runstore/application/services/watch_service.py unlit/modules/runstore/application/controller.py \
  unlit/modules/runstore/contract/results.py unlit/modules/runstore/contract/__init__.py unlit/bootstrap/app.py \
  tests/modules/runstore/application/helpers.py tests/modules/runstore/adapters/test_db_watch_reader.py \
  tests/modules/runstore/application/test_watch.py
git commit -m "runstore: watch --follow: the start read, the polls, WatchService.follow and its stream, WatchFollowing and WatchBroken (81e48b56)"
```

---
### Task 4: The `watch` command and the acceptance proof (B6, B7's `_cli`, B8)

**Files:**
- Create: `unlit/cli/commands/watch.py`
- Modify: `unlit/bootstrap/app.py` (`_cli`, one import)
- Modify: `tests/cli/conftest.py` (one import, one `register`)
- Create: `tests/cli/commands/test_watch.py`
- Create: `tests/acceptance/test_watch.py`

**Interfaces:**
- Consumes (Tasks 2, 3): `RunstoreController.watch(cmd: WatchEvents) -> WatchResult`; `WatchEvents`, `WatchShown`, `WatchRefused`, `WatchFollowing`, `WatchBroken`. Existing: `runstore_controller(ctx)` (`unlit/cli/dependencies.py`); `engine_show`, `engine_fail`, `stream_line`, `stream_fail`, `silence_stdout` (`unlit/cli/terminal.py`); the `client` fixtures of `tests/cli/conftest.py` and `tests/acceptance/conftest.py`.
- Produces: `watch(ctx, run_id, all_runs, all_projects, project, since, follow, since_seq, from_now, pretty) -> None` and `register(cli: typer.Typer) -> None` in `unlit/cli/commands/watch.py`.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/cli/commands/watch.py && uv run xarch where tests/cli/commands/test_watch.py && uv run xarch where tests/acceptance/test_watch.py`
Expected: `cli/` (may import any module's `application/controller.py` and `contract/`), a rendering-tier and an acceptance-tier test.

- [ ] **Step 2: Write the failing rendering tests**

In `tests/cli/conftest.py`, add `from unlit.cli.commands import watch as watch_commands` after the `tags` import, and `watch_commands.register(cli)` after `logs_commands.register(cli)`.

Create `tests/cli/commands/test_watch.py`:

```python
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchShown

EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)


def _echo(cmd: WatchEvents) -> WatchShown:
    return WatchShown({
        "run_id": cmd.run_id, "all_runs": cmd.all_runs, "project": cmd.project, "since": cmd.since, "follow": cmd.follow,
        "since_seq": cmd.since_seq, "from_now": cmd.from_now,
    })


def _refused(cmd: WatchEvents) -> WatchRefused:
    return WatchRefused("CliError", EXACTLY_ONE)


def _echoed(run_id: str, all_runs: str, project: str, since: str, follow: str, since_seq: str, from_now: str) -> str:
    """The compact envelope `_echo` prints, each value given as its JSON text."""
    return (
        f'{{"data":{{"all_runs":{all_runs},"follow":{follow},"from_now":{from_now},"project":{project},"run_id":{run_id},'
        f'"since":{since},"since_seq":{since_seq}}},"ok":true}}\n'
    )


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(_echo, ["watch", "run-a"], 0, _echoed('"run-a"', "false", "null", "null", "false", "null", "false"), id="shown"),
    pytest.param(
        _echo, ["watch", "run-a", "--pretty"], 0,
        '{\n  "data": {\n    "all_runs": false,\n    "follow": false,\n    "from_now": false,\n    "project": null,\n'
        '    "run_id": "run-a",\n    "since": null,\n    "since_seq": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["watch"], 3, '{"error":{"message":"' + EXACTLY_ONE + '","type":"CliError"},"ok":false}\n', id="refused",
    ),
    pytest.param(
        _refused, ["watch", "--pretty"], 3,
        '{\n  "error": {\n    "message": "' + EXACTLY_ONE + '",\n    "type": "CliError"\n  },\n  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(_echo, ["watch", "--all"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"), id="arguments-all"),
    pytest.param(
        _echo, ["watch", "--all-projects"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"),
        id="arguments-all-projects",
    ),
    pytest.param(
        _echo, ["watch", "--all", "--all-projects"], 0, _echoed("null", "true", "null", "null", "false", "null", "false"),
        id="arguments-both",
    ),
    pytest.param(
        _echo, ["watch", "--project", "~/x", "--since", "0", "--since-seq", "0", "--follow", "--from-now"], 0,
        _echoed("null", "false", '"~/x"', "0", "true", "0", "true"), id="arguments-every-option",
    ),
])
def test_watch_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(watch=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["watch", "--all", "--since", "abc"], id="since-not-an-integer"),
    pytest.param(["watch", "--all", "--since-seq", "abc"], id="since-seq-not-an-integer"),
    pytest.param(["watch", "--nope"], id="unknown-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.watch.called, '"ok"' in result.stdout) == (2, False, False)


HELLO = {
    "event": "watch", "schema": 2, "am": "1.2.3", "head": 2, "cursor_reset": False, "store_id": "s-1",
    "runs_dir": "/d/unlit/runs",
}
HELLO_LINE = '{"am":"1.2.3","cursor_reset":false,"event":"watch","head":2,"runs_dir":"/d/unlit/runs","schema":2,"store_id":"s-1"}\n'


def _event(gseq: int, kind: str) -> dict[str, object]:
    return {
        "seq": gseq, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": kind, "story": None, "card": None,
        "phase": None, "attempt": None, "payload": {"status": "started"}, "gseq": gseq,
    }


def _event_line(gseq: int, kind: str) -> str:
    return (
        f'{{"attempt":null,"card":null,"event":"{kind}","gseq":{gseq},"payload":{{"status":"started"}},"phase":null,'
        f'"run_id":"run-a","seq":{gseq},"story":null,"ts":"2026-10-07T12:00:00Z"}}\n'
    )


ONE, TWO = _event(1, "run_upsert"), _event(2, "story_upsert")
ONE_LINE, TWO_LINE = _event_line(1, "run_upsert"), _event_line(2, "story_upsert")
UNDECODABLE = "Expecting value: line 1 column 1 (char 0)"


def _lines(*items: object, then: BaseException | None = None):
    def answer(cmd: WatchEvents) -> WatchFollowing:
        def lines():
            yield from items
            if then is not None:
                raise then
        return WatchFollowing(HELLO, lines())
    return answer


@pytest.mark.parametrize("answer, extra, code, out, err", [
    pytest.param(_lines(ONE, TWO), [], 0, HELLO_LINE + ONE_LINE + TWO_LINE, "", id="hello-then-lines"),
    pytest.param(_lines(ONE, TWO), ["--pretty"], 0, HELLO_LINE + ONE_LINE + TWO_LINE, "", id="pretty-changes-no-stream-byte"),
    pytest.param(
        _lines(ONE, WatchBroken("ValueError", UNDECODABLE), TWO), [], 3, HELLO_LINE + ONE_LINE, f"unlit watch: {UNDECODABLE}\n",
        id="broken",
    ),
    pytest.param(_lines(ONE, then=KeyboardInterrupt()), [], 0, HELLO_LINE + ONE_LINE, "", id="ctrl-c"),
    pytest.param(_lines(then=BrokenPipeError()), [], 0, HELLO_LINE, "", id="closed-pipe-after-hello"),
])
def test_watch_streams(client, answer, extra, code, out, err):
    result = client(runstore=Mock(watch=answer))(["watch", "--all", "--follow", *extra])
    assert (result.exit_code, result.stdout, result.stderr) == (code, out, err)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_watch.py -q`
Expected: every `tests/cli` test errors with `ImportError: cannot import name 'watch' from 'unlit.cli.commands'` (the conftest imports it).

- [ ] **Step 4: Write the command**

Create `unlit/cli/commands/watch.py`:

```python
from collections.abc import Iterator
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, silence_stdout, stream_fail, stream_line
from unlit.modules.runstore.contract import WatchBroken, WatchEvents, WatchFollowing, WatchRefused, WatchShown


def watch(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(
        None,
        metavar="[RUN_ID]",
        help="The run whose events are read. Omit it and pass --all,"
        " --all-projects or --project.",
    ),
    all_runs: bool = typer.Option(False, "--all", help="Read every run's events, of every project."),
    all_projects: bool = typer.Option(
        False,
        "--all-projects",
        help="Read every run's events, of every project (the same as --all).",
    ),
    project: Path | None = typer.Option(
        None,
        "--project",
        metavar="PATH",
        help="Read only the runs of this repository. A path that never ran has"
        " no events.",
    ),
    since: int | None = typer.Option(
        None,
        "--since",
        metavar="SEQ",
        help="Only events whose per-run seq is greater than SEQ (default 0);"
        " across runs, each run's own seq.",
    ),
    follow: bool = typer.Option(
        False,
        "--follow",
        help="Keep printing events, one JSON object per line, until interrupted.",
    ),
    since_seq: int | None = typer.Option(
        None,
        "--since-seq",
        metavar="GSEQ",
        help="Only events whose global gseq is greater than GSEQ: resume after"
        " the last gseq you read. Exclusive with --from-now.",
    ),
    from_now: bool = typer.Option(
        False,
        "--from-now",
        help=(
            "With --follow, skip the backlog: print only events appended after"
            " the command starts. Exclusive with --since and --since-seq."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Print a run's events, every run's, or one repository's, once as one
    envelope, in gseq order. Each event is a journal line plus its gseq.

    With --follow, print a hello line and then each event as its own line of
    JSON, the backlog first and then new ones as they are recorded, until
    interrupted. With --follow --from-now, the backlog is skipped and only
    events recorded after the start are printed. With --since-seq GSEQ, only
    events whose gseq is above GSEQ are printed, once or as a stream: pass
    the last gseq you read to resume. A refusal is still one envelope at
    exit 3, printed before any stream line.
    """
    command = WatchEvents(run_id, all_runs or all_projects, project, since, follow, since_seq, from_now)
    match runstore_controller(ctx).watch(command):
        case WatchShown(data):
            engine_show(data, pretty=pretty)
        case WatchRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)
        case WatchFollowing(hello, lines):
            _stream(hello, lines)


def _stream(hello: dict[str, object], lines: Iterator[dict[str, object] | WatchBroken]) -> None:
    try:
        stream_line(hello)
        for line in lines:
            if isinstance(line, WatchBroken):
                stream_fail("watch", line.message)
            stream_line(line)
    except KeyboardInterrupt:
        return
    except BrokenPipeError:
        silence_stdout()
        return


def register(cli: typer.Typer) -> None:
    """Add `watch` to `cli` as a top-level command."""
    cli.command()(watch)
```

The docstring and every help string are `am`'s (`cli.py:3694-3751`), verbatim.

- [ ] **Step 5: Run the rendering tests to verify they pass**

Run: `timeout 300 uv run pytest tests/cli -q`
Expected: all pass.

- [ ] **Step 6: Write the failing acceptance tests**

Create `tests/acceptance/test_watch.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

UNKNOWN = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
ESCAPE = "run '../escape' is not in the projection (`unlit runs --all-projects` lists the ones that are)"
EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project:"
    " `unlit watch RUN_ID` reads one run, `unlit watch --all` every run of every"
    " project, `unlit watch --project PATH` one repository's runs"
)
NEEDS_FOLLOW = (
    "--from-now needs --follow: it skips the backlog of a stream,"
    " and without --follow there is only the backlog"
)


def _nothing(tmp: Path) -> None:
    return None


def _repo(tmp: Path) -> None:
    (tmp / "repo").mkdir()


def _newer_runs_db(tmp: Path) -> None:
    path = tmp / "data" / "unlit" / "runs.db"
    path.parent.mkdir(parents=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA user_version = 1000")


def _empty(tmp: Path) -> dict[str, object]:
    return {"ok": True, "data": {"events": []}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _newer(tmp: Path) -> dict[str, object]:
    return _refused(
        "StoreSchemaError",
        f"{tmp / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
        " unlit is older than the database. Upgrade unlit; nothing has been changed",
    )


def _printed(document: dict[str, object], pretty: bool) -> str:
    """`document` as `engine_show`/`engine_fail` print it, with its newline."""
    indent, separators = (2, None) if pretty else (None, (",", ":"))
    return json.dumps(document, indent=indent, separators=separators, sort_keys=True) + "\n"


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, args, code, expected, pretty", [
    pytest.param(_nothing, lambda t: ["watch", "--all"], 0, _empty, False, id="all-empty"),
    pytest.param(_nothing, lambda t: ["watch", "--all-projects"], 0, _empty, False, id="all-projects-empty"),
    pytest.param(_repo, lambda t: ["watch", "--project", str(t / "repo")], 0, _empty, False, id="project-empty"),
    pytest.param(_nothing, lambda t: ["watch", "--project", str(t / "missing")], 0, _empty, False, id="project-missing"),
    pytest.param(
        _nothing, lambda t: ["watch", "run-x"], 3, lambda t: _refused("UnknownRunError", UNKNOWN), False, id="unknown-run",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "run-x", "--follow"], 3, lambda t: _refused("UnknownRunError", UNKNOWN), False,
        id="unknown-run-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "../escape"], 3, lambda t: _refused("UnknownRunError", ESCAPE), False, id="path-like-run",
    ),
    pytest.param(_nothing, lambda t: ["watch"], 3, lambda t: _refused("CliError", EXACTLY_ONE), False, id="exactly-one"),
    pytest.param(
        _nothing, lambda t: ["watch", "--all", "--from-now"], 3, lambda t: _refused("CliError", NEEDS_FOLLOW), False,
        id="from-now-without-follow",
    ),
    pytest.param(
        _nothing, lambda t: ["watch", "--all", "--follow", "--since", "-1"], 3,
        lambda t: _refused("CliError", "--since must be 0 or more, got -1"), False, id="since-negative-follow",
    ),
    pytest.param(_nothing, lambda t: ["watch", "--all", "--pretty"], 0, _empty, True, id="pretty"),
    pytest.param(_newer_runs_db, lambda t: ["watch", "--all"], 3, _newer, False, id="newer-runs-db"),
    pytest.param(_newer_runs_db, lambda t: ["watch", "--all", "--follow"], 3, _newer, False, id="newer-runs-db-follow"),
])
def test_watch(client, settings, tmp_path, prepare, args, code, expected, pretty):
    prepare(tmp_path)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    assert (result.exit_code, result.stdout, result.stderr) == (code, _printed(expected(tmp_path), pretty), "")
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)
    assert (settings.data_dir / "runs").exists() is False


@pytest.mark.parametrize("args", [
    pytest.param(["watch", "--all", "--since", "abc"], id="since-not-an-integer"),
    pytest.param(["watch", "--all", "--since-seq", "abc"], id="since-seq-not-an-integer"),
])
def test_watch_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, '"ok"' in result.stdout, _snapshot(settings.data_dir)) == (2, False, before)


HELP = (
    "Print a run's events, every run's, or one repository's, once as one envelope, in gseq order.",
    "Each event is a journal line plus its gseq.",
    "With --follow, print a hello line and then each event as its own line of JSON,",
    "A refusal is still one envelope at exit 3, printed before any stream line.",
    "The run whose events are read. Omit it and pass --all, --all-projects or --project.",
    "Read every run's events, of every project.",
    "Read every run's events, of every project (the same as --all).",
    "Read only the runs of this repository. A path that never ran has no events.",
    "Only events whose per-run seq is greater than SEQ (default 0); across runs, each run's own seq.",
    "Keep printing events, one JSON object per line, until interrupted.",
    "Only events whose global gseq is greater than GSEQ: resume after the last gseq you read. Exclusive with --from-now.",
    "With --follow, skip the backlog: print only events appended after the command starts. Exclusive with --since and --since-seq.",
    "Indent the JSON envelope.",
    "[RUN_ID]",
    "PATH",
    "SEQ",
    "GSEQ",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_watch_help_is_am_s(client):
    own, root = _flat(client(["watch", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bwatch\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
```

- [ ] **Step 7: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/acceptance/test_watch.py -q`
Expected: FAIL: exit code 2 (`No such command 'watch'`) on every row.

- [ ] **Step 8: Register the command in the app**

In `unlit/bootstrap/app.py`, add `from unlit.cli.commands import watch as watch_commands` after the `tags` command import, and `watch_commands.register(cli)` after `logs_commands.register(cli)` in `_cli()`.

- [ ] **Step 9: Run the acceptance tests to verify they pass**

Run: `timeout 300 uv run pytest tests/acceptance/test_watch.py -q`
Expected: all pass. If a `HELP` phrase is missing only because the help box wrapped a word at a hyphen, print `_flat(client(["watch", "--help"]).stdout)` once and compare; the text must still be `am`'s, so fix the phrase's whitespace, not the help string.

- [ ] **Step 10: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add unlit/cli/commands/watch.py unlit/bootstrap/app.py tests/cli/conftest.py tests/cli/commands/test_watch.py tests/acceptance/test_watch.py
git commit -m "watch: the command, registered beside logs (81e48b56)"
```

---
### Task 5: The test maps and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (Findings 25-29, `## Where each name went`, the abbreviations, 57 rows)
- Modify: `docs/project/engine-test-map/test_cli_read_only.md` (`Source:` line, Finding 6, rows `:186`, `:193`)
- Modify: `docs/project/engine-test-map/README.md` (milestone 2 table rows of the two maps, findings index items 146-151)

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1-4 (`LW`, `RW`, `IW`, `CW`, `XW`), and `TL::test_silence_stdout` rows `a-pipe`, `no-descriptor` (landed with card `d47a4cd8`).
- Produces: maps in which `grep -rn 'card 03.2.5.6' docs/project/engine-test-map/` finds nothing.

- [ ] **Step 1: Confirm the starting point**

Run: `grep -c 'card 03.2.5.6' docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md`
Expected: `test_cli.md:57`, `test_cli_read_only.md:2`.

- [ ] **Step 2: Rewrite the rows of `test_cli.md`**

Run this script once from the worktree root. It changes only the 57 rows it names, keeps each row's first cell (the `am` test), and fails loudly if a row it expects is missing.

```bash
uv run python - <<'EOF'
from pathlib import Path

path = Path("docs/project/engine-test-map/test_cli.md")
lines = path.read_text(encoding="utf-8").split("\n")

LOGS_TAIL = "; `watch`: card 03.2.5.6 |"
LOGS_NEW_TAIL = "; no `watch` half: the test drives `logs` only |"

WATCH = {
    "12327": ("reshaped", "`RW::test_read`, `LW::test_watch_lines`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer`",
              "row `one-run`; row `since-zero-keeps-every-row`, `LW::test_a_lines_keys_are_the_journal_lines_then_gseq`; row `run`; row `shown-pretty`"),
    "12358": ("reshaped", "`LW::test_watch_lines`, `IW::test_watch`", "row `since-filters-each-runs-own-seq`; row `since`"),
    "12386": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`",
              "row `since-negative`; rows `since-negative`, `since-negative-follow`"),
    "12395": ("reshaped", "`RW::test_check_run`, `RW::test_with_no_database_nothing_is_created`, `IW::test_watch`, `XW::test_watch`",
              "row `unknown`; rows `check-run`, `read-run`; row `unknown-run`; row `unknown-run`"),
    "12407": ("reshaped", "`RW::test_check_run`, `IW::test_watch`", "row `known-by-runs-row-only`; row `empty`"),
    "12423": ("reshaped", "`RW::test_check_run`", "row `known-by-lease-events`"),
    "12434": ("left", "`RE::test_a_run_with_no_journal_file_is_served_from_the_database`, `RW::test_a_run_with_no_journal_file_is_served_from_the_database`",
              "the `events` half: `RE::test_a_run_with_no_journal_file_is_served_from_the_database`; `export`: not brought over; `watch` half: `RW::test_a_run_with_no_journal_file_is_served_from_the_database`"),
    "12459": ("reshaped", "`RW::test_check_run`, `XW::test_watch`", "rows `dotdot-escape`, `slash`, `dot`, `dotdot`, `empty` (a bad journal above `runs/` is never read); row `path-like-run`"),
    "12472": ("reshaped", "`RW::test_read`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer`",
              "row `every-project-in-gseq-order`; row `all`; rows `arguments-all`, `arguments-all-projects`, `arguments-both`"),
    "12497": ("reshaped", "`RW::test_read`, `IW::test_watch`", "rows `one-project`, `project-unknown`; row `project-located`"),
    "12519": ("reshaped", "`RW::test_read`, `IW::test_watch`, `XW::test_watch`",
              "rows `one-project-dotdot-spelling`, `project-missing`; rows `project-located`, `project-not-a-folder-still-read` (Finding 29); row `project-missing`"),
    "12541": ("reshaped", "`RW::test_with_no_database_nothing_is_created`, `XW::test_watch`", "rows `read-all`, `read-project`, `poll-all`, `poll-project`; rows `all-empty`, `all-projects-empty`, `project-empty`"),
    "12551": ("reshaped", "`RW::test_reads_past_a_writer_holding_a_write_transaction`", "rows `read`, `poll`"),
    "12590": ("moved", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`",
              "the 11 rows, `run-project` to `since-alone`; the refused rows `project-with-run`, `project-with-all`, `exactly-one-*` and their `-follow` rows"),
    "12657": ("reshaped", "`LW::test_watch_hello_is_schema_2`, `IW::test_watch_follows`", "rows `recorded`, `no-database-keeps-store-id-none`; rows `hello-*`"),
    "12707": ("reshaped", "`LW::test_watch_lines`, `IW::test_watch_follows`", "row `legacy-cancelled-unchanged`; row `legacy-cancelled-unchanged`"),
    "12726": ("reshaped", "`IW::test_watch_follows`, `CW::test_watch_streams`",
              "rows `hello-run`, `hello-all`, `hello-project`; rows `hello-then-lines`, `pretty-changes-no-stream-byte`"),
    "12755": ("reshaped", "`IW::test_watch`, `CW::test_watch_renders_the_controllers_answer`, `XW::test_watch`",
              "the `-follow` refused rows; row `refused-pretty`; rows `unknown-run-follow`, `since-negative-follow`"),
    "12812": ("reshaped", "`IW::test_watch_follows`", "row `backlog-then-new` (Finding 27)"),
    "12838": ("reshaped", "`IW::test_watch_follows`", "row `one-cursor-across-runs`"),
    "12872": ("reshaped", "`IW::test_watch_follows`", "rows `filtered-rows-advance-cursor`, `filtered-quiet`: the polls' `after_seq` are the reader's recorded calls (Finding 27)"),
    "12927": ("reshaped", "`IW::test_watch_follows`, `RW::test_poll_reads_a_database_created_later`", "row `database-created-later`"),
    "12954": ("reshaped", "`IW::test_watch_follows`, `RW::test_poll`", "row `project-appears-later`; rows `project-not-yet-recorded`, `project-found`, `project-id-kept`"),
    "12989": ("reshaped", "`IW::test_watch_follows`, `CW::test_watch_streams`, `RW::test_an_undecodable_row_raises`",
              "rows `mid-stream-error`, `validation-mid-poll`, `busy-mid-stream`; row `broken`; rows `read`, `poll`"),
    "13018": ("reshaped", "`IW::test_watch_follows`, `CW::test_watch_streams`", "row `ctrl-c-in-a-wait`; row `ctrl-c`"),
    "13036": ("reshaped", "`CW::test_watch_streams`", "row `closed-pipe-after-hello` (Finding 22)"),
    "13056": ("reshaped", "`TL::test_silence_stdout`", "row `a-pipe` (landed with card `d47a4cd8`; no new test)"),
    "13071": ("reshaped", "`IW::test_watch_follows`, `RW::test_start_reads_head_and_store_id`, `LW::test_start_cursor`",
              "row `empty-machine`; row `no-database`; row `no-since-seq`"),
    "13088": ("reshaped", "`IW::test_watch_follows`, `LW::test_start_cursor`", "row `from-now-starts-at-head` (`start` asked once, no backlog poll); row `from-now`"),
    "13130": ("reshaped", "`RW::test_a_newer_schema_is_refused_and_left_alone`, `IW::test_watch`, `XW::test_watch`",
              "rows `check-run`, `read`, `start`, `poll`; rows `store-schema`, `store-schema-on-start`, `store-schema-on-start-all`; rows `newer-runs-db`, `newer-runs-db-follow`"),
    "13158": ("reshaped", "`IW::test_watch`", "row `no-hello-fields`"),
    "13167": ("reshaped", "`TL::test_silence_stdout`", "row `no-descriptor` (landed with card `d47a4cd8`; no new test)"),
    "13235": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `CW::test_watch_renders_the_controllers_answer`",
              "rows `from-now-since-0`, `from-now-since-2`, `from-now-since-and-no-follow`; rows `from-now-with-since`, `from-now-with-since-follow`; row `refused-pretty`"),
    "13262": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `XW::test_watch`",
              "rows `from-now-without-follow`, `-all`, `-project`; row `from-now-without-follow`; row `from-now-without-follow`"),
    "13274": ("reshaped", "`LW::test_check_watch_request_accepts`, `IW::test_watch`",
              "row `since-zero-without-from-now`; rows `unknown-run-follow-from-now`, `exactly-one-run-and-all`, `project-with-run`, `since-zero`"),
    "13312": ("reshaped", "`IW::test_watch_follows`", "row `from-now-skips-backlog`"),
    "13361": ("reshaped", "`IW::test_watch_follows`", "row `all-from-now-runs-created-later`"),
    "13399": ("reshaped", "`IW::test_watch_follows`, `LW::test_start_cursor`", "row `from-now-empty-machine`; row `empty-machine-from-now`"),
    "13435": ("reshaped", "`RW::test_read`, `IW::test_watch`",
              "rows `after-seq`, `after-seq-at-head`, `after-seq-above-head`; rows `since-seq`, `since-seq-zero`, `unknown-run-follow`"),
    "13481": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`",
              "rows `from-now-since-seq-0`, `from-now-since-seq-2`; rows `from-now-with-since-seq`, `from-now-with-since-seq-follow`"),
    "13507": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`, `IW::test_watch`, `CW::test_a_usage_error_never_reaches_the_controller`, `XW::test_watch_usage_errors`",
              "row `since-seq-negative`; rows `since-seq-negative`, `since-seq-negative-follow`; row `since-seq-not-an-integer`; row `since-seq-not-an-integer`"),
    "13523": ("reshaped", "`LW::test_check_watch_request_refuses_in_am_s_order`",
              "rows `since-before-since-seq`, `since-seq-before-from-now`, `from-now-since-before-since-seq`, `from-now-since-seq-before-no-follow`, `form-first`"),
    "13555": ("reshaped", "`IW::test_watch_follows`", "rows `since-seq-resumes-run`, `since-seq-resumes-all`, `since-seq-resumes-project`"),
    "13606": ("reshaped", "`IW::test_watch_follows`, `LW::test_start_cursor`",
              "rows `since-seq-at-head-no-reset`, `since-seq-above-head-resets`; rows `since-seq-at-head`, `since-seq-above-head`"),
    "13652": ("reshaped", "`IW::test_watch_follows`", "rows `reset-keeps-filters`, `reset-keeps-project`"),
    "13696": ("reshaped", "`IW::test_watch_follows`", "row `store-id-tells-replaced-database`"),
    "13729": ("reshaped", "`IW::test_watch_follows`, `IW::test_watch`", "row `since-and-since-seq-both-filter`; row `since-and-since-seq`"),
    "13769": ("reshaped", "`IW::test_watch_follows`", "row `since-seq-project-created-later`"),
}

seen_logs, seen_watch = 0, set()
for index, line in enumerate(lines):
    if not line.startswith("| `test_") or "card 03.2.5.6" not in line:
        continue
    name = line.split("|")[1].strip()
    if name.startswith("`test_logs_") and line.endswith(LOGS_TAIL):
        lines[index] = line[: -len(LOGS_TAIL)].replace(" | left | ", " | reshaped | ", 1) + LOGS_NEW_TAIL
        seen_logs += 1
        continue
    key = name.rstrip("`").rsplit(":", 1)[1]
    verdict, tests, note = WATCH[key]
    lines[index] = f"| {name} | {verdict} | {tests} | {note} |"
    seen_watch.add(key)

assert seen_logs == 9, seen_logs
assert seen_watch == set(WATCH), sorted(set(WATCH) - seen_watch)
path.write_text("\n".join(lines), encoding="utf-8")
EOF
```

Expected: no output, no `AssertionError`.

- [ ] **Step 3: Add the findings, the names and the abbreviations to `test_cli.md`**

1. After Finding 24 (the paragraph ending `` `LL::test_step_end_status_refuses_an_attempt_no_longer_on_disk`). None, by design. ``), insert:

```markdown
25. `watch`'s "exactly one" text names `unlit watch`, and its stderr prefix is `unlit watch:`, where `am` named `am`
    (design §5) (`LW::test_check_watch_request_refuses_in_am_s_order` row `nothing`, `CW::test_watch_streams` row
    `broken`). None, by design.
26. The hello keeps the key `am`. Its value is `unlit`'s installed version, handed to `WatchService` by `bootstrap/`
    (`LW::test_watch_hello_is_schema_2`, `IW::test_watch_follows` rows `hello-*`). The key is part of the frozen stream
    shape (`tests/scenario/feed_contract.py:41`), and design §5 renames only text. Flagged for the maintainer:
    milestone 5's replay compares this value with `am`'s `0.2.0`, which the recordings hold unmasked.
27. The polls are counted through `Polls` (`FakePolls`/`SleepingPolls`), and the reads `am` spied on
    (`store_events.read` `after_seq`, `store_events.head` count) are `FakeWatchReader`'s recorded calls
    (`IW::test_watch_follows`). None, by design.
28. No acceptance test shows a recorded event or a stream through the real wiring, because no command writes `runs.db`
    until milestone 5, and an unbounded `--follow` never ends under `CliRunner`. `XW::test_watch` proves the wiring on
    the empty, refusal and start-failure paths; `RW`, `IW` and `CW` prove the rest. Story S6's outside proof closes it,
    as it closes Findings 7, 14, 18 and 23.
29. `--project` is located by `RepoFolders.locate` in `WatchService` once, before the stream, where `am` expanded `~`
    once and let `lookup` resolve on every poll. The working folder does not change during a stream, so it is the same
    folder (`IW::test_watch` rows `project-located`, `project-not-a-folder-still-read`). None, by design.
```

2. After the last row of `## Where each name went` (`` | `logs` (the command) | `unlit/cli/commands/logs.py` | ``), insert:

```markdown
| `_check_watch_form`, `watch_for`'s value and `--from-now` checks | `check_watch_request` in `application/logic/watch.py` |
| `_watch_hello` | `watch_hello` in `application/logic/watch.py` |
| `_stream_watch`'s start choice | `start_cursor` in `application/logic/watch.py` |
| `_poll_watch`'s filter and `_event_line` | `watch_lines` in `application/logic/watch.py` |
| `_WatchCursor`, `_follow_watch`, `_stream_watch` | `WatchService.follow` and its stream |
| `watch_for` | `WatchService.show` |
| `_watch_start`, `_poll_watch`'s read, `_refuse_unknown_run` (for `watch`) | `DbWatchReader` (`start`, `poll`, `read`, `check_run`), behind `WatchReader` |
| `HANDLED` (for `watch`) | `RunstoreController.watch`'s refused errors, before the stream and as its `WatchBroken` |
| `watch` (the command) | `unlit/cli/commands/watch.py` |
| `_stream_watch`'s stderr line | `stream_fail("watch", …)` |
```

3. After the line ending `` `XL` is `tests/acceptance/test_logs.py`. `` in `## Tests`, insert:

```markdown
For `watch`: `LW` is `tests/modules/runstore/application/logic/test_watch.py`; `RW` is
`tests/modules/runstore/adapters/test_db_watch_reader.py`; `IW` is `tests/modules/runstore/application/test_watch.py`;
`CW` is `tests/cli/commands/test_watch.py`; `XW` is `tests/acceptance/test_watch.py`.
```

- [ ] **Step 4: Update `test_cli_read_only.md`**

1. In the `Source:` line, change `` Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`. `` to `` Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`. ``.
2. After Finding 5, add:

```markdown
6. No acceptance test shows a watch stream through the real wiring; see
   [test_cli.md, Finding 28](test_cli.md#findings).
```

3. Replace the two rows:

```markdown
| `test_watch_of_an_unknown_run_refuses_and_creates_nothing:186` | reshaped | `XW::test_watch`, `RW::test_with_no_database_nothing_is_created` | rows `unknown-run`, `unknown-run-follow`; rows `check-run`, `read-run` |
| `test_watch_all_creates_nothing:193` | reshaped | `XW::test_watch`, `RW::test_with_no_database_nothing_is_created` | rows `all-empty`, `all-projects-empty`; rows `read-all`, `poll-all`, `start` |
```

- [ ] **Step 5: Update `README.md`**

1. In the milestone 2 table, replace the two rows with:

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 648 | 231 | 417 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 32 | 26 | 6 | 0 |
```

2. After item 145 (`145. As item 143. [test_cli_read_only.md, Finding 5](test_cli_read_only.md#findings)`), insert:

```markdown

**test_cli.md (card `81e48b56`)**

146. `watch`'s "exactly one" text names `unlit watch`; its stderr prefix is `unlit watch:`. None, by design.
    [test_cli.md, Finding 25](test_cli.md#findings)
147. The hello keeps the key `am`, its value `unlit`'s installed version. Flagged for the maintainer.
    [test_cli.md, Finding 26](test_cli.md#findings)
148. The polls are counted through `Polls`; the reads `am` spied on are `FakeWatchReader`'s recorded calls. None, by
    design. [test_cli.md, Finding 27](test_cli.md#findings)
149. No acceptance test shows a recorded event or a stream through the real wiring. Story S6.
    [test_cli.md, Finding 28](test_cli.md#findings)
150. `--project` is located once, before the stream. None, by design.
    [test_cli.md, Finding 29](test_cli.md#findings)

**test_cli_read_only.md (card `81e48b56`)**

151. As item 149. [test_cli_read_only.md, Finding 6](test_cli_read_only.md#findings)
```

- [ ] **Step 6: Verify the maps**

Run:

```bash
grep -rn 'card 03.2.5.6' docs/project/engine-test-map/ ; echo "exit $?"
uv run python - <<'EOF'
from collections import Counter
from pathlib import Path
for name in ("test_cli.md", "test_cli_read_only.md"):
    rows = [line for line in Path("docs/project/engine-test-map", name).read_text(encoding="utf-8").splitlines() if line.startswith("| `test_")]
    counts = Counter(line.split("|")[2].strip() for line in rows)
    print(name, len(rows), counts["reshaped"] + counts["moved"], counts["left"])
EOF
```

Expected: `grep` prints nothing and `exit 1`; then `test_cli.md 648 231 417` and `test_cli_read_only.md 32 26 6`, matching the README rows. If the counts differ, the README row must take the counted values.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_cli_read_only.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: watch rows of test_cli.md and test_cli_read_only.md mapped; findings 25-29 (81e48b56)"
```

---

## Self-review against the spec

**Coverage.** B1 → Task 1 (`WatchStart`, `WatchPoll`). B2 → Task 1, each rule with its `LW` test (1-5). B3 → Task 2 (`check_run`, `read`; `RW` 7, 8, 10-15) and Task 3 (`start`, `poll`; `RW` 6, 9 and the added rows of 10-15). B4 → Task 2 (`show`) and Task 3 (`follow`, the stream, one cursor, `Polls`). B5 → Task 2 (refusal and `WatchShown`) and Task 3 (`WatchFollowing`, `_until_refused` taking the broken item's type, `logs` unchanged). B6 → Task 4 (`CW` 20-22). B7 → Task 2 (reader and service), Task 3 (version read once, own `SleepingPolls`, `runs_dir`), Task 4 (`_cli`). B8 → `IW`, `CW` and `XW` rows (`XW` 23-25). The test maps, Findings 25-29, `test_cli_read_only.md` Finding 6 and `README.md` → Task 5. Every `IW` 16/17 row the spec names is in a table: 16's shown rows, the form/value/`from-now` refusals one-shot and `-follow`, `unknown-run`, `unknown-run-follow`, `store-schema-on-start`, `store-busy`, `validation`; 17's twenty-one named rows, with `hello` split by selector and `since-seq-resumes` by its three selectors.

**Placeholders.** None: every step shows its code, its exact edit, or the script that makes it.

**Types.** `WatchService(reader, folders)` in Task 2 becomes `(reader, folders, polls, version, runs_dir)` in Task 3, and `helpers.py` and `bootstrap/app.py` change in the same task. `RunstoreController(..., watch=)` changes in both builders in Task 2. `WatchResult` widens in Task 3 before the controller returns `WatchFollowing`. `WatchReader` grows `start`/`poll` in Task 3 in the same commit as `DbWatchReader` and the service's first use of them. `FakeWatchReader` has all four methods from Task 2 (its `start`/`poll` are first used in Task 3). The reader's call tuples (`("start",)`, `("check_run", id)`, `("read", id, project, after)`, `("poll", after, id, project, project_id)`) are the same in the fake, `_read` and `_stream`.

**Review Focus.** Each of the five lines names the rows that pin it, in the task that owns the code: the cursor (Task 3 `IW` rows plus Task 1 `LW::test_start_cursor`, and `validation-mid-poll`, added because the spec says a failing row raises "after the lines before it", which a per-poll `watch_lines` call would break); refusal order (Tasks 1-4); `--project` (Tasks 2-3, `project-missing` added); nothing written (Tasks 2-4); after the hello (Tasks 3-4, `busy-mid-stream` added).

**Deviations.** Listed once, above the File Structure: `show` takes `from_now`; `FakeWatchReader` takes `projects`; `waits` counts the final `False`; the fake world's `gseq`s; three `RW` cases are their own functions; `DbSnapshotReader` is shared with `DbEventsReader`.

**Dry run.** Tasks 1-4's code, and Task 5's script, were applied in order to a throwaway checkout of this branch: after each of Tasks 2, 3 and 4, `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` were green (6263, 6331, 6363 tests), and Task 5's script gave `648 231 417`. That run found the two `no-duplicates` refusals that `DbSnapshotReader` answers.
<!-- task-pipeline: validated -->
