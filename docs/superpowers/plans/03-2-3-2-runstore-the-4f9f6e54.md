<!-- The spec, prepended from docs/superpowers/specs/03-2-3-2-runstore-the-4f9f6e54.md; only its title is demoted to ###. -->

## The spec

### 03.2.3.2 runstore: the read-only queries — spec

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

---

# 03.2.3.2 runstore: the read-only queries Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/queries.py` into `unlit` as two runstore domain files (`RunSummary` and its parts, `RunCursor`/`ALL_PROJECTS`) and one adapter class `RunQueries` over the `SqliteClient`, with its unit tests and its test map.

**Architecture:** The pydantic summary values and the plain listing values go to `unlit/modules/runstore/domain/` (pure, validated, no database). The eight `am` free functions over a `sqlite3.Connection` become methods of `RunQueries(store: SqliteClient)` in `unlit/modules/runstore/adapters/run_queries.py`; each works inside `with self._store.connect() as connection`, so it joins a caller's block. Behaviour is copied from `am` unchanged; only the layout changes.

**Tech Stack:** Python 3.13, pydantic v2 (domain only), stdlib `sqlite3` through `unlit.infra.sql.client.SqliteClient`, pytest 9, ruff (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/03-2-3-2-runstore-the-4f9f6e54.md` (its full text is prepended above this plan, under *The spec*). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin` (`src/agent_manager/store/queries.py`, `tests/store/test_queries.py`); never edit, import or install it.

## Global Constraints

- `runstore` takes `store/*` except `legacy`; a move may change layout, never behaviour.
- `pydantic` only where the profile says: runstore `domain/` may use it, runstore `adapters/` may not (libraries `sqlmodel, pygents, grafo`). The adapter calls `model_validate`/`model_validate_json` on imported models but never imports `pydantic`.
- Runstore `domain/` imports only its own `domain/`, `kernel/` and `kernel/logic/`. Runstore `adapters/` imports its own `adapters/`, `application/ports/`, `domain/`, `kernel/`, `kernel/logic/`, `infra/` and any module's `contract/`.
- Docstrings say `unlit runs`, `unlit status`, `unlit run --card`, `unlit run --story` where `am` said `am runs`, `am status`, `am run --card`, `am run --story`. No other word changes.
- No `#` comments, contract-only docstrings, every guard on, the profile not loosened, the guard test (`tests/architecture/test_rules.py`) untouched.
- No port is added (no application code queries runs here). Nothing goes to `application/`, `contract/`, `domain/published.py`, `kernel/` or `bootstrap/`. The `runs` module is not edited.
- Tests: unit tier, real SQLite file under `tmp_path`; no private names imported; nothing skipped or xfailed; no clock read and no time asserted. A `pydantic.ValidationError` is caught as `ValueError`. Rows sharing a shape are one parametrized table, each `pytest.param(..., id="...")`.
- `ruff` rules that bite tests here: `PT011` (`pytest.raises(ValueError)` needs `match=`), `DTZ001` (no naive `datetime(...)` call: build a naive value with `datetime.fromisoformat("...")`), `PT006`/`PT007` (parametrize names as one comma-separated string, values as a list).
- `tests/scenario/` is frozen.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. Another run's tree rows at the same story/card/phase coordinates must never leak into a run's `card_id`, `progress` or `current.attempt` (a resumed or rerun card reuses the same ids). Pinned by `another-runs-subtask` in Task 2's `test_a_summarys_card_is_the_task_runs_first_subtask`, `other-run` in Task 2's `test_progress_current_attempt_is_the_highest_n_or_none`, and the `run-b` rows in `test_progress_counts_done_of_total_at_each_level`.
2. A query called with no caller's block open must not leave a transaction open or write anything either (the CLI calls it bare). Pinned by the `outside` half of `test_no_query_writes_or_leaves_a_transaction_open` (Task 2, extended in Task 3).
3. `before` as an instant combined with `limit` returns the newest rows earlier than the instant, not the oldest. Pinned by the `limit=1` assertion added to `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts` (Task 2).
4. An instant with a non-whole-hour offset or with fractional seconds is still compared in UTC. Pinned by the `half-hour-offset` row of `test_before_an_instant_is_strict_and_compared_in_utc` and the `+02:00` fractional instant in `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts` (Task 2).
5. A store with no rows at all (the first `unlit runs` of a fresh repository): listing gives `[]`, `latest_run_id` and `load_run` give `None`, nothing raises. Pinned by the `fresh` halves of `test_latest_run_id_is_the_first_row_list_runs_lists` (Task 2) and `test_load_run_is_none_for_an_unknown_run` (Task 3).

---

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runstore/domain/run_summary.py` (new) | 1 | `RunStatus`, `RunLease`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary` |
| `unlit/modules/runstore/domain/run_cursor.py` (new) | 1 | `AllProjects`, `ALL_PROJECTS`, `RunCursor` |
| `tests/modules/runstore/domain/test_run_summary.py` (new) | 1 | T1, spec rows 1-5 |
| `tests/modules/runstore/domain/test_run_cursor.py` (new) | 1 | T2, spec rows 6-7 |
| `unlit/modules/runstore/adapters/run_queries.py` (new) | 2, 3 | `RunQueries` and its private helpers |
| `tests/modules/runstore/adapters/test_run_queries.py` (new) | 2, 3 | T3, spec rows 8-40 |
| `docs/project/engine-test-map/test_queries.md` (new) | 4 | the 27-row test map |
| `docs/project/engine-test-map/README.md` (modify) | 4 | milestone 2 row, findings 65-70, *Not yet brought over* |

Before creating each new file, run `uv run xarch where <path>` and check it says the part named in the table (domain files: `domain/ in module 'runstore'`, libraries `pydantic`; the adapter: `adapters/ in module 'runstore'`; tests: unit tier). If `xarch check --strict` refuses a new file, or `RunStatus` trips a rule, stop and report: do not move code to a part no rule covers, do not loosen the profile.

---

### Task 1: The summary and listing values (domain)

**Files:**
- Create: `unlit/modules/runstore/domain/run_summary.py`
- Create: `unlit/modules/runstore/domain/run_cursor.py`
- Test: `tests/modules/runstore/domain/test_run_summary.py`
- Test: `tests/modules/runstore/domain/test_run_cursor.py`

**Interfaces:**
- Consumes: `unlit.kernel.logic.canceled.canonical_status(status: Any) -> Any` (exists).
- Produces (used by Tasks 2 and 3):
  - `run_summary.RunStatus` — `Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"], BeforeValidator(canonical_status)]`
  - `run_summary.RunLease(live: bool, pid: int | None, host: str | None, heartbeat_at: str | None, accepting: bool)`
  - `run_summary.ProgressCount(done: int, total: int)`
  - `run_summary.ProgressCurrent(card: str, phase: str, attempt: int | None)`
  - `run_summary.RunProgress(stories: ProgressCount, subtasks: ProgressCount, current: ProgressCurrent | None)`
  - `run_summary.RunProject(id: int, repo_dir: Path)`
  - `run_summary.RunSummary(id, workflow, repo_dir, base_branch, branch_prefix, status: RunStatus, started_at=None, milestone_id=None, card_id=None, story_id=None, lease=None, progress=None, project=None)`
  - `run_cursor.AllProjects` (frozen dataclass, no fields), `run_cursor.ALL_PROJECTS: Final = AllProjects()`
  - `run_cursor.RunCursor(started_at: str | None, id: str)` (frozen dataclass)

- [ ] **Step 1: Check the placement**

Run:
```bash
uv run xarch where unlit/modules/runstore/domain/run_summary.py
uv run xarch where unlit/modules/runstore/domain/run_cursor.py
uv run xarch where tests/modules/runstore/domain/test_run_summary.py
uv run xarch where tests/modules/runstore/domain/test_run_cursor.py
```
Expected: the two source paths are `domain/ in module 'runstore'` with `libraries: pydantic`; the two test paths are `test, unit tier`, mirroring `domain/ in module 'runstore'`.

- [ ] **Step 2: Write the failing summary tests**

Create `tests/modules/runstore/domain/test_run_summary.py`:

```python
from contextlib import nullcontext
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.run_summary import (
    ProgressCount,
    ProgressCurrent,
    RunLease,
    RunProgress,
    RunProject,
    RunSummary,
)

_IDENTITY = {
    "id": "run-a",
    "workflow": "milestone",
    "repo_dir": "/runs-repo",
    "base_branch": "main",
    "branch_prefix": "m1/",
    "status": "started",
}

_LEASE = {"live": True, "pid": 7, "host": "h", "heartbeat_at": "2026-10-07T12:00:00+00:00", "accepting": False}

_PROJECT = {"id": 1, "repo_dir": "/repo"}

_COUNT = {"done": 1, "total": 2}

_CURRENT = {"card": "c-1", "phase": "spec", "attempt": None}


def test_a_summary_needs_only_its_identity():
    summary = RunSummary.model_validate(_IDENTITY)
    optional = [
        summary.started_at,
        summary.milestone_id,
        summary.card_id,
        summary.story_id,
        summary.lease,
        summary.progress,
        summary.project,
    ]
    assert (list(RunSummary.model_fields), optional) == (
        [
            "id",
            "workflow",
            "repo_dir",
            "base_branch",
            "branch_prefix",
            "status",
            "started_at",
            "milestone_id",
            "card_id",
            "story_id",
            "lease",
            "progress",
            "project",
        ],
        [None] * 7,
    )


def test_a_summary_reads_its_lease_and_project_as_their_models():
    summary = RunSummary.model_validate({**_IDENTITY, "lease": _LEASE, "project": _PROJECT})
    assert (summary.lease, summary.project) == (
        RunLease(live=True, pid=7, host="h", heartbeat_at="2026-10-07T12:00:00+00:00", accepting=False),
        RunProject(id=1, repo_dir=Path("/repo")),
    )


@pytest.mark.parametrize(
    "model, fields",
    [
        pytest.param(RunLease, _LEASE, id="lease"),
        pytest.param(ProgressCount, _COUNT, id="count"),
        pytest.param(ProgressCurrent, _CURRENT, id="current"),
        pytest.param(RunProgress, {"stories": _COUNT, "subtasks": _COUNT, "current": None}, id="progress"),
        pytest.param(RunProject, _PROJECT, id="project"),
        pytest.param(RunSummary, _IDENTITY, id="summary"),
    ],
)
def test_every_summary_model_refuses_an_unknown_key(model, fields):
    with pytest.raises(ValueError, match="Extra inputs are not permitted"):
        model.model_validate({**fields, "unknown": 1})


@pytest.mark.parametrize(
    "stored, outcome, expected",
    [
        pytest.param("pending", nullcontext(), "pending", id="pending"),
        pytest.param("started", nullcontext(), "started", id="started"),
        pytest.param("done", nullcontext(), "done", id="done"),
        pytest.param("failed", nullcontext(), "failed", id="failed"),
        pytest.param("escalated", nullcontext(), "escalated", id="escalated"),
        pytest.param("stopped", nullcontext(), "stopped", id="stopped"),
        pytest.param("canceled", nullcontext(), "canceled", id="canceled"),
        pytest.param("cancelled", nullcontext(), "canceled", id="legacy-cancelled"),
        pytest.param("bogus", pytest.raises(ValueError, match="validation error"), None, id="bogus"),
    ],
)
def test_a_summary_status_is_one_of_seven_and_reads_the_legacy_spelling(stored, outcome, expected):
    with outcome:
        assert RunSummary.model_validate({**_IDENTITY, "status": stored}).status == expected


def test_progress_current_is_required():
    with pytest.raises(ValueError, match="Field required"):
        RunProgress.model_validate({"stories": _COUNT, "subtasks": _COUNT})
    assert RunProgress.model_validate({"stories": _COUNT, "subtasks": _COUNT, "current": None}).current is None
```

- [ ] **Step 3: Write the failing cursor tests**

Create `tests/modules/runstore/domain/test_run_cursor.py`:

```python
import dataclasses

import pytest

from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor


def test_all_projects_is_the_one_sentinel_instance():
    assert (isinstance(ALL_PROJECTS, AllProjects), AllProjects() == ALL_PROJECTS, ALL_PROJECTS is not None) == (
        True,
        True,
        True,
    )


def test_a_run_cursor_is_frozen_and_equal_by_fields():
    cursor = RunCursor(started_at=None, id="run-a")
    with pytest.raises(dataclasses.FrozenInstanceError):
        cursor.id = "run-b"
    assert (
        [field.name for field in dataclasses.fields(RunCursor)],
        cursor == RunCursor(started_at=None, id="run-a"),
        cursor == RunCursor(started_at="2026-10-01T09:00:00+00:00", id="run-a"),
    ) == (["started_at", "id"], True, False)
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runstore/domain/test_run_summary.py tests/modules/runstore/domain/test_run_cursor.py -q`
Expected: FAIL, collection errors `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.run_summary'` and `... run_cursor`.

- [ ] **Step 5: Write `run_summary.py`**

Create `unlit/modules/runstore/domain/run_summary.py`:

```python
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict

from unlit.kernel.logic.canceled import canonical_status

RunStatus = Annotated[
    Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"],
    BeforeValidator(canonical_status),
]
"""The status of a run as a summary reads it: the seven values of the run records' status, in their order. The legacy
spelling `cancelled` is read as `canceled`; any other value outside the seven fails validation."""


class RunLease(BaseModel):
    """The `lease` of one `unlit runs` entry: `unlit status`'s lease without `acquired_at`.

    `pid`, `host` and `heartbeat_at` are nullable; `heartbeat_at` is the stored ISO text. `RunQueries.list_runs` never
    fills it.
    """

    model_config = ConfigDict(extra="forbid")

    live: bool
    pid: int | None
    host: str | None
    heartbeat_at: str | None
    accepting: bool


class ProgressCount(BaseModel):
    """`done` of `total` rows at one level of a run's tree (`stories` or `subtasks`). Only status `done` counts toward
    `done`; every other status, `failed`, `escalated`, `stopped` and `cancelled` included, counts toward `total`
    alone."""

    model_config = ConfigDict(extra="forbid")

    done: int
    total: int


class ProgressCurrent(BaseModel):
    """The step a run is in, read from rows only: the `started` phase's subtask `card`, its `phase` name, and the highest
    `attempt` number recorded for that phase, or `None` before its first attempt row."""

    model_config = ConfigDict(extra="forbid")

    card: str
    phase: str
    attempt: int | None


class RunProgress(BaseModel):
    """The `progress` of one `unlit runs` entry, counted from the run's `stories`, `subtasks`, `phases` and `attempts`
    rows.

    `current` is required: `None` says no phase is `started`.
    """

    model_config = ConfigDict(extra="forbid")

    stories: ProgressCount
    subtasks: ProgressCount
    current: ProgressCurrent | None


class RunProject(BaseModel):
    """The `project` of one `unlit runs` entry: the run's project id and that project's `repo_dir`, the path the project
    is keyed by. It may be spelled differently from the run's own `repo_dir`, the path the run recorded; neither is
    rewritten."""

    model_config = ConfigDict(extra="forbid")

    id: int
    repo_dir: Path


class RunSummary(BaseModel):
    """One run's row, without the tree hanging off it, validated so a projection that drifted fails loudly.

    `milestone_id` is the milestone card id the run recorded, `None` on a `unlit run --card` run. `card_id` is the single
    subtask card a `task` (`unlit run --card`) run records, `None` for any other workflow or before that subtask row is
    written. `story_id` is the run's `config.story_id`: the story card a `unlit run --story` run drives, `None` on any
    other run. `lease` is the run's lease, `None` when it has none; `RunQueries.list_runs` never fills it. `progress` is
    how far the run has got; `RunQueries.list_runs` always fills it, and it is `None` only on a summary built by hand.
    `project` is the run's project; `RunQueries.list_runs` always fills it, and leaves it `None` only when the run names
    no `projects` row. The field order is the order a `unlit runs` entry prints.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    workflow: str
    repo_dir: Path
    base_branch: str
    branch_prefix: str
    status: RunStatus
    started_at: datetime | None = None
    milestone_id: str | None = None
    card_id: str | None = None
    story_id: str | None = None
    lease: RunLease | None = None
    progress: RunProgress | None = None
    project: RunProject | None = None
```

- [ ] **Step 6: Write `run_cursor.py`**

Create `unlit/modules/runstore/domain/run_cursor.py`:

```python
from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class AllProjects:
    """The type of `ALL_PROJECTS`: passed as `project_id`, it lists every project's runs. A type of its own, so "no
    filter" is never `None`, which means "this repository has no project row". Any two values are equal."""


ALL_PROJECTS: Final = AllProjects()
"""The one `AllProjects` value callers pass."""


@dataclass(frozen=True)
class RunCursor:
    """Where a listing page starts: the rows strictly after this run in listing order. `started_at` is the run's stored
    column text, not a parsed value, so the keyset compares exactly as the listing sorts."""

    started_at: str | None
    id: str
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/domain/test_run_summary.py tests/modules/runstore/domain/test_run_cursor.py -q`
Expected: PASS, `20 passed` (18 cases in the summary file: 1 + 1 + 6 + 9 + 1; 2 in the cursor file), none skipped.

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations` and no `strict:` finding. If ruff reports `I001`, run `uv run ruff check --fix` and re-run.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore/domain/run_summary.py unlit/modules/runstore/domain/run_cursor.py \
  tests/modules/runstore/domain/test_run_summary.py tests/modules/runstore/domain/test_run_cursor.py
git commit -m "runstore: RunSummary and its parts, RunCursor and ALL_PROJECTS (4f9f6e54)"
```

---

### Task 2: `RunQueries`, the listing and the run's single fields

**Files:**
- Create: `unlit/modules/runstore/adapters/run_queries.py`
- Test: `tests/modules/runstore/adapters/test_run_queries.py`

**Interfaces:**
- Consumes: Task 1's `RunStatus`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary`, `AllProjects`, `ALL_PROJECTS`, `RunCursor`; `unlit.infra.sql.client.SqliteClient`, `Migration`; `unlit.modules.runstore.adapters.runs_database.SCHEMA`; `unlit.modules.runs.contract.Status`.
- Produces (Task 3 adds methods to this class):
  - `class RunQueries: __init__(self, store: SqliteClient) -> None`
  - `list_runs(self, *, project_id: int | None | AllProjects, limit: int | None = None, before: RunCursor | datetime | None = None) -> list[RunSummary]`
  - `latest_run_id(self, *, project_id: int | None) -> str | None`
  - `run_project_id(self, run_id: str) -> int | None`
  - `run_known(self, run_id: str) -> bool`
  - `run_cursor(self, run_id: str) -> tuple[RunCursor, int] | None`
  - Test-file builders reused by Task 3: `_client`, `_seed`, `_seeded`, `_insert_run`, `_story`, `_subtask`, `_phase`, `_attempt`, `_a_run_with_a_tree`, `_DISPATCH`, `_EVERY_QUERY`, constants `T1`, `T2`, `P`, `Q`.

- [ ] **Step 1: Check the placement**

Run:
```bash
uv run xarch where unlit/modules/runstore/adapters/run_queries.py
uv run xarch where tests/modules/runstore/adapters/test_run_queries.py
```
Expected: `adapters/ in module 'runstore'`, libraries `sqlmodel, pygents, grafo` (no `pydantic`); the test is unit tier, may import `infra/` and any module's `contract/`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_run_queries.py`:

```python
import json
import sqlite3
from collections.abc import Callable
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import get_args

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runs.contract import Status
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunStatus

TS = "2026-10-07T12:00:00+00:00"
T1 = "2026-10-01T09:00:00+00:00"
T2 = "2026-10-02T09:00:00+00:00"
T3 = "2026-10-03T09:00:00+00:00"

P, Q = 1, 2

ORPHAN = 1001

_DISPATCH = json.dumps({"harness": "claude", "model": "m", "role": "r", "cwd": "/w", "prompt_path": "/p", "result_path": "/r"})

Seed = Callable[[sqlite3.Connection], None]


def _client(folder: Path) -> SqliteClient:
    return SqliteClient(folder / "runs.db", (Migration(1, SCHEMA),))


def _project(connection: sqlite3.Connection, repo_dir: str) -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, TS)).lastrowid


def _projects(connection: sqlite3.Connection) -> tuple[int, int]:
    found = (_project(connection, "/repo"), _project(connection, "/other-repo"))
    assert found == (P, Q)
    return found


def _seed(client: SqliteClient, seed: Seed) -> None:
    with client.connect() as connection:
        _projects(connection)
        seed(connection)
        connection.commit()


def _seeded(folder: Path, seed: Seed) -> RunQueries:
    client = _client(folder)
    _seed(client, seed)
    return RunQueries(client)


def _insert_run(
    connection: sqlite3.Connection,
    run_id: str,
    *,
    project_id: int,
    started_at: str | None,
    status: str = "started",
    workflow: str = "milestone",
    config: str = "{}",
    milestone_id: str | None = None,
) -> None:
    connection.execute(
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config,"
        " milestone_id) VALUES (?, ?, ?, '/runs-repo', 'main', 'm1/', ?, ?, ?, ?)",
        (project_id, run_id, workflow, status, started_at, config, milestone_id),
    )


def _insert_orphan(connection: sqlite3.Connection, run_id: str, *, started_at: str | None) -> None:
    connection.commit()
    connection.execute("PRAGMA foreign_keys=OFF")
    try:
        _insert_run(connection, run_id, project_id=ORPHAN, started_at=started_at)
        connection.commit()
    finally:
        connection.execute("PRAGMA foreign_keys=ON")


def _story(connection: sqlite3.Connection, run_id: str, card_id: str, *, position: int, status: str = "pending") -> None:
    connection.execute(
        "INSERT INTO stories (project_id, run_id, card_id, title, level, status, position) VALUES (?, ?, ?, 'T', 0, ?, ?)",
        (P, run_id, card_id, status, position),
    )


def _subtask(
    connection: sqlite3.Connection, run_id: str, story_id: str, card_id: str, *, position: int, status: str = "pending"
) -> None:
    connection.execute(
        "INSERT INTO subtasks (project_id, run_id, story_id, card_id, branch, base_branch, status, position)"
        " VALUES (?, ?, ?, ?, 'b', 'main', ?, ?)",
        (P, run_id, story_id, card_id, status, position),
    )


def _phase(
    connection: sqlite3.Connection,
    run_id: str,
    story_id: str,
    card_id: str,
    name: str,
    *,
    position: int,
    status: str = "pending",
    started_at: str | None = None,
) -> None:
    connection.execute(
        "INSERT INTO phases (project_id, run_id, story_id, card_id, name, kind, status, started_at, position)"
        " VALUES (?, ?, ?, ?, ?, 'agent', ?, ?, ?)",
        (P, run_id, story_id, card_id, name, status, started_at, position),
    )


def _attempt(
    connection: sqlite3.Connection,
    run_id: str,
    story_id: str,
    card_id: str,
    phase: str,
    n: int,
    *,
    status: str = "started",
    dispatch: str = _DISPATCH,
) -> None:
    connection.execute(
        "INSERT INTO attempts (project_id, run_id, story_id, card_id, phase, n, status, dispatch) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (P, run_id, story_id, card_id, phase, n, status, dispatch),
    )


def _a_run_with_a_tree(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=T1, milestone_id="m-1")
    _story(connection, "run-a", "s-2", position=2)
    _story(connection, "run-a", "s-1", position=1, status="started")
    _subtask(connection, "run-a", "s-1", "c-1", position=1, status="started")
    _phase(connection, "run-a", "s-1", "c-1", "plan", position=2)
    _phase(connection, "run-a", "s-1", "c-1", "spec", position=1, status="started", started_at=T1)
    _attempt(connection, "run-a", "s-1", "c-1", "spec", 2, status="ok")
    _attempt(connection, "run-a", "s-1", "c-1", "spec", 1, status="gate_failed")
    _insert_run(connection, "run-b", project_id=Q, started_at=T2)
    _story(connection, "run-b", "s-1", position=1)
    _subtask(connection, "run-b", "s-1", "c-1", position=1)
    _phase(connection, "run-b", "s-1", "c-1", "spec", position=1)
    _attempt(connection, "run-b", "s-1", "c-1", "spec", 9)


def _ids(summaries) -> list[str]:
    return [summary.id for summary in summaries]


def _page_through(queries: RunQueries, scope: int | AllProjects, limit: int) -> list[str]:
    """Every id `scope` lists, page by page of `limit`, each page starting after the last id of the one before, until an
    empty page."""
    seen: list[str] = []
    before = None
    for _ in range(50):
        page = queries.list_runs(project_id=scope, limit=limit, before=before)
        if not page:
            return seen
        assert len(page) <= limit
        seen.extend(_ids(page))
        found = queries.run_cursor(page[-1].id)
        assert found is not None
        before = found[0]
    raise AssertionError(f"paging never ended: {seen}")


def _instants(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-early", project_id=P, started_at="2026-10-01T08:59:59+00:00")
    _insert_run(connection, "run-exact", project_id=P, started_at=T1)
    _insert_run(connection, "run-half", project_id=P, started_at="2026-10-01T09:00:00.500000+00:00")
    _insert_run(connection, "run-null", project_id=P, started_at=None)


def _task_run(workflow: str, own: tuple[tuple[str, int], ...], others: tuple[tuple[str, int], ...]) -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None, workflow=workflow)
        _insert_run(connection, "run-b", project_id=Q, started_at=None, workflow="task")
        for card_id, position in own:
            _subtask(connection, "run-a", "s-1", card_id, position=position)
        for card_id, position in others:
            _subtask(connection, "run-b", "s-1", card_id, position=position)

    return seed


def _bare(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=None)


def _counted(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=None)
    _insert_run(connection, "run-b", project_id=Q, started_at=None)
    for position, status in enumerate(("done", "failed", "cancelled"), start=1):
        _story(connection, "run-a", f"s-{position}", position=position, status=status)
    for position, status in enumerate(("done", "done", "escalated", "stopped"), start=1):
        _subtask(connection, "run-a", "s-1", f"c-{position}", position=position, status=status)
    _story(connection, "run-b", "s-1", position=1, status="done")
    _subtask(connection, "run-b", "s-1", "c-1", position=1, status="done")


Phase = tuple[str, str, str, int, str, str | None]


def _in_flight(phases: tuple[Phase, ...], attempts: tuple[tuple[str, str, int], ...] = ()) -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None)
        _insert_run(connection, "run-b", project_id=Q, started_at=None)
        for story_id, card_id, name, position, status, started_at in phases:
            _phase(connection, "run-a", story_id, card_id, name, position=position, status=status, started_at=started_at)
        for run_id, phase, n in attempts:
            _attempt(connection, run_id, "s-1", "c-1", phase, n)

    return seed


_SPEC_STARTED: tuple[Phase, ...] = (("s-1", "c-1", "spec", 1, "started", T1),)

_EVERY_QUERY: list[Callable[[RunQueries], object]] = [
    lambda queries: queries.list_runs(project_id=ALL_PROJECTS),
    lambda queries: queries.latest_run_id(project_id=P),
    lambda queries: queries.run_cursor("run-a"),
    lambda queries: queries.run_project_id("run-a"),
    lambda queries: queries.run_known("run-a"),
]


def test_list_runs_lists_only_the_given_projects_runs(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=T2)

    queries = _seeded(tmp_path, seed)
    assert (
        _ids(queries.list_runs(project_id=P)),
        _ids(queries.list_runs(project_id=Q)),
        queries.list_runs(project_id=None),
        queries.latest_run_id(project_id=P),
        queries.latest_run_id(project_id=None),
    ) == (["run-mine"], ["run-theirs"], [], "run-mine", None)


def test_run_project_id_is_the_runs_project_or_none(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=T2)

    queries = _seeded(tmp_path, seed)
    assert (queries.run_project_id("run-mine"), queries.run_project_id("run-theirs"), queries.run_project_id("no-such-run")) == (
        P,
        Q,
        None,
    )


def test_run_known_is_true_for_an_events_row_or_a_runs_row(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-rows", project_id=P, started_at=None)
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (?, 'run-events', 1, ?, 'lease_acquired', '{}', 'live')",
            (P, TS),
        )

    client = _client(tmp_path)
    _seed(client, seed)
    queries = RunQueries(client)
    with client.connect() as connection:
        known = (queries.run_known("run-rows"), queries.run_known("run-events"), queries.run_known("nope"))
        open_after = connection.in_transaction
    assert (known, open_after) == ((True, True, False), False)


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda queries: queries.list_runs(P), id="list-runs-positional"),
        pytest.param(lambda queries: queries.list_runs(), id="list-runs-missing"),
        pytest.param(lambda queries: queries.latest_run_id(P), id="latest-run-id-positional"),
        pytest.param(lambda queries: queries.latest_run_id(), id="latest-run-id-missing"),
    ],
)
def test_list_runs_and_latest_run_id_take_project_id_by_keyword_only(tmp_path, call):
    queries = RunQueries(_client(tmp_path))
    with pytest.raises(TypeError):
        call(queries)


def test_list_runs_rows_carry_their_project_beside_their_own_repo_dir(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-mine", project_id=P, started_at=T1))
    [summary] = queries.list_runs(project_id=P)
    assert (summary.project, summary.repo_dir) == (RunProject(id=P, repo_dir=Path("/repo")), Path("/runs-repo"))


def test_list_runs_lists_a_run_with_no_project_row_with_a_null_project(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_orphan(connection, "run-orphan", started_at=None))
    [summary] = queries.list_runs(project_id=ORPHAN)
    assert (summary.id, summary.project) == ("run-orphan", None)


def test_all_projects_lists_every_projects_runs_in_one_order(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-a1", project_id=P, started_at="2026-09-01T09:00:00+00:00")
        _insert_run(connection, "run-b2", project_id=Q, started_at="2026-09-02T09:00:00+00:00")
        _insert_run(connection, "run-a3", project_id=P, started_at="2026-09-03T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    listed = queries.list_runs(project_id=ALL_PROJECTS)
    assert (_ids(listed), [summary.project.id for summary in listed], queries.list_runs(project_id=None)) == (
        ["run-a3", "run-b2", "run-a1"],
        [P, Q, P],
        [],
    )


def test_all_projects_lists_a_run_with_no_project_row_with_a_null_project(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at="2026-09-02T09:00:00+00:00")
        _insert_orphan(connection, "run-orphan", started_at="2026-09-01T09:00:00+00:00")

    listed = _seeded(tmp_path, seed).list_runs(project_id=ALL_PROJECTS)
    assert (_ids(listed), [summary.project for summary in listed]) == (
        ["run-mine", "run-orphan"],
        [RunProject(id=P, repo_dir=Path("/repo")), None],
    )


def test_all_projects_lists_a_legacy_cancelled_run_as_canceled(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-old", project_id=Q, started_at="2026-09-01T09:00:00+00:00", status="cancelled")
        _insert_run(connection, "run-new", project_id=P, started_at="2026-09-02T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    listed = queries.list_runs(project_id=ALL_PROJECTS, limit=1)
    cursor, _ = queries.run_cursor("run-new")
    rest = queries.list_runs(project_id=ALL_PROJECTS, limit=1, before=cursor)
    assert (_ids(listed), [(summary.id, summary.status) for summary in rest]) == (["run-new"], [("run-old", "canceled")])


def test_limit_returns_the_newest_rows(tmp_path):
    def seed(connection):
        for day in (1, 2, 3):
            _insert_run(connection, f"run-{day}", project_id=P, started_at=f"2026-09-0{day}T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    assert (_ids(queries.list_runs(project_id=P, limit=2)), _ids(queries.list_runs(project_id=P, limit=10))) == (
        ["run-3", "run-2"],
        ["run-3", "run-2", "run-1"],
    )


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_paging_by_run_id_never_skips_or_repeats_a_run(tmp_path, limit):
    def seed(connection):
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-c", project_id=Q, started_at=T2)
        _insert_run(connection, "run-d", project_id=P, started_at=T2)
        _insert_run(connection, "run-e", project_id=P, started_at=T3)
        _insert_run(connection, "run-n1", project_id=P, started_at=None)
        _insert_run(connection, "run-n2", project_id=Q, started_at=None)

    queries = _seeded(tmp_path, seed)
    assert (
        _page_through(queries, P, limit),
        _page_through(queries, ALL_PROJECTS, limit),
        _ids(queries.list_runs(project_id=ALL_PROJECTS)),
    ) == (
        _ids(queries.list_runs(project_id=P)),
        ["run-e", "run-d", "run-c", "run-b", "run-a", "run-n2", "run-n1"],
        ["run-e", "run-d", "run-c", "run-b", "run-a", "run-n2", "run-n1"],
    )


def test_a_dated_cursor_keeps_every_null_started_run(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-n", project_id=P, started_at=None)

    queries = _seeded(tmp_path, seed)
    cursor, _ = queries.run_cursor("run-b")
    assert _ids(queries.list_runs(project_id=P, before=cursor)) == ["run-a", "run-n"]


def test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-dated", project_id=P, started_at=T1)
        for run_id in ("run-n1", "run-n2", "run-n3"):
            _insert_run(connection, run_id, project_id=P, started_at=None)

    queries = _seeded(tmp_path, seed)
    cursor, _ = queries.run_cursor("run-n2")
    assert (cursor, _ids(queries.list_runs(project_id=P, before=cursor))) == (
        RunCursor(started_at=None, id="run-n2"),
        ["run-n1"],
    )


def test_the_last_row_as_cursor_is_an_empty_page(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=T1))
    cursor, _ = queries.run_cursor("run-a")
    assert queries.list_runs(project_id=P, limit=5, before=cursor) == []


@pytest.mark.parametrize(
    "before",
    [
        pytest.param(datetime(2026, 10, 1, 9, 0, tzinfo=UTC), id="utc"),
        pytest.param(datetime(2026, 10, 1, 11, 0, tzinfo=timezone(timedelta(hours=2))), id="offset"),
        pytest.param(datetime.fromisoformat("2026-10-01T09:00:00"), id="naive"),
        pytest.param(datetime.fromisoformat("2026-10-01T09:00:00Z"), id="z"),
        pytest.param(datetime(2026, 10, 1, 14, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))), id="half-hour-offset"),
    ],
)
def test_before_an_instant_is_strict_and_compared_in_utc(tmp_path, before):
    queries = _seeded(tmp_path, _instants)
    assert _ids(queries.list_runs(project_id=P, before=before)) == ["run-early"]


def test_before_an_instant_counts_fractional_seconds_and_drops_null_starts(tmp_path):
    queries = _seeded(tmp_path, _instants)
    half = datetime(2026, 10, 1, 9, 0, 0, 500000, tzinfo=UTC)
    half_at_plus_two = datetime(2026, 10, 1, 11, 0, 0, 500000, tzinfo=timezone(timedelta(hours=2)))
    later = datetime(2026, 10, 2, tzinfo=UTC)
    assert (
        _ids(queries.list_runs(project_id=P, before=half)),
        _ids(queries.list_runs(project_id=P, before=half_at_plus_two)),
        _ids(queries.list_runs(project_id=P, before=later)),
        _ids(queries.list_runs(project_id=P, limit=1, before=later)),
    ) == (["run-exact", "run-early"], ["run-exact", "run-early"], ["run-half", "run-exact", "run-early"], ["run-half"])


def test_list_runs_pages_fractional_seconds_in_instant_order(tmp_path):
    queries = _seeded(tmp_path, _instants)
    in_order = ["run-half", "run-exact", "run-early", "run-null"]
    assert (_ids(queries.list_runs(project_id=P)), _page_through(queries, P, 1)) == (in_order, in_order)


def test_run_cursor_is_the_stored_started_at_id_and_project(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=None)

    queries = _seeded(tmp_path, seed)
    assert (queries.run_cursor("run-mine"), queries.run_cursor("run-theirs"), queries.run_cursor("no-such-run")) == (
        (RunCursor(started_at=T1, id="run-mine"), P),
        (RunCursor(started_at=None, id="run-theirs"), Q),
        None,
    )


def test_list_runs_takes_no_positional_argument(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=T1))
    with pytest.raises(TypeError):
        queries.list_runs(P, 5)
    assert queries.list_runs(project_id=P) == queries.list_runs(project_id=P, limit=None, before=None)


def test_a_summary_carries_the_runs_row_as_stored(tmp_path):
    queries = _seeded(
        tmp_path,
        lambda connection: _insert_run(
            connection, "run-a", project_id=P, started_at="2026-10-01T09:00:00.250000+00:00", status="escalated", milestone_id="m-1"
        ),
    )
    [summary] = queries.list_runs(project_id=P)
    assert (
        summary.workflow,
        summary.base_branch,
        summary.branch_prefix,
        summary.status,
        summary.started_at,
        summary.milestone_id,
        summary.lease,
    ) == ("milestone", "main", "m1/", "escalated", datetime(2026, 10, 1, 9, 0, 0, 250000, tzinfo=UTC), "m-1", None)


@pytest.mark.parametrize(
    "workflow, own, others, expected",
    [
        pytest.param("task", (("c-a", 2), ("c-b", 1)), (), "c-b", id="lowest-position"),
        pytest.param("task", (("c-z", 1), ("c-y", 1)), (), "c-y", id="lowest-card-at-one-position"),
        pytest.param("task", (), (), None, id="no-subtask"),
        pytest.param("milestone", (("c-a", 1),), (), None, id="not-a-task-run"),
        pytest.param("task", (), (("c-x", 1),), None, id="another-runs-subtask"),
    ],
)
def test_a_summarys_card_is_the_task_runs_first_subtask(tmp_path, workflow, own, others, expected):
    [summary] = _seeded(tmp_path, _task_run(workflow, own, others)).list_runs(project_id=P)
    assert summary.card_id == expected


@pytest.mark.parametrize(
    "config, outcome, expected",
    [
        pytest.param('{"story_id": "s-1"}', nullcontext(), ["s-1"], id="story-run"),
        pytest.param("{}", nullcontext(), [None], id="no-key"),
        pytest.param('{"story_id": null}', nullcontext(), [None], id="null"),
        pytest.param('{"story_id": 5}', pytest.raises(ValueError, match="validation error"), None, id="number"),
        pytest.param("not json", pytest.raises(sqlite3.OperationalError, match="malformed JSON"), None, id="not-json"),
    ],
)
def test_a_summarys_story_is_its_configs_story_id(tmp_path, config, outcome, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, config=config))
    with outcome:
        assert [summary.story_id for summary in queries.list_runs(project_id=P)] == expected


def test_a_summary_reads_every_run_status_and_only_those(tmp_path):
    values = get_args(get_args(RunStatus)[0])

    def seed(connection):
        for value in values:
            _insert_run(connection, f"run-{value}", project_id=P, started_at=None, status=value)

    listed = _seeded(tmp_path / "every", seed).list_runs(project_id=P)
    bogus = _seeded(tmp_path / "bogus", lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, status="bogus"))
    with pytest.raises(ValueError, match="validation error"):
        bogus.list_runs(project_id=P)
    assert (set(values), {summary.id: summary.status for summary in listed}) == (
        set(get_args(get_args(Status)[0])),
        {f"run-{value}": value for value in values},
    )


@pytest.mark.parametrize(
    "seed, expected",
    [
        pytest.param(
            _bare,
            RunProgress(stories=ProgressCount(done=0, total=0), subtasks=ProgressCount(done=0, total=0), current=None),
            id="no-tree-rows",
        ),
        pytest.param(
            _counted,
            RunProgress(stories=ProgressCount(done=1, total=3), subtasks=ProgressCount(done=2, total=4), current=None),
            id="only-done-counts-toward-done",
        ),
    ],
)
def test_progress_counts_done_of_total_at_each_level(tmp_path, seed, expected):
    [summary] = _seeded(tmp_path, seed).list_runs(project_id=P)
    assert summary.progress == expected


@pytest.mark.parametrize(
    "phases, expected",
    [
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "started", T2)),
            ProgressCurrent(card="c-1", phase="plan", attempt=None),
            id="started-last",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", None), ("s-1", "c-2", "plan", 1, "started", T1)),
            ProgressCurrent(card="c-2", phase="plan", attempt=None),
            id="null-start-sorts-last",
        ),
        pytest.param(
            (("s-2", "c-1", "spec", 1, "started", T1), ("s-1", "c-2", "plan", 1, "started", T1)),
            ProgressCurrent(card="c-2", phase="plan", attempt=None),
            id="smaller-story-wins-a-tie",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "started", T1)),
            ProgressCurrent(card="c-1", phase="spec", attempt=None),
            id="smaller-position-wins-a-tie",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "done", T2)),
            ProgressCurrent(card="c-1", phase="spec", attempt=None),
            id="a-done-phase-is-never-current",
        ),
        pytest.param((("s-1", "c-1", "spec", 1, "done", T1),), None, id="no-started-phase"),
    ],
)
def test_progress_current_is_the_started_phase_that_started_last(tmp_path, phases, expected):
    [summary] = _seeded(tmp_path, _in_flight(phases)).list_runs(project_id=P)
    assert summary.progress.current == expected


@pytest.mark.parametrize(
    "attempts, expected",
    [
        pytest.param((("run-a", "spec", 1), ("run-a", "spec", 3)), 3, id="highest-n"),
        pytest.param((), None, id="no-attempt-row"),
        pytest.param((("run-a", "plan", 5), ("run-a", "spec", 1)), 1, id="another-phase"),
        pytest.param((("run-b", "spec", 7),), None, id="other-run"),
    ],
)
def test_progress_current_attempt_is_the_highest_n_or_none(tmp_path, attempts, expected):
    [summary] = _seeded(tmp_path, _in_flight(_SPEC_STARTED, attempts)).list_runs(project_id=P)
    assert summary.progress.current == ProgressCurrent(card="c-1", phase="spec", attempt=expected)


def test_latest_run_id_is_the_first_row_list_runs_lists(tmp_path):
    client = _client(tmp_path)
    queries = RunQueries(client)
    fresh = (queries.latest_run_id(project_id=P), queries.list_runs(project_id=ALL_PROJECTS))

    def seed(connection):
        _project(connection, "/empty")
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-c", project_id=P, started_at=T2)
        _insert_run(connection, "run-n", project_id=P, started_at=None)
        _insert_run(connection, "run-q", project_id=Q, started_at=T3)

    _seed(client, seed)
    assert (
        fresh,
        queries.latest_run_id(project_id=P),
        queries.latest_run_id(project_id=ALL_PROJECTS),
        queries.latest_run_id(project_id=3),
    ) == ((None, []), "run-c", "run-q", None)


def test_no_query_writes_or_leaves_a_transaction_open(tmp_path):
    client = _client(tmp_path)
    _seed(client, _a_run_with_a_tree)
    queries = RunQueries(client)
    with client.connect() as connection:
        before = connection.total_changes
        inside = [(query(queries) is not None, connection.in_transaction) for query in _EVERY_QUERY]
        changed_inside = connection.total_changes - before
    outside = [query(queries) is not None for query in _EVERY_QUERY]
    with client.connect() as connection:
        after = (connection.total_changes - before, connection.in_transaction)
    with client.connect() as connection:
        _insert_run(connection, "run-uncommitted", project_id=P, started_at=None)
        joined = (
            queries.run_known("run-uncommitted"),
            queries.run_project_id("run-uncommitted"),
            connection.in_transaction,
        )
    assert (inside, changed_inside, outside, after, joined, queries.run_known("run-uncommitted")) == (
        [(True, False)] * len(_EVERY_QUERY),
        0,
        [True] * len(_EVERY_QUERY),
        (0, False),
        (True, P, True),
        False,
    )
```

Notes for the engineer:
- `_insert_orphan` commits first, then switches foreign keys off: `PRAGMA foreign_keys` is a no-op inside an open transaction, and `_projects` has just opened one (Finding 4 of the spec).
- The last element of the final tuple in `test_no_query_writes_or_leaves_a_transaction_open` is `False` because the caller's outermost block rolled back the uncommitted run when it ended; that proves no query committed it.
- `_page_through` and the seed helpers loop; test bodies do not branch.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_run_queries.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.run_queries'`.

- [ ] **Step 4: Write `run_queries.py`**

Create `unlit/modules/runstore/adapters/run_queries.py`:

```python
import json
import sqlite3
from datetime import UTC, datetime
from typing import Literal

from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary

_CURRENT_PHASE_SQL = """
SELECT phases.card_id AS card,
       phases.name    AS phase,
       (SELECT MAX(attempts.n) FROM attempts
         WHERE attempts.run_id   = phases.run_id
           AND attempts.story_id = phases.story_id
           AND attempts.card_id  = phases.card_id
           AND attempts.phase    = phases.name) AS attempt
  FROM phases
 WHERE phases.run_id = ? AND phases.status = 'started'
 ORDER BY phases.started_at DESC, phases.story_id, phases.card_id, phases.position
 LIMIT 1
"""
"""The run's in-flight phase: the `started` one that started last (a NULL `started_at` sorts last under `DESC`), ties
broken by story, card, then position, with the highest attempt number of that phase, or NULL before its first attempt
row."""


class RunQueries:
    """Read-only queries over the run database's projection: each run's summary with its progress, one run's listing
    cursor and single fields, and one run's assembled tree.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that block and
    sees what the block sees; a caller lists runs and loads one over one connection by opening one block. No method
    writes, commits, rolls back or begins a transaction. SQLite errors propagate unchanged.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
    ) -> list[RunSummary]:
        """The runs of project `project_id`, newest first, each as a `RunSummary`.

        An `int` lists only the rows whose `runs.project_id` is that id; `None` (a repository with no `projects` row)
        lists nothing; `ALL_PROJECTS` lists every project's runs in one order, not grouped by project.

        The order is `started_at DESC, id DESC`, compared as stored text: a NULL `started_at` sorts last, and within one
        `started_at` the larger id comes first. `limit` keeps at most that many rows (`None`: all); the caller checks it
        is at least 1. `before` starts the page later in that order:

        - a `RunCursor` keeps the rows strictly after the cursor run. With a dated cursor that is every earlier
          `started_at`, the same `started_at` with a smaller id, and every NULL `started_at`; with a NULL one, the NULL
          `started_at` rows with a smaller id. Paging by the last id of each page never skips or repeats a run.
        - a `datetime` keeps the rows whose `started_at` is a strictly earlier instant; NULL `started_at` rows are
          dropped. A naive value is taken as UTC, an aware one converted to UTC, and the result compared as `isoformat()`
          text, which is the instant order because every stored `started_at` shares one UTC format (`'+'` sorts below
          `'.'`, so a whole second precedes its fractions).

        `limit` and `before` apply in SQL, so `progress` is counted only for the rows returned. Each row is validated:
        the legacy status `cancelled` reads `canceled` and a status outside the seven raises `ValidationError`.
        `card_id` is the card of a `task` run's subtask row with the lowest `position`, then the lowest card id, and
        `None` for any other workflow or with no subtask row. `story_id` is the `config` JSON's `story_id`, `None` when
        the key is absent or null; a `config` that is not JSON raises `sqlite3.OperationalError`, and a `story_id` that
        is neither a string nor null raises `ValidationError`. `lease` is always `None`. `progress` is always filled:
        `done` of `total` stories and subtasks of the run, where only status `done` counts toward `done`, and `current`
        the run's `started` phase that started last (`None` when no phase is `started`); a run with no tree rows is 0 of
        0 with no `current`. `project` is the run's `projects` row, `None` when `runs.project_id` names none, and such a
        run is still listed.
        """
        if project_id is None:
            return []
        where: list[str] = []
        params: list[object] = []
        if not isinstance(project_id, AllProjects):
            where.append("runs.project_id = ?")
            params.append(project_id)
        if isinstance(before, RunCursor):
            if before.started_at is None:
                where.append("(runs.started_at IS NULL AND runs.id < ?)")
                params.append(before.id)
            else:
                where.append("(runs.started_at < ? OR (runs.started_at = ? AND runs.id < ?) OR runs.started_at IS NULL)")
                params.extend([before.started_at, before.started_at, before.id])
        elif isinstance(before, datetime):
            instant = before.replace(tzinfo=UTC) if before.tzinfo is None else before.astimezone(UTC)
            where.append("runs.started_at < ?")
            params.append(instant.isoformat())
        sql = (
            "SELECT runs.id, runs.workflow, runs.repo_dir, runs.base_branch, runs.branch_prefix, runs.status,"
            " runs.started_at, runs.milestone_id, runs.config -> '$.story_id' AS story_id,"
            " CASE WHEN runs.workflow = 'task' THEN ("
            "   SELECT subtasks.card_id FROM subtasks WHERE subtasks.run_id = runs.id"
            "    ORDER BY subtasks.position, subtasks.card_id LIMIT 1"
            " ) END AS card_id,"
            " projects.id AS project_key, projects.repo_dir AS project_repo_dir"
            " FROM runs LEFT JOIN projects ON projects.id = runs.project_id"
        )
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY runs.started_at DESC, runs.id DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._store.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
            return [_summary(connection, row) for row in rows]

    def latest_run_id(self, *, project_id: int | None) -> str | None:
        """The id of the first run `list_runs(project_id=project_id)` lists, or `None` when it lists none.

        Scoped exactly as `list_runs`: `None` gives `None`, and a newer run of another project is never returned.
        """
        summaries = self.list_runs(project_id=project_id)
        return summaries[0].id if summaries else None

    def run_project_id(self, run_id: str) -> int | None:
        """`runs.project_id` of `run_id`, or `None` when the run has no `runs` row."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else row["project_id"]

    def run_known(self, run_id: str) -> bool:
        """Whether `run_id` has an `events` row, of any kind and any project, or a `runs` row.

        Lease and claim events can precede the run's `runs` row, and a `runs` row can exist without events: either makes
        the run known. The one definition of a run looked up by id alone.
        """
        with self._store.connect() as connection:
            row = connection.execute(
                "SELECT EXISTS (SELECT 1 FROM events WHERE run_id = ?) OR EXISTS (SELECT 1 FROM runs WHERE id = ?)",
                (run_id, run_id),
            ).fetchone()
        return bool(row[0])

    def run_cursor(self, run_id: str) -> tuple[RunCursor, int] | None:
        """`run_id` as a `list_runs` `before` cursor, with its `runs.project_id`, or `None` when the run has no `runs` row.

        The cursor holds the stored `started_at` text, so the keyset compares exactly the value the listing sorted. The
        project id lets a caller scoped to one repository refuse a run of another project.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT started_at, id, project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        return RunCursor(started_at=row["started_at"], id=row["id"]), row["project_id"]


def _progress_count(connection: sqlite3.Connection, table: Literal["stories", "subtasks"], run_id: str) -> ProgressCount:
    row = connection.execute(
        f"SELECT COUNT(*) AS total, COALESCE(SUM(status = 'done'), 0) AS done FROM {table} WHERE run_id = ?", (run_id,)
    ).fetchone()
    return ProgressCount(done=row["done"], total=row["total"])


def _run_progress(connection: sqlite3.Connection, run_id: str) -> RunProgress:
    row = connection.execute(_CURRENT_PHASE_SQL, (run_id,)).fetchone()
    return RunProgress(
        stories=_progress_count(connection, "stories", run_id),
        subtasks=_progress_count(connection, "subtasks", run_id),
        current=None if row is None else ProgressCurrent(**dict(row)),
    )


def _summary(connection: sqlite3.Connection, row: sqlite3.Row) -> RunSummary:
    fields = dict(row)
    project_key = fields.pop("project_key")
    project_repo_dir = fields.pop("project_repo_dir")
    return RunSummary.model_validate(
        {
            **fields,
            "story_id": None if fields["story_id"] is None else json.loads(fields["story_id"]),
            "progress": _run_progress(connection, fields["id"]),
            "project": None if project_key is None else RunProject(id=project_key, repo_dir=project_repo_dir),
        }
    )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_run_queries.py -q`
Expected: PASS, every case; none skipped.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`, no `strict:` finding. If ruff reports `E501` on a line, wrap that line (limit 140); if it reports `I001`, run `uv run ruff check --fix`. If `xarch` lists `latest_run_id` as `pass-through`, stop and report it (the spec says it is not a pure forward).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore/adapters/run_queries.py tests/modules/runstore/adapters/test_run_queries.py
git commit -m "runstore: RunQueries.list_runs, latest_run_id, run_cursor, run_project_id, run_known (4f9f6e54)"
```

---

### Task 3: `RunQueries`, one run's tree, status and config

**Files:**
- Modify: `unlit/modules/runstore/adapters/run_queries.py` (imports at the top; three methods appended to `RunQueries` after `run_cursor`; four private functions appended at the end of the file)
- Modify: `tests/modules/runstore/adapters/test_run_queries.py` (imports; `_EVERY_QUERY`; five tests appended)

**Interfaces:**
- Consumes: Task 2's `RunQueries`, builders `_client`, `_seed`, `_seeded`, `_insert_run`, `_story`, `_subtask`, `_phase`, `_attempt`, `_a_run_with_a_tree`, `_DISPATCH`, `_EVERY_QUERY`, constants `T1`, `P`; `unlit.modules.runs.contract.Attempt`, `Dispatch`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`; `unlit.kernel.logic.canceled.canonical_status`.
- Produces:
  - `RunQueries.load_run(self, run_id: str) -> Run | None`
  - `RunQueries.run_status(self, run_id: str) -> str | None`
  - `RunQueries.run_config(self, run_id: str) -> RunConfig | None`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runstore/adapters/test_run_queries.py`, replace the line

```python
from unlit.modules.runs.contract import Status
```

with

```python
from unlit.modules.runs.contract import Attempt, Dispatch, PhaseRun, Run, RunConfig, Status, StoryRun, SubtaskRun
```

Replace the `_EVERY_QUERY` definition with:

```python
_EVERY_QUERY: list[Callable[[RunQueries], object]] = [
    lambda queries: queries.list_runs(project_id=ALL_PROJECTS),
    lambda queries: queries.latest_run_id(project_id=P),
    lambda queries: queries.run_cursor("run-a"),
    lambda queries: queries.run_project_id("run-a"),
    lambda queries: queries.run_known("run-a"),
    lambda queries: queries.load_run("run-a"),
    lambda queries: queries.run_status("run-a"),
    lambda queries: queries.run_config("run-a"),
]
```

Add, after `_SPEC_STARTED`:

```python
_NO_MODEL = json.dumps({"harness": "claude", "role": "r", "cwd": "/w", "prompt_path": "/p", "result_path": "/r"})


def _drifted(*, story_status: str = "pending", dispatch: str = _DISPATCH, config: str = "{}", run_status: str = "started") -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None, status=run_status, config=config)
        _story(connection, "run-a", "s-1", position=1, status=story_status)
        _subtask(connection, "run-a", "s-1", "c-1", position=1)
        _phase(connection, "run-a", "s-1", "c-1", "spec", position=1)
        _attempt(connection, "run-a", "s-1", "c-1", "spec", 1, dispatch=dispatch)

    return seed
```

Append at the end of the file:

```python
def test_load_run_assembles_the_tree_in_position_order(tmp_path):
    dispatch = Dispatch(harness="claude", model="m", role="r", cwd=Path("/w"), prompt_path=Path("/p"), result_path=Path("/r"))
    started = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
    expected = Run(
        id="run-a",
        workflow="milestone",
        repo_dir=Path("/runs-repo"),
        base_branch="main",
        branch_prefix="m1/",
        status="started",
        started_at=started,
        config=RunConfig(),
        milestone_id="m-1",
        stories=[
            StoryRun(
                card_id="s-1",
                title="T",
                level=0,
                status="started",
                subtasks=[
                    SubtaskRun(
                        card_id="c-1",
                        branch="b",
                        base_branch="main",
                        status="started",
                        phases=[
                            PhaseRun(
                                name="spec",
                                kind="agent",
                                status="started",
                                started_at=started,
                                attempts=[
                                    Attempt(n=1, dispatch=dispatch, status="gate_failed"),
                                    Attempt(n=2, dispatch=dispatch, status="ok"),
                                ],
                            ),
                            PhaseRun(name="plan", kind="agent", status="pending"),
                        ],
                    )
                ],
            ),
            StoryRun(card_id="s-2", title="T", level=0, status="pending"),
        ],
    )
    assert _seeded(tmp_path, _a_run_with_a_tree).load_run("run-a") == expected


def test_load_run_is_none_for_an_unknown_run(tmp_path):
    fresh = RunQueries(_client(tmp_path / "fresh"))
    seeded = _seeded(tmp_path / "seeded", _a_run_with_a_tree)
    assert (fresh.load_run("run-a"), seeded.load_run("no-such-run")) == (None, None)


@pytest.mark.parametrize(
    "seed, outcome, expected",
    [
        pytest.param(_drifted(story_status="bogus"), pytest.raises(ValueError, match="validation error"), None, id="story-status"),
        pytest.param(_drifted(dispatch=_NO_MODEL), pytest.raises(ValueError, match="validation error"), None, id="dispatch-without-model"),
        pytest.param(_drifted(config='{"nope": 1}'), pytest.raises(ValueError, match="validation error"), None, id="config-unknown-key"),
        pytest.param(_drifted(run_status="cancelled"), nullcontext(), "canceled", id="legacy-cancelled"),
    ],
)
def test_load_run_refuses_a_drifted_projection(tmp_path, seed, outcome, expected):
    queries = _seeded(tmp_path, seed)
    with outcome:
        assert queries.load_run("run-a").status == expected


@pytest.mark.parametrize(
    "stored, run_id, expected",
    [
        pytest.param("done", "run-a", "done", id="done"),
        pytest.param("cancelled", "run-a", "canceled", id="legacy-cancelled"),
        pytest.param("bogus", "run-a", "bogus", id="unvalidated"),
        pytest.param("done", "no-such-run", None, id="unknown-run"),
    ],
)
def test_run_status_is_the_stored_status_with_the_legacy_spelling_read(tmp_path, stored, run_id, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, status=stored))
    assert queries.run_status(run_id) == expected


@pytest.mark.parametrize(
    "config, run_id, outcome, expected",
    [
        pytest.param(
            '{"launcher": "bwrap", "story_id": "s-1"}',
            "run-a",
            nullcontext(),
            RunConfig(launcher="bwrap", story_id="s-1"),
            id="recorded",
        ),
        pytest.param("{}", "run-a", nullcontext(), RunConfig(), id="defaults"),
        pytest.param('{"nope": 1}', "run-a", pytest.raises(ValueError, match="validation error"), None, id="unknown-key"),
        pytest.param("{}", "no-such-run", nullcontext(), None, id="unknown-run"),
    ],
)
def test_run_config_is_the_validated_config_or_none(tmp_path, config, run_id, outcome, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, config=config))
    with outcome:
        assert queries.run_config(run_id) == expected
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_run_queries.py -q`
Expected: FAIL — `AttributeError: 'RunQueries' object has no attribute 'load_run'` (and `run_status`, `run_config`) in the new tests and in `test_no_query_writes_or_leaves_a_transaction_open`; the Task 2 tests still pass.

- [ ] **Step 3: Add the three methods**

In `unlit/modules/runstore/adapters/run_queries.py`, replace the import block with:

```python
import json
import sqlite3
from datetime import UTC, datetime
from typing import Literal

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runs.contract import Attempt, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
```

Append these methods to `class RunQueries`, after `run_cursor`:

```python
    def load_run(self, run_id: str) -> Run | None:
        """One run's tree as a `Run`, or `None` when the run has no `runs` row.

        The run's `stories` are its `stories` rows in `position` order; each story's `subtasks` the rows of that run and
        story in `position` order; each subtask's `phases` the rows of that run, story and card in `position` order;
        each phase's `attempts` the rows of that run, story, card and phase in `n` order. Rows of other runs are never
        read into the tree. Every value goes through the records' validators, so a projection that drifted from them
        raises `ValidationError`; the legacy status `cancelled` reads `canceled`.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            run = Run(
                id=row["id"],
                workflow=row["workflow"],
                repo_dir=row["repo_dir"],
                base_branch=row["base_branch"],
                branch_prefix=row["branch_prefix"],
                status=row["status"],
                started_at=row["started_at"],
                config=json.loads(row["config"]),
                milestone_id=row["milestone_id"],
            )
            for story_row in connection.execute(
                "SELECT * FROM stories WHERE run_id = ? ORDER BY position", (run_id,)
            ).fetchall():
                run.stories.append(_story_run(connection, run_id, story_row))
            return run

    def run_status(self, run_id: str) -> str | None:
        """`runs.status` of `run_id`, or `None` when the run has no `runs` row.

        The legacy spelling `cancelled` is returned as `canceled`; any other stored value is returned as stored,
        unvalidated.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else canonical_status(row["status"])

    def run_config(self, run_id: str) -> RunConfig | None:
        """`runs.config` of `run_id` as a validated `RunConfig`, or `None` when the run has no `runs` row. A config the
        record refuses raises `ValidationError`."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT config FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else RunConfig.model_validate_json(row["config"])
```

Append these private functions at the end of the file:

```python
def _story_run(connection: sqlite3.Connection, run_id: str, row: sqlite3.Row) -> StoryRun:
    story = StoryRun(
        card_id=row["card_id"],
        title=row["title"],
        level=row["level"],
        status=row["status"],
        tip_branch=row["tip_branch"],
    )
    for subtask_row in connection.execute(
        "SELECT * FROM subtasks WHERE run_id = ? AND story_id = ? ORDER BY position", (run_id, story.card_id)
    ).fetchall():
        story.subtasks.append(_subtask_run(connection, run_id, story.card_id, subtask_row))
    return story


def _subtask_run(connection: sqlite3.Connection, run_id: str, story_id: str, row: sqlite3.Row) -> SubtaskRun:
    subtask = SubtaskRun(
        card_id=row["card_id"],
        branch=row["branch"],
        base_branch=row["base_branch"],
        status=row["status"],
        worktree_path=row["worktree_path"],
    )
    for phase_row in connection.execute(
        "SELECT * FROM phases WHERE run_id = ? AND story_id = ? AND card_id = ? ORDER BY position",
        (run_id, story_id, subtask.card_id),
    ).fetchall():
        subtask.phases.append(_phase_run(connection, run_id, story_id, subtask.card_id, phase_row))
    return subtask


def _phase_run(connection: sqlite3.Connection, run_id: str, story_id: str, card_id: str, row: sqlite3.Row) -> PhaseRun:
    phase = PhaseRun(
        name=row["name"],
        kind=row["kind"],
        status=row["status"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
        detail=row["detail"],
    )
    for attempt_row in connection.execute(
        "SELECT * FROM attempts WHERE run_id = ? AND story_id = ? AND card_id = ? AND phase = ? ORDER BY n",
        (run_id, story_id, card_id, phase.name),
    ).fetchall():
        phase.attempts.append(_attempt(attempt_row))
    return phase


def _attempt(row: sqlite3.Row) -> Attempt:
    return Attempt(
        n=row["n"],
        dispatch=json.loads(row["dispatch"]),
        status=row["status"],
        exit_code=row["exit_code"],
        duration=row["duration"],
        prompt_path=row["prompt_path"],
        result_path=row["result_path"],
        stdout_path=row["stdout_path"],
    )
```

The validation order is `am`'s: the run record first, then each story depth-first, each record validated as it is built and appended (an `append` to a record's list does not re-validate).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_run_queries.py -q`
Expected: PASS, every case; none skipped.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations`, no `strict:` finding. Wrap any line ruff reports as `E501`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/adapters/run_queries.py tests/modules/runstore/adapters/test_run_queries.py
git commit -m "runstore: RunQueries.load_run, run_status, run_config (4f9f6e54)"
```

---

### Task 4: The test map and the README

**Files:**
- Create: `docs/project/engine-test-map/test_queries.md`
- Modify: `docs/project/engine-test-map/README.md` (the milestone 2 table, after the `test_replay.md` row at line 233; the milestone 2 findings, after finding 64 at line 399; the *Not yet brought over* source table at line 411, the sentence at lines 422-424, the test-file table at line 431)

**Interfaces:**
- Consumes: the test function names of Tasks 1-3 (exact, as written in those tasks).
- Produces: nothing code uses.

- [ ] **Step 1: Recount the tests**

Run:
```bash
grep -c "^def test_" tests/modules/runstore/domain/test_run_summary.py tests/modules/runstore/domain/test_run_cursor.py tests/modules/runstore/adapters/test_run_queries.py
```
Expected: `test_run_summary.py:5`, `test_run_cursor.py:2`, `test_run_queries.py:33`. With 27 `am` tests, 5 left, 22 mapped, the added test functions are `S` 4, 5, `C` 7 and `Q` 27-40: 17. If a count differs, fix the map below to the finished table, not the other way round.

- [ ] **Step 2: Write `test_queries.md`**

Create `docs/project/engine-test-map/test_queries.md`:

```markdown
# Test map: `am` `tests/store/test_queries.py`

Source: `am` at `74cc2a0`, `tests/store/test_queries.py`. Card `4f9f6e54`.

## Findings

1. `am`'s `tests/store/test_queries.py` proves the paging and scoping of `list_runs`, but not `progress`, `card_id`,
   `story_id`, `load_run`, `run_status`, `run_config` or most of `latest_run_id`: `am` proves those through `Store` in
   `tests/test_store.py`, which is not brought over. This card proves them directly (`Q`, the 14 added tests); the
   `test_store.py` rows belong to the card that brings over `store/writer.py` and its map. Flagged for the maintainer.
2. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, because `domain/`
   may not import another module's `contract/`. `Q::test_a_summary_reads_every_run_status_and_only_those` pins that the
   two hold the same values. Moving `Status` to `kernel/` (design §6 l. 148, l. 150-152) would remove the copy, and
   joins [test_replay.md](test_replay.md) Finding 2. Flagged for the maintainer.
3. No production code uses `RunQueries` yet (in `am` its callers are `cli.py`'s `runs`, `status`, `pause`, `resume`,
   `reset` and `orchestrate.py`); it has no port, and the card that first uses it adds one. `RunLease` is never filled
   here; `cli.runs_for` fills it, with the `runs` read side. None, by design.
4. `SqliteClient` enforces `runs.project_id`'s foreign key, which `am`'s connections never did, so a run naming no
   `projects` row is reachable only with foreign keys off; the tests turn them off to pin that such a run is still
   listed with `project=None`. None, by design.
5. `RunQueries` takes the `SqliteClient` and joins the caller's `connect()` block, where `am` took a connection; a
   caller listing and loading over one connection opens one block
   (`Q::test_no_query_writes_or_leaves_a_transaction_open`). No test runs it on a `RunsDatabase` connection; this joins
   the README's milestone 2 item 13 ([test_db.md](test_db.md) Finding 4), closed by the card that brings over
   `store/writer.py`. None, by design.
6. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams of `Store`,
   `cli.py` and `orchestrate.py`, which go with those files. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `RunLease`, `ProgressCount`, `ProgressCurrent`, `RunProgress`, `RunProject`, `RunSummary` | `unlit/modules/runstore/domain/run_summary.py` |
| `models.Status` (as `RunSummary.status` uses it) | `RunStatus` in `unlit/modules/runstore/domain/run_summary.py` (Finding 2) |
| `AllProjects`, `ALL_PROJECTS`, `RunCursor` | `unlit/modules/runstore/domain/run_cursor.py` |
| `list_runs`, `latest_run_id`, `load_run`, `run_status`, `run_config`, `run_project_id`, `run_known`, `run_cursor` | methods of `RunQueries(store)` in `unlit/modules/runstore/adapters/run_queries.py` |
| `_progress_count`, `_CURRENT_PHASE_SQL`, `_run_progress`, `_summary` | private to `unlit/modules/runstore/adapters/run_queries.py` |
| `models.Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt`, `RunConfig` | `unlit.modules.runs.contract` |
| `models.canonical_status`, `models.LEGACY_CANCELED`, `models.CANCELED` | `unlit/kernel/logic/canceled.py` |
| the `conns`, `repo`, `project_id`, `other_project_id` fixtures, `_insert_run`, `_ids`, `_page_through`, `_insert_instants` | builders local to `Q` (`_client`, `_seed`, `_seeded`, `_projects`, `P`, `Q`, `_insert_run`, `_ids`, `_page_through`, `_instants`) |
| `_REPO`, `_PUBLIC_QUERY_NAMES`, `_QUERY_NAMES`, `_THROUGH_THE_PACKAGE` | left with their tests |

## Tests

`S` is `tests/modules/runstore/domain/test_run_summary.py`, `C` is `tests/modules/runstore/domain/test_run_cursor.py`,
`Q` is `tests/modules/runstore/adapters/test_run_queries.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_queries_is_a_leaf_module_of_the_store_package:55` | reshaped | `S::test_a_summary_reads_its_lease_and_project_as_their_models` | the lease is the `RunLease` model; the `__module__` half is placement, which `xarch check --strict` holds |
| `test_the_store_package_does_not_re_export_query_names:64` | left | | `unlit` has no `store` package; `xarch check --strict` holds what each part may import (Finding 6) |
| `test_queries_imports_only_the_stdlib_pydantic_and_models:71` | left | | a source scan; `xarch check --strict` holds the imports (no `pydantic` in the adapter, `runs` only through its `contract/`) (Finding 6) |
| `test_no_caller_reaches_a_query_name_through_the_store_package:108` | left | | a source scan of `am`'s callers; no `unlit` caller exists yet (Findings 3, 6) |
| `test_store_load_run_reads_through_the_queries_module:139` | left | | `Store.load_run` is `store/writer.py`, a later card of milestone 2; `unlit` tests do not patch module names (Finding 6) |
| `test_callers_call_load_run_through_the_queries_module:159` | left | | guards `am`'s `cli.py`/`orchestrate.py` patch seam: milestones 2 (read side) and 5; `unlit` tests do not patch module names (Finding 6) |
| `test_list_runs_lists_only_the_given_projects_runs:200` | moved | `Q::test_list_runs_lists_only_the_given_projects_runs` | |
| `test_run_project_id_is_the_runs_project_or_none:218` | moved | `Q::test_run_project_id_is_the_runs_project_or_none` | |
| `test_run_known_is_true_for_an_events_row_or_a_runs_row:231` | moved | `Q::test_run_known_is_true_for_an_events_row_or_a_runs_row` | |
| `test_project_id_is_keyword_only_with_no_default:249` | reshaped | `Q::test_list_runs_and_latest_run_id_take_project_id_by_keyword_only` | calls, not signature inspection |
| `test_list_runs_rows_carry_their_project_beside_their_own_repo_dir:255` | moved | `Q::test_list_runs_rows_carry_their_project_beside_their_own_repo_dir` | |
| `test_list_runs_lists_a_run_with_no_project_row_with_a_null_project:269` | reshaped | `Q::test_list_runs_lists_a_run_with_no_project_row_with_a_null_project` | foreign keys off (Finding 4) |
| `test_run_summary_project_defaults_to_none:282` | reshaped | `S::test_a_summary_needs_only_its_identity`, `S::test_every_summary_model_refuses_an_unknown_key` | built and asked, not field introspection; every model, not only `RunProject` |
| `test_all_projects_lists_every_projects_runs_in_one_order:293` | moved | `Q::test_all_projects_lists_every_projects_runs_in_one_order` | |
| `test_all_projects_lists_a_run_with_no_project_row_with_a_null_project:313` | reshaped | `Q::test_all_projects_lists_a_run_with_no_project_row_with_a_null_project` | foreign keys off (Finding 4) |
| `test_all_projects_lists_a_legacy_cancelled_run_as_canceled:328` | moved | `Q::test_all_projects_lists_a_legacy_cancelled_run_as_canceled` | |
| `test_limit_returns_the_newest_rows:354` | moved | `Q::test_limit_returns_the_newest_rows` | |
| `test_paging_by_run_id_never_skips_or_repeats_a_run:391` | moved | `Q::test_paging_by_run_id_never_skips_or_repeats_a_run` | `limit` 1, 2, 3 |
| `test_a_dated_cursor_keeps_every_null_started_run:419` | moved | `Q::test_a_dated_cursor_keeps_every_null_started_run` | |
| `test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id:434` | moved | `Q::test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id` | |
| `test_the_last_row_as_cursor_is_an_empty_page:451` | moved | `Q::test_the_last_row_as_cursor_is_an_empty_page` | |
| `test_before_an_instant_is_strict_and_compared_in_utc:481` | moved | `Q::test_before_an_instant_is_strict_and_compared_in_utc` | rows `utc`, `offset`, `naive`, `z`, and `half-hour-offset` added |
| `test_before_an_instant_counts_fractional_seconds_and_drops_null_starts:490` | moved | `Q::test_before_an_instant_counts_fractional_seconds_and_drops_null_starts` | an offset fractional instant and `limit=1` added |
| `test_list_runs_pages_fractional_seconds_in_instant_order:509` | moved | `Q::test_list_runs_pages_fractional_seconds_in_instant_order` | |
| `test_run_cursor_is_the_stored_started_at_id_and_project:529` | moved | `Q::test_run_cursor_is_the_stored_started_at_id_and_project` | |
| `test_list_runs_paging_parameters_are_keyword_only_and_default_to_none:549` | reshaped | `Q::test_list_runs_takes_no_positional_argument` | calls, not signature inspection |
| `test_all_projects_is_the_one_sentinel_instance:555` | moved | `C::test_all_projects_is_the_one_sentinel_instance` | |

Tests 27, mapped 22, left 5. Added 17.

## Added

- `S::test_a_summary_status_is_one_of_seven_and_reads_the_legacy_spelling`: one table, the seven, `legacy-cancelled`,
  `bogus`.
- `S::test_progress_current_is_required`.
- `C::test_a_run_cursor_is_frozen_and_equal_by_fields`.
- `Q::test_a_summary_carries_the_runs_row_as_stored` (Finding 1).
- `Q::test_a_summarys_card_is_the_task_runs_first_subtask`: one table, `lowest-position`, `lowest-card-at-one-position`,
  `no-subtask`, `not-a-task-run`, `another-runs-subtask` (Finding 1).
- `Q::test_a_summarys_story_is_its_configs_story_id`: one table, `story-run`, `no-key`, `null`, `number`, `not-json`
  (Finding 1).
- `Q::test_a_summary_reads_every_run_status_and_only_those` (Finding 2).
- `Q::test_progress_counts_done_of_total_at_each_level`: one table, `no-tree-rows`, `only-done-counts-toward-done`
  (Finding 1).
- `Q::test_progress_current_is_the_started_phase_that_started_last`: one table, `started-last`,
  `null-start-sorts-last`, `smaller-story-wins-a-tie`, `smaller-position-wins-a-tie`, `a-done-phase-is-never-current`,
  `no-started-phase` (Finding 1).
- `Q::test_progress_current_attempt_is_the_highest_n_or_none`: one table, `highest-n`, `no-attempt-row`,
  `another-phase`, `other-run` (Finding 1).
- `Q::test_load_run_assembles_the_tree_in_position_order` (Finding 1).
- `Q::test_load_run_is_none_for_an_unknown_run`: a fresh store and an unknown id (Finding 1).
- `Q::test_load_run_refuses_a_drifted_projection`: one table, `story-status`, `dispatch-without-model`,
  `config-unknown-key`, `legacy-cancelled` (Finding 1).
- `Q::test_run_status_is_the_stored_status_with_the_legacy_spelling_read`: one table, `done`, `legacy-cancelled`,
  `unvalidated`, `unknown-run` (Finding 1).
- `Q::test_run_config_is_the_validated_config_or_none`: one table, `recorded`, `defaults`, `unknown-key`, `unknown-run`
  (Finding 1).
- `Q::test_latest_run_id_is_the_first_row_list_runs_lists`: a fresh store, a tie, a NULL start, `ALL_PROJECTS`, a
  project with no runs (Finding 1).
- `Q::test_no_query_writes_or_leaves_a_transaction_open`: inside a caller's block, outside any block, and joining an
  uncommitted write (Finding 5).
```

- [ ] **Step 3: Add the README row**

In `docs/project/engine-test-map/README.md`, after the line

```markdown
| [test_replay.md](test_replay.md) | `tests/store/test_replay.py` | `9273e8a7` | 5 | 1 | 4 | 21 |
```

insert

```markdown
| [test_queries.md](test_queries.md) | `tests/store/test_queries.py` | `4f9f6e54` | 27 | 22 | 5 | 17 |
```

(with the numbers from Step 1's recount if they differ).

- [ ] **Step 4: Add the README findings**

After finding 64 (the two lines ending `[test_replay.md, Finding 7](test_replay.md#findings)`), insert a blank line and:

```markdown
**test_queries.md**

65. `am`'s `test_queries.py` proves `list_runs`' paging and scoping but not `progress`, `card_id`, `story_id`,
    `load_run`, `run_status`, `run_config` or most of `latest_run_id`, which `am` proves through `Store` in
    `tests/test_store.py`; this card proves them directly, and the `test_store.py` rows belong to the card that brings
    over `store/writer.py`. Flagged for the maintainer. [test_queries.md, Finding 1](test_queries.md#findings)
66. `RunSummary.status` is typed by `RunStatus`, a copy of `runs`' `Status` in runstore's `domain/`, pinned equal by a
    test; moving `Status` to `kernel/` is the maintainer's call, with finding 59. Flagged for the maintainer.
    [test_queries.md, Finding 2](test_queries.md#findings)
67. No production code uses `RunQueries` yet, so it has no port, and `RunLease` is never filled here. The card that
    first uses it adds one. None, by design. [test_queries.md, Finding 3](test_queries.md#findings)
68. `SqliteClient` enforces `runs.project_id`'s foreign key, so a run naming no `projects` row is pinned with foreign
    keys off. None, by design. [test_queries.md, Finding 4](test_queries.md#findings)
69. `RunQueries` joins the caller's `connect()` block where `am` took a connection; no test runs it on a `RunsDatabase`
    connection, which joins item 13. None, by design. [test_queries.md, Finding 5](test_queries.md#findings)
70. Five tests are left: three source scans, which `xarch check --strict` holds, and two patch seams, which go with
    `store/writer.py`, `cli.py` and `orchestrate.py`. None, by design. [test_queries.md, Finding 6](test_queries.md#findings)
```

- [ ] **Step 5: Update *Not yet brought over***

In `docs/project/engine-test-map/README.md`:

- In the source-file table, replace `` `store/{backup,queries,writer}.py` `` with `` `store/{backup,writer}.py` ``.
- In the sentence under that table, replace `` `store/replay.py` in full, `` with `` `store/replay.py` in full, `store/queries.py` in full, ``.
- In the test-file table, replace `` `tests/store/test_{backup,queries,writer}.py` `` with `` `tests/store/test_{backup,writer}.py` ``.

Check with:
```bash
grep -n "queries" docs/project/engine-test-map/README.md
```
Expected: the new table row, findings 65-70, and `` `store/queries.py` in full ``; no `{backup,queries,writer}` left.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_queries.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_queries.md, its row and findings (4f9f6e54)"
```

---

## Self-review against the spec

- **B1** (`run_summary.py`, every model `extra="forbid"`, `RunStatus` through `canonical_status`, field order): Task 1 Step 5; tests S 1-5 (field order pinned in `test_a_summary_needs_only_its_identity`).
- **B2** (`AllProjects`, `ALL_PROJECTS`, frozen `RunCursor` field order): Task 1 Step 6; tests C 6-7.
- **B3** class and connection contract (joins the caller's block, never writes or leaves a transaction): Task 2 Step 4 docstring and code; `Q` 10, 40.
- **`list_runs`** scope, order, `limit`, both `before`s, every row field, `progress`, `project`: Task 2; `Q` 8, 12-24, 26-33.
- **`latest_run_id`**: Task 2; `Q` 8, 11, 39. **`run_project_id`**: `Q` 9. **`run_known`**: `Q` 10. **`run_cursor`**: `Q` 16, 19-21, 25.
- **`load_run`**, **`run_status`**, **`run_config`**: Task 3; `Q` 34-38, 40.
- **Error-path table**: `None` scope (`Q` 8, 14), `TypeError` (`Q` 11, 26), unknown ids (`Q` 9, 25, 35, 37, 38, 10), status outside the seven (`Q` 30, 36), config not JSON (`Q` 29), `story_id` a number (`Q` 29), unknown config key (`Q` 36, 38), dangling project (`Q` 13, 15).
- **Tests 1-40**: every numbered row has a function with the spec's name; none dropped, rows added only as Review Focus lines.
- **Test map and README**: Task 4, with the spec's counts and findings 65-70.
- **Out of scope** respected: no port, no `contract/` export, no `bootstrap/`, `runs` not edited, `tests/scenario/` untouched.
- Placeholder scan: none. Type consistency: `RunQueries`, `RunCursor`, `AllProjects`, `ALL_PROJECTS`, `RunStatus` and the builder names are the same in every task.
- Task boundaries follow the spec's hand-off: Task 1 is its task 1, Task 2 its task 2 (with `Q` 40's first five queries), Task 3 its task 3 (completing `Q` 40), Task 4 its task 4.
- Dry run: the plan's code, assembled exactly as the steps say in a scratch worktree at `b3a9f36`, gave `uv run pytest -q` 5202 passed, `uv run ruff check` clean and `uv run xarch check --strict` `OK: no violations`, with 5, 2 and 33 test functions in the three test files.
<!-- task-pipeline: validated -->
