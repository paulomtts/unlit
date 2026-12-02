<!-- The spec this plan implements, `docs/superpowers/specs/03-2-4-2-runstore-fcd8d458.md`, is prepended verbatim; the implementation plan starts at the next top-level heading after it. Where they differ, the plan's departures section says why, and the plan wins. -->

# 03.2.4.2 runstore: recording the run, stories, subtasks, phases and attempts — spec

Card `fcd8d458`, milestone 2 (`runstore`) of phase 03, the second subtask of story S4 (`723935b0`). Built on card
03.2.4.1 (`0eefeca7`, done: `DbRunStore`'s writer thread, jobs, fence, batching, fork). Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source: `am` at `74cc2a0`,
the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`, paths under
`src/agent_manager/` and `tests/`). Never edited, imported or installed.

Sibling cards, named in `left` rows: **03.2.4.3** (`8842d47a`, checkpoints and comments through the writer),
**03.2.4.4** (`ec1565e2`, lease methods and `control.py`), **03.2.5.1** (`599ac420`, `load_run`,
`rebuild_from_events`, `replay_events`).

## Intent

`DbRunStore` gains the five recording methods of `am:store/writer.py`: `record_run`, `record_story`,
`record_subtask`, `record_phase`, `record_attempt` (`:506-565`), with what they need from earlier lines, `_text`
(`:35`), `_insert_event` (`:441-470`) and `_record` (`:472-504`), and the five row writers `_write_*_row`
(`:571-745`). Each record is one fenced, non-batching job on the writer thread: it inserts one live event of its kind
into `events`, numbered one past the run's highest `run_seq`, writes the node's row as an upsert, and returns the
committed event as a `JournalLine`. Nothing else changes in what `am` does; every layout change is listed under
*Calls flagged for the maintainer*.

The card also closes the `left` rows reading `card 03.2.4.2` in `docs/project/engine-test-map/test_writer.md` and
`test_store.md`, and the findings that point at this card in those maps, `test_events.md`, `test_contention.md` and
`README.md`.

## Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`; the writer thread and the lease fence carried as they are | design §6 l. 144; anti-goal design l. 47-48 |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| Code that touches the outside goes to `adapters/`; code that reads the clock goes behind a port with an adapter | design §6 l. 138-140; card |
| The run records are pydantic models of `runs`, named by other modules through `runs/contract` | design §6 l. 152-154; card |
| The event line and its kinds are a frozen contract: kinds `run_upsert`, `story_upsert`, `subtask_upsert`, `phase_upsert`, `attempt_upsert`, payload and coordinates exactly as `am` writes them | design §3 l. 66-68; card |
| The engine speaks as `unlit`; no other word changes: `record_run`'s `ValueError` keeps `am`'s text (`:510-517`) | design §5 l. 112-116; card |
| A port lands only in the card whose own code first uses it: no application code uses `DbRunStore` yet, so no `RunStore` port | card; `test_writer.md` Finding 1 |
| Only `bootstrap/` may build an adapter, so `DbRunStore` takes its collaborators as parameters | `test_writer.md` Finding 13 |
| `pydantic`, `pygents`, `grafo` are not imported here; `model_dump` is called on the `runs/contract` models | design §6 l. 152-154; card |
| No `#` comments; contract-only docstrings; every guard on; the profile not loosened | design §3 l. 60; card |
| Tests reshaped into this repository's tiers; no private names; nothing skipped or xfailed; no wall-clock assertion (an injected clock instead) | design §7 l. 177-181; card |
| The test map: every `am` test of the code brought over, against the `unlit` test or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of this card | design §3 l. 54-56; card |

## Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `DbRunRows`: the five row upserts and the private `_text` | `unlit/modules/runstore/adapters/db_run_rows.py` (new) | SQL over an `infra/` client that translates the `runs/contract` models into rows: an adapter, as `DbEvents`, `DbLeases` |
| its unit tests | `tests/modules/runstore/adapters/test_db_run_rows.py` (new, unit tier; `xarch where` names it) | real SQLite under `tmp_path`, as `test_db_events.py` |
| `record_*`, `_record`, `_insert_event` | `unlit/modules/runstore/adapters/db_run_store.py` (modified) | they are jobs of the writer, as in `am` |
| their tests | `tests/modules/runstore/adapters/test_db_run_store.py` (modified, unit tier) | the store's existing test file and helpers |

The clock is `unlit.kernel.time.Clock` (a kernel `Protocol`, already used by `board`), so no port is added to
`runstore/application/ports/`. The models are imported from `unlit.modules.runs.contract`, never `runs.domain`. `iso`
is `unlit.kernel.logic.iso.iso`; `ts_text` is `JournalLine.ts_text` (`domain/journal.py:78`). Nothing goes to
`domain/`, `application/`, `contract/`, `kernel/`, `infra/` or `bootstrap/`.

## Behaviour

### B1. `DbRunRows` (`am:571-745`)

```python
class DbRunRows:
    def __init__(self, store: SqliteClient) -> None: ...
    def write_run(self, *, project_id: int, run_id: str, run: Run) -> None: ...
    def write_story(self, *, project_id: int, run_id: str, story: StoryRun) -> None: ...
    def write_subtask(self, *, project_id: int, run_id: str, story_id: str, subtask: SubtaskRun) -> None: ...
    def write_phase(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase: PhaseRun) -> None: ...
    def write_attempt(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase_name: str,
                      attempt: Attempt) -> None: ...
```

- Every method works on the calling thread's connection of `store` (`with self._store.connect() as connection:`), so
  inside a caller's transaction it joins it; none begins, commits or rolls back. SQLite's errors propagate unchanged.
- Each is one `INSERT ... ON CONFLICT ... DO UPDATE` with `am`'s SQL text, columns and conflict keys exactly
  (`runs(id)`, `stories(run_id, card_id)`, `subtasks(run_id, story_id, card_id)`,
  `phases(run_id, story_id, card_id, name)`, `attempts(run_id, story_id, card_id, phase, n)`). The conflict clause
  updates every non-key column `am` updates and no other: never `project_id`, never `position`.
- `position` (stories, subtasks, phases) is `(SELECT COUNT(*) FROM <table> WHERE <the sibling scope>)` at insert:
  stories per `run_id`; subtasks per `(run_id, story_id)`; phases per `(run_id, story_id, card_id)`. Writing a node
  again keeps the position it was first given. `runs` and `attempts` have none.
- Column encodings, as `am`: `repo_dir` `str(run.repo_dir)`; `started_at`, `ended_at` `iso(value)` (ISO-8601,
  `None` stays NULL); `runs.config` `json.dumps(run.config.model_dump(mode="json"), sort_keys=True)`;
  `attempts.dispatch` `json.dumps(attempt.dispatch.model_dump(mode="json"), sort_keys=True)`; `worktree_path`,
  `prompt_path`, `result_path`, `stdout_path` `str(path)` or NULL for `None` (the private `_text`).

### B2. `DbRunStore` takes its new collaborators

The constructor and `open` gain three parameters, after `leases`: `events: DbEvents`, `rows: DbRunRows`,
`clock: Clock`. Both adapters work over the store's own `client`, so a call inside a job joins the job's transaction
(as `leases` already does). `open` keeps `now` for the `projects` row (card 03.2.4.1's behaviour unchanged). Nothing
else of the constructor or `open` changes.

```python
def __init__(self, client, database, leases, events, rows, clock, retry, run_id, project_id) -> None
@classmethod
def open(cls, client, database, projects, leases, events, rows, clock, retry, repo_dir, run_id, now) -> "DbRunStore"
```

### B3. One record is one job (`am:441-504`)

For each record: `submit(job, operation=<the method's name>, fenced=True)`, no `after_commit`, `coalesce` false, so a
record never shares a transaction with another job. Inside the job, in this order:

1. The fence (card 03.2.4.1's B6): a bound store whose lease is gone or carries another token raises
   `LeaseLostError` before anything is written.
2. `ts = JournalLine.ts_text(clock.now())`, read on the writer thread inside the job, so a busy re-run reads it again.
3. `events.insert(project_id=store.project_id, run_id=store.run_id, ts=ts, kind=<kind>, payload=<payload>,
   source="live", story_id=..., card_id=..., phase=..., attempt=...)`, `run_seq` left to `DbEvents` (one past the
   run's highest, read inside this transaction).
4. The row write (B4).
5. The job returns `event.journal_line()`; the method returns that committed line. A busy re-run starts the job over
   from step 1, so the line returned is the committed attempt's, and the first attempt's event and row are rolled back.

If step 3 or 4 raises, the exception reaches the caller as the same object, the transaction is rolled back, no event and
no row are left, and no `run_seq` is spent. Nothing is written outside `runs.db`: no run folder, no journal file, and
no existing journal file is read or changed.

### B4. The five methods (`am:506-565`)

| Method | Event kind | Payload | Coordinates `(story_id, card_id, phase, attempt)` | Row |
|---|---|---|---|---|
| `record_run(run: Run)` | `run_upsert` | `run.model_dump(mode="json", exclude={"stories"})` | `(None, None, None, None)` | `rows.write_run(run_id=store.run_id, run=run)` after the id check |
| `record_story(story: StoryRun)` | `story_upsert` | `story.model_dump(mode="json", exclude={"subtasks"})` | `(story.card_id, None, None, None)` | `rows.write_story` |
| `record_subtask(story_id, subtask: SubtaskRun)` | `subtask_upsert` | `subtask.model_dump(mode="json", exclude={"phases"})` | `(story_id, subtask.card_id, None, None)` | `rows.write_subtask` |
| `record_phase(story_id, card_id, phase: PhaseRun)` | `phase_upsert` | `phase.model_dump(mode="json", exclude={"attempts"})` | `(story_id, card_id, phase.name, None)` | `rows.write_phase` |
| `record_attempt(story_id, card_id, phase_name, attempt: Attempt)` | `attempt_upsert` | `attempt.model_dump(mode="json")` | `(story_id, card_id, phase_name, attempt.n)` | `rows.write_attempt` |

Every row is written with `project_id=store.project_id` and `run_id=store.run_id`. Every method returns
`JournalLine`.

**`record_run`'s id check** runs inside the job, after the event insert and before the row write, as `am:508-517`: if
`run.id != store.run_id` it raises

```
ValueError(f"store is bound to run {run_id!r} but was handed run {run.id!r}: the row is keyed by the store's id while
the journal payload keeps the model's, so the two stores would disagree about which run this is")
```

(the text exactly as `am`, one line); the event is rolled back with the job, and the writer serves on.

**Statuses are stored as the model holds them.** A `Run` built with `status="cancelled"` holds `canceled` (the model
canonicalises), so the payload and the row say `canceled`. An event already stored with the legacy spelling keeps it:
`DbEvents` and `EventRow.journal_line` never rewrite a payload.

### Error paths, in one place

| Condition | Outcome |
|---|---|
| `record_run` with `run.id != store.run_id` | `ValueError` (text above); no event, no `runs` row; the next record is numbered as if it never ran |
| the row write raises (a constraint, a trigger, an I/O error) | that exception, unchanged; no event, no row, no `run_seq` spent; the writer serves on |
| busy at any step | the whole job re-run (`BusyRetry`), clock read again; past the budget `StoreBusyError`, nothing committed |
| a bound store's lease lost | `LeaseLostError(run_id, row)`; no event, no row |
| a record on a closed store | `sqlite3.ProgrammingError("Cannot operate on a closed database.")`; nothing appended |
| a record on a store inherited across a fork | `sqlite3.ProgrammingError(_FORKED)` |
| a record from inside a job | `RuntimeError` naming the operation (`record_story: a Store write was submitted ...`) |
| a journal file, or a directory, at the run's journal path | ignored: neither read nor changed; numbering comes from `events` alone |

## Tests

### Shape

`S` = `tests/modules/runstore/adapters/test_db_run_store.py` (unit), `R` = `tests/modules/runstore/adapters/test_db_run_rows.py`
(unit). Real SQLite under `tmp_path`; no fakes folder; no private name; no monkeypatching; no wall-clock assertion.
Rows of one shape are one parametrized test with `pytest.param(..., id=...)`. Read-back is through an observer
client (`_observe`) and `DbEvents(observer)`, never `load_run` (card 03.2.5.1).

Helper changes in `S`:

- `_open` and every direct construction pass `DbEvents(client)`, `DbRunRows(client)` and a clock; `_open` and `_store`
  take an optional `clock` (default `_Ticks()`) and an optional `events` (default `DbEvents(client)`). The three
  existing constructions (`_open`, `test_project_id_and_run_id_are_set_by_the_constructor_and_read_only`,
  `test_a_db_adapter_called_in_a_job_joins_its_transaction`) are updated; their assertions do not change.
- `_Ticks`: a `Clock` whose `now()` returns `NOW + timedelta(seconds=k)` for `k = 1, 2, ...` and appends
  `threading.current_thread().name` to `threads`; `readings` lists what it returned.
- `_BusyAfterInsert(DbEvents)`: `insert` calls `super().insert(...)`, then raises `_busy()` the first time only;
  `calls` counts inserts. A subclass of a public adapter, no private name.
- Models, as `am:test_writer.py:867-960`, `am:test_store.py:85-160`: `_run(repo, run_id=RUN_A)` (with a `RunConfig`
  of `max_concurrent_stories=2` and one `harness_map` entry), `_attempt(repo, n)`, `_STORY` (title
  `"Fundações — ü"`, not ASCII), `_SUBTASK` (with a `worktree_path`), `_PHASE` (`started_at=NOW`).
- `_events(tmp_path, run_id=RUN_A) -> list[EventRow]` (`DbEvents(observer).read(run_id=...)`), `_lines(tmp_path,
  run_id=RUN_A) -> list[JournalLine]` (`DbEvents(observer).run_lines(run_id)`), `_count(tmp_path, table) -> int`.
- `_refuse(tmp_path, table)` / `_allow(tmp_path, table)`: the observer creates / drops
  `CREATE TRIGGER refuse_<table> BEFORE INSERT ON <table> BEGIN SELECT RAISE(ABORT, '<table> refused'); END`,
  committed. A record then fails at its row write with `sqlite3.IntegrityError('<table> refused')`, after its event
  insert, through public input only.

### S: recording (new)

1. `test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` (`am:982`, `am:968`'s
   `record_run` half, `test_store.py:306`): the five records in order; `returned == _lines(...) ==
   [e.journal_line() for e in _events(...)]`, seqs `[1, 2, 3, 4, 5]`; `tmp_path / "data"` holds only names starting
   `runs.db`; `repo` is empty; `StoreLayout(tmp_path / "data").journal_path(RUN_A)` does not exist.
2. `test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone`, rows `no-file`,
   `valid-file`, `torn-middle-line` (`am:1005`, `test_store.py:103`, `:5409`): `record_run`, close; for the file rows,
   write five `JournalLine` JSON lines (seqs 1-5, the torn row with `"{torn"` inserted as the third line) at
   `journal_path(RUN_A)`; reopen; `record_story` (or `record_run` with `status="done"`) returns `seq == 2`; run_seqs
   `[1, 2]`; the file's bytes unchanged.
3. `test_a_journal_path_that_is_a_directory_does_not_stop_a_record` (`am:1039`): the path made a directory first;
   `record_run` returns seq 1; the directory is still there.
4. `test_a_record_commits_its_event_and_its_row_together`, rows `run`, `story`, `subtask`, `phase`, `attempt`
   (`am:1098`): the one event's `(kind, source, project_id, schema) == (<kind>, "live", store.project_id, 1)`,
   coordinates as B4, `payload` the excluded `model_dump`, `run_seq == line.seq == 1`; the table has one row.
5. `test_record_run_and_the_other_records_write_their_rows` (`test_store.py:142`, `:163`): after all five, the `runs`
   row's `workflow`, `status`, `repo_dir == str(repo)`, `json.loads(config)["max_concurrent_stories"] == 2`; one row in
   `stories` and `subtasks`; the `phases` row's `kind == "agent"`, `ended_at is None`; the `attempts` row's
   `status == "ok"`, `exit_code == 0`, `duration == 4.5`, `json.loads(dispatch)["role"] == "coder"`; the attempt line's
   `(story, card, phase, attempt)`; the event kinds in order; the run line's payload has no `"stories"`.
6. `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` (`am:1123`, `test_store.py:244`, `:2118`):
   `record_run`; `_refuse(stories)`; `record_story` raises `IntegrityError` matching `stories refused`; events kinds
   `["run_upsert"]`, `stories` count 0; `record_subtask` then returns seq 2 (the writer serves on); `_allow(stories)`;
   `record_story` returns seq 3.
7. `test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` (`test_store.py:932`, `:2154`):
   `ValueError` whose text is exactly B4's with both ids; no event, `runs` count 0; `record_story` then returns seq 1.
8. `test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread` (`am:1147`, `test_store.py:1992`):
   `_Ticks`; three records; `[line.seq] == [event.run_seq] == [1, 2, 3]`; `event.ts == JournalLine.ts_text(reading)`
   (`"2026-10-07T12:00:01Z"`, …) and `line.ts == reading`, offset zero; every `threads` entry is
   `unlit-store-writer-run-2026-10-07-01`.
9. `test_each_run_numbers_its_own_events_from_one` (`am:1166`): two stores, `RUN_A` with two records, `RUN_B`'s
   `record_run` (its model's id `RUN_B`) returns seq 1; `RUN_B`'s events `[(RUN_B, 1)]`.
10. `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row` (`am:1183`): `_BusyAfterInsert`, `_retry(pauses)`,
    `_Ticks`; `record_run` returns seq 1 whose `ts` is the second reading; `calls == 2`; one pause; run_seqs `[1]`;
    `_lines == [line]`; `runs` count 1.
11. `test_a_canceled_status_is_stored_as_the_model_holds_it`, rows `canceled`, `legacy-spelling` (`am:1210`): a run
    built with `"canceled"` / `"cancelled"`; event payload, line payload and `runs.status` all `"canceled"`.
12. `test_a_legacy_cancelled_event_is_stored_verbatim` (`am:1223`): `store.submit(lambda c: events.insert(...,
    payload={"status": "cancelled"}, source="live"), operation="seed")` with the store's own `events`; the returned
    event's `journal_line().payload`, the stored event's payload and the run line's payload all
    `{"status": "cancelled"}`.
13. `test_a_node_recorded_again_is_updated_in_place_in_its_first_position` (`test_store.py:264`): two subtasks, each
    recorded again with a new status; ordered by `position`: `[("fdebc746", "done"), ("1535b285", "failed")]`.
14. `test_run_status_transitions_replace_the_single_run_row` (`test_store.py:292`): rows `[(RUN_A, "done")]`, two
    lines.
15. `test_a_record_on_a_closed_store_raises_and_appends_nothing` (`test_store.py:2142`): `ProgrammingError`; kinds
    `["run_upsert"]`.
16. `test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` (added; the record half of `am:1881`):
    lease `t1` seeded and bound, stolen; `record_story` raises `LeaseLostError`; no event, `stories` count 0.
17. `test_record_jobs_never_batch` (`am:1763` reshaped): under `_Gate`, in order a coalesced `submit`, `record_story`,
    a coalesced `submit`; no error; `_begins(statements) == 3`; one `story_upsert` line.
18. `test_concurrent_record_calls_all_land` (`am:1929`): four threads behind a `Barrier`, ten `record_attempt` each
    (`n = worker * 10 + i + 1`); no error; 40 `attempt_upsert` lines with 40 distinct seqs; 40 `attempts` rows.
19. `test_a_record_from_inside_a_job_raises_instead_of_deadlocking` (added): a job calling `store.record_story`
    makes `submit` raise `RuntimeError` whose text starts `"record_story: "`.

### R: `DbRunRows` (new)

`_client(tmp_path)` as `_parts`; a project row via `DbProjects(client, LocalFiles()).register(repo, NOW)`; writes run
inside `with client.connect() as c:` then `c.commit()`.

20. `test_each_row_is_written_with_its_columns`, rows `run`, `story`, `subtask`, `phase`, `attempt`: the whole row
    (`dict(row)`) equals the expected dict: every column, the `iso` timestamps, sorted-key JSON for `config` and
    `dispatch`, `str` paths, `position` 0.
21. `test_a_path_that_is_none_is_stored_as_null`, rows `worktree-path`, `attempt-paths`.
22. `test_writing_a_row_again_updates_it_and_keeps_its_position`, rows `story`, `subtask`, `phase`, `run`, `attempt`:
    two siblings, the first written again with another status: positions `[0, 1]` (none for `run`, `attempt`), the
    first's status updated, row count unchanged, `project_id` unchanged.
23. `test_position_counts_only_the_rows_siblings`, rows `stories-per-run`, `subtasks-per-story`, `phases-per-card`:
    a node under another parent starts at 0.
24. `test_a_row_joins_the_callers_transaction`: a write inside the caller's block then `rollback()` leaves no row.

Expected: `S` +19, `R` 5. The implementer recounts.

## The test maps

### `test_writer.md`

| `am` row | verdict | `unlit` test |
|---|---|---|
| `:968` | reshaped (unchanged) | note: the `record_run` half is `S` 1 |
| `:982` | reshaped | `S` 1 |
| `:1005` | reshaped | `S` 2 (rows `valid-file`, `torn-middle-line`) |
| `:1039` | reshaped | `S` 3 |
| `:1098` | reshaped | `S` 4 |
| `:1123` | reshaped | `S` 6 (a trigger for the monkeypatched `_write_story_row`) |
| `:1147` | reshaped | `S` 8 (an injected clock for the wall clock) |
| `:1166` | moved | `S` 9 |
| `:1183` | reshaped | `S` 10 (`_BusyAfterInsert` and `_retry` for the patched `_write_run_row` and `RETRY_FIRST_PAUSE`) |
| `:1210` | reshaped | `S` 11 |
| `:1223` | reshaped | `S` 12 (`submit` and the store's `events` for `_submit` and `store_events.insert`) |
| `:1763` | reshaped | `S` 17 (coalesced `submit`s for `beat`, card 03.2.4.4) |
| `:1929` | moved | `S` 18 |
| `:1881` | left (updated note) | `S` 16 proves the record half; `take_lease`: card 03.2.4.4 |

Added rows: `S` 16, 19; `R` 20-24. Findings: 8 now reads "`_log` and `_node_lines` have no caller until cards
03.2.4.4 and 03.2.5.1"; 12 is recounted; new findings for Calls 1-4 below. Recount Tests/Mapped/Left/Added.

### `test_store.md`

`:142` → `S` 5, `:163` → `S` 5, `:264` → `S` 13, `:292` → `S` 14, `:306` → `S` 1, `:932` → `S` 7, `:2142` → `S` 15
(reshaped: an observer read for `eventlines.run_lines`, a `runs` count for `load_run`); `:103` → `S` 2 `no-file`,
`:5409` → `S` 2 `valid-file`, `:244` → `S` 6, `:2118` → `S` 6, `:2154` → `S` 7, `:1992` → `S` 8 (reshaped: the clock
read records the writer thread, for the monkeypatched `store_events.insert` and row writers; the row half is `S` 6's
atomicity). Finding 1 is reworded: the closed store and the writer thread are now proved through `record_*` as well;
the rest stays with cards 03.2.4.3-03.2.5.1. Recount.

### Other maps and `README.md`

- `test_events.md` Finding 4, `test_contention.md` Finding 1, and the milestone 2 findings of `README.md` that
  point at them (items 21 and 35 of that section): `DbEvents` on the writer's
  connection and `run_seq` assigned inside the record's transaction are proved (`S` 4, 6, 10, 18); what remains is
  card 03.2.5.1's (`load_run`, `replay_events`).
- Milestone 2 README items 65, 69, 72 as the findings above; the milestone 2 table rows of `test_writer.md` and `test_store.md`
  recounted; new findings numbered on from the last; the *Not yet brought over* sentence for `store/writer.py` drops
  `_text`, `_insert_event`, `_record` and the record methods.

## Out of scope

- `save_checkpoint`, the checkpoint readers, comment methods (card 03.2.4.3); `take_lease`, `beat` and the other
  lease and control methods (card 03.2.4.4); `load_run`, `rebuild_from_events`, `replay_events`, `_node_lines`
  (card 03.2.5.1).
- A `RunStore` port, `bootstrap/` wiring of `DbRunStore`, `DbEvents`, `DbRunRows` or a clock.
- Any change to `DbEvents`, `EventRow`, `JournalLine`, the tables, `SqliteClient`, `immediate`, `BusyRetry`, the
  writer core's behaviour, the profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `pyproject.toml` or the
  `am` checkout.

## Calls flagged for the maintainer

1. **An injected `Clock` for `datetime.now(timezone.utc)`** inside the job (card: the clock goes behind a port). Still
   read inside the job, so a busy re-run reads it again (`S` 8, 10).
2. **The row writers are a sibling adapter, `DbRunRows`, with public `write_*`**, injected like `DbLeases`; `_text`
   becomes its private helper. The SQL is `am`'s.
3. **`DbRunStore` and `open` take `events`, `rows`, `clock`**; `open` keeps `now` for the `projects` row.
4. **Failures are forced through public input**: a `RAISE(ABORT)` trigger for a failing row write, a `DbEvents`
   subclass for a busy re-run after the event insert, for `am`'s monkeypatched private writers.

## Hand-off to the planner

Run `uv run xarch where` on each new path first. Each task ends with all three gates green.

1. `DbRunRows` with `R` 20-24.
2. `DbRunStore`'s new parameters (existing tests' constructions updated, assertions unchanged), `_insert_event`,
   `_record`, the five `record_*` methods, with `S` 1-19.
3. The maps and `README.md`.

After each task run `xarch check --strict`. If `record_*` is flagged `pass-through`, follow the `fix:` line without
changing behaviour (for example, build the payload and coordinates in the method and keep `_record` the one place that
submits). If a guard refuses `kernel.time.Clock` in an adapter, stop and say so.

### Review focus candidates

1. The id check of `record_run` runs inside the job after the event insert, so the event is rolled back with it (`S` 7).
2. A busy re-run re-reads the clock and leaves one event (`S` 10).
3. Records never batch, even when coalesced jobs surround them (`S` 17).
4. `position` never moves on a re-record, and counts only siblings (`S` 13, `R` 22, 23).
5. No file is written or read beside `runs.db`, a pre-existing journal file or directory included (`S` 1-3).

# 03.2.4.2 runstore: recording the run, stories, subtasks, phases and attempts — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `DbRunStore` gains `record_run`, `record_story`, `record_subtask`, `record_phase` and `record_attempt`: each is one fenced job that inserts one live event into `events` and upserts the node's row in the same transaction, and returns the committed event as a `JournalLine`.

**Architecture:** The five row upserts of `am:store/writer.py:571-745` become a new sibling adapter, `DbRunRows` (`unlit/modules/runstore/adapters/db_run_rows.py`), with `am`'s SQL text. `DbRunStore` takes `events: DbEvents`, `rows: DbRunRows` and `clock: Clock` (all working over the store's own `SqliteClient`, so they join the job's transaction), and each `record_*` submits one fenced, non-coalescing job that stamps the event with `clock.now()` read inside the job, inserts it through `DbEvents.insert`, writes the row through `DbRunRows`, and returns `event.journal_line()`.

**Tech Stack:** Python 3.13, `sqlite3` through `unlit.infra.sql.client.SqliteClient`, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-2-4-2-runstore-fcd8d458.md` (prepended above). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin` (never edit, import or install it).

## Global Constraints

- `runstore` takes `store/*` except `legacy`; the writer thread and the lease fence are carried as they are.
- A move may change layout, never behaviour.
- The run records are the pydantic models of `runs`, imported only from `unlit.modules.runs.contract` (never `runs.domain`); `pydantic`, `pygents`, `grafo` are not imported here; `model_dump` is called on the contract models.
- The event kinds `run_upsert`, `story_upsert`, `subtask_upsert`, `phase_upsert`, `attempt_upsert`, their payloads and coordinates are exactly as `am` writes them.
- `record_run`'s `ValueError` keeps `am`'s text exactly (`am:store/writer.py:510-517`).
- No `RunStore` port; no `bootstrap/` wiring of `DbRunStore`, `DbEvents`, `DbRunRows` or a clock. Only `bootstrap/` may build an adapter, so `DbRunStore` takes its collaborators as parameters.
- The clock is `unlit.kernel.time.Clock` (a kernel `Protocol`); `iso` is `unlit.kernel.logic.iso.iso`; `ts_text` is `JournalLine.ts_text`.
- No `#` comments; contract-only docstrings; every guard on; the profile not loosened; `tests/architecture/test_rules.py` and `tests/scenario/` untouched.
- Tests: real SQLite under `tmp_path`; no private names reached; no monkeypatching; nothing skipped or xfailed; no wall-clock assertion (an injected clock instead).
- Nothing changes in `DbEvents`, `EventRow`, `JournalLine`, the tables, `SqliteClient`, `immediate`, `BusyRetry`, the writer core's behaviour, the profile, `pyproject.toml` or the `am` checkout.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never use `pkill`/`killall`/pattern `kill`; bound a stuck test with `timeout 600 uv run pytest ...`.

## Departures from the spec (the plan wins; each is a deliberate call)

1. **No `_record` function.** `xarch`'s `guards.no-callbacks` (enforced; `uv run xarch profile explain guards.no-callbacks`) refuses any function of `adapters/`, nested ones included, that calls a parameter annotated as a callable by its bare name, which `am`'s `_record(..., write_row)` does (`write_row(conn)`). So each `record_*` defines its own nested `job` that calls `self._insert_event(...)`, then the `DbRunRows` writer, then returns `event.journal_line()`, and submits it with `self.submit(job, operation="record_<x>", fenced=True)`. Same order, same transaction, same result. It becomes `test_writer.md` Finding 19.
2. **`S::test_record_jobs_never_batch` clears the trace inside the gate** (`statements.clear()`, as `am:1763` did), so the gate's own `BEGIN IMMEDIATE` is not counted and `_begins(statements) == 3` holds as the spec says. It also asserts `_savepoints(statements) == 0`.
3. **`S::test_a_reopened_store_...` uses `record_story` for the second record in every row**, `no-file` included (the spec allowed either).
4. **`_open`/`_store` take `events` as a factory** `Callable[[SqliteClient], DbEvents]` (default `DbEvents`), because the client is built inside `_open`; `_BusyAfterInsert(client, calls)` shares a `calls` list with the test.
5. **`R::test_writing_a_row_again_updates_it_and_keeps_its_position` writes the node again under a second project**, so "`project_id` unchanged" is actually proved (the conflict clause never updates it).
6. **`README.md`'s milestone-2 findings**: the five new `test_writer.md` findings (15-19) go in as items 72-76 under **test_writer.md**, and the **test_store.md** items 72-75 become 77-80.

## Review Focus

1. A `record_run` handed a run of another id: the event it inserted first must roll back with the job, and the next record must still be numbered 1 → `S::test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` (Task 2).
2. A record whose transaction is busy after the event insert: the retry must re-read the clock and leave exactly one event and one row, the returned line being the committed attempt's → `S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row` (Task 2).
3. A record queued between coalesced jobs must never share their transaction → `S::test_record_jobs_never_batch` (Task 2).
4. A node recorded again must keep its first `position`, and `position` counts only its own siblings → `S::test_a_node_recorded_again_is_updated_in_place_in_its_first_position` (Task 2), `R::test_writing_a_row_again_updates_it_and_keeps_its_position`, `R::test_position_counts_only_the_rows_siblings` (Task 1).
5. A journal file (valid or torn) or a directory already at the run's journal path must be neither read nor changed, and numbering comes from `events` alone; nothing is created beside `runs.db` or in the repo → `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database`, `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone`, `S::test_a_journal_path_that_is_a_directory_does_not_stop_a_record` (Task 2).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runstore/adapters/db_run_rows.py` | create | `DbRunRows`: the five row upserts (`am`'s SQL) and the private `_text` |
| `tests/modules/runstore/adapters/test_db_run_rows.py` | create | `R`: unit tests of `DbRunRows` on real SQLite under `tmp_path` |
| `unlit/modules/runstore/adapters/db_run_store.py` | modify | `DbRunStore` takes `events`, `rows`, `clock`; `_insert_event`; the five `record_*` |
| `tests/modules/runstore/adapters/test_db_run_store.py` | modify | `S`: helpers and constructions updated; 19 new tests |
| `docs/project/engine-test-map/test_writer.md`, `test_store.md`, `test_events.md`, `test_contention.md`, `README.md` | modify | the test maps and findings |

`uv run xarch where unlit/modules/runstore/adapters/db_run_rows.py` says: `adapters/` of `runstore`; may import its own module's `adapters/`, `application/ports/`, `domain/`, `kernel/`, `kernel/logic/`, `infra/`, any module's `contract/`; tested by `tests/modules/runstore/adapters/test_db_run_rows.py` (unit tier).

---

### Task 1: `DbRunRows`, the five row upserts

**Files:**
- Create: `unlit/modules/runstore/adapters/db_run_rows.py`
- Test: `tests/modules/runstore/adapters/test_db_run_rows.py`

**Interfaces:**
- Consumes: `SqliteClient` (`unlit/infra/sql/client.py`), `iso` (`unlit/kernel/logic/iso.py`), `Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt` (`unlit.modules.runs.contract`).
- Produces (used by Task 2):
  ```python
  class DbRunRows:
      def __init__(self, store: SqliteClient) -> None
      def write_run(self, *, project_id: int, run_id: str, run: Run) -> None
      def write_story(self, *, project_id: int, run_id: str, story: StoryRun) -> None
      def write_subtask(self, *, project_id: int, run_id: str, story_id: str, subtask: SubtaskRun) -> None
      def write_phase(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase: PhaseRun) -> None
      def write_attempt(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase_name: str, attempt: Attempt) -> None
  ```

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runstore/adapters/db_run_rows.py` and `uv run xarch where tests/modules/runstore/adapters/test_db_run_rows.py`
Expected: `adapters/ in module 'runstore'` and `test, unit tier`, as in *File Structure*.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_run_rows.py`:

```python
import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Attempt, Dispatch, HarnessAssignment, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = datetime(2026, 10, 7, 12, 5, tzinfo=UTC)

DISPATCH = Dispatch(
    harness="claude",
    model="sonnet",
    role="coder",
    cwd=Path("/repo"),
    prompt_path=Path("/runs/a/prompt.txt"),
    result_path=Path("/runs/a/result.json"),
)

CONFIG = RunConfig(max_concurrent_stories=2, harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")})


def _client(tmp_path: Path) -> SqliteClient:
    return SqliteClient(tmp_path / "data" / "runs.db", (Migration(SCHEMA_VERSION, SCHEMA),))


def _project(client: SqliteClient, repo: Path) -> int:
    repo.mkdir(parents=True, exist_ok=True)
    with client.connect() as connection:
        project_id = DbProjects(client, LocalFiles()).register(repo, NOW)
        connection.commit()
    return project_id


def _write(client: SqliteClient, write: Callable[[DbRunRows], None]) -> None:
    with client.connect() as connection:
        write(DbRunRows(client))
        connection.commit()


def _rows(client: SqliteClient, table: str) -> list[dict[str, Any]]:
    with client.connect() as connection:
        return [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def _run(run_id: str = RUN_A, status: str = "started") -> Run:
    return Run(
        id=run_id,
        workflow="milestone",
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="m1/",
        status=status,
        started_at=NOW,
        config=CONFIG,
        milestone_id="m1",
    )


def _story(card_id: str = "story-a", status: str = "started") -> StoryRun:
    return StoryRun(card_id=card_id, title="Fundações — ü", level=0, status=status, tip_branch="m1/tip")


def _subtask(card_id: str = "card-a", status: str = "started", worktree_path: Path | None = Path("/wt/card-a")) -> SubtaskRun:
    return SubtaskRun(card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status, worktree_path=worktree_path)


def _phase(name: str = "implement", status: str = "started") -> PhaseRun:
    return PhaseRun(name=name, kind="agent", status=status, started_at=NOW, ended_at=LATER, detail="retry 1")


def _attempt(n: int = 1, status: str = "ok", paths: bool = True) -> Attempt:
    folder = Path(f"/runs/a/implement.{n}")
    return Attempt(
        n=n,
        dispatch=DISPATCH,
        status=status,
        exit_code=0,
        duration=4.5,
        prompt_path=folder / "prompt.txt" if paths else None,
        result_path=folder / "result.json" if paths else None,
        stdout_path=folder / "stdout.log" if paths else None,
    )


_ROWS = [
    pytest.param(
        lambda rows, project_id: rows.write_run(project_id=project_id, run_id=RUN_A, run=_run()),
        "runs",
        lambda project_id: {
            "project_id": project_id,
            "id": RUN_A,
            "workflow": "milestone",
            "repo_dir": "/repo",
            "base_branch": "main",
            "branch_prefix": "m1/",
            "status": "started",
            "started_at": "2026-10-07T12:00:00+00:00",
            "config": json.dumps(CONFIG.model_dump(mode="json"), sort_keys=True),
            "milestone_id": "m1",
        },
        id="run",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_story(project_id=project_id, run_id=RUN_A, story=_story()),
        "stories",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "card_id": "story-a",
            "title": "Fundações — ü",
            "level": 0,
            "status": "started",
            "tip_branch": "m1/tip",
            "position": 0,
        },
        id="story",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_subtask(project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask()),
        "subtasks",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "branch": "m1/task-card-a",
            "base_branch": "main",
            "status": "started",
            "worktree_path": "/wt/card-a",
            "position": 0,
        },
        id="subtask",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_phase(
            project_id=project_id, run_id=RUN_A, story_id="story-a", card_id="card-a", phase=_phase()
        ),
        "phases",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "name": "implement",
            "kind": "agent",
            "status": "started",
            "started_at": "2026-10-07T12:00:00+00:00",
            "ended_at": "2026-10-07T12:05:00+00:00",
            "position": 0,
            "detail": "retry 1",
        },
        id="phase",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_attempt(
            project_id=project_id, run_id=RUN_A, story_id="story-a", card_id="card-a", phase_name="implement", attempt=_attempt()
        ),
        "attempts",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "phase": "implement",
            "n": 1,
            "status": "ok",
            "exit_code": 0,
            "duration": 4.5,
            "prompt_path": "/runs/a/implement.1/prompt.txt",
            "result_path": "/runs/a/implement.1/result.json",
            "stdout_path": "/runs/a/implement.1/stdout.log",
            "dispatch": json.dumps(DISPATCH.model_dump(mode="json"), sort_keys=True),
        },
        id="attempt",
    ),
]


@pytest.mark.parametrize("write, table, expected", _ROWS)
def test_each_row_is_written_with_its_columns(tmp_path, write, table, expected):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id))

    assert _rows(client, table) == [expected(project_id)]


@pytest.mark.parametrize("write, table, columns", [
    pytest.param(
        lambda rows, project_id: rows.write_subtask(
            project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask(worktree_path=None)
        ),
        "subtasks",
        ("worktree_path",),
        id="worktree-path",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_attempt(
            project_id=project_id,
            run_id=RUN_A,
            story_id="story-a",
            card_id="card-a",
            phase_name="implement",
            attempt=_attempt(paths=False),
        ),
        "attempts",
        ("prompt_path", "result_path", "stdout_path"),
        id="attempt-paths",
    ),
])
def test_a_path_that_is_none_is_stored_as_null(tmp_path, write, table, columns):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id))

    (row,) = _rows(client, table)
    assert [row[column] for column in columns] == [None] * len(columns)


def _story_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_story(project_id=project_id, run_id=RUN_A, story=_story(f"story-{key}", "done" if again else "started"))


def _subtask_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_subtask(
        project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask(f"card-{key}", "done" if again else "started")
    )


def _phase_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_phase(
        project_id=project_id,
        run_id=RUN_A,
        story_id="story-a",
        card_id="card-a",
        phase=_phase(f"phase-{key}", "done" if again else "started"),
    )


def _run_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    run_id = (RUN_A, RUN_B)[key - 1]
    rows.write_run(project_id=project_id, run_id=run_id, run=_run(run_id, "done" if again else "started"))


def _attempt_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_attempt(
        project_id=project_id,
        run_id=RUN_A,
        story_id="story-a",
        card_id="card-a",
        phase_name="implement",
        attempt=_attempt(key, "ok" if again else "started"),
    )


@pytest.mark.parametrize("write, table, updated, positions", [
    pytest.param(_story_node, "stories", "done", [0, 1], id="story"),
    pytest.param(_subtask_node, "subtasks", "done", [0, 1], id="subtask"),
    pytest.param(_phase_node, "phases", "done", [0, 1], id="phase"),
    pytest.param(_run_node, "runs", "done", [None, None], id="run"),
    pytest.param(_attempt_node, "attempts", "ok", [None, None], id="attempt"),
])
def test_writing_a_row_again_updates_it_and_keeps_its_position(tmp_path, write, table, updated, positions):
    client = _client(tmp_path)
    first, other = _project(client, tmp_path / "repo"), _project(client, tmp_path / "other-repo")

    _write(client, lambda rows: write(rows, first, 1, False))
    _write(client, lambda rows: write(rows, first, 2, False))
    _write(client, lambda rows: write(rows, other, 1, True))

    found = _rows(client, table)
    assert [(row["status"], row["project_id"]) for row in found] == [(updated, first), ("started", first)]
    assert [row.get("position") for row in found] == positions


def _story_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_story(project_id=project_id, run_id=parent, story=_story(key))


def _subtask_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_subtask(project_id=project_id, run_id=RUN_A, story_id=parent, subtask=_subtask(key))


def _phase_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_phase(project_id=project_id, run_id=RUN_A, story_id="story-a", card_id=parent, phase=_phase(key))


@pytest.mark.parametrize("write, table, parents", [
    pytest.param(_story_in, "stories", (RUN_A, RUN_B), id="stories-per-run"),
    pytest.param(_subtask_in, "subtasks", ("story-a", "story-b"), id="subtasks-per-story"),
    pytest.param(_phase_in, "phases", ("card-a", "card-b"), id="phases-per-card"),
])
def test_position_counts_only_the_rows_siblings(tmp_path, write, table, parents):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id, parents[0], "n-1"))
    _write(client, lambda rows: write(rows, project_id, parents[0], "n-2"))
    _write(client, lambda rows: write(rows, project_id, parents[1], "n-3"))

    assert [row["position"] for row in _rows(client, table)] == [0, 1, 0]


def test_a_row_joins_the_callers_transaction(tmp_path):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    with client.connect() as connection:
        DbRunRows(client).write_story(project_id=project_id, run_id=RUN_A, story=_story())
        inside = connection.execute("SELECT COUNT(*) FROM stories").fetchone()[0]
        connection.rollback()

    assert inside == 1
    assert _rows(client, "stories") == []
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_rows.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_run_rows'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runstore/adapters/db_run_rows.py` (the SQL text is `am:store/writer.py:571-745`, unchanged):

```python
import json
from pathlib import Path

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun


class DbRunRows:
    """The `runs`, `stories`, `subtasks`, `phases` and `attempts` rows of the run database: one row per node of a run's
    tree.

    Every method writes one row as an upsert keyed by the node's coordinates: a node written again is updated in place,
    keeping its `project_id` and, for a story, a subtask or a phase, the `position` it was first given, which is the
    count of its siblings at that first insert. Timestamps are stored as ISO-8601 text, `config` and `dispatch` as JSON
    with sorted keys, paths as text; a `None` is stored as NULL. Every method works on the calling thread's connection,
    so inside a caller's `connect()` block it joins that transaction; none begins, commits or rolls back one. SQLite's
    errors propagate unchanged.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def write_run(self, *, project_id: int, run_id: str, run: Run) -> None:
        """Upsert the `runs` row `run_id` from `run`; its `stories` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch,
                                  branch_prefix, status, started_at, config, milestone_id)
                VALUES (:project_id, :id, :workflow, :repo_dir, :base_branch,
                        :branch_prefix, :status, :started_at, :config, :milestone_id)
                ON CONFLICT(id) DO UPDATE SET
                    workflow=excluded.workflow,
                    repo_dir=excluded.repo_dir,
                    base_branch=excluded.base_branch,
                    branch_prefix=excluded.branch_prefix,
                    status=excluded.status,
                    started_at=excluded.started_at,
                    config=excluded.config,
                    milestone_id=excluded.milestone_id
                """,
                {
                    "project_id": project_id,
                    "id": run_id,
                    "workflow": run.workflow,
                    "repo_dir": str(run.repo_dir),
                    "base_branch": run.base_branch,
                    "branch_prefix": run.branch_prefix,
                    "status": run.status,
                    "started_at": iso(run.started_at),
                    "config": json.dumps(run.config.model_dump(mode="json"), sort_keys=True),
                    "milestone_id": run.milestone_id,
                },
            )

    def write_story(self, *, project_id: int, run_id: str, story: StoryRun) -> None:
        """Upsert the `stories` row of `story` in `run_id`, placed after the run's stories already written; its
        `subtasks` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO stories (project_id, run_id, card_id, title, level, status,
                                     tip_branch, position)
                VALUES (:project_id, :run_id, :card_id, :title, :level, :status, :tip_branch,
                        (SELECT COUNT(*) FROM stories WHERE run_id = :run_id))
                ON CONFLICT(run_id, card_id) DO UPDATE SET
                    title=excluded.title,
                    level=excluded.level,
                    status=excluded.status,
                    tip_branch=excluded.tip_branch
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "card_id": story.card_id,
                    "title": story.title,
                    "level": story.level,
                    "status": story.status,
                    "tip_branch": story.tip_branch,
                },
            )

    def write_subtask(self, *, project_id: int, run_id: str, story_id: str, subtask: SubtaskRun) -> None:
        """Upsert the `subtasks` row of `subtask` under `story_id` in `run_id`, placed after that story's subtasks
        already written; its `phases` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO subtasks (project_id, run_id, story_id, card_id, branch,
                                      base_branch, status, worktree_path, position)
                VALUES (:project_id, :run_id, :story_id, :card_id, :branch, :base_branch,
                        :status, :worktree_path,
                        (SELECT COUNT(*) FROM subtasks
                          WHERE run_id = :run_id AND story_id = :story_id))
                ON CONFLICT(run_id, story_id, card_id) DO UPDATE SET
                    branch=excluded.branch,
                    base_branch=excluded.base_branch,
                    status=excluded.status,
                    worktree_path=excluded.worktree_path
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": subtask.card_id,
                    "branch": subtask.branch,
                    "base_branch": subtask.base_branch,
                    "status": subtask.status,
                    "worktree_path": _text(subtask.worktree_path),
                },
            )

    def write_phase(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase: PhaseRun) -> None:
        """Upsert the `phases` row of `phase` under `card_id` of `story_id` in `run_id`, placed after that card's phases
        already written; its `attempts` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO phases (project_id, run_id, story_id, card_id, name, kind,
                                    status, started_at, ended_at, detail, position)
                VALUES (:project_id, :run_id, :story_id, :card_id, :name, :kind, :status,
                        :started_at, :ended_at, :detail,
                        (SELECT COUNT(*) FROM phases
                          WHERE run_id = :run_id AND story_id = :story_id
                            AND card_id = :card_id))
                ON CONFLICT(run_id, story_id, card_id, name) DO UPDATE SET
                    kind=excluded.kind,
                    status=excluded.status,
                    started_at=excluded.started_at,
                    ended_at=excluded.ended_at,
                    detail=excluded.detail
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": card_id,
                    "name": phase.name,
                    "kind": phase.kind,
                    "status": phase.status,
                    "started_at": iso(phase.started_at),
                    "ended_at": iso(phase.ended_at),
                    "detail": phase.detail,
                },
            )

    def write_attempt(
        self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase_name: str, attempt: Attempt
    ) -> None:
        """Upsert the `attempts` row of `attempt` (keyed by its `n`) under phase `phase_name` of `card_id` of `story_id`
        in `run_id`."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO attempts (project_id, run_id, story_id, card_id, phase, n,
                                      status, exit_code, duration,
                                      prompt_path, result_path, stdout_path, dispatch)
                VALUES (:project_id, :run_id, :story_id, :card_id, :phase, :n, :status,
                        :exit_code, :duration,
                        :prompt_path, :result_path, :stdout_path, :dispatch)
                ON CONFLICT(run_id, story_id, card_id, phase, n) DO UPDATE SET
                    status=excluded.status,
                    exit_code=excluded.exit_code,
                    duration=excluded.duration,
                    prompt_path=excluded.prompt_path,
                    result_path=excluded.result_path,
                    stdout_path=excluded.stdout_path,
                    dispatch=excluded.dispatch
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": card_id,
                    "phase": phase_name,
                    "n": attempt.n,
                    "status": attempt.status,
                    "exit_code": attempt.exit_code,
                    "duration": attempt.duration,
                    "prompt_path": _text(attempt.prompt_path),
                    "result_path": _text(attempt.result_path),
                    "stdout_path": _text(attempt.stdout_path),
                    "dispatch": json.dumps(attempt.dispatch.model_dump(mode="json"), sort_keys=True),
                },
            )


def _text(value: Path | None) -> str | None:
    return None if value is None else str(value)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_rows.py`
Expected: `16 passed` (5 + 2 + 5 + 3 + 1).

- [ ] **Step 6: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `5146 passed` (5130 before this card + 16), `All checks passed!`, `OK: no violations`. `xarch` must not list `DbRunRows` under `strict:` (each method is reached by `R`). If `xarch check` refuses `unlit.modules.runs.contract` or `unlit.kernel.logic.iso` in this adapter, stop and report it: do not loosen the profile.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_rows.py tests/modules/runstore/adapters/test_db_run_rows.py
git commit -m "runstore: DbRunRows, the five row upserts of a run's tree (fcd8d458)"
```

---

### Task 2: `DbRunStore` records the run, stories, subtasks, phases and attempts

**Files:**
- Modify: `unlit/modules/runstore/adapters/db_run_store.py` (imports `:1-20`; class docstring `:53-63`; `__init__` `:65-89`; `open` `:91-114`; new methods after `inherit_across_fork`, before `_drain`)
- Modify: `tests/modules/runstore/adapters/test_db_run_store.py` (imports `:1-27`; helpers `:29-50`; constructions at `:217` and `:490`; new helpers and tests appended at the end of the file)

**Interfaces:**
- Consumes: `DbRunRows` and its five `write_*` (Task 1); `DbEvents.insert(*, project_id, run_id, ts, kind, payload, source, story_id=None, card_id=None, phase=None, attempt=None) -> EventRow` and `DbEvents.read(...)`, `DbEvents.run_lines(run_id)` (`db_events.py`); `EventRow.journal_line() -> JournalLine`; `JournalLine.ts_text(datetime) -> str`; `Clock.now() -> datetime` (`unlit/kernel/time.py`); `DbRunStore.submit(body, *, operation, fenced=False, after_commit=None, coalesce=False)`.
- Produces:
  ```python
  DbRunStore(client, database, leases, events, rows, clock, retry, run_id, project_id)
  DbRunStore.open(client, database, projects, leases, events, rows, clock, retry, repo_dir, run_id, now) -> DbRunStore
  DbRunStore.record_run(run: Run) -> JournalLine
  DbRunStore.record_story(story: StoryRun) -> JournalLine
  DbRunStore.record_subtask(story_id: str, subtask: SubtaskRun) -> JournalLine
  DbRunStore.record_phase(story_id: str, card_id: str, phase: PhaseRun) -> JournalLine
  DbRunStore.record_attempt(story_id: str, card_id: str, phase_name: str, attempt: Attempt) -> JournalLine
  ```

- [ ] **Step 1: Update the test file's imports and helpers to the new constructor**

In `tests/modules/runstore/adapters/test_db_run_store.py`, replace the import block (`:1-27`, through `from unlit.modules.runstore.domain.lease_row import LeaseRow`) with:

```python
import gc
import json
import os
import re
import signal
import sqlite3
import threading
import time
import warnings
import weakref
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Attempt, Dispatch, HarnessAssignment, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.errors import RETRY_ATTEMPTS, LeaseLostError, StoreBusyError, StoreSchemaError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.store_layout import StoreLayout
```

Then replace `_open` and `_store` (`:41-50`) with the block below. `_Ticks` and `_BusyAfterInsert` go **before** `_open`, because `_open`'s annotations name `_Ticks` and are evaluated when the function is defined:

```python
class _Ticks:
    """A clock whose every reading is `NOW` plus one more second than the last; it keeps each reading and the name of the
    thread that read it."""

    def __init__(self) -> None:
        self.readings: list[datetime] = []
        self.threads: list[str] = []

    def now(self) -> datetime:
        reading = NOW + timedelta(seconds=len(self.readings) + 1)
        self.readings.append(reading)
        self.threads.append(threading.current_thread().name)
        return reading


class _BusyAfterInsert(DbEvents):
    """`DbEvents` whose first insert lands and then raises SQLite busy; every insert appends to `calls`."""

    def __init__(self, store: SqliteClient, calls: list[int]) -> None:
        super().__init__(store)
        self.calls = calls

    def insert(self, **fields: Any) -> EventRow:
        row = super().insert(**fields)
        self.calls.append(1)
        if len(self.calls) == 1:
            raise _busy()
        return row


def _open(
    tmp_path: Path,
    repo: Path,
    run_id: str,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
) -> DbRunStore:
    client, database = _parts(tmp_path)
    retry = BusyRetry() if retry is None else retry
    clock = _Ticks() if clock is None else clock
    return DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        DbLeases(client),
        events(client),
        DbRunRows(client),
        clock,
        retry,
        repo,
        run_id,
        NOW,
    )


def _store(
    tmp_path: Path,
    run_id: str = RUN_A,
    retry: BusyRetry | None = None,
    *,
    clock: _Ticks | None = None,
    events: Callable[[SqliteClient], DbEvents] = DbEvents,
) -> DbRunStore:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    return _open(tmp_path, repo, run_id, retry, clock=clock, events=events)
```

In `test_project_id_and_run_id_are_set_by_the_constructor_and_read_only` replace
`store = DbRunStore(client, database, DbLeases(client), BusyRetry(), RUN_A, 7)` with
`store = DbRunStore(client, database, DbLeases(client), DbEvents(client), DbRunRows(client), _Ticks(), BusyRetry(), RUN_A, 7)`.

In `test_a_db_adapter_called_in_a_job_joins_its_transaction` replace
`store = DbRunStore.open(client, database, DbProjects(client, LocalFiles()), leases, BusyRetry(), repo, RUN_A, NOW)` with:

```python
    store = DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        leases,
        DbEvents(client),
        DbRunRows(client),
        _Ticks(),
        BusyRetry(),
        repo,
        RUN_A,
        NOW,
    )
```

No assertion of an existing test changes.

- [ ] **Step 2: Run the file to verify the constructions fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py`
Expected: most tests FAIL with `TypeError: DbRunStore.open() takes 9 positional arguments but 12 were given` (and `DbRunStore.__init__() takes 7 positional arguments but 10 were given` for the constructor test).

- [ ] **Step 3: Append the models and read-back helpers to the test file**

Append to the end of `tests/modules/runstore/adapters/test_db_run_store.py`:

```python
def _run(repo: Path, run_id: str = RUN_A, status: str = "started") -> Run:
    return Run(
        id=run_id,
        workflow="milestone",
        repo_dir=repo,
        base_branch="main",
        branch_prefix="m1/",
        status=status,
        started_at=NOW,
        config=RunConfig(max_concurrent_stories=2, harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")}),
    )


def _attempt(repo: Path, n: int, **fields: Any) -> Attempt:
    return Attempt(
        n=n,
        dispatch=Dispatch(
            harness="claude",
            model="sonnet",
            role="coder",
            cwd=repo,
            prompt_path=repo / "prompt.txt",
            result_path=repo / "result.json",
        ),
        **fields,
    )


def _subtask(card_id: str, status: str = "started") -> SubtaskRun:
    return SubtaskRun(card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status)


_STORY = StoryRun(card_id="story-a", title="Fundações — ü", level=0, status="started")

_SUBTASK = SubtaskRun(
    card_id="card-a",
    branch="m1/task-card-a",
    base_branch="main",
    status="started",
    worktree_path=Path("/repo/.claude/worktrees/m1/task-card-a"),
)

_PHASE = PhaseRun(name="implement", kind="agent", status="started", started_at=NOW)


def _events(tmp_path: Path, run_id: str = RUN_A) -> list[EventRow]:
    observer = _parts(tmp_path)[0]
    try:
        return DbEvents(observer).read(run_id=run_id)
    finally:
        observer.close()


def _lines(tmp_path: Path, run_id: str = RUN_A) -> list[JournalLine]:
    observer = _parts(tmp_path)[0]
    try:
        return DbEvents(observer).run_lines(run_id)
    finally:
        observer.close()


def _count(tmp_path: Path, table: str) -> int:
    return _observe(tmp_path, lambda connection: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _row(tmp_path: Path, table: str) -> dict[str, Any]:
    return _observe(tmp_path, lambda connection: dict(connection.execute(f"SELECT * FROM {table}").fetchone()))


def _refuse(tmp_path: Path, table: str) -> None:
    def create(connection: sqlite3.Connection) -> None:
        connection.execute(
            f"CREATE TRIGGER refuse_{table} BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, '{table} refused'); END"
        )
        connection.commit()

    _observe(tmp_path, create)


def _allow(tmp_path: Path, table: str) -> None:
    def drop(connection: sqlite3.Connection) -> None:
        connection.execute(f"DROP TRIGGER refuse_{table}")
        connection.commit()

    _observe(tmp_path, drop)


def _record_all(store: DbRunStore, repo: Path) -> list[JournalLine]:
    return [
        store.record_run(_run(repo)),
        store.record_story(_STORY),
        store.record_subtask("story-a", _SUBTASK),
        store.record_phase("story-a", "card-a", _PHASE),
        store.record_attempt("story-a", "card-a", "implement", _attempt(repo, 1, status="ok", exit_code=0, duration=4.5)),
    ]


def _journal_texts(torn: bool) -> list[str]:
    texts = [
        JournalLine(seq=seq, ts=NOW, run_id=RUN_A, event="run_upsert", payload={"n": seq}).model_dump_json()
        for seq in range(1, 6)
    ]
    return [*texts[:2], "{torn", *texts[2:]] if torn else texts
```

- [ ] **Step 4: Append the recording tests, first half (spec `S` 1-9)**

Append to the end of the same file:

```python
def test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        returned = _record_all(store, repo)
    finally:
        store.close()

    names = sorted(path.name for path in (tmp_path / "data").iterdir())
    assert [line.seq for line in returned] == [1, 2, 3, 4, 5]
    assert returned == _lines(tmp_path)
    assert returned == [event.journal_line() for event in _events(tmp_path)]
    assert [name for name in names if not name.startswith("runs.db")] == []
    assert list(repo.iterdir()) == []
    assert not StoreLayout(tmp_path / "data").journal_path(RUN_A).exists()


@pytest.mark.parametrize("texts", [
    pytest.param(None, id="no-file"),
    pytest.param(_journal_texts(torn=False), id="valid-file"),
    pytest.param(_journal_texts(torn=True), id="torn-middle-line"),
])
def test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone(tmp_path, texts):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()
    path = StoreLayout(tmp_path / "data").journal_path(RUN_A)
    written = None if texts is None else "".join(text + "\n" for text in texts).encode("utf-8")
    if written is not None:
        path.parent.mkdir(parents=True)
        path.write_bytes(written)

    reopened = _store(tmp_path)
    try:
        line = reopened.record_story(_STORY)
    finally:
        reopened.close()

    assert line.seq == 2
    assert [event.run_seq for event in _events(tmp_path)] == [1, 2]
    assert (path.read_bytes() if path.exists() else None) == written


def test_a_journal_path_that_is_a_directory_does_not_stop_a_record(tmp_path):
    path = StoreLayout(tmp_path / "data").journal_path(RUN_A)
    path.mkdir(parents=True)
    store = _store(tmp_path)
    try:
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert line.seq == 1
    assert path.is_dir()


_RECORDS = [
    pytest.param(
        lambda store, repo: store.record_run(_run(repo)),
        "run_upsert",
        (None, None, None, None),
        lambda repo: _run(repo).model_dump(mode="json", exclude={"stories"}),
        "runs",
        id="run",
    ),
    pytest.param(
        lambda store, repo: store.record_story(_STORY),
        "story_upsert",
        ("story-a", None, None, None),
        lambda repo: _STORY.model_dump(mode="json", exclude={"subtasks"}),
        "stories",
        id="story",
    ),
    pytest.param(
        lambda store, repo: store.record_subtask("story-a", _SUBTASK),
        "subtask_upsert",
        ("story-a", "card-a", None, None),
        lambda repo: _SUBTASK.model_dump(mode="json", exclude={"phases"}),
        "subtasks",
        id="subtask",
    ),
    pytest.param(
        lambda store, repo: store.record_phase("story-a", "card-a", _PHASE),
        "phase_upsert",
        ("story-a", "card-a", "implement", None),
        lambda repo: _PHASE.model_dump(mode="json", exclude={"attempts"}),
        "phases",
        id="phase",
    ),
    pytest.param(
        lambda store, repo: store.record_attempt("story-a", "card-a", "implement", _attempt(repo, 1)),
        "attempt_upsert",
        ("story-a", "card-a", "implement", 1),
        lambda repo: _attempt(repo, 1).model_dump(mode="json"),
        "attempts",
        id="attempt",
    ),
]


@pytest.mark.parametrize("record, kind, coordinates, payload, table", _RECORDS)
def test_a_record_commits_its_event_and_its_row_together(tmp_path, record, kind, coordinates, payload, table):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        line = record(store, repo)
        project_id = store.project_id
    finally:
        store.close()

    (event,) = _events(tmp_path)
    assert (event.kind, event.source, event.project_id, event.schema) == (kind, "live", project_id, 1)
    assert (event.story_id, event.card_id, event.phase, event.attempt) == coordinates
    assert event.payload == payload(repo)
    assert event.run_seq == line.seq == 1
    assert _count(tmp_path, table) == 1


def test_record_run_and_the_other_records_write_their_rows(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    try:
        returned = _record_all(store, repo)
    finally:
        store.close()

    run_row, phase_row, attempt_row = _row(tmp_path, "runs"), _row(tmp_path, "phases"), _row(tmp_path, "attempts")
    run_line, attempt_line = returned[0], returned[4]
    assert (run_row["workflow"], run_row["status"], run_row["repo_dir"]) == ("milestone", "started", str(repo))
    assert json.loads(run_row["config"])["max_concurrent_stories"] == 2
    assert (_count(tmp_path, "stories"), _count(tmp_path, "subtasks")) == (1, 1)
    assert (phase_row["kind"], phase_row["ended_at"]) == ("agent", None)
    assert (attempt_row["status"], attempt_row["exit_code"], attempt_row["duration"]) == ("ok", 0, 4.5)
    assert json.loads(attempt_row["dispatch"])["role"] == "coder"
    assert (attempt_line.story, attempt_line.card, attempt_line.phase, attempt_line.attempt) == ("story-a", "card-a", "implement", 1)
    assert [line.event for line in _lines(tmp_path)] == [
        "run_upsert",
        "story_upsert",
        "subtask_upsert",
        "phase_upsert",
        "attempt_upsert",
    ]
    assert (run_line.event, run_line.card, run_line.payload["workflow"]) == ("run_upsert", None, "milestone")
    assert "stories" not in run_line.payload


def test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        _refuse(tmp_path, "stories")
        with pytest.raises(sqlite3.IntegrityError, match="stories refused"):
            store.record_story(_STORY)
        kinds = [event.kind for event in _events(tmp_path)]
        stories = _count(tmp_path, "stories")
        served = store.record_subtask("story-a", _SUBTASK)
        _allow(tmp_path, "stories")
        line = store.record_story(_STORY)
    finally:
        store.close()

    assert kinds == ["run_upsert"]
    assert stories == 0
    assert (served.seq, line.seq) == (2, 3)


def test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on(tmp_path):
    expected = (
        f"store is bound to run {RUN_A!r} but was handed run {RUN_B!r}: the row is keyed by the store's id while the"
        " journal payload keeps the model's, so the two stores would disagree about which run this is"
    )
    store = _store(tmp_path)
    try:
        with pytest.raises(ValueError, match=re.escape(expected)) as caught:
            store.record_run(_run(tmp_path / "repo", run_id=RUN_B))
        events = _events(tmp_path)
        runs = _count(tmp_path, "runs")
        line = store.record_story(_STORY)
    finally:
        store.close()

    assert str(caught.value) == expected
    assert (events, runs) == ([], 0)
    assert line.seq == 1


def test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread(tmp_path):
    ticks = _Ticks()
    store = _store(tmp_path, clock=ticks)
    try:
        lines = [
            store.record_run(_run(tmp_path / "repo")),
            store.record_story(_STORY),
            store.record_subtask("story-a", _SUBTASK),
        ]
    finally:
        store.close()

    events = _events(tmp_path)
    assert [line.seq for line in lines] == [event.run_seq for event in events] == [1, 2, 3]
    assert [event.ts for event in events] == [JournalLine.ts_text(reading) for reading in ticks.readings]
    assert events[0].ts == "2026-10-07T12:00:01Z"
    assert [line.ts for line in lines] == ticks.readings
    assert [line.ts.utcoffset() for line in lines] == [timedelta(0)] * 3
    assert ticks.threads == ["unlit-store-writer-run-2026-10-07-01"] * 3


def test_each_run_numbers_its_own_events_from_one(tmp_path):
    first, second = _store(tmp_path, RUN_A), _store(tmp_path, RUN_B)
    try:
        first.record_run(_run(tmp_path / "repo"))
        first.record_story(_STORY)
        line = second.record_run(_run(tmp_path / "repo", run_id=RUN_B))
    finally:
        first.close()
        second.close()

    assert line.seq == 1
    assert [(event.run_id, event.run_seq) for event in _events(tmp_path, RUN_B)] == [(RUN_B, 1)]
```

The `no-file` row writes no journal file; the two file rows write it and check its bytes afterwards.

- [ ] **Step 5: Append the recording tests, second half (spec `S` 10-19)**

Append to the end of the same file:

```python
def test_a_busy_re_run_of_a_record_writes_one_event_and_one_row(tmp_path):
    pauses: list[float] = []
    calls: list[int] = []
    ticks = _Ticks()
    store = _store(
        tmp_path, retry=_retry(pauses), clock=ticks, events=lambda client: _BusyAfterInsert(client, calls)
    )
    try:
        line = store.record_run(_run(tmp_path / "repo"))
    finally:
        store.close()

    assert (len(calls), len(pauses), len(ticks.readings)) == (2, 1, 2)
    assert line.seq == 1
    assert line.ts == ticks.readings[1]
    assert [event.run_seq for event in _events(tmp_path)] == [1]
    assert _lines(tmp_path) == [line]
    assert _count(tmp_path, "runs") == 1


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("cancelled", id="legacy-spelling"),
])
def test_a_canceled_status_is_stored_as_the_model_holds_it(tmp_path, status):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo", status=status))
    finally:
        store.close()

    (event,) = _events(tmp_path)
    (line,) = _lines(tmp_path)
    assert (event.payload["status"], line.payload["status"], _row(tmp_path, "runs")["status"]) == ("canceled",) * 3


def test_a_legacy_cancelled_event_is_stored_verbatim(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    client, database = _parts(tmp_path)
    events = DbEvents(client)
    store = DbRunStore.open(
        client,
        database,
        DbProjects(client, LocalFiles()),
        DbLeases(client),
        events,
        DbRunRows(client),
        _Ticks(),
        BusyRetry(),
        repo,
        RUN_A,
        NOW,
    )
    try:
        event = store.submit(
            lambda connection: events.insert(
                project_id=store.project_id,
                run_id=RUN_A,
                ts=JournalLine.ts_text(NOW),
                kind="run_upsert",
                payload={"status": "cancelled"},
                source="live",
            ),
            operation="seed",
        )
    finally:
        store.close()

    (stored,) = _events(tmp_path)
    (line,) = _lines(tmp_path)
    assert event.journal_line().payload == stored.payload == line.payload == {"status": "cancelled"}


def test_a_node_recorded_again_is_updated_in_place_in_its_first_position(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        store.record_story(_STORY)
        store.record_subtask("story-a", _subtask("fdebc746"))
        store.record_subtask("story-a", _subtask("1535b285"))
        store.record_subtask("story-a", _subtask("fdebc746", "done"))
        store.record_subtask("story-a", _subtask("1535b285", "failed"))
    finally:
        store.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute(
        "SELECT card_id, status FROM subtasks WHERE run_id = ? AND story_id = ? ORDER BY position", (RUN_A, "story-a")
    )])
    assert rows == [("fdebc746", "done"), ("1535b285", "failed")]


def test_run_status_transitions_replace_the_single_run_row(tmp_path):
    store = _store(tmp_path)
    try:
        store.record_run(_run(tmp_path / "repo"))
        store.record_run(_run(tmp_path / "repo", status="done"))
    finally:
        store.close()

    rows = _observe(tmp_path, lambda connection: [tuple(row) for row in connection.execute("SELECT id, status FROM runs")])
    assert rows == [(RUN_A, "done")]
    assert len(_lines(tmp_path)) == 2


def test_a_record_on_a_closed_store_raises_and_appends_nothing(tmp_path):
    store = _store(tmp_path)
    store.record_run(_run(tmp_path / "repo"))
    store.close()

    with pytest.raises(sqlite3.ProgrammingError, match="Cannot operate on a closed database"):
        store.record_story(_STORY)

    assert [event.kind for event in _events(tmp_path)] == ["run_upsert"]


def test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row(tmp_path):
    store = _store(tmp_path)
    try:
        _seed_lease(tmp_path, "t1", store.project_id)
        store.bind_lease("t1")
        _steal(tmp_path)
        with pytest.raises(LeaseLostError) as caught:
            store.record_story(_STORY)
    finally:
        store.close()

    assert (caught.value.run_id, caught.value.holder) == (RUN_A, None)
    assert _events(tmp_path) == []
    assert _count(tmp_path, "stories") == 0


def test_record_jobs_never_batch(tmp_path):
    store = _store(tmp_path)
    statements = _traced(store)
    try:
        with _Gate(store):
            statements.clear()
            callers = _enqueue_in_order(store, [
                _coalesced(store, _inserting("never-1")),
                lambda: store.record_story(_STORY),
                _coalesced(store, _inserting("never-2")),
            ])
        _wait_all(callers)
    finally:
        store.close()

    assert [caller.error for caller in callers] == [None] * 3
    assert _begins(statements) == 3
    assert _savepoints(statements) == 0
    assert [line.event for line in _lines(tmp_path)] == ["story_upsert"]


def test_concurrent_record_calls_all_land(tmp_path):
    repo = tmp_path / "repo"
    store = _store(tmp_path)
    start = threading.Barrier(4)

    def record_ten(worker: int) -> None:
        start.wait(TIMEOUT)
        for i in range(10):
            store.record_attempt("story-a", "card-a", "implement", _attempt(repo, worker * 10 + i + 1))

    try:
        callers = [_Caller(record_ten, worker) for worker in range(4)]
        _wait_all(callers)
    finally:
        store.close()

    lines = _lines(tmp_path)
    assert [caller.error for caller in callers] == [None] * 4
    assert [line.event for line in lines] == ["attempt_upsert"] * 40
    assert sorted(line.seq for line in lines) == list(range(1, 41))
    assert sorted(line.attempt for line in lines) == list(range(1, 41))
    assert _count(tmp_path, "attempts") == 40


def test_a_record_from_inside_a_job_raises_instead_of_deadlocking(tmp_path):
    store = _store(tmp_path)
    try:
        call = _Caller(store.submit, lambda connection: store.record_story(_STORY), operation="outer").wait()
    finally:
        store.close()

    assert isinstance(call.error, RuntimeError)
    assert str(call.error).startswith("record_story: ")
```

- [ ] **Step 6: Run the file to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py`
Expected: FAIL — the `TypeError` of Step 2 on every test that opens a store.

- [ ] **Step 7: Give `DbRunStore` its new collaborators**

In `unlit/modules/runstore/adapters/db_run_store.py`, replace the `unlit` import lines (`:14-20`) with:

```python
from unlit.infra.sql.client import SqliteClient
from unlit.infra.sql.transactions import immediate, is_busy
from unlit.kernel.time import Clock
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.runs_database import BUSY_TIMEOUT_SECONDS, RunsDatabase
from unlit.modules.runstore.domain.errors import LeaseLostError
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.journal import EventKind, JournalLine
```

Replace the class docstring's last sentence block so the docstring reads (the first six sentences unchanged, one paragraph added at the end):

```python
    """Every write to a run's rows in the run database, as a job on one writer thread, under the lease fence.

    Every write is one job on the store's single writer thread, run in the order it was submitted, inside a
    `BEGIN IMMEDIATE` transaction that is re-run from its start while SQLite is busy. Jobs that may batch and wait in
    the queue together share one transaction, each inside a savepoint of its own, so one that raises fails only its own
    caller. The calling thread blocks until its job's transaction has committed or given up and gets the job's result
    or exception. Once a token is bound,
    every fenced job first checks, inside its transaction, that the token still holds the run's lease. Reads run on the
    calling thread, on a separate read-only connection: they see only committed rows and never wait for a write. A
    store inherited by a forked child process is inert: every write and read raises `sqlite3.ProgrammingError`, and
    `close` touches neither connection, so the child opens a store of its own.

    Each `record_*` records one node of the run's tree as one fenced job that never batches: one live event of the
    node's kind, numbered one past the run's highest `run_seq` and stamped with the clock read inside the job, and the
    node's row, committed together; it returns the committed event as a journal line. A busy re-run reads the clock
    again and returns the committed attempt's line. Whatever the event insert or the row write raises reaches the caller
    unchanged, with neither committed and no `run_seq` spent. Nothing is written or read outside the database.
    """
```

Replace `__init__`'s signature and body start (`:65-79`) with:

```python
    def __init__(
        self,
        client: SqliteClient,
        database: RunsDatabase,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        clock: Clock,
        retry: BusyRetry,
        run_id: str,
        project_id: int,
    ) -> None:
        self._client = client
        self._database = database
        self._leases = leases
        self._events = events
        self._rows = rows
        self._clock = clock
        self._retry = retry
```

(the rest of `__init__`, from `self._run_id = run_id`, is unchanged).

Replace `open` (`:91-114`) with:

```python
    @classmethod
    def open(
        cls,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        clock: Clock,
        retry: BusyRetry,
        repo_dir: Path,
        run_id: str,
        now: datetime,
    ) -> "DbRunStore":
        """A store of `run_id` bound to `repo_dir`'s `projects` row, inserted with `now` when there is none.

        `client` and `database` name the same file, and `projects`, `leases`, `events` and `rows` work over `client`;
        `clock` stamps every recorded event. The file is created, stamped and given a store id first; a file stamped by
        a newer `unlit` raises `StoreSchemaError` with its bytes unchanged. The row is committed before the store exists,
        so every run of one project shares one id, and spellings of one folder share one row. No connection is left
        open, whatever happens, and nothing is created beside the database file.
        """
        database.open_db().close()
        try:
            with client.connect() as connection:
                project_id = projects.register(repo_dir, now)
                connection.commit()
        finally:
            client.close()
        return cls(client, database, leases, events, rows, clock, retry, run_id, project_id)
```

- [ ] **Step 8: Add `_insert_event` and the five records**

In the same file, insert these methods right after `inherit_across_fork` and before `_drain`:

```python
    def record_run(self, run: Run) -> JournalLine:
        """Record `run`: a `run_upsert` event whose payload is `run` without its `stories`, and the run's `runs` row.

        `run.id` must be this store's `run_id`: another raises `ValueError` and nothing is committed. Raises as `submit`
        does, `LeaseLostError` once the bound token lost the lease.
        """
        payload = run.model_dump(mode="json", exclude={"stories"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("run_upsert", payload)
            if run.id != self._run_id:
                raise ValueError(
                    f"store is bound to run {self._run_id!r} but was handed run {run.id!r}: the row is keyed by the"
                    " store's id while the journal payload keeps the model's, so the two stores would disagree about"
                    " which run this is"
                )
            self._rows.write_run(project_id=self._project_id, run_id=self._run_id, run=run)
            return event.journal_line()

        return self.submit(job, operation="record_run", fenced=True)

    def record_story(self, story: StoryRun) -> JournalLine:
        """Record `story`: a `story_upsert` event at `story.card_id` whose payload is `story` without its `subtasks`,
        and its `stories` row. Raises as `submit` does, `LeaseLostError` once the bound token lost the lease."""
        payload = story.model_dump(mode="json", exclude={"subtasks"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("story_upsert", payload, story_id=story.card_id)
            self._rows.write_story(project_id=self._project_id, run_id=self._run_id, story=story)
            return event.journal_line()

        return self.submit(job, operation="record_story", fenced=True)

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> JournalLine:
        """Record `subtask` of `story_id`: a `subtask_upsert` event at `(story_id, subtask.card_id)` whose payload is
        `subtask` without its `phases`, and its `subtasks` row. Raises as `submit` does, `LeaseLostError` once the bound
        token lost the lease."""
        payload = subtask.model_dump(mode="json", exclude={"phases"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("subtask_upsert", payload, story_id=story_id, card_id=subtask.card_id)
            self._rows.write_subtask(project_id=self._project_id, run_id=self._run_id, story_id=story_id, subtask=subtask)
            return event.journal_line()

        return self.submit(job, operation="record_subtask", fenced=True)

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRun) -> JournalLine:
        """Record `phase` of `card_id` in `story_id`: a `phase_upsert` event at `(story_id, card_id, phase.name)` whose
        payload is `phase` without its `attempts`, and its `phases` row. Raises as `submit` does, `LeaseLostError` once
        the bound token lost the lease."""
        payload = phase.model_dump(mode="json", exclude={"attempts"})

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event("phase_upsert", payload, story_id=story_id, card_id=card_id, phase=phase.name)
            self._rows.write_phase(
                project_id=self._project_id, run_id=self._run_id, story_id=story_id, card_id=card_id, phase=phase
            )
            return event.journal_line()

        return self.submit(job, operation="record_phase", fenced=True)

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Attempt) -> JournalLine:
        """Record `attempt` of phase `phase_name` of `card_id` in `story_id`: an `attempt_upsert` event at
        `(story_id, card_id, phase_name, attempt.n)` whose payload is `attempt`, and its `attempts` row. Raises as
        `submit` does, `LeaseLostError` once the bound token lost the lease."""
        payload = attempt.model_dump(mode="json")

        def job(connection: sqlite3.Connection) -> JournalLine:
            event = self._insert_event(
                "attempt_upsert", payload, story_id=story_id, card_id=card_id, phase=phase_name, attempt=attempt.n
            )
            self._rows.write_attempt(
                project_id=self._project_id,
                run_id=self._run_id,
                story_id=story_id,
                card_id=card_id,
                phase_name=phase_name,
                attempt=attempt,
            )
            return event.journal_line()

        return self.submit(job, operation="record_attempt", fenced=True)
```

And insert this private method right after `_check_fence`:

```python
    def _insert_event(
        self,
        kind: EventKind,
        payload: dict[str, Any],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> EventRow:
        return self._events.insert(
            project_id=self._project_id,
            run_id=self._run_id,
            ts=JournalLine.ts_text(self._clock.now()),
            kind=kind,
            payload=payload,
            source="live",
            story_id=story_id,
            card_id=card_id,
            phase=phase,
            attempt=attempt,
        )
```

Do not add a `_record(..., write_row)` helper: `guards.no-callbacks` refuses calling a callable parameter (Departure 1).

- [ ] **Step 9: Run the file to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py`
Expected: `92 passed` (66 before + 19 new tests, 26 collected items: `S` 2 has 3 rows, `S` 4 has 5, `S` 11 has 2).

- [ ] **Step 10: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `5172 passed` (5146 + 26), `All checks passed!`, `OK: no violations` (a dry run of this task's code gave exactly that). If `ruff check` reports only import order (`I001`), run `uv run ruff check --fix` and re-run. If `xarch` lists a `record_*` as `pass-through` under `strict:` (it should not: each body has a nested `def` and a call on `self` directly, not on a collaborator), follow its `fix:` line without changing behaviour. If a guard refuses `unlit.kernel.time.Clock` in this adapter, stop and report it.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runstore/adapters/db_run_store.py tests/modules/runstore/adapters/test_db_run_store.py
git commit -m "runstore: DbRunStore records the run, stories, subtasks, phases and attempts, one fenced job each (fcd8d458)"
```

---

### Task 3: The test maps and `README.md`

**Files:**
- Modify: `docs/project/engine-test-map/test_writer.md` (`:3`, Findings `:30-35`, `:40`, new 15-19 after `:51`; *Where each name went* `:55-71`; `:75`; rows `:112-122`, `:136`, `:140`, `:142`; Counts `:163`; *Added* `:167-190`)
- Modify: `docs/project/engine-test-map/test_store.md` (`:3`, Finding 1 `:7-8`, *Where each name went* `:19-26`, 13 rows, Counts `:273`)
- Modify: `docs/project/engine-test-map/test_events.md` (Finding 4, `:17-19`)
- Modify: `docs/project/engine-test-map/test_contention.md` (Finding 1, `:7-12`)
- Modify: `docs/project/engine-test-map/README.md` (table `:233-234`; items 21, 35, 65, 69; new items 72-76; test_store items renumbered 77-80, 77 reworded; *Not yet brought over* sentence `:451`)

**Interfaces:**
- Consumes: the test names of Tasks 1-2 exactly as written there.
- Produces: nothing code uses.

Line numbers are those before this task; find each line by its text.

- [ ] **Step 1: `test_writer.md`: header, findings**

Replace `Source: \`am\` at \`74cc2a0\`, \`tests/store/test_writer.py\`. Card \`0eefeca7\`.` with
`Source: \`am\` at \`74cc2a0\`, \`tests/store/test_writer.py\`. Cards \`0eefeca7\`, \`fcd8d458\`.`

Replace Finding 8 (both lines) with:

```markdown
8. `_log` and `_node_lines` sit in `am:35-505` but have no caller until cards 03.2.4.4 and 03.2.5.1. Those cards.
```

Replace Finding 12 with:

```markdown
12. 26 rows are `left` for cards 03.2.4.4 and 03.2.5.1. Card 03.2.5.1.
```

After Finding 14 (ends `... Flagged for the maintainer.`), append:

```markdown
15. `_insert_event` stamps the event with an injected `Clock` (`unlit.kernel.time.Clock`, `DbRunStore`'s `clock`), not
    `datetime.now(timezone.utc)`; it is still read inside the job, so a busy re-run reads it again
    (`S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread`,
    `S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`). Flagged for the maintainer.
16. The five row writers (`am:571-745`) are a sibling adapter, `DbRunRows`
    (`unlit/modules/runstore/adapters/db_run_rows.py`), with public `write_run`, `write_story`, `write_subtask`,
    `write_phase` and `write_attempt`, built outside `DbRunStore` like `DbLeases`; `_text` is its private helper. The
    SQL is `am`'s; `R` proves every column, the upsert and `position`. Flagged for the maintainer.
17. `DbRunStore(client, database, leases, events, rows, clock, retry, run_id, project_id)` and
    `DbRunStore.open(client, database, projects, leases, events, rows, clock, retry, repo_dir, run_id, now)` take
    `events` (`DbEvents`), `rows` (`DbRunRows`) and `clock` after `leases`; `events` and `rows` work over the store's
    `client`, so they join the job's transaction; `open` keeps `now` for the `projects` row. Flagged for the
    maintainer.
18. Failures `am` forced by monkeypatching private writers are forced through public input: a
    `RAISE(ABORT)` trigger on `stories` makes the row write fail after the event insert
    (`S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`), and a `DbEvents` subclass busy once after its
    insert makes the job re-run (`S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`). Flagged for the
    maintainer.
19. `_record` (`am:472-504`) is not a function of its own: `guards.no-callbacks` refuses a call of a callable
    parameter (`write_row(conn)`), so each `record_*` submits its own fenced job, which inserts the event, writes the
    row and returns `event.journal_line()` in `am`'s order. Behaviour unchanged. Flagged for the maintainer.
```

- [ ] **Step 2: `test_writer.md`: *Where each name went***

Replace the row `| \`Store.__init__(conn, run_id, project_id)\` | ... |` with:

```markdown
| `Store.__init__(conn, run_id, project_id)` | `DbRunStore(client, database, leases, events, rows, clock, retry, run_id, project_id)` (Findings 4, 13, 17) |
```

Replace the row `| \`Store.open(root, run_id)\` | ... |` with:

```markdown
| `Store.open(root, run_id)` | `DbRunStore.open(client, database, projects, leases, events, rows, clock, retry, repo_dir, run_id, now)` (Findings 10, 13, 17) |
```

Replace the row `| \`_text\`, \`_log\`, \`_node_lines\`, \`_insert_event\`, \`_record\` | their cards (Finding 8) |` with these rows:

```markdown
| `_log`, `_node_lines` | their cards (Finding 8) |
| `record_run`, `record_story`, `record_subtask`, `record_phase`, `record_attempt`, `_insert_event` | `DbRunStore`, same names |
| `_record` | the fenced job each `record_*` submits (Finding 19) |
| `_text`, `_write_run_row`, `_write_story_row`, `_write_subtask_row`, `_write_phase_row`, `_write_attempt_row` | `DbRunRows`: `_text`, `write_run`, `write_story`, `write_subtask`, `write_phase`, `write_attempt` (Finding 16) |
| `datetime.now(timezone.utc)` in `_insert_event` | `clock.now()` (Finding 15) |
| `store_events.insert`, `store_events.journal_line`, `store_events.read`, `store_events.run_lines`, `eventlines.run_lines` | `DbEvents.insert`, `EventRow.journal_line`, `DbEvents.read`, `DbEvents.run_lines` (read through an observer client in `S`) |
| `eventlines.journal_file` | `StoreLayout(data_dir).journal_path` |
```

In the row that starts `| \`_STORE_LEAVES\`, \`_WRITER_MAY_IMPORT\``, delete `\`_run\`, \`_attempt\`, \`_count\`, \`_events\`, ` from its first cell, and add after it:

```markdown
| `_run`, `_attempt`, `_count`, `_events`, `_STORY`, `_SUBTASK`, `_PHASE` | test-local helpers of `S` (`_events` and `_count` read through an observer client); `S` adds `_lines`, `_row`, `_refuse`, `_allow`, `_record_all`, `_subtask`, `_journal_texts`, `_Ticks`, `_BusyAfterInsert` |
```

Replace `` `S` is `tests/modules/runstore/adapters/test_db_run_store.py`. `` (the line before the table) with:

```markdown
`S` is `tests/modules/runstore/adapters/test_db_run_store.py`; `R` is `tests/modules/runstore/adapters/test_db_run_rows.py`.
```

- [ ] **Step 3: `test_writer.md`: the rows**

Replace each of these rows (find by the `am` test name) with the line given:

```markdown
| `test_store_open_creates_nothing_under_runs:968` | reshaped | `S::test_open_creates_nothing_but_the_database` | the `record_run` half is `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` |
| `test_every_record_writes_no_journal_file_and_returns_the_committed_line:982` | reshaped | `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` | observer reads (`DbEvents.run_lines`, `DbEvents.read`) for the read connection; the journal path from `StoreLayout`; also nothing beside `runs.db` and nothing in the repo |
| `test_a_runs_existing_journal_file_is_left_byte_identical:1005` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | rows `valid-file`, `torn-middle-line`; `StoreLayout.journal_path` for `eventlines.journal_file` |
| `test_a_journal_path_that_is_a_directory_does_not_stop_a_record:1039` | reshaped | `S::test_a_journal_path_that_is_a_directory_does_not_stop_a_record` | `StoreLayout.journal_path` for `eventlines.journal_file` |
| `test_a_record_commits_its_event_and_its_row_together:1098` | reshaped | `S::test_a_record_commits_its_event_and_its_row_together` | rows `run`, `story`, `subtask`, `phase`, `attempt`; observer reads for the read connection |
| `test_a_failed_row_write_leaves_no_event_and_consumes_no_run_seq:1123` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger on `stories` for the monkeypatched `_write_story_row` (Finding 18) |
| `test_record_returns_the_line_numbered_by_the_events_table:1147` | reshaped | `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread` | an injected clock for the wall clock, read on the writer thread (Finding 15) |
| `test_each_run_numbers_its_own_events_from_one:1166` | moved | `S::test_each_run_numbers_its_own_events_from_one` | |
| `test_a_busy_re_run_of_a_record_writes_one_event_and_one_line:1183` | reshaped | `S::test_a_busy_re_run_of_a_record_writes_one_event_and_one_row` | a `DbEvents` subclass busy once after its insert and `_retry`, for the patched `_write_run_row` and `RETRY_FIRST_PAUSE` (Finding 18) |
| `test_a_canceled_status_is_stored_verbatim:1210` | reshaped | `S::test_a_canceled_status_is_stored_as_the_model_holds_it` | rows `canceled`, `legacy-spelling`; the `runs` row's status too |
| `test_a_legacy_cancelled_event_is_stored_verbatim:1223` | reshaped | `S::test_a_legacy_cancelled_event_is_stored_verbatim` | `submit` and the store's own `DbEvents` for `_submit` and `store_events.insert` |
| `test_record_jobs_never_batch:1763` | reshaped | `S::test_record_jobs_never_batch` | coalesced `submit`s for `beat` (card 03.2.4.4); no savepoint either |
| `test_a_lost_lease_writes_no_line_no_event_and_no_row:1881` | left | | `S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` proves the record half and `S::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` the fence half; `take_lease`: card 03.2.4.4 |
| `test_concurrent_record_calls_all_land:1929` | moved | `S::test_concurrent_record_calls_all_land` | |
```

- [ ] **Step 4: `test_writer.md`: counts and *Added***

Replace `Counts: Tests 85, Mapped 39 (moved 3, reshaped 36), Left 46, Added 13.` with
`Counts: Tests 85, Mapped 51 (moved 5, reshaped 46), Left 34, Added 20.`

At the end of the bullet list under `## Added` (after the `S::test_close_behind_a_lone_coalesced_job_runs_it_then_stops` bullet), append:

```markdown
- `S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`: the record half of `:1881`; no event,
  no `stories` row.
- `S::test_a_record_from_inside_a_job_raises_instead_of_deadlocking`: the `RuntimeError` names `record_story`.
- `R::test_each_row_is_written_with_its_columns`: rows `run`, `story`, `subtask`, `phase`, `attempt`; every column.
- `R::test_a_path_that_is_none_is_stored_as_null`: rows `worktree-path`, `attempt-paths`.
- `R::test_writing_a_row_again_updates_it_and_keeps_its_position`: rows `story`, `subtask`, `phase`, `run`,
  `attempt`; written again under another project, the `project_id` and `position` are kept.
- `R::test_position_counts_only_the_rows_siblings`: rows `stories-per-run`, `subtasks-per-story`, `phases-per-card`.
- `R::test_a_row_joins_the_callers_transaction`.
```

Verify the counts:

Run: `cd docs/project/engine-test-map && grep -c '^| \`test_.*| left |' test_writer.md; grep -c '^| \`test_.*| moved |' test_writer.md; grep -c '^| \`test_.*| reshaped |' test_writer.md; grep '^| \`test_.*| left |' test_writer.md | grep -c 'card 03.2'; grep -c 'card 03.2.4.2' test_writer.md; cd -`
Expected: `34`, `5`, `46`, `26`, `0`. If the third number differs, fix the counts line and Finding 12 to what the grep says.

- [ ] **Step 5: `test_store.md`**

Replace `Source: \`am\` at \`74cc2a0\`, \`tests/test_store.py\`. Card \`0eefeca7\`.` with
`Source: \`am\` at \`74cc2a0\`, \`tests/test_store.py\`. Cards \`0eefeca7\`, \`fcd8d458\`.`

Replace Finding 1 (both lines) with:

```markdown
1. The fence, the closed store and the writer thread are proved through `submit` (`S` 10, 26, 27, 44-46) and through
   `record_*` (`S::test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`,
   `S::test_a_record_on_a_closed_store_raises_and_appends_nothing`,
   `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread`), not yet through `save_checkpoint`,
   `enqueue_comment` or `rebuild_from_events`. Cards 03.2.4.3-03.2.5.1.
```

In *Where each name went*, after the `_SpyingConnection` row add:

```markdown
| `_run`, `_story`, `_subtask`, `_dispatch` | `_run`, `_STORY`, `_subtask`, `_attempt` in `S` |
```

Replace the 13 rows (find by `am` test name) with:

```markdown
| `test_a_resumed_store_continues_the_journal_sequence:103` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | row `no-file`; `record_story` for the second `record_run`; an observer read for `eventlines.run_lines` |
| `test_record_run_writes_the_journal_line_and_the_row:142` | reshaped | `S::test_record_run_and_the_other_records_write_their_rows` | the `runs` row read through an observer client, for `Store.connection` |
| `test_record_story_subtask_phase_and_attempt_write_their_rows:163` | reshaped | `S::test_record_run_and_the_other_records_write_their_rows` | the rows read through an observer client, for `Store.connection` |
| `test_a_failed_sqlite_write_leaves_neither_line_nor_event:244` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger for the replaced `_write_story_row`; observer reads for the reopened store |
| `test_recording_a_node_again_updates_it_without_duplicating_or_reordering:264` | reshaped | `S::test_a_node_recorded_again_is_updated_in_place_in_its_first_position` | an observer read for `Store.connection` |
| `test_run_status_transitions_replace_the_single_run_row:292` | reshaped | `S::test_run_status_transitions_replace_the_single_run_row` | observer reads for `Store.connection` and `eventlines.run_lines` |
| `test_recording_a_run_writes_nothing_into_the_repo_directory:306` | reshaped | `S::test_every_record_returns_the_committed_line_and_writes_nothing_outside_the_database` | the repo folder is read empty after the five records |
| `test_recording_a_run_whose_id_is_not_the_stores_run_id_is_refused:932` | reshaped | `S::test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` | the exact text; no event and no `runs` row |
| `test_every_record_inserts_its_event_and_writes_its_row_on_the_writer_thread:1992` | reshaped | `S::test_a_record_stamps_its_event_with_the_clock_read_on_the_writer_thread` | the injected clock records the thread that read it, for the monkeypatched `store_events.insert` and row writers; the row half is `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`'s atomicity |
| `test_a_failed_row_write_leaves_no_line_and_the_writer_serves_on:2118` | reshaped | `S::test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` | a `RAISE(ABORT)` trigger for the replaced row writer; the next record is the writer serving on |
| `test_a_record_on_a_closed_store_raises_and_appends_nothing:2142` | reshaped | `S::test_a_record_on_a_closed_store_raises_and_appends_nothing` | an observer read for `eventlines.run_lines`, a `runs` count for `load_run` |
| `test_a_refused_record_run_leaves_the_writer_serving:2154` | reshaped | `S::test_record_run_refuses_a_run_of_another_id_and_the_writer_serves_on` | the next record is the writer serving on |
| `test_a_resumed_store_numbers_its_next_record_from_the_events_table:5409` | reshaped | `S::test_a_reopened_store_numbers_from_the_events_table_and_leaves_a_journal_file_alone` | row `valid-file` |
```

Replace `Counts: Tests 234, Mapped 21, Left 213, Added 0.` with `Counts: Tests 234, Mapped 34, Left 200, Added 0.`

Run: `cd docs/project/engine-test-map && grep -c '^| \`test_.*| left |' test_store.md; grep -c 'card 03.2.4.2' test_store.md; cd -`
Expected: `200`, `0`.

- [ ] **Step 6: `test_events.md` Finding 4 and `test_contention.md` Finding 1**

In `test_events.md`, replace Finding 4 (the three lines starting `4. No test proves \`DbEvents\` on the writer's connection`) with:

```markdown
4. `DbEvents` on the writer's connection, `DbRunStore`'s `SqliteClient` connection on the file `RunsDatabase` opened,
   is proved through `record_*` (card `fcd8d458`): the event is inserted inside the record's transaction, numbered
   there, and rolled back with it (`tests/modules/runstore/adapters/test_db_run_store.py`:
   `test_a_record_commits_its_event_and_its_row_together`, `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`,
   `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`, `test_concurrent_record_calls_all_land`). This joins
   `test_db.md` Finding 4. What remains is card 03.2.5.1's (`load_run`, `replay_events`).
```

In `test_contention.md`, replace Finding 1 (the lines from `1. The tests drive \`BusyRetry\`` to `(\`load_run\`, \`replay_events\`) re-run these cases through the store.`) with:

```markdown
1. The tests drive `BusyRetry` and a `BEGIN IMMEDIATE` write with raw SQL on `runs.db`'s tables, not `am`'s `Store`.
   Through the store, card `fcd8d458` proves the `run_seq` of each write and the event line it returns after a busy
   re-run, after a failed row write and under concurrent callers (`tests/modules/runstore/adapters/test_db_run_store.py`:
   `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`,
   `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`, `test_concurrent_record_calls_all_land`).
   `load_run` after a retried write and `replay_events == load_run` after a crash are not proved yet. Card 03.2.5.1
   (`load_run`, `replay_events`).
```

- [ ] **Step 7: `README.md`**

Replace the two table rows:

```markdown
| [test_writer.md](test_writer.md) | `tests/store/test_writer.py` | `0eefeca7`, `fcd8d458` | 85 | 51 | 34 | 20 |
| [test_store.md](test_store.md) | `tests/test_store.py` | `0eefeca7`, `fcd8d458` | 234 | 34 | 200 | 0 |
```

Replace item 21 (two lines plus its link line) with:

```markdown
21. The contention tests run on raw SQL, not the store; `run_seq` and the event line after a busy re-run, a failed
    row write or under concurrent callers are proved through `record_*` (card `fcd8d458`); `load_run` and
    `replay_events` after a retry or a crash are not. Card 03.2.5.1.
    [test_contention.md, Finding 1](test_contention.md#findings)
```

Replace item 35 (through its link line) with:

```markdown
35. `DbEvents` on the writer's connection is proved through `record_*` (card `fcd8d458`); this joins item 13 above.
    What remains is `load_run` and `replay_events`. Card 03.2.5.1.
    [test_events.md, Finding 4](test_events.md#findings)
```

Replace item 65's first line with:

```markdown
65. `_log` and `_node_lines` have no caller until cards 03.2.4.4 and 03.2.5.1. Those cards.
```

Replace item 69's first line with:

```markdown
69. 26 rows are `left` for cards 03.2.4.4 and 03.2.5.1. Card 03.2.5.1.
```

After item 71 (its link line `[test_writer.md, Finding 14](test_writer.md#findings)`), insert:

```markdown
72. `_insert_event` stamps the event with an injected `Clock`, read inside the job, so a busy re-run reads it again. Flagged for the maintainer.
    [test_writer.md, Finding 15](test_writer.md#findings)
73. The five row writers are a sibling adapter, `DbRunRows`, with public `write_*`; `_text` is its private helper; the SQL is `am`'s. Flagged for the maintainer.
    [test_writer.md, Finding 16](test_writer.md#findings)
74. `DbRunStore` and `open` take `events`, `rows` and `clock` after `leases`; `open` keeps `now` for the `projects` row. Flagged for the maintainer.
    [test_writer.md, Finding 17](test_writer.md#findings)
75. A failing row write and a busy re-run are forced through public input (a `RAISE(ABORT)` trigger, a `DbEvents` subclass), not by monkeypatching private writers. Flagged for the maintainer.
    [test_writer.md, Finding 18](test_writer.md#findings)
76. `_record` is inlined into each `record_*`'s job, because `guards.no-callbacks` refuses a call of a callable parameter; behaviour unchanged. Flagged for the maintainer.
    [test_writer.md, Finding 19](test_writer.md#findings)
```

Renumber the four **test_store.md** items: `72.` → `77.`, `73.` → `78.`, `74.` → `79.`, `75.` → `80.`, and replace the first line of the new item 77 with:

```markdown
77. The fence, the closed store and the writer thread are proved through `submit` and `record_*`, not yet through `save_checkpoint`, `enqueue_comment` or `rebuild_from_events`. Cards 03.2.4.3 to 03.2.5.1.
```

In the *Not yet brought over* paragraph, replace
`\`store/writer.py\` in part (the writer core, \`:35-505\` less \`_text\`, \`_log\`, \`_node_lines\`, \`_insert_event\`, \`_record\`, \`_main_file\` and \`connection\`, plus \`bind_lease\` and the at-fork hook)`
with
`\`store/writer.py\` in part (the writer core, \`:35-505\` less \`_log\`, \`_node_lines\`, \`_main_file\` and \`connection\`, plus \`bind_lease\`, the at-fork hook, and the record methods with their row writers, \`:506-748\`, the row writers and \`_text\` in \`DbRunRows\`, \`_record\` inlined into each record's job)`.

Verify nothing still points at this card as future work:

Run: `grep -rn "03.2.4.2" docs/project/engine-test-map/`
Expected: no output.

Run: `grep -n "^7[2-9]\.\|^80\." docs/project/engine-test-map/README.md`
Expected: exactly the lines numbered 72 to 80, once each, in order.

- [ ] **Step 8: Run the three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `5172 passed`, `All checks passed!`, `OK: no violations`. (Some repository tests read docs; if one fails on a map file, read its message and fix the map text, not the test.)

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_writer.md docs/project/engine-test-map/test_store.md docs/project/engine-test-map/test_events.md docs/project/engine-test-map/test_contention.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: record_* rows of test_writer.md and test_store.md mapped; findings closed and added (fcd8d458)"
```

---

## Self-review against the spec

- **B1 `DbRunRows`** → Task 1 (code, `R` 20-24). SQL text, conflict keys and updated columns are `am`'s verbatim; `position` per sibling scope; encodings via `iso`, sorted-key JSON, `_text`.
- **B2 constructor and `open`** → Task 2 Step 7; existing constructions updated in Step 1 with assertions unchanged.
- **B3 one record = one fenced, non-coalescing job; order fence → clock → event → row → line** → Task 2 Step 8 (the fence is `submit(fenced=True)`'s; `_insert_event` reads the clock in the job); proved by `S` 4, 6, 8, 10, 16, 17.
- **B4 the five methods, payloads, coordinates, id check after the event insert, statuses as the model holds them** → Task 2 Step 8; `S` 4, 5, 7, 11, 12.
- **Error paths table** → `S` 7 (`ValueError`), 6 (row write raises), 10 (busy), 16 (lease lost), 15 (closed), 19 (from inside a job), 2-3 (journal file or directory). The forked-store row is the existing `submit`-level `S::test_a_store_inherited_across_a_fork_is_inert`; a record goes through `submit`, so it raises the same `ProgrammingError(_FORKED)`.
- **Tests `S` 1-19, `R` 20-24** → Tasks 1-2, names exactly as the spec (with Departures 2-5).
- **Maps and README** → Task 3, including Findings 8 and 12, new Findings 15-19, `test_store.md` Finding 1, `test_events.md` Finding 4, `test_contention.md` Finding 1, README 21, 35, 65, 69, 72 (now 77), new 72-76, the table rows and the *Not yet brought over* sentence.
- **Out of scope** respected: no port, no `bootstrap/` wiring, no change to `DbEvents`, `EventRow`, `JournalLine`, the tables, `SqliteClient`, `immediate`, `BusyRetry`, the profile, `tests/architecture/`, `tests/scenario/`, `pyproject.toml`.
- **Placeholders**: none; every code step carries its code; every doc step carries its text.
- **Type consistency**: `DbRunRows.write_*` keyword names (`project_id`, `run_id`, `story_id`, `card_id`, `phase_name`, `run`/`story`/`subtask`/`phase`/`attempt`) match between Task 1's code and tests and Task 2's calls; `_store(..., clock=, events=)` matches every call site; `_Ticks.readings`/`threads` and `_BusyAfterInsert(client, calls)` match their uses.
<!-- task-pipeline: validated -->
