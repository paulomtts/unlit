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
