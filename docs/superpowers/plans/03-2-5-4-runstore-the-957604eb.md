# 03.2.5.4 runstore: the `events` command — spec

Card `957604eb`, milestone 2 (`runstore`) of phase 03, story S5 (`705a2483`). Built on card 03.2.5.3 (`301fb10c`, the
`runs` command: `CliError`, `RunsService`, `DbRunsReader`, `RunstoreController.runs`, the wiring), on card 03.2.5.2
(`67137ec6`, `status`: `RunstoreController`, `RepoFolders`, `engine_show`/`engine_fail`), and on the readers of story S3
(`DbEvents`, `RunQueries`, `DbProjects`, `RunsDatabase`), all done. Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source: `am` at `74cc2a0`,
the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`; `cli.py` is
`src/agent_manager/cli.py`; `test_cli.py` is `tests/test_cli.py`; `read_only.py` is `tests/test_cli_read_only.py`).
Never edited, imported or installed.

Card 03.2.5.2 created both maps (`docs/project/engine-test-map/test_cli.md`, `test_cli_read_only.md`) with a row for
every test; this card replaces the rows whose note names `card 03.2.5.4`.

## Intent

`unlit events [RUN] [--escalations] [--project PATH] [--after-seq N] [--limit N] [--tail N] [--before-seq N] [--pretty]`
comes over from `am events` (`cli.py:2854-2930`), doing what it does, printing what it prints, exiting as it exits.
With it come:

1. **`_event_line`** (`cli.py:2673-2677`): one line is the row's journal line dumped in JSON mode plus `gseq`.
2. **`_check_event_values`** (`cli.py:2680-2695`) and **`_check_events_form`** (`cli.py:2836-2851`), and the
   combination checks at the head of `events_for` (`cli.py:2750-2759`): every `CliError` of the command, in `am`'s order,
   before anything is opened.
3. **`events_for`** (`cli.py:2708-2779`) with **`_refuse_unknown_run`** (`cli.py:2698-2705`): one run's events in one
   window (forward page, `--tail`, or backward page), and the machine-wide `head`, in one snapshot.
4. **`escalations_for`** (`cli.py:2782-2833`): every run's escalation events (or one `--project`'s), paged forward, and
   the machine-wide `head`, in one snapshot.

It is the third use case of `runstore`: it adds a method to the existing controller, a service, a port, an adapter, a
logic file, a value and a command, and wires them where `runs` is wired.

## Inherited constraints

| Constraint | Source |
|---|---|
| `events` is one of the eleven commands, at the top level, same name, argument and options as in `am` | design §5 l. 97-98; card |
| `runstore` takes the read sides of `cli` (`events` among them); its database is `runs.db`, beside `unlit.db` | design §6 l. 144; card |
| Pure code to `domain/` or `application/logic/`; outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| The engine speaks as `unlit`: `am`'s own name in text a person sees becomes `unlit` (`agent-manager runs --all-projects` → `unlit runs --all-projects` in the unknown-run text); no other word changes | design §5 l. 112-116; card |
| The event line, its ten kinds with `gseq` ordering, and the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` with exit codes 0, 1, 3 are frozen | design §3, §5; card |
| A port lands in the card whose own application code first uses it: `EventsReader` is used by `EventsService` in this card | card |
| `pydantic` only where the profile allows it (`domain/`); `pygents`, `grafo` unused | design §6 l. 152-154; card; `xarch where` |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test loosened | card |
| Tests reshaped into this repository's tiers; no private names; nothing skipped or xfailed; no wall-clock assertion | design §7 l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen; the outside proof (a recording loaded, `events` compared) is story S6's | design §7 l. 172, 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end | card |

## Placement (each checked with `uv run xarch where`; run it again before creating a file)

| What | Goes to | Its test (tier) |
|---|---|---|
| `ShowEvents`, `EventsShown`, `EventsRefused`, `EventsResult` | `unlit/modules/runstore/contract/commands.py`, `results.py`, exported from `contract/__init__.py` | through `I` |
| `RunstoreController.events` | `unlit/modules/runstore/application/controller.py` (modified) | `I` (integration) |
| `EventsService.events` | `unlit/modules/runstore/application/services/events_service.py` | `I` |
| `check_events_request`, `event_line`, `events_payload` | `unlit/modules/runstore/application/logic/events.py` | `L` (unit) |
| `EventsReader` port | `unlit/modules/runstore/application/ports/events_reader.py` | through `I` |
| `EventsRead` (value) | `unlit/modules/runstore/domain/events_read.py` | through `L`, `R` |
| `DbEventsReader` | `unlit/modules/runstore/adapters/db_events_reader.py` | `R` = `tests/modules/runstore/adapters/test_db_events_reader.py` (unit) |
| `connection=` on `DbEvents.read`, `read_last`, `read_escalations` | `unlit/modules/runstore/adapters/db_events.py` (modified) | `E` = `tests/modules/runstore/adapters/test_db_events.py` (unit) |
| `connection=` on `RunQueries.run_known` | `unlit/modules/runstore/adapters/run_queries.py` (modified) | `Q` = `tests/modules/runstore/adapters/test_run_queries.py` (unit) |
| the `events` command and `register(cli)` | `unlit/cli/commands/events.py` | `C` = `tests/cli/commands/test_events.py` (rendering) |
| `_runstore(...)` builds `DbEventsReader` + `EventsService`; `_cli()` registers `events` | `unlit/bootstrap/app.py` (modified) | `X` = `tests/acceptance/test_events.py` |
| fake | `tests/fakes/fake_events_reader.py` (new) | — |
| test helpers | `tests/modules/runstore/application/helpers.py`: `controller(...)` gains `events_reader=` and builds `EventsService`; `tests/cli/conftest.py`: `events_commands.register(cli)` | — |

`xarch where` gives `application/logic/` for the checks ("a pure function over this module's domain objects, not one
entity's invariant"): they raise `CliError` (a `domain/` error) and touch no port. If `xarch check` refuses them there,
the planner moves them to `domain/` by the `fix:` line, not elsewhere.

Why the window is chosen in the adapter: `am` picks `read_last` or `read` inside the snapshot after the run check
(`cli.py:2763-2774`), and the run check must share the snapshot's connection (`test_cli.py:6147`). The adapter takes the
already checked flags and branches on them; the checks themselves are the logic's.

## Behaviour

### B1. `connection=` on the readers

`DbEvents.read`, `DbEvents.read_last`, `DbEvents.read_escalations` and `RunQueries.run_known` gain the keyword-only
`connection: sqlite3.Connection | None = None`, shaped as `head`'s and `run_cursor`'s (through the existing `_reading`
helper of each class). With it given the query runs on it: the client's connection is not opened, and the given one is
neither committed, rolled back nor closed. Without it, each behaves exactly as today and every existing test passes
unchanged. Their SQL, ordering, `limit` check (`ValueError` below 1) and results do not change. The class docstring of
`DbEvents` that names the methods taking `connection` names the new ones too.

### B2. The checks (`application/logic/events.py`)

`check_events_request(run_id: str | None, escalations: bool, project: Path | None, after_seq: int | None, limit: int |
None, tail: int | None, before_seq: int | None) -> None` raises the first failing `CliError` in exactly this order
(`cli.py:2914-2922`, `:2750-2759`), else returns. `None` means "not given"; a given value counts whatever it is (an
explicit `--after-seq 0` is given).

| # | When | Message |
|---|---|---|
| 1 | `limit is not None and limit < 1` | `--limit must be at least 1, got {limit}` |
| 2 | `after_seq is not None and after_seq < 0` | `--after-seq must be 0 or more, got {after_seq}` |
| 3 | `tail is not None and tail < 1` | `--tail must be at least 1, got {tail}` |
| 4 | `before_seq is not None and before_seq < 1` | `--before-seq must be at least 1, got {before_seq}` |
| 5 | `escalations and run_id is not None` | `--escalations cannot be combined with RUN` |
| 6 | `project is not None and not escalations` | `--project requires --escalations` |
| 7 | `not escalations and run_id is None` | `RUN is required unless --escalations is given` |
| 8 | `escalations and tail is not None` | `--escalations cannot be combined with --tail` |
| 9 | `escalations and before_seq is not None` | `--escalations cannot be combined with --before-seq` |
| 10 | `tail is not None and after_seq is not None` | `--tail cannot be combined with --after-seq` |
| 11 | `tail is not None and before_seq is not None` | `--tail cannot be combined with --before-seq` |
| 12 | `tail is not None and limit is not None` | `--tail cannot be combined with --limit` |
| 13 | `before_seq is not None and after_seq is not None` | `--before-seq cannot be combined with --after-seq` |

Accepted, among others: `before_seq` with `limit` (the backward page); `after_seq` 0 alone; `--escalations` with
`--project`, `--after-seq`, `--limit`. The empty string is a given `run_id` (`""` is not `None`).

### B3. The value and the lines (`domain/events_read.py`, `application/logic/events.py`)

```python
@dataclass(frozen=True)
class EventsRead:
    head: int
    rows: tuple[EventRow, ...]
```

`event_line(row: EventRow) -> dict[str, object]` = `{**row.journal_line().model_dump(mode="json"), "gseq": row.seq}`:
the journal line's keys (`seq` is the row's `run_seq`, `event` its `kind`; `ts`, `run_id`, `story`, `card`, `phase`,
`attempt`, `payload` as stored) plus `gseq`, the row's global `seq` (`cli.py:2673-2677`, `test_cli.py:5965`). A row
`journal_line` refuses raises pydantic's `ValidationError` unchanged.

`events_payload(read: EventsRead) -> dict[str, object]` = `{"events": [event_line(row) for row in read.rows], "head":
read.head}`, rows in the read's order, exactly these two keys.

### B4. `EventsReader` (`DbEventsReader`)

```python
class EventsReader(Protocol):
    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead: ...

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead: ...
```

The flags reach the reader already checked (B2). `DbEventsReader(database: RunsDatabase, queries: RunQueries, events:
DbEvents, projects: DbProjects)`. Each method opens one connection with `database.open_db_for_reading()` and, inside one
`read_snapshot` on it:

`read_run` (`cli.py:2760-2777`):

1. `head = events.head(connection=c)` — the first statement.
2. `queries.run_known(run_id, connection=c)` false → `UnknownRunError(run_id, None)` (text: ``run {run_id!r} is not in
   the projection (`unlit runs --all-projects` lists the ones that are)``). A run is known by any `events` row or a
   `runs` row; a `runs` row with no events is an empty page, events with no `runs` row are listed.
3. `tail` given → `events.read_last(limit=tail, run_id=run_id, connection=c)`; else `before_seq` given →
   `events.read_last(before_seq=before_seq, limit=limit, run_id=run_id, connection=c)`; else
   `events.read(after_seq=after_seq or 0, limit=limit, run_id=run_id, connection=c)`.
4. Returns `EventsRead(head, tuple(rows))`.

`read_escalations` (`cli.py:2820-2831`):

1. `head = events.head(connection=c)` — the first statement.
2. `project` `None` → every project. Else `project_id = projects.lookup(project, connection=c)`; `None` (no `projects`
   row: a deleted repository, a folder that never ran, a file) → returns `EventsRead(head, ())` at once.
3. `rows = events.read_escalations(after_seq=after_seq or 0, limit=limit, project_id=project_id, connection=c)`.
4. Returns `EventsRead(head, tuple(rows))`. `head` stays machine-wide with a `project`.

Both: no line's `gseq` exceeds `head` (an event committed after step 1 is unseen by every later statement); the
connection is closed on every path (a return, a raise from any step, a raise from `open_db_for_reading` itself). Other
errors propagate unchanged: `StoreSchemaError`, `StoreBusyError`, a row's `JSONDecodeError`, `sqlite3` errors. Nothing
is written: no row, no `meta` row, no file, no folder. With no `runs.db` the in-memory database answers (`head` 0, no
run known, no escalation) and nothing is created on disk.

What a window holds (from `DbEvents`, unchanged, `cli.py:2716-2727`): ascending by `gseq`, only the run's rows, every
kind. Forward: `gseq > after_seq` (0 when not given), the first `limit`. `tail`: the run's last `tail` (all when fewer).
`before_seq`: `gseq < before_seq`, the nearest `limit` (all with no `limit`); another run's `gseq` is a boundary like any
other; `before_seq` 1, or at or below the run's first event, is `[]`; above `head` reads up to `head`. A window past the
run's last event or past `head` is `[]`, not a refusal. Escalations: `run_upsert` rows whose payload `status` is exactly
`"escalated"`, of every run (or one project), ascending, from `after_seq`, the first `limit`.

### B5. The service and the controller

`EventsService(reader: EventsReader, folders: RepoFolders)` (a plain class; it needs no clock and no processes, so it
is not a `RepoReadService`); `events(run_id: str | None, escalations: bool, project: Path | None, after_seq: int | None,
limit: int | None, tail: int | None, before_seq: int | None) -> dict[str, object]`:

1. `check_events_request(...)` (B2); a `CliError` leaves before any port is called.
2. `escalations`: `resolved = None if project is None else folders.locate(project)[0]` (`~` expanded, made absolute,
   symlinks and `..` collapsed: `am`'s `expanduser` then `lookup`'s non-strict `resolve`, `cli.py:2824`). Whether a folder
   is there is ignored: a missing path or a file is never refused, it just has no `projects` row. Returns
   `events_payload(reader.read_escalations(resolved, after_seq, limit))`.
3. Otherwise returns `events_payload(reader.read_run(run_id, after_seq, limit, tail, before_seq))`; `folders` is never
   asked. No repository is resolved and the working folder plays no part (run ids are machine-unique).

`RunstoreController(status: StatusService, runs: RunsService, events: EventsService)`; `events(cmd: ShowEvents) ->
EventsResult`: the payload as `EventsShown(data)`; the controller's existing refused errors (`CliError`,
`UnknownRunError`, `RepoDirError`, `StoreSchemaError`, `StoreBusyError`, `CorruptJournalError`, `ValueError`, so a
`ValidationError` and a `JSONDecodeError` too) as `EventsRefused(kind=type(error).__name__, message=str(error))`.
Anything else propagates. `status` and `runs` are unchanged.

Contract: `ShowEvents(run_id: str | None, escalations: bool, project: Path | None, after_seq: int | None, limit: int |
None, tail: int | None, before_seq: int | None)`; `EventsShown(data: dict[str, object])`; `EventsRefused(kind: str,
message: str)`; `EventsResult = EventsShown | EventsRefused`.

### B6. The command

`unlit/cli/commands/events.py`: the command `events`, registered at the top level by `register(cli)` (called in
`bootstrap/app.py`'s `_cli()` after `runs`, and in `tests/cli/conftest.py`), with `am`'s argument, options, help
strings and docstring verbatim (`cli.py:2855-2912`; none names `am`):

- `RUN` (`run_id`): `typer.Argument(None, metavar="RUN", help="The run whose events are read.")`, `str | None`.
- `--escalations`: `bool`, default `False`, help `List every run's escalation events (a run_upsert whose status is
  escalated) instead of one run's. Not with RUN, --tail or --before-seq.`
- `--project`: `Path | None`, help `With --escalations, list only this repository's escalations. A path that never ran
  is an empty page.`
- `--after-seq`: `int | None`, help `List events with a gseq above this (0 or more). To page forward, pass the last gseq
  of the previous page.`
- `--limit`: `int | None`, help `List at most this many events (at least 1).`
- `--tail`: `int | None`, help `List the run's last N events (at least 1). Not with --after-seq, --before-seq or
  --limit.`
- `--before-seq`: `int | None`, help `List events with a gseq below this (at least 1), the nearest --limit of them. To
  page backwards, pass the first gseq of the previous page. Not with --after-seq or --tail.`
- `--pretty`: help `Indent the JSON envelope.`
- docstring (the `--help` text), as `am`'s: `List one run's events, or every run's escalations, in gseq order, with the
  machine-wide head.` then the paragraph `The run is found by id alone, whichever repository recorded it. Pass the last
  gseq as --after-seq to read the next page, or the first gseq as --before-seq (with --limit) to read the previous one;
  --tail N reads the last N. --escalations, given instead of RUN, lists the escalation events of every run (or of one
  --project), paged forward the same way with --after-seq and --limit.`

Body: `match runstore_controller(ctx).events(ShowEvents(run_id, escalations, project, after_seq, limit, tail,
before_seq))`; `EventsShown(data)` → `engine_show(data, pretty=pretty)`; `EventsRefused(kind, message)` →
`engine_fail(kind, message, pretty=pretty)` (exit 3). The path is passed as typed. A non-integer value and an unknown
option (`--repo-dir` among them: `events` has none) are typer's own usage error (exit 2), as in `am`.

### B7. The wiring

`bootstrap/app.py` `_runstore`: also builds `DbEventsReader(database=database, queries=queries, events=events,
projects=projects)` from the instances already there and `EventsService(reader=..., folders=folders)`, and returns
`RunstoreController(status=..., runs=..., events=...)`. Building the app opens no file; `events` never calls
`run_store.connect()`.

### B8. What the command shows, end to end

| Given | `unlit events ...` | Output | Exit |
|---|---|---|---|
| a run's events among another run's | `RUN` | `ok: true`, `events` (only the run's, every kind, ascending `gseq`), `head` (machine-wide) | 0 |
| | `RUN --after-seq G [--limit N]` | lines with `gseq > G`, the first `N`; paging by last `gseq` neither skips nor repeats | 0 |
| | `RUN --tail N` | the run's last `N`, ascending | 0 |
| | `RUN --before-seq G [--limit N]` | lines with `gseq < G`, the nearest `N`; `--tail` then `--before-seq` pages back without gap or repeat | 0 |
| | a window holding nothing (past the end, past `head`, `--before-seq 1`) | `events: []` | 0 |
| a run with a `runs` row and no events | `RUN` (any window) | `events: []` | 0 |
| a run known only by events | `RUN` | its lines | 0 |
| no such run, or no `runs.db` | `RUN` (any window) | `UnknownRunError`, the machine-wide text; nothing created | 3 |
| escalations of several runs and projects | `--escalations [--after-seq G] [--limit N]` | every run's escalation lines, ascending, paged forward | 0 |
| | `--escalations --project P` | only `P`'s (any spelling of the folder: `..`, a symlink, `~`); `head` machine-wide | 0 |
| | `--escalations --project P`, `P` never ran, missing, or a file; or no `runs.db` | `{"events": [], "head": H}` (`H` 0 with no `runs.db`); nothing created | 0 |
| | any B2 refusal | `CliError` with B2's text; nothing opened | 3 |
| | `--repo-dir X`, `--limit x` | typer's usage error | 2 |
| `runs.db` of a newer schema | any non-refused form | `StoreSchemaError` naming `runs.db`; file unchanged | 3 |
| any of the above | `--pretty` | the same envelope, indented by 2, keys sorted | same |

In every row nothing is written. The working folder never changes the answer.

## Tests

`L` = `tests/modules/runstore/application/logic/test_events.py`; `R` =
`tests/modules/runstore/adapters/test_db_events_reader.py`; `I` = `tests/modules/runstore/application/test_events.py`
(with `helpers.py`); `C` = `tests/cli/commands/test_events.py`; `X` = `tests/acceptance/test_events.py`; `E` =
`tests/modules/runstore/adapters/test_db_events.py`; `Q` = `tests/modules/runstore/adapters/test_run_queries.py`.
Rules for all: no private name, no monkeypatching of a product module (`am`'s monkeypatched spies, `_write_once_after`
and `_refuse_to_open_the_db`, become collaborator subclasses handed to `DbEventsReader`, as `test_db_runs_reader.py`
does, or a fake reader that records it was never called); no wall-clock assertion; nothing skipped; rows of one shape
are one parametrized test with `pytest.param(..., id=...)`.

### Tiers, and why

| File | Tier | Why |
|---|---|---|
| `L` | unit | pure functions; `EventRow` values built by hand; no I/O |
| `E`, `Q`, `R` | unit | `xarch where` gives `adapters/` tests this tier; they touch only real SQLite under `tmp_path` |
| `I` | integration | one use case through the real controller, its port faked; one `given`/`when`/`then` table, a row per path with an `id` |
| `C` | rendering | a fake controller injected; asserts the printed output and exit code only |
| `X` | acceptance | the app built by `bootstrap/`, one command, the parsed output and exit code; seeds only files in `tmp_path` |

### `E`, `Q` (B1)

1. `E::test_the_reads_run_through_a_given_connection`: rows `read`, `read_last`, `read_escalations`. Rows planted in file
   `b`; a `DbEvents` over a client of file `a`, given a connection to `b`, returns `b`'s rows; the connection is still
   open and not in a transaction; folder `a` does not exist.
2. `Q::test_run_known_reads_through_a_given_connection`: the same shape for `run_known` (a run known in `b` only is
   known; one in neither is not).

### `L`: the checks and the lines (B2, B3)

3. `test_check_events_request_refuses_in_am_s_order`: one table, a row per refusal with its exact text, ids from the
   source: `limit-zero`, `after-seq-negative` (`test_cli.py:6079`, `:6091`), `tail-zero`, `tail-negative`,
   `before-seq-zero`, `before-seq-negative` (`:6429`), the seven combination rows of `:6462` (`tail-after-seq`,
   `tail-after-seq-zero`, `tail-before-seq`, `tail-limit`, `before-after`, `before-after-zero`, `all-four`), the four
   order rows of `:6484`, the fourteen form rows of `:6825` (ids from their flags), and the escalations value rows of
   `:6733` (`esc-limit-zero`, `esc-after-seq-negative`).
4. `test_check_events_request_accepts`: rows `run-alone`, `before-seq-with-limit` (`:6496`), `after-seq-zero-alone`,
   `tail-alone`, `escalations-alone`, `escalations-project-after-limit`, `empty-run-id`: returns `None`.
5. `test_an_event_line_is_the_journal_line_plus_gseq` (`:5965`): `seq` is `run_seq`, `event` is `kind`, `gseq` is `seq`,
   `payload` as stored, `ts` the stored text, the coordinates; exactly the journal line's keys plus `gseq`.
6. `test_the_payload_is_the_lines_in_order_and_head`: two keys; lines in the read's order; `head` as given; an empty read
   is `{"events": [], "head": h}`.

### `R`: one snapshot on one connection (B4)

Helpers as `test_db_runs_reader.py`'s (record runs with `DbRunStore.open`, insert events with `DbEvents.insert` in
interleaved order of two runs `A` and `B` and two projects, `_tables`, `_files`, collaborator subclasses that commit a
write once after a chosen read).

7. `test_a_runs_lines_in_gseq_order_with_head` (`:5934`, `:5984`): only `A`'s rows, ascending `seq`, every kind
   (ten kinds planted), `head` the last `seq` written (a `B` row).
8. `test_the_forward_window`, rows `pages-without-gap-or-repeat` (`:5993`: concatenated pages by last `seq` equal the
   whole), `after-seq-beyond-head` (`:6018`), `limit`.
9. `test_the_tail_window`, rows `last-n-ascending` (`:6234`), `larger-than-the-run`, `one-is-the-last` (`:6250`).
10. `test_the_backward_window`, rows `every-earlier-strictly` (`:6259`), `nearest-k` (`:6270`),
    `at-another-runs-gseq` (`:6282`), `before-seq-one-is-empty`, `above-head-is-everything` (`:6318`),
    `tail-then-before-pages-back` (`:6294`: concatenated pages equal the whole), `with-limit-alone` (`:6496`).
11. `test_a_known_run_without_events_is_an_empty_page`, rows `forward`, `tail`, `before-seq` (`:6030`, `:6345`).
12. `test_a_run_known_only_by_events_is_listed` (`:6051`).
13. `test_an_unknown_run_is_refused`, rows `forward`, `tail`, `before-seq` (`:6062`, `:6335`): the exact
    `UnknownRunError` text with `unlit`, the connection closed.
14. `test_nothing_committed_after_the_head_is_seen`, rows `forward` (`:6111`), `tail` (`:6366`): a `DbEvents` subclass
    whose `head` returns and then, once, commits an `A` event; that read omits it and its `head` equals the head before;
    the next read shows it with a larger `head`.
15. `test_the_run_check_is_inside_the_snapshot` (`:6147`): the `head` subclass commits `A`'s first event; that read
    refuses with `UnknownRunError`; the next lists the event.
16. `test_escalations_of_every_run_in_gseq_order` (`:6559`): only escalated `run_upsert`s, of both projects, ascending.
17. `test_escalations_page_forward` (`:6586`), rows `by-last-gseq`, `after-head-is-empty` (`:6673`),
    `none-escalated-is-empty` (`:6662`).
18. `test_escalations_of_one_project`, rows `narrows-head-machine-wide` (`:6611`), `dotdot-spelling`, `symlink-spelling`
    (`:6624`; the reader receives the spelling as given, `DbProjects.lookup` resolves it), `unrecorded-is-empty`
    (`:6645`, `read_only.py:608` second half: `{"events": [], "head": h}` with `h` the machine-wide head).
19. `test_no_escalation_committed_after_the_head_is_seen` (`:6688`): the `head` subclass commits an escalation.
20. `test_with_no_database_nothing_is_created`, rows `run` (`UnknownRunError`; `read_only.py:592`), `escalations`,
    `escalations-project` (`EventsRead(0, ())`; `read_only.py:608`): `_files(tmp_path)` unchanged.
21. `test_a_newer_schema_is_refused_and_left_alone`, rows `run`, `escalations`: `StoreSchemaError` naming the path;
    bytes unchanged.
22. `test_one_connection_and_every_read_inside_its_transaction`: a `RunsDatabase` subclass noting what
    `open_db_for_reading` returned, and collaborator subclasses noting `(connection, in_transaction)` at each call: the
    same connection, in a transaction, for `head`, `run_known` / `lookup` and the window read.
23. `test_the_connection_is_closed_on_every_path`: rows `listed`, `empty`, `unknown-run`, `unrecorded-project`,
    `a-reader-raises`.
24. `test_reading_writes_nothing`: after every window and both escalation forms, `_tables` and `_files` unchanged.
25. `test_a_run_with_no_journal_file_is_served_from_the_database` (`:12434` events half): a run recorded through
    `DbRunStore` (three node events) reads as its three rows; no journal file exists before or after.

### `I`: the use case (B2, B5)

26. `test_events`, one table. `given`: the fake reader's answer (`EventsRead`) or the error it raises, the fake folders;
    `when`: `ShowEvents(...)`; `then`: the `Result` and the reader's recorded calls. Rows (each `then` a full
    `EventsShown` payload or an `EventsRefused` with the exact text): `run-forward` (the flags reach `read_run` as given,
    `after_seq` `None` kept), `run-tail`, `run-before-seq-with-limit`, `escalations` (`read_escalations(None, ...)`),
    `escalations-project-resolved` (the fake folders map the typed path to a resolved one; the reader gets the resolved
    one), `escalations-project-not-a-folder` (folders answer "not a folder": still read, no `RepoDirError`),
    `run-asks-no-folder` (fake folders that raise if asked), `cli-error-before-reading` (one B2 row; the reader
    recorded no call), `unknown-run`, `store-schema`, `store-busy`, `validation`, `json-decode` (the fake raises;
    `kind` the class name).
27. `FakeEventsReader(read: EventsRead = EventsRead(0, ()), *, raises: Exception | None = None)`: returns `read` from
    either method (or raises `raises`), and records each call as `("run", run_id, after_seq, limit, tail, before_seq)` or
    `("escalations", project, after_seq, limit)` in `calls`.

### `C`: rendering (B6)

28. `C::test_events_renders_the_controllers_answer`, rows `shown`, `shown-pretty`, `refused`, `refused-pretty` (exit 3),
    `run-and-options-reach-the-controller` and `escalations-and-project-reach-the-controller`: the fake controller's
    answer echoes the `ShowEvents` it got, proving `RUN` (absent is `None`), `--escalations`, `--project` (unresolved),
    `--after-seq` (explicit 0 kept), `--limit`, `--tail`, `--before-seq` reach it as typed.

### `X`: through the wiring (B7, B8)

29. `test_events`, a table over an empty data folder (`settings.data_dir` compared before and after; neither `runs.db`
    nor `unlit.db` created unless the row plants one): `unknown-run-no-database` (`read_only.py:592`),
    `escalations-no-database`, `escalations-project-no-database` (`read_only.py:608`: `{"events": [], "head": 0}`),
    `escalations-missing-project` (`--project` a missing path: empty page), `cli-error-form` (`[]` → `RUN is required
    unless --escalations is given`), `cli-error-value` (`--limit 0`), `cli-error-combination` (`--tail 5 --limit 2`),
    `repo-dir-is-no-option` (exit 2; `:6181` third call), `ignores-the-working-folder` (`:6181`: the same output from two
    working folders, by `monkeypatch.chdir` in the test), `pretty` (`:6203`: indented, same JSON), `newer-runs-db`
    (`StoreSchemaError` naming `<data>/runs.db`, bytes unchanged). Every error output is `{"ok", "error"}` only.
30. `test_events_help_is_am_s` (`:6403`, `:6835`): `unlit events --help` shows the docstring's `--before-seq` and
    `--tail N` and each option's help text (`Not with RUN, --tail or --before-seq.`, `A path that never ran is an empty
    page.`, `Not with --after-seq, --before-seq or --limit.`, `Not with --after-seq or --tail.`) and the `RUN` metavar;
    `unlit --help` lists `events`; neither shows `am ` or `agent-manager`.

## The test maps

### `test_cli.md`

Replace the 43 rows noted `events: card 03.2.5.4` (`:5934` to `:6835`, map lines 271-313) with the tests above,
`reshaped` (the `am` test split or its spy replaced) or `moved`:

| `am` test | `unlit` |
|---|---|
| `:5934`, `:5984` | `RE` 7 |
| `:5965` | `LE` 5 |
| `:5993`, `:6018` | `RE` 8 |
| `:6030`, `:6345` | `RE` 11 |
| `:6051` | `RE` 12 |
| `:6062`, `:6335` | `RE` 13, `IE` 26 `unknown-run` |
| `:6079`, `:6091`, `:6429`, `:6462`, `:6484`, `:6733`, `:6825` | `LE` 3, `IE` 26 `cli-error-before-reading`, `XE` 29 `cli-error-*` |
| `:6111`, `:6366` | `RE` 14 |
| `:6147` | `RE` 15 |
| `:6181` | `XE` 29 `ignores-the-working-folder`, `repo-dir-is-no-option` |
| `:6203` | `XE` 29 `pretty`, `CE` 28 `shown-pretty` |
| `:6234`, `:6250` | `RE` 9 |
| `:6259`, `:6270`, `:6282`, `:6294`, `:6318` | `RE` 10 |
| `:6403`, `:6835` | `XE` 30 |
| `:6496` | `LE` 4, `RE` 10 `with-limit-alone` |
| `:6559` | `RE` 16 |
| `:6586`, `:6662`, `:6673` | `RE` 17 |
| `:6611`, `:6624`, `:6645` | `RE` 18, `IE` 26 `escalations-project-resolved` |
| `:6688` | `RE` 19 |
| `:6745`, `:6759`, `:6780` | `RE` 16-18 for the pages, `CE` 28 and `IE` 26 for the flags reaching the reader; `XE` 29 the wiring (empty) — `reshaped` |

The shared rows: `:12434` (map line 501) keeps `left`, the note becoming "`events` half: `RE` 25; `export`: not brought
over; `watch`: card 03.2.5.6". `:15597` (line 602) and `:15788` (line 609) never drive the `events` command (their
`events` is a fake detacher's list): drop `events: card 03.2.5.4` from both notes (`:15597` keeps its listing and
detached-run text; `:15788` becomes `run: milestone 5`). Before finishing, `grep -n 'card 03.2.5.4'
docs/project/engine-test-map/` must find nothing.

`## Where each name went` gains: `_event_line` → `event_line` (`application/logic/events.py`); `_check_event_values`,
`_check_events_form` and `events_for`'s combination checks → `check_events_request`; `events_for`, `escalations_for`,
`_refuse_unknown_run` → `EventsService.events` + `DbEventsReader.read_run` / `read_escalations` + `events_payload`;
`unknown_run` → `UnknownRunError(run_id, None)` (existing); `HANDLED` (for `events`) → `RunstoreController.events`'s
refused errors; `events` (the command) → `unlit/cli/commands/events.py`. The abbreviation list gains `LE`, `RE`, `IE`,
`CE`, `XE` for this card's `L`, `R`, `I`, `C`, `X`.

### `test_cli_read_only.md`

Replace the 2 rows noted `card 03.2.5.4` (lines 46-47): `:592` → `RE` 20 `run`, `XE` 29 `unknown-run-no-database`;
`:608` → `RE` 18 `unrecorded-is-empty`, `RE` 20 `escalations*`, `XE` 29 `escalations-*-no-database`; both `reshaped`
(the "beside another project's runs" half by `RE` 18).

### `test_events.md`, `test_queries.md`

Under `## Added`: `E::test_the_reads_run_through_a_given_connection` in `test_events.md`;
`Q::test_run_known_reads_through_a_given_connection` in `test_queries.md`.

### Findings to write (numbered 15-18 in `test_cli.md`, after its 14; `README.md` indexes them)

1. The unknown-run text names `unlit runs --all-projects` where `am` named `agent-manager runs --all-projects`
   (design §5) (`RE` 13). None, by design.
2. `--project`'s `~` is expanded and the path resolved by `RepoFolders.locate` in the service, where `am` expanded it in
   `escalations_for` and resolved it in `lookup`; `lookup` resolves again, which changes nothing. A missing path or a
   file is never refused (`IE` 26 `escalations-project-not-a-folder`). None, by design.
3. All checks run in the service before any port is called, in `am`'s order; `am` ran the value and form checks in the
   command and the combination checks in `events_for`, with no read between them, so the order seen is the same
   (`LE` 3). None, by design.
4. No acceptance test lists a recorded event through the real wiring (no command writes `runs.db` until milestone 5);
   `XE` 29 proves the wiring on the empty and refusal paths, `RE` and `IE` the listing. Story S6's outside proof closes
   it, as it closes Findings 7 and 14.

### `README.md`

Update the milestone 2 table's Mapped / Left / Added counts of `test_cli.md`, `test_cli_read_only.md`, `test_events.md`
and `test_queries.md`, and the findings index.

## Out of scope

- `logs`, `watch`, `backup` and their rows (cards 03.2.5.5-03.2.5.7); `watch`'s half of `:12434`; the write commands,
  `orchestrate` and the detached run (milestone 5); the outside proof against recordings (story S6).
- Any change to `DbEvents`' SQL, ordering, `limit` check or escalation definition; `EventRow`, `JournalLine`;
  `status`' and `runs`' behaviour; `engine_show`/`engine_fail`; `UnknownRunError`'s texts.
- `migrate`, `export`, `MigrationRequiredError`, `store/legacy.py`.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml`, the `am` checkout.

## Calls flagged for the maintainer

1. **The checks live in `application/logic/events.py`** as one function in `am`'s order, raising `CliError`; `runs`
   kept its two checks in its service. Both are pure; this one is long enough to want its own unit table.
2. **`EventsService` is not a `RepoReadService`**: it needs no clock and no processes, and takes `RepoFolders` only for
   `--project`.
3. **The window is chosen in `DbEventsReader`** from the already checked flags, because the run check and the read
   must share the snapshot.
4. **`EventsShown.data` is a `dict[str, object]`**, as `RunsShown.data` is.

## Hand-off to the planner

Run `uv run xarch where` on each path first. Each task ends with all three gates green.

1. B1: `connection=` on the three `DbEvents` reads and `run_known`; `E` 1, `Q` 2.
2. B2, B3: `EventsRead`, `check_events_request`, `event_line`, `events_payload`; `L` 3-6. (`EventsRead` has no reader
   until task 3; if the dead-code guard refuses it here, land it in task 3.)
3. B4, B5: `EventsReader`, `DbEventsReader`, `EventsService`, the controller method, the contract,
   `FakeEventsReader`, `helpers.py`; `R` 7-25, `I` 26-27. (The port, its adapter and the service land together: the
   dead-code guard refuses a port no application file names.)
4. B6, B7: the command, `conftest.py`, `bootstrap/`; `C` 28, `X` 29-30.
5. The maps and `README.md`.

If a guard refuses something (`dict[str, object]` in `contract/`, `CliError` raised from `logic/`, a `Path | None` in a
port), stop and say so; do not move code to escape it.

### Review focus candidates

1. Every B2 refusal comes in `am`'s order with its exact text, before any port is called; an explicit `--after-seq 0`
   counts as given (`LE` 3; `IE` 26 `cli-error-before-reading`).
2. Every read shares one snapshot whose first statement is `head`: no line's `gseq` exceeds `head`, and the run check
   sees what the page sees (`RE` 14, 15, 19, 22).
3. Only the run's rows, every kind, ascending; the three windows page without gap or repeat; empty windows are `[]`,
   not refusals (`RE` 7-11).
4. `--project` matches every spelling of a folder and a never-run, missing or file path is an empty page with the
   machine-wide `head`, never a refusal (`RE` 18; `IE` 26).
5. Nothing is written or created on any path, with or without `runs.db`, and the working folder never changes the answer
   (`RE` 20, 24; `XE` 29).

---

# 03.2.5.4 runstore: the `events` command Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am events` over as `unlit events`: one run's events in one window (forward, `--tail`, backward) or every run's escalations, with the machine-wide `head`, in `am`'s envelope, refusals and exit codes.

**Architecture:** The third use case of `runstore`, shaped as `runs` (card `301fb10c`): pure checks and the payload in `application/logic/events.py`, the `EventsRead` value in `domain/`, an `EventsReader` port implemented by `DbEventsReader` (one connection, one `read_snapshot`, `head` first), an `EventsService` that checks then reads, `RunstoreController.events` turning refusals into `EventsRefused`, and a typer command wired in `bootstrap/app.py`. The readers of story S3 gain `connection=` so the adapter can run every read on its one connection.

**Tech Stack:** Python 3.13, `typer`, `sqlite3` (WAL), `pytest`, `ruff`, `xarch`; run everything with `uv run`.

**Spec:** `docs/superpowers/specs/03-2-5-4-runstore-the-957604eb.md` (printed in full above this plan).

## Global Constraints

- `events` is a top-level command with `am`'s name, argument `RUN`, options `--escalations --project --after-seq --limit --tail --before-seq --pretty`, help strings and docstring verbatim (`am:cli.py:2855-2912`).
- `am`'s own name in text a person sees becomes `unlit`: the unknown-run text is ``run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)``; no other word changes.
- The envelope is `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`; exit 0 on success, 3 on a refusal, 2 on typer's usage error.
- An event line is `{**row.journal_line().model_dump(mode="json"), "gseq": row.seq}`; the payload is exactly `{"events": [...], "head": H}`.
- Pure code in `domain/` or `application/logic/`; I/O in `adapters/` behind a port; sequences in `application/services/`; failures become results in the controller.
- `pydantic` only in `domain/`; `pygents`, `grafo` unused.
- No `#` comments in code; docstrings state the contract only.
- No guard, gate, profile entry or existing test loosened; nothing skipped or xfailed; no wall-clock assertion; no private product name imported by a test; no monkeypatching of a product module.
- `tests/scenario/`, the profile, `tests/architecture/test_rules.py`, `pyproject.toml` and the `am` checkout are not touched.
- `DbEvents`' SQL, ordering, `limit` check and escalation definition, `EventRow`, `JournalLine`, `status`/`runs` behaviour, `engine_show`/`engine_fail` and `UnknownRunError`'s texts do not change.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. `uv run ruff check --fix` may be used only to sort imports.
- Never `pkill`/`killall`; stop a hung test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **An explicit `--after-seq 0` with `--tail` or `--before-seq` is refused**, because a given value counts whatever it is. A person paging from 0 expects the same refusal `am` gives. Pinned by `LE` rows `tail-after-seq-zero` and `before-after-zero` (Task 2) and by `XE::test_events` row `cli-error-combination` (Task 4).
2. **An event committed by another process while `events` reads is never half-seen.** No line's `gseq` exceeds `head`, and the run check sees the same snapshot as the page. Pinned by `RE` tests 14, 15, 19 and 22 (Task 3).
3. **A `--project` given as `~/x`, `x/../y` or a symlink matches its folder's escalations; one that is missing, a file, or never ran is an empty page with the machine-wide `head`, never a refusal.** Pinned by `RE::test_escalations_of_one_project` rows `missing-is-empty`, `a-file-is-empty` (Task 3), `IE::test_events` rows `escalations-project-resolved`, `escalations-project-not-a-folder` (Task 3) and `XE::test_events` row `escalations-missing-project` (Task 4).
4. **Reading with no `runs.db` creates nothing**: no `runs.db`, no `unlit.db`, no folder, whichever form is used. Pinned by `RE::test_with_no_database_nothing_is_created` (Task 3) and every `XE::test_events` row (Task 4).
5. **A run id the person typed as the empty string is a given `RUN`**, not "RUN is required", and reads as an unknown run. Pinned by `LE::test_check_events_request_accepts` row `empty-run-id` (Task 2) and `XE::test_events` row `empty-run-id` (Task 4).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runstore/adapters/db_events.py` | modify | `read`, `read_last`, `read_escalations` take `connection=` |
| `unlit/modules/runstore/adapters/run_queries.py` | modify | `run_known` takes `connection=` |
| `unlit/modules/runstore/domain/events_read.py` | create | `EventsRead(head, rows)` |
| `unlit/modules/runstore/application/logic/events.py` | create | `check_events_request`, `event_line`, `events_payload` |
| `unlit/modules/runstore/application/ports/events_reader.py` | create | `EventsReader` Protocol |
| `unlit/modules/runstore/adapters/db_events_reader.py` | create | `DbEventsReader`: one snapshot, `head` first, window chosen from checked flags |
| `unlit/modules/runstore/application/services/events_service.py` | create | `EventsService.events`: check, resolve `--project`, read, payload |
| `unlit/modules/runstore/application/controller.py` | modify | `RunstoreController(status, runs, events)`, `.events(cmd)` |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` | modify | `ShowEvents`, `EventsShown`, `EventsRefused`, `EventsResult` |
| `unlit/bootstrap/app.py` | modify | `_runstore` builds `DbEventsReader` + `EventsService` (Task 3); `_cli` registers `events` (Task 4) |
| `unlit/cli/commands/events.py` | create | the `events` command and `register(cli)` |
| `tests/fakes/fake_events_reader.py` | create | `FakeEventsReader` |
| `tests/fakes/fake_repo_folders.py` | modify | `raises=` keyword |
| `tests/modules/runstore/application/helpers.py` | modify | `controller(..., events_reader=)` |
| `tests/cli/conftest.py` | modify | registers `events` |
| tests `E`, `Q`, `L`, `R`, `I`, `C`, `X` | create/modify | see each task |
| `docs/project/engine-test-map/*.md` | modify | Task 5 |

**One change to the spec's hand-off order.** The spec puts the `bootstrap/` wiring in task 4. But `RunstoreController.__init__` gains a required `events` parameter in task 3, and `build_app` would then fail every acceptance test. So Task 3 wires `_runstore` (B7's first half), and Task 4 registers the command in `_cli()` (B7's second half).

---

### Task 1: `connection=` on the three `DbEvents` reads and `run_known` (B1)

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_events.py` (class docstring lines 14-21, `read` lines 65-79, `read_last` lines 81-107, `read_escalations` lines 109-137)
- Modify: `unlit/modules/runstore/adapters/run_queries.py` (class docstring lines 32-40, `run_known` lines 134-145)
- Test: `tests/modules/runstore/adapters/test_db_events.py` (append)
- Test: `tests/modules/runstore/adapters/test_run_queries.py` (append)

**Interfaces:**
- Consumes: the existing `_reading(connection)` helper of each class.
- Produces: `DbEvents.read(*, after_seq=0, limit=None, run_id=None, project_id=None, connection: sqlite3.Connection | None = None) -> list[EventRow]`; `DbEvents.read_last(*, limit=None, before_seq=None, run_id=None, project_id=None, connection=None) -> list[EventRow]`; `DbEvents.read_escalations(*, after_seq=0, limit=None, project_id=None, connection=None) -> list[EventRow]`; `RunQueries.run_known(run_id: str, *, connection: sqlite3.Connection | None = None) -> bool`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runstore/adapters/test_db_events.py`. It already imports `sqlite3`, `closing`, `Path`, `pytest`, and defines `_client`, `_projects`, `_raw_insert`, `P`:

```python
@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda events, given: events.read(run_id="run-a", connection=given), [1, 2], id="read"),
    pytest.param(lambda events, given: events.read_last(limit=1, run_id="run-a", connection=given), [2], id="read_last"),
    pytest.param(lambda events, given: events.read_escalations(project_id=P, connection=given), [2], id="read_escalations"),
])
def test_the_reads_run_through_a_given_connection(tmp_path: Path, read, expected):
    theirs = _client(tmp_path / "b" / "runs.db")
    with theirs.connect() as connection:
        _projects(connection)
        _raw_insert(connection, P, run_seq=1)
        _raw_insert(connection, P, run_seq=2, payload='{"status": "escalated"}')
        connection.commit()
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(DbEvents(_client(tmp_path / "a" / "runs.db")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert ([row.seq for row in found], after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
```

Append to `tests/modules/runstore/adapters/test_run_queries.py`. It already imports `sqlite3`, `closing`, `pytest`, and defines `_client(folder)`, `_seed`, `_a_run_with_a_tree` (runs `run-a` and `run-b`, no events):

```python
@pytest.mark.parametrize("run_id, expected", [
    pytest.param("run-a", True, id="known-in-b"),
    pytest.param("no-such-run", False, id="in-neither"),
])
def test_run_known_reads_through_a_given_connection(tmp_path, run_id, expected):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = RunQueries(_client(tmp_path / "a")).run_known(run_id, connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_events.py::test_the_reads_run_through_a_given_connection tests/modules/runstore/adapters/test_run_queries.py::test_run_known_reads_through_a_given_connection`
Expected: 5 FAIL with `TypeError: ... got an unexpected keyword argument 'connection'`.

- [ ] **Step 3: Implement `connection=` in `DbEvents`**

In `unlit/modules/runstore/adapters/db_events.py`, replace the last two sentences of the class docstring:

```python
    `head` and `run_lines` given `connection` run their query on that connection instead: the client's connection is not
    opened, and the given one is neither committed, rolled back nor closed.
```

with:

```python
    `read`, `read_last`, `read_escalations`, `head` and `run_lines` given `connection` run their query on that connection
    instead: the client's connection is not opened, and the given one is neither committed, rolled back nor closed.
```

Replace the whole `read` method with:

```python
    def read(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The rows with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        `run_id` and `project_id`, when given, narrow the result and are ANDed; with neither, every project's rows.
        `limit=None` means no limit; a `limit` below 1 raises `ValueError`. Read-only; on `connection` when given.
        """
        _check_limit(limit)
        clauses, params = _narrowed(["seq > ?"], [after_seq], run_id, project_id)
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            return [_event_from_row(row) for row in reading.execute(sql, params).fetchall()]
```

Replace the whole `read_last` method with:

```python
    def read_last(
        self,
        *,
        limit: int | None = None,
        before_seq: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The `limit` rows with the largest `seq` below `before_seq`, returned ascending by `seq`.

        `before_seq=None` means no bound; a `before_seq` of 1 or less yields `[]`. `run_id` and `project_id`, when
        given, narrow the rows before the limit counts them and are ANDed. `limit=None` means every row; a `limit` below
        1 raises `ValueError`. A caller pages backwards by passing the first `seq` of a page as the next `before_seq`.
        Read-only; on `connection` when given.
        """
        _check_limit(limit)
        bound = ([], []) if before_seq is None else (["seq < ?"], [before_seq])
        clauses, params = _narrowed(*bound, run_id, project_id)
        sql = "SELECT * FROM events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY seq DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            rows = reading.execute(sql, params).fetchall()
        return [_event_from_row(row) for row in reversed(rows)]
```

Replace the whole `read_escalations` method with:

```python
    def read_escalations(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        """The escalation events with `seq > after_seq`, ascending by `seq`, at most `limit` of them.

        An escalation event is a `run_upsert` row whose payload's top-level `status` is exactly the string
        `"escalated"`. This is the one definition of it. A node of any other kind saying `"escalated"` is not one,
        matching is case-sensitive, and a payload that is not JSON is never a match (it is skipped, not an error). Every
        matching row is returned, so a run recorded twice while escalated yields two rows. `project_id`, when given,
        narrows the rows before the limit counts them; with none, every project's. `limit=None` means no limit; a
        `limit` below 1 raises `ValueError`. Read-only; on `connection` when given.
        """
        _check_limit(limit)
        clauses, params = _narrowed(
            [
                "seq > ?",
                "kind = 'run_upsert'",
                "CASE WHEN json_valid(payload) THEN json_extract(payload, '$.status') END = 'escalated'",
            ],
            [after_seq],
            None,
            project_id,
        )
        sql = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            return [_event_from_row(row) for row in reading.execute(sql, params).fetchall()]
```

- [ ] **Step 4: Implement `connection=` on `RunQueries.run_known`**

In `unlit/modules/runstore/adapters/run_queries.py`, in the class docstring, replace
`` `list_runs`,
    `latest_run_id`, `run_project_id`, `run_cursor` and `load_run` given `connection` `` with
`` `list_runs`,
    `latest_run_id`, `run_project_id`, `run_known`, `run_cursor` and `load_run` given `connection` ``. Re-wrap the
paragraph at 120 characters. Then replace the whole `run_known` method with:

```python
    def run_known(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> bool:
        """Whether `run_id` has an `events` row, of any kind and any project, or a `runs` row.

        Lease and claim events can precede the run's `runs` row, and a `runs` row can exist without events: either makes
        the run known. The one definition of a run looked up by id alone. On `connection` when given.
        """
        with self._reading(connection) as reading:
            row = reading.execute(
                "SELECT EXISTS (SELECT 1 FROM events WHERE run_id = ?) OR EXISTS (SELECT 1 FROM runs WHERE id = ?)",
                (run_id, run_id),
            ).fetchone()
        return bool(row[0])
```

- [ ] **Step 5: Run the tests to verify they pass, and the whole files stay green**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_events.py tests/modules/runstore/adapters/test_run_queries.py`
Expected: all PASS. The existing tests prove the reads behave as before without `connection`.

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_events.py unlit/modules/runstore/adapters/run_queries.py \
  tests/modules/runstore/adapters/test_db_events.py tests/modules/runstore/adapters/test_run_queries.py
git commit -m "runstore: DbEvents' window reads and run_known read through a given connection (957604eb)"
```

---

### Task 2: `EventsRead`, the checks, the line and the payload (B2, B3)

**Files:**
- Create: `unlit/modules/runstore/domain/events_read.py`
- Create: `unlit/modules/runstore/application/logic/events.py`
- Test: `tests/modules/runstore/application/logic/test_events.py`

**Interfaces:**
- Consumes: `CliError` (`unlit/modules/runstore/domain/errors.py`), `EventRow` (`domain/event_row.py`, with `journal_line()`).
- Produces:
  - `EventsRead(head: int, rows: tuple[EventRow, ...])`, a frozen dataclass.
  - `check_events_request(run_id: str | None, escalations: bool, project: Path | None, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None) -> None`.
  - `event_line(row: EventRow) -> dict[str, object]`.
  - `events_payload(read: EventsRead) -> dict[str, object]`.

Before creating each file, run `uv run xarch where <path>` on it. It should report `domain/` and `application/logic/` in module `runstore`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runstore/application/logic/test_events.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.runstore.application.logic.events import check_events_request, event_line, events_payload
from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead

HERE = Path(".")


def _request(**given: object) -> dict[str, object]:
    """`check_events_request`'s arguments: run `run-a`'s bare form, with `given` replacing any of them."""
    return {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }


def _no_run(**given: object) -> dict[str, object]:
    return _request(run_id=None, **given)


def _escalations(**given: object) -> dict[str, object]:
    return _request(run_id=None, escalations=True, **given)


LIMIT_ZERO = "--limit must be at least 1, got 0"
TAIL_AFTER = "--tail cannot be combined with --after-seq"
BEFORE_AFTER = "--before-seq cannot be combined with --after-seq"
NEEDS_RUN = "RUN is required unless --escalations is given"
PROJECT_ALONE = "--project requires --escalations"
WITH_RUN = "--escalations cannot be combined with RUN"
ESC_TAIL = "--escalations cannot be combined with --tail"


@pytest.mark.parametrize("request_, message", [
    pytest.param(_request(limit=0), LIMIT_ZERO, id="limit-zero"),
    pytest.param(_request(limit=-1), "--limit must be at least 1, got -1", id="limit-negative"),
    pytest.param(_request(after_seq=-1), "--after-seq must be 0 or more, got -1", id="after-seq-negative"),
    pytest.param(_request(tail=0), "--tail must be at least 1, got 0", id="tail-zero"),
    pytest.param(_request(tail=-1), "--tail must be at least 1, got -1", id="tail-negative"),
    pytest.param(_request(before_seq=0), "--before-seq must be at least 1, got 0", id="before-seq-zero"),
    pytest.param(_request(before_seq=-5), "--before-seq must be at least 1, got -5", id="before-seq-negative"),
    pytest.param(_request(tail=5, after_seq=3), TAIL_AFTER, id="tail-after-seq"),
    pytest.param(_request(tail=5, after_seq=0), TAIL_AFTER, id="tail-after-seq-zero"),
    pytest.param(_request(tail=5, before_seq=9), "--tail cannot be combined with --before-seq", id="tail-before-seq"),
    pytest.param(_request(tail=5, limit=2), "--tail cannot be combined with --limit", id="tail-limit"),
    pytest.param(_request(before_seq=9, after_seq=3), BEFORE_AFTER, id="before-after"),
    pytest.param(_request(before_seq=9, after_seq=0), BEFORE_AFTER, id="before-after-zero"),
    pytest.param(_request(tail=5, before_seq=9, after_seq=3, limit=2), TAIL_AFTER, id="all-four"),
    pytest.param(_request(tail=0, limit=2), "--tail must be at least 1, got 0", id="order-tail-zero-with-limit"),
    pytest.param(_request(before_seq=0, after_seq=3), "--before-seq must be at least 1, got 0", id="order-before-zero-with-after"),
    pytest.param(_request(tail=5, limit=0), LIMIT_ZERO, id="order-limit-zero-with-tail"),
    pytest.param(_request(tail=0, after_seq=-1), "--after-seq must be 0 or more, got -1", id="order-after-negative-with-tail-zero"),
    pytest.param(_request(escalations=True), WITH_RUN, id="form-run-escalations"),
    pytest.param(_no_run(), NEEDS_RUN, id="form-nothing"),
    pytest.param(_no_run(after_seq=3), NEEDS_RUN, id="form-after-seq-alone"),
    pytest.param(_no_run(project=HERE), PROJECT_ALONE, id="form-project"),
    pytest.param(_request(project=HERE), PROJECT_ALONE, id="form-run-project"),
    pytest.param(_escalations(tail=1), ESC_TAIL, id="form-escalations-tail"),
    pytest.param(_escalations(before_seq=5), "--escalations cannot be combined with --before-seq", id="form-escalations-before-seq"),
    pytest.param(_escalations(tail=1, before_seq=5), ESC_TAIL, id="form-escalations-tail-before-seq"),
    pytest.param(_escalations(limit=0), LIMIT_ZERO, id="form-escalations-limit-zero"),
    pytest.param(_escalations(after_seq=-1), "--after-seq must be 0 or more, got -1", id="form-escalations-after-seq-negative"),
    pytest.param(_escalations(limit=0, tail=1), LIMIT_ZERO, id="form-escalations-limit-zero-tail"),
    pytest.param(_request(escalations=True, tail=0), "--tail must be at least 1, got 0", id="form-run-escalations-tail-zero"),
    pytest.param(_request(escalations=True, tail=5, after_seq=3), WITH_RUN, id="form-run-escalations-tail-after-seq"),
    pytest.param(_request(project=HERE, tail=5, limit=2), PROJECT_ALONE, id="form-run-project-tail-limit"),
    pytest.param(_escalations(limit=0), LIMIT_ZERO, id="esc-limit-zero"),
    pytest.param(_escalations(limit=-1), "--limit must be at least 1, got -1", id="esc-limit-negative"),
    pytest.param(_escalations(after_seq=-1), "--after-seq must be 0 or more, got -1", id="esc-after-seq-negative"),
    pytest.param(_escalations(limit=0, after_seq=-1), LIMIT_ZERO, id="esc-limit-zero-after-seq-negative"),
])
def test_check_events_request_refuses_in_am_s_order(request_, message):
    with pytest.raises(CliError) as caught:
        check_events_request(**request_)
    assert str(caught.value) == message


@pytest.mark.parametrize("request_", [
    pytest.param(_request(), id="run-alone"),
    pytest.param(_request(before_seq=9, limit=2), id="before-seq-with-limit"),
    pytest.param(_request(after_seq=0), id="after-seq-zero-alone"),
    pytest.param(_request(after_seq=3, limit=2), id="after-seq-with-limit"),
    pytest.param(_request(tail=5), id="tail-alone"),
    pytest.param(_escalations(), id="escalations-alone"),
    pytest.param(_escalations(project=HERE, after_seq=3, limit=2), id="escalations-project-after-limit"),
    pytest.param(_request(run_id=""), id="empty-run-id"),
])
def test_check_events_request_accepts(request_):
    assert check_events_request(**request_) is None


ROW = EventRow(
    seq=7, project_id=1, run_id="run-a", run_seq=3, ts="2026-10-07T12:00:00Z", kind="phase_upsert", story_id="s-1",
    card_id="c-1", phase="spec", attempt=2, schema=1, payload={"status": "started", "n": [1, 2]}, source="live",
)
LINE = {
    "seq": 3, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": "phase_upsert", "story": "s-1", "card": "c-1",
    "phase": "spec", "attempt": 2, "payload": {"status": "started", "n": [1, 2]}, "gseq": 7,
}
BARE = EventRow(
    seq=9, project_id=2, run_id="run-b", run_seq=1, ts="2026-10-07T12:00:00.123456Z", kind="lease_acquired",
    story_id=None, card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
)
BARE_LINE = {
    "seq": 1, "ts": "2026-10-07T12:00:00.123456Z", "run_id": "run-b", "event": "lease_acquired", "story": None,
    "card": None, "phase": None, "attempt": None, "payload": {}, "gseq": 9,
}


@pytest.mark.parametrize("row, line", [
    pytest.param(ROW, LINE, id="node-with-coordinates"),
    pytest.param(BARE, BARE_LINE, id="lease-without-coordinates"),
])
def test_an_event_line_is_the_journal_line_plus_gseq(row, line):
    assert event_line(row) == line


def test_an_event_line_of_a_row_the_journal_line_refuses_raises():
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-10-07T12:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    with pytest.raises(ValueError, match="validation error"):
        event_line(unknown)


@pytest.mark.parametrize("read, payload", [
    pytest.param(EventsRead(head=12, rows=(BARE, ROW)), {"events": [BARE_LINE, LINE], "head": 12}, id="lines-in-the-reads-order"),
    pytest.param(EventsRead(head=4, rows=()), {"events": [], "head": 4}, id="empty"),
])
def test_the_payload_is_the_lines_in_order_and_head(read, payload):
    assert events_payload(read) == payload
```

(The parameter is `request_`, not `request`, because `request` is pytest's own fixture name.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/application/logic/test_events.py`
Expected: collection ERROR `ModuleNotFoundError: No module named 'unlit.modules.runstore.application.logic.events'`.

- [ ] **Step 3: Create the value**

Create `unlit/modules/runstore/domain/events_read.py`:

```python
from dataclasses import dataclass

from unlit.modules.runstore.domain.event_row import EventRow


@dataclass(frozen=True)
class EventsRead:
    """One snapshot of the run database, as `events` reads it: the events' head (machine-wide, read first) and the rows
    of the window, ascending by `seq`, none above `head`."""

    head: int
    rows: tuple[EventRow, ...]
```

- [ ] **Step 4: Create the logic**

Create `unlit/modules/runstore/application/logic/events.py`:

```python
from pathlib import Path

from unlit.modules.runstore.domain.errors import CliError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead


def check_events_request(
    run_id: str | None,
    escalations: bool,
    project: Path | None,
    after_seq: int | None,
    limit: int | None,
    tail: int | None,
    before_seq: int | None,
) -> None:
    """`events`' checks: raises the first failing one as `CliError`, else returns.

    In this order: the values (`limit` below 1, `after_seq` below 0, `tail` below 1, `before_seq` below 1); the form
    (`escalations` with a `run_id`, a `project` without `escalations`, neither `escalations` nor a `run_id`,
    `escalations` with `tail`, with `before_seq`); then the run window's combinations (`tail` with `after_seq`, with
    `before_seq`, with `limit`, and `before_seq` with `after_seq`). `None` means "not given"; any other value is given,
    so an explicit `after_seq` of 0 counts and the empty string is a `run_id`.
    """
    refusals = (
        (limit is not None and limit < 1, f"--limit must be at least 1, got {limit}"),
        (after_seq is not None and after_seq < 0, f"--after-seq must be 0 or more, got {after_seq}"),
        (tail is not None and tail < 1, f"--tail must be at least 1, got {tail}"),
        (before_seq is not None and before_seq < 1, f"--before-seq must be at least 1, got {before_seq}"),
        (escalations and run_id is not None, "--escalations cannot be combined with RUN"),
        (project is not None and not escalations, "--project requires --escalations"),
        (not escalations and run_id is None, "RUN is required unless --escalations is given"),
        (escalations and tail is not None, "--escalations cannot be combined with --tail"),
        (escalations and before_seq is not None, "--escalations cannot be combined with --before-seq"),
        (tail is not None and after_seq is not None, "--tail cannot be combined with --after-seq"),
        (tail is not None and before_seq is not None, "--tail cannot be combined with --before-seq"),
        (tail is not None and limit is not None, "--tail cannot be combined with --limit"),
        (before_seq is not None and after_seq is not None, "--before-seq cannot be combined with --after-seq"),
    )
    for refused, message in refusals:
        if refused:
            raise CliError(message)


def event_line(row: EventRow) -> dict[str, object]:
    """One `events` line: `row`'s journal line dumped in JSON mode (its `seq` the row's `run_seq`, its `event` the row's
    `kind`) plus `gseq`, the row's global `seq`. A row the journal line refuses raises pydantic's `ValidationError`."""
    return {**row.journal_line().model_dump(mode="json"), "gseq": row.seq}


def events_payload(read: EventsRead) -> dict[str, object]:
    """`events`' payload: `events`, one line per row in the read's order, and `head` as read; nothing else."""
    return {"events": [event_line(row) for row in read.rows], "head": read.head}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/application/logic/test_events.py`
Expected: all PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `EventsRead` is used by `logic/events.py`, so no dead-code finding should appear. If `xarch check` refuses `CliError` raised from `application/logic/`, follow its `fix:` line. It may say to move the checks to `domain/`: move them there and change the imports. Do not move them anywhere else, and do not loosen anything. If its `fix:` line asks for anything other than `domain/`, stop and report.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/domain/events_read.py unlit/modules/runstore/application/logic/events.py \
  tests/modules/runstore/application/logic/test_events.py
git commit -m "runstore: EventsRead; events' checks in am's order, the event line and the payload as pure rules (957604eb)"
```

---

### Task 3: the reader, the use case and the controller (B4, B5, B7's `_runstore`)

**Files:**
- Create: `unlit/modules/runstore/adapters/db_events_reader.py`
- Create: `unlit/modules/runstore/application/ports/events_reader.py`
- Create: `unlit/modules/runstore/application/services/events_service.py`
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/modules/runstore/contract/commands.py`, `contract/results.py`, `contract/__init__.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore`, lines 235-276, and imports)
- Create: `tests/fakes/fake_events_reader.py`
- Modify: `tests/fakes/fake_repo_folders.py`
- Modify: `tests/modules/runstore/application/helpers.py`
- Test: `tests/modules/runstore/adapters/test_db_events_reader.py` (`R`)
- Test: `tests/modules/runstore/application/test_events.py` (`I`)

**Interfaces:**
- Consumes: Task 1's `connection=` on `DbEvents.read`/`read_last`/`read_escalations`/`head`, `RunQueries.run_known`, `DbProjects.lookup`; Task 2's `EventsRead`, `check_events_request`, `events_payload`; `RunsDatabase.open_db_for_reading()`, `read_snapshot` (`unlit/infra/sql/transactions.py`), `UnknownRunError(run_id, None)`, `RepoFolders.locate(path) -> tuple[Path, bool]`.
- Produces:
  - `EventsReader.read_run(run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None) -> EventsRead`
  - `EventsReader.read_escalations(project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead`
  - `DbEventsReader(database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects)`
  - `EventsService(reader: EventsReader, folders: RepoFolders)` with `.events(run_id, escalations, project, after_seq, limit, tail, before_seq) -> dict[str, object]`
  - `RunstoreController(status: StatusService, runs: RunsService, events: EventsService)` with `.events(cmd: ShowEvents) -> EventsResult`
  - `ShowEvents(run_id: str | None, escalations: bool, project: Path | None, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None)`, `EventsShown(data: dict[str, object])`, `EventsRefused(kind: str, message: str)`, `EventsResult = EventsShown | EventsRefused`, all exported from `unlit.modules.runstore.contract`
  - `FakeEventsReader(read: EventsRead = EventsRead(0, ()), *, raises: BaseException | None = None)` with `.calls`
  - `FakeRepoFolders(folders, real, *, raises: BaseException | None = None)`
  - `controller(..., events_reader: FakeEventsReader | None = None)` in `tests/modules/runstore/application/helpers.py`

Before creating each file, run `uv run xarch where <path>` on it.

- [ ] **Step 1: Write the failing adapter tests**

Create `tests/modules/runstore/adapters/test_db_events_reader.py`:

```python
import re
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager, nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import get_args

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead
from unlit.modules.runstore.domain.journal import JOURNAL_NAME, EventKind

RUN_A, RUN_B, RUN_C = "run-2026-10-07-01", "run-2026-10-07-02", "run-2026-10-07-03"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

TS = "2026-10-07T12:00:00Z"

KINDS = get_args(EventKind)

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
) -> DbEventsReader:
    """A reader of `root`'s database whose client is never connected; the keywords replace the real collaborators."""
    client = _client(root)
    return DbEventsReader(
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
    """`RUN_A`'s ten events in `repo`, one of each kind, each followed by a `RUN_B` event in `other`: `RUN_A`'s rows hold
    the odd `seq`s 1 to 19, `RUN_B`'s the even ones, and the head, 20, is `RUN_B`'s."""
    planted: list[Planted] = []
    for n, kind in enumerate(KINDS):
        planted += [(RUN_A, "repo", kind, {"n": n}), (RUN_B, "other", "run_upsert", {"n": n})]
    rows = _plant(root, planted)
    return rows[0::2], rows[1::2]


def _escalation_mix(root: Path) -> list[EventRow]:
    """Seven events of two runs in two projects. The escalations are rows 1 (`RUN_A`, repo), 3 (`RUN_B`, other) and 5
    (`RUN_A`, repo). A `story_upsert` or `phase_upsert` saying escalated is not one, and neither is another status."""
    return _plant(root, [
        (RUN_A, "repo", "run_upsert", {"status": "running"}),
        (RUN_A, "repo", "run_upsert", {"status": "escalated"}),
        (RUN_A, "repo", "story_upsert", {"status": "escalated"}),
        (RUN_B, "other", "run_upsert", {"status": "escalated"}),
        (RUN_B, "other", "phase_upsert", {"status": "escalated"}),
        (RUN_A, "repo", "run_upsert", {"status": "escalated"}),
        (RUN_B, "other", "run_upsert", {"status": "done"}),
    ])


def _none_escalated(root: Path) -> list[EventRow]:
    return _plant(root, [(RUN_A, "repo", "run_upsert", {"status": "running"})])


def _runs_row(root: Path, run_id: str) -> None:
    """A `runs` row of `run_id` in the first project, with no event."""
    with closing(sqlite3.connect(_db(root))) as connection:
        connection.execute(
            "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config)"
            " VALUES ((SELECT MIN(id) FROM projects), ?, 'milestone', '/runs-repo', 'main', 'm1/', 'started', ?, '{}')",
            (run_id, NOW.isoformat()),
        )
        connection.commit()


def _count(root: Path, sql: str) -> int:
    with closing(sqlite3.connect(_db(root))) as connection:
        return connection.execute(sql).fetchone()[0]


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

    def read_last(
        self,
        *,
        limit: int | None = None,
        before_seq: int | None = None,
        run_id: str | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read_last", connection)
        return super().read_last(limit=limit, before_seq=before_seq, run_id=run_id, project_id=project_id, connection=connection)

    def read_escalations(
        self,
        *,
        after_seq: int = 0,
        limit: int | None = None,
        project_id: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[EventRow]:
        _note(self.notes, "read_escalations", connection)
        return super().read_escalations(after_seq=after_seq, limit=limit, project_id=project_id, connection=connection)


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
    """`RunsDatabase` keeping every connection `open_db_for_reading` returned."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, RandomIds())
        self.opened: list[sqlite3.Connection] = []

    def open_db_for_reading(self) -> sqlite3.Connection:
        connection = super().open_db_for_reading()
        self.opened.append(connection)
        return connection


def test_a_runs_lines_in_gseq_order_with_head(tmp_path):
    a_rows, b_rows = _interleaved(tmp_path)
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert (read, [row.kind for row in read.rows]) == (EventsRead(b_rows[-1].seq, tuple(a_rows)), list(KINDS))


def _forward_pages(reader: DbEventsReader, size: int) -> list[EventRow]:
    """Every row of `RUN_A`, page by page of `size`, each page after the last `seq` of the one before."""
    seen: list[EventRow] = []
    after = None
    for _ in range(50):
        page = list(reader.read_run(RUN_A, after, size, None, None).rows)
        if not page:
            return seen
        seen += page
        after = page[-1].seq
    raise AssertionError("paging never ended")


def _backward_pages(reader: DbEventsReader, size: int) -> list[EventRow]:
    """Every row of `RUN_A`: the last `size` by `tail`, then page by page of `size` before the first `seq` of the one
    before, put back in ascending order."""
    pages: list[list[EventRow]] = []
    page = list(reader.read_run(RUN_A, None, None, size, None).rows)
    for _ in range(50):
        if not page:
            return [row for earlier in reversed(pages) for row in earlier]
        pages.append(page)
        page = list(reader.read_run(RUN_A, None, size, None, page[0].seq).rows)
    raise AssertionError("paging never ended")


def _window(after_seq, limit, tail, before_seq):
    return lambda reader, a: list(reader.read_run(RUN_A, after_seq, limit, tail, before_seq).rows)


@pytest.mark.parametrize("window, expected", [
    pytest.param(lambda reader, a: _forward_pages(reader, 3), lambda a: a, id="pages-without-gap-or-repeat"),
    pytest.param(lambda reader, a: list(reader.read_run(RUN_A, a[3].seq, 2, None, None).rows), lambda a: a[4:6], id="after-seq-mid"),
    pytest.param(_window(20, None, None, None), lambda a: [], id="after-seq-at-head"),
    pytest.param(_window(999, None, None, None), lambda a: [], id="after-seq-beyond-head"),
    pytest.param(_window(None, 2, None, None), lambda a: a[:2], id="limit"),
])
def test_the_forward_window(tmp_path, window, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert window(_reader(tmp_path), a_rows) == expected(a_rows)


@pytest.mark.parametrize("tail, expected", [
    pytest.param(3, lambda a: a[-3:], id="last-n-ascending"),
    pytest.param(50, lambda a: a, id="larger-than-the-run"),
    pytest.param(1, lambda a: a[-1:], id="one-is-the-last"),
])
def test_the_tail_window(tmp_path, tail, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert list(_reader(tmp_path).read_run(RUN_A, None, None, tail, None).rows) == expected(a_rows)


def _before(limit: int | None, before_seq: Callable[[list[EventRow]], int]):
    return lambda reader, a: list(reader.read_run(RUN_A, None, limit, None, before_seq(a)).rows)


@pytest.mark.parametrize("window, expected", [
    pytest.param(_before(None, lambda a: a[4].seq), lambda a: a[:4], id="every-earlier-strictly"),
    pytest.param(_before(2, lambda a: a[6].seq), lambda a: a[4:6], id="nearest-k"),
    pytest.param(_before(None, lambda a: a[4].seq - 1), lambda a: a[:4], id="at-another-runs-gseq"),
    pytest.param(_before(None, lambda a: 1), lambda a: [], id="before-seq-one-is-empty"),
    pytest.param(_before(None, lambda a: 999), lambda a: a, id="above-head-is-everything"),
    pytest.param(lambda reader, a: _backward_pages(reader, 3), lambda a: a, id="tail-then-before-pages-back"),
    pytest.param(_before(2, lambda a: a[-1].seq), lambda a: a[-3:-1], id="with-limit-alone"),
])
def test_the_backward_window(tmp_path, window, expected):
    a_rows, _ = _interleaved(tmp_path)
    assert window(_reader(tmp_path), a_rows) == expected(a_rows)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 3, None), id="tail"),
    pytest.param((None, 2, None, 5), id="before-seq"),
])
def test_a_known_run_without_events_is_an_empty_page(tmp_path, window):
    _, b_rows = _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    assert _reader(tmp_path).read_run(RUN_C, *window) == EventsRead(b_rows[-1].seq, ())


def test_a_run_known_only_by_events_is_listed(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert (_count(tmp_path, "SELECT COUNT(*) FROM runs"), list(read.rows)) == (0, a_rows)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 3, None), id="tail"),
    pytest.param((None, 2, None, 5), id="before-seq"),
])
def test_an_unknown_run_is_refused(tmp_path, window):
    _interleaved(tmp_path)
    database = _Watched(_db(tmp_path))
    with pytest.raises(UnknownRunError) as caught:
        _reader(tmp_path, database=database).read_run(RUN_C, *window)
    assert (str(caught.value), _closed(database.opened[0])) == (_unknown(RUN_C), True)


@pytest.mark.parametrize("window", [
    pytest.param((None, None, None, None), id="forward"),
    pytest.param((None, None, 50, None), id="tail"),
])
def test_nothing_committed_after_the_head_is_seen(tmp_path, window):
    a_rows, b_rows = _interleaved(tmp_path)
    late: list[EventRow] = []

    def commit_one() -> None:
        late.extend(_plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"late": True})]))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, commit_one)).read_run(RUN_A, *window)
        after = _reader(tmp_path).read_run(RUN_A, *window)
    assert during == EventsRead(b_rows[-1].seq, tuple(a_rows))
    assert after == EventsRead(late[0].seq, (*a_rows, late[0]))


def test_the_run_check_is_inside_the_snapshot(tmp_path):
    _plant(tmp_path, [(RUN_B, "other", "run_upsert", {"n": 0})])
    first: list[EventRow] = []

    def commit_a() -> None:
        first.extend(_plant(tmp_path, [(RUN_A, "repo", "run_upsert", {"n": 1})]))

    with _held_open(tmp_path):
        with pytest.raises(UnknownRunError):
            _reader(tmp_path, events=lambda client: _AfterHead(client, commit_a)).read_run(RUN_A, None, None, None, None)
        after = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert after == EventsRead(first[0].seq, (first[0],))


def test_escalations_of_every_run_in_gseq_order(tmp_path):
    rows = _escalation_mix(tmp_path)
    assert _reader(tmp_path).read_escalations(None, None, None) == EventsRead(rows[-1].seq, (rows[1], rows[3], rows[5]))


def _escalation_pages(reader: DbEventsReader, size: int) -> list[list[EventRow]]:
    """Every escalation, page by page of `size`, each page after the last `seq` of the one before."""
    pages: list[list[EventRow]] = []
    after = None
    for _ in range(50):
        page = list(reader.read_escalations(None, after, size).rows)
        if not page:
            return pages
        pages.append(page)
        after = page[-1].seq
    raise AssertionError("paging never ended")


@pytest.mark.parametrize("seed, page, expected", [
    pytest.param(
        _escalation_mix, lambda reader, rows: _escalation_pages(reader, 1), lambda rows: [[rows[1]], [rows[3]], [rows[5]]],
        id="by-last-gseq",
    ),
    pytest.param(
        _escalation_mix, lambda reader, rows: reader.read_escalations(None, rows[5].seq, None),
        lambda rows: EventsRead(rows[-1].seq, ()), id="after-head-is-empty",
    ),
    pytest.param(
        _none_escalated, lambda reader, rows: reader.read_escalations(None, None, None),
        lambda rows: EventsRead(rows[-1].seq, ()), id="none-escalated-is-empty",
    ),
])
def test_escalations_page_forward(tmp_path, seed, page, expected):
    rows = seed(tmp_path)
    assert page(_reader(tmp_path), rows) == expected(rows)


def _symlink_to_other(root: Path) -> Path:
    (root / "link").symlink_to(root / "other")
    return root / "link"


def _never_ran(root: Path) -> Path:
    (root / "never").mkdir()
    return root / "never"


def _a_file(root: Path) -> Path:
    (root / "f").write_text("x", encoding="utf-8")
    return root / "f"


@pytest.mark.parametrize("spelling, expected", [
    pytest.param(lambda root: root / "other", lambda rows: (rows[3],), id="narrows-head-machine-wide"),
    pytest.param(lambda root: root / "repo" / ".." / "other", lambda rows: (rows[3],), id="dotdot-spelling"),
    pytest.param(_symlink_to_other, lambda rows: (rows[3],), id="symlink-spelling"),
    pytest.param(lambda root: root / "repo", lambda rows: (rows[1], rows[5]), id="the-other-project"),
    pytest.param(_never_ran, lambda rows: (), id="unrecorded-is-empty"),
    pytest.param(lambda root: root / "missing", lambda rows: (), id="missing-is-empty"),
    pytest.param(_a_file, lambda rows: (), id="a-file-is-empty"),
])
def test_escalations_of_one_project(tmp_path, spelling, expected):
    rows = _escalation_mix(tmp_path)
    assert _reader(tmp_path).read_escalations(spelling(tmp_path), None, None) == EventsRead(rows[-1].seq, expected(rows))


def test_no_escalation_committed_after_the_head_is_seen(tmp_path):
    rows = _escalation_mix(tmp_path)
    late: list[EventRow] = []

    def escalate() -> None:
        late.extend(_plant(tmp_path, [(RUN_B, "other", "run_upsert", {"status": "escalated"})]))

    with _held_open(tmp_path):
        during = _reader(tmp_path, events=lambda client: _AfterHead(client, escalate)).read_escalations(None, None, None)
        after = _reader(tmp_path).read_escalations(None, None, None)
    assert during == EventsRead(rows[-1].seq, (rows[1], rows[3], rows[5]))
    assert after == EventsRead(late[0].seq, (rows[1], rows[3], rows[5], late[0]))


@pytest.mark.parametrize("read, outcome, expected", [
    pytest.param(
        lambda reader, root: reader.read_run(RUN_A, None, None, None, None),
        pytest.raises(UnknownRunError, match=re.escape(_unknown(RUN_A))), None, id="run",
    ),
    pytest.param(lambda reader, root: reader.read_escalations(None, None, None), nullcontext(), EventsRead(0, ()), id="escalations"),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "repo", 2, 5), nullcontext(), EventsRead(0, ()),
        id="escalations-project",
    ),
])
def test_with_no_database_nothing_is_created(tmp_path, read, outcome, expected):
    (tmp_path / "repo").mkdir()
    before = _files(tmp_path)
    found = None
    with outcome:
        found = read(_reader(tmp_path), tmp_path)
    assert (found, _files(tmp_path)) == (expected, before)


@pytest.mark.parametrize("read", [
    pytest.param(lambda reader: reader.read_run(RUN_A, None, None, None, None), id="run"),
    pytest.param(lambda reader: reader.read_escalations(None, None, None), id="escalations"),
])
def test_a_newer_schema_is_refused_and_left_alone(tmp_path, read):
    _db(tmp_path).parent.mkdir(parents=True)
    with closing(sqlite3.connect(_db(tmp_path))) as connection:
        connection.execute("PRAGMA user_version = 1000")
    before = _db(tmp_path).read_bytes()
    with pytest.raises(StoreSchemaError, match=re.escape(str(_db(tmp_path)))):
        read(_reader(tmp_path))
    assert _db(tmp_path).read_bytes() == before


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda reader, root: reader.read_run(RUN_A, 1, 2, None, None), ["head", "run_known", "read"], id="forward"),
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, None, 2, None), ["head", "run_known", "read_last"], id="tail"),
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, 2, None, 9), ["head", "run_known", "read_last"], id="before-seq"),
    pytest.param(lambda reader, root: reader.read_escalations(None, None, None), ["head", "read_escalations"], id="escalations"),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "repo", None, None), ["head", "lookup", "read_escalations"],
        id="escalations-project",
    ),
])
def test_one_connection_and_every_read_inside_its_transaction(tmp_path, read, expected):
    _interleaved(tmp_path)
    notes: Notes = []
    database = _Watched(_db(tmp_path))
    reader = _reader(
        tmp_path,
        database=database,
        queries=lambda client: _NotedQueries(client, notes),
        events=lambda client: _NotedEvents(client, notes),
        projects=lambda client: _NotedProjects(client, notes),
    )
    read(reader, tmp_path)
    assert len(database.opened) == 1
    assert notes == [(name, database.opened[0], True) for name in expected]


@pytest.mark.parametrize("read, events, outcome", [
    pytest.param(lambda reader, root: reader.read_run(RUN_A, None, None, None, None), DbEvents, nullcontext(), id="listed"),
    pytest.param(lambda reader, root: reader.read_run(RUN_C, None, None, None, None), DbEvents, nullcontext(), id="empty"),
    pytest.param(
        lambda reader, root: reader.read_run("run-none", None, None, None, None), DbEvents, pytest.raises(UnknownRunError),
        id="unknown-run",
    ),
    pytest.param(
        lambda reader, root: reader.read_escalations(root / "never", None, None), DbEvents, nullcontext(),
        id="unrecorded-project",
    ),
    pytest.param(
        lambda reader, root: reader.read_run(RUN_A, None, None, None, None), _ReadRaises,
        pytest.raises(RuntimeError, match="read failed"), id="a-reader-raises",
    ),
])
def test_the_connection_is_closed_on_every_path(tmp_path, read, events, outcome):
    _interleaved(tmp_path)
    _runs_row(tmp_path, RUN_C)
    (tmp_path / "never").mkdir()
    database = _Watched(_db(tmp_path))
    with outcome:
        read(_reader(tmp_path, database=database, events=events), tmp_path)
    assert (len(database.opened), _closed(database.opened[0])) == (1, True)


def test_reading_writes_nothing(tmp_path):
    a_rows, _ = _interleaved(tmp_path)
    _escalation_mix(tmp_path)
    _runs_row(tmp_path, RUN_C)
    tables, files = _tables(tmp_path), _files(tmp_path)
    reader = _reader(tmp_path)
    reads = [
        reader.read_run(RUN_A, None, None, None, None),
        reader.read_run(RUN_A, a_rows[2].seq, 2, None, None),
        reader.read_run(RUN_A, None, None, 3, None),
        reader.read_run(RUN_A, None, 2, None, a_rows[5].seq),
        reader.read_run(RUN_C, None, None, None, None),
        reader.read_escalations(None, None, None),
        reader.read_escalations(tmp_path / "other", None, 1),
    ]
    assert [len(read.rows) for read in reads] == [len(a_rows) + 4, 2, 3, 2, 0, 3, 1]
    assert (_tables(tmp_path), _files(tmp_path)) == (tables, files)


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
    read = _reader(tmp_path).read_run(RUN_A, None, None, None, None)
    assert [(row.run_seq, row.kind) for row in read.rows] == [(1, "run_upsert"), (2, "story_upsert"), (3, "subtask_upsert")]
    assert (journals_before, sorted(tmp_path.rglob(JOURNAL_NAME)), read.head) == ([], [], 3)
```

`_escalation_mix` adds four `RUN_A` events, so `test_reading_writes_nothing` expects `len(a_rows) + 4` for the first read. The `_escalation_mix` payloads are not ten-kind `{"n": ...}` payloads, so its three escalations stay the only ones.

- [ ] **Step 2: Run the adapter tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_events_reader.py`
Expected: collection ERROR `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_events_reader'`.

- [ ] **Step 3: Create the adapter**

Create `unlit/modules/runstore/adapters/db_events_reader.py`:

```python
import sqlite3
from pathlib import Path

from unlit.infra.sql.transactions import read_snapshot
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import UnknownRunError
from unlit.modules.runstore.domain.events_read import EventsRead


class DbEventsReader:
    """`events`' reads of the run database: one connection from `database.open_db_for_reading()`, every read inside one
    `read_snapshot` on it whose first statement is the events' head, and the connection closed on every path, a raise
    included. Nothing is written; with no database file the in-memory one answers and nothing is created on disk.

    `queries`, `events` and `projects` are only ever given that connection, so their client is never opened. Any error
    of theirs propagates unchanged.
    """

    def __init__(self, database: RunsDatabase, queries: RunQueries, events: DbEvents, projects: DbProjects) -> None:
        self._database = database
        self._queries = queries
        self._events = events
        self._projects = projects

    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        """`run_id`'s events in one window, ascending by `seq`, with the machine-wide head read first.

        A run with no `events` row and no `runs` row raises `UnknownRunError(run_id, None)`. The window, from flags
        already checked: `tail` given, the run's last `tail` rows; else `before_seq` given, the nearest `limit` rows
        below it (all with no `limit`); else the first `limit` rows above `after_seq` (0 when `None`). No row is above
        the head, and no other run's row is read.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._run(connection, run_id, after_seq, limit, tail, before_seq)
        finally:
            connection.close()

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        """Every run's escalation events (`DbEvents.read_escalations`), or `project`'s only, the first `limit` above
        `after_seq` (0 when `None`), with the machine-wide head read first.

        `project` is looked up by `DbProjects.lookup`, so every spelling of one folder matches; one with no `projects`
        row reads as no row, with the head still read.
        """
        connection = self._database.open_db_for_reading()
        try:
            with read_snapshot(connection):
                return self._escalations(connection, project, after_seq, limit)
        finally:
            connection.close()

    def _run(
        self,
        connection: sqlite3.Connection,
        run_id: str,
        after_seq: int | None,
        limit: int | None,
        tail: int | None,
        before_seq: int | None,
    ) -> EventsRead:
        head = self._events.head(connection=connection)
        if not self._queries.run_known(run_id, connection=connection):
            raise UnknownRunError(run_id, None)
        if tail is not None:
            rows = self._events.read_last(limit=tail, run_id=run_id, connection=connection)
        elif before_seq is not None:
            rows = self._events.read_last(before_seq=before_seq, limit=limit, run_id=run_id, connection=connection)
        else:
            rows = self._events.read(after_seq=after_seq or 0, limit=limit, run_id=run_id, connection=connection)
        return EventsRead(head, tuple(rows))

    def _escalations(
        self, connection: sqlite3.Connection, project: Path | None, after_seq: int | None, limit: int | None
    ) -> EventsRead:
        head = self._events.head(connection=connection)
        project_id = None
        if project is not None:
            project_id = self._projects.lookup(project, connection=connection)
            if project_id is None:
                return EventsRead(head, ())
        rows = self._events.read_escalations(after_seq=after_seq or 0, limit=limit, project_id=project_id, connection=connection)
        return EventsRead(head, tuple(rows))
```

- [ ] **Step 4: Run the adapter tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_events_reader.py`
Expected: all PASS. If `test_the_tail_window` or another window row fails, look at `DbEvents` and the expected slice in the test. Change neither `DbEvents` nor the spec'd behaviour; fix only an index error in the test's slice.

- [ ] **Step 5: Write the failing use-case tests**

Modify `tests/fakes/fake_repo_folders.py` to:

```python
from pathlib import Path


class FakeRepoFolders:
    """`RepoFolders`: `folders` maps a path as given to what it resolves to (a path not in it resolves to itself);
    only the resolved paths in `real` are folders. With `raises`, every `locate` raises it."""

    def __init__(self, folders: dict[Path, Path], real: set[Path], *, raises: BaseException | None = None) -> None:
        self.folders = folders
        self.real = real
        self.raises = raises

    def locate(self, path: Path) -> tuple[Path, bool]:
        if self.raises is not None:
            raise self.raises
        resolved = self.folders.get(path, path)
        return resolved, resolved in self.real
```

Create `tests/fakes/fake_events_reader.py`:

```python
from pathlib import Path

from unlit.modules.runstore.domain.events_read import EventsRead


class FakeEventsReader:
    """`EventsReader` answering `read` from either method, or raising `raises` when given. Every call is kept in
    `calls`, as `("run", run_id, after_seq, limit, tail, before_seq)` or `("escalations", project, after_seq, limit)`."""

    def __init__(self, read: EventsRead = EventsRead(0, ()), *, raises: BaseException | None = None) -> None:
        self.answer = read
        self.raises = raises
        self.calls: list[tuple[object, ...]] = []

    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        self.calls.append(("run", run_id, after_seq, limit, tail, before_seq))
        return self._answer()

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        self.calls.append(("escalations", project, after_seq, limit))
        return self._answer()

    def _answer(self) -> EventsRead:
        if self.raises is not None:
            raise self.raises
        return self.answer
```

Replace `tests/modules/runstore/application/helpers.py` with:

```python
from datetime import UTC, datetime

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader
from tests.fakes.fake_status_reader import FakeStatusReader
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.application.services.events_service import EventsService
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
    events_reader: FakeEventsReader | None = None,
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
        events=EventsService(reader=FakeEventsReader() if events_reader is None else events_reader, folders=folders),
    )
```

Create `tests/modules/runstore/application/test_events.py`. The guard's `scenario-coverage` rule needs each row's `then` column to be the `Result` variant itself (`EventsShown(...)` or `EventsRefused(...)`, written inline). So the reader's recorded calls go in a fourth column, `asked`:

```python
"""Use case: list one run's events, or every run's escalations."""
import json
from pathlib import Path

import pytest

from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError, UnknownRunError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead

ROW = EventRow(
    seq=7, project_id=1, run_id="run-a", run_seq=3, ts="2026-10-07T12:00:00Z", kind="phase_upsert", story_id="s-1",
    card_id="c-1", phase="spec", attempt=2, schema=1, payload={"status": "started"}, source="live",
)
LINE = {
    "seq": 3, "ts": "2026-10-07T12:00:00Z", "run_id": "run-a", "event": "phase_upsert", "story": "s-1", "card": "c-1",
    "phase": "spec", "attempt": 2, "payload": {"status": "started"}, "gseq": 7,
}
READ = EventsRead(head=12, rows=(ROW,))
PAYLOAD = {"events": [LINE], "head": 12}

HOME_REPO, RESOLVED = Path("~/repo"), Path("/home/u/repo")
ASKS_NOTHING = FakeRepoFolders({}, set(), raises=AssertionError("a folder was asked for"))
RESOLVING = FakeRepoFolders({HOME_REPO: RESOLVED}, {RESOLVED})
NOT_A_FOLDER = FakeRepoFolders({Path("gone"): Path("/work/gone")}, set())


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for a kind outside `EventKind`."""
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-10-07T12:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    try:
        unknown.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()
DECODE = json.JSONDecodeError("Expecting value", "x", 0)
SCHEMA_ERROR = StoreSchemaError(Path("/d/runs.db"), 1000, 1)
BUSY_ERROR = StoreBusyError("read", 5, 10.2)
UNKNOWN = UnknownRunError("run-x", None)
UNKNOWN_TEXT = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _show(**given: object) -> ShowEvents:
    """Run `run-a`'s bare form, with `given` replacing any field."""
    fields = {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }
    return ShowEvents(**fields)


def _calls_run(after_seq=None, limit=None, tail=None, before_seq=None) -> list[tuple[object, ...]]:
    return [("run", "run-a", after_seq, limit, tail, before_seq)]


@pytest.mark.parametrize("given, when, then, asked", [
    pytest.param({"read": READ}, _show(), EventsShown(PAYLOAD), _calls_run(), id="run-forward"),
    pytest.param({"read": READ}, _show(tail=5), EventsShown(PAYLOAD), _calls_run(tail=5), id="run-tail"),
    pytest.param(
        {"read": READ}, _show(before_seq=9, limit=2), EventsShown(PAYLOAD), _calls_run(limit=2, before_seq=9),
        id="run-before-seq-with-limit",
    ),
    pytest.param(
        {"read": READ, "folders": ASKS_NOTHING}, _show(after_seq=0, limit=2), EventsShown(PAYLOAD),
        _calls_run(after_seq=0, limit=2), id="run-asks-no-folder",
    ),
    pytest.param(
        {"read": READ}, _show(run_id=None, escalations=True, after_seq=4, limit=2), EventsShown(PAYLOAD),
        [("escalations", None, 4, 2)], id="escalations",
    ),
    pytest.param(
        {"read": READ, "folders": RESOLVING}, _show(run_id=None, escalations=True, project=HOME_REPO), EventsShown(PAYLOAD),
        [("escalations", RESOLVED, None, None)], id="escalations-project-resolved",
    ),
    pytest.param(
        {"read": READ, "folders": NOT_A_FOLDER}, _show(run_id=None, escalations=True, project=Path("gone")),
        EventsShown(PAYLOAD), [("escalations", Path("/work/gone"), None, None)], id="escalations-project-not-a-folder",
    ),
    pytest.param(
        {"read": READ}, _show(tail=5, limit=2), EventsRefused("CliError", "--tail cannot be combined with --limit"), [],
        id="cli-error-before-reading",
    ),
    pytest.param(
        {"raises": UNKNOWN}, _show(run_id="run-x"), EventsRefused("UnknownRunError", UNKNOWN_TEXT),
        [("run", "run-x", None, None, None, None)], id="unknown-run",
    ),
    pytest.param(
        {"raises": SCHEMA_ERROR}, _show(), EventsRefused("StoreSchemaError", str(SCHEMA_ERROR)), _calls_run(), id="store-schema",
    ),
    pytest.param({"raises": BUSY_ERROR}, _show(), EventsRefused("StoreBusyError", str(BUSY_ERROR)), _calls_run(), id="store-busy"),
    pytest.param({"raises": INVALID}, _show(), EventsRefused("ValidationError", str(INVALID)), _calls_run(), id="validation"),
    pytest.param({"raises": DECODE}, _show(), EventsRefused("JSONDecodeError", str(DECODE)), _calls_run(), id="json-decode"),
])
def test_events(given, when, then, asked):
    reader = FakeEventsReader(given.get("read", EventsRead(0, ())), raises=given.get("raises"))
    result = controller(events_reader=reader, folders=given.get("folders", ASKS_NOTHING)).events(when)
    assert (result, reader.calls) == (then, asked)


def test_an_error_the_controller_does_not_handle_propagates():
    with pytest.raises(RuntimeError, match="boom"):
        controller(events_reader=FakeEventsReader(raises=RuntimeError("boom")), folders=ASKS_NOTHING).events(_show())
```

- [ ] **Step 6: Run the use-case tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/application/test_events.py`
Expected: collection ERROR, `ImportError: cannot import name 'EventsRefused' from 'unlit.modules.runstore.contract'` (or `ModuleNotFoundError` for `events_service`).

- [ ] **Step 7: Create the contract**

Append to `unlit/modules/runstore/contract/commands.py`:

```python


@dataclass(frozen=True)
class ShowEvents:
    """List `run_id`'s events in one window, or with `escalations` every run's escalation events (`project`'s only when
    given, as typed), with the machine-wide head. `None` means "not given": `after_seq` pages forward from a `gseq`,
    `limit` keeps at most that many, `tail` keeps the run's last ones, `before_seq` pages backwards."""

    run_id: str | None
    escalations: bool
    project: Path | None
    after_seq: int | None
    limit: int | None
    tail: int | None
    before_seq: int | None
```

Append to `unlit/modules/runstore/contract/results.py`:

```python


@dataclass(frozen=True)
class EventsShown:
    """The `events` payload: `events` (one line per event, ascending by `gseq`) and `head`, the machine-wide head."""

    data: dict[str, object]


@dataclass(frozen=True)
class EventsRefused:
    """`events` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


EventsResult = EventsShown | EventsRefused
```

Replace `unlit/modules/runstore/contract/__init__.py` with:

```python
from unlit.modules.runstore.contract.commands import ListRuns, ShowEvents, ShowStatus
from unlit.modules.runstore.contract.results import (
    EventsRefused,
    EventsResult,
    EventsShown,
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
    "ShowEvents",
    "EventsShown",
    "EventsRefused",
    "EventsResult",
]
```

- [ ] **Step 8: Create the port**

Create `unlit/modules/runstore/application/ports/events_reader.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runstore.domain.events_read import EventsRead


class EventsReader(Protocol):
    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        """`run_id`'s events in one window, ascending by `seq`, with the machine-wide head, read in one snapshot of the
        run database whose first read is the head, so no row is above it.

        The flags are already checked. `tail` given keeps the run's last `tail` events; else `before_seq` given keeps
        the nearest `limit` below it (all with no `limit`); else the first `limit` above `after_seq` (0 when `None`). A
        run no event and no `runs` row knows raises `UnknownRunError`; a known run with no event in the window is an
        empty read. Writes nothing.
        """
        ...

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        """Every run's escalation events, or only the resolved folder `project`'s, the first `limit` above `after_seq`
        (0 when `None`), ascending by `seq`, with the machine-wide head, read in one snapshot whose first read is the
        head. A `project` with no `projects` row is an empty read. Writes nothing.
        """
        ...
```

- [ ] **Step 9: Create the service**

Create `unlit/modules/runstore/application/services/events_service.py`:

```python
from pathlib import Path

from unlit.modules.runstore.application.logic.events import check_events_request, events_payload
from unlit.modules.runstore.application.ports.events_reader import EventsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders


class EventsService:
    def __init__(self, reader: EventsReader, folders: RepoFolders) -> None:
        self._reader = reader
        self._folders = folders

    def events(
        self,
        run_id: str | None,
        escalations: bool,
        project: Path | None,
        after_seq: int | None,
        limit: int | None,
        tail: int | None,
        before_seq: int | None,
    ) -> dict[str, object]:
        """The `events` payload: `run_id`'s events in one window, or with `escalations` every run's escalations (or the
        folder `project` names), and the machine-wide `head`.

        `check_events_request`'s `CliError` is raised before anything is asked. With `escalations`, `project` is located
        (`~` expanded, made absolute, symlinks and `..` collapsed) and read whether or not a folder is there. Otherwise
        no folder is asked: a run is found by id alone.
        """
        check_events_request(run_id, escalations, project, after_seq, limit, tail, before_seq)
        if escalations:
            located = None if project is None else self._folders.locate(project)[0]
            return events_payload(self._reader.read_escalations(located, after_seq, limit))
        return events_payload(self._reader.read_run(run_id, after_seq, limit, tail, before_seq))
```

- [ ] **Step 10: Add the controller method**

Replace `unlit/modules/runstore/application/controller.py` with:

```python
from unlit.modules.runstore.application.services.events_service import EventsService
from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.contract import (
    EventsRefused,
    EventsResult,
    EventsShown,
    ListRuns,
    RunsRefused,
    RunsResult,
    RunsShown,
    ShowEvents,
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
    def __init__(self, status: StatusService, runs: RunsService, events: EventsService) -> None:
        self._status = status
        self._runs = runs
        self._events = events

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

    def events(self, cmd: ShowEvents) -> EventsResult:
        try:
            data = self._events.events(
                cmd.run_id, cmd.escalations, cmd.project, cmd.after_seq, cmd.limit, cmd.tail, cmd.before_seq
            )
        except _REFUSED as error:
            return EventsRefused(kind=type(error).__name__, message=str(error))
        return EventsShown(data)
```

(`json.JSONDecodeError` and pydantic's `ValidationError` are both `ValueError`s, so `_REFUSED` already covers them.)

- [ ] **Step 11: Wire `_runstore` in `bootstrap/app.py`**

In `unlit/bootstrap/app.py`, add these imports in sorted position:

```python
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.application.services.events_service import EventsService
```

In `_runstore`, after the `runs_reader = DbRunsReader(...)` block, add:

```python
    events_reader = DbEventsReader(
        database=database,
        queries=queries,
        events=events,
        projects=projects,
    )
```

After the `runs_service = RunsService(...)` block, add:

```python
    events_service = EventsService(
        reader=events_reader,
        folders=folders,
    )
```

and replace the `return` line with:

```python
    return RunstoreController(status=status_service, runs=runs_service, events=events_service), run_store
```

- [ ] **Step 12: Run the use-case and adapter tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runstore/ tests/acceptance/`
Expected: all PASS. The existing `test_status.py` and `test_runs.py` still pass through the new `helpers.controller`.

- [ ] **Step 13: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check` reports `FakeEventsReader` missing or misnamed, the class must be `FakeEventsReader` in `tests/fakes/`. If it reports something about `dict[str, object]` in `contract/` or `Path | None` in the port, stop and report it: `RunsShown` and `RunsReader` already use both. Do not work around it.

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/runstore/adapters/db_events_reader.py unlit/modules/runstore/application/ports/events_reader.py \
  unlit/modules/runstore/application/services/events_service.py unlit/modules/runstore/application/controller.py \
  unlit/modules/runstore/contract/ unlit/bootstrap/app.py tests/fakes/fake_events_reader.py tests/fakes/fake_repo_folders.py \
  tests/modules/runstore/application/helpers.py tests/modules/runstore/application/test_events.py \
  tests/modules/runstore/adapters/test_db_events_reader.py
git commit -m "runstore: the events use case: DbEventsReader in one snapshot, EventsService, RunstoreController.events, contract, port and wiring (957604eb)"
```

---

### Task 4: the command, its registration and the acceptance proof (B6, B7's `_cli`, B8)

**Files:**
- Create: `unlit/cli/commands/events.py`
- Modify: `unlit/bootstrap/app.py` (`_cli`, and the import block)
- Modify: `tests/cli/conftest.py`
- Test: `tests/cli/commands/test_events.py` (`C`)
- Test: `tests/acceptance/test_events.py` (`X`)

**Interfaces:**
- Consumes: `runstore_controller(ctx)` (`unlit/cli/dependencies.py`), `engine_show(data, *, pretty)`, `engine_fail(kind, message, *, pretty)` (`unlit/cli/terminal.py`), `ShowEvents`, `EventsShown`, `EventsRefused` (Task 3).
- Produces: `unlit.cli.commands.events.events` (the command function) and `register(cli: typer.Typer) -> None`.

Before creating `unlit/cli/commands/events.py`, run `uv run xarch where unlit/cli/commands/events.py`.

- [ ] **Step 1: Write the failing rendering tests**

Create `tests/cli/commands/test_events.py`:

```python
from unittest.mock import Mock

import pytest

from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents


def _echo(cmd: ShowEvents) -> EventsShown:
    return EventsShown({
        "run_id": cmd.run_id, "escalations": cmd.escalations, "project": cmd.project, "after_seq": cmd.after_seq,
        "limit": cmd.limit, "tail": cmd.tail, "before_seq": cmd.before_seq,
    })


def _refused(cmd: ShowEvents) -> EventsRefused:
    return EventsRefused("CliError", "--tail cannot be combined with --limit")


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(
        _echo, ["events", "run-a"], 0,
        '{"data":{"after_seq":null,"before_seq":null,"escalations":false,"limit":null,"project":null,"run_id":"run-a",'
        '"tail":null},"ok":true}\n',
        id="shown",
    ),
    pytest.param(
        _echo, ["events", "run-a", "--pretty"], 0,
        '{\n  "data": {\n    "after_seq": null,\n    "before_seq": null,\n    "escalations": false,\n    "limit": null,\n'
        '    "project": null,\n    "run_id": "run-a",\n    "tail": null\n  },\n  "ok": true\n}\n',
        id="shown-pretty",
    ),
    pytest.param(
        _refused, ["events", "run-a", "--tail", "5", "--limit", "2"], 3,
        '{"error":{"message":"--tail cannot be combined with --limit","type":"CliError"},"ok":false}\n',
        id="refused",
    ),
    pytest.param(
        _refused, ["events", "run-a", "--tail", "5", "--limit", "2", "--pretty"], 3,
        '{\n  "error": {\n    "message": "--tail cannot be combined with --limit",\n    "type": "CliError"\n  },\n'
        '  "ok": false\n}\n',
        id="refused-pretty",
    ),
    pytest.param(
        _echo, ["events", "run-a", "--after-seq", "0", "--limit", "2", "--tail", "3", "--before-seq", "4"], 0,
        '{"data":{"after_seq":0,"before_seq":4,"escalations":false,"limit":2,"project":null,"run_id":"run-a","tail":3},'
        '"ok":true}\n',
        id="run-and-options-reach-the-controller",
    ),
    pytest.param(
        _echo, ["events", "--escalations", "--project", "~/x", "--after-seq", "5", "--limit", "1"], 0,
        '{"data":{"after_seq":5,"before_seq":null,"escalations":true,"limit":1,"project":"~/x","run_id":null,"tail":null},'
        '"ok":true}\n',
        id="escalations-and-project-reach-the-controller",
    ),
])
def test_events_renders_the_controllers_answer(client, answer, args, code, printed):
    result = client(runstore=Mock(events=answer))(args)
    assert (result.exit_code, result.stdout) == (code, printed)


@pytest.mark.parametrize("args", [
    pytest.param(["events", "run-a", "--limit", "many"], id="limit"),
    pytest.param(["events", "run-a", "--after-seq", "x"], id="after-seq"),
    pytest.param(["events", "run-a", "--repo-dir", "."], id="repo-dir-is-no-option"),
])
def test_a_usage_error_never_reaches_the_controller(client, args):
    runstore = Mock()
    result = client(runstore=runstore)(args)
    assert (result.exit_code, runstore.events.called) == (2, False)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/cli/commands/test_events.py`
Expected: FAIL. The `events` command is not registered, so typer exits 2 with "No such command 'events'", and the rendering rows fail their `(exit_code, stdout)` comparison.

- [ ] **Step 3: Create the command**

Create `unlit/cli/commands/events.py`:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents


def events(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(None, metavar="RUN", help="The run whose events are read."),
    escalations: bool = typer.Option(
        False,
        "--escalations",
        help="List every run's escalation events (a run_upsert whose status is"
        " escalated) instead of one run's. Not with RUN, --tail or --before-seq.",
    ),
    project: Path | None = typer.Option(
        None,
        "--project",
        help="With --escalations, list only this repository's escalations. A path"
        " that never ran is an empty page.",
    ),
    after_seq: int | None = typer.Option(
        None,
        "--after-seq",
        help="List events with a gseq above this (0 or more). To page forward,"
        " pass the last gseq of the previous page.",
    ),
    limit: int | None = typer.Option(None, "--limit", help="List at most this many events (at least 1)."),
    tail: int | None = typer.Option(
        None,
        "--tail",
        help="List the run's last N events (at least 1). Not with --after-seq,"
        " --before-seq or --limit.",
    ),
    before_seq: int | None = typer.Option(
        None,
        "--before-seq",
        help="List events with a gseq below this (at least 1), the nearest --limit of"
        " them. To page backwards, pass the first gseq of the previous page. Not"
        " with --after-seq or --tail.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """List one run's events, or every run's escalations, in gseq order, with
    the machine-wide head.

    The run is found by id alone, whichever repository recorded it. Pass the
    last gseq as --after-seq to read the next page, or the first gseq as
    --before-seq (with --limit) to read the previous one; --tail N reads the
    last N. --escalations, given instead of RUN, lists the escalation events
    of every run (or of one --project), paged forward the same way with
    --after-seq and --limit.
    """
    match runstore_controller(ctx).events(ShowEvents(run_id, escalations, project, after_seq, limit, tail, before_seq)):
        case EventsShown(data):
            engine_show(data, pretty=pretty)
        case EventsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `events` to `cli` as a top-level command."""
    cli.command()(events)
```

- [ ] **Step 4: Register the command in the test client and the app**

In `tests/cli/conftest.py`, add `from unlit.cli.commands import events as events_commands` to the imports, in sorted position after `documents`. Add `events_commands.register(cli)` on the line after `runs_commands.register(cli)`.

In `unlit/bootstrap/app.py`, add `from unlit.cli.commands import events as events_commands` to the imports, in sorted position after `documents`. In `_cli()`, add `events_commands.register(cli)` on the line after `runs_commands.register(cli)`.

- [ ] **Step 5: Run the rendering tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/cli/commands/test_events.py`
Expected: all PASS.

- [ ] **Step 6: Write the acceptance tests**

Create `tests/acceptance/test_events.py`:

```python
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

UNKNOWN = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"

EMPTY_UNKNOWN = "run '' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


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
    return {"ok": True, "data": {"events": [], "head": 0}}


def _refused(kind: str, message: str) -> dict[str, object]:
    return {"ok": False, "error": {"type": kind, "message": message}}


def _snapshot(folder: Path) -> dict[Path, bytes]:
    """Every file under `folder` with its bytes, but SQLite's `-wal` and `-shm` files; `{}` when `folder` is missing."""
    if not folder.exists():
        return {}
    return {path: path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and not path.name.endswith(("-wal", "-shm"))}


@pytest.mark.parametrize("prepare, cwd, args, pretty, code, expected", [
    pytest.param(_nothing, None, lambda t: ["events", "run-x"], False, 3, lambda t: _refused("UnknownRunError", UNKNOWN),
                 id="unknown-run-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--tail", "2"], False, 3,
                 lambda t: _refused("UnknownRunError", UNKNOWN), id="unknown-run-tail-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", ""], False, 3, lambda t: _refused("UnknownRunError", EMPTY_UNKNOWN),
                 id="empty-run-id"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations"], False, 0, _empty, id="escalations-no-database"),
    pytest.param(_repo, None, lambda t: ["events", "--escalations", "--project", str(t / "repo")], False, 0, _empty,
                 id="escalations-project-no-database"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations", "--project", str(t / "missing")], False, 0, _empty,
                 id="escalations-missing-project"),
    pytest.param(_nothing, None, lambda t: ["events"], False, 3,
                 lambda t: _refused("CliError", "RUN is required unless --escalations is given"), id="cli-error-form"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--limit", "0"], False, 3,
                 lambda t: _refused("CliError", "--limit must be at least 1, got 0"), id="cli-error-value"),
    pytest.param(_nothing, None, lambda t: ["events", "run-x", "--tail", "5", "--after-seq", "0"], False, 3,
                 lambda t: _refused("CliError", "--tail cannot be combined with --after-seq"), id="cli-error-combination"),
    pytest.param(_nothing, "elsewhere", lambda t: ["events", "--escalations", "--after-seq", "0"], False, 0, _empty,
                 id="ignores-the-working-folder"),
    pytest.param(_nothing, None, lambda t: ["events", "--escalations", "--pretty"], True, 0, _empty, id="pretty"),
    pytest.param(
        _newer_runs_db, None, lambda t: ["events", "--escalations"], False, 3,
        lambda t: _refused(
            "StoreSchemaError",
            f"{t / 'data' / 'unlit' / 'runs.db'} has schema version 1000, but this unlit only knows schema version 1: this"
            " unlit is older than the database. Upgrade unlit; nothing has been changed",
        ),
        id="newer-runs-db",
    ),
])
def test_events(client, settings, tmp_path, monkeypatch, prepare, cwd, args, pretty, code, expected):
    prepare(tmp_path)
    if cwd is not None:
        (tmp_path / cwd).mkdir()
        monkeypatch.chdir(tmp_path / cwd)
    before = _snapshot(settings.data_dir)
    result = client(args(tmp_path))
    document = expected(tmp_path)
    printed = json.dumps(document, indent=2, sort_keys=True) if pretty else json.dumps(document, separators=(",", ":"), sort_keys=True)
    assert (result.exit_code, result.stdout) == (code, printed + "\n")
    assert set(json.loads(result.stdout)) == ({"ok", "data"} if code == 0 else {"ok", "error"})
    assert (_snapshot(settings.data_dir), (settings.data_dir / "unlit.db").exists()) == (before, False)


@pytest.mark.parametrize("args", [
    pytest.param(["events", "run-x", "--repo-dir", "."], id="repo-dir-is-no-option"),
    pytest.param(["events", "run-x", "--limit", "x"], id="limit-not-an-integer"),
])
def test_events_usage_errors(client, settings, args):
    before = _snapshot(settings.data_dir)
    result = client(args)
    assert (result.exit_code, _snapshot(settings.data_dir)) == (2, before)


HELP = (
    "List one run's events, or every run's escalations, in gseq order, with the machine-wide head.",
    "The run is found by id alone, whichever repository recorded it.",
    "--before-seq (with --limit) to read the previous one; --tail N reads the last N.",
    "The run whose events are read.",
    "instead of one run's. Not with RUN, --tail or --before-seq.",
    "A path that never ran is an empty page.",
    "List events with a gseq above this (0 or more). To page forward, pass the last gseq of the previous page.",
    "List at most this many events (at least 1).",
    "List the run's last N events (at least 1). Not with --after-seq, --before-seq or --limit.",
    "To page backwards, pass the first gseq of the previous page. Not with --after-seq or --tail.",
    "Indent the JSON envelope.",
    "RUN",
)


def _flat(text: str) -> str:
    """`text` with the help's box characters removed and every run of white space one space, so wrapped lines read as
    one sentence."""
    return " ".join(re.sub(r"[│╭╮╰╯─]", " ", text).split())


def test_events_help_is_am_s(client):
    own, root = _flat(client(["events", "--help"]).stdout), _flat(client(["--help"]).stdout)
    assert [phrase for phrase in HELP if phrase not in own] == []
    assert (re.search(r"\bevents\b", root) is not None, re.search(r"\bam\b|agent-manager", own + " " + root)) == (True, None)
```

- [ ] **Step 7: Run the acceptance tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/acceptance/test_events.py`
Expected: all PASS. These tests come after the command already exists, so this step is their first run. To see RED once, comment out `events_commands.register(cli)` in `_cli()` and run them: every row fails with exit code 2. Then restore the line.

The help rows can fail only because rich wrapped a phrase across a box border that `_flat` does not strip. In that case, print `_flat(...)` and shorten the phrase to a fragment that appears whole. Never change the help text itself.

- [ ] **Step 8: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/cli/commands/events.py unlit/bootstrap/app.py tests/cli/conftest.py tests/cli/commands/test_events.py \
  tests/acceptance/test_events.py
git commit -m "events: the command, am's argument, options and envelope, registered beside runs (957604eb)"
```

---

### Task 5: the test maps and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md`
- Modify: `docs/project/engine-test-map/test_cli_read_only.md`
- Modify: `docs/project/engine-test-map/test_events.md`
- Modify: `docs/project/engine-test-map/test_queries.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1-4, exactly as written there.
- Produces: no code.

- [ ] **Step 1: Confirm what is to be replaced**

Run: `grep -n 'card 03.2.5.4' docs/project/engine-test-map/*.md`
Expected: 43 rows in `test_cli.md` (`:5934` … `:6835`), plus `:12434`, `:15597` and `:15788`, and 2 rows in `test_cli_read_only.md`.

- [ ] **Step 2: `test_cli.md` — findings**

After Finding 14 in `## Findings`, add:

```markdown
15. `events`' unknown-run text names `unlit runs --all-projects` where `am` named `agent-manager runs --all-projects`
    (design §5) (`RE::test_an_unknown_run_is_refused`). None, by design.
16. `--project`'s `~` is expanded and the path resolved by `RepoFolders.locate` in `EventsService`, where `am` expanded it
    in `escalations_for` and resolved it in `lookup`; `lookup` resolves again, which changes nothing. A missing path or a
    file is never refused (`IE::test_events` rows `escalations-project-resolved`, `escalations-project-not-a-folder`).
    None, by design.
17. All of `events`' checks run in `EventsService`, before any port is called, in `am`'s order (`check_events_request`);
    `am` ran the value and form checks in the command and the combination checks in `events_for`, with no read between
    them, so the order seen is the same (`LE::test_check_events_request_refuses_in_am_s_order`). None, by design.
18. No acceptance test lists a recorded event through the real wiring, because no command writes `runs.db` until
    milestone 5. `XE::test_events` proves the wiring on the empty and refusal paths, and `RE` and `IE` prove the
    listing. Story S6's outside proof closes it, as it closes Findings 7 and 14.
```

- [ ] **Step 3: `test_cli.md` — where each name went**

Append these rows to the `## Where each name went` table:

```markdown
| `_event_line` | `event_line` in `application/logic/events.py` |
| `_check_event_values`, `_check_events_form`, `events_for`'s combination checks | `check_events_request` in `application/logic/events.py` |
| `events_for`, `escalations_for`, `_refuse_unknown_run` | `EventsService.events` + `DbEventsReader.read_run` / `read_escalations` + `events_payload` |
| `unknown_run` | `UnknownRunError(run_id, None)` (existing) |
| `HANDLED` (for `events`) | `RunstoreController.events`'s refused errors |
| `events` (the command) | `unlit/cli/commands/events.py` |
```

- [ ] **Step 4: `test_cli.md` — abbreviations**

At the end of the `## Tests` abbreviation paragraph (after `` `XR` is `tests/acceptance/test_runs.py`. ``), add:

```markdown
For `events`: `LE` is `tests/modules/runstore/application/logic/test_events.py`; `RE` is
`tests/modules/runstore/adapters/test_db_events_reader.py`; `IE` is `tests/modules/runstore/application/test_events.py`;
`CE` is `tests/cli/commands/test_events.py`; `XE` is `tests/acceptance/test_events.py`.
```

- [ ] **Step 5: `test_cli.md` — replace the 43 rows**

Replace the 43 rows (from `test_events_returns_the_runs_lines_in_gseq_order_with_head:5934` to `test_events_escalations_help_texts:6835`), in place, with:

```markdown
| `test_events_returns_the_runs_lines_in_gseq_order_with_head:5934` | reshaped | `RE::test_a_runs_lines_in_gseq_order_with_head` | only the run's rows, ascending; `head` the machine-wide last `seq` (another run's) |
| `test_events_line_is_the_journal_line_plus_gseq:5965` | reshaped | `LE::test_an_event_line_is_the_journal_line_plus_gseq` | rows `node-with-coordinates`, `lease-without-coordinates`; without a database |
| `test_events_includes_every_event_kind:5984` | reshaped | `RE::test_a_runs_lines_in_gseq_order_with_head` | the ten kinds planted, every one listed |
| `test_events_after_seq_and_limit_page_forward_without_gap_or_repeat:5993` | reshaped | `RE::test_the_forward_window` | rows `pages-without-gap-or-repeat`, `after-seq-mid`, `limit` |
| `test_events_after_seq_beyond_head_is_an_empty_page:6018` | reshaped | `RE::test_the_forward_window` | rows `after-seq-at-head`, `after-seq-beyond-head` |
| `test_events_of_a_known_run_without_events_is_an_empty_page:6030` | reshaped | `RE::test_a_known_run_without_events_is_an_empty_page` | row `forward` |
| `test_events_of_a_run_known_only_by_events_is_listed:6051` | moved | `RE::test_a_run_known_only_by_events_is_listed` | |
| `test_events_unknown_run_refuses:6062` | reshaped | `RE::test_an_unknown_run_is_refused`, `IE::test_events` | row `forward` (the text names `unlit`, Finding 15); row `unknown-run` |
| `test_events_rejects_limit_below_one_before_opening_the_db:6079` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events`, `XE::test_events` | rows `limit-zero`, `limit-negative`; row `cli-error-before-reading` (the fake reader records no call: `am`'s `_refuse_to_open_the_db`); row `cli-error-value` |
| `test_events_rejects_negative_after_seq_before_opening_the_db:6091` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | row `after-seq-negative`; row `cli-error-before-reading` |
| `test_events_never_shows_an_event_after_head:6111` | reshaped | `RE::test_nothing_committed_after_the_head_is_seen` | row `forward`; `am`'s monkeypatched spy is a `DbEvents` subclass handed to the reader |
| `test_events_unknown_run_check_is_inside_the_snapshot:6147` | reshaped | `RE::test_the_run_check_is_inside_the_snapshot`, `RE::test_one_connection_and_every_read_inside_its_transaction` | the spy is a `DbEvents` subclass; `run_known` shares the snapshot's connection |
| `test_events_ignores_the_working_directory:6181` | reshaped | `XE::test_events`, `XE::test_events_usage_errors` | row `ignores-the-working-folder`; row `repo-dir-is-no-option` |
| `test_events_pretty_indents_the_same_envelope:6203` | reshaped | `XE::test_events`, `CE::test_events_renders_the_controllers_answer` | row `pretty`; rows `shown-pretty`, `refused-pretty` |
| `test_events_tail_is_the_runs_last_lines_ascending:6234` | reshaped | `RE::test_the_tail_window` | row `last-n-ascending` |
| `test_events_tail_larger_than_the_run_is_all_of_it_and_one_is_the_last:6250` | reshaped | `RE::test_the_tail_window` | rows `larger-than-the-run`, `one-is-the-last` |
| `test_events_before_seq_is_every_earlier_line_strictly:6259` | reshaped | `RE::test_the_backward_window` | row `every-earlier-strictly` |
| `test_events_before_seq_with_limit_is_the_nearest_k_before_it:6270` | reshaped | `RE::test_the_backward_window` | row `nearest-k` |
| `test_events_before_seq_at_another_runs_gseq_is_a_boundary_like_any_other:6282` | reshaped | `RE::test_the_backward_window` | row `at-another-runs-gseq` |
| `test_events_tail_then_before_seq_pages_backwards_without_gap_or_repeat:6294` | reshaped | `RE::test_the_backward_window` | row `tail-then-before-pages-back` |
| `test_events_before_seq_one_is_empty_and_above_head_is_everything:6318` | reshaped | `RE::test_the_backward_window` | rows `before-seq-one-is-empty`, `above-head-is-everything` |
| `test_events_tail_and_before_seq_of_an_unknown_run_refuse:6335` | reshaped | `RE::test_an_unknown_run_is_refused`, `XE::test_events` | rows `tail`, `before-seq`; row `unknown-run-tail-no-database` |
| `test_events_tail_and_before_seq_of_a_run_without_events_are_empty_pages:6345` | reshaped | `RE::test_a_known_run_without_events_is_an_empty_page` | rows `tail`, `before-seq` |
| `test_events_tail_never_shows_an_event_after_head:6366` | reshaped | `RE::test_nothing_committed_after_the_head_is_seen` | row `tail` |
| `test_events_tail_and_before_seq_help_texts:6403` | reshaped | `XE::test_events_help_is_am_s` | read from `unlit events --help`: both help texts, the docstring's `--before-seq` and `--tail N`; `after_seq`'s `None` default by `CE::test_events_renders_the_controllers_answer` row `shown` |
| `test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db:6429` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | rows `tail-zero`, `tail-negative`, `before-seq-zero`, `before-seq-negative`; row `cli-error-before-reading` |
| `test_events_rejects_conflicting_paging_flags_before_opening_the_db:6462` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events`, `XE::test_events` | rows `tail-after-seq`, `tail-after-seq-zero`, `tail-before-seq`, `tail-limit`, `before-after`, `before-after-zero`, `all-four`; row `cli-error-before-reading`; row `cli-error-combination` |
| `test_events_value_checks_come_before_combination_checks:6484` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order` | rows `order-tail-zero-with-limit`, `order-before-zero-with-after`, `order-limit-zero-with-tail`, `order-after-negative-with-tail-zero` |
| `test_events_before_seq_with_limit_alone_is_accepted:6496` | reshaped | `LE::test_check_events_request_accepts`, `RE::test_the_backward_window` | rows `before-seq-with-limit`, `after-seq-zero-alone`; row `with-limit-alone` |
| `test_escalations_for_lists_every_runs_escalations_in_gseq_order:6559` | reshaped | `RE::test_escalations_of_every_run_in_gseq_order` | only escalated `run_upsert`s, of both projects, ascending, with the machine-wide `head` |
| `test_escalations_for_pages_forward_by_gseq:6586` | reshaped | `RE::test_escalations_page_forward` | row `by-last-gseq` |
| `test_escalations_for_project_narrows_and_head_stays_machine_wide:6611` | reshaped | `RE::test_escalations_of_one_project` | rows `narrows-head-machine-wide`, `the-other-project` |
| `test_escalations_for_project_matches_every_spelling_of_the_directory:6624` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events` | rows `dotdot-spelling`, `symlink-spelling`; row `escalations-project-resolved` (the `~` spelling, located in the service: Finding 16) |
| `test_escalations_for_an_unrecorded_project_is_an_empty_page:6645` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events` | rows `unrecorded-is-empty`, `missing-is-empty`, `a-file-is-empty`; row `escalations-project-not-a-folder` |
| `test_escalations_for_without_escalations_is_an_empty_page:6662` | reshaped | `RE::test_escalations_page_forward` | row `none-escalated-is-empty` |
| `test_escalations_for_after_head_is_an_empty_page:6673` | reshaped | `RE::test_escalations_page_forward` | row `after-head-is-empty` |
| `test_escalations_for_never_shows_an_escalation_after_head:6688` | reshaped | `RE::test_no_escalation_committed_after_the_head_is_seen` | the spy is a `DbEvents` subclass |
| `test_escalations_for_rejects_bad_values_before_opening_the_db:6733` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `IE::test_events` | rows `esc-limit-zero`, `esc-limit-negative`, `esc-after-seq-negative`, `esc-limit-zero-after-seq-negative`; row `cli-error-before-reading` |
| `test_events_escalations_through_the_cli_lists_every_runs_escalations:6745` | reshaped | `RE::test_escalations_of_every_run_in_gseq_order`, `IE::test_events`, `CE::test_events_renders_the_controllers_answer`, `XE::test_events` | the page; row `escalations` (the flags reach the reader); row `escalations-and-project-reach-the-controller`; row `escalations-no-database` (the wiring, empty: Finding 18) |
| `test_events_escalations_through_the_cli_pages_forward:6759` | reshaped | `RE::test_escalations_page_forward`, `IE::test_events`, `XE::test_events` | rows `by-last-gseq`, `after-head-is-empty`; row `escalations`; row `ignores-the-working-folder` (an explicit `--after-seq 0`) |
| `test_events_escalations_project_through_the_cli:6780` | reshaped | `RE::test_escalations_of_one_project`, `IE::test_events`, `XE::test_events` | rows `narrows-head-machine-wide`, `unrecorded-is-empty`; row `escalations-project-resolved` (`~`); rows `escalations-project-no-database`, `escalations-missing-project` |
| `test_events_refuses_a_bad_form_before_opening_the_db:6825` | reshaped | `LE::test_check_events_request_refuses_in_am_s_order`, `XE::test_events` | the fourteen `form-*` rows; row `cli-error-form` |
| `test_events_escalations_help_texts:6835` | reshaped | `XE::test_events_help_is_am_s`, `CE::test_events_renders_the_controllers_answer` | the `--escalations` and `--project` help texts and the docstring, from `--help`; `RUN`'s `None` default by row `escalations-and-project-reach-the-controller` |
```

- [ ] **Step 6: `test_cli.md` — the shared rows**

Change the note of `test_events_watch_and_export_serve_a_run_with_no_journal_file:12434` (verdict stays `left`) to:
``the `events` half: `RE::test_a_run_with_no_journal_file_is_served_from_the_database`; `export`: not brought over; `watch`: card 03.2.5.6``.

Change the note of `test_a_detached_card_run_prints_one_envelope_and_leaves_the_lease_to_the_child:15597` to:
``the listing it reads is `RR::test_a_projects_runs_newest_first_with_progress_and_project`'s; the detached run: milestone 5``.

Change the note of `test_a_failed_lease_pid_update_aborts_the_child_and_releases:15788` to: `` `run`: milestone 5 ``.

- [ ] **Step 7: `test_cli_read_only.md`**

Change its `Source:` line's card list from `Card `67137ec6`.` to
`` Cards `67137ec6`, `301fb10c`, `957604eb`. ``, but only if the line lists cards that way. If it lists one card, add the new one in the same style.

After its Finding 3, add:

```markdown
4. No acceptance test lists a recorded event through the real wiring; see [test_cli.md, Finding 18](test_cli.md#findings).
```

Replace its two rows:

```markdown
| `test_events_of_a_run_on_an_unknown_repo_refuses_and_creates_nothing:592` | reshaped | `RE::test_with_no_database_nothing_is_created`, `XE::test_events` | row `run`; row `unknown-run-no-database` |
| `test_events_escalations_on_an_unknown_repo_is_empty_and_creates_nothing:608` | reshaped | `RE::test_escalations_of_one_project`, `RE::test_with_no_database_nothing_is_created`, `XE::test_events` | row `unrecorded-is-empty` (the "beside another project's runs" half); rows `escalations`, `escalations-project`; rows `escalations-no-database`, `escalations-project-no-database` |
```

- [ ] **Step 8: `test_events.md` and `test_queries.md`**

Append to `## Added` in `test_events.md` (where `T` is `tests/modules/runstore/adapters/test_db_events.py`):

```markdown
- `T::test_the_reads_run_through_a_given_connection`: rows `read`, `read_last`, `read_escalations`; the rows from a given
  connection, which is left open and outside a transaction; the client's own file is never created (card `957604eb`).
```

Append to `## Added` in `test_queries.md`:

```markdown
- `Q::test_run_known_reads_through_a_given_connection`: rows `known-in-b`, `in-neither`; from a given connection, which
  is left open and outside a transaction; the client's own file is never created (card `957604eb`).
```

- [ ] **Step 9: `README.md`**

In the `## Milestone 2: the files mapped` table, change these rows to:

```markdown
| [test_events.md](test_events.md) | `tests/store/test_events.py` | `3a2200ef`, `957604eb` | 67 | 64 | 3 | 7 |
| [test_queries.md](test_queries.md) | `tests/store/test_queries.py` | `4f9f6e54`, `301fb10c`, `957604eb` | 27 | 22 | 5 | 19 |
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb` | 648 | 123 | 525 | 0 |
| [test_cli_read_only.md](test_cli_read_only.md) | `tests/test_cli_read_only.py` | `67137ec6`, `301fb10c`, `957604eb` | 32 | 23 | 9 | 0 |
```

Before writing the numbers, check them against the maps:

```bash
cd docs/project/engine-test-map
grep -c '^| `test_' test_cli.md; grep -c '| left |' test_cli.md
grep -c '^| `test_' test_cli_read_only.md; grep -c '| left |' test_cli_read_only.md
grep -c '^- `' test_events.md; grep -c '^- `' test_queries.md
```

Expected: 648 and 525; 32 and 9. The two `grep -c '^- '` counts are upper bounds; count the `## Added` bullets by eye. If any count differs from the table above, use the count from the map.

In `## Not yet brought over`, `Source files` table, the `2, runstore` row reads ``the read side of `cli.py` (`events`, `watch`, `logs`, `backup`)``; drop `events`, so it reads ``(`watch`, `logs`, `backup`)`` (the earlier cards dropped `status` and `runs` the same way).

After item 133 of `### Milestone 2 findings` (just before `## Not yet brought over`), add:

```markdown
**test_cli.md (card `957604eb`)**

134. `events`' unknown-run text names `unlit runs --all-projects`. None, by design.
    [test_cli.md, Finding 15](test_cli.md#findings)
135. `--project` is located by `RepoFolders.locate` in the service; a missing path or a file is never refused. None, by
    design. [test_cli.md, Finding 16](test_cli.md#findings)
136. `events`' checks all run in the service, in `am`'s order, before any port. None, by design.
    [test_cli.md, Finding 17](test_cli.md#findings)
137. No acceptance test lists a recorded event through the real wiring. Story S6.
    [test_cli.md, Finding 18](test_cli.md#findings)

**test_cli_read_only.md (card `957604eb`)**

138. As item 137. [test_cli_read_only.md, Finding 4](test_cli_read_only.md#findings)
```

- [ ] **Step 10: Verify nothing names the card as pending**

Run: `grep -n 'card 03.2.5.4' docs/project/engine-test-map/`
Expected: no output.

Run: `grep -c '| left |' docs/project/engine-test-map/test_cli.md`
Expected: `525`.

- [ ] **Step 11: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 12: Commit**

```bash
git add docs/project/engine-test-map/
git commit -m "Engine test map: events rows of test_cli.md and test_cli_read_only.md mapped; connection reads added (957604eb)"
```

---

## Self-review against the spec

- **B1** → Task 1 (`E` 1, `Q` 2), and the `DbEvents` and `RunQueries` class docstrings name the new methods.
- **B2** → Task 2: `check_events_request` with all 13 checks in order. `LE` covers each source row: `:6079`, `:6091`, `:6429`, the seven rows of `:6462`, the four of `:6484`, the fourteen of `:6825` and the four of `:6733`. The accepted forms are covered too.
- **B3** → Task 2: `EventsRead`, `event_line` (including the `ValidationError` it raises) and `events_payload`.
- **B4** → Task 3: `DbEventsReader` and `RE` 7-25, including `missing-is-empty` and `a-file-is-empty`.
- **B5** → Task 3: `EventsService`, the controller and the contract. `IE` 26 has every row the spec names, plus `run-asks-no-folder` (a raising `FakeRepoFolders`). The fake is `FakeEventsReader` (27).
- **B6** → Task 4: the command with `am`'s texts verbatim, and `CE` 28.
- **B7** → split across Task 3 (`_runstore`) and Task 4 (`_cli`), with the reason given above.
- **B8** → `XE` 29-30.
- **The maps** → Task 5.
- **Departures from the spec, with reasons:**
  - The `repo-dir-is-no-option` row of `XE` 29 lives in `XE::test_events_usage_errors`, because its output is not the JSON envelope the table asserts.
  - `ignores-the-working-folder` is a row of the table, with a `cwd` column.
  - `test_cli_read_only.md` gains a Finding 4 and README item 138, mirroring the `runs` card's Finding 3 and item 133.
- **Dry run:** the plan's code for Tasks 1-4 was applied to this worktree and then reverted before handing the plan over. With it applied, `uv run pytest -q` gave 5952 passed, `xarch check --strict` reported no violations, and `ruff check` was clean.
- **Placeholder scan:** every code step holds the code. The only "look and decide" steps are the map-count check (Task 5, Step 9) and the help-phrase fallback (Task 4, Step 7), and both name the exact command and the exact allowed change.
- **Type consistency:** these names and signatures are used the same way in the adapter, the port, the fake and the tests:
  - `read_run(run_id, after_seq, limit, tail, before_seq)` and `read_escalations(project, after_seq, limit)`
  - `EventsRead(head, rows)`
  - `ShowEvents` field order `(run_id, escalations, project, after_seq, limit, tail, before_seq)`, in the contract, the command, the controller and the service
  - `controller(..., events_reader=)` and `FakeRepoFolders(..., raises=)`
<!-- task-pipeline: validated -->
