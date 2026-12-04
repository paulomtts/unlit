# 03.5.5.1 runs: the story recorder

Card `53aec9f1`, story S5 ("The lanes") of milestone 5, the first card of that story. Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. The sibling spec
`docs/superpowers/specs/03-5-4-2-runs-the-8742a042.md` built `PlanRecordService.record_plan`, whose answer is exactly
what this card's recorder is built from. Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 907-1050 (`StoryRecorder`), read only, never
imported. `orch:N` is a line of that file.

## 1. Goal

Bring over `StoryRecorder`: the one object a story's lane uses to write its story and subtask rows through `RunRecords`
(started, done, stopped, escalated) and to build every `LaneOutcome` that lane returns, holding the outcome's running
state (the subtasks completed so far, the warnings, the merged base once built). Prove it with new tests, since no `am`
test names it, and record that in `docs/project/engine-test-map/test_orchestrate.md`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `StoryRecorder` (`orch:907`) | every row one story's lane writes, and every outcome it builds | `runs/application/services/story_recorder.py`: `StoryRecorder` |
| `StoryRecorder.without_rows` (`orch:965`) | the recorder of a story with no rows: writes nothing | the same class, classmethod `without_rows` |
| `_record_story`, `_record_subtask`, `_outcome` (`orch:1029-1050`) | private helpers | private methods of the same class (not tested by name) |

## 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 54-58): `uv run xarch where` answers `application/services/` in module `runs`
  for `unlit/modules/runs/application/services/story_recorder.py` (libraries: none; never `Path.resolve`,
  `os.environ`, ...) and integration tier for `tests/modules/runs/application/services/test_story_recorder.py`
  (imports only `tests/modules/runs/` and `tests/fakes/`). It is a service because it calls a port (`RunRecords`)
  in sequence (M5 §3 l. 81-84); it holds no pure rule worth a `logic/` file.
- **The store is reached through `RunRecords`** (M5 §3 l. 64-66): `am`'s `Store` argument becomes
  `records: RunRecords` (`unlit/modules/runs/application/ports/run_records.py`), of which only `record_story` and
  `record_subtask` are used. No port and no port method is added, so the dead-code guard on ports is not at risk
  (M5 §3 l. 79-80).
- **Other modules only through their `contract/`** (M5 §3 l. 61-63; P3 §6): the recorder imports only `runs`' own
  `application/ports/`, `domain/` (`models.StoryRun`, `models.SubtaskRun`, `lane.LaneOutcome`, `lane.LaneKind`,
  `stack.RootPlan`) and the standard library.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; M5 §10 Call 8, l. 218-219), except an obvious defect,
  fixed and recorded in `docs/project/engine-deviations.md` (`CLAUDE.md`). This card fixes none (§6).
- **The engine speaks as `unlit`** (P3 §5 l. 112): the class writes no text a person, agent or repository sees, so
  nothing is renamed.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): integration tier, `FakeRunRecords` from `tests/fakes/`,
  assertions on the returned values and the fake's `journal`; no private name; nothing skipped or xfailed; no wall
  clock (the recorder reads none).
- **The test map** (M5 §6 l. 129-132): every Findings entry this card adds ends with a closing that
  `tests/architecture/test_findings_name_their_closing.py` accepts (`Closed by card \`<8 hex>\`` or `None, by design`);
  every `added` row names a test that exists (`test_map_rows_name_real_tests.py`).
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no history, no card ids); never
  loosen a guard, gate or test; nothing under `tests/scenario/` changes; the `am` pin is read, never edited.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

## 3. Placement

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/application/services/story_recorder.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_story_recorder.py` (integration) |
| `docs/project/engine-test-map/test_orchestrate.md` | docs | the three meta-tests |

The executor runs `uv run xarch where` once more for both new files before creating them and follows its answer if it
differs from this table. `StoryRecorder` has no non-test caller until the lanes (cards `06229e10`, `008d8ced`); the
existing services `BoardPreflightService` and `CardPreflightService` are the precedent that `xarch check --strict` accepts
a service used only by its tests. If a strict guard refuses it anyway, the executor stops and says so (the card's
rules); it does not work around it.

## 4. Observable behaviour

### 4.1 Construction

`StoryRecorder(records: RunRecords, story_id: str, level: int | None, story_row: StoryRun | None, subtask_rows:
Mapping[str, SubtaskRun])`. `story_row` and `subtask_rows` are the planned rows (`PlanRecordService.record_plan`'s
answer for the story: `rows[story_id]`). Construction writes nothing. The given rows are never mutated: every write is a
copy (`model_copy(update={"status": ...})`) that differs from its source in `status` only.

`StoryRecorder.without_rows(records: RunRecords, story_id: str) -> StoryRecorder` is
`StoryRecorder(records, story_id, None, None, {})`: a recorder that writes nothing and whose outcomes all have
`level=None`.

Docstrings carry `orch:908-931` and the method docstrings as contract (what is written, in what order, what each
outcome holds, which calls raise `KeyError`), with no `am` comparison, no section reference (`cleanup §S5`) and no
history.

### 4.2 The writes

Write order is the order listed; `S` is `story_id`.

| Call | Writes (through `records`) | Answers |
|---|---|---|
| `started(*, subtask_id, first)` | `record_subtask(S, planned[subtask_id] with status "started")`; then, when `first`, `record_story(story_row with status "started")` | the started row (the very object written) |
| `subtask_done(subtask_id, tip)` | `record_subtask(S, started[subtask_id] with status "done")`; `subtask_id` appended to `completed` | `None` |
| `stopped(subtask_id, before_phase, *, subtask_row=None)` | when `subtask_row == "started"`: `record_subtask(S, started[subtask_id] with status "stopped")`; then `record_story(story_row with status "stopped")` | `LaneOutcome(kind="stopped", subtask=subtask_id, before_phase=before_phase, ...)` |
| `escalated(subtask_id, phase, detail, *, subtask_row=None)` | when `subtask_row == "started"`: `record_subtask(S, started[subtask_id] with status "escalated")`; when `"planned"`: `record_subtask(S, planned[subtask_id] with status "escalated")`; then `record_story(story_row with status "escalated")` | `LaneOutcome(kind="escalated", subtask=subtask_id, failed_phase=phase, detail=detail, ...)` |
| `done()` | `record_story(story_row with status "done")` | `LaneOutcome(kind="done", subtask=None, ...)` |
| `base_built(base: RootPlan)` | nothing | `None`; every outcome built afterwards carries `base` |
| `add_warnings(warnings: Sequence[str])` | nothing | `None`; the warnings are appended, in order, to those kept |

- `tip` is accepted and not written: no row field holds it.
- `subtask_row` is typed `Literal["started"] | None` on `stopped` and `Literal["started", "planned"] | None` on
  `escalated`.
- With `story_row=None` (a row-less recorder) every `record_story` above is skipped; nothing else changes.
- Every outcome has `story=story_id`, `level=level`, `primary=False`, and snapshots, as tuples at the moment it is built,
  `completed` (in the order `subtask_done` was called), `warnings` (in arrival order) and `base` (`None` until
  `base_built`). A later `subtask_done`, `add_warnings` or `base_built` does not change an outcome already returned.
  Fields not named for a kind stay at `LaneOutcome`'s defaults (`None`).
- `_outcome` takes typed keyword arguments (`failed_phase`, `detail`, `before_phase`, each `str | None`), not
  `**fields: Any`.
- The recorder never triggers a stop and raises no `LaneStopped`/`LaneEscalated`: the lane does.

### 4.3 Error paths

Each raises `KeyError` and **writes nothing** (the journal is unchanged by the failing call, and the recorder's
`completed` is unchanged):

- `started` with a `subtask_id` not in `subtask_rows` (so always on a row-less recorder);
- `subtask_done` with a `subtask_id` never passed to `started` (including a planned one);
- `stopped(..., subtask_row="started")` and `escalated(..., subtask_row="started")` for a subtask never started; the
  story row is not written either, since the subtask row comes first;
- `escalated(..., subtask_row="planned")` for a `subtask_id` not in `subtask_rows`;
- either of the two with a `subtask_row` and `subtask_id=None` (the lookup of `None` fails). `am` asserts
  `subtask_id is not None` here (`orch:1003`, `orch:1018`); both lanes always pass an id with a `subtask_row`, so no
  caller and no recording can tell the two apart; the recorder does not use `assert` (Finding 28).

## 5. Tests

All in `tests/modules/runs/application/services/test_story_recorder.py`, integration tier (a service driven over its
fake port, the shape of `test_plan_record_service.py`: build the planned rows with `StoryRun`/`SubtaskRun` directly or
with `tests/modules/runs/builders.py`, construct `StoryRecorder(FakeRunRecords(), ...)`, assert the journal and the
returned values as tuples). Map abbreviation `SR`. Each test exists because no `am` test names the recorder; the lane
tests that exercise it in `am` are other cards' rows.

| # | Test | Proves |
|---|---|---|
| 1 | `test_the_first_started_subtask_records_the_subtask_then_the_story_started` | §4.2 `started(first=True)`: the two writes in order; the answer is the written row, equal to the planned row but `status="started"`; the planned rows are unchanged |
| 2 | `test_a_later_started_subtask_records_only_the_subtask` | `started(first=False)` writes no story row; `started(first=True)` called twice for the same subtask writes the story `started` twice (no deduplication) |
| 3 | `test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order` | two `subtask_done` calls: each writes `done`; the `done()` outcome's `completed` is both ids in call order; `tip` written nowhere |
| 4 | `test_done_records_the_story_done_and_answers_its_outcome` | `done()` journal entry and the whole `LaneOutcome` (`kind`, `story`, `level`, `subtask=None`, `completed`, `warnings`, `base=None`, `primary=False`) |
| 5 | `test_a_stop_before_any_subtask_records_only_the_story` | `stopped(sub, phase)` with no `subtask_row`: one story write; outcome `kind="stopped"`, `subtask`, `before_phase`, no `failed_phase`/`detail` |
| 6 | `test_a_stop_of_a_started_subtask_records_it_stopped_then_the_story` | `subtask_row="started"`: subtask `stopped` then story `stopped` |
| 7 | `test_an_escalation_records_the_named_subtask_row_then_the_story` | parametrized table, rows `the started row`, `the planned row of a subtask never started`, `the planned row of a started subtask` (the written row is the planned row, not the started one: it keeps the planned row's `branch`, `base_branch` and `worktree_path`), `no subtask row`: the journal and the outcome (`kind="escalated"`, `subtask`, `failed_phase`, `detail`, no `before_phase`) |
| 8 | `test_an_outcome_keeps_what_was_true_when_it_was_built` | an outcome built, then `subtask_done`, `add_warnings`, `base_built`: the earlier outcome unchanged; a later outcome carries the new `completed`, `warnings` and `base` |
| 9 | `test_warnings_are_kept_in_arrival_order_across_calls` | `add_warnings(["a", "b"])`, `add_warnings(["c"])`: `("a", "b", "c")` |
| 10 | `test_a_recorder_without_rows_writes_nothing_and_its_outcomes_have_no_level` | `without_rows`: `stopped(None, None)`, `escalated(None, "base", "x")`, `done()` write nothing; every outcome `level=None`, `story` set |
| 11 | `test_a_recorder_without_rows_refuses_every_subtask_write` | parametrized table, rows `started`, `subtask_done`, `stopped of a started subtask`, `escalated of a started subtask`, `escalated of a planned subtask`: `KeyError`, journal empty |
| 12 | `test_a_subtask_it_cannot_find_raises_and_writes_nothing` | parametrized table on a recorder with rows, rows `started of an unplanned subtask`, `subtask_done of a subtask never started`, `stopped of a subtask never started`, `escalated started of a subtask never started`, `escalated planned of an unplanned subtask`, `a subtask row with no subtask id`: `KeyError`, journal unchanged from before the call, `completed` of a later `done()` unchanged |

## 6. Deviations

None. The missing `assert` (§4.3) changes only which exception a call no lane makes would raise; it is written as
Finding 28, `None, by design`, not as a deviation.

## 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

No row of `## Tests` says `card 03.5.5.1` (no `am` test names `StoryRecorder`), so no row is replaced. Add:

- in `## Where each name went`, after the `record_plan` row: `| \`StoryRecorder\` (907), \`without_rows\` (965) | every
  row one story's lane writes and every outcome it builds; a row-less one for a story with no subtasks |
  \`runs/application/services/story_recorder.py\`: \`StoryRecorder\` |`;
- the abbreviation `SR` for `tests/modules/runs/application/services/test_story_recorder.py` in the abbreviations
  paragraph;
- in `## Added`, one row per test of §5, each `| \`SR::<test>\` | <what it adds> |`;
- under `## Findings`, numbered after the last entry (27):
  - `28. No \`am\` test names \`StoryRecorder\`; its writes, outcomes and \`KeyError\` refusals are proved by the \`SR\`
    tests, and that each lane makes the right calls in the right order (the rows a lane's run leaves behind) by the
    lane rows of \`test_orchestrate.md\`. A \`subtask_row\` given with no subtask id raises \`KeyError\` instead of
    failing an \`assert\`; no lane makes that call. None, by design.`
  - `29. That the merged-base lane and the base-only lane write their rows and build their outcomes through the recorder
    (\`base_only_lane\` on \`StoryRecorder.without_rows\`) is the lanes' to prove. Closed by card \`06229e10\`.`
  - `30. That \`lane\` writes a story's rows through the recorder (started on the first subtask, done, stopped, escalated
    with the started or the planned row) is the lane's to prove. Closed by card \`008d8ced\`.`

## 8. Out of scope

- `builds_a_base_alone`, `build_merged_base`, `base_only_lane`: card `06229e10` (03.5.5.2).
- `lane`, `Driver`, the comments a lane posts, triggering the stop before an escalation: card `008d8ced` (03.5.5.3).
- `build_dag_tree`, `run_until_killed`, `supervise`, the `grafo` adapter: card `2fe248df` (03.5.5.4).
- A `RunRecords` adapter over `runstore`: card `67fd98f3` (Finding 7).
- Any controller use case or composition-root wiring: story S8.

## 9. Review focus (for the planner)

1. A recorder built from `record_plan`'s rows: the written rows must equal the planned rows but for `status`, never
   share identity with them, and leave them unchanged (test 1 asserts the planned row is still `pending`).
2. An outcome returned early must not change when the lane continues (test 8; tuples, not the live lists).
3. A failing lookup must write nothing, especially the story row after a missing subtask row (tests 11, 12).
4. `escalated(subtask_row="planned")` must copy the planned row even when the subtask was started: test 7's row `the
   planned row of a started subtask` proves it.
5. `first=True` twice (a lane that restarts its first subtask) writes the story `started` twice; the recorder does not
   deduplicate: proved by a second call in test 2 (`started(first=True)` twice leaves two story `started` writes).
