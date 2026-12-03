# 03.4.6.7 workflow: the engine, running one subtask Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring all of `am`'s `runtime/engine.py` over to `unlit`'s `workflow` module: the domain values
(`CheckpointMismatch`, `SavedCheckpoint` with `kept_commands`, `WalkPlan`), a `SubtaskEngine` port with its `pygents`
adapter `PygentsEngine` (agent build, seed, loop, collect, forget), a `WalkService` that binds, checks a resume and
assembles `RunDeps`, and the module's first use case, `WorkflowController.walk_subtask(WalkSubtask) -> WalkSubtaskResult`.

**Architecture:** Pure rules in `workflow/domain/` and `workflow/application/logic/resume.py`; the agent loop is
`pygents`, so it is an adapter (`adapters/pygents_engine.py`) behind the port `application/ports/subtask_engine.py`;
the sequence "workflow → binding → resume checks → deps → engine" is `application/services/walk_service.py`; the
controller turns `EngineError`, `CheckpointMismatch` and `JournalBusy` into result variants. Nothing is wired into
`cli/` or `bootstrap/`.

**Tech Stack:** Python ≥ 3.13, `pygents` (only in `workflow/adapters/`), `pytest`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-4-6-7-workflow-the-e12a99f9.md` (reproduced in full at the end of this plan,
headings demoted two levels).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
  Run pytest under `timeout 600` (a `pygents` walk that hangs must not hang the session).
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen: never edit it.
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read, never edited, never imported.
- Never loosen the profile, a guard, a gate or an existing test; never skip or `xfail` a test.
- No test sleeps, waits on a deadline or asserts on the wall clock. A stop is triggered from inside a stub step
  (`deps.stop.trigger(story_id)`). Turn timeouts are values and may be asserted. No `pytest-asyncio`: async code runs
  through `PygentsEngine.walk`'s own `asyncio.run`.
- Every workflow a test compiles gets a unique name (`f"engine-{next(NAMES)}"`); every walk a unique agent name. No test
  clears a `pygents` registry or reaches a private name (`_x`) of the code under test; no `conftest.py` is added.
- `pygents` is imported only in `unlit/modules/workflow/adapters/` and its tests.
- No string this card adds names `am`, `brd`, `AM_` or `am-key:`. Carried messages stay word for word (spec §3):
  - `"extra_context supplies {keys}, which the engine owns (reserved: {all})"`;
  - `"checkpoint {card_id}#{seq} was saved under digest {saved}, but workflow {name!r} has digest {digest}"`;
  - `"{label}: worktree {path} was missing and was added again for branch '{branch}'; resuming at '{phase}'"`;
  - `"{label} was not resumed (worktree {path} is missing and branch '{branch}' no longer exists); starting from the first phase"`;
  - `"{label} was not resumed (worktree {path} is missing and could not be added again: {Class}: {text}); starting from the first phase"`;
  - `{label}` is `"checkpoint #{seq} of run {run_id}"`.
- Run `uv run xarch where <path>` before creating each new file and follow it where it disagrees with this plan. If
  `xarch check --strict` reports a violation or a `weak` finding, follow its `fix:` line; if the fix would loosen a rule,
  stop and say so. In particular: if `--strict` lists `SavedCheckpoint.kept_commands` as a name only tests use, stop and
  report it (its caller is milestone 5's resume report) rather than loosening anything.
- `contract/` imports only its own `contract/`, `domain/published`, and `kernel/`; it never uses `typing.Any`.
- Every deviation from `am` gets a section in `docs/project/engine-deviations.md` (Task 5).
- **`WalkService` builds no `*Service`.** The profile (`architecture/unlit/unlit.yaml`, `services/ holds classes names:
  "*Service" built_by: [bootstrap]`) lets only `bootstrap/` build a class named `*Service`, and `xarch check --strict`
  refuses `AgentRunnerService(...)`, `CheckpointService(...)` and `StepRunnerService(...)` inside `walk_service.py`
  (spec §4.6 lists the journals, attempts, gates, roles, launcher, sleeper and recorded runs as constructor
  parameters; that shape cannot pass the guard). The plan therefore takes the three per-walk services through three
  factory parameters (`agent_runner`, `checkpoints`, `steps`) and drops the collaborators only those services needed
  from `WalkService`'s constructor. Behaviour, `RunDeps` content and every §5.3 row are unchanged; the tests' helper
  builds the services in its factories. `contract/` is imported as a package (`from unlit.modules.workflow.contract
  import WalkSubtask`), `test_walk_subtask`'s `then` cells are literal variant constructors (the `scenario-coverage`
  guard), and `test_published` names no attribute through `getattr` (the strict `dynamic` finding). Milestone 5's
  composition root builds the factories.

## Review Focus

1. **A saved agent whose name is not `"{run_id}:{card_id}"`** (a resume of an older run's checkpoint): the stale name
   is freed, the resumed agent keeps its saved name and frees it at the end, and the plan's `agent_name` is the new
   run's. Pinned by `T::test_a_resumed_agent_keeps_its_saved_name_and_frees_it` (Task 3) and
   `U::test_a_resume_names_the_new_agent_and_frees_the_saved_name` (Task 4).
2. **`extra_context` naming `spec_path`.** The spec's §9 item 2 calls it "not reserved", but `RESERVED_CONTEXT_KEYS`
   (`domain/gate_verdict.py:6-18`) holds `spec_path` and `plan_path`, so it is refused with the reserved-key text, as
   `am` refuses it. Pinned by the `a document path is reserved` row of `RL::test_reserved_keys_error` (Task 2) and the
   `a document path in the extra context is refused as reserved` row of `U::test_walk_subtask` (Task 4).
3. **A `parked` checkpoint resumed while the walk's stop has already fired**: the agent is resumed, registered, and
   parks again before its first turn, at the same phase. Pinned by
   `T::test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase` (Task 3).
4. **A resume of a checkpoint with no turn left** (an `escalated` or `done` row): kept, `resumed_at is None`, and the
   walk ends `done` at once with no phase run. Pinned by the `a resume with no turn left is kept with no phase to
   resume at` row of `U::test_walk_subtask` (Task 4) and `T::test_a_saved_agent_with_no_turn_ends_done_at_once`
   (Task 3).
5. **A worktree path that exists as a file**: `Files.is_folder` is false, so `ensure` runs, and its refusal declines
   the resume with the "could not be added again" line. Pinned by the `a worktree path that is a file is ensured and
   its refusal starts over` row of `U::test_walk_subtask` (Task 4).

`T` is `tests/modules/workflow/adapters/test_pygents_engine.py`, `U` is
`tests/modules/workflow/application/test_walk_subtask.py`, `RL` is
`tests/modules/workflow/application/logic/test_resume.py`.

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (modify) | 1 | `CheckpointMismatch` |
| `unlit/modules/workflow/domain/context_codec.py` (modify) | 1 | `SUBTASK`, `SKIPPED` moved here |
| `unlit/modules/workflow/adapters/pool_codec.py` (modify) | 1 | imports `SUBTASK`, `SKIPPED` from `context_codec` |
| `unlit/modules/workflow/domain/checkpoint.py` (modify) | 1 | `SavedCheckpoint`, `kept_commands` |
| `unlit/modules/workflow/domain/walk_plan.py` (new) | 1 | `WalkPlan` |
| `tests/modules/workflow/domain/test_errors.py`, `test_checkpoint.py` (modify), `test_walk_plan.py` (new) | 1 | unit tests |
| `unlit/modules/workflow/application/logic/resume.py` (new) | 2 | reserved-key refusal, mismatch text, label, three worktree texts |
| `tests/modules/workflow/application/logic/test_resume.py` (new) | 2 | unit tests |
| `unlit/modules/workflow/application/ports/subtask_engine.py` (new) | 3 | port `SubtaskEngine` |
| `tests/fakes/fake_subtask_engine.py` (new) | 3 | `FakeSubtaskEngine` |
| `tests/modules/workflow/application/ports/test_subtask_engine.py` (new) | 3 | port test |
| `unlit/modules/workflow/adapters/pygents_engine.py` (new) | 3 | `PygentsEngine` |
| `tests/modules/workflow/adapters/test_pygents_engine.py` (new) | 3 | `T` |
| `unlit/modules/workflow/domain/published.py` (new) | 4 | re-exports |
| `unlit/modules/workflow/contract/{__init__,commands,results}.py` | 4 | `AgentSettings`, `WalkSubtask`, results |
| `unlit/modules/workflow/application/services/walk_service.py` (new) | 4 | `WalkService` |
| `unlit/modules/workflow/application/controller.py` (fill) | 4 | `WorkflowController` |
| `tests/modules/workflow/application/helpers.py` (new) | 4 | builds the controller over fakes |
| `tests/modules/workflow/application/test_walk_subtask.py` (new) | 4 | `U` |
| `tests/modules/workflow/application/services/test_walk_service.py` (new) | 4 | the service's raises |
| `tests/modules/workflow/contract/{__init__,test_commands,test_results}.py` (new) | 4 | contract tests |
| `tests/modules/workflow/domain/test_published.py` (new) | 4 | re-exports are the domain objects |
| `docs/project/engine-test-map/test_engine.md` (new) and six other maps, `README.md`, `docs/project/engine-deviations.md` | 5 | documents |

---

### Task 1: Domain — `CheckpointMismatch`, the reserved item ids, `SavedCheckpoint`, `WalkPlan`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append after `Escalated`, line 232)
- Modify: `unlit/modules/workflow/domain/context_codec.py:1-13`
- Modify: `unlit/modules/workflow/adapters/pool_codec.py:1-14`
- Modify: `unlit/modules/workflow/domain/checkpoint.py` (append)
- Create: `unlit/modules/workflow/domain/walk_plan.py`
- Test: `tests/modules/workflow/domain/test_errors.py`, `tests/modules/workflow/domain/test_checkpoint.py`,
  `tests/modules/workflow/domain/test_walk_plan.py`

**Interfaces:**
- Consumes: `CheckpointRecord` (`domain/checkpoint.py:33`), `RunDeps` (`domain/run_state.py:14`).
- Produces:
  - `class CheckpointMismatch(Exception)` in `unlit.modules.workflow.domain.errors`; `str(error)` is its message.
  - `SUBTASK = "subtask"`, `SKIPPED = "skipped"` in `unlit.modules.workflow.domain.context_codec` (still importable
    from `unlit.modules.workflow.adapters.pool_codec`).
  - `@dataclass(frozen=True) class SavedCheckpoint(run_id: str, card_id: str, seq: int, checkpoint: CheckpointRecord)`
    with `kept_commands(self) -> list[str] | None`, in `unlit.modules.workflow.domain.checkpoint`.
  - `@dataclass(frozen=True) class WalkPlan(deps: RunDeps, binding: Mapping[str, Any], agent_name: str, saved_agent:
    Mapping[str, Any] | None, stale_name: str | None, launcher_timeout: Callable[[str], float] | None)` in
    `unlit.modules.workflow.domain.walk_plan`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_errors.py`, add `CheckpointMismatch,` to the import list from
`unlit.modules.workflow.domain.errors` (alphabetical: after `BoardLockError,`) and append:

```python
def test_checkpoint_mismatch_carries_its_message():
    message = "checkpoint card-1#3 was saved under digest aa, but workflow 'task' has digest bb"

    error = CheckpointMismatch(message)

    assert (str(error), isinstance(error, Exception), isinstance(error, RuntimeError)) == (message, True, False)
```

In `tests/modules/workflow/domain/test_checkpoint.py`, change the import line
`from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, NextTurn` to
`from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, NextTurn, SavedCheckpoint` and append:

```python
COMMANDS = ["uv run pytest -q", "uv run ruff check"]
SEED = {"id": "subtask", "description": "fixed subtask context", "content": {"commands": COMMANDS}}


def saved(agent) -> SavedCheckpoint:
    return SavedCheckpoint(
        "run-1", "card-1", 3, CheckpointRecord("task", "d1", "turn", agent, datetime(2026, 12, 3, tzinfo=UTC), None)
    )


def pool(*items) -> dict:
    return {"name": "run-1:card-1", "context_pool": {"items": list(items)}}


@pytest.mark.parametrize("agent, expected", [
    pytest.param(pool(SEED), COMMANDS, id="a seed with commands gives them"),
    pytest.param({"name": "a"}, None, id="no pool gives none"),
    pytest.param({"context_pool": None}, None, id="a pool of none gives none"),
    pytest.param({"context_pool": {}}, None, id="a pool with no items gives none"),
    pytest.param({"context_pool": {"items": 5}}, None, id="items that are not a list give none"),
    pytest.param(pool({"id": "explore", "content": {"commands": ["x"]}}), None, id="no seed gives none"),
    pytest.param(pool({"id": "subtask", "content": ["x"]}), None, id="a content that is not a mapping gives none"),
    pytest.param(pool({"id": "subtask", "content": {}}), None, id="a seed with no commands gives none"),
    pytest.param(pool({"id": "subtask", "content": {"commands": "x"}}), None, id="commands that are not a list give none"),
    pytest.param(pool("junk", {"id": "explore"}, SEED), COMMANDS, id="items before the seed are passed over"),
    pytest.param(pool({"id": "subtask", "content": {}}, SEED), None, id="only the first seed is read"),
])
def test_kept_commands(agent, expected):
    assert saved(agent).kept_commands() == expected


def test_kept_commands_are_a_new_list_each_call():
    record = saved(pool(SEED))

    first = record.kept_commands()
    first.append("uv run xarch check --strict")

    assert (record.kept_commands(), SEED["content"]["commands"]) == (COMMANDS, COMMANDS)


def test_a_saved_checkpoint_is_frozen():
    record = saved(pool(SEED))

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.seq = 4
```

Create `tests/modules/workflow/domain/test_walk_plan.py`:

```python
"""Unit: what the engine is handed to walk one subtask."""

import dataclasses

import pytest

from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.walk_plan import WalkPlan


def an_hour(name: str) -> float:
    return 3600.0


def test_a_walk_plan_holds_what_it_was_given():
    deps = RunDeps(workflow=None, store=None, story_id="b4c2c86a", subtask=None, agent_runner=None, clock=lambda: None)
    saved = {"name": "run-0:card-1"}

    plan = WalkPlan(deps, {"card": "card-1"}, "run-1:card-1", saved, "run-0:card-1", an_hour)

    assert (plan.deps, plan.binding, plan.agent_name, plan.saved_agent, plan.stale_name, plan.launcher_timeout) == (
        deps, {"card": "card-1"}, "run-1:card-1", saved, "run-0:card-1", an_hour)
    with pytest.raises(dataclasses.FrozenInstanceError):
        plan.agent_name = "run-2:card-1"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_checkpoint.py tests/modules/workflow/domain/test_walk_plan.py`
Expected: collection errors — `ImportError: cannot import name 'CheckpointMismatch'`, `'SavedCheckpoint'`, and
`ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.walk_plan'`.

- [ ] **Step 3: Write the implementation**

Append to `unlit/modules/workflow/domain/errors.py`:

```python


class CheckpointMismatch(Exception):
    """A checkpoint saved under another digest of the workflow was asked to resume it; nothing was run or recorded. The
    text is the message it was given."""
```

In `unlit/modules/workflow/domain/context_codec.py`, after the imports (after line 12,
`from unlit.modules.workflow.domain.errors import EngineError`), insert:

```python

SUBTASK = "subtask"
"""The id of the pool item that holds the subtask's fixed context."""
SKIPPED = "skipped"
"""The id of the pool item that holds the phases skipped so far."""
```

In `unlit/modules/workflow/adapters/pool_codec.py`, delete lines 11-14 (the two constants and their docstrings) and
replace line 8 `from unlit.modules.workflow.domain.context_codec import ContextCodec` with:

```python
from unlit.modules.workflow.domain.context_codec import SKIPPED, SUBTASK, ContextCodec
```

(`tests/modules/workflow/adapters/test_pool_codec.py:7` imports `SKIPPED, SUBTASK` from `pool_codec`; that keeps
working unchanged.)

In `unlit/modules/workflow/domain/checkpoint.py`, change the module docstring (line 1) to:

```python
"""Which turn an agent's saved state runs next, one checkpoint of a subtask's agent as written, and one as the run's
store holds it."""
```

add `from unlit.modules.workflow.domain.context_codec import SUBTASK` after the `adoption` import (line 8), and append:

```python


@dataclass(frozen=True)
class SavedCheckpoint:
    """One checkpoint as the run's store holds it: the run and the card it belongs to, its sequence number, and the
    checkpoint itself."""

    run_id: str
    card_id: str
    seq: int
    checkpoint: CheckpointRecord

    def kept_commands(self) -> list[str] | None:
        """The verification commands the saved walk keeps: the `commands` of the first pool item whose id is `SUBTASK`,
        as a new list. `None` when the saved state holds no pool, no list of items, no such item, a content that is not
        a mapping, no `commands`, or `commands` that are not a list. Never raises on a malformed state; reads nothing
        else."""
        pool = self.checkpoint.agent.get("context_pool")
        items = pool.get("items") if isinstance(pool, Mapping) else None
        if not isinstance(items, list):
            return None
        for item in items:
            if not isinstance(item, Mapping) or item.get("id") != SUBTASK:
                continue
            content = item.get("content")
            commands = content.get("commands") if isinstance(content, Mapping) else None
            return list(commands) if isinstance(commands, list) else None
        return None
```

Create `unlit/modules/workflow/domain/walk_plan.py`:

```python
"""What the engine needs to walk one subtask."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from unlit.modules.workflow.domain.run_state import RunDeps


@dataclass(frozen=True)
class WalkPlan:
    """What the engine needs to walk one subtask.

    `deps` are the run's dependencies; `deps.compiled` is `None` until the engine compiles the workflow. `binding` is
    the seed binding table. `agent_name` names a fresh walk's agent. `saved_agent` is the saved agent state
    (`Agent.to_dict()`) to continue from, or `None` for a fresh walk. `stale_name` is a name to free before the agent
    is built, or `None`. `launcher_timeout` gives the run's launcher seconds for an agent phase, by name; `None` keeps
    the declared timeouts.
    """

    deps: RunDeps
    binding: Mapping[str, Any]
    agent_name: str
    saved_agent: Mapping[str, Any] | None
    stale_name: str | None
    launcher_timeout: Callable[[str], float] | None
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/ tests/modules/workflow/adapters/test_pool_codec.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `--strict` names `kept_commands` (or `walk_plan.py`) as reached only by tests, note it: the
port of Task 3 names `WalkPlan` and `WalkService` (Task 4) is the first caller; `kept_commands`' caller is milestone 5
— stop and report per the Global Constraints rather than loosen anything.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py unlit/modules/workflow/domain/context_codec.py \
  unlit/modules/workflow/adapters/pool_codec.py unlit/modules/workflow/domain/checkpoint.py \
  unlit/modules/workflow/domain/walk_plan.py tests/modules/workflow/domain/test_errors.py \
  tests/modules/workflow/domain/test_checkpoint.py tests/modules/workflow/domain/test_walk_plan.py
git commit -m "feat(workflow): CheckpointMismatch, SavedCheckpoint.kept_commands, WalkPlan; the pool's item ids move to domain"
```

---

### Task 2: `logic/resume.py` — the reserved-key refusal and the resume texts

**Files:**
- Create: `unlit/modules/workflow/application/logic/resume.py`
- Test: `tests/modules/workflow/application/logic/test_resume.py`

**Interfaces:**
- Consumes: `SavedCheckpoint` (Task 1), `EngineError` (`domain/errors.py:29`), `RESERVED_CONTEXT_KEYS`
  (`domain/gate_verdict.py:6`).
- Produces (all pure, in `unlit.modules.workflow.application.logic.resume`):
  - `reserved_keys_error(extra: Mapping[str, object]) -> EngineError | None`
  - `mismatch_message(saved: SavedCheckpoint, workflow_name: str, digest: str) -> str`
  - `checkpoint_label(saved: SavedCheckpoint) -> str`
  - `worktree_readded(label: str, path: Path, branch: str, phase: str | None) -> str`
  - `worktree_branch_gone(label: str, path: Path, branch: str) -> str`
  - `worktree_unrecoverable(label: str, path: Path, error: Exception) -> str`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_resume.py`:

```python
"""Unit: the reserved-key refusal of a walk's extra context, and the texts of a resume's checks."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.resume import (
    checkpoint_label,
    mismatch_message,
    reserved_keys_error,
    worktree_branch_gone,
    worktree_readded,
    worktree_unrecoverable,
)
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, SavedCheckpoint
from unlit.modules.workflow.domain.errors import GitError

ALL = ("card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, spec_path, "
       "plan_path")
SAVED = SavedCheckpoint(
    "run-0", "card-1", 7, CheckpointRecord("task", "a" * 64, "turn", {"name": "run-0:card-1"}, datetime(2026, 12, 3, tzinfo=UTC), None)
)
LABEL = "checkpoint #7 of run run-0"
WT = Path("/abs/wt")


def refused(keys: str) -> tuple[None, str]:
    return None, f"extra_context supplies {keys}, which the engine owns (reserved: {ALL})"


@pytest.mark.parametrize("extra, expected", [
    pytest.param({}, None, id="no extra context is no refusal"),
    pytest.param({"merge_tip": "abc", "conflict_files": []}, None, id="keys the engine does not own are no refusal"),
    pytest.param({"worktree": "/x"}, refused("'worktree'"), id="one reserved key is refused"),
    pytest.param({"worktree": "/x", "merge_tip": "abc", "branch": "b"}, refused("'branch', 'worktree'"),
                 id="two reserved keys are refused sorted"),
    pytest.param({"base_branch": "main"}, refused("'base_branch'"), id="the base-branch alias is reserved"),
    pytest.param({"spec_path": "docs/x.md"}, refused("'spec_path'"), id="a document path is reserved"),
])
def test_reserved_keys_error(extra, expected):
    error = reserved_keys_error(extra)

    assert (None if error is None else (error.phase, str(error))) == expected


def test_mismatch_message():
    assert mismatch_message(SAVED, "task", "b" * 64) == (
        f"checkpoint card-1#7 was saved under digest {'a' * 64}, but workflow 'task' has digest {'b' * 64}"
    )


def test_checkpoint_label():
    assert checkpoint_label(SAVED) == LABEL


def test_worktree_warnings():
    error = GitError("fatal: not a git repository", argv=["status"], exit_code=128)

    assert [
        worktree_readded(LABEL, WT, "m1/task-9", "plan"),
        worktree_branch_gone(LABEL, WT, "m1/task-9"),
        worktree_unrecoverable(LABEL, WT, error),
    ] == [
        "checkpoint #7 of run run-0: worktree /abs/wt was missing and was added again for branch 'm1/task-9'; "
        "resuming at 'plan'",
        "checkpoint #7 of run run-0 was not resumed (worktree /abs/wt is missing and branch 'm1/task-9' no longer "
        "exists); starting from the first phase",
        "checkpoint #7 of run run-0 was not resumed (worktree /abs/wt is missing and could not be added again: "
        "GitError: fatal: not a git repository (argv=['status'], exit_code=128)); starting from the first phase",
    ]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_resume.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.resume'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/resume.py`:

```python
"""The refusal of the context keys a walk's caller may not supply, and the texts of a resume's checks."""

from collections.abc import Mapping
from pathlib import Path

from unlit.modules.workflow.domain.checkpoint import SavedCheckpoint
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS


def reserved_keys_error(extra: Mapping[str, object]) -> EngineError | None:
    """The `EngineError` refusing the keys of `extra` that are `RESERVED_CONTEXT_KEYS`, or `None` when it holds none.

    Its text is `extra_context supplies <keys>, which the engine owns (reserved: <all>)`: `<keys>` the offending keys,
    sorted, each `repr`'d, joined by `", "`; `<all>` every reserved key in its declared order, joined by `", "`. It names
    no phase. Never raises.
    """
    reserved = sorted(set(extra) & set(RESERVED_CONTEXT_KEYS))
    if not reserved:
        return None
    return EngineError(
        f"extra_context supplies {', '.join(repr(key) for key in reserved)}, which the engine owns "
        f"(reserved: {', '.join(RESERVED_CONTEXT_KEYS)})"
    )


def mismatch_message(saved: SavedCheckpoint, workflow_name: str, digest: str) -> str:
    """The text refusing to resume `saved` under the workflow `workflow_name` whose digest is `digest`."""
    return (
        f"checkpoint {saved.card_id}#{saved.seq} was saved under digest {saved.checkpoint.digest}, "
        f"but workflow {workflow_name!r} has digest {digest}"
    )


def checkpoint_label(saved: SavedCheckpoint) -> str:
    """How a resume's warnings name `saved`: `checkpoint #<seq> of run <run_id>`."""
    return f"checkpoint #{saved.seq} of run {saved.run_id}"


def worktree_readded(label: str, path: Path, branch: str, phase: str | None) -> str:
    """The warning that the missing worktree `path` was added again for `branch` and the resume goes on at `phase`."""
    return f"{label}: worktree {path} was missing and was added again for branch '{branch}'; resuming at '{phase}'"


def worktree_branch_gone(label: str, path: Path, branch: str) -> str:
    """The warning that the resume was declined: the worktree `path` is missing and `branch` is gone."""
    return (
        f"{label} was not resumed (worktree {path} is missing and branch '{branch}' no longer exists); "
        "starting from the first phase"
    )


def worktree_unrecoverable(label: str, path: Path, error: Exception) -> str:
    """The warning that the resume was declined: the worktree `path` is missing and adding it again raised `error`,
    named as `<class>: <text>`."""
    return (
        f"{label} was not resumed (worktree {path} is missing and could not be added again: "
        f"{type(error).__name__}: {error}); starting from the first phase"
    )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_resume.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. If `--strict` flags `resume.py` as reached only by tests, carry on: Task 4's `WalkService` is its
caller; commit Task 2 together with Task 4 (one commit at the end of Task 4) instead of here — never loosen the guard.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/resume.py tests/modules/workflow/application/logic/test_resume.py
git commit -m "feat(workflow): the reserved-key refusal and the texts of a resume's checks"
```

---

### Task 3: The port `SubtaskEngine`, `FakeSubtaskEngine`, and the adapter `PygentsEngine`

**Files:**
- Create: `unlit/modules/workflow/application/ports/subtask_engine.py`
- Create: `tests/fakes/fake_subtask_engine.py`
- Create: `tests/modules/workflow/application/ports/test_subtask_engine.py`
- Create: `unlit/modules/workflow/adapters/pygents_engine.py`
- Create: `tests/modules/workflow/adapters/test_pygents_engine.py`

**Interfaces:**
- Consumes: `WalkPlan` (Task 1); `SKIPPED`, `SUBTASK`, `ContextCodec` (`domain/context_codec.py`, Task 1);
  `WorkflowCompiler.compile_workflow(workflow, *, launcher_timeout=None) -> Compiled`
  (`adapters/workflow_compiler.py:73`); `Compiled.first_turn(allowance)`, `.agent_phase`, `.step_phase`;
  `PoolCodec.seed_item(binding)` (`adapters/pool_codec.py`); `CheckpointHooks.save(agent, reason)`
  (`adapters/checkpoint_hooks.py:21`); `RunDeps`, `current_run` (`domain/run_state.py`); `Parked`, `Escalated`,
  `EngineError`, `JournalBusy` (`domain/errors.py`); `SubtaskSummary` (`domain/subtask_summary.py`); `deps.steps` is an
  object with `stop(summary, phase) -> SubtaskSummary`, `escalate(summary, phase, detail) -> SubtaskSummary`,
  `record_status(status) -> None` (`StepRunnerService`, `application/services/step_runner.py:76-97`).
- Produces:
  - `class SubtaskEngine(Protocol)`: `walk(self, plan: WalkPlan) -> SubtaskSummary`.
  - `class FakeSubtaskEngine(answer: SubtaskSummary | Exception | Callable[[WalkPlan], SubtaskSummary] | None = None)`
    with `plans: list[WalkPlan]` and `walk(plan)`.
  - `class PygentsEngine(SubtaskEngine)`: `walk(self, plan: WalkPlan) -> SubtaskSummary`;
    `@staticmethod forget(name: str) -> None`.

- [ ] **Step 1: Write the failing port test**

Create `tests/modules/workflow/application/ports/test_subtask_engine.py`:

```python
"""Port: where a subtask's workflow is walked to an end, as `FakeSubtaskEngine` stands in for it."""

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.domain.errors import JournalBusy
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

ESCALATED = SubtaskSummary(status="escalated", failed_phase="plan", detail="red")


def a_plan() -> WalkPlan:
    deps = RunDeps(workflow=None, store=None, story_id="b4c2c86a", subtask=None, agent_runner=None, clock=lambda: None)
    return WalkPlan(deps, {}, "run-1:card-1", None, None, None)


def named_after_the_agent(plan: WalkPlan) -> SubtaskSummary:
    return SubtaskSummary(warnings=[plan.agent_name])


@pytest.mark.parametrize("answer, expected", [
    pytest.param(None, SubtaskSummary(), id="by default a clean done summary"),
    pytest.param(ESCALATED, ESCALATED, id="a scripted summary is returned as is"),
    pytest.param(named_after_the_agent, SubtaskSummary(warnings=["run-1:card-1"]), id="a callable answer is given the plan"),
])
def test_a_walk_answers_and_records_its_plan(answer, expected):
    port: SubtaskEngine = FakeSubtaskEngine(answer)
    plan = a_plan()

    summary = port.walk(plan)

    assert (summary, port.plans) == (expected, [plan])


def test_a_scripted_error_is_raised_and_the_plan_still_recorded():
    error = JournalBusy("busy")
    port = FakeSubtaskEngine(error)
    plan = a_plan()

    with pytest.raises(JournalBusy) as raised:
        port.walk(plan)

    assert (raised.value, port.plans) == (error, [plan])
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/ports/test_subtask_engine.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'tests.fakes.fake_subtask_engine'`.

- [ ] **Step 3: Write the port and the fake**

Create `unlit/modules/workflow/application/ports/subtask_engine.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan


class SubtaskEngine(Protocol):
    """Where one subtask's workflow is walked to an end."""

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk `plan.deps.workflow` for `plan.deps.subtask` to an end and return the summary: `done`, `escalated` or
        `stopped`, each phase, checkpoint and the subtask's status recorded through `plan.deps`.

        A fresh walk (`plan.saved_agent` `None`) is seeded with `plan.binding` and starts at the first phase; a resumed
        one continues from `plan.saved_agent`. `plan.stale_name` is freed first when set, and the agent's name is free
        again on every exit. Raises `EngineError` for a wiring or workflow fault, with no after-run checkpoint and no
        status; raises `JournalBusy` when a write gave up, after triggering `plan.deps.stop` with the story id when it
        is set, with nothing more written. A `BaseException` that is not an `Exception` propagates, nothing more
        written.
        """
        ...
```

Create `tests/fakes/fake_subtask_engine.py`:

```python
from collections.abc import Callable

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

Answer = SubtaskSummary | Exception | Callable[[WalkPlan], SubtaskSummary] | None


class FakeSubtaskEngine:
    """`SubtaskEngine` answering one scripted answer to every walk.

    Each walk appends its plan to `plans`, then returns `answer` when it is a summary (that very object), raises it when
    it is an exception, returns what it gives for the plan when it is a callable, and returns a new clean
    `SubtaskSummary()` when it is `None`.
    """

    def __init__(self, answer: Answer = None) -> None:
        self.answer = answer
        self.plans: list[WalkPlan] = []

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        self.plans.append(plan)
        if self.answer is None:
            return SubtaskSummary()
        if isinstance(self.answer, SubtaskSummary):
            return self.answer
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer(plan)
```

- [ ] **Step 4: Run the port test to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/ports/test_subtask_engine.py`
Expected: PASS.

- [ ] **Step 5: Write the failing adapter tests**

Create `tests/modules/workflow/adapters/test_pygents_engine.py`:

```python
"""Unit: one subtask walked on a real `pygents` agent, over stub step, agent and checkpoint runners."""

import itertools
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import pytest
from pygents import Agent, AgentRegistry
from pygents.errors import UnregisteredAgentError

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.adapters.pygents_engine import PygentsEngine
from unlit.modules.workflow.adapters.workflow_compiler import Compiled, WorkflowCompiler
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, JournalBusy
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.run_state import RunDeps, current_run
from unlit.modules.workflow.domain.step_run import StepOutcome
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

NAMES = itertools.count()
STORY = "e12a99f9"
DECLARED = timedelta(seconds=2100)
BINDING = {"card": "card-1", "worktree": "/w", "commands": ["uv run pytest -q"]}


class Abort(BaseException):
    """A control-flow signal that is not an `Exception`."""


def noop() -> dict:
    return {}


def a_name() -> str:
    return f"engine-{next(NAMES)}"


def three_steps() -> Workflow:
    return Workflow(a_name(), (Step("a", noop), Step("b", noop), Step("c", noop)))


def step_then_agent() -> Workflow:
    return Workflow(a_name(), (Step("a", noop), AgentPhase("b", "explorer", (), None, timeout=DECLARED), Step("c", noop)))


def agent_first() -> Workflow:
    return Workflow(a_name(), (AgentPhase("a", "explorer", (), None, timeout=DECLARED), Step("b", noop)))


def done(name: str) -> StepOutcome:
    return StepOutcome(ok=True, result={"from": name})


@dataclass
class StubSteps:
    """A step runner. `run` records each phase name and a copy of its table, then answers from `answers` by phase name:
    an exception is raised, a callable is called with the table and its value returned, anything else is returned; a
    phase with no answer gets `done(<phase>)`. `escalate` and `stop` mark the summary as `StepRunnerService` does;
    they and `record_status` each append one entry to `calls`."""

    answers: dict[str, Any] = field(default_factory=dict)
    ran: list[str] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    calls: list[tuple] = field(default_factory=list)

    def run(self, phase, table):
        self.ran.append(phase.name)
        self.tables.append(dict(table))
        answer = self.answers.get(phase.name, done(phase.name))
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(table)
        return answer

    def record_status(self, status):
        self.calls.append(("record_status", status))

    def escalate(self, summary, phase_name, detail):
        summary.status, summary.failed_phase, summary.detail = "escalated", phase_name, detail
        self.calls.append(("escalate", phase_name, detail))
        return summary

    def stop(self, summary, phase_name):
        summary.status, summary.before_phase, summary.detail = "stopped", phase_name, f"stopped before {phase_name}"
        self.calls.append(("stop", phase_name))
        return summary


@dataclass
class StubRunner:
    """An agent runner: records a copy of each context; answers `answers[phase]`, raising an exception, else
    `{"ok": <phase>}`."""

    answers: dict[str, Any] = field(default_factory=dict)
    contexts: list[dict] = field(default_factory=list)

    def run(self, phase, context, rendered):
        self.contexts.append(dict(context))
        answer = self.answers.get(phase.name, {"ok": phase.name})
        if isinstance(answer, BaseException):
            raise answer
        return answer


@dataclass
class StubCheckpoints:
    """A checkpoint writer: keeps every save as `(reason, state)`, and raises `fail[n]` on its n-th save (from 1), that
    save kept too."""

    saved: list[tuple[str, dict]] = field(default_factory=list)
    fail: dict[int, Exception] = field(default_factory=dict)

    def save(self, deps, state, reason):
        self.saved.append((reason, dict(state)))
        if len(self.saved) in self.fail:
            raise self.fail[len(self.saved)]

    @property
    def reasons(self) -> list[str]:
        return [reason for reason, _ in self.saved]

    def last(self, reason: str) -> dict:
        return [state for saved_reason, state in self.saved if saved_reason == reason][-1]

    def turn_phases(self) -> list[str]:
        return [NextTurn.of(state).phase for reason, state in self.saved if reason == "turn"]


def render(phase, table) -> RenderedPrompt:
    return RenderedPrompt(phase=phase.name, text=f"# phase: {phase.name}", sections=())


def stopping(stop: StopSignal) -> Callable[[dict], StepOutcome]:
    """A step answer that triggers `stop` for the story, then succeeds."""

    def answer(table: dict) -> StepOutcome:
        stop.trigger(STORY)
        return done("stopped")

    return answer


def saved_turn(state: dict) -> dict:
    return state.get("current_turn") or state["queue"][0]


@dataclass
class Scene:
    plan: WalkPlan
    steps: StubSteps
    runner: StubRunner | None
    checkpoints: StubCheckpoints


def a_scene(workflow: Workflow, **given: Any) -> Scene:
    """A plan to walk `workflow` with fresh stubs, seeded with `BINDING`. `given` may name `steps`, `runner` (`None`
    leaves the run with no agent runner), `checkpoints`, `stop`, `turn_allowance`, `agent_name`, `saved_agent`,
    `stale_name` and `launcher_timeout`."""
    steps = given.get("steps", StubSteps())
    runner = given.get("runner", StubRunner())
    checkpoints = given.get("checkpoints", StubCheckpoints())
    deps = RunDeps(workflow, None, STORY, None, runner, lambda: None, stop=given.get("stop"), checkpoints=checkpoints,
                   steps=steps, render=render, turn_allowance=given.get("turn_allowance", 0.0))
    plan = WalkPlan(deps, BINDING, given.get("agent_name", f"run-1:card-{next(NAMES)}"), given.get("saved_agent"),
                    given.get("stale_name"), given.get("launcher_timeout"))
    return Scene(plan, steps, runner, checkpoints)


def walk(scene: Scene) -> SubtaskSummary:
    return PygentsEngine().walk(scene.plan)


def is_free(name: str) -> bool:
    try:
        AgentRegistry.get(name)
    except UnregisteredAgentError:
        return True
    return False


def register(name: str, workflow: Workflow) -> Agent:
    compiled = WorkflowCompiler.compile_workflow(workflow)
    return Agent(name, "registered by the test", [compiled.agent_phase, compiled.step_phase])


def test_a_clean_walk_ends_done_with_every_result():
    scene = a_scene(step_then_agent())

    summary = walk(scene)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"ok": "b"}, "c": {"from": "c"}})
    assert (scene.steps.ran, len(scene.runner.contexts)) == (["a", "c"], 1)
    assert scene.steps.calls == [("record_status", "done")]
    assert (scene.checkpoints.reasons, scene.checkpoints.turn_phases()) == (["turn", "turn", "turn", "done"], ["a", "b", "c"])


def test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance():
    scene = a_scene(agent_first(), turn_allowance=100.0)

    walk(scene)

    reason, state = scene.checkpoints.saved[0]
    assert (reason, saved_turn(state)["timeout"]) == ("turn", 2200.0)
    assert BINDING.items() <= scene.runner.contexts[0].items()
    assert BINDING.items() <= scene.steps.tables[0].items()


def test_the_run_compilation_is_set_on_deps():
    def a_minute(name: str) -> float:
        return 60.0

    scene = a_scene(agent_first(), launcher_timeout=a_minute)

    walk(scene)

    compiled = scene.plan.deps.compiled
    assert isinstance(compiled, Compiled)
    assert (compiled.workflow, compiled.launcher_timeout) == (scene.plan.deps.workflow, a_minute)
    assert current_run.get(None) is None


def test_a_failed_step_escalates_keeping_earlier_results_and_warnings():
    steps = StubSteps(answers={"a": StepOutcome(ok=True, result={"from": "a"}, warnings=["w1"]),
                               "b": StepOutcome(ok=False, detail="red")})
    scene = a_scene(three_steps(), steps=steps)

    summary = walk(scene)

    assert summary == SubtaskSummary(status="escalated", results={"a": {"from": "a"}}, warnings=["w1"],
                                     failed_phase="b", detail="red")
    assert (scene.steps.ran, scene.steps.calls) == (["a", "b"], [("escalate", "b", "red")])
    assert scene.checkpoints.reasons == ["turn", "turn", "escalated"]


def test_an_agent_failures_own_result_reaches_summary_results():
    failure = AgentPhaseFailed("b", outcome="gate_failed", detail="blocked", result={"why": "blocked"})
    scene = a_scene(step_then_agent(), runner=StubRunner(answers={"b": failure}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "b", "blocked")
    assert summary.results == {"a": {"from": "a"}, "b": {"why": "blocked"}}
    assert scene.steps.ran == ["a"]


def test_an_error_outside_any_phase_escalates_at_question_mark():
    scene = a_scene(three_steps(), checkpoints=StubCheckpoints(fail={1: RuntimeError("x")}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "?", "RuntimeError: x")
    assert (scene.steps.ran, scene.steps.calls) == ([], [("escalate", "?", "RuntimeError: x")])
    assert scene.checkpoints.reasons == ["turn", "escalated"]


def test_an_error_after_a_phase_ran_escalates_at_the_running_phase():
    scene = a_scene(three_steps(), checkpoints=StubCheckpoints(fail={2: RuntimeError("x")}))

    summary = walk(scene)

    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "a", "RuntimeError: x")
    assert (summary.results, scene.steps.ran) == ({"a": {"from": "a"}}, ["a"])
    assert scene.checkpoints.reasons == ["turn", "turn", "escalated"]


def test_an_engine_error_propagates_and_writes_no_after_run_row():
    scene = a_scene(step_then_agent(), runner=None)

    with pytest.raises(EngineError, match="no agent runner was injected") as raised:
        walk(scene)

    assert raised.value.phase == "b"
    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_busy_journal_triggers_the_stop_and_propagates():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": JournalBusy("busy")}), stop=stop)

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (stop.stop_requested(), stop.primary) == (True, STORY)
    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_busy_journal_with_no_stop_propagates():
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": JournalBusy("busy")}))

    with pytest.raises(JournalBusy, match="busy"):
        walk(scene)

    assert (scene.checkpoints.reasons, scene.steps.calls) == (["turn", "turn"], [])


def test_a_stop_from_inside_a_step_stops_before_the_next_phase():
    stop = StopSignal()
    scene = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)

    summary = walk(scene)

    assert summary == SubtaskSummary(status="stopped", results={"a": {"from": "a"}, "b": {"from": "stopped"}},
                                     detail="stopped before c", before_phase="c")
    assert (scene.steps.ran, scene.steps.calls) == (["a", "b"], [("stop", "c")])
    assert scene.checkpoints.reasons == ["turn", "turn", "parked"]
    assert NextTurn.of(scene.checkpoints.last("parked")).phase == "c"


def test_a_base_exception_propagates_and_writes_nothing_after():
    name = f"run-1:abort-{next(NAMES)}"
    scene = a_scene(three_steps(), steps=StubSteps(answers={"a": Abort()}), agent_name=name)

    with pytest.raises(Abort):
        walk(scene)

    assert (scene.checkpoints.reasons, scene.steps.calls, is_free(name)) == (["turn"], [], True)


def test_a_finished_run_frees_its_agent_name():
    name = f"run-1:done-{next(NAMES)}"

    summary = walk(a_scene(three_steps(), agent_name=name))

    assert (summary.status, is_free(name)) == ("done", True)


def test_an_escalated_run_frees_its_agent_name():
    name = f"run-1:escalated-{next(NAMES)}"
    scene = a_scene(three_steps(), steps=StubSteps(answers={"a": StepOutcome(ok=False, detail="red")}), agent_name=name)

    summary = walk(scene)

    assert (summary.status, is_free(name)) == ("escalated", True)


def test_forget_of_a_name_never_registered_does_not_raise():
    PygentsEngine.forget(f"never-registered-{next(NAMES)}")


def test_forget_frees_a_registered_name():
    name = f"run-1:registered-{next(NAMES)}"
    register(name, three_steps())

    PygentsEngine.forget(name)

    assert is_free(name)


def test_forget_lets_other_errors_through(monkeypatch):
    def broken(name: str) -> None:
        raise RuntimeError("registry broken")

    monkeypatch.setattr(AgentRegistry, "unregister", broken)

    with pytest.raises(RuntimeError, match="registry broken"):
        PygentsEngine.forget("any")


def test_a_saved_agent_continues_where_it_was_saved():
    first = a_scene(three_steps())
    walk(first)
    state = next(state for reason, state in first.checkpoints.saved
                 if reason == "turn" and NextTurn.of(state).phase == "b")
    second = a_scene(first.plan.deps.workflow, saved_agent=state, stale_name=state["name"])

    summary = walk(second)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"from": "b"}, "c": {"from": "c"}})
    assert second.steps.ran == ["b", "c"]
    assert [item["id"] for item in second.checkpoints.last("done")["context_pool"]["items"]].count("subtask") == 1


def test_a_parked_agent_is_resumed_not_parked_again():
    stop = StopSignal()
    first = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)
    walk(first)
    parked = first.checkpoints.last("parked")
    second = a_scene(first.plan.deps.workflow, saved_agent=parked, stale_name=parked["name"])

    summary = walk(second)

    assert (summary.status, second.steps.ran, second.checkpoints.reasons) == ("done", ["c"], ["turn", "done"])


def test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase():
    stop = StopSignal()
    first = a_scene(three_steps(), steps=StubSteps(answers={"b": stopping(stop)}), stop=stop)
    walk(first)
    parked = first.checkpoints.last("parked")
    fired = StopSignal()
    fired.trigger(STORY)
    second = a_scene(first.plan.deps.workflow, saved_agent=parked, stale_name=parked["name"], stop=fired)

    summary = walk(second)

    assert (summary.status, summary.before_phase, second.steps.ran) == ("stopped", "c", [])
    assert (second.checkpoints.reasons, second.steps.calls) == (["parked"], [("stop", "c")])


def test_a_saved_agent_with_no_turn_ends_done_at_once():
    first = a_scene(three_steps())
    walk(first)
    finished = first.checkpoints.last("done")
    second = a_scene(first.plan.deps.workflow, saved_agent=finished, stale_name=finished["name"])

    summary = walk(second)

    assert summary == SubtaskSummary(status="done", results={"a": {"from": "a"}, "b": {"from": "b"}, "c": {"from": "c"}})
    assert (second.steps.ran, second.checkpoints.reasons, second.steps.calls) == ([], ["done"], [("record_status", "done")])


def test_a_resumed_agent_keeps_its_saved_name_and_frees_it():
    old = f"run-0:card-{next(NAMES)}"
    first = a_scene(three_steps(), agent_name=old)
    walk(first)
    state = next(state for reason, state in first.checkpoints.saved if reason == "turn")
    second = a_scene(first.plan.deps.workflow, agent_name=f"run-1:card-{next(NAMES)}", saved_agent=state, stale_name=old)

    walk(second)

    assert ({state["name"] for _, state in second.checkpoints.saved}, is_free(old)) == ({old}, True)


def test_a_stale_registration_of_the_saved_name_is_freed():
    workflow = three_steps()
    name = f"run-1:stale-{next(NAMES)}"
    register(name, workflow)

    summary = walk(a_scene(workflow, agent_name=name, stale_name=name))

    assert (summary.status, is_free(name)) == ("done", True)


def test_the_turn_checkpoint_records_the_derived_timeout():
    def an_hour(name: str) -> float:
        return 3600.0

    scene = a_scene(agent_first(), launcher_timeout=an_hour)

    walk(scene)

    assert saved_turn(scene.checkpoints.saved[0][1])["timeout"] == 3900.0


def test_without_a_launcher_timeout_the_declared_timeout_is_saved():
    scene = a_scene(agent_first())

    walk(scene)

    assert saved_turn(scene.checkpoints.saved[0][1])["timeout"] == 2100.0
```

- [ ] **Step 6: Run the adapter tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_pygents_engine.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.pygents_engine'`.

- [ ] **Step 7: Write the adapter**

Create `unlit/modules/workflow/adapters/pygents_engine.py`:

```python
"""One subtask walked on `pygents`: one agent, the workflow compiled into its two tools, its run consumed to the end."""

import asyncio
import contextlib

from pygents import Agent, AgentRegistry, ContextPool, ContextQueue
from pygents.errors import UnregisteredAgentError

from unlit.modules.workflow.adapters.checkpoint_hooks import CheckpointHooks
from unlit.modules.workflow.adapters.pool_codec import PoolCodec
from unlit.modules.workflow.adapters.workflow_compiler import WorkflowCompiler
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.domain.context_codec import SKIPPED, SUBTASK, ContextCodec
from unlit.modules.workflow.domain.errors import EngineError, Escalated, JournalBusy, Parked
from unlit.modules.workflow.domain.run_state import RunDeps, current_run
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan


class PygentsEngine(SubtaskEngine):
    """Walks one subtask on a `pygents` agent tagged `subtask`, so the checkpoint hooks save it before every turn and
    park it at a stop."""

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk the subtask as `SubtaskEngine.walk` states, under its own `asyncio.run` on the calling thread: a caller
        that runs an event loop calls it from a worker thread.

        The workflow is compiled with `plan.launcher_timeout` and the compilation set on `plan.deps.compiled`. A fresh
        agent is named `plan.agent_name`, seeded with `plan.binding` and handed the first turn, grown by
        `plan.deps.turn_allowance`; a saved agent is rebuilt from `plan.saved_agent` and resumed, so a pause it was
        saved with does not hold. The run's stop, when set, is registered with the agent for the run's life. The walk's
        results are every pooled phase result, decoded; its skipped phases and warnings are `plan.deps`'. A parked agent
        ends `stopped` before its next phase with no further checkpoint; an escalation ends `escalated`, carrying the
        failed phase's own result when it has one, after an `escalated` checkpoint; any other `Exception` ends
        `escalated` at the running phase (`"?"` before any) with `"<class>: <text>"`, after an `escalated`
        checkpoint; a clean run saves a `done` checkpoint, then records the status `done`.
        """
        return asyncio.run(self._walk(plan))

    @staticmethod
    def forget(name: str) -> None:
        """Free `name` in `pygents`' process-wide agent registry so it can be used again. A name that is not registered
        is no error; any other error propagates."""
        with contextlib.suppress(UnregisteredAgentError):
            AgentRegistry.unregister(name)

    async def _walk(self, plan: WalkPlan) -> SubtaskSummary:
        deps = plan.deps
        compiled = WorkflowCompiler.compile_workflow(deps.workflow, launcher_timeout=plan.launcher_timeout)
        deps.compiled = compiled
        if plan.stale_name is not None:
            PygentsEngine.forget(plan.stale_name)
        if plan.saved_agent is None:
            agent = Agent(
                plan.agent_name,
                deps.workflow.name,
                [compiled.agent_phase, compiled.step_phase],
                context_pool=ContextPool(),
                context_queue=ContextQueue(limit=10),
                tags=["subtask"],
            )
        else:
            agent = Agent.from_dict(dict(plan.saved_agent))
            agent.resume()
        try:
            if plan.saved_agent is None:
                await agent.context_pool.add(PoolCodec.seed_item(plan.binding))
                await agent.put(compiled.first_turn(deps.turn_allowance))
            return await PygentsEngine._run(agent, deps)
        finally:
            PygentsEngine.forget(agent.name)

    @staticmethod
    async def _run(agent: Agent, deps: RunDeps) -> SubtaskSummary:
        summary = SubtaskSummary()
        token = current_run.set(deps)
        try:
            if deps.stop is not None:
                deps.stop.register(agent)
            async for _ in agent.run():
                pass
        except Parked as parked:
            PygentsEngine._collect(agent, deps, summary)
            return deps.steps.stop(summary, parked.before_phase)
        except Escalated as escalated:
            PygentsEngine._collect(agent, deps, summary)
            if escalated.result is not None:
                summary.results[escalated.phase] = escalated.result
            CheckpointHooks.save(agent, "escalated")
            return deps.steps.escalate(summary, escalated.phase, escalated.detail)
        except EngineError:
            raise
        except JournalBusy:
            if deps.stop is not None:
                deps.stop.trigger(deps.story_id)
            raise
        except Exception as error:
            PygentsEngine._collect(agent, deps, summary)
            CheckpointHooks.save(agent, "escalated")
            return deps.steps.escalate(summary, deps.running or "?", f"{type(error).__name__}: {error}")
        else:
            PygentsEngine._collect(agent, deps, summary)
            CheckpointHooks.save(agent, "done")
        finally:
            if deps.stop is not None:
                deps.stop.unregister(agent)
            current_run.reset(token)
        deps.steps.record_status(summary.status)
        return summary

    @staticmethod
    def _collect(agent: Agent, deps: RunDeps, summary: SubtaskSummary) -> None:
        summary.results = {
            item.id: ContextCodec.decode(item.content)
            for item in agent.context_pool.items
            if item.id not in (SUBTASK, SKIPPED)
        }
        summary.skipped = list(deps.skipped)
        summary.warnings = list(deps.warnings)
```

- [ ] **Step 8: Run the adapter tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_pygents_engine.py`
Expected: PASS (25 tests). If `test_a_stop_from_inside_a_step_stops_before_the_next_phase` reports a summary `done`
instead of `stopped`, the stop's `pause()` from the step's worker thread did not reach the agent before its next turn:
debug with superpowers:systematic-debugging before changing anything; do not add a sleep or a deadline.

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green. `PygentsEngine` subclasses the port (as `SystemSleeper(Sleeper)` does), so the port is used.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/application/ports/subtask_engine.py tests/fakes/fake_subtask_engine.py \
  tests/modules/workflow/application/ports/test_subtask_engine.py unlit/modules/workflow/adapters/pygents_engine.py \
  tests/modules/workflow/adapters/test_pygents_engine.py
git commit -m "feat(workflow): the SubtaskEngine port and PygentsEngine walk one subtask on pygents, frees its name and records its end"
```

---

### Task 4: `WalkService`, the contract, `WorkflowController.walk_subtask`

**Files:**
- Create: `unlit/modules/workflow/domain/published.py`
- Create: `unlit/modules/workflow/contract/commands.py`, `unlit/modules/workflow/contract/results.py`
- Modify: `unlit/modules/workflow/contract/__init__.py` (empty today)
- Create: `unlit/modules/workflow/application/services/walk_service.py`
- Modify: `unlit/modules/workflow/application/controller.py` (empty today)
- Create: `tests/modules/workflow/application/helpers.py`
- Create: `tests/modules/workflow/application/test_walk_subtask.py`
- Create: `tests/modules/workflow/application/services/test_walk_service.py`
- Create: `tests/modules/workflow/contract/__init__.py` (empty), `tests/modules/workflow/contract/test_commands.py`,
  `tests/modules/workflow/contract/test_results.py`
- Create: `tests/modules/workflow/domain/test_published.py`

**Interfaces:**
- Consumes: Task 1-3's names; `subtask_context(subtask, repo_dir, commands=(), *, card=None, parent_story=None)`
  (`logic/subtask_context.py`); `document_paths(workflow, card) -> dict[str, str]` (`logic/document_paths.py`);
  `render_prompt` (`logic/prompt.py:152`); `turn_allowance(settings: RunnerSettings) -> float`
  (`logic/limit_wait.py:41`); `timeout_for(phase_name, overrides, run_default) -> float` (`logic/dispatch.py:128`);
  `DeclaredWorkflowsService.task()` / `.integrate()`; `WorktreeService.ensure(branch, base, worktree, repo_dir,
  fast_forward=False) -> dict[str, object]`; `Files.is_folder(path) -> bool`; `AgentRunnerService(*, roles, launcher,
  journal, attempts, gates, clock, settings, sleeper, stop, recorded)`; `StepRunnerService(*, journal, attempts, gates,
  clock, settings)`; `CheckpointService(*, journal, attempts, wall_clock, run)`; `RunnerSettings`
  (`domain/dispatch.py:83`); `StepSettings(story_id, subtask, run)`, `RunPlace(run_id, folder)` (`domain/step_run.py`);
  `StopSignal` (`unlit/kernel/stop.py`); `Clock` (`unlit/kernel/time.py`).
- Produces:
  - `unlit.modules.workflow.contract`: `AgentSettings`, `WalkSubtask`, `SubtaskWalked(summary)`,
    `WalkRefused(phase, message)`, `CheckpointMismatched(message)`, `WalkBusy(message)`, `WalkSubtaskResult`, and the
    published names `Adoption`, `Card`, `CheckpointRecord`, `HarnessAssignment`, `RunPlace`, `SavedCheckpoint`,
    `SubtaskFacts`, `SubtaskStatus`, `SubtaskSummary`.
  - `WalkService(*, engine, workflows, worktree, files, agent_runner, checkpoints, steps, clock).walk(cmd: WalkSubtask)
    -> SubtaskSummary`, where `agent_runner: Callable[[RunnerSettings, StopSignal], AgentRunnerService]`,
    `checkpoints: Callable[[RunPlace], CheckpointService]` and `steps: Callable[[StepSettings], StepRunnerService]` are
    factories the composition root supplies (see the note below).
  - `WorkflowController(walk: WalkService).walk_subtask(cmd: WalkSubtask) -> WalkSubtaskResult`.
  - Test helper `tests/modules/workflow/application/helpers.py`: `walk_parts(engine=None, git=None, files=None) ->
    Walk` (fields `service`, `controller`, `engine`, `git`, `files`), `a_command(**changes) -> WalkSubtask`,
    `a_saved(agent=None, digest=TASK_DIGEST, floor=None) -> SavedCheckpoint`, `Subtask`, constants `NOW`, `RUN`,
    `CARD`, `STORY`, `TASK_DIGEST`, `SAVED_NAME`.

- [ ] **Step 1: Write the published names, the contract and their failing tests**

Create `tests/modules/workflow/domain/test_published.py`:

```python
"""Unit: the values the workflow module hands out as they are, re-exported from where they are defined."""

import pytest

from unlit.modules.workflow.domain import adoption, board, checkpoint, dispatch, published, step_run, subtask, subtask_summary


@pytest.mark.parametrize("exported, defined", [
    pytest.param(published.Adoption, adoption.Adoption, id="Adoption"),
    pytest.param(published.Card, board.Card, id="Card"),
    pytest.param(published.CheckpointRecord, checkpoint.CheckpointRecord, id="CheckpointRecord"),
    pytest.param(published.SavedCheckpoint, checkpoint.SavedCheckpoint, id="SavedCheckpoint"),
    pytest.param(published.HarnessAssignment, dispatch.HarnessAssignment, id="HarnessAssignment"),
    pytest.param(published.RunPlace, step_run.RunPlace, id="RunPlace"),
    pytest.param(published.SubtaskFacts, subtask.SubtaskFacts, id="SubtaskFacts"),
    pytest.param(published.SubtaskStatus, subtask_summary.SubtaskStatus, id="SubtaskStatus"),
    pytest.param(published.SubtaskSummary, subtask_summary.SubtaskSummary, id="SubtaskSummary"),
])
def test_published_names_are_the_domain_values(exported, defined):
    assert exported is defined
```

Create `tests/modules/workflow/contract/__init__.py` (empty) and
`tests/modules/workflow/contract/test_commands.py`:

```python
"""Contract: what a caller sends to walk one subtask."""

import dataclasses
import typing
from dataclasses import dataclass
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings, RunPlace, WalkSubtask

FIELDS = ["workflow", "story_id", "subtask", "repo_dir", "run", "agents", "commands", "card", "parent_story",
          "extra_context", "stop", "resume_from"]


@dataclass(frozen=True)
class Subtask:
    card_id: str = "card-1"
    branch: str = "m1/task-9"
    base_branch: str = "main"
    worktree_path: Path | None = None


def a_command(**changes) -> WalkSubtask:
    return WalkSubtask("task", "b4c2c86a", Subtask(), Path("/abs/repo"), RunPlace("run-1", Path("/d/runs/run-1")),
                       AgentSettings("direct"), **changes)


def test_walk_subtask_defaults():
    first, second = a_command(), a_command()
    agents, other_agents = AgentSettings("direct"), AgentSettings("direct")

    assert (first.commands, first.card, first.parent_story, first.extra_context, first.stop, first.resume_from) == (
        (), None, None, {}, None, None)
    assert first.extra_context is not second.extra_context
    assert (agents.launcher_mode, agents.harness_map, agents.harness_timeout, agents.harness_timeouts,
            agents.max_limit_wait_hours) == ("direct", {}, None, {}, 0.0)
    assert (agents.harness_map is not other_agents.harness_map,
            agents.harness_timeouts is not other_agents.harness_timeouts) == (True, True)


def test_walk_subtask_takes_a_stop_signal_and_no_other_stop():
    stop = StopSignal()

    names = [each.name for each in dataclasses.fields(WalkSubtask)]

    assert names == FIELDS
    assert [name for name in names if "stop" in name] == ["stop"]
    assert typing.get_type_hints(WalkSubtask)["stop"] == StopSignal | None
    assert a_command(stop=stop).stop is stop
```

Create `tests/modules/workflow/contract/test_results.py`:

```python
"""Contract: what comes back from walking one subtask."""

import pytest

from unlit.modules.workflow.contract import CheckpointMismatched, SubtaskSummary, SubtaskWalked, WalkBusy, WalkRefused


@pytest.mark.parametrize("make", [
    pytest.param(lambda: SubtaskWalked(SubtaskSummary(status="stopped", before_phase="plan")), id="a walked subtask"),
    pytest.param(lambda: WalkRefused("p", "phase 'p': r"), id="a refusal naming a phase"),
    pytest.param(lambda: WalkRefused(None, "r"), id="a refusal naming no phase"),
    pytest.param(lambda: CheckpointMismatched("m"), id="a mismatched checkpoint"),
    pytest.param(lambda: WalkBusy("busy"), id="a busy journal"),
])
def test_walk_subtask_result_variants(make):
    assert make() == make()


def test_results_differ_by_any_field():
    assert (WalkRefused("p", "r") != WalkRefused(None, "r"), WalkBusy("a") != WalkBusy("b"),
            SubtaskWalked(SubtaskSummary()) != SubtaskWalked(SubtaskSummary(status="escalated"))) == (True, True, True)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_published.py tests/modules/workflow/contract/`
Expected: FAIL — `ImportError` (`published` does not exist; `contract` exports nothing).

- [ ] **Step 3: Write `published.py` and the contract**

Create `unlit/modules/workflow/domain/published.py`:

```python
from unlit.modules.workflow.domain.adoption import Adoption as Adoption
from unlit.modules.workflow.domain.board import Card as Card
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord as CheckpointRecord
from unlit.modules.workflow.domain.checkpoint import SavedCheckpoint as SavedCheckpoint
from unlit.modules.workflow.domain.dispatch import HarnessAssignment as HarnessAssignment
from unlit.modules.workflow.domain.step_run import RunPlace as RunPlace
from unlit.modules.workflow.domain.subtask import SubtaskFacts as SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus as SubtaskStatus
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary as SubtaskSummary
```

Create `unlit/modules/workflow/contract/commands.py`:

```python
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.published import Card, HarnessAssignment, RunPlace, SavedCheckpoint, SubtaskFacts


@dataclass(frozen=True)
class AgentSettings:
    """How a walk's agent phases are run: the run's launcher mode; a harness and model per role name; the run's default
    attempt timeout in seconds, `None` when it has none, and its overrides per phase name; and the longest wait for a
    usage-limit reset, in hours, 0 never waiting. Each settings value has its own mappings."""

    launcher_mode: str
    harness_map: Mapping[str, HarnessAssignment] = field(default_factory=dict)
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    max_limit_wait_hours: float = 0.0


@dataclass(frozen=True)
class WalkSubtask:
    """Walk one subtask through the `task` or the `integrate` workflow to an end.

    `story_id` is the story the subtask belongs to; `subtask` its facts; `repo_dir` the repository; `run` the run it
    records into, whose id names the agent `<run_id>:<card_id>`; `agents` how its agent phases run; `commands` the
    verification commands; `card` and `parent_story` the cards its phases read, or `None`; `extra_context` more binding
    keys, none of them a key the engine owns. `stop` is the walk's only stop, or `None`. `resume_from` continues from a
    saved checkpoint instead of the first phase, or is `None`. Each command has its own `extra_context`.
    """

    workflow: Literal["task", "integrate"]
    story_id: str
    subtask: SubtaskFacts
    repo_dir: Path
    run: RunPlace
    agents: AgentSettings
    commands: tuple[str, ...] = ()
    card: Card | None = None
    parent_story: Card | None = None
    extra_context: Mapping[str, object] = field(default_factory=dict)
    stop: StopSignal | None = None
    resume_from: SavedCheckpoint | None = None
```

Create `unlit/modules/workflow/contract/results.py`:

```python
from dataclasses import dataclass

from unlit.modules.workflow.domain.published import SubtaskSummary


@dataclass(frozen=True)
class SubtaskWalked:
    """The walk ended `done`, `escalated` or `stopped`, as `summary` says."""

    summary: SubtaskSummary


@dataclass(frozen=True)
class WalkRefused:
    """The walk was refused for a wiring or workflow fault, nothing more recorded: `phase` names the phase at fault, or
    is `None`; `message` says why."""

    phase: str | None
    message: str


@dataclass(frozen=True)
class CheckpointMismatched:
    """The checkpoint to resume was saved under another digest of the workflow; nothing was run or recorded."""

    message: str


@dataclass(frozen=True)
class WalkBusy:
    """A journal write gave up; the walk's stop was triggered when it has one, and nothing more was written."""

    message: str


WalkSubtaskResult = SubtaskWalked | WalkRefused | CheckpointMismatched | WalkBusy
"""What walking one subtask answers."""
```

Write `unlit/modules/workflow/contract/__init__.py`:

```python
from unlit.modules.workflow.contract.commands import AgentSettings, WalkSubtask
from unlit.modules.workflow.contract.results import (
    CheckpointMismatched,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.published import (
    Adoption,
    Card,
    CheckpointRecord,
    HarnessAssignment,
    RunPlace,
    SavedCheckpoint,
    SubtaskFacts,
    SubtaskStatus,
    SubtaskSummary,
)

__all__ = [
    "AgentSettings",
    "WalkSubtask",
    "SubtaskWalked",
    "WalkRefused",
    "CheckpointMismatched",
    "WalkBusy",
    "WalkSubtaskResult",
    "Adoption",
    "Card",
    "CheckpointRecord",
    "HarnessAssignment",
    "RunPlace",
    "SavedCheckpoint",
    "SubtaskFacts",
    "SubtaskStatus",
    "SubtaskSummary",
]
```

- [ ] **Step 4: Run them to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_published.py tests/modules/workflow/contract/`
Expected: PASS.

- [ ] **Step 5: Write the helper and the failing use-case and service tests**

Create `tests/modules/workflow/application/helpers.py`:

```python
"""The workflow controller built over fakes for the walk-subtask use case, and the commands and checkpoints its tests
send."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.services.declared_workflows import declared, role_files
from tests.modules.workflow.application.services.worktree_answers import BASE, BRANCH, REPO, WT
from unlit.modules.workflow.application.controller import WorkflowController
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import (
    AgentSettings,
    Card,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    WalkSubtask,
)
from unlit.modules.workflow.domain.walk_plan import WalkPlan

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
STORY = "b4c2c86a"
RUN = RunPlace("run-1", Path("/d/unlit/runs/run-1"))
CARD = Card(id="e12a99f9-c597-45ac-93f4-38769e84fb36", title="Walk one subtask", status="in_progress")
TASK_DIGEST = declared().service.task().digest()
SAVED_NAME = "run-0:card-1"


@dataclass(frozen=True)
class Subtask:
    """The facts of one subtask, as a caller's record gives them."""

    card_id: str = "card-1"
    branch: str = BRANCH
    base_branch: str = BASE
    worktree_path: Path | None = Path(WT)


def a_command(**changes: object) -> WalkSubtask:
    """A `task` walk of `Subtask()` in `RUN` for `CARD`, with `changes` applied."""
    fields: dict[str, object] = {
        "workflow": "task", "story_id": STORY, "subtask": Subtask(), "repo_dir": Path(REPO), "run": RUN,
        "agents": AgentSettings("direct"), "card": CARD,
    }
    return WalkSubtask(**(fields | changes))


def a_saved(agent: dict | None = None, digest: str = TASK_DIGEST, floor=None) -> SavedCheckpoint:
    """Checkpoint #7 of run `run-0` for `card-1`, a `turn` row of the `task` workflow; its agent `agent`, by default one
    named `SAVED_NAME` whose next turn is `plan` at loop 0."""
    state = agent if agent is not None else {
        "name": SAVED_NAME, "current_turn": None, "queue": [{"kwargs": {"phase": "plan", "loop": 0}}],
    }
    return SavedCheckpoint("run-0", "card-1", 7, CheckpointRecord("task", digest, "turn", state, NOW, floor))


def echo_warnings(plan: WalkPlan) -> SubtaskSummary:
    """A clean summary carrying the warnings the service handed the engine."""
    return SubtaskSummary(warnings=list(plan.deps.warnings))


@dataclass
class Walk:
    service: WalkService
    controller: WorkflowController
    engine: FakeSubtaskEngine
    git: FakeGitPort
    files: FakeFiles


def walk_parts(
    engine: FakeSubtaskEngine | None = None, git: FakeGitPort | None = None, files: FakeFiles | None = None
) -> Walk:
    """The controller over fakes: `engine` by default answers `echo_warnings`; `git` by default answers nothing (any
    command is a test bug); `files` by default holds the folder `WT`, so a resume keeps its worktree."""
    engine = FakeSubtaskEngine(echo_warnings) if engine is None else engine
    git = FakeGitPort() if git is None else git
    files = FakeFiles(folders=[Path(WT)]) if files is None else files
    lock = FakeRepositoryLock()
    dispatch_files = FakeDispatchFiles()
    attempts = AttemptService(dispatch_files)
    gates = GateEvaluationService()
    clock = FakeClock(NOW)
    roles = role_files()
    launcher = FakeAgentLauncher(dispatch_files, [], [])
    sleeper = FakeSleeper()
    recorded = FakeRecordedRuns({})
    service = WalkService(
        engine=engine,
        workflows=declared().service,
        worktree=WorktreeService(git, files, lock, StaleBaseService(git, lock)),
        files=files,
        agent_runner=lambda settings, stop: AgentRunnerService(
            roles=roles, launcher=launcher, journal=Mock(spec=PhaseJournal), attempts=attempts, gates=gates,
            clock=clock, settings=settings, sleeper=sleeper, stop=stop, recorded=recorded,
        ),
        checkpoints=lambda run: CheckpointService(
            journal=Mock(spec=CheckpointJournal), attempts=attempts, wall_clock=clock, run=run
        ),
        steps=lambda settings: StepRunnerService(
            journal=Mock(spec=StepJournal), attempts=attempts, gates=gates, clock=clock, settings=settings
        ),
        clock=clock,
    )
    return Walk(service, WorkflowController(service), engine, git, files)
```

Create `tests/modules/workflow/application/test_walk_subtask.py`:

```python
"""Use case: walk one subtask through its workflow, refused before anything runs or handed to the engine."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import (
    CARD,
    RUN,
    SAVED_NAME,
    STORY,
    TASK_DIGEST,
    Subtask,
    a_command,
    a_saved,
    walk_parts,
)
from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BRANCH,
    LIST,
    NO_ORIGIN,
    PROBE,
    REFS,
    REPO,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.errors import EngineError, GitError, JournalBusy

ALL = ("card, card_details, parent_story_details, branch, base, base_branch, worktree, repo_dir, commands, spec_path, "
       "plan_path")
RESERVED_WORKTREE = f"extra_context supplies 'worktree', which the engine owns (reserved: {ALL})"
RESERVED_SPEC_PATH = f"extra_context supplies 'spec_path', which the engine owns (reserved: {ALL})"
ESCALATED = SubtaskSummary(status="escalated", failed_phase="plan", detail="red")
OTHER_DIGEST = "0" * 64
NO_CARD = ("phase 'plan', parameter 'plan_path': is declared as an input, but no card was supplied to expand "
           "'docs/superpowers/plans/{stem}.md' (the stem comes from the card's id and title)")
MISMATCH = f"checkpoint card-1#7 was saved under digest {OTHER_DIGEST}, but workflow 'task' has digest {TASK_DIGEST}"
LABEL = "checkpoint #7 of run run-0"
BROKEN = GitError("fatal: not a git repository", argv=list(REFS), exit_code=128)
READDED = f"{LABEL}: worktree {WT} was missing and was added again for branch '{BRANCH}'; resuming at 'plan'"
GONE = (f"{LABEL} was not resumed (worktree {WT} is missing and branch '{BRANCH}' no longer exists); starting from the "
        "first phase")
UNRECOVERABLE = (f"{LABEL} was not resumed (worktree {WT} is missing and could not be added again: GitError: {BROKEN}); "
                 "starting from the first phase")
SURVIVING = {REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE)), PROBE: NO_ORIGIN, add(WT, BRANCH): "",
             rev_list(): "1\n"}
GONE_BRANCH = {REFS: refs(BASE), LIST: porcelain((REPO, BASE)), PROBE: NO_ORIGIN, add(WT, "-b", BRANCH, BASE): "",
               rev_list(): "0\n"}
NO_TURN = {"name": SAVED_NAME, "current_turn": None, "queue": []}


def missing(answers) -> dict:
    """A worktree folder that is gone, and git answering `answers`."""
    return {"files": FakeFiles(), "git": FakeGitPort(answers)}


@pytest.mark.parametrize("given, when, then, walked, asked_git", [
    pytest.param({"engine": FakeSubtaskEngine(ESCALATED)}, {}, SubtaskWalked(ESCALATED), 1, False,
                 id="a fresh walk returns the engine's summary"),
    pytest.param({}, {"extra_context": {"worktree": "/x"}}, WalkRefused(None, RESERVED_WORKTREE), 0, False,
                 id="a reserved extra key is refused"),
    pytest.param({}, {"extra_context": {"spec_path": "docs/x.md"}}, WalkRefused(None, RESERVED_SPEC_PATH), 0, False,
                 id="a document path in the extra context is refused as reserved"),
    pytest.param({}, {"card": None}, WalkRefused("plan", NO_CARD), 0, False,
                 id="a document path input without a card is refused"),
    pytest.param({"engine": FakeSubtaskEngine(EngineError("r", phase="p"))}, {}, WalkRefused("p", "phase 'p': r"), 1, False,
                 id="an engine error is refused"),
    pytest.param({"engine": FakeSubtaskEngine(JournalBusy("busy"))}, {}, WalkBusy("busy"), 1, False,
                 id="a busy journal is busy"),
    pytest.param({}, {"resume_from": a_saved(digest=OTHER_DIGEST)}, CheckpointMismatched(MISMATCH), 0, False,
                 id="a checkpoint of another digest is refused"),
    pytest.param({}, {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(resumed_at="plan")), 1, False,
                 id="a kept resume continues at its pending phase"),
    pytest.param({"files": FakeFiles()}, {"subtask": Subtask(worktree_path=None), "resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(resumed_at="plan")), 1, False,
                 id="a resume with no worktree path is kept"),
    pytest.param(missing(SURVIVING), {"resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(warnings=[READDED], resumed_at="plan")), 1, True,
                 id="a missing worktree on a surviving branch is re-added"),
    pytest.param(missing(GONE_BRANCH), {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(warnings=[GONE])), 1, True,
                 id="a missing worktree on a gone branch starts over"),
    pytest.param(missing({REFS: BROKEN}), {"resume_from": a_saved()},
                 SubtaskWalked(SubtaskSummary(warnings=[UNRECOVERABLE])), 1, True,
                 id="an ensure that fails starts over"),
    pytest.param({"files": FakeFiles(files={Path(WT): "not a folder"}), "git": FakeGitPort({REFS: BROKEN})},
                 {"resume_from": a_saved()}, SubtaskWalked(SubtaskSummary(warnings=[UNRECOVERABLE])), 1, True,
                 id="a worktree path that is a file is ensured and its refusal starts over"),
    pytest.param({}, {"resume_from": a_saved(NO_TURN)}, SubtaskWalked(SubtaskSummary()), 1, False,
                 id="a resume with no turn left is kept with no phase to resume at"),
])
def test_walk_subtask(given, when, then, walked, asked_git):
    walk = walk_parts(**given)

    result = walk.controller.walk_subtask(a_command(**when))

    assert (result, len(walk.engine.plans), walk.git.calls != []) == (then, walked, asked_git)


def first_plan(**changes):
    walk = walk_parts()
    walk.controller.walk_subtask(a_command(**changes))
    return walk.engine.plans[0]


def test_the_plan_carries_the_binding_extra_context_and_document_paths():
    plan = first_plan(commands=("uv run pytest -q",), extra_context={"merge_tip": "abc"})

    paths = document_paths(plan.deps.workflow, CARD)
    assert set(paths) == {"spec_path", "plan_path"}
    assert dict(plan.binding) == (
        subtask_context(Subtask(), Path(REPO), ("uv run pytest -q",), card=CARD) | {"merge_tip": "abc"} | paths
    )


def test_the_plan_names_the_agent_after_the_run_and_the_card():
    plan = first_plan()

    assert (plan.agent_name, plan.saved_agent, plan.stale_name) == ("run-1:card-1", None, None)


def test_the_deps_carry_the_runs_runners_and_its_one_stop():
    stop = StopSignal()

    deps = first_plan(stop=stop).deps

    assert deps.stop is stop
    assert (type(deps.steps), type(deps.agent_runner), type(deps.checkpoints)) == (
        StepRunnerService, AgentRunnerService, CheckpointService)
    assert (deps.render is render_prompt, deps.compiled, deps.store, deps.story_id, deps.subtask) == (
        True, None, None, STORY, Subtask())
    assert (deps.workflow.name, deps.warnings, deps.adopt) == ("task", [], None)


def test_a_walk_with_no_stop_hands_the_deps_none():
    assert first_plan().deps.stop is None


def test_the_turn_allowance_comes_from_the_agent_settings():
    waiting = first_plan(agents=AgentSettings("direct", max_limit_wait_hours=1)).deps.turn_allowance

    expected = turn_allowance(RunnerSettings(story_id=STORY, card_id="card-1", run_folder=RUN.folder,
                                             launcher_mode="direct", max_limit_wait_hours=1))
    assert (waiting, expected > 0, first_plan().deps.turn_allowance) == (expected, True, 0.0)


def test_the_launcher_timeout_is_the_runs_per_phase_seconds():
    plan = first_plan(agents=AgentSettings("direct", harness_timeout=60, harness_timeouts={"plan": 90}))

    assert (plan.launcher_timeout("plan"), plan.launcher_timeout("spec")) == (90, 60)


def test_a_kept_resume_hands_the_saved_agent_and_its_floor():
    floor = Adoption("plan", 0, "run-0", 2)
    saved = a_saved(floor=floor)

    plan = first_plan(resume_from=saved)

    assert (plan.saved_agent, plan.deps.adopt, plan.stale_name) == (saved.checkpoint.agent, floor, SAVED_NAME)


def test_a_declined_resume_still_frees_the_saved_name():
    walk = walk_parts(**missing(GONE_BRANCH))

    walk.controller.walk_subtask(a_command(resume_from=a_saved(floor=Adoption("plan", 0, "run-0", 2))))

    plan = walk.engine.plans[0]
    assert (plan.saved_agent, plan.deps.adopt, plan.stale_name) == (None, None, SAVED_NAME)


def test_a_resume_names_the_new_agent_and_frees_the_saved_name():
    plan = first_plan(resume_from=a_saved())

    assert (plan.agent_name, plan.stale_name) == ("run-1:card-1", SAVED_NAME)


def test_the_integrate_workflow_is_walked_by_name():
    plan = first_plan(workflow="integrate", card=None)

    assert (plan.deps.workflow.name, "spec_path" in plan.binding) == ("integrate", False)
```

Create `tests/modules/workflow/application/services/test_walk_service.py`:

```python
"""Integration: what the walk service raises, which the controller turns into results."""

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import a_command, a_saved, walk_parts
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy


@pytest.mark.parametrize("engine, changes, raised", [
    pytest.param(None, {"extra_context": {"worktree": "/x"}}, EngineError, id="a reserved key raises an engine error"),
    pytest.param(None, {"resume_from": a_saved(digest="0" * 64)}, CheckpointMismatch,
                 id="another digest raises a checkpoint mismatch"),
    pytest.param(FakeSubtaskEngine(JournalBusy("busy")), {}, JournalBusy, id="the engine's busy journal propagates"),
])
def test_the_service_raises_what_the_controller_turns_into_results(engine, changes, raised):
    walk = walk_parts(engine=engine)

    with pytest.raises(raised):
        walk.service.walk(a_command(**changes))


def test_a_walk_returns_the_engines_summary_with_where_it_resumed():
    walk = walk_parts()

    summary = walk.service.walk(a_command(resume_from=a_saved()))

    assert (summary.status, summary.resumed_at) == ("done", "plan")
```

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_subtask.py tests/modules/workflow/application/services/test_walk_service.py`
Expected: FAIL — `ImportError: cannot import name 'WorkflowController'` (and no module `walk_service`).

- [ ] **Step 7: Write `WalkService` and the controller**

Create `unlit/modules/workflow/application/services/walk_service.py`:

```python
from collections.abc import Callable, Mapping
from functools import partial
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.dispatch import timeout_for
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.application.logic.resume import (
    checkpoint_label,
    mismatch_message,
    reserved_keys_error,
    worktree_branch_gone,
    worktree_readded,
    worktree_unrecoverable,
)
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import WalkSubtask
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import NextTurn, SavedCheckpoint
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.errors import CheckpointMismatch
from unlit.modules.workflow.domain.phases import Workflow
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan


class WalkService:
    """Prepares one subtask's walk, refusing it before anything runs, and hands it to the engine."""

    def __init__(
        self,
        *,
        engine: SubtaskEngine,
        workflows: DeclaredWorkflowsService,
        worktree: WorktreeService,
        files: Files,
        agent_runner: Callable[[RunnerSettings, StopSignal], AgentRunnerService],
        checkpoints: Callable[[RunPlace], CheckpointService],
        steps: Callable[[StepSettings], StepRunnerService],
        clock: Clock,
    ) -> None:
        self._engine = engine
        self._workflows = workflows
        self._worktree = worktree
        self._files = files
        self._agent_runner = agent_runner
        self._checkpoints = checkpoints
        self._steps = steps
        self._clock = clock

    def walk(self, cmd: WalkSubtask) -> SubtaskSummary:
        """Walk the subtask `cmd` names through its workflow and return the engine's summary, `resumed_at` set.

        Nothing is recorded, run or asked of git before the engine is called, but a resume's worktree check. The binding
        is the subtask's context, then `cmd.extra_context`, then the workflow's document paths; an extra key the engine
        owns raises `EngineError` (no phase), and so does an unresolvable document path. A resume saved under another
        digest of the workflow raises `CheckpointMismatch`. A resume whose worktree folder is missing asks git to add it
        again: a branch that survived keeps the resume, with one warning; a gone branch or an error declines it, with one
        warning, and the walk starts over; the check never raises. A kept resume continues from the saved agent with its
        floor and names its pending phase as `resumed_at` (`None` when it holds no turn); a declined one is a fresh walk.
        Either way the saved agent's name is freed before the walk. The engine's `EngineError` and `JournalBusy`
        propagate.
        """
        workflow = self._workflows.task() if cmd.workflow == "task" else self._workflows.integrate()
        binding = self._binding(cmd, workflow)
        warnings: list[str] = []
        saved_agent: Mapping[str, Any] | None = None
        adopt: Adoption | None = None
        resumed_at: str | None = None
        stale_name: str | None = None
        saved = cmd.resume_from
        if saved is not None:
            digest = workflow.digest()
            if saved.checkpoint.digest != digest:
                raise CheckpointMismatch(mismatch_message(saved, workflow.name, digest))
            stale_name = saved.checkpoint.agent["name"]
            if self._worktree_kept(cmd, saved, warnings):
                saved_agent = saved.checkpoint.agent
                adopt = saved.checkpoint.floor
                head = NextTurn.of(saved.checkpoint.agent)
                resumed_at = None if head is None else head.phase
        launcher_timeout = partial(
            timeout_for, overrides=cmd.agents.harness_timeouts, run_default=cmd.agents.harness_timeout
        )
        plan = WalkPlan(
            self._deps(cmd, workflow, warnings, adopt),
            binding,
            f"{cmd.run.run_id}:{cmd.subtask.card_id}",
            saved_agent,
            stale_name,
            launcher_timeout,
        )
        summary = self._engine.walk(plan)
        summary.resumed_at = resumed_at
        return summary

    def _binding(self, cmd: WalkSubtask, workflow: Workflow) -> dict[str, Any]:
        binding = subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)
        refused = reserved_keys_error(cmd.extra_context)
        if refused is not None:
            raise refused
        binding.update(cmd.extra_context)
        binding.update(document_paths(workflow, cmd.card))
        return binding

    def _worktree_kept(self, cmd: WalkSubtask, saved: SavedCheckpoint, warnings: list[str]) -> bool:
        subtask = cmd.subtask
        path = subtask.worktree_path
        if path is None or self._files.is_folder(path):
            return True
        label = checkpoint_label(saved)
        try:
            report = self._worktree.ensure(subtask.branch, subtask.base_branch, str(path), str(cmd.repo_dir))
        except Exception as error:
            warnings.append(worktree_unrecoverable(label, path, error))
            return False
        if not report.get("branch_existed"):
            warnings.append(worktree_branch_gone(label, path, subtask.branch))
            return False
        head = NextTurn.of(saved.checkpoint.agent)
        warnings.append(worktree_readded(label, path, subtask.branch, None if head is None else head.phase))
        return True

    def _deps(self, cmd: WalkSubtask, workflow: Workflow, warnings: list[str], adopt: Adoption | None) -> RunDeps:
        agents = cmd.agents
        settings = RunnerSettings(
            story_id=cmd.story_id,
            card_id=cmd.subtask.card_id,
            run_folder=cmd.run.folder,
            launcher_mode=agents.launcher_mode,
            harness_map=agents.harness_map,
            harness_timeout=agents.harness_timeout,
            harness_timeouts=agents.harness_timeouts,
            max_limit_wait_hours=agents.max_limit_wait_hours,
        )
        runner = self._agent_runner(settings, cmd.stop if cmd.stop is not None else StopSignal())
        return RunDeps(
            workflow,
            None,
            cmd.story_id,
            cmd.subtask,
            runner,
            self._clock.now,
            stop=cmd.stop,
            warnings=warnings,
            adopt=adopt,
            checkpoints=self._checkpoints(cmd.run),
            steps=self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run)),
            render=render_prompt,
            turn_allowance=turn_allowance(settings),
        )
```

Write `unlit/modules/workflow/application/controller.py`:

```python
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.contract import (
    CheckpointMismatched,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy


class WorkflowController:
    """The workflow module's use cases."""

    def __init__(self, walk: WalkService) -> None:
        self._walk = walk

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        """Walk one subtask through its workflow to an end.

        `SubtaskWalked` with the summary when the walk ended `done`, `escalated` or `stopped`. `WalkRefused` with the
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input): nothing more recorded.
        `CheckpointMismatched` when `cmd.resume_from` was saved under another digest of the workflow: nothing run or
        recorded. `WalkBusy` when a journal write gave up: the walk's stop triggered when it has one, nothing more
        written. A `BaseException` that is not an `Exception` propagates.
        """
        try:
            return SubtaskWalked(self._walk.walk(cmd))
        except EngineError as error:
            return WalkRefused(error.phase, str(error))
        except CheckpointMismatch as error:
            return CheckpointMismatched(str(error))
        except JournalBusy as error:
            return WalkBusy(str(error))
```

- [ ] **Step 8: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/ tests/modules/workflow/contract/ tests/modules/workflow/domain/test_published.py`
Expected: PASS. If the `a missing worktree on a surviving branch is re-added` row fails with a `LookupError` warning
(an unscripted git argv), print `walk.git.calls` and add the missing argv's answer from
`tests/modules/workflow/application/services/test_worktree_service.py`'s `an existing branch is checked out with no -b`
row (`[REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK, rev_list()]`; `LOCK`/`UNLOCK` are the lock's journal,
not git).

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: green (`xarch check --strict` prints `OK: no violations` and no `dynamic:` finding). If `xarch` refuses `contract/commands.py` importing `pathlib.Path` or `unlit.kernel.stop`, follow its
`fix:` line (the harness contract imports `pathlib.Path` and `unlit.kernel.limits`, so both are expected to pass).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/domain/published.py unlit/modules/workflow/contract/ \
  unlit/modules/workflow/application/services/walk_service.py unlit/modules/workflow/application/controller.py \
  tests/modules/workflow/application/helpers.py tests/modules/workflow/application/test_walk_subtask.py \
  tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/contract/ \
  tests/modules/workflow/domain/test_published.py
git commit -m "feat(workflow): WorkflowController.walk_subtask; WalkService binds, checks a resume and assembles RunDeps"
```

---

### Task 5: Documents — the `test_engine.md` map, the other maps, the README, two deviations

**Files:**
- Create: `docs/project/engine-test-map/test_engine.md`
- Modify: `docs/project/engine-test-map/test_engine_registry.md`, `test_checkpoint.md`, `test_compile.md`,
  `test_dispatch.md`, `test_walk.md`, `test_stop_bridge.md`, `test_integrate_workflow.md`, `README.md`
- Modify: `docs/project/engine-deviations.md` (append two sections)

**Interfaces:**
- Consumes: every test name Tasks 1-4 created; the meta-tests `tests/architecture/test_map_rows_name_real_tests.py`
  (every non-`left` row's `unlit test` cell names a test that exists; aliases are defined as `` `X` is `tests/...py` ``)
  and `tests/architecture/test_findings_name_their_closing.py` (every numbered Findings entry ends with `Closed by card
  `xxxxxxxx` (...)`, `Milestone 5.` or `None, by design.`).
- Produces: documents only.

- [ ] **Step 1: Create `docs/project/engine-test-map/test_engine.md`**

Write this file exactly (91 rows: 72 mapped, 19 `left`):

````markdown
# Test map: `am` `tests/test_engine.py`

Source: `am` at `74cc2a0`, `tests/test_engine.py`, which tests `src/agent_manager/runtime/engine.py` and, through it,
`runtime/walk.py` and `runtime/compile.py`. Card `e12a99f9`; the rows whose note names card 03.4.6.8 are card
`6215a331`'s.

## Findings

1. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) is not built: the
   use case is tested over fakes and the adapter over stubs. Milestone 5.
2. `SavedCheckpoint.kept_commands` has no caller outside tests: its caller is the resume report. Milestone 5.
3. The rows left to card 03.4.6.8 (the `task` walks over an agent registry, the clock rows, the stop matrix, the
   busy-store matrix) are not proved here. Closed by card `6215a331` (03.4.6.8).

## Where each name went

| `am` name (`am:runtime/engine.py`) | `unlit` place |
|---|---|
| `CheckpointMismatch` | `unlit/modules/workflow/domain/errors.py` |
| `pending_phase` | `NextTurn.of` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `kept_commands` | `SavedCheckpoint.kept_commands` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `store.checkpoints.Checkpoint` | `SavedCheckpoint` |
| `run_subtask`, `run_subtask_async` | `WorkflowController.walk_subtask` (`unlit/modules/workflow/application/controller.py`), through `WalkService.walk` (`unlit/modules/workflow/application/services/walk_service.py`) and `PygentsEngine.walk` (`unlit/modules/workflow/adapters/pygents_engine.py`) |
| `_worktree_kept` | `WalkService`, with the texts of `unlit/modules/workflow/application/logic/resume.py` |
| `_run`, `_collect` | `PygentsEngine` |
| `_forget` | `PygentsEngine.forget` |
| `worktree.ensure` (the injected `ensure_worktree`) | `WorktreeService.ensure` |
| `store_db.StoreBusyError` | `JournalBusy` |
| `walk._render_error` | the inline `"<class>: <text>"` |
| `context.SUBTASK`, `context.SKIPPED` | `unlit/modules/workflow/domain/context_codec.py` |

## Tests

`T` is `tests/modules/workflow/adapters/test_pygents_engine.py`; `U` is
`tests/modules/workflow/application/test_walk_subtask.py`; `C` is
`tests/modules/workflow/adapters/test_workflow_compiler.py`; `R` is
`tests/modules/workflow/application/services/test_step_runner.py`; `G` is
`tests/modules/workflow/application/services/test_gate_evaluation.py`; `B` is
`tests/modules/workflow/application/logic/test_binding.py`; `SC` is
`tests/modules/workflow/application/logic/test_subtask_context.py`; `DP` is
`tests/modules/workflow/application/logic/test_document_paths.py`; `P` is
`tests/modules/workflow/application/logic/test_prompt.py`; `RL` is
`tests/modules/workflow/application/logic/test_resume.py`; `PC` is `tests/modules/workflow/adapters/test_pool_codec.py`;
`SS` is `tests/modules/workflow/domain/test_subtask_summary.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_subtask_context_renames_the_model_fields_the_steps_ask_for:73` | moved | `SC::test_subtask_context_renames_the_record_fields_the_steps_ask_for` | |
| `test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone:89` | moved | `SC::test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone` | |
| `test_the_new_context_keys_are_reserved_against_a_same_named_phase:103` | reshaped | `SC::test_every_key_the_engine_sets_is_reserved`, `B::test_gate_values` | the reserved phase name keeps the context's value |
| `test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base:114` | moved | `SC::test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base` | |
| `test_bind_arguments_passes_only_the_parameters_the_callable_declares:122` | reshaped | `B::test_bind_arguments` | row `only declared parameters are bound` |
| `test_bind_arguments_lets_declared_args_override_the_context:136` | reshaped | `B::test_bind_arguments` | row `args overlay values` |
| `test_bind_arguments_skips_optional_parameters_nothing_supplies:151` | reshaped | `B::test_bind_arguments` | row `a default fills a missing value` |
| `test_bind_arguments_names_phase_function_and_parameter_for_a_missing_required:162` | reshaped | `B::test_bind_arguments_refuses` | row `a required parameter with no value` |
| `test_bind_arguments_refuses_an_args_key_the_callable_does_not_declare:184` | reshaped | `B::test_bind_arguments_refuses` | row `an args key the function does not take` |
| `test_bind_arguments_refuses_a_positional_only_parameter:201` | reshaped | `B::test_bind_arguments_refuses` | row `a positional-only parameter` |
| `test_bind_arguments_binds_the_merge_completed_gate_from_a_gate_table:214` | reshaped | `B::test_gate_values`, `B::test_bind_arguments` | a gate is bound from `gate_values` by name |
| `test_the_engine_can_bind_mark_validated_out_of_the_subtask_context:235` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_the_engine_can_bind_the_docs_commit_step_out_of_the_subtask_context:260` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_the_engine_can_bind_the_workflows_args_to_the_rollup_step:296` | reshaped | `B::test_bind_arguments`, `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context` | |
| `test_binding_rejects_an_args_key_the_rollup_step_does_not_take:317` | reshaped | `B::test_bind_arguments_refuses` | |
| `test_phases_run_in_document_order:401` | reshaped | `C::test_linear_flow_stores_every_result`, `T::test_a_clean_walk_ends_done_with_every_result` | |
| `test_a_phase_result_is_bound_into_a_later_phase:430` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_declared_args_reach_the_step_as_a_keyword:454` | reshaped | `B::test_bind_arguments` | row `args overlay values` |
| `test_a_step_is_called_with_only_the_parameters_it_declares:475` | reshaped | `SC::test_a_step_binds_only_its_own_parameters_out_of_the_context`, `B::test_bind_arguments` | |
| `test_every_state_edge_is_journalled_before_the_row_is_written:499` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | the journal is the `StepJournal` port |
| `test_no_attempt_row_is_written_for_a_deterministic_phase:521` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | the step runner records phases only |
| `test_a_phase_named_like_a_context_key_runs_but_never_clobbers_it:536` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed`, `B::test_gate_values` | |
| `test_a_raising_step_escalates_and_the_exception_does_not_propagate:577` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all`, `C::test_a_failed_step_escalates_with_its_detail` | |
| `test_a_binding_failure_escalates_without_calling_the_step:605` | reshaped | `R::test_an_unbindable_step_fails_before_it_is_called`, `C::test_a_failed_step_escalates_with_its_detail` | |
| `test_a_non_mapping_step_result_escalates:625` | reshaped | `R::test_a_step_returning_a_non_mapping_fails_with_the_engine_error` | |
| `test_a_failed_phase_result_is_not_offered_to_later_phases:642` | reshaped | `R::test_a_failed_outcome_carries_no_result_and_no_skip`, `C::test_best_effort_failure_is_a_warning` | |
| `test_a_passing_gate_lets_the_walk_continue:663` | reshaped | `G::test_evaluate_gates`, `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_a_warning_gate_continues_and_surfaces_the_warning:690` | reshaped | `R::test_a_warning_gate_passes_with_its_warning`, `C::test_a_gate_warning_lands_in_the_run_warnings` | |
| `test_a_failing_gate_escalates_and_stops_the_walk:715` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message`, `C::test_step_gate_verdict_escalates` | |
| `test_a_warning_before_a_failing_gate_survives_into_the_summary:746` | reshaped | `R::test_warnings_before_a_failing_gate_stay_on_the_outcome`, `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_a_gate_returning_neither_none_nor_a_mapping_escalates:784` | reshaped | `R::test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error` | |
| `test_a_gate_binds_the_phase_result_under_the_phase_name_too:806` | reshaped | `B::test_gate_values` | row `the result is under result and the phase name` |
| `test_a_truthy_when_jumps_to_skip_to:863` | reshaped | `R::test_skip_to`, `C::test_skip_to_records_skipped_phases` | |
| `test_a_falsy_when_continues_to_the_next_phase:882` | reshaped | `R::test_skip_to` | row `a false when falls through` |
| `test_a_raising_when_fails_its_phase_rather_than_not_skipping:899` | reshaped | `R::test_a_raising_predicate_is_recorded_failed` | |
| `test_a_best_effort_failure_warns_and_does_not_sink_the_subtask:937` | reshaped | `C::test_best_effort_failure_is_a_warning` | |
| `test_a_best_effort_phase_with_a_failing_gate_only_warns:983` | reshaped | `C::test_a_failed_best_effort_steps_gate_warnings_come_first` | |
| `test_a_best_effort_binding_failure_only_warns:1016` | reshaped | `C::test_best_effort_failure_is_a_warning`, `R::test_an_unbindable_step_fails_before_it_is_called` | |
| `test_a_failed_best_effort_phase_contributes_no_result:1047` | reshaped | `C::test_best_effort_failure_is_a_warning` | |
| `test_an_agent_phase_goes_to_the_injected_runner:1084` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_an_agent_phase_with_no_runner_is_a_named_engine_error:1113` | reshaped | `C::test_an_agent_phase_with_no_runner_injected_raises_an_engine_error`, `T::test_an_engine_error_propagates_and_writes_no_after_run_row` | |
| `test_the_builtin_task_document_walks_against_a_fake_registry:1128` | left | — | the whole `task` walk against a fake launcher: card 03.4.6.8 |
| `test_a_raising_step_writes_why_it_failed_into_the_journal:1251` | reshaped | `R::test_a_broken_verdict_goes_through_the_catch_all` | |
| `test_a_failing_gate_writes_its_verdict_into_the_journal:1275` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | |
| `test_a_best_effort_failure_is_journalled_with_its_reason_too:1300` | reshaped | `R::test_a_fail_verdict_is_recorded_with_its_message` | the step runner records a failure whatever `best_effort` is |
| `test_a_phase_that_succeeds_journals_no_failure_detail:1335` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_a_gate_on_a_phase_named_like_a_context_key_still_sees_the_real_value:1352` | reshaped | `B::test_gate_values` | row `a reserved phase name keeps the context's value` |
| `test_a_phase_is_timed_with_the_injected_clock:1408` | left | — | the clock over a whole walk: card 03.4.6.8 |
| `test_the_default_clock_stamps_an_aware_utc_time:1451` | left | — | the clock over a whole walk: card 03.4.6.8 |
| `test_document_paths_are_bound_from_the_writes_templates:1481` | reshaped | `DP::test_document_paths_are_expanded_from_the_writes_templates`, `U::test_the_plan_carries_the_binding_extra_context_and_document_paths` | |
| `test_a_document_path_input_with_no_writing_phase_is_a_named_error:1503` | reshaped | `DP::test_document_paths_refuses` | |
| `test_a_document_path_input_with_no_card_is_a_named_error:1527` | reshaped | `DP::test_document_paths_refuses`, `U::test_walk_subtask` | row `a document path input without a card is refused` |
| `test_a_document_with_no_path_inputs_needs_no_card:1544` | reshaped | `DP::test_only_the_declared_document_inputs_are_computed`, `U::test_the_integrate_workflow_is_walked_by_name` | |
| `test_every_document_path_input_renders_the_expanded_writes_template:1696` | reshaped | `P::test_spec_path_and_plan_path_render_as_the_path_alone` | |
| `test_implement_gets_both_paths_even_when_plan_check_skipped_spec_and_plan:1707` | reshaped | `DP::test_document_paths_are_expanded_from_the_writes_templates` | the paths are computed once for the whole subtask |
| `test_each_agent_phase_receives_exactly_the_inputs_it_declares:1727` | reshaped | `P::test_sections_follow_the_declared_inputs_order_under_a_header_each` | |
| `test_the_explore_prompt_reads_the_cards_not_the_reserved_card_key:1744` | reshaped | `P::test_card_inlines_the_full_card_as_json` | |
| `test_an_unresolvable_input_raises_out_of_the_walk_before_the_runner:1757` | reshaped | `P::test_a_context_that_cannot_supply_a_declared_input_is_refused`, `C::test_a_render_error_propagates_and_nothing_is_dispatched` | |
| `test_a_phase_named_spec_path_never_clobbers_the_document_path:1790` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed` | |
| `test_a_phase_named_card_details_never_clobbers_the_cards_the_prompt_renders:1835` | reshaped | `PC::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed` | |
| `test_a_failed_agent_phase_escalates_the_subtask_and_stops:1866` | reshaped | `C::test_agent_phase_failure_escalates`, `T::test_an_agent_failures_own_result_reaches_summary_results` | |
| `test_a_gate_failure_s_result_reaches_summary_results_for_the_failed_phase:1907` | reshaped | `T::test_an_agent_failures_own_result_reaches_summary_results` | |
| `test_an_unexpected_error_from_the_agent_runner_escalates_rather_than_crashing:1941` | reshaped | `C::test_an_unexpected_runner_error_escalates_with_the_rendered_error` | |
| `test_a_successful_agent_phase_still_advances_the_walk:1967` | reshaped | `C::test_an_agent_result_is_pooled_and_bound_into_the_next_step` | |
| `test_an_escalation_keeps_the_results_and_warnings_gathered_before_it:1987` | reshaped | `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_a_run_that_raised_leaves_its_agent_name_free_for_the_next_run:2016` | reshaped | `T::test_a_base_exception_propagates_and_writes_nothing_after`, `T::test_an_escalated_run_frees_its_agent_name` | |
| `test_a_base_exception_propagates_and_records_no_outcome:2046` | reshaped | `T::test_a_base_exception_propagates_and_writes_nothing_after` | |
| `test_extra_context_reaches_a_deterministic_phase_binding:2077` | reshaped | `U::test_the_plan_carries_the_binding_extra_context_and_document_paths` | the binding is read off the plan the engine is handed |
| `test_extra_context_may_not_redefine_a_reserved_key:2104` | reshaped | `RL::test_reserved_keys_error`, `U::test_walk_subtask` | row `a reserved extra key is refused` |
| `test_extra_context_may_not_redefine_the_base_branch_alias:2124` | reshaped | `RL::test_reserved_keys_error` | row `the base-branch alias is reserved` |
| `test_a_blocked_coder_escalates_the_subtask_at_implement_and_review_never_runs:2196` | left | — | a `task` walk over a fake launcher: card 03.4.6.8 |
| `test_a_reviewer_reporting_a_blocker_escalates_at_review_and_verify_never_runs:2268` | left | — | a `task` walk over a fake launcher: card 03.4.6.8 |
| `test_a_subtask_summary_may_report_stopped:2327` | moved | `SS::test_a_subtask_summary_may_report_stopped` | |
| `test_a_stop_requested_during_phase_three_stops_before_phase_four:2389` | left | — | the stop matrix: card 03.4.6.8; one stop is proved by `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase` |
| `test_a_stop_already_requested_runs_no_phase_at_all:2436` | left | — | the stop matrix: card 03.4.6.8 |
| `test_a_stop_before_a_deterministic_phase_leaves_it_unstarted:2469` | left | — | the stop matrix: card 03.4.6.8 |
| `test_a_stop_before_an_agent_phase_leaves_the_runner_uncalled:2506` | left | — | the stop matrix: card 03.4.6.8 |
| `test_a_stop_before_an_agent_phase_wins_over_a_missing_runner:2537` | left | — | the stop matrix: card 03.4.6.8 |
| `test_a_stop_signal_that_never_fires_changes_nothing:2567` | left | — | the stop matrix: card 03.4.6.8 |
| `test_an_escalation_during_the_stop_request_wins_over_the_stop:2615` | left | — | the stop matrix: card 03.4.6.8 |
| `test_run_one_step_calls_a_phase_models_callables_directly:2659` | reshaped | `R::test_a_clean_step_is_recorded_started_then_done` | |
| `test_run_one_step_names_a_callable_gate_by_its_function_name:2689` | reshaped | `G::test_evaluate_gates`, `R::test_a_callable_with_no_name_is_labelled_by_its_repr` | |
| `test_an_error_no_phase_handles_escalates_at_the_phase_that_was_running:2705` | reshaped | `T::test_an_error_after_a_phase_ran_escalates_at_the_running_phase` | |
| `test_a_stop_during_a_usage_limit_wait_parks_before_the_same_phase:2745` | left | — | the stop matrix: card 03.4.6.8 |
| `test_an_agent_turn_timeout_grows_by_the_runners_limit_wait_allowance:2781` | reshaped | `C::test_the_turn_allowance_grows_every_agent_turn`, `U::test_the_turn_allowance_comes_from_the_agent_settings` | |
| `test_a_busy_store_error_from_an_agent_phase_stops_the_walk_without_writing:2814` | left | — | the busy-store matrix: card 03.4.6.8; one busy row each is proved by `T::test_a_busy_journal_triggers_the_stop_and_propagates` and `T::test_a_busy_journal_with_no_stop_propagates` |
| `test_a_busy_store_error_from_a_critic_never_loops_back:2862` | left | — | the busy-store matrix: card 03.4.6.8 |
| `test_a_busy_done_record_of_a_step_stops_the_walk_without_writing:2903` | left | — | the busy-store matrix: card 03.4.6.8 |
| `test_a_busy_turn_checkpoint_stops_the_walk_without_writing:2944` | left | — | the busy-store matrix: card 03.4.6.8 |
| `test_a_busy_parked_checkpoint_stops_the_walk_without_writing:2986` | left | — | the busy-store matrix: card 03.4.6.8 |
| `test_an_ordinary_step_error_still_escalates_and_never_triggers_the_stop:3026` | left | — | the busy-store matrix: card 03.4.6.8 |

## Added

- `T::test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance`,
  `T::test_the_run_compilation_is_set_on_deps`, `T::test_an_error_outside_any_phase_escalates_at_question_mark`: the
  seed, the run's own compilation, and an error before any phase ran.
- `T::test_a_saved_agent_continues_where_it_was_saved`, `T::test_a_parked_agent_is_resumed_not_parked_again`,
  `T::test_a_parked_agent_resumed_under_a_fired_stop_parks_again_at_the_same_phase`,
  `T::test_a_saved_agent_with_no_turn_ends_done_at_once`, `T::test_a_resumed_agent_keeps_its_saved_name_and_frees_it`,
  `T::test_a_stale_registration_of_the_saved_name_is_freed`: a walk continued from a saved agent.
- `U::test_walk_subtask` (one row per result and per resume outcome), `U::test_the_plan_names_the_agent_after_the_run_and_the_card`,
  `U::test_the_deps_carry_the_runs_runners_and_its_one_stop`, `U::test_a_walk_with_no_stop_hands_the_deps_none`,
  `U::test_the_launcher_timeout_is_the_runs_per_phase_seconds`, `U::test_a_kept_resume_hands_the_saved_agent_and_its_floor`,
  `U::test_a_declined_resume_still_frees_the_saved_name`, `U::test_a_resume_names_the_new_agent_and_frees_the_saved_name`.
- `tests/modules/workflow/application/services/test_walk_service.py::test_the_service_raises_what_the_controller_turns_into_results`,
  `tests/modules/workflow/application/services/test_walk_service.py::test_a_walk_returns_the_engines_summary_with_where_it_resumed`.
- `RL::test_mismatch_message`, `RL::test_checkpoint_label`, `RL::test_worktree_warnings`: the texts of a resume.
- `tests/modules/workflow/domain/test_checkpoint.py::test_kept_commands`,
  `tests/modules/workflow/domain/test_checkpoint.py::test_kept_commands_are_a_new_list_each_call`,
  `tests/modules/workflow/domain/test_checkpoint.py::test_a_saved_checkpoint_is_frozen`,
  `tests/modules/workflow/domain/test_errors.py::test_checkpoint_mismatch_carries_its_message`,
  `tests/modules/workflow/domain/test_walk_plan.py::test_a_walk_plan_holds_what_it_was_given`,
  `tests/modules/workflow/domain/test_published.py::test_published_names_are_the_domain_values`.
- `tests/modules/workflow/application/ports/test_subtask_engine.py::test_a_walk_answers_and_records_its_plan`,
  `tests/modules/workflow/application/ports/test_subtask_engine.py::test_a_scripted_error_is_raised_and_the_plan_still_recorded`.
- `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_defaults`,
  `tests/modules/workflow/contract/test_results.py::test_walk_subtask_result_variants`,
  `tests/modules/workflow/contract/test_results.py::test_results_differ_by_any_field`.
````

Then check each mapped row: open the named `unlit` test and confirm it proves the row's behaviour. Where it does not,
replace it with the test that does (`grep -n "^def test_" <file>`), or, when no `unlit` test proves it, change the verdict
to `left` with the reason and add a numbered finding ending in its closing. Keep the counts in Step 8 in step.

- [ ] **Step 2: Rewrite `docs/project/engine-test-map/test_engine_registry.md`'s Findings, names and rows**

Replace the `## Findings` entry 1 (lines 8-9) with the single line `None: every row is proved.`; replace the row
`` | `run_subtask`, `_forget` | not yet brought over: card 03.4.6.7 (`e12a99f9`) | `` with:

```markdown
| `run_subtask`, `_forget` | `PygentsEngine.walk`, `PygentsEngine.forget` (`unlit/modules/workflow/adapters/pygents_engine.py`), reached through `WorkflowController.walk_subtask` |
```

Replace the line `` `G` is `tests/architecture/test_no_private_registry_access.py`. `` with
`` `G` is `tests/architecture/test_no_private_registry_access.py`; `T` is `tests/modules/workflow/adapters/test_pygents_engine.py`. ``
and the five `left` rows with:

```markdown
| `test_a_finished_run_frees_its_agent_name:76` | reshaped | `T::test_a_finished_run_frees_its_agent_name` | walked by `PygentsEngine.walk`, not `run_subtask` |
| `test_an_escalated_run_frees_its_agent_name:89` | reshaped | `T::test_an_escalated_run_frees_its_agent_name` | walked by `PygentsEngine.walk`, not `run_subtask` |
| `test_cleanup_of_an_agent_that_was_never_registered_does_not_raise:98` | moved | `T::test_forget_of_a_name_never_registered_does_not_raise` | |
| `test_forget_frees_a_registered_name:108` | moved | `T::test_forget_frees_a_registered_name` | |
| `test_forget_lets_other_errors_through:117` | moved | `T::test_forget_lets_other_errors_through` | |
```

- [ ] **Step 3: Update `docs/project/engine-test-map/test_checkpoint.md`**

Replace the whole `## Findings` list with:

```markdown
1. `WalkService` sets `RunDeps.checkpoints` to a `CheckpointService` over the `CheckpointJournal` it holds; composing it
   with `RunstoreJournal` and `SystemClock` is the composition root's. Milestone 5.
2. `StoreRunJournal.save_checkpoint` is tested against a `Mock(spec=DbRunStore)`; no test saves a checkpoint end to end
   through the controller into a real run database, since no process holds a run yet. Milestone 5.
```

In the `## Tests` intro paragraph, append `` `T` is `tests/modules/workflow/adapters/test_pygents_engine.py`. `` after
the definition of `D`. Replace the seven rows below (each line found by its `am` test name):

```markdown
| `test_every_turn_is_checkpointed_before_it_runs:123` | reshaped | `H::test_every_turn_is_saved_before_it_runs`, `T::test_a_clean_walk_ends_done_with_every_result` | the hook saves; the walk ends with the `done` row |
| `test_an_escalation_writes_an_escalated_row:150` | reshaped | `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_an_error_outside_a_phase_writes_an_escalated_row:201` | reshaped | `H::test_a_hook_error_propagates_out_of_the_run`, `T::test_an_error_outside_any_phase_escalates_at_question_mark` | |
| `test_before_turn_saves_every_turn_and_only_on_pause_parks:233` | reshaped | `H::test_a_pause_saves_parked_and_raises_parked_before_the_next_turn`, `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase` | the `stopped` summary names the phase from `Parked` |
| `test_an_engine_error_writes_no_after_run_row:307` | reshaped | `T::test_an_engine_error_propagates_and_writes_no_after_run_row` | |
| `test_the_turn_checkpoint_records_the_runners_derived_timeout:359` | reshaped | `T::test_the_turn_checkpoint_records_the_derived_timeout` | the launcher seconds come from `WalkPlan.launcher_timeout` |
| `test_a_runner_without_timeout_for_keeps_the_declared_timeout:381` | reshaped | `T::test_without_a_launcher_timeout_the_declared_timeout_is_saved` | |
```

- [ ] **Step 4: Update `test_compile.md`, `test_dispatch.md`, `test_walk.md`**

`docs/project/engine-test-map/test_compile.md` — replace Findings 1-3 (keep 4 and 5, renumbered 3 and 4) with:

```markdown
1. The G2 property (every derived agent turn outlives the run's launcher timeout) is proved over a workflow of the
   `task` workflow's shape built in the test, not over the real `task` workflow, which an adapter test cannot build
   (`DeclaredWorkflowsService` is `application/`); the real `task` through a derived compilation needs the adapter and
   the service together, which card 03.4.6.8's whole-subtask walk does. Closed by card `6215a331` (03.4.6.8).
2. `RunDeps.store`, `story_id` and `clock` are read by no tool. `WalkService` sets `story_id`, sets `clock` to its
   clock's `now` and `store` to `None`; the field stays for the positional order
   `tests/modules/workflow/domain/test_run_state.py::test_run_deps_binds_the_stop_signal_seventh` pins. None, by design.
```

then, in `## Where each name went`, change the `clear_cache` row's `(Finding 4)` to `(Finding 3)`, and in the
`turn_allowance(runner)` row replace the words "set by the engine" with "set by `WalkService` from
`turn_allowance(settings)`".

`docs/project/engine-test-map/test_dispatch.md` — replace Finding 2's text with:

```markdown
2. **The runner is given the run folder** (`RunnerSettings.run_folder`) and opens its attempts in
   `run_folder / card_id`; `WalkService` hands it `WalkSubtask.run.folder`, and that this is the folder `runstore`'s
   `OpenRunFolder` answers is the composition root's. Milestone 5.
```

Finding 8's text with:

```markdown
8. **The runner is given its sleeper and stop check**: `WalkService` hands the runner the `Sleeper` it holds and the
   walk's `StopSignal`, or one that never fires when the walk has none; a stop interrupting a usage-limit wait end to
   end is card 03.4.6.8's. Closed by card `6215a331` (03.4.6.8).
```

delete Finding 10 and renumber Finding 11 as 10; in the `## Where each name went` row for `AgentRunner.turn_allowance`
replace "(Finding 10)" with "(set by `WalkService`)", and in the row
`test_the_turn_allowance_covers_the_waits_and_is_zero_when_waiting_is_off:3060` replace the note "a pure rule (Finding
10)" with "a pure rule; `WalkService` sets it".

`docs/project/engine-test-map/test_walk.md` — delete Finding 1, renumber Findings 2-5 as 1-4, and renumber every
reference in the file: run

```bash
uv run python - <<'PY'
import re
from pathlib import Path
path = Path("docs/project/engine-test-map/test_walk.md")
text = path.read_text()
head, sep, rest = text.partition("## Where each name went")
rest = re.sub(r"Finding ([2-5])\b", lambda m: f"Finding {int(m.group(1)) - 1}", rest)
path.write_text(head + sep + rest)
PY
```

after editing the Findings list by hand, then `grep -n "Finding" docs/project/engine-test-map/test_walk.md` and check
each reference points at the finding it meant (`_gate_values` → 2, the `pygents` import → 1).

- [ ] **Step 5: Update `test_stop_bridge.md` and `test_integrate_workflow.md`**

`docs/project/engine-test-map/test_stop_bridge.md` — replace the row starting
`` | `test_the_walk_takes_a_stop_signal_and_no_other_stop:103` `` with:

```markdown
| `test_the_walk_takes_a_stop_signal_and_no_other_stop:103` | reshaped | `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_takes_a_stop_signal_and_no_other_stop` | the command's fields, not `run_subtask`'s signature |
```

and the `## Where each class went` row for `runtime/engine.py` with:

```markdown
| `runtime/engine.py`: `run_subtask`, `run_subtask_async`, `_run` | `WorkflowController.walk_subtask` (`WalkSubtask.stop`), `WalkService.walk`, `PygentsEngine.walk`, which registers the agent with the stop for the run (cards 03.4.6.7 and 03.4.6.8) |
```

Finding 1 stays as it is.

`docs/project/engine-test-map/test_integrate_workflow.md` — replace Finding 1 whole with:

```markdown
1. **The integrate workflow end to end is not proved**: a resolver that finishes the merge, leftover markers retried
   once with the gate's feedback, a resolved claim without a finished merge, a schema failure twice, a red suite after
   resolve, and an extra context without `merge_tip` each need a whole walk of `integrate` against a fake launcher and
   the real `pygents`. Closed by card `6215a331` (03.4.6.8).
```

and in every row of `## Tests` replace the note "needs `run_subtask` (Finding 1)" with "a whole walk of `integrate`:
card 03.4.6.8 (Finding 1)".

- [ ] **Step 6: Update `docs/project/engine-test-map/README.md`**

In `## Not yet brought over`, the source row for owner `4, workflow` (line 913): replace
`runtime/{bridge,checkpoint,context,engine,state,walk}.py` with `runtime/{bridge,checkpoint,context,state,walk}.py`.
The test-file row for owner `4` (line 974): replace
`tests/runtime/test_{bridge,cancellation,checkpoint,context,engine_registry,exactly_once,resume,state,stop_bridge,walk}.py`
with `tests/runtime/test_{bridge,cancellation,checkpoint,context,exactly_once,resume,state,stop_bridge,walk}.py`
(`tests/test_engine.py` stays). The README has no milestone-4 "files mapped" table, so nothing else changes.

- [ ] **Step 7: Append two sections to `docs/project/engine-deviations.md`**

Find the two implementing commits: `git log --format='%h %s' -n 6` (Task 3's `feat(workflow): the SubtaskEngine port
...` and Task 4's `feat(workflow): WorkflowController.walk_subtask ...`). Append, with `<task-3>` and `<task-4>` replaced
by those short hashes:

```markdown

## The walk is the workflow controller's `WalkSubtask`

- **`am`.** `run_subtask` and `run_subtask_async` take a store and raise `EngineError`, `CheckpointMismatch` and
  `StoreBusyError`; a store with no `run_id` names the agent `run:<card_id>`; a caller running an event loop awaits
  `run_subtask_async`.
- **`unlit`.** `WalkSubtask` names the workflow (`task` or `integrate`) and carries a required `RunPlace`, so the agent
  is always `<run_id>:<card_id>`; `WorkflowController.walk_subtask` answers `SubtaskWalked`, `WalkRefused`,
  `CheckpointMismatched` or `WalkBusy`. There is no async entry: `PygentsEngine.walk` runs its own `asyncio.run`, and a
  caller with a running loop calls it on a worker thread.
- **Differs from.** `am`'s `runtime/engine.py:79-256`. The `unlit` pins are the rows of
  `tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask`.
- **Commit.** `<task-4>`.
- **Milestone 5.** `runs` maps the three refusals back to the envelope errors `am` printed; the replay expects the same
  event lines.

## A resume checks its worktree before the workflow is compiled

- **`am`.** `run_subtask_async` compiles the workflow, then checks the digest and the worktree, calling an injected
  `ensure_worktree` on a worker thread.
- **`unlit`.** `WalkService` checks the digest and the worktree before the engine is asked, through `Files.is_folder`
  and `WorktreeService.ensure`; the engine compiles only what it walks. No observable difference but that a refused or
  declined resume compiles nothing.
- **Differs from.** `am`'s `runtime/engine.py:183-207,258-300`. The `unlit` pins are the resume rows of
  `tests/modules/workflow/application/test_walk_subtask.py::test_walk_subtask`.
- **Commit.** `<task-3>`, `<task-4>`.
- **Milestone 5.** The replay need expect nothing.
```

- [ ] **Step 8: Run the meta-tests and the gates**

Run: `timeout 600 uv run pytest -q tests/architecture/`
Expected: PASS (`test_every_map_row_names_a_test_that_exists`, `test_every_finding_names_what_closes_it`, the wall-clock
guard). Then count the rows of `test_engine.md`:

```bash
grep -c '^| `test_' docs/project/engine-test-map/test_engine.md
grep -c '^| `test_.*| left |' docs/project/engine-test-map/test_engine.md
```

Expected: `91` and `19`. Then `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`: green.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/ docs/project/engine-deviations.md
git commit -m "docs: map am's test_engine.py; close the engine's rows of five maps; record the walk's two deviations"
```

---

## Self-review against the spec

- §1 items 1-9: Task 1 (1-4), Task 3 (5-6), Task 4 (7-8), Task 5 (9). No `cli/`, no `bootstrap/`.
- §4.1 → Task 1; §4.2 → Task 1 (`pending_phase` stays `NextTurn.of`); §4.3 → Task 1; §4.4 → Task 3 (the callable
  answer and its port row included); §4.5 → Task 3 (steps 1-5 of the walk, `_collect`, public `forget`; the adapter
  reads neither `deps.store` nor `deps.clock`); §4.6 → Task 2 (pure texts) and Task 4 (steps 1-5); §4.7 → Task 4.
- §5.1: every row is a test of `T`, plus the Review Focus tests. §5.2: Tasks 1-2 and `test_published.py`. §5.3: every
  row of the table is a row of `U::test_walk_subtask` (`walked` and `asked_git` columns state "engine not called" and
  "no git"); every plain test is present. §5.4: Task 4.
- §6.1-§6.4: Task 5, steps 1-7.
- Deviation from the spec's text: §4.6's constructor lists the journals, attempts, gates, roles, launcher, sleeper and
  recorded runs and has `WalkService` build `AgentRunnerService`, `CheckpointService` and `StepRunnerService`; the
  architecture profile forbids a service building a `*Service` (Global Constraints), so the constructor takes the
  three factories instead. §9 item 2 calls `spec_path` "not reserved"; it is reserved (`RESERVED_CONTEXT_KEYS`),
  so the plan pins the refusal (Review Focus 2). `StubSteps`' default result is `{"from": <phase>}` instead of `{}`, so
  `results` shows each phase's own decoded value. `mismatch_message` is added to `logic/resume.py` so the service holds
  no sentence. `tests/modules/workflow/application/services/test_walk_service.py` is added because `xarch where` names it
  as the service's test.

---

## The spec

### 03.4.6.7 workflow: the engine, running one subtask

Card `e12a99f9`, story S6 (the runtime) of phase 03 milestone 4. The seventh of the story's eight cards; it follows
`5334e07d` (03.4.6.6, compile) and precedes `6215a331` (03.4.6.8, the engine's loop, resume and exactly-once).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3 to
  7 bind this card: §2 l. 35 (`runtime/... engine` is brought over, with `test_engine` 91); §3 l. 55-56 (pure rules go
  to `application/logic/` or `domain/`); §3 l. 57-65 (what touches the world is behind a port); §3 l. 66 (sequences are
  services); §3 l. 69-73 (`pygents` only in `workflow/adapters/`; the agent loop *is* pygents, so it is an adapter
  "behind a port the controller's use case calls"); §3 l. 74-75 (a port lands in the card whose code first uses it);
  §3 l. 76-78 and §8 l. 154-155 (the controller gains the use case "walk a subtask" with S6, a contract command and
  result, every failure a result variant, nothing wired into `cli/`); §6 l. 113-124 (fake harness, real `pygents`; no
  test waits on the wall clock; a defect is fixed and recorded); §7 l. 126-136 (tests reshaped; one map per `am` test
  file; findings end with their closing; seam cases replayed by the card of each step).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5 l. 112-116 (the engine
  speaks as `unlit`; no other word changes); §6 l. 121-139 (modules reach each other only through a contract; pure code,
  ports, services); §6 l. 160-161 (a split of a large file may move code, never change what it does); §7 l. 176-199
  (tests reshaped to the tier rules, the test map, no test reaches a private name).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md` (map format),
  `docs/project/engine-test-map/test_compile.md` (a model map), `docs/project/engine-deviations.md` (section style),
  `docs/superpowers/specs/03-4-6-6-workflow-5334e07d.md` (how compile reaches the run through `RunDeps`).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/engine.py` (394 lines), `tests/test_engine.py` (91 test functions),
`tests/runtime/test_engine_registry.py` (rows 1-5), `tests/runtime/test_checkpoint.py` (the rows left to this card),
`tests/runtime/test_stop_bridge.py:103`. Read them; never edit them, never import them.

#### 1. What this card delivers, and the split with card 6215a331

The card names `engine.py` lines 1-260 (`CheckpointMismatch`, `pending_phase`, `kept_commands`, `run_subtask`,
`run_subtask_async`, `_worktree_kept`) and leaves `_run`, `_collect`, `_forget` (l. 303-394) to card `6215a331`. But
`run_subtask_async` ends in `return await _run(agent, deps)` inside `try: ... finally: _forget(agent.name)`: the entry
cannot walk a subtask without the loop, and a stub loop would change what the code does (phase design §6 l. 160-161).

**Call (for the maintainer to overrule):** this card brings **all of `engine.py`'s code**, including `_run`,
`_collect` and `_forget`, with one test per branch of the loop (§5.1). Card `6215a331` keeps what its own text names
beyond the code: the rest of `tests/test_engine.py`'s rows (those marked `left` with `card 03.4.6.8` in §6.1),
`tests/runtime/test_resume.py` (36), `tests/runtime/test_exactly_once.py` (15), and the walk of a whole subtask through
`TASK` against a fake launcher and the real `pygents`. If it finds a defect in the loop it fixes it there.

In `unlit` the engine becomes:

1. **`CheckpointMismatch`**, a domain error (§4.1).
2. **`SavedCheckpoint`**, the domain value a resume continues from: `am`'s `store.checkpoints.Checkpoint` (§4.2).
3. **`kept_commands`** as `SavedCheckpoint.kept_commands()`, and the pool's two reserved item ids moved to `domain/`
   (§4.2). `pending_phase` is the existing `NextTurn.of(state)` (`domain/checkpoint.py:21`); nothing new.
4. **`WalkPlan`**, the domain value the service hands the engine port (§4.3).
5. **The port `SubtaskEngine`** (`application/ports/subtask_engine.py`), its fake `FakeSubtaskEngine` and the port
   test (§4.4).
6. **The adapter `PygentsEngine`** (`adapters/pygents_engine.py`): the agent build, seed, first turn, the loop
   (`_run`), `_collect`, `forget` (§4.5).
7. **`WalkService`** (`application/services/walk_service.py`): the binding, the reserved-key refusal, the document
   paths, the digest check, the worktree check of a resume (`_worktree_kept`), and the assembly of `RunDeps` from the
   module's services (§4.6).
8. **The workflow module's controller and contract**, created by this card (both files are empty today):
   `WorkflowController.walk_subtask(WalkSubtask) -> WalkSubtaskResult` (§4.7), with `domain/published.py`.
9. **Documents**: the new map `test_engine.md`, the findings and rows other maps left to this card, the README, two
   deviation sections (§6).

No `cli/` command and no `bootstrap/` wiring: `run`, `resume` and the composition root are milestone 5.

##### Placement (checked with `uv run xarch where`)

| Path | Part | Test (tier) |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (`CheckpointMismatch`) | `domain/` | `tests/modules/workflow/domain/test_errors.py` (unit) |
| `unlit/modules/workflow/domain/checkpoint.py` (`SavedCheckpoint`) | `domain/` | `tests/modules/workflow/domain/test_checkpoint.py` (unit) |
| `unlit/modules/workflow/domain/context_codec.py` (`SUBTASK`, `SKIPPED` moved here) | `domain/` | existing |
| `unlit/modules/workflow/domain/walk_plan.py` (new, `WalkPlan`) | `domain/` | `tests/modules/workflow/domain/test_walk_plan.py` (unit) |
| `unlit/modules/workflow/domain/published.py` (new) | `domain/` | `tests/modules/workflow/domain/test_published.py` (unit) |
| `unlit/modules/workflow/application/ports/subtask_engine.py` (new) | `application/ports/` | `tests/modules/workflow/application/ports/test_subtask_engine.py` (integration) |
| `tests/fakes/fake_subtask_engine.py` (new) | fakes | through the port test |
| `unlit/modules/workflow/adapters/pygents_engine.py` (new) | `adapters/`; `pygents` allowed | `tests/modules/workflow/adapters/test_pygents_engine.py` (unit) |
| `unlit/modules/workflow/application/logic/resume.py` (new) | `application/logic/` | `tests/modules/workflow/application/logic/test_resume.py` (unit) |
| `unlit/modules/workflow/application/services/walk_service.py` (new) | `application/services/` | through the use case test (integration) |
| `unlit/modules/workflow/application/controller.py` | controller | `tests/modules/workflow/application/test_walk_subtask.py` (integration) |
| `unlit/modules/workflow/contract/{__init__,commands,results}.py` | `contract/`; no library, no `typing.Any` | `tests/modules/workflow/contract/test_commands.py`, `test_results.py` (integration) |
| `tests/modules/workflow/application/helpers.py` (new) | test helper, not a test | builds the controller over fakes, as `tests/modules/harness/application/helpers.py` does |

The implementer runs `uv run xarch where <path>` before creating each file and follows it where it disagrees.

#### 2. Out of scope

- The rows of `tests/test_engine.py` marked `left` for `card 03.4.6.8` in §6.1 (the stop matrix, the busy-store
  matrix beyond one row, the TASK walks with an agent registry, the clock rows), `tests/runtime/test_resume.py`,
  `tests/runtime/test_exactly_once.py`, `test_stop_bridge.md`'s rows for card 03.4.6.8, and `test_cancellation.md`:
  card `6215a331`.
- The `INTEGRATE` workflow end to end over a real git conflict (`test_integrate_workflow.md`): card `6215a331` (§6.3).
- The integrate-workflow and write-and-rollup use cases of the controller: not this card's (milestone design §8
  l. 154-155); `WalkSubtask` with `workflow="integrate"` walks `INTEGRATE` but adds no merge-specific behaviour.
- Composing the controller in `bootstrap/` with `RunstoreJournal`, `SystemClock`, the harness launcher and the real git
  adapter, and the command that calls it: milestone 5.
- `am`'s `RunConfig`, `Store`, `models.SubtaskRun`: not brought; `runs` passes its own record as `SubtaskFacts`.
- The steps' seam recording: the engine brings no step (no `call` of `steps.json` names it), so no `steps_seam_*.md`.
- Any change to `WorkflowCompiler`, `CheckpointHooks`, `CheckpointService`, `StepRunnerService`, `AgentRunnerService`,
  `ThreadBridge`, `PoolCodec`'s behaviour: called as they are.

#### 3. The words

No string this card adds names `am`, `brd`, `AM_` or `am-key:`. The carried messages stay word for word (the only
`am` wording changes are none: no message of `engine.py` names `am`):

- reserved keys: `"extra_context supplies {keys}, which the engine owns (reserved: {all})"`, `{keys}` the sorted
  offending keys each `repr`'d and joined by `", "`, `{all}` `RESERVED_CONTEXT_KEYS` joined by `", "`;
- mismatch: `"checkpoint {card_id}#{seq} was saved under digest {saved}, but workflow {name!r} has digest {digest}"`;
- worktree, re-added: `"{label}: worktree {path} was missing and was added again for branch '{branch}'; resuming at
  '{phase}'"`;
- worktree, branch gone: `"{label} was not resumed (worktree {path} is missing and branch '{branch}' no longer
  exists); starting from the first phase"`;
- worktree, ensure failed: `"{label} was not resumed (worktree {path} is missing and could not be added again:
  {Class}: {text}); starting from the first phase"`;
- `{label}` is `"checkpoint #{seq} of run {run_id}"`.

#### 4. Behaviour

##### 4.1 `CheckpointMismatch` (domain error)

`class CheckpointMismatch(Exception)` in `domain/errors.py`: a checkpoint saved under another digest of the workflow
asked to resume it. `str(error)` is the message it was given. Docstring: the contract only.

##### 4.2 `SavedCheckpoint`, `kept_commands`, the reserved item ids

`SUBTASK = "subtask"` and `SKIPPED = "skipped"` move from `adapters/pool_codec.py` to `domain/context_codec.py` (same
names, same docstrings); `pool_codec.py` imports them from there, so `PoolCodec` and every existing importer of
`pool_codec.SUBTASK`/`SKIPPED` keep working unchanged.

`SavedCheckpoint` (frozen dataclass, `domain/checkpoint.py`): `run_id: str`, `card_id: str`, `seq: int`,
`checkpoint: CheckpointRecord`. Docstring: one checkpoint as the run's store holds it, the run and card it belongs to
and its sequence number.

- `kept_commands(self) -> list[str] | None`: in `checkpoint.agent["context_pool"]["items"]`, the first item whose `id`
  is `SUBTASK`; its `content["commands"]` as a new list when it is a list; `None` when there is no pool, no items, no
  such item, a content that is not a mapping, no `commands`, or `commands` that is not a list. Never raises on a
  malformed state. Reads nothing else.

`pending_phase` is not added: `NextTurn.of(record.agent)` already answers it (the turn in flight, else the queue head,
else `None`). If `xarch check --strict` lists `kept_commands` as a name only the tests use, the implementer stops and
says so (its caller is milestone 5's resume report) rather than loosening a guard.

##### 4.3 `WalkPlan` (domain value)

`WalkPlan` (frozen dataclass, `domain/walk_plan.py`): what the engine needs to walk one subtask.

- `deps: RunDeps`: the run's dependencies, every field set by the service (§4.6), `compiled` `None`.
- `binding: Mapping[str, Any]`: the seed binding table.
- `agent_name: str`: `"{run_id}:{card_id}"`.
- `saved_agent: Mapping[str, Any] | None`: the saved `Agent.to_dict()` to continue from; `None` for a fresh walk.
- `stale_name: str | None`: a name to free before the agent is built (the saved agent's `name`, also when the resume
  was declined); `None` for a fresh walk.
- `launcher_timeout: Callable[[str], float] | None`: the run's launcher seconds for an agent phase, by name.

##### 4.4 The port `SubtaskEngine`

`application/ports/subtask_engine.py`:

```python
class SubtaskEngine(Protocol):
    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk `plan.deps.workflow` for `plan.deps.subtask` to an end and return the summary. ..."""
```

Docstring contract (the adapter's §4.5, stated as the caller may rely on it): returns `done`, `escalated` or `stopped`;
raises `EngineError` (a wiring or workflow fault: nothing more recorded) and `JournalBusy` (after triggering
`plan.deps.stop` with the story id when it is set); a `BaseException` that is not an `Exception` propagates.

`tests/fakes/fake_subtask_engine.py`, `FakeSubtaskEngine(answer: SubtaskSummary | Exception | None = None)`: `walk`
appends the plan to `self.plans` and returns `answer` (a new `SubtaskSummary()` when `None`) or raises it.
Port test (`test_subtask_engine.py`, one table): by default a clean `done` summary and the plan recorded; a scripted
summary returned as is; a scripted error raised, the plan still recorded.

##### 4.5 The adapter `PygentsEngine`

`adapters/pygents_engine.py`, a class implementing `SubtaskEngine`. Importing it imports `checkpoint_hooks` (so the
hooks are registered) and `workflow_compiler`.

**`walk(plan) -> SubtaskSummary`**: `asyncio.run` of the walk below on the calling thread. A caller that runs an event
loop calls it from a worker thread (deviation, §6.4).

The walk, in order:

1. `compiled = WorkflowCompiler.compile_workflow(deps.workflow, launcher_timeout=plan.launcher_timeout)`;
   `deps.compiled = compiled`.
2. When `plan.stale_name` is set, `forget(plan.stale_name)`.
3. Fresh (`saved_agent is None`): `Agent(plan.agent_name, deps.workflow.name, [compiled.agent_phase,
   compiled.step_phase], context_pool=ContextPool(), context_queue=ContextQueue(limit=10), tags=["subtask"])`; then
   inside the `try` of step 5, `await agent.context_pool.add(PoolCodec.seed_item(plan.binding))` and `await
   agent.put(compiled.first_turn(deps.turn_allowance))`.
   Resume: `agent = Agent.from_dict(dict(plan.saved_agent))`, then `agent.resume()` (a pause restored from a `parked`
   row belongs to the stopped run); no seed, no first turn.
4. The loop (`am`'s `_run`), with `current_run` set to `deps` for its whole life and reset on every exit:
   - `deps.stop.register(agent)` when `deps.stop` is set (a signal already fired pauses it before its first turn);
   - `async for _ in agent.run(): pass`, always consumed to the end (no `break`, no `return` inside);
   - `Parked` → `_collect`; `deps.steps.stop(summary, parked.before_phase)`; no further checkpoint;
   - `Escalated` → `_collect`; when `esc.result` is not `None`, `summary.results[esc.phase] = esc.result`;
     `CheckpointHooks.save(agent, "escalated")`; `deps.steps.escalate(summary, esc.phase, esc.detail)`;
   - `EngineError` → raised as is; no checkpoint, no status;
   - `JournalBusy` → `deps.stop.trigger(deps.story_id)` when `deps.stop` is set; raised as is; nothing written;
   - any other `Exception` → `_collect`; `CheckpointHooks.save(agent, "escalated")`;
     `deps.steps.escalate(summary, deps.running or "?", f"{type(error).__name__}: {error}")`;
   - no error → `_collect`; `CheckpointHooks.save(agent, "done")`; then, after the `finally`,
     `deps.steps.record_status(summary.status)`;
   - `finally`: `deps.stop.unregister(agent)` when set; `current_run.reset(token)`. A `BaseException` passes through
     and writes nothing.
5. `try: ... finally: forget(agent.name)` around steps 3 (seeding) and 4: the name is free on every exit.

`_collect(agent, deps, summary)`: `summary.results` = every pool item but `SUBTASK` and `SKIPPED`, by id,
`ContextCodec.decode`d; `summary.skipped = list(deps.skipped)`; `summary.warnings = list(deps.warnings)`.

**`forget(name) -> None`** (public static, so its tests reach no private name): `AgentRegistry.unregister(name)` with
only `UnregisteredAgentError` suppressed; any other error propagates.

The adapter never reads `deps.store` or `deps.clock`.

##### 4.6 `WalkService`

`application/services/walk_service.py`, `WalkService.walk(cmd: WalkSubtask) -> SubtaskSummary`, raising
`EngineError`, `CheckpointMismatch`, `JournalBusy`; the controller turns them into results (§4.7).

Constructor (keyword only): `engine: SubtaskEngine`, `workflows: DeclaredWorkflowsService`, `worktree:
WorktreeService`, `files: Files`, `steps_journal: StepJournal`, `phase_journal: PhaseJournal`, `checkpoint_journal:
CheckpointJournal`, `attempts: AttemptService`, `gates: GateEvaluationService`, `clock: Clock`, `roles: RoleFiles`,
`launcher: AgentLauncher`, `sleeper: Sleeper`, `recorded: RecordedRuns`.

`walk(cmd)`, in order (nothing is recorded, run or asked of git before step 4, except the worktree check of step 3):

1. **Workflow:** `self._workflows.task()` for `"task"`, `.integrate()` for `"integrate"`.
2. **Binding** (`application/logic/resume.py` holds the pure parts):
   `subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)`; when
   `cmd.extra_context` holds any key of `RESERVED_CONTEXT_KEYS`, `EngineError` with the §3 text (no phase); else the
   extra keys are added; then `document_paths(workflow, cmd.card)` is added (its `EngineError` propagates).
   Logic function: `reserved_keys_error(extra: Mapping[str, object]) -> EngineError | None` (pure; returns the error
   to raise, never raises).
3. **Resume** (`cmd.resume_from` set; `saved = cmd.resume_from`):
   - `saved.checkpoint.digest != workflow.digest()` → `CheckpointMismatch` with the §3 text. Nothing else happens.
   - The worktree check (`am`'s `_worktree_kept`): `path = cmd.subtask.worktree_path`; `None`, or
     `files.is_folder(path)` → kept, no git, no warning. Otherwise one `worktree.ensure(subtask.branch,
     subtask.base_branch, str(path), str(cmd.repo_dir))`: an `Exception` → declined with the "could not be added
     again" warning; a report whose `branch_existed` is falsy → declined with the "no longer exists" warning; else kept
     with the "added again" warning, naming `NextTurn.of(saved.checkpoint.agent).phase`. Exactly one warning per
     non-fast outcome. Never raises. The warning texts are pure functions of `logic/resume.py`
     (`worktree_readded(...)`, `worktree_branch_gone(...)`, `worktree_unrecoverable(...)`, `checkpoint_label(saved)`).
   - Kept → `saved_agent = saved.checkpoint.agent`, `adopt = saved.checkpoint.floor`, `resumed_at =` the pending phase
     (`None` when the state holds no turn). Declined → `saved_agent = None`, `adopt = None`, `resumed_at = None`.
     Either way `stale_name = saved.checkpoint.agent["name"]`.
4. **Assembly:** `runner_settings = RunnerSettings(story_id=cmd.story_id, card_id=cmd.subtask.card_id,
   run_folder=cmd.run.folder, launcher_mode=cmd.agents.launcher_mode, harness_map=cmd.agents.harness_map,
   harness_timeout=cmd.agents.harness_timeout, harness_timeouts=cmd.agents.harness_timeouts,
   max_limit_wait_hours=cmd.agents.max_limit_wait_hours)`. `stop_check = cmd.stop` or a new `StopSignal()` that is
   never triggered. `RunDeps(workflow, None, cmd.story_id, cmd.subtask, AgentRunnerService(...runner_settings,
   stop=stop_check...), self._clock.now, stop=cmd.stop, warnings=<the warnings of step 3>, adopt=adopt,
   checkpoints=CheckpointService(journal=checkpoint_journal, attempts, wall_clock=clock, run=cmd.run),
   steps=StepRunnerService(journal=steps_journal, attempts, gates, clock, settings=StepSettings(cmd.story_id,
   cmd.subtask, cmd.run)), render=render_prompt, turn_allowance=turn_allowance(runner_settings))`.
   `launcher_timeout = lambda name: timeout_for(name, cmd.agents.harness_timeouts, cmd.agents.harness_timeout)`.
   `agent_name = f"{cmd.run.run_id}:{cmd.subtask.card_id}"`.
5. `summary = engine.walk(WalkPlan(deps, binding, agent_name, saved_agent, stale_name, launcher_timeout))`;
   `summary.resumed_at = resumed_at`; return it.

##### 4.7 Contract and controller

`contract/commands.py`:

- `AgentSettings` (frozen dataclass): `launcher_mode: str`, `harness_map: Mapping[str, HarnessAssignment] = {}`,
  `harness_timeout: float | None = None`, `harness_timeouts: Mapping[str, float] = {}`, `max_limit_wait_hours: float =
  0.0` (defaults through `field(default_factory=dict)`).
- `WalkSubtask` (frozen dataclass): `workflow: Literal["task", "integrate"]`, `story_id: str`, `subtask:
  SubtaskFacts`, `repo_dir: Path`, `run: RunPlace`, `agents: AgentSettings`, `commands: tuple[str, ...] = ()`, `card:
  Card | None = None`, `parent_story: Card | None = None`, `extra_context: Mapping[str, object] = {}`, `stop:
  StopSignal | None = None`, `resume_from: SavedCheckpoint | None = None`. `stop` is the walk's only stop.

`contract/results.py`, one union `WalkSubtaskResult`:

| Variant | When |
|---|---|
| `SubtaskWalked(summary: SubtaskSummary)` | the walk ended `done`, `escalated` or `stopped` |
| `WalkRefused(phase: str \| None, message: str)` | an `EngineError` (reserved key, document path input, missing runner, unresolvable input): nothing more recorded |
| `CheckpointMismatched(message: str)` | `CheckpointMismatch`: nothing run or recorded |
| `WalkBusy(message: str)` | `JournalBusy`: the stop was triggered when set, nothing more written |

`message` is `str(error)`. A `BaseException` that is not an `Exception` propagates.

`domain/published.py` re-exports, as `harness/domain/published.py` does (`from ... import X as X`): `Card`,
`SubtaskFacts`, `RunPlace`, `SavedCheckpoint`, `CheckpointRecord`, `Adoption`, `SubtaskSummary`, `SubtaskStatus`,
`HarnessAssignment`. `contract/__init__.py` re-exports the commands, results and published names with `__all__`.

`WorkflowController(walk: WalkService)`, `walk_subtask(cmd) -> WalkSubtaskResult`, docstring stating the four
variants. No other use case.

#### 5. Tests

No test waits on the wall clock: no `sleep`, no deadline loop. A stop is triggered from inside a step (a stub step
calls `deps.stop.trigger(story_id)`), as `am`'s `_StepStop` does (`tests/test_engine.py:2364`). Turn timeouts are
values and may be asserted. Async code runs through `PygentsEngine.walk` (its own `asyncio.run`); no `pytest-asyncio`.

**Registry isolation.** `pygents`' registries are process-wide. Every workflow a test compiles gets a unique name
(`f"engine-{next(NAMES)}"`, an `itertools.count`) and every walk a unique agent name; no test clears a registry or
reaches a private name (`tests/architecture/test_no_private_registry_access.py` holds for tests by review).

##### 5.1 `T` = `tests/modules/workflow/adapters/test_pygents_engine.py` (unit)

Stubs in the file: `StubSteps` (`run(phase, table)` answers a `StepOutcome` per phase, default `ok` with `{}`, or calls
a per-phase callable, which may raise or trigger the stop; `escalate`, `stop`, `record_status` record their calls and
mark the summary the way `StepRunnerService` does); `StubCheckpoints` (`save(deps, state, reason)` records `(reason,
state)`, can raise on the n-th call); `StubRunner` (agent phases); `render` stub. A helper builds `RunDeps` and a
`WalkPlan` over a small workflow of `Step`s and one `AgentPhase`.

| Test | Proves |
|---|---|
| `test_a_clean_walk_ends_done_with_every_result` | phases run in order; `results` holds each phase's decoded result and no `subtask`/`skipped` item; `record_status("done")` once; the last checkpoint is `done`; a `turn` checkpoint precedes each turn |
| `test_the_seed_is_the_binding_and_the_first_turn_carries_the_allowance` | the first step's table holds the binding's keys; the first saved turn's timeout is declared + `turn_allowance` for an agent first phase |
| `test_the_run_compilation_is_set_on_deps` | after the walk `deps.compiled` is the derived compilation (`launcher_timeout` set), and `current_run.get(None) is None` |
| `test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | `escalate(summary, phase, detail)`; results before it kept; warnings kept; last checkpoint `escalated`; no `record_status` beyond `escalate`'s |
| `test_an_agent_failures_own_result_reaches_summary_results` | `AgentPhaseFailed(detail, result=...)` with no `on_fail` → `summary.results[phase]` is that result |
| `test_an_error_outside_any_phase_escalates_at_question_mark` | a `turn` checkpoint write raising `RuntimeError("x")` on the first save → escalated at `"?"`, detail `"RuntimeError: x"`, an `escalated` save attempted |
| `test_an_error_after_a_phase_ran_escalates_at_the_running_phase` | the same error on the second turn's save → escalated at the first phase |
| `test_an_engine_error_propagates_and_writes_no_after_run_row` | an agent phase with `agent_runner=None` → `EngineError` raised; no `done`/`escalated` save; no status |
| `test_a_busy_journal_triggers_the_stop_and_propagates` | `JournalBusy` from a step → raised; `deps.stop.stop_requested()`; no status, no after-run save |
| `test_a_busy_journal_with_no_stop_propagates` | same with `stop=None` |
| `test_a_stop_from_inside_a_step_stops_before_the_next_phase` | `steps.stop(summary, <next phase>)`; the next phase never ran; the last save is `parked` |
| `test_a_base_exception_propagates_and_writes_nothing_after` | a `BaseException` subclass from a step → propagates; no status, no after-run save; the name is free afterwards |
| `test_a_finished_run_frees_its_agent_name` | `AgentRegistry.get(name)` raises `UnregisteredAgentError` after a `done` walk |
| `test_an_escalated_run_frees_its_agent_name` | the same after an escalated walk |
| `test_forget_of_a_name_never_registered_does_not_raise` | `forget("never-registered")` |
| `test_forget_frees_a_registered_name` | a registered `Agent`'s name is free after `forget` |
| `test_forget_lets_other_errors_through` | `monkeypatch` `AgentRegistry.unregister` to raise `RuntimeError` → it propagates |
| `test_a_saved_agent_continues_where_it_was_saved` | a `turn` state saved before phase 2 of a first walk, walked again as `saved_agent`: phase 1 does not run again, its result is in `results`, no second seed item |
| `test_a_parked_agent_is_resumed_not_parked_again` | the `parked` state of the stop test, walked with no stop: the pending phase runs and the walk ends `done` |
| `test_a_stale_registration_of_the_saved_name_is_freed` | an `Agent` registered under `stale_name` first: the walk is not refused |
| `test_the_turn_checkpoint_records_the_derived_timeout` | `launcher_timeout=lambda n: 3600.0` → the saved agent turn's timeout is `3900.0` |
| `test_without_a_launcher_timeout_the_declared_timeout_is_saved` | `launcher_timeout=None` → the declared timeout |

##### 5.2 Domain and logic (unit)

| File | Test | Proves |
|---|---|---|
| `tests/modules/workflow/domain/test_errors.py` | `test_checkpoint_mismatch_carries_its_message` | §4.1 |
| `tests/modules/workflow/domain/test_checkpoint.py` | `test_kept_commands` (one table: a seed with commands; no pool; no items; no seed; content not a mapping; no `commands`; `commands` not a list; a new list each call) | §4.2 |
| `tests/modules/workflow/domain/test_walk_plan.py` | `test_a_walk_plan_holds_what_it_was_given` | §4.3 |
| `tests/modules/workflow/domain/test_published.py` | `test_published_names_are_the_domain_values` | each re-export is the domain object |
| `tests/modules/workflow/application/logic/test_resume.py` | `test_reserved_keys_error` (table: none; one key; two keys sorted; the base-branch alias), `test_checkpoint_label`, `test_worktree_warnings` (the three texts of §3) | §4.6 steps 2-3 |
| `tests/modules/workflow/adapters/test_pool_codec.py` | existing tests unchanged, green | the constants' move |

##### 5.3 The use case: `tests/modules/workflow/application/test_walk_subtask.py` (integration)

Driven through `WorkflowController.walk_subtask` built by `tests/modules/workflow/application/helpers.py` over
`FakeSubtaskEngine`, `FakeGit`, `FakeFiles`, `FakeRepositoryLock`, `FakeRoleFiles`, `FakeAgentLauncher`,
`FakeSleeper`, `FakeRecordedRuns`, `FakeDispatchFiles`, `FakeClock`, the board/command fakes the declared workflows'
services need, and `Mock(spec=...)` for the three fire-only journal ports.

`test_walk_subtask`: one Given/When/Then table, one row per path, each with an `id`:

| id | Given | When | Then |
|---|---|---|---|
| a fresh walk returns the engine's summary | engine answers an escalated summary | `WalkSubtask("task", ...)` | `SubtaskWalked(<that summary>)`, `resumed_at is None` |
| a reserved extra key is refused | — | `extra_context={"worktree": "/x"}` | `WalkRefused(None, <exact text>)`; engine not called |
| a document path input without a card is refused | — | `card=None` | `WalkRefused(...)` with `document_paths`' message; engine not called |
| an engine error is refused | engine raises `EngineError("r", phase="p")` | — | `WalkRefused("p", "phase 'p': r")` |
| a busy journal is busy | engine raises `JournalBusy("busy")` | — | `WalkBusy("busy")` |
| a checkpoint of another digest is refused | — | `resume_from` with digest `"0"*64` | `CheckpointMismatched(<exact text>)`; engine not called; no git |
| a kept resume continues at its pending phase | worktree folder exists | `resume_from` (turn at `plan`) | `SubtaskWalked`, `resumed_at == "plan"`; no git |
| a resume with no worktree path is kept | `worktree_path=None` | `resume_from` | `resumed_at` set; no git |
| a missing worktree on a surviving branch is re-added | folder missing; branch exists | `resume_from` | `resumed_at` set; summary warnings hold the "added again" line |
| a missing worktree on a gone branch starts over | folder missing; branch gone | `resume_from` | `resumed_at is None`; "no longer exists" line |
| an ensure that fails starts over | folder missing; git raises | `resume_from` | `resumed_at is None`; "could not be added again" line |

The warnings reach the summary through `deps.warnings`, which `FakeSubtaskEngine`'s default answer does not copy, so
the helper's fake engine for these rows answers `SubtaskSummary(warnings=list(plan.deps.warnings))` (a scripted
callable answer is allowed: add `FakeSubtaskEngine(answer=callable)` taking the plan, and its port-test row).

Plain tests in the same file (what the result does not say, read off `FakeSubtaskEngine.plans[0]`):

| Test | Proves |
|---|---|
| `test_the_plan_carries_the_binding_extra_context_and_document_paths` | binding = `subtask_context(...)` + extra keys + `spec_path`/`plan_path` |
| `test_the_plan_names_the_agent_after_the_run_and_the_card` | `agent_name == "run-1:card-1"`, `saved_agent is None`, `stale_name is None` |
| `test_the_deps_carry_the_runs_runners_and_its_one_stop` | `deps.stop is cmd.stop`; `deps.steps` a `StepRunnerService`; `deps.agent_runner` an `AgentRunnerService`; `deps.checkpoints` a `CheckpointService`; `deps.render is render_prompt`; `deps.compiled is None`; `deps.story_id`, `deps.subtask` |
| `test_the_turn_allowance_comes_from_the_agent_settings` | `max_limit_wait_hours=1` → `deps.turn_allowance == turn_allowance(RunnerSettings(...))`; `0` → `0.0` |
| `test_the_launcher_timeout_is_the_runs_per_phase_seconds` | `harness_timeouts={"plan": 90}`, `harness_timeout=60` → `plan` 90, `spec` 60 |
| `test_a_kept_resume_hands_the_saved_agent_and_its_floor` | `saved_agent == record.agent`, `deps.adopt == record.floor`, `stale_name` the saved name |
| `test_a_declined_resume_still_frees_the_saved_name` | `saved_agent is None`, `deps.adopt is None`, `stale_name` the saved name |
| `test_the_integrate_workflow_is_walked_by_name` | `workflow="integrate"` → `deps.workflow.name == "integrate"` |

##### 5.4 Contract (integration)

`tests/modules/workflow/contract/test_commands.py`: `test_walk_subtask_defaults` (the defaults of §4.7, each mapping
its own) and `test_walk_subtask_takes_a_stop_signal_and_no_other_stop` (the field names of `WalkSubtask`, in order,
equal the §4.7 list: `stop` the only stop). `test_results.py`: `test_walk_subtask_result_variants` (each variant
compares by value).

#### 6. Documents

##### 6.1 `docs/project/engine-test-map/test_engine.md` (new)

`Source:` `am` at `74cc2a0`, `tests/test_engine.py`, which tests `src/agent_manager/runtime/engine.py` (and, through
it, `walk.py`, `compile.py`); card `e12a99f9`; the rows marked `card 03.4.6.8` are card `6215a331`'s, per the shared
map rule. Headings: `## Findings`, `## Where each name went`, `## Tests`, `## Added`. One row per `am` test function
(91), columns `am test | verdict | unlit test | note`, verdicts per the README. Assignment:

- **l. 73-317** (`subtask_context`, `bind_arguments`, bindings of `mark_validated`, `docs_commit`, `rollup`): already
  proved; `reshaped`/`moved` to the existing tests of `test_subtask_context.py`, `test_binding.py`,
  `test_engine_arguments.py` (and the step services' binding tests) that `test_walk.md` names for the same behaviour.
- **l. 401-1047, 1251-1352, 2659-2689** (order, binding into later phases, declared args, gates, `when`/`skip_to`,
  best effort, journal rows, `run_one_step`): `reshaped` to `test_step_runner.py` and `test_workflow_compiler.py`
  (e.g. order and later binding → `test_workflow_compiler.py::test_linear_flow_stores_every_result`; best effort →
  `::test_best_effort_failure_is_a_warning`; journal rows → `test_step_runner.py::test_a_fail_verdict_is_recorded_with_its_message`).
- **l. 1084, 1113, 1941, 1967** (agent phase to runner, no runner, unexpected runner error, advance): `reshaped` to the
  compile tests, plus `T::test_an_engine_error_propagates_and_writes_no_after_run_row` for "no runner".
- **l. 1481-1835** (document paths, inputs): `reshaped` to `test_document_paths.py`, `test_prompt.py`, and the
  use-case rows of §5.3 for "with no card"/"no writing phase".
- **l. 1866, 1907, 1987, 2016, 2046, 2705**: `T` rows of §5.1.
- **l. 2077-2124** (extra context): §5.3's binding test and `test_resume.py::test_reserved_keys_error`.
- **l. 2327**: `moved` to `tests/modules/workflow/domain/test_subtask_summary.py::test_a_subtask_summary_may_report_stopped`.
- **l. 2781**: `reshaped` to `test_workflow_compiler.py::test_the_turn_allowance_grows_every_agent_turn` and
  §5.3's `test_the_turn_allowance_comes_from_the_agent_settings`.
- **`left`, note `card 03.4.6.8`**: l. 1128 (built-in TASK against a fake registry), 1408 and 1451 (clock), 2196 and
  2268 (blocked coder / reviewer over TASK), 2389-2615 and 2745 (the stop matrix; one stop row is §5.1's, named in the
  note of l. 2389), 2814-3026 (the busy-store matrix; §5.1's two busy rows named in the note of l. 2814).

Every non-`left` row names a test that exists (meta-test). Findings (each ends with its closing):

1. The walk's real composition (`RunstoreJournal`, `SystemClock`, `HarnessLauncher`, the git adapter) is not built:
   the use case is tested over fakes and the adapter over stubs. Milestone 5.
2. `kept_commands` has no caller outside tests: its caller is the resume report. Milestone 5.
3. The rows left to card 03.4.6.8. Closed by card `6215a331` (03.4.6.8).

"Where each name went": `CheckpointMismatch` → `domain/errors.py`; `pending_phase` → `NextTurn.of`
(`domain/checkpoint.py`); `kept_commands` → `SavedCheckpoint.kept_commands`; `store_checkpoints.Checkpoint` →
`SavedCheckpoint`; `run_subtask`, `run_subtask_async` → `WorkflowController.walk_subtask` (`WalkService.walk`,
`PygentsEngine.walk`); `_worktree_kept` → `WalkService` with `logic/resume.py`'s texts; `_run`, `_collect` →
`PygentsEngine`; `_forget` → `PygentsEngine.forget`; `ensure_worktree` → `WorktreeService.ensure`;
`store_db.StoreBusyError` → `JournalBusy`; `walk._render_error` → the inline `"<class>: <text>"`; `context.SUBTASK`,
`SKIPPED` → `domain/context_codec.py`.

##### 6.2 Other maps

- `test_engine_registry.md`: rows 1-5 → `T::test_a_finished_run_frees_its_agent_name`,
  `T::test_an_escalated_run_frees_its_agent_name`, `T::test_forget_of_a_name_never_registered_does_not_raise`,
  `T::test_forget_frees_a_registered_name`, `T::test_forget_lets_other_errors_through` (`reshaped`/`moved`); Finding 1
  removed; "Where each name went" updated.
- `test_checkpoint.md`: rows l. 45-52 → §5.1 tests (done row: `T::test_a_clean_walk_ends_done_with_every_result`;
  escalated row: `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings`; error outside a phase:
  `T::test_an_error_outside_any_phase_escalates_at_question_mark`; engine error:
  `T::test_an_engine_error_propagates_and_writes_no_after_run_row`; timeouts: the two timeout tests). Finding 1
  removed. Finding 2 (a stop into `stopped` from `Parked`): row-proved by
  `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase`; the finding is removed or reworded to what card
  6215a331 still owes. Finding 3 re-pointed: `WalkService` sets `RunDeps.checkpoints`; composing it with
  `RunstoreJournal` and `SystemClock` is milestone 5's root. Milestone 5.
- `test_compile.md`: Finding 1 re-pointed (the real `TASK` through a derived compilation needs the adapter and the
  service together, which card 6215a331's whole-subtask walk does). Closed by card `6215a331` (03.4.6.8). Finding 2:
  the service sets `story_id` and `clock` (`self._clock.now`) and `store` to `None`; the field stays for the positional
  order `test_run_deps_binds_the_stop_signal_seventh` pins. None, by design. Finding 3 removed (pinned by §5.3's deps
  test and `T`).
- `test_dispatch.md`: Finding 2 re-pointed (the service hands the runner `cmd.run.folder`; that it is `runstore`'s
  `OpenRunFolder` answer is milestone 5's). Milestone 5. Finding 8 re-pointed (the service hands the runner the walk's
  `StopSignal`; a stop interrupting a usage-limit wait end to end is card 6215a331's). Closed by card `6215a331`
  (03.4.6.8). Finding 10 removed (pinned by §5.3's turn-allowance test).
- `test_walk.md`: Finding 1 removed (`WalkService` builds `StepRunnerService`).
- `test_stop_bridge.md`: row l. 27 → `reshaped`,
  `tests/modules/workflow/contract/test_commands.py::test_walk_subtask_takes_a_stop_signal_and_no_other_stop`;
  "Where each class went" names the new places.
- `test_integrate_workflow.md`: Finding 1 re-pointed. Closed by card `6215a331` (03.4.6.8). Its rows' notes keep
  `left`, now naming card 03.4.6.8.

##### 6.3 README

`docs/project/engine-test-map/README.md` "Not yet brought over": the source row drops `engine` from
`runtime/{...}`; the test-file row drops `engine_registry` from `tests/runtime/test_{...}` (`tests/test_engine.py`
stays until card 6215a331 takes its left rows). If a milestone-4 "files mapped" table exists on the card's base, it
gains `test_engine.md` (91 tests, with the left count).

##### 6.4 `docs/project/engine-deviations.md`: two sections

**"The walk is the workflow controller's `WalkSubtask`"**: `am`'s `run_subtask` /
`run_subtask_async` take a store and raise `EngineError`, `CheckpointMismatch`, `StoreBusyError`; `unlit`'s
`WalkSubtask` names the workflow, carries a required `RunPlace` (the agent name is `"{run_id}:{card_id}"`, never
`am`'s `"run:{card_id}"` fallback), answers `WalkRefused`, `CheckpointMismatched`, `WalkBusy`; there is no async
entry (`PygentsEngine.walk` runs `asyncio.run`; a caller with a loop calls it on a worker thread). Differs from
`am:runtime/engine.py:79-256`. Pins: the §5.3 rows. Milestone 5: `runs` maps the three results back to the envelope
errors `am` printed; the replay expects the same event lines.

**"A resume checks its worktree before the workflow is compiled"**: `am` compiles, then checks the digest and the
worktree on a worker thread with an injected `ensure_worktree`; `unlit` checks both in `WalkService` before the engine
is asked, through `Files.is_folder` and `WorktreeService.ensure`. No observable difference but that a refused or
declined resume compiles nothing. Differs from `am:runtime/engine.py:183-207,258-300`. Pins: the resume rows of §5.3.
Milestone 5: the replay need expect nothing.

Both: **Commit.** the implementing commit.

#### 7. Errors, summarised

| Condition | Result |
|---|---|
| reserved `extra_context` key | `WalkRefused(None, "extra_context supplies ...")`; engine not called |
| document path input unresolvable | `WalkRefused(...)` from `document_paths`; engine not called |
| resume digest differs | `CheckpointMismatched(...)`; engine not called; no git |
| worktree missing, branch gone / ensure failed | resume declined, one warning, fresh walk, saved name freed |
| `EngineError` inside the walk | `WalkRefused(phase, message)`; no after-run checkpoint, no status |
| `JournalBusy` inside the walk | stop triggered (when set); `WalkBusy(message)`; nothing more written |
| `Escalated` / other `Exception` inside the walk | `SubtaskWalked` with an `escalated` summary; `escalated` checkpoint |
| `Parked` | `SubtaskWalked` with a `stopped` summary; `parked` is the last checkpoint |
| `BaseException` | propagates; nothing more written; name freed |

#### 8. Suggested task cut for the planner

1. **Domain**: `CheckpointMismatch`, the constants' move, `SavedCheckpoint` with `kept_commands`, `WalkPlan`; §5.2's
   domain tests.
2. **Port, fake, adapter**: `SubtaskEngine`, `FakeSubtaskEngine` and its port test, `PygentsEngine`; §5.1.
3. **Logic, service, contract, controller**: `logic/resume.py`, `WalkService`, `domain/published.py`, the contract,
   `WorkflowController`, the helper; §5.2's logic and published tests, §5.3, §5.4.
4. **Documents**: §6.

Each task leaves the three gates green. Task 2's port needs a user in the same task for the dead-code guard: if the
guard refuses the port before task 3's service names it, fold tasks 2 and 3's port-naming file together (create
`walk_service.py` naming the port in task 2) rather than loosening anything.

#### 9. Review focus (inputs no row above might catch)

1. A saved agent whose name differs from `"{run_id}:{card_id}"` (a resume from an older run): the stale name is freed
   and the resumed agent keeps its saved name; the fresh-walk fallback uses the new name.
2. `extra_context` naming `spec_path`: not reserved, but overwritten by `document_paths` (am's order: extra, then
   paths); a test pins that the document path wins.
3. A `parked` checkpoint resumed while `cmd.stop` has already fired: the agent is resumed, then registered, and parks
   again before its first turn (stopped at the same phase).
4. An `escalated` checkpoint resumed (no turn): `resumed_at is None` and the walk ends at once `done`; `kept`, not
   declined.
5. A worktree path that exists but is a file: `is_folder` false, so `ensure` runs and its refusal declines the resume.
<!-- task-pipeline: validated -->
