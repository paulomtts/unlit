# 03.2.2.2 runstore: the events table — spec

Card `3a2200ef`, milestone 2 (`runstore`) of phase 03, the second subtask of story S2 (`86b34d2b`). Built on card
`0a1acfbb` (03.2.2.1, head `7cc6675`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

`am:store/events.py:1-298` comes over: the frozen row value `EventRow`, the row reader `_event_from_row`, and the ten
functions over the `events` table, `insert`, `read`, `read_last`, `read_escalations`, `head`, `run_ids`, `has_run`,
`read_run`, `journal_line` and `run_lines`. Each does what it does in `am`; only the layout changes:

- **`EventRow`** is a frozen value with no I/O: it goes to the runstore domain, `unlit/modules/runstore/domain/event_row.py`.
  `journal_line(event)` is a pure mapping from one `EventRow` to one `JournalLine`, and `domain/` holds classes only
  (`parts.domain.holds`), so it becomes the method `EventRow.journal_line()`, as `ts_text` became
  `JournalLine.ts_text` (`docs/project/engine-test-map/test_journal.md`, Finding 7).
- **The SQL** becomes a runstore adapter, the class `DbEvents` in `unlit/modules/runstore/adapters/db_events.py`, one
  method per `am` function. An adapter must import an `infra/` client (`parts.adapters.imports.must`; probed: a
  `DbEvents` holding a bare `sqlite3.Connection` fails `xarch check` with that rule), and adapters hold classes
  (`parts.adapters.holds`). So `DbEvents` takes the `SqliteClient` and works on the calling thread's connection, as
  `DbProjects` (`unlit/modules/runstore/adapters/db_projects.py`) already does: inside the caller's `connect()` block
  every method uses the caller's open connection and joins its transaction, which is the story's "every function over
  an open connection" (card `86b34d2b`). `_event_from_row` stays a private function of that file (domain may not
  import `sqlite3`).

The `events` DDL, its two indexes and its two append-only triggers stay as card 03.2.1.2 wrote them
(`unlit/infra/sql/tables/events.py`, applied by `RunsDatabase`'s `SCHEMA`). Nothing in `unlit/infra/` changes.

The card creates `docs/project/engine-test-map/test_events.md` for the 67 test functions of
`am:tests/store/test_events.py` and adds its row and findings to `docs/project/engine-test-map/README.md`.

## Inherited constraints

| Constraint | Source |
|---|---|
| The event line and its ten kinds are a frozen contract: an event's `run_seq` is its journal line's `seq`, its `kind` the line's `event` | design l. 66-68; card |
| `runstore` takes `store/*` except `legacy`; `migrate` and `export` are not brought over | design l. 100-101, 144; card |
| `pydantic` only in runstore's `domain/`, not its `adapters/` | design l. 57-59, 152-154; profile `checks.pydantic-only-in-engine-domains`, `parts.adapters.imports.libraries` |
| Pure code to `domain/`; code that touches the outside to `adapters/`, which imports an `infra/` client | design l. 138-140; card; `xarch where`; `parts.adapters.imports.must` |
| A move may change layout, never behaviour | design l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes | design l. 112-116; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | design l. 60; card |
| A port lands only in the card whose own code first uses it: no application code uses `DbEvents` here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion | design l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design l. 186-191; card |
| `tests/scenario/` is frozen | design l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

## Placement (verified with `uv run xarch where`, and by probe)

| What | Goes to | Why |
|---|---|---|
| `EventRow` (`am:15-34`) | `unlit/modules/runstore/domain/event_row.py` | a value, no database, no clock (domain litmus). Probed: `xarch check --strict` raises no twins finding against `JournalLine` |
| `journal_line` (`am:255-270`) | `EventRow.journal_line(self) -> JournalLine` | a pure mapping of one value; `domain/` holds classes only |
| `_event_from_row` (`am:37-52`) | private function `_event_from_row` in `adapters/db_events.py` | reads a `sqlite3.Row`; domain may not use `sqlite3` |
| `insert` … `run_lines` (`am:55-298` but `journal_line`) | `DbEvents` methods in `unlit/modules/runstore/adapters/db_events.py` | SQL against a real system: an adapter; named `<System><Thing>` like `DbProjects` |

Tests: `tests/modules/runstore/domain/test_event_row.py` (unit), `tests/modules/runstore/adapters/test_db_events.py`
(unit), and rows added to the existing `tests/modules/runstore/adapters/test_runs_database.py` (unit). Nothing goes to
`application/`, `contract/`, `domain/published.py`, `kernel/` or `bootstrap/`. `RunsDatabase`, `DbProjects`,
`JournalFile`, `SqliteClient` and `domain/journal.py` are not changed.

## Behaviour

### B1. `EventRow`, `unlit/modules/runstore/domain/event_row.py`

`@dataclass(frozen=True) class EventRow` with exactly these fields, in this order: `seq: int`, `project_id: int`,
`run_id: str`, `run_seq: int`, `ts: str`, `kind: str`, `story_id: str | None`, `card_id: str | None`,
`phase: str | None`, `attempt: int | None`, `schema: int`, `payload: dict[str, Any]`, `source: str`. No defaults.
Docstring: "One row of `events`. `ts` is the text it was stored with; `payload` is the decoded JSON object."
Assigning a field raises `dataclasses.FrozenInstanceError`. Two rows with equal fields are equal.

`journal_line(self) -> JournalLine`: `JournalLine(seq=self.run_seq, ts=self.ts, run_id=self.run_id, event=self.kind,
story=self.story_id, card=self.card_id, phase=self.phase, attempt=self.attempt, payload=self.payload)`. The row's
`seq`, `project_id`, `schema` and `source` are not on the line. A field `JournalLine` refuses raises
`pydantic.ValidationError` unwrapped: a `kind` outside `EventKind`, a `run_seq` of 0 or below, an empty `run_id`, a
`ts` that is no timestamp. Docstring: `am:256-259`'s contract.

### B2. `DbEvents`, `unlit/modules/runstore/adapters/db_events.py`

`DbEvents(store: SqliteClient)`. Every method runs inside `with self._store.connect() as connection:`, so it uses the
calling thread's connection; inside the caller's `connect()` block it joins the caller's transaction. No method
commits, rolls back, or runs `BEGIN`. A method called outside any caller's block opens the outermost block itself, so
the client rolls back any write when it returns (the same as `DbProjects`, `test_projects.md` Finding 2). Every method
returns rows through `_event_from_row`: each column by name, `payload` through `json.loads`.

| Method | Behaviour (`am` lines) |
|---|---|
| `insert(self, *, project_id: int, run_id: str, ts: str, kind: str, payload: Mapping[str, Any], source: str, story_id: str \| None = None, card_id: str \| None = None, phase: str \| None = None, attempt: int \| None = None, schema: int = 1, run_seq: int \| None = None) -> EventRow` | `am:55-110`. `text = json.dumps(dict(payload), sort_keys=True)` **before** the connection is asked for, so an unserialisable payload raises `TypeError` and runs no SQL. `run_seq=None` → `SELECT COALESCE(MAX(run_seq), 0) + 1 FROM events WHERE run_id = ?` on the same connection; an explicit `run_seq` is stored as given. One `INSERT` of the twelve columns (`seq` from `AUTOINCREMENT`), then `SELECT * FROM events WHERE seq = <lastrowid>`, returned as an `EventRow`. `ts` is stored verbatim. `sqlite3.IntegrityError` (NOT NULL, CHECK on `source`, UNIQUE `(run_id, run_seq)`, and FOREIGN KEY, see Calls flagged 2) propagates unchanged. |
| `read(self, *, after_seq: int = 0, limit: int \| None = None, run_id: str \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:113-141`. `limit` below 1 → `ValueError(f"limit must be at least 1, got {limit}")` before any SQL. Rows with `seq > after_seq`, ANDed with `run_id = ?` and `project_id = ?` when given, `ORDER BY seq`, `LIMIT ?` when `limit` is given. A negative `after_seq` reads every row. |
| `read_last(self, *, limit: int \| None = None, before_seq: int \| None = None, run_id: str \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:144-182`. Same `ValueError`. `seq < before_seq` when given, the filters ANDed, `ORDER BY seq DESC LIMIT ?`, then reversed: the `limit` newest matching rows, returned ascending. `before_seq` of 1 or less → `[]`. Filters narrow before the limit counts. |
| `read_escalations(self, *, after_seq: int = 0, limit: int \| None = None, project_id: int \| None = None) -> list[EventRow]` | `am:185-221`. Same `ValueError`. `seq > after_seq AND kind = 'run_upsert' AND CASE WHEN json_valid(payload) THEN json_extract(payload, '$.status') END = 'escalated'`, `project_id` ANDed when given, `ORDER BY seq`, `LIMIT ?`. Exact, case-sensitive, top-level string match; a payload that is not JSON is skipped, never an error; every matching row is returned (a run escalated twice yields two rows). The docstring keeps "This is the one definition of it." |
| `head(self) -> int` | `am:224-226`. `COALESCE(MAX(seq), 0)`. |
| `run_ids(self) -> list[str]` | `am:229-233`. `SELECT DISTINCT run_id … ORDER BY run_id`, every kind, every project. |
| `has_run(self, run_id: str) -> bool` | `am:236-242`. Whether one row of `run_id` exists, any kind, any project. |
| `read_run(self, run_id: str) -> list[EventRow]` | `am:245-252`. Every row of `run_id`, `ORDER BY run_seq` (not `seq`). |
| `run_lines(self, run_id: str) -> list[JournalLine]` | `am:273-298`. Rows of `run_id` whose `kind` is in `sorted(NODE_KINDS)` (bound as parameters), `ORDER BY run_seq`, each turned into `_event_from_row(row).journal_line()`. A payload that is not JSON raises `JournalError(f"event run_seq {row['run_seq']} of run {run_id!r} has a payload that is not JSON: {error}")` **from** the `json.JSONDecodeError`; a row `journal_line` refuses raises `pydantic.ValidationError` unwrapped. |

The reads write nothing and leave `connection.in_transaction` as they found it (false after a commit).

The class docstring states the shared contract (works on the calling thread's connection, joins the caller's
transaction, never commits; the table is append-only by its triggers). Method docstrings carry `am`'s contracts, with
`store.db` written as "the table's DDL" and `store_journal.NODE_KINDS` as `NODE_KINDS`. The `am` module docstring is
not carried (the repository's files have none). No text the code writes names `am`.

### Error paths, in one place

- `limit` below 1 on `read`, `read_last`, `read_escalations`: `ValueError("limit must be at least 1, got <limit>")`,
  no SQL run.
- An unserialisable payload: `TypeError` from `json.dumps`, no SQL run, no transaction opened.
- A constraint the table refuses: `sqlite3.IntegrityError`, unchanged.
- A non-JSON payload met by `run_lines`: `JournalError` naming the run and `run_seq`, from the decode error. Met by
  `read_escalations`: skipped. Met by `read`, `read_last`, `read_run` or by `insert`'s read-back: the
  `json.JSONDecodeError` raises unwrapped, as in `am` (no test needed; `am` has none).
- A row no `JournalLine` can hold, in `run_lines` or `EventRow.journal_line()`: `pydantic.ValidationError`.

## Tests

All unit tier (`xarch where` gives each path the unit tier). Adapter tests use real SQLite files under `tmp_path`, as
`tests/modules/runstore/adapters/test_db_projects.py` and `test_runs_database.py` do. No test reads the environment,
calls `.resolve()`, imports a private name (`_event_from_row` is never imported), or asserts time. A test file may
import `pydantic.ValidationError`. Rows sharing a shape are one parametrized table, each row a
`pytest.param(..., id="<what it shows>")`.

### T1. `tests/modules/runstore/domain/test_event_row.py`

`_ROW = EventRow(seq=9, project_id=1, run_id="run-a", run_seq=2, ts=JournalLine.ts_text(datetime(2026, 10, 7, 12, 0,
0, 123456, tzinfo=UTC)), kind="attempt_upsert", story_id="s", card_id="c", phase="implement", attempt=1, schema=1,
payload={"n": 1}, source="live")`.

1. `test_journal_line_is_the_event_as_a_journal_line` (added; the field assertions of `am:911`): `_ROW.journal_line()
   == JournalLine(seq=2, ts=_ROW.ts, run_id="run-a", event="attempt_upsert", story="s", card="c", phase="implement",
   attempt=1, payload={"n": 1})` and `JournalLine.ts_text(line.ts) == _ROW.ts`.
2. `test_journal_line_refuses_what_a_journal_line_refuses` (added), rows `a-kind-outside-event-kind`
   (`kind="phase_started"`), `run-seq-zero`, `an-empty-run-id`, `a-ts-that-is-no-time` (`ts="not a time"`), each via
   `dataclasses.replace(_ROW, ...)`: `ValidationError`.
3. `test_an_event_row_is_frozen` (added): assigning `seq` raises `FrozenInstanceError`.

### T2. `tests/modules/runstore/adapters/test_db_events.py`

Helpers (test-local): `TS = "2026-10-07T12:00:00+00:00"`; `NODE_TS = JournalLine.ts_text(datetime(2026, 10, 7, 12,
0, 0, 123456, tzinfo=UTC))`; `_client(path) -> SqliteClient(path, (Migration(1, SCHEMA),))` with `SCHEMA` from
`adapters/runs_database.py` (the real schema; foreign keys on, as the client sets them); `_project(connection,
repo_dir) -> int` (a raw `INSERT INTO projects (repo_dir, created_at)` returning the id; projects `"/repo"` and
`"/other-repo"`); `_insert(events, project_id, **overrides) -> EventRow` (`am:28-41`: `run_id="run-a"`, `ts=TS`,
`kind="phase_started"`, `payload={"n": 1}`, `source="live"`); `_raw_insert(connection, project_id, *, run_id="run-a",
run_seq=1, ts=NODE_TS, kind="run_upsert", payload='{"id": "run-a"}', source="live")` (raw SQL, payload text verbatim:
what `insert` cannot write; `am:44-58`, `am:977-991`); `_five_rows` (`am:723-733`) and `_escalation_mix`
(`am:1039-1060`), each committing. Each test builds a fresh file, so `seq` runs from 1: a table may name `seq`s and row
indexes as literals; `_five_rows` asserts its `seq`s are `[1, 2, 3, 4, 5]`. Where `am` used an observer connection,
the test uses a second `_client` on the same file (`test_db_projects.py`'s `_pair`).

Insert:

4. `test_insert_returns_the_stored_row` (`am:394` moved, `am:204` reshaped): the minimal row (`source="live"`, run_seq
   1, schema 1, coordinates `None`) and the full row (`source="imported"`, run_seq 2, schema 3, every coordinate) equal
   the expected `EventRow`s; `read()` returns both.
5. `test_insert_stores_ts_verbatim` (`am:446` moved).
6. `test_insert_stores_the_payload_as_sorted_json`, rows `sorted-nested-keys` (`am:458`), `a-mapping-proxy`
   (`types.MappingProxyType({"b": 1, "a": 2})`, stored `'{"a": 2, "b": 1}'`, `am:473`), `unicode-and-nesting`
   (`am:485`): stored text `== json.dumps(dict(payload), sort_keys=True)`, the returned and the re-read `payload`
   equal `dict(payload)`.
7. `test_run_seq_counts_per_run_from_one` (`am:496` moved).
8. `test_an_explicit_run_seq_is_kept_and_the_next_follows_it` (`am:517` moved).
9. `test_a_duplicate_run_seq_of_one_run_is_refused` (`am:527`, `am:219` reshaped): `IntegrityError` matching
   `UNIQUE constraint failed: events\.run_id, events\.run_seq`; the same `run_seq` in another run is stored.
10. `test_insert_refuses_what_the_table_refuses`, rows `no-project-id`, `no-run-id`, `no-ts`, `no-kind` (each `None`;
    `NOT NULL constraint failed: events.<field>`), `a-source-outside-live-and-imported` (`"replayed"`; `CHECK
    constraint failed`), `a-project-with-no-row` (`project_id=999`; `FOREIGN KEY constraint failed`): `IntegrityError`,
    and `head()` is 0 after (`am:543`, `am:560` reshaped; the last row added, Calls flagged 2).
11. `test_seq_is_strictly_increasing_across_runs_and_projects` (`am:566` moved).
12. `test_an_insert_is_seen_elsewhere_only_once_committed` (`am:583` reshaped): inside the writer's block,
    `connection.in_transaction` after `insert`; the observer's `DbEvents` reads `head() == 0` and `read() == []`; after
    `connection.commit()`, `head() == row.seq` and `read() == [row]`.
13. `test_an_insert_outside_a_callers_block_leaves_no_row` (added): `insert` called with no open block returns its row,
    and a later `head()` is 0.
14. `test_a_rolled_back_insert_consumes_no_seq` (`am:596` moved, `am:116` reshaped): the next `seq` and `run_seq` follow
    the committed row, and `sqlite_sequence`'s `events` value is the last `seq`.
15. `test_an_unserialisable_payload_raises_and_inserts_nothing` (`am:613` moved): `TypeError`; `not
    connection.in_transaction`; `head()` unchanged.

`head`, `run_ids`, `has_run`, `read_run`:

16. `test_head_is_the_largest_seq_or_zero` (`am:629`, `am:634` reshaped).
17. `test_run_ids_list_each_run_once_sorted` (`am:645`, `am:650` reshaped): `[]` on an empty table; three runs over
    four kinds and two projects → `["run-a", "run-b", "run-c"]`.
18. `test_has_run_is_true_for_any_row_of_the_run`, rows `an-empty-table` (`False`), `another-run-only` (`False`),
    `a-lease-row` (`True`) (`am:667`, `am:676` reshaped).
19. `test_read_run_returns_every_kind_of_one_run_by_run_seq` (`am:690` moved): run_seq order wins over `seq`.
20. `test_read_run_of_an_unknown_run_is_empty` (`am:710` moved).

`read`:

21. `test_read_returns_the_rows_after_seq_in_order`, rows `after-0` (all), `after-2` (rows 3-5), `after-the-last`
    (`[]`), `past-the-head` (`after_seq=15`, `[]`), `negative` (`-5`, all) (`am:736`, `am:746` reshaped).
22. `test_read_pages_without_gap_or_repeat` (`am:756` moved).
23. `test_read_filters_by_run_and_project`, the six cases of `am:770` as rows (reshaped).

`read_last`:

24. `test_read_last_returns_the_newest_rows_ascending`, rows: `no-bound-no-limit` (all, and equal to `read()`),
    `limit-2`, `limit-1`, `limit-10`, `before-4-is-strict`, `before-5-limit-2` (rows 3, 4), `before-1`, `before-0`,
    `before-1-limit-3`, `before-0-limit-3`, `run-a-limit-1` (row 4), `run-a-limit-2` (rows 1, 4), `project-limit-2`
    (rows 2, 4), `run-a-and-project-limit-5`, `run-c-and-project` (`[]`), `run-a-before-4-limit-5` (row 1)
    (`am:809`, `:819`, `:831`, `:839`, `:853`, `:864` reshaped).

`run_lines`:

25. `test_run_lines_are_the_runs_node_events_by_run_seq` (`am:911` moved): two runs interleaved in `seq`; `run-a`'s
    lines `== [a1.journal_line(), a2.journal_line()]`; `run-b`'s lines have `run_id` `run-b` and `seq`s `[1, 2]`.
26. `test_run_lines_order_by_run_seq_not_insert_order` (`am:953` moved).
27. `test_run_lines_skip_other_kinds_and_are_empty_for_a_run_without_rows` (`am:965` moved).
28. `test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json` (`am:994` moved): `JournalError`, message
    holds `'run-a'`, `run_seq 7` and `not JSON`; `__cause__` is a `json.JSONDecodeError`.
29. `test_run_lines_raise_validation_error_for_a_row_no_journal_line_can_hold`, rows `payload-array`, `ts-unparseable`,
    `run-seq-zero` (`am:1015` moved).

`read_escalations`:

30. `test_read_escalations_are_only_run_upserts_whose_status_is_escalated`, over `_escalation_mix` (escalations at
    `seq` 2, 5, 8), rows `everything`, `project-p` (2, 8), `project-q` (5), `an-unknown-project` (`[]`), `after-1`
    (2, 5, 8), `after-2` (5, 8), `after-8` (`[]`), `past-the-head` (`[]`) (`am:1063`, `:1073`, `:1093` reshaped).
31. `test_read_escalations_limit_counts_escalations_only` (`am:1108` moved).
32. `test_read_escalations_return_every_row_of_a_run_escalated_twice` (`am:1135` moved).
33. `test_read_escalations_match_the_status_exactly`, the nine rows of `am:1149-1171` (`am:1174` moved).
34. `test_read_escalations_skip_a_row_whose_payload_is_not_json` (`am:1187` moved).

Shared:

35. `test_the_reads_refuse_a_non_positive_limit`, rows `read`, `read_last`, `read_escalations` × `0`, `-1`:
    `ValueError` matching `^limit must be at least 1, got <limit>$` (`am:788`, `:888`, `:1128` reshaped).
36. `test_the_reads_open_no_transaction`, a row per read method called with its filters (`read(limit=2)`, `head()`,
    `read_last(limit=2, before_seq=4, run_id="run-a")`, `read_escalations(after_seq=1, limit=2, project_id=p)`,
    `run_ids()`, `has_run("run-a")`, `read_run("run-a")`, `run_lines("run-a")`): after committed rows, inside the
    writer's block, `connection.in_transaction` is false after the call (`am:794`, `:895`, `:1026`, `:1199`
    reshaped; the `in_transaction` lines of `am:650`, `:667`, `:690`).

### T3. `tests/modules/runstore/adapters/test_runs_database.py` (tests added; existing ones unchanged)

The `events` DDL tests of `am:88-292` that no existing test proves, on `RunsDatabase` connections, in that file's
shape (`_db`, `_path`, `_project`, `_insert`, `_EVENT_ROW`):

37. `test_the_events_columns_keep_ams_types_and_reference_projects` (`am:88` reshaped): `PRAGMA table_info(events)` as
    `(name, type, notnull, dflt_value, pk)` equals `am:95-109`'s thirteen tuples; `PRAGMA foreign_key_list(events)` is
    `[("project_id", "projects", "id")]`.
38. `test_the_event_indexes_cover_run_and_project_by_seq` (`am:131` reshaped): `events_run_seq` → `[run_id, seq]`,
    `events_project_seq` → `[project_id, seq]`, `sqlite_autoindex_events_1` → `[run_id, run_seq]`.
39. `test_an_update_or_delete_matching_no_event_is_not_an_error` (`am:173` reshaped).
40. `test_the_append_only_triggers_hold_on_another_connection` (`am:185` reshaped): a second `open_db()` connection's
    `UPDATE` and `DELETE` raise `IntegrityError` matching `^events are append-only$`; the row is unchanged.
41. `test_reopening_keeps_one_events_table_its_indexes_and_triggers` (`am:229` reshaped): after two `open_db()`s,
    `sqlite_master`'s `events` objects are exactly `am:75-82`'s six.
42. `test_a_stamped_file_without_events_gains_it`, rows `open_db` / `open_db_for_reading` (`am:261`, `am:277`
    reshaped): a file built with `SCHEMA[:-len(EVENTS)]`, stamped `SCHEMA_VERSION`, holding project `/kept`, opened →
    the six `events` objects exist, `/kept` is still there, `user_version` is `SCHEMA_VERSION`.

## The test map

### `docs/project/engine-test-map/test_events.md` (new, 67 rows)

Format as `test_journal.md`: title ``# Test map: `am` `tests/store/test_events.py` ``, a `Source:` line (`am` at
`74cc2a0`, `tests/store/test_events.py`, card `3a2200ef`), `## Findings`, `## Where each name went`, `## Tests`
(columns `am test | verdict | unlit test | note`) with aliases `D` = `tests/modules/runstore/domain/test_event_row.py`,
`T` = `tests/modules/runstore/adapters/test_db_events.py`, `R` = `tests/modules/runstore/adapters/test_runs_database.py`,
and `## Added`. One row per `am` test function, `name:line`, a parametrized function one row:

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:88`, `:131`, `:173`, `:185`, `:229`, `:261`, `:277` | reshaped | `R` 37-42 |
| `:147`, `:161` | reshaped | the two rows of `R::test_events_are_append_only` (existing) |
| `:211` | moved | `R::test_check_constraints_refuse_unknown_values`, row `an event source other than live or imported is refused` (existing) |
| `:116` | reshaped | `T` 14 |
| `:204` | reshaped | `T` 4 (`live` minimal row, `imported` full row) |
| `:219`, `:527` | reshaped | `T` 9 |
| `:394`, `:446`, `:496`, `:517`, `:566`, `:596`, `:613` | moved | `T` 4, 5, 7, 8, 11, 14, 15 |
| `:458`, `:473`, `:485` | reshaped | rows of `T` 6 |
| `:543`, `:560` | reshaped | rows of `T` 10 |
| `:583` | reshaped | `T` 12 |
| `:629`, `:634`, `:645`, `:650`, `:667`, `:676` | reshaped | `T` 16, 17, 18 |
| `:690`, `:710`, `:756`, `:911`, `:953`, `:965`, `:994`, `:1015`, `:1108`, `:1135`, `:1174`, `:1187` | moved | `T` 19, 20, 22, 25-29, 31-34 |
| `:736`, `:746`, `:770` | reshaped | rows of `T` 21, 23 |
| `:809`, `:819`, `:831`, `:839`, `:853`, `:864` | reshaped | rows of `T` 24 |
| `:1063`, `:1073`, `:1093` | reshaped | rows of `T` 30 |
| `:788`, `:888`, `:1128` | reshaped | rows of `T` 35 |
| `:794`, `:895`, `:1026`, `:1199` | reshaped | rows of `T` 36 |
| `:296`, `:360`, `:373` | left | source scans of `am`'s package (leaf module, imports, never commits): `xarch check --strict` holds placement and imports, `unlit` has no `store` package; "never commits" is proved in part by `T` 12 and 13, not by a source scan |

The table groups rows for this spec only; the map names each test in full. Expected counts: Tests 67, Mapped 64,
Left 3, Added 4 (`D` 1, 2, 3; `T` 13). The implementer recounts from the finished table.

*Where each name went*: `EventRow` → `domain/event_row.py`; `journal_line` → `EventRow.journal_line`;
`_event_from_row` → private in `adapters/db_events.py`; `insert`, `read`, `read_last`, `read_escalations`, `head`,
`run_ids`, `has_run`, `read_run`, `run_lines` → `DbEvents` methods; the `conns` fixture → two `SqliteClient`s on one
file with `Migration(1, SCHEMA)`; `project_id` / `other_project_id` → `_project(connection, "/repo")` /
`"/other-repo"`; `_insert`, `_raw_insert`, `_raw_node_row`, `_five_rows`, `_escalation_mix` → test-local helpers of
`T`; the events DDL → `unlit/infra/sql/tables/events.py` (card 03.2.1.2).

Findings:

1. No production code uses `DbEvents` yet (in `am` its callers are `store/writer.py` and `cli.py`'s read side, later
   cards); it has no port, and the card that first uses it adds one. None, by design.
2. `DbEvents` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client; it works
   on the calling thread's connection and joins the caller's transaction, as `DbProjects` does. Alone, an insert is
   rolled back (`T` 13). Flagged for the maintainer.
3. `SqliteClient` turns foreign keys on; `am`'s `open_db` (and `RunsDatabase`) never did. Through `DbEvents` on a
   `SqliteClient`, an event naming no `projects` row is refused (`T` 10, `a-project-with-no-row`); `am` stored it. No
   `am` caller does this (each resolves its project first). Flagged for the maintainer.
4. No test proves `DbEvents` on the connection `RunsDatabase.open_db` returns, the one the writer will hold; this
   joins `test_db.md` Finding 4. The card that brings over `store/writer.py`.
5. `journal_line` is `EventRow.journal_line`, a method, because `domain/` holds no top-level function. None, by design.
6. Three source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

### `docs/project/engine-test-map/README.md`

- Milestone 2 table: add `| [test_events.md](test_events.md) | \`tests/store/test_events.py\` | \`3a2200ef\` | 67 |
  64 | 3 | 4 |` (the recounted numbers).
- Milestone 2 findings: a **test_events.md** block with Findings 1-6, numbered on from 32, one line each with its link,
  in the style of the blocks above it.
- *Not yet brought over*, sources: drop `events` from the milestone-2 `store/{...}.py` list; the sentence under the
  table adds that milestone 2 brought over `store/events.py` in full.
- *Not yet brought over*, test files: drop `events` from the milestone-2 `tests/store/test_{...}.py` list.

## Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. `EventRow` with `journal_line` (B1) and T1.
2. `DbEvents` (B2) with T2.
3. The DDL tests T3 in `test_runs_database.py`.
4. The maps: `test_events.md` and `README.md`.

Docstrings state contracts only; no `#` comments; lines within 140 characters (`ruff`). After each task run `xarch
check --strict`: a file no test reaches is `weak`, and a method that only forwards is `weak` too (`pass-through` covers
`adapters/`), so each `DbEvents` method runs its own SQL. The `no-duplicates` guard (4 statements) may flag the three
`limit` checks or the filter building of `read`/`read_last`/`read_escalations`: a private helper in `db_events.py`
that raises the `ValueError` is the fix, behaviour unchanged.

### Review focus candidates

1. `read_last` returns the newest rows ascending, and filters narrow before the limit counts (`T` 24).
2. `read_escalations`: exact top-level string `"escalated"` on `run_upsert` only; a non-JSON payload is skipped; the
   limit counts escalations only (`T` 30-34).
3. `run_lines` and `read_run` order by `run_seq`, not `seq` (`T` 19, 26).
4. An unserialisable payload runs no SQL and leaves no transaction open (`T` 15).
5. `insert`'s default `run_seq` is per run, from 1, and follows an explicit one (`T` 7, 8).

## Out of scope

- `store/writer.py`, `store/replay.py`, `store/queries.py`, the CLI read side, and any port or `bootstrap/` wiring of
  `DbEvents`: later cards of story S2 and beyond.
- Changing the `events` DDL, `RunsDatabase`, `SqliteClient`, `DbProjects` or `domain/journal.py`.
- `export`, `migrate`, `store/legacy.py` (they call `store_events` in `am`): not brought over.
- Handing `EventRow` out through `contract/` or `domain/published.py`: the card whose other module first names it.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, or the `am`
  checkout.

## Calls flagged for the maintainer

1. **The ten functions become `DbEvents`, a class over `SqliteClient`.** Forced by `parts.adapters.imports.must` and
   `parts.adapters.holds` (probed). Semantics follow `DbProjects`: the caller's open connection inside its `connect()`
   block, never a commit.
2. **Foreign keys.** `SqliteClient` enforces `events.project_id REFERENCES projects(id)`; `am` did not. Pinned by `T`
   10; if the maintainer wants `am`'s behaviour, the writer card's connection decides it.
3. **The DDL tests land in `test_runs_database.py`**, beside the schema's other tests, not in `test_db_events.py`.
