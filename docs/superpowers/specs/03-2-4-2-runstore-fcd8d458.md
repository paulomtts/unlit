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
