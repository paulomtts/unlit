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
