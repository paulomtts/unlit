# 03.5.5.1 runs: the story recorder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over `StoryRecorderService`, the object one story's lane writes its story and subtask rows through (`RunRecords`) and builds every `LaneOutcome` with, proved by new integration tests and recorded in the `test_orchestrate.md` test map.

**Architecture:** One new service class, `unlit/modules/runs/application/services/story_recorder_service.py`, holding a `RunRecords` port, the story's planned rows (`PlanRecordService.record_plan`'s answer for that story) and the lane's running state (started rows, completed ids, warnings, merged base). Every write is a `model_copy(update={"status": ...})` of a planned or started row; every outcome snapshots the running state as tuples. Tests drive it over `FakeRunRecords` and assert its `journal` and the returned values.

**Tech Stack:** Python 3.13, pydantic models (`StoryRun`, `SubtaskRun`), frozen dataclass `LaneOutcome`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-5-5-1-runs-the-story-53aec9f1.md` (copied verbatim below, before the tasks).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); the `no-comments` guard enforces it.
- Docstrings state the contract only: no `am`, no `orch:` line, no `cleanup §S5`, no card id, no history.
- The recorder imports only `runs`' own `application/ports/run_records.py`, `domain/models.py` (`StoryRun`, `SubtaskRun`), `domain/lane.py` (`LaneKind`, `LaneOutcome`), `domain/stack.py` (`RootPlan`) and the standard library. No outside package.
- No port and no port method is added; only `RunRecords.record_story` and `RunRecords.record_subtask` are called.
- Tests: integration tier, `FakeRunRecords` from `tests/fakes/`, assertions on returned values and `journal`; no private name; nothing skipped or xfailed; no wall clock.
- `tests/scenario/` is never touched; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. If `xarch check --strict` refuses `story_recorder_service.py` (for example as used only by its tests, or `without_rows` as a method that only forwards), stop and report it; do not work around it.
- Test map: every new Findings entry ends with `Closed by card \`<8 hex>\`.` or `None, by design.`; every `## Added` row names a test that exists.
- Ruff: line length 140; `parametrize` names as one comma-separated string, values a list of `pytest.param(...)`.

## Review Focus

1. A recorder built from `record_plan`'s rows: the written rows equal the planned rows but for `status`, are never the same objects, and the planned rows stay `pending` (Task 1, test 1).
2. An outcome returned early must not change when the lane keeps going: outcomes hold tuples, not the live lists (Task 2, test 8).
3. A failing lookup writes nothing, in particular no story row after a missing subtask row, and leaves `completed` unchanged (Task 2, tests 11 and 12).
4. `escalated(subtask_row="planned")` copies the planned row even when the subtask was started, and works for a subtask never started, where `subtask_row="started"` raises (Task 2, test 7 rows and test 12 row `escalated started of a subtask never started`).
5. `started(first=True)` twice writes the story `started` twice: no deduplication (Task 1, test 2).

---

## The spec (verbatim)

## 03.5.5.1 runs: the story recorder

Card `53aec9f1`, story S5 ("The lanes") of milestone 5, the first card of that story. Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. The sibling spec
`docs/superpowers/specs/03-5-4-2-runs-the-8742a042.md` built `PlanRecordService.record_plan`, whose answer is exactly
what this card's recorder is built from. Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 907-1050 (`StoryRecorder`), read only, never
imported. `orch:N` is a line of that file.

### 1. Goal

Bring over `StoryRecorder`: the one object a story's lane uses to write its story and subtask rows through `RunRecords`
(started, done, stopped, escalated) and to build every `LaneOutcome` that lane returns, holding the outcome's running
state (the subtasks completed so far, the warnings, the merged base once built). Prove it with new tests, since no `am`
test names it, and record that in `docs/project/engine-test-map/test_orchestrate.md`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `StoryRecorder` (`orch:907`) | every row one story's lane writes, and every outcome it builds | `runs/application/services/story_recorder.py`: `StoryRecorder` |
| `StoryRecorder.without_rows` (`orch:965`) | the recorder of a story with no rows: writes nothing | the same class, classmethod `without_rows` |
| `_record_story`, `_record_subtask`, `_outcome` (`orch:1029-1050`) | private helpers | private methods of the same class (not tested by name) |

### 2. Inherited constraints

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

### 3. Placement

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/application/services/story_recorder.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_story_recorder.py` (integration) |
| `docs/project/engine-test-map/test_orchestrate.md` | docs | the three meta-tests |

The executor runs `uv run xarch where` once more for both new files before creating them and follows its answer if it
differs from this table. `StoryRecorder` has no non-test caller until the lanes (cards `06229e10`, `008d8ced`); the
existing services `BoardPreflightService` and `CardPreflightService` are the precedent that `xarch check --strict` accepts
a service used only by its tests. If a strict guard refuses it anyway, the executor stops and says so (the card's
rules); it does not work around it.

### 4. Observable behaviour

#### 4.1 Construction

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

#### 4.2 The writes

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

#### 4.3 Error paths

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

### 5. Tests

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

### 6. Deviations

None. The missing `assert` (§4.3) changes only which exception a call no lane makes would raise; it is written as
Finding 28, `None, by design`, not as a deviation.

### 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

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

### 8. Out of scope

- `builds_a_base_alone`, `build_merged_base`, `base_only_lane`: card `06229e10` (03.5.5.2).
- `lane`, `Driver`, the comments a lane posts, triggering the stop before an escalation: card `008d8ced` (03.5.5.3).
- `build_dag_tree`, `run_until_killed`, `supervise`, the `grafo` adapter: card `2fe248df` (03.5.5.4).
- A `RunRecords` adapter over `runstore`: card `67fd98f3` (Finding 7).
- Any controller use case or composition-root wiring: story S8.

### 9. Review focus (for the planner)

1. A recorder built from `record_plan`'s rows: the written rows must equal the planned rows but for `status`, never
   share identity with them, and leave them unchanged (test 1 asserts the planned row is still `pending`).
2. An outcome returned early must not change when the lane continues (test 8; tuples, not the live lists).
3. A failing lookup must write nothing, especially the story row after a missing subtask row (tests 11, 12).
4. `escalated(subtask_row="planned")` must copy the planned row even when the subtask was started: test 7's row `the
   planned row of a started subtask` proves it.
5. `first=True` twice (a lane that restarts its first subtask) writes the story `started` twice; the recorder does not
   deduplicate: proved by a second call in test 2 (`started(first=True)` twice leaves two story `started` writes).

---

## Names: `StoryRecorderService`, not `StoryRecorder`

The spec names the class `StoryRecorder` in `story_recorder.py`. The profile refuses that: every class of
`services/` of `modules/runs` must match `*Service` (`parts.services.holds.classes.names`; checked while planning:
`StoryRecorder does not match *Service`). Following the profile, not loosening it, the class is
`StoryRecorderService` in `unlit/modules/runs/application/services/story_recorder_service.py`, tested in
`tests/modules/runs/application/services/test_story_recorder_service.py`, like every sibling
(`PlanRecordService` in `plan_record_service.py`). The `am` name `StoryRecorder` stays in the test map's `am` column
and in Finding 28. Every other spec requirement is unchanged. Likewise `add_warnings` builds a new list
(`[*self._warnings, *warnings]`) instead of calling `self._warnings.extend(warnings)`: the plain forward is a `weak`
finding that fails `xarch check --strict` (checked while planning). The behaviour is the same. Both lane cards
(`06229e10`, `008d8ced`) build on `StoryRecorderService`.

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/runs/application/services/story_recorder_service.py` (new) | `StoryRecorderService`: the writes of one story's lane and every outcome it builds | 1, 2 |
| `tests/modules/runs/application/services/test_story_recorder_service.py` (new) | integration tests 1-12 of spec §5 | 1, 2 |
| `docs/project/engine-test-map/test_orchestrate.md` (modify) | the `SR` abbreviation, the name row, 12 `## Added` rows, Findings 28-30 | 3 |

Before creating the two new files, run once:

```bash
uv run xarch where unlit/modules/runs/application/services/story_recorder_service.py
uv run xarch where tests/modules/runs/application/services/test_story_recorder_service.py
```

Expected: `application/services/ in module 'runs'`, libraries `none`, tested by
`tests/modules/runs/application/services/test_story_recorder_service.py` (integration tier); the test may import
`tests/modules/runs/` and `tests/fakes/`. If the answer differs, follow `xarch where` and say so in the task's commit.

Facts the engineer needs (all read from the repository):

- `RunRecords` (`unlit/modules/runs/application/ports/run_records.py`): `record_story(story: StoryRun) -> None`,
  `record_subtask(story_id: str, subtask: SubtaskRun) -> None`.
- `FakeRunRecords` (`tests/fakes/fake_run_records.py`): `FakeRunRecords()`; each write appends
  `("record_story", story)` or `("record_subtask", story_id, subtask)` to `records.journal` (a list).
- `StoryRun(card_id, title, level, status="pending", tip_branch=None, subtasks=[])` and
  `SubtaskRun(card_id, branch, base_branch, status="pending", worktree_path=None, phases=[])` in
  `unlit/modules/runs/domain/models.py` (pydantic, `extra="forbid"`, mutable, compared by value).
- `LaneOutcome` (`unlit/modules/runs/domain/lane.py`), frozen dataclass:
  `kind, story, level, subtask=None, failed_phase=None, detail=None, before_phase=None, completed=(), warnings=(),
  primary=False, base=None`; `LaneKind = Literal["done", "escalated", "stopped", "pending"]`.
- `RootPlan(kind: Literal["base", "tip", "merged"], branch: str, blockers: tuple[str, ...])` in
  `unlit/modules/runs/domain/stack.py`, frozen dataclass.

---

### Task 1: `StoryRecorderService` started, subtask done, done, warnings

**Files:**
- Create: `unlit/modules/runs/application/services/story_recorder_service.py`
- Test: `tests/modules/runs/application/services/test_story_recorder_service.py` (create)

**Interfaces:**
- Consumes: `RunRecords.record_story`, `RunRecords.record_subtask`; `StoryRun`, `SubtaskRun`, `LaneKind`,
  `LaneOutcome`, `RootPlan`.
- Produces (Task 2 relies on these exact names):
  - `StoryRecorderService(records: RunRecords, story_id: str, level: int | None, story_row: StoryRun | None,
    subtask_rows: Mapping[str, SubtaskRun])`
  - `StoryRecorderService.started(self, *, subtask_id: str, first: bool) -> SubtaskRun`
  - `StoryRecorderService.subtask_done(self, subtask_id: str, tip: str) -> None`
  - `StoryRecorderService.done(self) -> LaneOutcome`
  - `StoryRecorderService.base_built(self, base: RootPlan) -> None`
  - `StoryRecorderService.add_warnings(self, warnings: Sequence[str]) -> None`
  - private: `_record_story(self, status: str) -> None`, `_outcome(self, kind: LaneKind, subtask: str | None, *,
    failed_phase: str | None = None, detail: str | None = None, before_phase: str | None = None) -> LaneOutcome`;
    attributes `_records`, `_story_id`, `_level`, `_story_row`, `_subtask_rows`, `_started: dict[str, SubtaskRun]`,
    `_completed: list[str]`, `_warnings: list[str]`, `_base: RootPlan | None`.
  - test helpers in the test file: `STORY`, `LEVEL`, `FIRST`, `SECOND`, `UNPLANNED`, `a_planned_story()`,
    `a_planned_subtask(card_id, base_branch)`, `a_recorder()`, `with_status(row, status)`.

- [ ] **Step 1: Write the failing tests (spec §5 tests 1, 2, 3, 4, 9)**

Create `tests/modules/runs/application/services/test_story_recorder_service.py`:

```python
from pathlib import Path

from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = "s1"
LEVEL = 2
FIRST, SECOND, UNPLANNED = "t1", "t2", "t9"


def a_planned_story() -> StoryRun:
    return StoryRun(card_id=STORY, title="story s1", level=LEVEL, status="pending", tip_branch="m3/t2")


def a_planned_subtask(card_id: str, base_branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=card_id, branch=f"m3/{card_id}", base_branch=base_branch, status="pending",
        worktree_path=Path(f"/repo/.worktrees/m3-{card_id}"),
    )


def a_recorder() -> tuple[StoryRecorderService, FakeRunRecords, StoryRun, dict[str, SubtaskRun]]:
    records = FakeRunRecords()
    story = a_planned_story()
    subtasks = {FIRST: a_planned_subtask(FIRST, "main"), SECOND: a_planned_subtask(SECOND, "m3/t1")}
    return StoryRecorderService(records, STORY, LEVEL, story, subtasks), records, story, subtasks


def with_status(row, status: str):
    return row.model_copy(update={"status": status})


def test_the_first_started_subtask_records_the_subtask_then_the_story_started():
    recorder, records, story, subtasks = a_recorder()

    row = recorder.started(subtask_id=FIRST, first=True)

    assert records.journal == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]
    assert (
        row is records.journal[0][2], row == with_status(subtasks[FIRST], "started"), row is subtasks[FIRST],
        records.journal[1][1] is story, subtasks[FIRST].status, story.status,
    ) == (True, True, False, False, "pending", "pending")


def test_a_later_started_subtask_records_only_the_subtask():
    recorder, records, story, subtasks = a_recorder()

    recorder.started(subtask_id=SECOND, first=False)

    assert records.journal == [("record_subtask", STORY, with_status(subtasks[SECOND], "started"))]

    recorder.started(subtask_id=FIRST, first=True)
    recorder.started(subtask_id=FIRST, first=True)

    assert records.journal[1:] == [
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
        ("record_subtask", STORY, with_status(subtasks[FIRST], "started")),
        ("record_story", with_status(story, "started")),
    ]


def test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order():
    recorder, records, story, subtasks = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    recorder.started(subtask_id=SECOND, first=False)
    del records.journal[:]

    recorder.subtask_done(SECOND, "tip-of-second")
    recorder.subtask_done(FIRST, "tip-of-first")
    outcome = recorder.done()

    assert records.journal == [
        ("record_subtask", STORY, with_status(subtasks[SECOND], "done")),
        ("record_subtask", STORY, with_status(subtasks[FIRST], "done")),
        ("record_story", with_status(story, "done")),
    ]
    assert (outcome.completed, "tip-of" in repr(records.journal)) == ((SECOND, FIRST), False)


def test_done_records_the_story_done_and_answers_its_outcome():
    recorder, records, story, _ = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["slow gate"])
    del records.journal[:]

    outcome = recorder.done()

    assert (records.journal, outcome) == (
        [("record_story", with_status(story, "done"))],
        LaneOutcome(
            kind="done", story=STORY, level=LEVEL, subtask=None, completed=(FIRST,), warnings=("slow gate",),
            base=None, primary=False,
        ),
    )


def test_warnings_are_kept_in_arrival_order_across_calls():
    recorder, records, _, _ = a_recorder()

    recorder.add_warnings(["a", "b"])
    recorder.add_warnings(["c"])

    assert (recorder.done().warnings, len(records.journal)) == (("a", "b", "c"), 1)
```

Note for the engineer: `LaneOutcome` equality compares field by field, so `completed=(FIRST,)` against a list
`[FIRST]` would be unequal; test 4 therefore also proves the outcome holds tuples.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_story_recorder_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.story_recorder_service'`.

- [ ] **Step 3: Write the minimal implementation**

Create `unlit/modules/runs/application/services/story_recorder_service.py`:

```python
from collections.abc import Mapping, Sequence

from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.lane import LaneKind, LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan


class StoryRecorderService:
    """Every row one story's lane writes through `RunRecords`, and every `LaneOutcome` that lane returns.

    It is built from the story's planned rows: `story_row` and `subtask_rows`, keyed by subtask id. Construction writes
    nothing, and the given rows are never changed: every write is a copy of a planned or started row that differs from
    it in `status` only. With `story_row=None` no story row is ever written.

    It holds the lane's running state: the subtasks completed so far, in the order `subtask_done` was called, the
    warnings in arrival order, and the merged base once `base_built` gives it. Every outcome has `story=story_id`,
    `level=level` and `primary=False`, and holds that state as tuples taken when the outcome is built; a later call
    never changes an outcome already returned. The recorder never triggers a stop and raises no lane exception.

    A subtask it cannot find raises `KeyError` and writes nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        story_id: str,
        level: int | None,
        story_row: StoryRun | None,
        subtask_rows: Mapping[str, SubtaskRun],
    ) -> None:
        self._records = records
        self._story_id = story_id
        self._level = level
        self._story_row = story_row
        self._subtask_rows = subtask_rows
        self._started: dict[str, SubtaskRun] = {}
        self._completed: list[str] = []
        self._warnings: list[str] = []
        self._base: RootPlan | None = None

    def started(self, *, subtask_id: str, first: bool) -> SubtaskRun:
        """Record the planned row of `subtask_id` as `started`, then, when `first`, the story row as `started`.

        Answers the started row, the very object written; every later `"started"` write of this subtask copies it. A
        `subtask_id` not among the planned rows raises `KeyError` and writes nothing.
        """
        row = self._subtask_rows[subtask_id].model_copy(update={"status": "started"})
        self._started[subtask_id] = row
        self._records.record_subtask(self._story_id, row)
        if first:
            self._record_story("started")
        return row

    def subtask_done(self, subtask_id: str, tip: str) -> None:
        """Record the started row of `subtask_id` as `done` and count the subtask as completed.

        `tip` is not written. A subtask never started raises `KeyError`, writes nothing and counts nothing.
        """
        row = self._started[subtask_id]
        self._records.record_subtask(self._story_id, row.model_copy(update={"status": "done"}))
        self._completed.append(subtask_id)

    def base_built(self, base: RootPlan) -> None:
        """Every outcome built from now on carries `base`. Writes nothing."""
        self._base = base

    def add_warnings(self, warnings: Sequence[str]) -> None:
        """Keep `warnings`, in order, after those already kept. Writes nothing."""
        self._warnings = [*self._warnings, *warnings]

    def done(self) -> LaneOutcome:
        """Record the story row as `done` and answer the `done` outcome, with no subtask."""
        self._record_story("done")
        return self._outcome("done", None)

    def _record_story(self, status: str) -> None:
        if self._story_row is None:
            return
        self._records.record_story(self._story_row.model_copy(update={"status": status}))

    def _outcome(
        self,
        kind: LaneKind,
        subtask: str | None,
        *,
        failed_phase: str | None = None,
        detail: str | None = None,
        before_phase: str | None = None,
    ) -> LaneOutcome:
        return LaneOutcome(
            kind=kind,
            story=self._story_id,
            level=self._level,
            subtask=subtask,
            failed_phase=failed_phase,
            detail=detail,
            before_phase=before_phase,
            completed=tuple(self._completed),
            warnings=tuple(self._warnings),
            base=self._base,
        )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_story_recorder_service.py -q`
Expected: `5 passed`.

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `story_recorder_service.py` (for example `base_built` or
`add_warnings` as weak, or the class as having no non-test caller), stop and report the exact finding; do not
change the profile or work around it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/story_recorder_service.py tests/modules/runs/application/services/test_story_recorder_service.py
git commit -m "feat(runs): StoryRecorderService, the started, done and warning writes of one story's lane"
```

---

### Task 2: `StoryRecorderService` stopped, escalated, `without_rows`, the snapshots and the refusals

**Files:**
- Modify: `unlit/modules/runs/application/services/story_recorder_service.py` (whole file shown below)
- Test: `tests/modules/runs/application/services/test_story_recorder_service.py` (new import block, tests appended)

**Interfaces:**
- Consumes: everything Task 1 produced (names listed in Task 1's Interfaces).
- Produces (the lanes of cards `06229e10` and `008d8ced` rely on these):
  - `StoryRecorderService.without_rows(cls, records: RunRecords, story_id: str) -> Self` (classmethod)
  - `StoryRecorderService.stopped(self, subtask_id: str | None, before_phase: str | None, *,
    subtask_row: Literal["started"] | None = None) -> LaneOutcome`
  - `StoryRecorderService.escalated(self, subtask_id: str | None, phase: str | None, detail: str | None, *,
    subtask_row: Literal["started", "planned"] | None = None) -> LaneOutcome`
  - private: `_record_subtask(self, row: SubtaskRun, status: str) -> None`

- [ ] **Step 1: Write the failing tests (spec §5 tests 5, 6, 7, 8, 10, 11, 12)**

In `tests/modules/runs/application/services/test_story_recorder_service.py`, replace the import block at the top with:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
```

Then append at the end of the file:

```python
def test_a_stop_before_any_subtask_records_only_the_story():
    recorder, records, story, _ = a_recorder()

    outcome = recorder.stopped(FIRST, "plan")

    assert (records.journal, outcome) == (
        [("record_story", with_status(story, "stopped"))],
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="plan"),
    )


def test_a_stop_of_a_started_subtask_records_it_stopped_then_the_story():
    recorder, records, story, subtasks = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    del records.journal[:]

    outcome = recorder.stopped(FIRST, "review", subtask_row="started")

    assert (records.journal, outcome) == (
        [
            ("record_subtask", STORY, with_status(subtasks[FIRST], "stopped")),
            ("record_story", with_status(story, "stopped")),
        ],
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="review"),
    )


@pytest.mark.parametrize("started, subtask_row, written", [
    pytest.param([FIRST], "started", [FIRST], id="the started row"),
    pytest.param([], "planned", [FIRST], id="the planned row of a subtask never started"),
    pytest.param([FIRST], "planned", [FIRST], id="the planned row of a started subtask"),
    pytest.param([FIRST], None, [], id="no subtask row"),
])
def test_an_escalation_records_the_named_subtask_row_then_the_story(started, subtask_row, written):
    recorder, records, story, subtasks = a_recorder()
    for each in started:
        recorder.started(subtask_id=each, first=False)
    del records.journal[:]

    outcome = recorder.escalated(FIRST, "review", "gate failed", subtask_row=subtask_row)

    assert (records.journal, outcome) == (
        [("record_subtask", STORY, with_status(subtasks[each], "escalated")) for each in written]
        + [("record_story", with_status(story, "escalated"))],
        LaneOutcome(kind="escalated", story=STORY, level=LEVEL, subtask=FIRST, failed_phase="review", detail="gate failed"),
    )


def test_an_outcome_keeps_what_was_true_when_it_was_built():
    recorder, _, _, _ = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    early = recorder.stopped(FIRST, "review", subtask_row="started")
    base = RootPlan(kind="merged", branch="m3/s1-base", blockers=("a", "b"))

    recorder.subtask_done(FIRST, "m3/t1")
    recorder.add_warnings(["slow gate"])
    recorder.base_built(base)
    late = recorder.done()

    assert (early, (late.completed, late.warnings, late.base)) == (
        LaneOutcome(kind="stopped", story=STORY, level=LEVEL, subtask=FIRST, before_phase="review"),
        ((FIRST,), ("slow gate",), base),
    )


def test_a_recorder_without_rows_writes_nothing_and_its_outcomes_have_no_level():
    records = FakeRunRecords()
    recorder = StoryRecorderService.without_rows(records, STORY)

    outcomes = (recorder.stopped(None, None), recorder.escalated(None, "base", "x"), recorder.done())

    assert (records.journal, outcomes) == ([], (
        LaneOutcome(kind="stopped", story=STORY, level=None),
        LaneOutcome(kind="escalated", story=STORY, level=None, failed_phase="base", detail="x"),
        LaneOutcome(kind="done", story=STORY, level=None),
    ))


@pytest.mark.parametrize("call", [
    pytest.param(lambda recorder: recorder.started(subtask_id=FIRST, first=True), id="started"),
    pytest.param(lambda recorder: recorder.subtask_done(FIRST, "m3/t1"), id="subtask_done"),
    pytest.param(lambda recorder: recorder.stopped(FIRST, "plan", subtask_row="started"), id="stopped of a started subtask"),
    pytest.param(lambda recorder: recorder.escalated(FIRST, "plan", "x", subtask_row="started"),
                 id="escalated of a started subtask"),
    pytest.param(lambda recorder: recorder.escalated(FIRST, "plan", "x", subtask_row="planned"),
                 id="escalated of a planned subtask"),
])
def test_a_recorder_without_rows_refuses_every_subtask_write(call):
    records = FakeRunRecords()
    recorder = StoryRecorderService.without_rows(records, STORY)

    with pytest.raises(KeyError):
        call(recorder)

    assert records.journal == []


@pytest.mark.parametrize("call", [
    pytest.param(lambda recorder: recorder.started(subtask_id=UNPLANNED, first=True), id="started of an unplanned subtask"),
    pytest.param(lambda recorder: recorder.subtask_done(SECOND, "m3/t2"), id="subtask_done of a subtask never started"),
    pytest.param(lambda recorder: recorder.stopped(SECOND, "plan", subtask_row="started"),
                 id="stopped of a subtask never started"),
    pytest.param(lambda recorder: recorder.escalated(SECOND, "plan", "x", subtask_row="started"),
                 id="escalated started of a subtask never started"),
    pytest.param(lambda recorder: recorder.escalated(UNPLANNED, "plan", "x", subtask_row="planned"),
                 id="escalated planned of an unplanned subtask"),
    pytest.param(lambda recorder: recorder.escalated(None, "plan", "x", subtask_row="planned"),
                 id="a subtask row with no subtask id"),
])
def test_a_subtask_it_cannot_find_raises_and_writes_nothing(call):
    recorder, records, _, _ = a_recorder()
    recorder.started(subtask_id=FIRST, first=True)
    recorder.subtask_done(FIRST, "m3/t1")
    before = list(records.journal)

    with pytest.raises(KeyError):
        call(recorder)

    unchanged = records.journal == before
    assert (unchanged, recorder.done().completed) == (True, (FIRST,))
```

Note for the engineer: the started and planned rows of one subtask are equal by value except `status`, so by value
alone the row `the planned row of a started subtask` cannot tell which source was copied; it pins only that a started
subtask still escalates with its `branch`, `base_branch` and `worktree_path` intact. That `"planned"` reads the planned
rows and `"started"` the started ones is pinned by the pair `the planned row of a subtask never started` (writes) and
`escalated started of a subtask never started` (raises). Do not claim more for that row in a test name or a docstring.
After writing the files, run `uv run ruff check --fix` if the import block is reported as unsorted.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_story_recorder_service.py -q`
Expected: the 5 Task 1 tests pass; the new ones FAIL with `AttributeError: 'StoryRecorderService' object has no attribute
'stopped'` / `'escalated'`, or `type object 'StoryRecorderService' has no attribute 'without_rows'`.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/runs/application/services/story_recorder_service.py` with:

```python
from collections.abc import Mapping, Sequence
from typing import Literal, Self

from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.lane import LaneKind, LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan


class StoryRecorderService:
    """Every row one story's lane writes through `RunRecords`, and every `LaneOutcome` that lane returns.

    It is built from the story's planned rows: `story_row` and `subtask_rows`, keyed by subtask id. Construction writes
    nothing, and the given rows are never changed: every write is a copy of a planned or started row that differs from
    it in `status` only. With `story_row=None` no story row is ever written.

    It holds the lane's running state: the subtasks completed so far, in the order `subtask_done` was called, the
    warnings in arrival order, and the merged base once `base_built` gives it. Every outcome has `story=story_id`,
    `level=level` and `primary=False`, and holds that state as tuples taken when the outcome is built; a later call
    never changes an outcome already returned. The recorder never triggers a stop and raises no lane exception.

    `stopped` and `escalated` take a keyword-only `subtask_row` naming the subtask row to write before the story row,
    if any: `"started"` is the row `started` answered, `"planned"` the row given at construction. A subtask it cannot
    find (not among the planned rows for `started` and `"planned"`, never started for `subtask_done` and `"started"`,
    or a `subtask_row` given with no subtask id) raises `KeyError` and writes nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        story_id: str,
        level: int | None,
        story_row: StoryRun | None,
        subtask_rows: Mapping[str, SubtaskRun],
    ) -> None:
        self._records = records
        self._story_id = story_id
        self._level = level
        self._story_row = story_row
        self._subtask_rows = subtask_rows
        self._started: dict[str, SubtaskRun] = {}
        self._completed: list[str] = []
        self._warnings: list[str] = []
        self._base: RootPlan | None = None

    @classmethod
    def without_rows(cls, records: RunRecords, story_id: str) -> Self:
        """The recorder of a story with no rows: it writes nothing, every subtask write raises `KeyError`, and its
        outcomes all have `level=None`."""
        return cls(records, story_id, None, None, {})

    def started(self, *, subtask_id: str, first: bool) -> SubtaskRun:
        """Record the planned row of `subtask_id` as `started`, then, when `first`, the story row as `started`.

        Answers the started row, the very object written; every later `"started"` write of this subtask copies it. A
        `subtask_id` not among the planned rows raises `KeyError` and writes nothing.
        """
        row = self._subtask_rows[subtask_id].model_copy(update={"status": "started"})
        self._started[subtask_id] = row
        self._records.record_subtask(self._story_id, row)
        if first:
            self._record_story("started")
        return row

    def subtask_done(self, subtask_id: str, tip: str) -> None:
        """Record the started row of `subtask_id` as `done` and count the subtask as completed.

        `tip` is not written. A subtask never started raises `KeyError`, writes nothing and counts nothing.
        """
        row = self._started[subtask_id]
        self._records.record_subtask(self._story_id, row.model_copy(update={"status": "done"}))
        self._completed.append(subtask_id)

    def stopped(
        self,
        subtask_id: str | None,
        before_phase: str | None,
        *,
        subtask_row: Literal["started"] | None = None,
    ) -> LaneOutcome:
        """Record the started row of `subtask_id` as `stopped` when `subtask_row` is `"started"`, then the story row as
        `stopped`; answer the `stopped` outcome with `subtask_id` and `before_phase`."""
        if subtask_row == "started":
            self._record_subtask(self._started[subtask_id], "stopped")
        self._record_story("stopped")
        return self._outcome("stopped", subtask_id, before_phase=before_phase)

    def escalated(
        self,
        subtask_id: str | None,
        phase: str | None,
        detail: str | None,
        *,
        subtask_row: Literal["started", "planned"] | None = None,
    ) -> LaneOutcome:
        """Record the row `subtask_row` names of `subtask_id` as `escalated`, when it names one, then the story row as
        `escalated`; answer the `escalated` outcome with `subtask_id`, `failed_phase=phase` and `detail`."""
        if subtask_row is not None:
            source = self._started if subtask_row == "started" else self._subtask_rows
            self._record_subtask(source[subtask_id], "escalated")
        self._record_story("escalated")
        return self._outcome("escalated", subtask_id, failed_phase=phase, detail=detail)

    def base_built(self, base: RootPlan) -> None:
        """Every outcome built from now on carries `base`. Writes nothing."""
        self._base = base

    def add_warnings(self, warnings: Sequence[str]) -> None:
        """Keep `warnings`, in order, after those already kept. Writes nothing."""
        self._warnings = [*self._warnings, *warnings]

    def done(self) -> LaneOutcome:
        """Record the story row as `done` and answer the `done` outcome, with no subtask."""
        self._record_story("done")
        return self._outcome("done", None)

    def _record_story(self, status: str) -> None:
        if self._story_row is None:
            return
        self._records.record_story(self._story_row.model_copy(update={"status": status}))

    def _record_subtask(self, row: SubtaskRun, status: str) -> None:
        self._records.record_subtask(self._story_id, row.model_copy(update={"status": status}))

    def _outcome(
        self,
        kind: LaneKind,
        subtask: str | None,
        *,
        failed_phase: str | None = None,
        detail: str | None = None,
        before_phase: str | None = None,
    ) -> LaneOutcome:
        return LaneOutcome(
            kind=kind,
            story=self._story_id,
            level=self._level,
            subtask=subtask,
            failed_phase=failed_phase,
            detail=detail,
            before_phase=before_phase,
            completed=tuple(self._completed),
            warnings=tuple(self._warnings),
            base=self._base,
        )
```

The lookups (`self._started[subtask_id]`, `source[subtask_id]`) come before any write in `stopped` and
`escalated`, so a missing subtask (or `None`) raises `KeyError` before the subtask row and the story row are written.
No `assert` is used (spec §4.3, Finding 28).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_story_recorder_service.py -q`
Expected: `24 passed` (5 + 1 + 1 + 4 + 1 + 1 + 5 + 6).

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` flags `without_rows` as a method that only forwards, or anything else
in `story_recorder_service.py`, stop and report the exact finding; do not loosen anything or work around it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/story_recorder_service.py tests/modules/runs/application/services/test_story_recorder_service.py
git commit -m "feat(runs): StoryRecorderService stops, escalations and the row-less recorder"
```

---

### Task 3: The test map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (abbreviations paragraph l. 5-40, Findings after
  entry 27 ending l. 133, `## Where each name went` after the `record_plan` row l. 161, end of `## Added`)
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing meta-tests; not edited)

**Interfaces:**
- Consumes: the 12 test names of Tasks 1-2 in `tests/modules/runs/application/services/test_story_recorder_service.py`.
- Produces: alias `SR`, Findings 28, 29, 30.

- [ ] **Step 1: Add the abbreviation**

In `docs/project/engine-test-map/test_orchestrate.md`, replace

```
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py`.
```

with

```
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py`, `SR` is
`tests/modules/runs/application/services/test_story_recorder_service.py`.
```

- [ ] **Step 2: Add Findings 28-30**

Replace

```
    `BF::test_a_branch_two_milestones_need_is_looked_up_once`). None, by design.

## Where each name went
```

with

```
    `BF::test_a_branch_two_milestones_need_is_looked_up_once`). None, by design.
28. No `am` test names `StoryRecorder`; its writes, outcomes and `KeyError` refusals are proved by the `SR` tests, and
    that each lane makes the right calls in the right order (the rows a lane's run leaves behind) by the lane rows of
    `test_orchestrate.md`. A `subtask_row` given with no subtask id raises `KeyError` instead of failing an `assert`;
    no lane makes that call. None, by design.
29. That the merged-base lane and the base-only lane write their rows and build their outcomes through the recorder
    (`base_only_lane` on `StoryRecorderService.without_rows`) is the lanes' to prove. Closed by card `06229e10`.
30. That `lane` writes a story's rows through the recorder (started on the first subtask, done, stopped, escalated with
    the started or the planned row) is the lane's to prove. Closed by card `008d8ced`.

## Where each name went
```

- [ ] **Step 3: Add the name row**

Replace

```
| `record_plan` (826) | the pending plan written before the walk | `runs/application/services/plan_record_service.py` |
```

with

```
| `record_plan` (826) | the pending plan written before the walk | `runs/application/services/plan_record_service.py` |
| `StoryRecorder` (907), `without_rows` (965) | every row one story's lane writes and every outcome it builds; a row-less one for a story with no subtasks | `runs/application/services/story_recorder_service.py`: `StoryRecorderService` |
```

- [ ] **Step 4: Add the `## Added` rows**

Replace the last line of the file

```
| `BF::test_a_blocker_that_is_a_story_card_is_ignored` | a `blocked_by` id naming a story card stacks on the base with no lookup |
```

with

```
| `BF::test_a_blocker_that_is_a_story_card_is_ignored` | a `blocked_by` id naming a story card stacks on the base with no lookup |
| `SR::test_the_first_started_subtask_records_the_subtask_then_the_story_started` | the subtask row then the story row, `started`; the answer is the written row; the planned rows stay `pending` |
| `SR::test_a_later_started_subtask_records_only_the_subtask` | no story row after the first subtask; `first=True` twice writes the story `started` twice |
| `SR::test_a_done_subtask_is_recorded_done_from_its_started_row_and_counted_in_order` | each `done` subtask row; `completed` in call order; `tip` written nowhere |
| `SR::test_done_records_the_story_done_and_answers_its_outcome` | the story `done` row and the whole `done` outcome |
| `SR::test_a_stop_before_any_subtask_records_only_the_story` | a stop with no subtask row writes the story alone |
| `SR::test_a_stop_of_a_started_subtask_records_it_stopped_then_the_story` | the started subtask `stopped`, then the story |
| `SR::test_an_escalation_records_the_named_subtask_row_then_the_story` | rows `the started row`, `the planned row of a subtask never started`, `the planned row of a started subtask`, `no subtask row` |
| `SR::test_an_outcome_keeps_what_was_true_when_it_was_built` | an outcome already returned keeps its `completed`, `warnings` and `base` |
| `SR::test_warnings_are_kept_in_arrival_order_across_calls` | warnings in arrival order across calls |
| `SR::test_a_recorder_without_rows_writes_nothing_and_its_outcomes_have_no_level` | `without_rows` writes nothing; every outcome has `level=None` |
| `SR::test_a_recorder_without_rows_refuses_every_subtask_write` | every subtask write of a row-less recorder is a `KeyError`, nothing written |
| `SR::test_a_subtask_it_cannot_find_raises_and_writes_nothing` | a missing subtask is a `KeyError` with nothing written and nothing counted (Finding 28) |
```

- [ ] **Step 5: Run the meta-tests**

Run: `timeout 300 uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: PASS. (To see them catch a mistake, temporarily misspell one `SR::` name: the first meta-test fails naming
it; undo the misspelling.)

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md
git commit -m "docs(test-map): the story recorder rows, Findings 28-30"
```
<!-- task-pipeline: validated -->
