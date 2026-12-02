# 03.2.3.2 runstore: the read-only queries — spec

Card `4f9f6e54`, milestone 2 (`runstore`) of phase 03, the second subtask of story S3 (`f8606a78`). Built on card
`9273e8a7` (03.2.3.1, head `b3a9f36`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

One `am` file comes over: `am:store/queries.py:1-502`. It answers, without writing, what a person asks of the run
database: the runs of a project, newest first, each as a `RunSummary` with its progress and project, paged by a keyset
cursor or an instant (`list_runs`, `run_cursor`); the newest run (`latest_run_id`); one run's tree (`load_run`); and
one field of one run (`run_status`, `run_config`, `run_project_id`, `run_known`). Every query does what it does in
`am`; only the layout changes: the free functions over a `sqlite3.Connection` become methods of one adapter over the
`SqliteClient`, as every runstore adapter before it (`DbEvents`, `DbLeases`, `DbCheckpoints`, `DbOutbox`).

The card creates `docs/project/engine-test-map/test_queries.md` (the 27 test functions of
`am:tests/store/test_queries.py`; no other card names that file) and updates `docs/project/engine-test-map/README.md`.

## Inherited constraints

| Constraint | Source |
|---|---|
| `runstore` takes `store/*` except `legacy`, and answers `status` and `runs` | design §6 l. 144; card |
| The store and the `runs`/`status` read sides land in milestone 2 | design §7 l. 172 |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port | design §6 l. 138-140; card |
| A move may change layout, never behaviour | design §6 l. 161-162; card |
| `pydantic` stays where records are validated; a record lives in a module's `domain/` or `kernel/` by the profile's own test | design §6 l. 150-154 |
| `pydantic` only where the profile says: runstore `domain/` may use it, runstore `adapters/` may not (libraries `sqlmodel, pygents, grafo`) | card; `xarch where` |
| The engine speaks as `unlit`: `am runs`, `am status`, `am run --card`, `am run --story` in docstrings become `unlit runs`, `unlit status`, `unlit run --card`, `unlit run --story`. No other word changes | design §5 l. 112-116; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | card |
| A port lands only in the card whose own code first uses it: no application code queries runs here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion ("count work, never time") | design §7 l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| `tests/scenario/` is frozen | design §7 l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | card |

## Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `RunStatus` (new name, B1), `RunLease`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary` (`am:17-137`) | `unlit/modules/runstore/domain/run_summary.py` (new) | values of the module, validated with `pydantic`, no database, no clock; `domain/` may use `pydantic`, `adapters/` may not |
| `AllProjects`, `ALL_PROJECTS`, `RunCursor` (`am:183-202`) | `unlit/modules/runstore/domain/run_cursor.py` (new) | plain values that say which rows a listing keeps; a constant beside its class as `NODE_KINDS` sits in `domain/journal.py` |
| `list_runs`, `latest_run_id`, `load_run`, `run_status`, `run_config`, `run_project_id`, `run_known`, `run_cursor` (`am:226-502`) | methods of a new class `RunQueries` in `unlit/modules/runstore/adapters/run_queries.py` | they read the database through the `SqliteClient` (`infra/`), and `load_run`/`run_config` build `runs`' records, which only `adapters/` may import (`any module's contract/`); `adapters/` holds classes |
| `_progress_count`, `_CURRENT_PHASE_SQL`, `_run_progress`, `_summary` (`am:140-223`) | private to `adapters/run_queries.py` (top-level private functions and constant, as `db_events.py`'s `_event_from_row`) | they serve `list_runs` only |

`RunSummary.status` is `models.Status` in `am` (`am:130`). `Status` lives in `unlit/modules/runs/domain/models.py:9-20`,
published through `runs.contract`, and runstore's `domain/` may import only its own `domain/`, `kernel/` and
`kernel/logic/`. So the domain file declares the same vocabulary under its own name, `RunStatus` (B1), validated the
same way through `kernel/logic/canceled.py`'s `canonical_status`; a unit test in the adapter tier, which may import
both, pins that the two vocabularies are one (T3 row 30). Moving `Status` to `kernel/` would remove the copy and is the
maintainer's call (Finding 2, the same question as `test_replay.md` Finding 2).

Tests (unit tier, by `xarch where`): `tests/modules/runstore/domain/test_run_summary.py` (new),
`tests/modules/runstore/domain/test_run_cursor.py` (new), `tests/modules/runstore/adapters/test_run_queries.py` (new).
Domain tests import only the runstore `domain/` and the kernel; the adapter test imports the runstore `adapters/` and
`domain/`, `unlit.infra.sql.client` and `unlit.modules.runs.contract`. A `pydantic.ValidationError` is caught as
`ValueError`, its base class.

Nothing goes to `application/`, `contract/`, `domain/published.py`, `kernel/` or `bootstrap/`. The `runs` module is
not edited. `SCHEMA` (`adapters/runs_database.py`) and `SqliteClient`, `Migration` (`infra/sql/client.py`) are used
as they are.

## Behaviour

### B1. The summary values, `unlit/modules/runstore/domain/run_summary.py`

Every model has `model_config = ConfigDict(extra="forbid")`: an unknown key is a validation error.

- `RunStatus = Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"],
  BeforeValidator(canonical_status)]`: the seven values of `runs`' `Status`, in that order; `"cancelled"` is read as
  `"canceled"`, any other value outside the seven fails.
- `RunLease`: `live: bool`, `pid: int | None`, `host: str | None`, `heartbeat_at: str | None`, `accepting: bool`, all
  required. Docstring: the `lease` of one `unlit runs` entry, `unlit status`'s lease without `acquired_at`;
  `heartbeat_at` is the stored ISO text; never filled by `list_runs`.
- `ProgressCount`: `done: int`, `total: int`. Docstring: `done` of `total` rows at one level; only status `done` counts
  toward `done`, every other status toward `total` alone.
- `ProgressCurrent`: `card: str`, `phase: str`, `attempt: int | None`. Docstring: the in-flight phase's subtask card,
  its name, and the highest attempt number recorded for it, `None` before its first attempt row.
- `RunProgress`: `stories: ProgressCount`, `subtasks: ProgressCount`, `current: ProgressCurrent | None`, all required
  (`current=None` says no phase is `started`).
- `RunProject`: `id: int`, `repo_dir: Path`. Docstring: the run's project id and that project's key path, which may be
  spelled differently from the run's own `repo_dir`; neither is rewritten.
- `RunSummary`: `id: str`, `workflow: str`, `repo_dir: Path`, `base_branch: str`, `branch_prefix: str`,
  `status: RunStatus`, then, each defaulting to `None`: `started_at: datetime | None`, `milestone_id: str | None`,
  `card_id: str | None`, `story_id: str | None`, `lease: RunLease | None`, `progress: RunProgress | None`,
  `project: RunProject | None`. Field order as written (it is the `model_dump` order a `runs` command prints).
  Docstring: one run's row without its tree; states each optional field's meaning as `am:96-120` does (milestone id of
  the run; the single subtask card of a `task` run; the run's `config.story_id`; the lease, never filled by
  `list_runs`; progress, always filled by `list_runs`; project, `None` only when the run names no `projects` row),
  minus `am`'s history ("additive", "a lie", the circular import).

### B2. The listing values, `unlit/modules/runstore/domain/run_cursor.py`

- `@dataclass(frozen=True) class AllProjects` with no fields; `ALL_PROJECTS: Final = AllProjects()`. Docstring: passed
  as `project_id`, lists every project's runs; a type of its own so "no filter" is never `None`, which means "this
  repository has no project row". Any two `AllProjects()` are equal.
- `@dataclass(frozen=True) class RunCursor`: `started_at: str | None`, `id: str`, in that order. Docstring: where a
  listing page starts, the rows strictly after this run in listing order; `started_at` is the stored column text, not a
  parsed value. Assigning a field raises `dataclasses.FrozenInstanceError`.

### B3. `RunQueries`, `unlit/modules/runstore/adapters/run_queries.py`

`class RunQueries` with `__init__(self, store: SqliteClient) -> None`. Every method works on the calling thread's
connection (`with self._store.connect() as connection`): inside a caller's `connect()` block it joins it, so a caller
can list runs and load one over the same connection, as `am`'s callers did with one connection. No method writes,
commits, rolls back or begins a transaction: after any method, inside a caller's block, `connection.in_transaction` is
`False` and `connection.total_changes` is unchanged. SQLite errors propagate unchanged.

#### `list_runs(self, *, project_id: int | None | AllProjects, limit: int | None = None, before: RunCursor | datetime | None = None) -> list[RunSummary]`

As `am:226-343`. All three parameters are keyword-only; `project_id` has no default.

- **Scope.** An `int` lists only rows whose `runs.project_id` is that id. `None` returns `[]` (no query). `ALL_PROJECTS`
  lists every project's runs in one order, not grouped.
- **Order.** `started_at DESC, id DESC`, compared as stored text: a NULL `started_at` sorts last, and within one
  `started_at` the larger id comes first. Because every stored `started_at` shares one UTC format, `'+'` sorts below
  `'.'` and `09:00:00+00:00` lists after (is older than) `09:00:00.500000+00:00`.
- **`limit`.** At most that many rows, applied in SQL (`None`: all). The caller checks it is at least 1.
- **`before` as a `RunCursor`.** Keeps the rows strictly after the cursor in listing order. A dated cursor keeps every
  earlier `started_at`, the same `started_at` with a smaller id, and every NULL `started_at`; a NULL cursor keeps only
  NULL `started_at` rows with a smaller id. Paging by `run_cursor` of each page's last id never skips or repeats a run.
- **`before` as a `datetime`.** Keeps the rows whose `started_at` is a strictly earlier instant; NULL `started_at` rows
  are dropped. A naive value is taken as UTC, an aware one converted to UTC, and compared as `isoformat()` text.
- **Each row** is a `RunSummary` built with `RunSummary.model_validate`:
  - `id`, `workflow`, `repo_dir`, `base_branch`, `branch_prefix`, `status`, `started_at`, `milestone_id` from the
    `runs` row as stored, validated (`cancelled` reads `canceled`; an unknown status raises `ValidationError`).
  - `card_id`: for `workflow == "task"`, the `card_id` of the run's subtask row with the lowest `position`, then the
    lowest `card_id`; `None` when it has no subtask row, and `None` for every other workflow.
  - `story_id`: the `config` JSON's `story_id` (SQLite `config -> '$.story_id'`, then `json.loads`); `None` when the
    key is absent or `null`. A `config` that is not JSON raises `sqlite3.OperationalError`; a `story_id` that is
    neither a string nor `null` raises `ValidationError`.
  - `lease`: always `None`.
  - `progress`: always a `RunProgress`, counted only for the rows returned: `stories` and `subtasks` are `ProgressCount`s
    over that run's rows (`done` = rows with status exactly `done`, `total` = all rows; `SUM` over no rows is 0);
    `current` is the run's `started` phase that started last (`phases.started_at DESC`, NULL last), ties broken by
    `story_id`, `card_id`, `position`, with `attempt` = the highest `attempts.n` of that phase or `None`; `current` is
    `None` when no phase is `started`. A run with no tree rows is 0 of 0 with no `current`.
  - `project`: `RunProject(id=projects.id, repo_dir=projects.repo_dir)` from a `LEFT JOIN projects`; `None` when the
    run's `project_id` names no `projects` row, and such a run is still listed.

#### `latest_run_id(self, *, project_id: int | None) -> str | None`

As `am:346-354`: the id of the first row `list_runs(project_id=project_id)` returns, `None` when it returns none. So it
is scoped exactly as `list_runs` (`None` gives `None`, a newer run of another project is never returned). Keyword-only,
no default.

#### `load_run(self, run_id: str) -> Run | None`

As `am:357-441`. `None` when there is no `runs` row. Otherwise a `runs.contract` `Run` built from the `runs` row
(`config` through `json.loads`), its `stories` from the run's `stories` rows ordered by `position`; each story's
`subtasks` from rows of that run and story ordered by `position`; each subtask's `phases` from rows of that run, story
and card ordered by `position`; each phase's `attempts` from rows of that run, story, card and phase ordered by `n`
(`dispatch` through `json.loads`). Every field goes through the records' validators, so a projection that drifted from
them raises `ValidationError` (a `cancelled` status reads `canceled`). Rows of other runs are never read into the tree.

#### `run_status(self, run_id: str) -> str | None`

As `am:444-454`: `runs.status` of `run_id` through `canonical_status` (`"cancelled"` → `"canceled"`, any other stored
value returned as stored, unvalidated); `None` when there is no `runs` row.

#### `run_config(self, run_id: str) -> RunConfig | None`

As `am:457-465`: `RunConfig.model_validate_json(runs.config)`; `None` when there is no `runs` row; an invalid config
raises `ValidationError`.

#### `run_project_id(self, run_id: str) -> int | None`

As `am:468-473`: `runs.project_id` of `run_id`; `None` when there is no `runs` row.

#### `run_known(self, run_id: str) -> bool`

As `am:476-486`: `True` when the run has an `events` row (any kind, any project) or a `runs` row; else `False`.

#### `run_cursor(self, run_id: str) -> tuple[RunCursor, int] | None`

As `am:489-502`: `(RunCursor(started_at=<stored text or None>, id=run_id), runs.project_id)`; `None` when there is no
`runs` row.

### Error paths, in one place

| Input | Outcome |
|---|---|
| `list_runs(project_id=None)` / `latest_run_id(project_id=None)` | `[]` / `None` |
| any method called with a positional argument other than `run_id`, or `list_runs`/`latest_run_id` without `project_id` | `TypeError` |
| an unknown run id to `load_run`, `run_status`, `run_config`, `run_project_id`, `run_cursor` | `None` |
| an unknown run id to `run_known` | `False` |
| a `runs.status` outside the seven, in `list_runs` or `load_run` | `ValidationError` (`ValueError`) |
| a `config` that is not JSON, in `list_runs` | `sqlite3.OperationalError` |
| a `config` whose `story_id` is a number, in `list_runs` | `ValidationError` |
| a `config` with a key `RunConfig` does not know, in `run_config` or `load_run` | `ValidationError` |
| a run whose `project_id` names no `projects` row (only possible with foreign keys off, Finding 4) | listed, `project=None` |

## Tests

All unit tier. The adapter tests use a real SQLite file under `tmp_path`, as every runstore adapter test does
(`tests/modules/runstore/adapters/test_db_events.py:27-45`); nothing reads the clock and nothing asserts time. Rows
sharing a shape are one parametrized table, each `pytest.param(..., id="<what it shows>")`. No test imports a private
name.

**Builders, local to `test_run_queries.py`.** `_client(tmp_path) -> SqliteClient` (`tmp_path / "runs.db"`,
`(Migration(1, SCHEMA),)`); `_projects(connection) -> tuple[int, int]` inserting projects `"/repo"` (`P`) and
`"/other-repo"` (`Q`); `_insert_run(connection, run_id, *, project_id, started_at, status="started",
workflow="milestone", config="{}", milestone_id=None)` inserting a `runs` row with `repo_dir="/runs-repo"`,
`base_branch="main"`, `branch_prefix="m1/"` (as `am:184-197`); `_story`, `_subtask`, `_phase`, `_attempt` inserting one
tree row each with its `position`/`n`, status and the coordinates it needs (an attempt's `dispatch` is
`json.dumps({"harness": "claude", "model": "m", "role": "r", "cwd": "/w", "prompt_path": "/p", "result_path": "/r"})`);
`_ids(summaries)`; `_page_through(queries, scope, limit)` as `am:373-387`. A dangling `project_id` is inserted after
`connection.execute("PRAGMA foreign_keys=OFF")`, outside any transaction (Finding 4). The exact shape is the
planner's; the builders stay inside the test file.

### T1. `tests/modules/runstore/domain/test_run_summary.py` (new)

1. `test_a_summary_needs_only_its_identity` (`am:282` reshaped): a `RunSummary` built from the six required fields has
   `started_at`, `milestone_id`, `card_id`, `story_id`, `lease`, `progress`, `project` all `None`.
2. `test_a_summary_reads_its_lease_and_project_as_their_models` (`am:55` reshaped): built from dicts, `lease` is a
   `RunLease` and `project` a `RunProject` equal to ones built directly.
3. `test_every_summary_model_refuses_an_unknown_key`, one table (`am:282` reshaped, added rows): `RunLease`,
   `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary`, each with one extra key → `ValueError`.
4. `test_a_summary_status_is_one_of_seven_and_reads_the_legacy_spelling`, one table (added): each of the seven → itself;
   `"cancelled"` → `"canceled"`; `"bogus"` → `ValueError`.
5. `test_progress_current_is_required` (added): `RunProgress(stories=..., subtasks=...)` without `current` →
   `ValueError`; with `current=None` it builds.

### T2. `tests/modules/runstore/domain/test_run_cursor.py` (new)

6. `test_all_projects_is_the_one_sentinel_instance` (`am:555` moved): `isinstance(ALL_PROJECTS, AllProjects)`,
   `AllProjects() == ALL_PROJECTS`, and `ALL_PROJECTS is not None`.
7. `test_a_run_cursor_is_frozen_and_equal_by_fields` (added): equal when both fields are; assigning `id` raises
   `FrozenInstanceError`.

### T3. `tests/modules/runstore/adapters/test_run_queries.py` (new)

Carried from `am` (each `am` line given):

8. `test_list_runs_lists_only_the_given_projects_runs` (`am:200`): `P`'s run only for `P`, `Q`'s only for `Q`, `[]` for
   `None`; `latest_run_id(project_id=P)` is `P`'s run although `Q`'s is newer; `None` for `None`.
9. `test_run_project_id_is_the_runs_project_or_none` (`am:218`).
10. `test_run_known_is_true_for_an_events_row_or_a_runs_row` (`am:231`): a `runs` row only; an `events` row only (a
    `lease_acquired` for `P`); neither → `False`; inside the test's own `connect()` block, `in_transaction` is `False`
    after.
11. `test_list_runs_and_latest_run_id_take_project_id_by_keyword_only` (`am:249` reshaped): `list_runs(P)`,
    `list_runs()`, `latest_run_id(P)`, `latest_run_id()` each raise `TypeError`.
12. `test_list_runs_rows_carry_their_project_beside_their_own_repo_dir` (`am:255`): `project == RunProject(id=P,
    repo_dir=Path("/repo"))`, `repo_dir == Path("/runs-repo")`.
13. `test_list_runs_lists_a_run_with_no_project_row_with_a_null_project` (`am:269` reshaped: foreign keys off).
14. `test_all_projects_lists_every_projects_runs_in_one_order` (`am:293`).
15. `test_all_projects_lists_a_run_with_no_project_row_with_a_null_project` (`am:313` reshaped: foreign keys off).
16. `test_all_projects_lists_a_legacy_cancelled_run_as_canceled` (`am:328`): with `limit=1` and a cursor.
17. `test_limit_returns_the_newest_rows` (`am:354`).
18. `test_paging_by_run_id_never_skips_or_repeats_a_run`, `limit` 1, 2, 3 (`am:391`): over `P` and `ALL_PROJECTS`,
    paging equals the unpaged list; the `ALL_PROJECTS` order is `e, d, c, b, a, n2, n1`.
19. `test_a_dated_cursor_keeps_every_null_started_run` (`am:419`).
20. `test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id` (`am:434`).
21. `test_the_last_row_as_cursor_is_an_empty_page` (`am:451`).
22. `test_before_an_instant_is_strict_and_compared_in_utc`, rows `utc`, `offset`, `naive`, `z` (`am:481`).
23. `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts` (`am:490`).
24. `test_list_runs_pages_fractional_seconds_in_instant_order` (`am:509`).
25. `test_run_cursor_is_the_stored_started_at_id_and_project` (`am:529`).
26. `test_list_runs_takes_no_positional_argument` (`am:549` reshaped): `list_runs(P, 5)` raises `TypeError`;
    `list_runs(project_id=P)` equals `list_runs(project_id=P, limit=None, before=None)`.

Added (behaviour `am:tests/store/test_queries.py` leaves to `am:tests/test_store.py`, through `Store`; Finding 1):

27. `test_a_summary_carries_the_runs_row_as_stored` (added): `workflow`, `base_branch`, `branch_prefix`, `status`,
    `started_at` (parsed to an aware `datetime`), `milestone_id`; `lease is None`.
28. `test_a_summarys_card_is_the_task_runs_first_subtask`, one table (added): `task` with subtasks at positions 2 (`c-a`)
    and 1 (`c-b`) → `c-b`; `task` with two subtasks at one position (`c-z`, `c-y`) → `c-y`; `task` with no subtask →
    `None`; `milestone` with one subtask → `None`.
29. `test_a_summarys_story_is_its_configs_story_id`, one table (added): `{"story_id": "s-1"}` → `"s-1"`; `{}` → `None`;
    `{"story_id": null}` → `None`; `{"story_id": 5}` → `ValueError`; config `"not json"` → `sqlite3.OperationalError`.
30. `test_a_summary_reads_every_run_status_and_only_those` (added): the set of `RunStatus`'s literal values equals
    `runs.contract.Status`'s (`get_args(get_args(...)[0])`); each value, listed, reads back as itself; a stored
    `"bogus"` → `ValueError` from `list_runs`.
31. `test_progress_counts_done_of_total_at_each_level`, one table (added): no tree rows → `0/0`, `0/0`, `current None`;
    stories `done`, `failed`, `cancelled` and subtasks `done`, `done`, `escalated`, `stopped` → stories `1/3`,
    subtasks `2/4`; another run's rows are not counted.
32. `test_progress_current_is_the_started_phase_that_started_last`, one table (added): two `started` phases with
    different `started_at` → the later; one with NULL `started_at` and one dated → the dated; two with one
    `started_at` in different stories → the smaller `story_id`; two in one subtask at one `started_at` → the smaller
    `position`; a `done` phase newer than a `started` one → the `started` one; no `started` phase → `None`.
33. `test_progress_current_attempt_is_the_highest_n_or_none`, one table (added): attempts 1 and 3 → `3`; no attempt
    rows → `None`; attempts of another phase of the same subtask are not counted.
34. `test_load_run_assembles_the_tree_in_position_order` (added): a run with two stories inserted at positions 2, 1,
    a subtask with two phases at positions 2, 1, a phase with attempts 2, 1, plus rows of another run with the same
    story and card ids → equals the `Run` built directly from `runs.contract` records, children ordered by position and
    `n`, nothing of the other run.
35. `test_load_run_is_none_for_an_unknown_run` (added).
36. `test_load_run_refuses_a_drifted_projection`, one table (added): a story status `"bogus"`, an attempt `dispatch`
    missing `model`, a config with an unknown key → `ValueError`; a run status `"cancelled"` → `Run.status ==
    "canceled"`.
37. `test_run_status_is_the_stored_status_with_the_legacy_spelling_read`, one table (added): `"done"` → `"done"`;
    `"cancelled"` → `"canceled"`; `"bogus"` → `"bogus"`; unknown run → `None`.
38. `test_run_config_is_the_validated_config_or_none`, one table (added): a config with `launcher` `"bwrap"` and
    `story_id` → a `RunConfig` with those; `"{}"` → `RunConfig()`; an unknown key → `ValueError`; unknown run → `None`.
39. `test_latest_run_id_is_the_first_row_list_runs_lists` (added): with runs of `P` sharing a `started_at` and one NULL
    → the largest id of the newest group; `ALL_PROJECTS` crosses projects; a project with no runs → `None`.
40. `test_no_query_writes_or_leaves_a_transaction_open` (added): inside one `connect()` block, call every method once;
    `connection.total_changes` is unchanged and `in_transaction` is `False` throughout; the same `connection` serves
    all of them (they join the caller's block).

The planner may merge rows whose setup is identical and must keep every behaviour above; it may not drop a row.

## The test map: `docs/project/engine-test-map/test_queries.md` (new, 27 rows)

Format as `test_replay.md`: title ``# Test map: `am` `tests/store/test_queries.py` ``, `Source:` line (`am` at
`74cc2a0`, `tests/store/test_queries.py`, card `4f9f6e54`), `## Findings`, `## Where each name went`, `## Tests`
(columns `am test | verdict | unlit test | note`, one row per `am` test function, `name:line`), `## Added`. Aliases:
`S` = `tests/modules/runstore/domain/test_run_summary.py`, `C` = `tests/modules/runstore/domain/test_run_cursor.py`,
`Q` = `tests/modules/runstore/adapters/test_run_queries.py`.

| `am` test | verdict | `unlit` test / note |
|---|---|---|
| `test_queries_is_a_leaf_module_of_the_store_package:55` | reshaped | `S` 2: the lease is the `RunLease` model; the `__module__` half is placement, which `xarch check --strict` holds |
| `test_the_store_package_does_not_re_export_query_names:64` | left | `unlit` has no `store` package; `xarch check --strict` holds what each part may import |
| `test_queries_imports_only_the_stdlib_pydantic_and_models:71` | left | source scan; `xarch check --strict` holds the imports (no `pydantic` in the adapter, `runs` only through its `contract/`) |
| `test_no_caller_reaches_a_query_name_through_the_store_package:108` | left | source scan of `am`'s callers; no `unlit` caller exists yet (Finding 3) |
| `test_store_load_run_reads_through_the_queries_module:139` | left | `Store.load_run` is `store/writer.py`, a later card of milestone 2; `unlit` tests do not patch module names |
| `test_callers_call_load_run_through_the_queries_module:159` | left | guards `am`'s `cli.py`/`orchestrate.py` patch seam: milestones 2 (read side) and 5; `unlit` tests do not patch module names |
| `test_list_runs_lists_only_the_given_projects_runs:200` | moved | `Q` 8 |
| `test_run_project_id_is_the_runs_project_or_none:218` | moved | `Q` 9 |
| `test_run_known_is_true_for_an_events_row_or_a_runs_row:231` | moved | `Q` 10 |
| `test_project_id_is_keyword_only_with_no_default:249` | reshaped | `Q` 11: calls, not signature inspection |
| `test_list_runs_rows_carry_their_project_beside_their_own_repo_dir:255` | moved | `Q` 12 |
| `test_list_runs_lists_a_run_with_no_project_row_with_a_null_project:269` | reshaped | `Q` 13, foreign keys off (Finding 4) |
| `test_run_summary_project_defaults_to_none:282` | reshaped | `S` 1, 3 |
| `test_all_projects_lists_every_projects_runs_in_one_order:293` | moved | `Q` 14 |
| `test_all_projects_lists_a_run_with_no_project_row_with_a_null_project:313` | reshaped | `Q` 15, foreign keys off (Finding 4) |
| `test_all_projects_lists_a_legacy_cancelled_run_as_canceled:328` | moved | `Q` 16 |
| `test_limit_returns_the_newest_rows:354` | moved | `Q` 17 |
| `test_paging_by_run_id_never_skips_or_repeats_a_run:391` | moved | `Q` 18 |
| `test_a_dated_cursor_keeps_every_null_started_run:419` | moved | `Q` 19 |
| `test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id:434` | moved | `Q` 20 |
| `test_the_last_row_as_cursor_is_an_empty_page:451` | moved | `Q` 21 |
| `test_before_an_instant_is_strict_and_compared_in_utc:481` | moved | `Q` 22 |
| `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts:490` | moved | `Q` 23 |
| `test_list_runs_pages_fractional_seconds_in_instant_order:509` | moved | `Q` 24 |
| `test_run_cursor_is_the_stored_started_at_id_and_project:529` | moved | `Q` 25 |
| `test_list_runs_paging_parameters_are_keyword_only_and_default_to_none:549` | reshaped | `Q` 26 |
| `test_all_projects_is_the_one_sentinel_instance:555` | moved | `C` 6 |

Expected: Tests 27, Mapped 22, Left 5, Added 17 (`S` 4, 5, `C` 7, `Q` 27-40); the implementer recounts from the
finished table, counting test functions, not table rows (`S` 3 counts as reshaped, not added).

*Where each name went*: `RunLease`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary` →
`domain/run_summary.py`; `models.Status` (as used by `RunSummary`) → `RunStatus` in `domain/run_summary.py` (Finding 2);
`AllProjects`, `ALL_PROJECTS`, `RunCursor` → `domain/run_cursor.py`; `list_runs`, `latest_run_id`, `load_run`,
`run_status`, `run_config`, `run_project_id`, `run_known`, `run_cursor` → methods of `RunQueries(store)` in
`adapters/run_queries.py`; `_progress_count`, `_CURRENT_PHASE_SQL`, `_run_progress`, `_summary` → private to
`adapters/run_queries.py`; `models.Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt`, `RunConfig` →
`unlit.modules.runs.contract`; `models.canonical_status`, `models.LEGACY_CANCELED`, `models.CANCELED` →
`unlit/kernel/logic/canceled.py`; the `conns`, `repo`, `project_id`, `other_project_id` fixtures and `_insert_run`,
`_ids`, `_page_through`, `_insert_instants` → builders local to `Q`; `_REPO`, `_PUBLIC_QUERY_NAMES`, `_QUERY_NAMES`,
`_THROUGH_THE_PACKAGE` → left with their tests.

Findings:

1. `am:tests/store/test_queries.py` proves the paging and scoping of `list_runs`, but not `progress`, `card_id`,
   `story_id`, `load_run`, `run_status`, `run_config` or most of `latest_run_id`: `am` proves those through `Store` in
   `tests/test_store.py`, which is not brought over. This card proves them directly (`Q` 27-40); the `test_store.py`
   rows belong to the card that brings over `store/writer.py` and its map. Flagged for the maintainer.
2. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, because `domain/`
   may not import another module's `contract/`. `Q` 30 pins that the two hold the same values. Moving `Status` to
   `kernel/` (design §6 l. 148, l. 150-152) would remove the copy, and joins `test_replay.md` Finding 2. Flagged for
   the maintainer.
3. No production code uses `RunQueries` yet (in `am` its callers are `cli.py`'s `runs`, `status`, `pause`, `resume`,
   `reset` and `orchestrate.py`); it has no port, and the card that first uses it adds one. `RunLease` is never filled
   here; `cli.runs_for` fills it, with the `runs` read side. None, by design.
4. `SqliteClient` enforces `runs.project_id`'s foreign key, which `am`'s connections never did, so a run naming no
   `projects` row is reachable only with foreign keys off; the tests turn them off to pin that such a run is still
   listed with `project=None`. None, by design.
5. `RunQueries` takes the `SqliteClient` and joins the caller's `connect()` block, where `am` took a connection; a
   caller listing and loading over one connection opens one block (`Q` 40). No test runs it on a `RunsDatabase`
   connection; this joins the README's milestone 2 item 13 (`test_db.md` Finding 4), closed by the card that brings over
   `store/writer.py`. None, by design.
6. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams of `Store`,
   `cli.py` and `orchestrate.py`, which go with those files. None, by design.

## `docs/project/engine-test-map/README.md`

- Milestone 2 table, after the `test_replay.md` row: `| [test_queries.md](test_queries.md) |
  \`tests/store/test_queries.py\` | \`4f9f6e54\` | 27 | 22 | 5 | 17 |`, recounted.
- Milestone 2 findings: a **test_queries.md** block after **test_replay.md**, Findings 1-6 numbered on from 65, one
  line each with its link, in the style of the blocks above.
- *Not yet brought over*, sources: `store/{backup,queries,writer}.py` becomes `store/{backup,writer}.py`; the sentence
  under the table adds "`store/queries.py` in full" after "`store/replay.py` in full".
- *Not yet brought over*, test files: `tests/store/test_{backup,queries,writer}.py` becomes
  `tests/store/test_{backup,writer}.py`.

## Out of scope

- `store/writer.py` (`Store`, `Store.load_run`, `rebuild_from_events`), `store/backup.py`, `control.py`: later cards of
  milestone 2.
- `am:tests/test_store.py` and its map: the writer card.
- The `runs` and `status` read sides of `cli.py` (`runs_for`, filling `RunLease`, the `--limit >= 1` check, the
  envelope): a later card of milestone 2. `pause`, `resume`, `reset`, `orchestrate.py`: milestone 5.
- A port for the queries, a `contract/` export of `RunSummary` or `RunCursor`, anything in `bootstrap/`: the card whose
  code first uses them.
- Moving `runs`' `Status` to `kernel/`: the maintainer's decision (Finding 2).
- `tests/scenario/`, the profile, the guard test.

## Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. `domain/run_summary.py` (B1) with T1, and `domain/run_cursor.py` (B2) with T2.
2. `RunQueries`: `list_runs`, `run_cursor`, `run_project_id`, `run_known`, `latest_run_id` (B3) with `Q` 8-33, 39, 40
   (the parts of row 40 that name later methods land with task 3).
3. `RunQueries`: `load_run`, `run_status`, `run_config` (B3) with `Q` 34-38, and row 40 complete.
4. The maps: `test_queries.md` and `README.md`.

Docstrings state contracts only; no `#` comments (`_CURRENT_PHASE_SQL`'s explanation becomes its docstring, as in
`am`); lines within the `ruff` limit (the existing files run to about 120 characters). After each task run `xarch check
--strict`: a file no test reaches is `weak`, and a method that only forwards is `weak` (`latest_run_id` picks the first
id, so it is not a pure forward). If `xarch check --strict` refuses `adapters/run_queries.py` or a domain file, or if
`RunStatus` trips a rule, stop and report: do not move the code to a part no rule covers, and do not loosen the profile.

### Review focus candidates

1. Paging by cursor inside a group sharing one `started_at`, and across NULL `started_at` rows, never skips or repeats
   (`Q` 18, 20, 24).
2. A naive or offset `before` instant is compared in UTC, strictly (`Q` 22, 23).
3. `project_id=None` lists nothing, and `latest_run_id` never crosses projects (`Q` 8, 39).
4. `progress` counts only `done` toward `done`, and `current` follows the tie-break order (`Q` 31-33).
5. No query writes or leaves a transaction open, inside or outside a caller's block (`Q` 10, 40).
