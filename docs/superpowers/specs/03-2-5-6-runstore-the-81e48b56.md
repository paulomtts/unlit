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
