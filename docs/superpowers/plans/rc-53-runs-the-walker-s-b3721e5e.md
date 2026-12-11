# RC.53 runs: the walker's port says every refusal the real walker raises

Card `b3721e5e`, story SG "Runs onto real code", milestone M09 "Real-code tests". Plan: Story G, Task 53.

## Parent design

- Spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on `f649c345`:
  - section 1 (lines 8-23): the port docstring of `SubtaskWalker.walk_repair` omits the `CheckpointMismatchError` the
    real adapter raises; a test over such a fake proves the fake.
  - section 4.2 (lines 232-254): `FakeSubtaskWalker`, `FakeWorkflowSteps`, `FakeRunSettings` are replaced by
    `WorkflowSubtaskWalker`, `WorkflowControllerSteps`, `ProfileRunSettings` over the real controllers.
  - section 5.2 (lines 341-363): `App.ports.runs.walker` is the factory `Callable[[Run], SubtaskWalker]`;
    `App.ports.runs.steps` the `WorkflowSteps` adapter.
  - section 7 (lines 457-475): when real code disagrees with a fake, the real code is right unless it is a bug;
    "`SubtaskWalker.walk_repair`'s docstring gains the `CheckpointMismatchError` the real walker raises."
- Plan `docs/superpowers/plans/2026-12-09-real-code-tests.md` on `f649c345`: Task 53 (line 761), its Global Constraints
  (line 20) and Review Focus (line 38) bind this card.

## Goal

Every refusal the real adapters raise is named in the docstring of the port method that reaches it, and each newly
named refusal is proved by a test that drives the real adapter as `bootstrap/` wires it (`wired(...)`, ports read from
`Wired.app.ports.runs`).

## What exists (verified against the code)

| Port method | Real adapter | Raises | Port docstring names it? |
|---|---|---|---|
| `SubtaskWalker.walk_repair` (`unlit/modules/runs/application/ports/subtask_walker.py:62-83`) | `unlit/bootstrap/workflow_subtask_walker.py:108-137` | `CheckpointMismatchError` (from `CheckpointMismatched`) | **no** |
| `walk_task`, `walk_repair`, `walk_integrate` | `_saved` (`workflow_subtask_walker.py:144-146`) | `ValueError("checkpoint <card>#<seq> carries no saved time to continue from")` when `resume_from` is a `RunCheckpoint` with `saved_at=None`, nothing run | **no** (none of the three) |
| `WorkflowSteps` class docstring (`ports/workflow_steps.py:9-16`) | `unlit/bootstrap/workflow_controller_steps.py:169-176` | `set_card_status` raises `CardStatusError` (a `RuntimeError`, not a `WorkflowStepError`) when a board call failed | method docstring yes; **class docstring wrongly includes it under `WorkflowStepError`** |
| other `WorkflowSteps` methods | `workflow_controller_steps.py` | as documented | yes |
| `RunSettings` (`ports/run_settings.py:111-118`) | `unlit/modules/runs/adapters/profile_run_settings.py:239-253` | `InvalidProfileError`, `UnreadableProfileError`, `ValueError` | yes; already tested in `tests/modules/runs/adapters/test_profile_run_settings.py` |

No adapter bug was found; no change to `unlit/` code beyond docstrings is expected. If a test below fails because the
adapter does not raise what is stated here, that is a bug: fix the adapter in this card, with the test, and write a
section in `docs/project/engine-deviations.md` if it deviates from `am`.

## Required behaviour (the contract the docstrings must state)

1. `SubtaskWalker.walk_repair`, given `resume_from` saved under a digest that is not the `repair` workflow's, raises
   `CheckpointMismatchError` and runs nothing (no agent launched, no journal entry written). The docstring uses the
   exact words `walk_task` uses: "Raises `CheckpointMismatchError` when the checkpoint was saved under another digest
   of the workflow, nothing run;" placed before the existing `SubtaskWalkError` clause.
2. `walk_task`, `walk_repair` and `walk_integrate`, given a `RunCheckpoint` whose `saved_at` is `None`, raise
   `ValueError` naming `<card_id>#<seq>` and run nothing. Each of the three docstrings names it, in one shared wording:
   "`ValueError` when `resume_from` carries no saved time, nothing run;". For `walk_integrate` the wording says
   "when `resume_from` is a `RunCheckpoint` that carries no saved time" (its `resume_from` is typed `object`, and any
   other object is treated as `None`).
3. `WorkflowSteps`' class docstring lists `set_card_status` among the methods that do not raise `WorkflowStepError`,
   and says it raises `CardStatusError`, its message the board's, when a board call failed. The method docstring is
   unchanged.
4. `RunSettings`: no change.

Error paths are the whole subject; there is no new success path.

## Tests

All three are **integration tier** (`uv run xarch where` on the file: "the real controller over the real adapters, as
`bootstrap/` wires them; fakes only for the edges"): each drives a real adapter built by `bootstrap/` over the real
workflow, store and board, with only the edge fakes of `wired(...)`. They are not unit tests because the refusal comes
from the workflow module behind the adapter, not from the adapter alone; a fake would prove nothing (section 1).

Location: `tests/modules/runs/application/services/test_integration_service.py`, the file that owns repairs (the only
service caller of `walk_repair` is `integration_service.py:118,133`). New wired tests sit beside the rig tests that
Task 64 migrates later. The `set_card_status` test goes in
`tests/modules/runs/application/services/test_repository_upkeep_service.py` (the service that calls it). Do **not**
use `tests/modules/runs/application/ports/` (Task 76 deletes it). Run `uv run xarch where <path>` before editing.

1. `test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused`
   - given: a card run to `done` exactly as `tests/modules/runs/application/test_wired_card.py` does
     (`wired(cards=[M, S, C], repository=a_repository(profile=VERIFIED_PROFILE), directories=[str(WORKTREE)])`,
     `settle`, `run`), which leaves `task` workflow checkpoints in the real store; then
     `records = w.app.ports.runs.records; records.locate(w.repository)` and
     `saved = records.run_checkpoint(result.report["run_id"], w.ids["C"])` (the card run's report carries `run_id`;
     verified: this answers a `RunCheckpoint` of workflow `task`, reason `done`, `saved_at` set).
   - when: `w.app.ports.runs.walker(run).walk_repair(story_id=w.ids["S"], subtask=a_subtask_run(w.ids["C"]),
     repo_dir=w.repository, commands=("true",), extra_context={}, stop=None, resume_from=saved)`, where `run` is
     `a_run(config=RunConfig(check=CheckConfig(commands=["true"])))` and `a_subtask_run` both from
     `tests/modules/runs/builders.py`. Without a checker the workflow refuses first with `SubtaskWalkError` and the test
     proves the wrong path (plan Review Focus 2). Verified by a probe: this raises `CheckpointMismatchError` with
     "checkpoint <card>#<seq> was saved under digest ..., but workflow 'repair' has digest ...", no agent launched, the
     whole test about 1 s.
   - then: `pytest.raises(CheckpointMismatchError, match="repair")`; and `w.agent.launches` is unchanged by the call.
   - first seen failing: flip the `resume_from` to `None` with the report under `check` once, or assert the opposite
     outcome, to see the test can fail.
2. `test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused`, parametrized over `walk_task`,
   `walk_repair`, `walk_integrate`
   - given: `wired(...)`; a `RunCheckpoint` built by hand (`unlit/modules/runs/domain/resume.py:37-54`) with
     `saved_at=None`; a walker from `w.app.ports.runs.walker(a_run(config=RunConfig(check=CheckConfig(commands=["true"]))))`.
   - when: the method, with `resume_from` the checkpoint, and the other keyword arguments each method requires:
     `story_id`, `subtask=a_subtask_run(...)`, `repo_dir=w.repository`, `commands=("true",)`, `extra_context={}`; for
     `walk_task` also `card` and `parent_story` as valid `Card`s of `unlit/modules/runs/domain/published.py` (the
     adapter converts them before it reads `resume_from`, so an invalid one fails first) and `stop=StopSignal()` (its
     `stop` is not optional); `stop=None` for the other two.
   - then: `pytest.raises(ValueError, match="carries no saved time")`; `w.agent.launches` empty.
   - no card run needed: the refusal is raised before the workflow is called.
3. `test_a_status_write_the_board_fails_raises_card_status_error`
   - given: `wired(cards=[CardSeed("M")])`, so the repository's project is registered on the board. With no cards the
     board fails earlier, with "no registered project at or above <repo>", which is a different failure than the one
     this test names.
   - when: `w.app.ports.runs.steps.set_card_status(w.repository, "nope", "done")`.
   - then: `pytest.raises(CardStatusError, match="no card, issue, or document with id nope")` (verified by a probe: the
     board answers `BoardFailed` with that message).

Imports allowed: runs' own layers, `kernel`, `bootstrap/`, `tests/fakes/`, `tests/modules/runs/`. Not
`unlit.modules.workflow.contract` nor `runstore.contract` (xarch forbids it); the checkpoint therefore comes from a
real card run, not a direct save.

Cost: test 1 is one card run (about the cost of `test_wired_card.py`); tests 2 and 3 run no workflow. Report any test
over 1 s with where the time goes.

## Out of scope

- Migrating any runs test file (Tasks 54-75); deleting `FakeSubtaskWalker` and the port tests (Task 76).
- Changing what any adapter raises, unless a test above shows a bug.
- `RunSettings` docstrings and tests (already complete).
- Re-wording docstrings that are already accurate.
- Milestone-wide exclusions (spec section 10): `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`,
  `xarch`, `pytest-xdist`.

## Constraints (from the plan's Global Constraints and the card)

- Fake only edges; no fake for `unlit`'s own code, disk or SQLite.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No wall-clock assertions; no edits to `tests/scenario/`, `tests/soak/`, the profile, guards or existing tests'
  strength.
- No private names or paths in code, tests or docs.
- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit message: `runs: the walker's port says every refusal the real walker raises`; if a landed name differs from
  this spec, the code wins and the commit says so.

## Review focus for this card

1. Test 1 reaching `SubtaskWalkError` (no checker) or a reserved-key refusal instead of the digest check: the
   `match="repair"` and the checker in the run guard it.
2. Test 1's checkpoint being of the `repair` workflow by accident (then no mismatch): it must be the `task` run's.
3. The `walk_integrate` wording overstating the `ValueError`: it applies only to a `RunCheckpoint`.
4. The `WorkflowSteps` class docstring and `set_card_status`'s method docstring contradicting each other after the edit.
5. State leaking from the card run in test 1 into other tests of the file through `REPO`: use `a_repository(...)` per
   test as `wired` does.

---

# RC.53 runs: the walker's port says every refusal the real walker raises — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every refusal the real `SubtaskWalker` and `WorkflowSteps` adapters raise is named in the port docstring of the
method that reaches it, and each newly named refusal is proved by a test over the real adapter as `bootstrap/` wires it.

**Architecture:** No production behaviour changes. Three docstring edits in `unlit/modules/runs/application/ports/`
(`subtask_walker.py`, `workflow_steps.py`) and four new integration-tier tests (one plain, one parametrized over three
walk methods, one plain) that build the program with `wired(...)` from `tests/modules/runs/application/wired.py` and
read the adapters from `w.app.ports.runs` (`walker` is a factory `Callable[[Run], SubtaskWalker]`, `steps` the
`WorkflowSteps` adapter).

**Tech Stack:** Python 3.13, pytest, `uv`, ruff (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/rc-53-runs-the-walker-s-b3721e5e.md` (prepended above).

## Global Constraints

- Fake only edges; no fake for `unlit`'s own code, disk or SQLite.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No wall-clock assertions; no edits to `tests/scenario/`, `tests/soak/`, the profile, guards or existing tests' strength.
- No private names or paths in code, tests or docs.
- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit message: `runs: the walker's port says every refusal the real walker raises`; if a landed name differs from
  this spec, the code wins and the commit says so.
- Imports allowed in the tests: runs' own layers, `kernel`, `bootstrap/`, `tests/fakes/`, `tests/modules/runs/`. Never
  `unlit.modules.workflow.contract` nor `unlit.modules.runstore.contract`.
- Do not put tests in `tests/modules/runs/application/ports/` (Task 76 deletes it).
- Do not touch the existing tests of `test_integration_service.py` or `test_repository_upkeep_service.py`; only add.
- ruff's pytest style: `parametrize` names as one comma-separated string, values a list.

## Review Focus

1. Test 1 reaching `SubtaskWalkError` (no checker in the run) instead of the digest check: the run passed to the walker
   carries `RunConfig(check=CheckConfig(commands=["true"]))`, and the assertion matches the exact digest message
   prefix and `workflow 'repair'`, not just the error type.
2. Test 1's checkpoint being of the `repair` workflow by accident (then no mismatch): the test asserts
   `saved.workflow == "task"` before the call.
3. The `walk_integrate` wording overstating the `ValueError`: its docstring says "is a `RunCheckpoint` that carries no
   saved time"; test 2 covers `walk_integrate` with a `RunCheckpoint`.
4. The `WorkflowSteps` class docstring and `set_card_status`'s method docstring contradicting each other: Task 3 Step 5
   reads both side by side.
5. State leaking between tests through the shared sandbox `REPO`: every new test calls `a_repository(...)` itself (or
   lets `wired` make one), as the existing rig tests do; the sandbox is made new per test by the autouse
   fixture in `tests/modules/runs/application/conftest.py`.

---

## File Structure

- Modify: `unlit/modules/runs/application/ports/subtask_walker.py` — docstrings of `walk_integrate`, `walk_task`,
  `walk_repair`.
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py` — class docstring of `WorkflowSteps` only.
- Modify (add tests only): `tests/modules/runs/application/services/test_integration_service.py`.
- Modify (add one test only): `tests/modules/runs/application/services/test_repository_upkeep_service.py`.

Before editing either test file, run `uv run xarch where <path>` on it. Expected for both: `kind: test, integration
tier`, `may import: ... bootstrap/`, `fakes: may import tests/fakes/`, `test code: from tests/modules/runs/ only`.

No adapter change is expected: a probe run while writing this plan saw every test below pass against the current
adapters (test 1 ≈0.9 s, the others ≤0.1 s). If one does not pass, that is a bug in the adapter: fix it in
`unlit/bootstrap/workflow_subtask_walker.py` or `unlit/bootstrap/workflow_controller_steps.py` in the same task, and add
a section to `docs/project/engine-deviations.md` if the fix deviates from `am`.

---

### Task 1: `walk_repair` names `CheckpointMismatchError`

**Files:**
- Modify: `unlit/modules/runs/application/ports/subtask_walker.py:72-82` (the `walk_repair` docstring)
- Test: `tests/modules/runs/application/services/test_integration_service.py` (imports at the top; new test at the end)

**Interfaces:**
- Consumes (all exist):
  - `wired(cards=..., repository=..., directories=...) -> Wired`, `CardSeed(title, parent=None)`,
    `a_repository(profile=...) -> Path`, `VERIFIED_PROFILE` from `tests.modules.runs.application.wired`.
  - `Wired.runs.settle(SettleRun(...)) -> RunSettled | ...`, `Wired.runs.run(StartRun(...)) -> RunReported | ...`,
    `Wired.app.ports.runs.records` (`locate(repo_dir) -> Path`,
    `run_checkpoint(run_id, card_id) -> RunCheckpoint | None`), `Wired.app.ports.runs.walker(run) -> SubtaskWalker`,
    `Wired.agent.launches: list[AgentLaunch]`, `Wired.ids: Mapping[str, str]`, `Wired.repository: Path`.
  - `a_run(stories=None, config=None) -> Run`, `a_subtask_run(card_id) -> SubtaskRun` from `tests.modules.runs.builders`.
  - `RunConfig`, `CheckConfig` from `unlit.modules.runs.domain.models`.
  - `RunCard`, `RunReported`, `RunSettled`, `SettleRun`, `StartRun` from `unlit.modules.runs.contract`.
- Produces: module constant `CHECKED_RUN = RunConfig(check=CheckConfig(commands=["true"]))` and the import lines that
  Task 2 reuses in the same file.

- [ ] **Step 1: Add the imports**

In `tests/modules/runs/application/services/test_integration_service.py`, replace the import block (lines 1-23) with:

```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import CLEAN_CHECK, FakeWorkflowSteps
from tests.modules.runs.application.wired import VERIFIED_PROFILE, CardSeed, a_repository, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan, a_subtask_plan, a_subtask_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge, WalkEnd
```

Note: this file already defines its own `REPO = Path("/w/repo")` for the rig tests. Do **not** import `REPO` from
`tests.fakes.edges`; the new tests take the sandbox path from `a_repository(...)`'s return value instead.

- [ ] **Step 2: Write the test (deliberately inverted first, to see it fail)**

Append to the end of `tests/modules/runs/application/services/test_integration_service.py`:

```python
CHECKED_RUN = RunConfig(check=CheckConfig(commands=["true"]))


def test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused():
    repository = a_repository(profile=VERIFIED_PROFILE)
    w = wired(
        cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
        repository=repository,
        directories=[str(repository / ".claude/worktrees/t/task-c-00000000")],
    )
    settled = w.runs.settle(
        SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main", isolation="none"),
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunCard(w.ids["C"], "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    records = w.app.ports.runs.records
    records.locate(w.repository)
    saved = records.run_checkpoint(result.report["run_id"], w.ids["C"])
    assert saved is not None and saved.workflow == "task", saved
    launched = list(w.agent.launches)

    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    with pytest.raises(CheckpointMismatchError, match=r"was saved under digest .*, but workflow 'repair' has digest"):
        walker.walk_repair(
            story_id=w.ids["S"], subtask=a_subtask_run(w.ids["C"]), repo_dir=w.repository, commands=("true",),
            extra_context={}, stop=None, resume_from=None,
        )

    assert w.agent.launches == launched
```

This first version passes `resume_from=None`: the walk then starts a fresh `repair` walk with no `check` report and does
not raise `CheckpointMismatchError`. That is the RED run that shows the test can fail.

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_integration_service.py::test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused`
Expected: FAIL — either `DID NOT RAISE <class '...CheckpointMismatchError'>` or another exception type (for example
`SubtaskWalkError`) propagating. Either is a failure of this test; note which one in your report.

- [ ] **Step 4: Make the test the real one**

In the test, change `resume_from=None,` to `resume_from=saved,`. The call now reads:

```python
        walker.walk_repair(
            story_id=w.ids["S"], subtask=a_subtask_run(w.ids["C"]), repo_dir=w.repository, commands=("true",),
            extra_context={}, stop=None, resume_from=saved,
        )
```

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 300 uv run pytest -q --durations=5 tests/modules/runs/application/services/test_integration_service.py::test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused`
Expected: PASS, about 1 s (the card run). If it is much slower, report where the time goes.

- [ ] **Step 6: Name the refusal in the port docstring**

In `unlit/modules/runs/application/ports/subtask_walker.py`, replace the second paragraph of `walk_repair`'s docstring:

```python
        `commands` are the verification commands; `extra_context` holds more binding keys, the report to repair from
        under `check` on a fresh walk; `stop` is the walk's only stop, or `None`. Raises `SubtaskWalkError`, its message the workflow's,
        when the workflow refused the walk, a run with no checker among them; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

with:

```python
        `commands` are the verification commands; `extra_context` holds more binding keys, the report to repair from
        under `check` on a fresh walk; `stop` is the walk's only stop, or `None`. Raises `CheckpointMismatchError` when
        the checkpoint was saved under another digest of the workflow, nothing run; `SubtaskWalkError`, its message the
        workflow's, when the workflow refused the walk, a run with no checker among them; `RecordsRefusedError` with
        kind `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

- [ ] **Step 7: Run the file and the lint gates**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_integration_service.py && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass; ruff `All checks passed!`; xarch reports no violation.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_walker.py tests/modules/runs/application/services/test_integration_service.py
git commit -m "runs: the walker's port says every refusal the real walker raises

walk_repair names CheckpointMismatchError, proved over the wired walker."
```

---

### Task 2: every walk names the `ValueError` of a checkpoint with no saved time

**Files:**
- Modify: `unlit/modules/runs/application/ports/subtask_walker.py` (docstrings of `walk_integrate`, `walk_task`,
  `walk_repair`)
- Test: `tests/modules/runs/application/services/test_integration_service.py` (one import line; new test at the end)

**Interfaces:**
- Consumes: from Task 1, `CHECKED_RUN` and the imports of `wired`, `a_repository`, `a_run`, `a_subtask_run`,
  `RunCheckpoint`, `StopSignal` in the same file; `Card(id, title, status, ...)` from
  `unlit.modules.runs.domain.published`; `RunCheckpoint(run_id, card_id, seq, workflow, digest, reason, agent,
  saved_at=None, floor=None)` from `unlit.modules.runs.domain.resume`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Add the `Card` import**

In `tests/modules/runs/application/services/test_integration_service.py`, after the line
`from unlit.modules.runs.domain.models import CheckConfig, RunConfig, StoryRun, SubtaskRun`, add:

```python
from unlit.modules.runs.domain.published import Card
```

- [ ] **Step 2: Write the test (deliberately inverted first, to see it fail)**

Append to the end of the same file:

```python
UNSAVED = RunCheckpoint(
    run_id="20261006T120000Z-eee43099", card_id=a_card_uuid("cccc0001"), seq=3, workflow="task", digest="d",
    reason="turn", agent={},
)


@pytest.mark.parametrize("method", [
    pytest.param("walk_task", id="task"),
    pytest.param("walk_repair", id="repair"),
    pytest.param("walk_integrate", id="integrate"),
])
def test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused(method):
    w = wired(repository=a_repository())
    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    arguments: dict[str, object] = {
        "story_id": a_card_uuid("cccc0000"), "subtask": a_subtask_run(UNSAVED.card_id), "repo_dir": w.repository,
        "commands": ("true",), "extra_context": {}, "stop": None, "resume_from": UNSAVED,
    }
    if method == "walk_task":
        arguments |= {
            "card": Card(id=UNSAVED.card_id, title="task", status="todo"),
            "parent_story": Card(id=a_card_uuid("cccc0000"), title="story", status="todo"),
            "stop": StopSignal(),
        }

    with pytest.raises(ValueError, match="carries saved time") as raised:
        getattr(walker, method)(**arguments)

    assert (str(raised.value), w.agent.launches) == (
        f"checkpoint {UNSAVED.card_id}#3 carries no saved time to continue from", [],
    )
```

The `match="carries saved time"` is deliberately wrong for the RED run.

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_integration_service.py::test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused`
Expected: 3 FAILED, each with `Regex pattern did not match.` and `Input: 'checkpoint cccc0001-0000-4000-8000-000000000000#3 carries no saved
time to continue from'` (the input shows the real message, proving the refusal is reached on all three methods).

If any of the three fails differently (another exception, or `DID NOT RAISE`), stop: that is an adapter bug, see
"File Structure" above.

- [ ] **Step 4: Fix the match**

Change `match="carries saved time"` to `match="carries no saved time"`:

```python
    with pytest.raises(ValueError, match="carries no saved time") as raised:
        getattr(walker, method)(**arguments)
```

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_integration_service.py::test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused`
Expected: 3 passed, well under 1 s each.

- [ ] **Step 6: Name the refusal in the three docstrings**

In `unlit/modules/runs/application/ports/subtask_walker.py`:

(a) `walk_integrate`: replace

```python
        checkpoint, as the run's records hand it back, passed through untouched, or `None` to start at the first phase.
        Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the workflow, nothing run;
        `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with
        kind `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

with

```python
        checkpoint, as the run's records hand it back, passed through untouched, or `None` to start at the first phase.
        Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the workflow, nothing run;
        `ValueError` when `resume_from` is a `RunCheckpoint` that carries no saved time, nothing run; `SubtaskWalkError`,
        its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

(b) `walk_task`: replace

```python
        runner's, in order. Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the
        workflow, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk;
        `RecordsRefusedError` with kind `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

with

```python
        runner's, in order. Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the
        workflow, nothing run; `ValueError` when `resume_from` carries no saved time, nothing run; `SubtaskWalkError`,
        its message the workflow's, when the workflow refused the walk; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

(c) `walk_repair` (the text Task 1 wrote): replace

```python
        under `check` on a fresh walk; `stop` is the walk's only stop, or `None`. Raises `CheckpointMismatchError` when
        the checkpoint was saved under another digest of the workflow, nothing run; `SubtaskWalkError`, its message the
        workflow's, when the workflow refused the walk, a run with no checker among them; `RecordsRefusedError` with
        kind `StoreBusyError`, its message the store's, when a journal write gave up.
        """
```

with

```python
        under `check` on a fresh walk; `stop` is the walk's only stop, or `None`. Raises `CheckpointMismatchError` when
        the checkpoint was saved under another digest of the workflow, nothing run; `ValueError` when `resume_from`
        carries no saved time, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused
        the walk, a run with no checker among them; `RecordsRefusedError` with kind `StoreBusyError`, its message the
        store's, when a journal write gave up.
        """
```

- [ ] **Step 7: Run the file and the lint gates**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_integration_service.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violation.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_walker.py tests/modules/runs/application/services/test_integration_service.py
git commit -m "runs: the walker's port says every refusal the real walker raises

Each walk names the ValueError of a checkpoint with no saved time, proved over the wired walker."
```

---

### Task 3: `WorkflowSteps`' class docstring puts `set_card_status` under `CardStatusError`

**Files:**
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py:10-16` (class docstring only)
- Test: `tests/modules/runs/application/services/test_repository_upkeep_service.py` (two import lines; new test at
  the end)

**Interfaces:**
- Consumes: `wired(cards=...) -> Wired`, `CardSeed` from `tests.modules.runs.application.wired`;
  `Wired.app.ports.runs.steps.set_card_status(repo: Path, card_id: str, status: str) -> None`; `CardStatusError` from
  `unlit.modules.runs.domain.errors` (already imported in the file).
- Produces: nothing.

- [ ] **Step 1: Add the import**

In `tests/modules/runs/application/services/test_repository_upkeep_service.py`, after
`from tests.fakes.fake_workflow_steps import FakeWorkflowSteps`, add:

```python
from tests.modules.runs.application.wired import CardSeed, wired
```

- [ ] **Step 2: Write the test (deliberately inverted first, to see it fail)**

Append to the end of the file:

```python
def test_a_status_write_the_board_fails_raises_card_status_error():
    w = wired(cards=[CardSeed("M")])

    with pytest.raises(CardStatusError, match="no card, issue, or document with id nope") as raised:
        w.app.ports.runs.steps.set_card_status(w.repository, w.ids["M"], "done")

    assert str(raised.value) == "no card, issue, or document with id nope"
```

This first version writes on the real card `M`, which the board accepts: no error, the RED run.

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_repository_upkeep_service.py::test_a_status_write_the_board_fails_raises_card_status_error`
Expected: FAIL with `DID NOT RAISE <class 'unlit.modules.runs.domain.errors.CardStatusError'>`.

- [ ] **Step 4: Make the test the real one**

Change `w.ids["M"]` to `"nope"`:

```python
        w.app.ports.runs.steps.set_card_status(w.repository, "nope", "done")
```

`cards=[CardSeed("M")]` stays: it registers the repository's project on the board; with no cards the board fails
earlier with "no registered project at or above <repo>", a different failure.

- [ ] **Step 5: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_repository_upkeep_service.py`
Expected: all pass; the new test about 0.1 s.

- [ ] **Step 6: Fix the class docstring**

In `unlit/modules/runs/application/ports/workflow_steps.py`, replace

```python
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` and `workflow_digests` raises `ValueError`, its message the workflow's refusal, for an
    input the workflow refuses before anything runs. Every method but `run_git`, `check` and `workflow_digests` raises
    `WorkflowStepError`, its message the workflow's, when a step failed; `check` answers a checker that could not run
    with the verdict `broken` instead. `workflow_digests` runs no step: its only refusal is `InvalidWorkflowError`.
    """
```

with

```python
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` and `workflow_digests` raises `ValueError`, its message the workflow's refusal, for an
    input the workflow refuses before anything runs. Every method but `run_git`, `check`, `set_card_status` and
    `workflow_digests` raises `WorkflowStepError`, its message the workflow's, when a step failed; `check` answers a
    checker that could not run with the verdict `broken` instead, and `set_card_status` raises `CardStatusError`, its
    message the board's, when a board call failed. `workflow_digests` runs no step: its only refusal is
    `InvalidWorkflowError`.
    """
```

Leave `set_card_status`'s own method docstring unchanged.

- [ ] **Step 7: Read the two docstrings side by side**

Run: `sed -n 9,18p unlit/modules/runs/application/ports/workflow_steps.py; grep -n "def set_card_status" -A6 unlit/modules/runs/application/ports/workflow_steps.py`
Expected: the class docstring says `set_card_status` raises `ValueError` for a refused input (a relative `repo`) and
`CardStatusError` with the board's message on a board failure, never `WorkflowStepError`; the method docstring says
the same (`ValueError` when `repo` is not absolute; `CardStatusError`, its message the board's). No contradiction.

- [ ] **Step 8: Run all three gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (the three meta-tests in `tests/architecture/` included); ruff `All checks passed!`; xarch no
violation, nothing under `strict:`.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py tests/modules/runs/application/services/test_repository_upkeep_service.py
git commit -m "runs: the walker's port says every refusal the real walker raises

WorkflowSteps' class docstring puts set_card_status under CardStatusError, proved over the wired steps."
```

---

## Self-review against the spec

- Required behaviour 1 (`walk_repair` + `CheckpointMismatchError`, exact `walk_task` wording, before `SubtaskWalkError`):
  Task 1 Step 6; test 1 in Task 1.
- Required behaviour 2 (`ValueError` in all three, shared wording; `walk_integrate` says "is a `RunCheckpoint` that
  carries no saved time"): Task 2 Step 6; test 2 parametrized over the three methods.
- Required behaviour 3 (`WorkflowSteps` class docstring; method docstring unchanged): Task 3 Step 6-7; test 3.
- Required behaviour 4 (`RunSettings` unchanged): no task touches it.
- Tests' locations: `test_integration_service.py` (tests 1, 2) and `test_repository_upkeep_service.py` (test 3); none in
  `ports/`.
- Imports: only `tests/modules/runs/`, `tests/fakes/` (via `wired`), runs' own layers, `kernel`; no `workflow.contract`
  nor `runstore.contract`.
- Cost: test 1 one card run (≈0.9 s in the probe); tests 2 and 3 run no workflow.
- Review Focus 1-5 each pinned: the digest-message `match` and `CHECKED_RUN` (1); `saved.workflow == "task"` assert (2);
  `walk_integrate` wording and its parametrized case (3); Task 3 Step 7 (4); `a_repository(...)` per test (5).
<!-- task-pipeline: validated -->
