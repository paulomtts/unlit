# 06.1.2 workflow: a step loops back to an agent phase

Card `531ed433`, the second subtask of story S1 ("The loop in the workflow", card `4dbd9e76`) of milestone M06, the
checker loop. The parent design is `docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` and its plan is
`docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`; both are read from the local branch `m06-spec`
(`git show m06-spec:<path>`). Citations below are "design §n, l. a-b" and "plan l. a-b", line numbers of those files at
`m06-spec`.

This card lets a `Step` send a gate failure back to an earlier phase, as `AgentPhase.on_fail` already does. No declared
workflow uses it yet: card 06.1.5 does (design §5.3, l. 177-180). With no `Step` that has an `on_fail`, every workflow
walks, validates and digests exactly as today.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| `Step` gains `on_fail: Goto \| None = None`, meaning what `AgentPhase.on_fail` means | design §4, l. 116 |
| It applies only when the step ran, returned its mapping, and a gate failed it; a raising step (broken checker, binding error, non-mapping result, broken gate) escalates as today | design §4, l. 118-119 |
| `StepOutcome` gains `gate_failed: bool = False`, set only for a gate's failure | design §4, l. 119-120 |
| While `loop < on_fail.max_loops`, `step_phase` queues `{"for": <on_fail.phase>, "from": <step>, "detail": <the gate's message>}` and the turn of `on_fail.phase` at `loop + 1`; otherwise `Escalated(<step>, <the gate's message>)` as today | design §4, l. 121-123 |
| `validate` refuses `max_loops < 1` and a phase that is not earlier with the agent phase's two messages, and `best_effort` with `on_fail` with `` `best_effort` and `on_fail` do not go together `` | design §4, l. 124-126 |
| A step's digest record ends with `repr(on_fail)` only when `on_fail` is not `None`; every other workflow's digest is byte for byte today's | design §4, l. 127-128 |
| `fresh_loop_after` reads a looping step as it reads a looping agent phase, as member and as the later phase that keeps an earlier one out; `step_phase` hands the next phase loop `0` after a passing step in the set | design §4, l. 129-132 |
| Nothing else of the walk changes: checkpoints before every turn, the loop travels in the turn, a resume keeps the cap | design §4, l. 134-135 |
| No checker, no difference: every digest, every walk, every event as today, each pinned by a test against a value computed before the change | design §9, l. 320-322; card |
| A step's on_fail fires on a gate's verdict only; a raising step never loops | design §11, item 7 |
| The tests and their names | design §10, l. 340-341; plan l. 59-84 |
| The engine names no checker (no `xarch` under `unlit/`); no `#` comments; docstrings state the contract only; no new file; nothing in `bootstrap/` or `tests/scenario/` | card; `CLAUDE.md` |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card; `CLAUDE.md` |

Where the card and the design differ: they agree. Neither pins the order of the three refusals; this spec does
(section 4.2).

Where the design and the code differ:

- Design §10, l. 341 puts `test_workflow_compiler.py` in the integration tier. `uv run xarch where` places
  `tests/modules/workflow/adapters/` in the **unit** tier (an adapter driven over stubs), and that file's docstring says
  "Unit". The code wins: its new tests are unit tests in that file's existing shape.
- The design does not say which turn a passing looping step that also jumps by `skip_to` hands loop `0`. "The next
  phase" (l. 130-131) is the turn the step queues, so this spec applies the reset to the `skip_to` turn too
  (section 6.3). No workflow of today or of card 06.1.5 has both on one step, so nothing observed today changes.

## 2. Files

No file is created. Each change is to an existing file; every docstring the change touches is brought up to date.

| File | Change |
|---|---|
| `unlit/modules/workflow/domain/phases.py` | `Goto`'s docstring covers a step; `Step.on_fail`, `Step.loop_back`; `fresh_loop_after`, `validate`, `digest` |
| `unlit/modules/workflow/domain/step_run.py` | `StepOutcome.gate_failed` |
| `unlit/modules/workflow/application/services/step_runner.py` | `run` sets `gate_failed` for a gate's `fail` verdict only |
| `unlit/modules/workflow/adapters/workflow_compiler.py` | `step_phase` loops back, or escalates, and resets the loop after a passing step in the set |
| `tests/modules/workflow/domain/test_phases.py` | unit tests of section 3-5 |
| `tests/modules/workflow/domain/test_step_run.py` | unit test of the new default |
| `tests/modules/workflow/application/services/test_step_runner.py` | integration tests of section 5.2 |
| `tests/modules/workflow/adapters/test_workflow_compiler.py` | unit tests of section 6 (adapter over stubs) |

## 3. `Step.on_fail` and `Step.loop_back`

- `Step` gets a last field `on_fail: Goto | None = None`, after `skip_to`. Every existing positional and keyword
  construction of `Step` still builds the same record.
- `Step.loop_back(loop: int) -> Goto | None` answers `on_fail` while `on_fail` is set and `loop < on_fail.max_loops`,
  else `None`; the same rule as `AgentPhase.loop_back`.
- `Step`'s docstring keeps the idempotence sentence and adds the contract: a gate failure goes to `on_fail` while its
  budget lasts; only a gate's verdict loops.
- `Goto`'s docstring says it sends a failed agent phase, or a step a gate failed, back to an earlier phase, at most
  `max_loops` times.

## 4. `Workflow.validate`

### 4.1 The refusals

For a `Step` whose `on_fail` is set, `validate` raises `WorkflowError(..., phase=<the step's name>)` with:

| Case | Message (exact) |
|---|---|
| `on_fail.max_loops < 1` | `Goto max_loops must be at least 1` |
| `on_fail.phase` is the step itself, a later phase, or no phase of the workflow | `Goto '<phase>' must name an earlier phase` (the name with `repr`, as the agent phase's) |
| `best_effort` is `True` | `` `best_effort` and `on_fail` do not go together `` |

The first two are the agent phase's texts verbatim (`phases.py`, the `on_fail` branch of `validate`). "Earlier" means
the same test the agent phase uses: the named phase's index is below the step's.

### 4.2 Order

Within a step, the existing `when`/`skip_to` checks come first, then `max_loops`, then "earlier", then `best_effort`.
Across phases the first fault in declared order is reported, as today. A step without `on_fail` meets no new check.

### 4.3 Docstring

`validate`'s docstring says a step's `on_fail` loops at least once back to an earlier phase and is not given with
`best_effort`.

## 5. Digest and outcome

### 5.1 `Workflow.digest`

A step's record is today's parts, `["step", name, _qual(run), repr(sorted(args.items())), *gates, str(best_effort),
_qual(when) or "-", skip_to or "-"]`, followed by `repr(on_fail)` **only when `on_fail` is not `None`**. Agent records,
the name prefix, the `\x1f` field separator and the `\x1e` record end are unchanged. The docstring says a step's record
ends with its `on_fail` only when it has one.

Consequences that tests pin:

- A workflow none of whose steps has an `on_fail` has, byte for byte, today's digest.
- Adding an `on_fail` to a step changes the digest; so does retargeting it or changing its `max_loops`.

### 5.2 `StepOutcome.gate_failed`

- `StepOutcome` gets `gate_failed: bool = False`, after `skip_to`. Its docstring: `True` only when not `ok` because a
  gate returned a failing verdict.
- `StepRunnerService.run` returns `gate_failed=True` only on the path where a gate's verdict is `fail` (the step ran,
  returned a mapping, a gate failed it). Its `detail` is the gate's message as today; the phase is recorded `failed` as
  today.
- `gate_failed` stays `False` for: a passing step; a step that raises; a binding error; a result that is not a mapping;
  an attempt folder that cannot be made; a broken gate (a gate that raises or returns a non-mapping); a raising
  predicate. Every other field of every outcome, and every journal row, is what it is today.
- `run`'s docstring states when `gate_failed` is set.

### 5.3 `fresh_loop_after`

A phase is a **looping phase** when it is a `Step` or an `AgentPhase` and its `on_fail` is set. The set holds each
looping phase unless a later looping phase's `on_fail` names it or a phase before it. A phase without `on_fail` is
never in it. A later looping phase whose `on_fail` names no phase of the workflow raises `ValueError`, as today. For a
workflow with no looping step the set is what it is today. The docstring is rewritten to say this (it today says steps
never are).

## 6. `step_phase`

### 6.1 A failed step

When the outcome is not `ok` (its warnings are added to the run's warnings first, as today):

1. If `outcome.gate_failed` and `p.loop_back(loop)` gives a `Goto`: queue the context item
   `{"for": goto.phase, "from": <step name>, "detail": outcome.detail}` (no id, as `agent_phase` queues its feedback),
   then the turn of `goto.phase` at `loop + 1` with the run's turn allowance, and end. Nothing is pooled under the
   step's name. The named phase reads the item as its `feedback` input, as it does an agent phase's.
2. Otherwise, today's branch: a step that is not `best_effort` raises `Escalated(<step name>, outcome.detail)` with no
   result; a `best_effort` step adds `best-effort phase '<name>' failed: <detail>` to the warnings and the walk goes on.

So at the cap the escalation's phase is the step and its detail is the gate's message; a step that raised escalates
even when it has an `on_fail`.

### 6.2 A passing step

Today's behavior, with one change: the loop handed to the next turn, both the `skip_to` turn and the turn of the phase
after, is `0` when the step is in `fresh_loop_after`, else `loop`.

### 6.3 Docstring

`step_phase`'s docstring says: it pools the result and queues the next turn; a gate failure with a budget left goes
back to `on_fail` with feedback; any other failure escalates, or warns when best effort.

## 7. Tests

Every test is written before the code it covers. The two marked **contract** are written and run green against today's
code before any source changes, and stay green after: they pin the milestone's first contract. Every other test fails
before its code for the stated reason (a missing field, attribute or argument, a missing refusal, an escalation where a
loop is expected), then passes.

### 7.1 `tests/modules/workflow/domain/test_phases.py` (unit: a domain record built and asked)

| Test | Proves |
|---|---|
| `test_the_digest_of_a_step_without_on_fail_is_what_it_was` (**contract**) | For `wf(Step("a", step_fn, args={"x": 1}, gates=(gate_ok,), when=other_when, skip_to="b"), Step("b", step_fn, best_effort=True), agent("c", on_fail=Goto("a")))`, `digest()` equals a sha256 built in the test from `b"t"` then, per phase, the fields joined by `"\x1f"` plus `b"\x1e"`, the qualified names spelled out as `f"{__name__}.step_fn"` and so on, the agent record ending with `repr(Goto("a"))` written as the literal `"Goto(phase='a', max_loops=1)"`. |
| `test_a_step_loops_back_while_its_loop_is_below_the_cap` | Parametrized as the agent phase's: no `on_fail` never loops (and `Step("a", step_fn).on_fail is None`); `Goto("a", 2)` at loop 0 and 1 gives the `Goto`; at loop 2 `None`. |
| `test_a_steps_on_fail_is_refused_when_it_cannot_loop` | Rows: `max_loops` 0; a later phase; itself; an unknown phase; `best_effort`. Each raises `WorkflowError` with the exact message of section 4.1 and `phase` the step's name. |
| `test_a_steps_on_fail_refusals_come_in_order` | A step with `best_effort=True` and `Goto("later", 0)` reports the `max_loops` message; with `Goto("later", 1)` the "earlier" message. A step with `when` but no `skip_to` and a bad `on_fail` reports the `when` message. |
| `test_a_step_that_loops_to_an_earlier_phase_passes` | `wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix", 2)))` validates. |
| `test_the_digest_changes_with_a_steps_on_fail` | No `on_fail` vs `Goto("a")`, `Goto("a")` vs `Goto("a", 2)`, `Goto("a")` vs `Goto("b")`: all three pairs differ. |
| `test_a_looping_step_resets_the_loop_of_what_follows` | `wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix")), agent("after")).fresh_loop_after() == {"recheck"}`. |
| `test_a_later_looping_step_keeps_an_earlier_phase_out_of_the_fresh_set` | Rows: a later step looping to before an earlier critic gives `{"recheck"}`; a later critic looping to before an earlier looping step gives the critic alone; a later step looping to no phase raises `ValueError`. |

### 7.2 `tests/modules/workflow/domain/test_step_run.py` (unit)

| Test | Proves |
|---|---|
| `test_a_step_outcome_is_not_a_gate_failure_by_default` | `StepOutcome(ok=False).gate_failed is False` and `StepOutcome(ok=True).gate_failed is False`. |

### 7.3 `tests/modules/workflow/application/services/test_step_runner.py` (integration: the service over its fakes, the rig `a_rig`)

| Test | Proves |
|---|---|
| `test_a_failing_gate_marks_the_outcome_a_gate_failure` | A gate returning `{"k": "v"}`: `ok False`, `gate_failed True`, `detail` `phase 'a' gate 'g' failed: k=v`, journal rows unchanged from today's. |
| `test_only_a_gate_verdict_marks_a_gate_failure` | Parametrized: a passing step, a raising step, a raising gate, a gate returning a non-mapping, an unbindable step, a non-mapping result, a raising predicate. Each `gate_failed is False`. |

### 7.4 `tests/modules/workflow/adapters/test_workflow_compiler.py` (unit: the adapter driven over stub runners)

`StubSteps` gains one ability: an answer that is a list is answered in turn, and a phase whose list is spent gets
`StepOutcome(ok=True, result={})`. No existing test passes a list, so none changes. A helper
`gate_fails(detail)` returns `StepOutcome(ok=False, detail=detail, gate_failed=True)`. The workflow used is
`fix_loop(max_loops)`: `AgentPhase("fix", "fixer", ("feedback",), None, timeout=DECLARED)`,
`Step("recheck", noop, on_fail=Goto("fix", max_loops))`, `AgentPhase("after", "reviewer", (), None, timeout=DECLARED)`.

| Test | Proves |
|---|---|
| `test_a_task_shaped_workflow_walks_as_before` (**contract**) | Over `task_shaped()`, two rows. The stubs never call `when`: a skip is the `skip_to` of the stub's outcome. Row "plan found": `plan_check` answers `StepOutcome(ok=True, result={}, skip_to="docs_commit")`; steps `worktree, mark_in_progress, plan_check, docs_commit, verify, mark_done`, agents `explore, implement, review`, every loop 0, skipped `spec, validate_spec, plan, validate_plan, mark_validated`. Row "no plan": `plan_check` gets the default answer (no `skip_to`) and `StubRunner` answers `validate_spec` once with an `AgentPhaseFailed`; agents `explore 0, spec 0, validate_spec 0, spec 1, validate_spec 1, plan 0, validate_plan 0, implement 0, review 0`, steps `worktree, mark_in_progress, plan_check, mark_validated, docs_commit, verify, mark_done`, all at loop 0, nothing skipped. Each row asserts the steps' and agents' `(phase, loop)` lists (the loop read from the recorded call's turn), the skipped phases and the pool ids, as literals of today's walk. |
| `test_a_steps_gate_failure_loops_back_with_feedback` | `fix_loop(2)`, `recheck` answers `[gate_fails("found 1")]`: agents `fix 0, fix 1, after 0`; steps `recheck 0, recheck 1`; the second `fix` renders with feedback `[{"for": "fix", "from": "recheck", "detail": "found 1"}]`; `recheck` is pooled once. |
| `test_a_steps_gate_failure_escalates_at_the_cap` | `fix_loop(2)`, `recheck` fails three times: `Escalated` with phase `recheck` and the third detail; agents `fix 0, fix 1, fix 2`; `after` never runs. |
| `test_a_step_that_raises_escalates_though_it_has_on_fail` | `fix_loop(2)`, `recheck` answers `StepOutcome(ok=False, detail="CheckError: broken")`: `Escalated("recheck", "CheckError: broken")`; `fix` ran once. |
| `test_the_phase_after_a_passing_looping_step_starts_at_loop_0` | The `skip_to` turn (the turn after, with no skip, is pinned by `after 0` in the loop-back test). Its own workflow: `fix`, `Step("recheck", noop, on_fail=Goto("fix", 2), when=always, skip_to="last")`, an agent phase `between`, an agent phase `last`. `recheck` answers `[gate_fails("found 1"), StepOutcome(ok=True, result={}, skip_to="last")]` (the stub's outcome, not `when`, makes the jump): `last` runs at loop 0 and `between` is skipped. |

## 8. Review focus

1. A workflow with no looping step: its digest, its fresh set and its walk must be today's to the byte and the turn
   (the two contract tests).
2. A raising step with an `on_fail`, or a broken gate: must escalate, never loop.
3. The cap: `Goto("fix", n)` lets the fixer run `n + 1` times in all, then escalates at the step, with the gate's
   message, never at the agent phase.
4. The loop the next phase gets after a passing looping step that was reached at `loop > 0`: `0`, so a later loop has
   its own full budget.
5. A step whose `on_fail` names an unknown phase: refused by `validate`, and `fresh_loop_after` raises `ValueError`
   rather than answering a wrong set.

## 9. Out of scope

- Any checker: `CheckService`, the protected paths, `CheckError` (card 06.1.3).
- The `fixer` role and its inputs (06.1.4); the checked `task` and `repair` workflows, the first declared use of
  `Step.on_fail` (06.1.5); a walk's checker settings (06.1.6).
- The profile, the run settings, Integrate, the acceptance tests (S2, S3).
- The section in `docs/project/engine-deviations.md` (card 06.3.4; design §9).
- A `Retry` on a step, an `on_fail` that fires on a raised error, a loop forward.

---

# 06.1.2 A Step Loops Back To An Agent Phase Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `Step` gets `on_fail: Goto | None`, so a gate failure sends the walk back to an earlier phase with
feedback, exactly as `AgentPhase.on_fail` does, while every workflow without such a step walks, validates and digests
byte for byte as today.

**Architecture:** The record (`Step.on_fail`, `Step.loop_back`) and its pure checks (`validate`, `digest`,
`fresh_loop_after`) live in `unlit/modules/workflow/domain/phases.py`. The step runner tells a gate's verdict apart from
every other failure with a new `StepOutcome.gate_failed`. The compiled `step_phase` tool reads both: it loops back on
`gate_failed` while the budget lasts, else escalates as today, and hands loop `0` on after a passing looping step.

**Tech Stack:** Python 3.13, dataclasses, `pygents` (turns, context pool and queue), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/06-1-2-workflow-a-step-531ed433.md` (prepended above, in full).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green at the end of every task.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- No new file. Nothing in `bootstrap/` or `tests/scenario/` changes. No `xarch` named under `unlit/`.
- Never loosen the profile, a guard, a gate or an existing test; no existing test is edited except
  `StubSteps` in `tests/modules/workflow/adapters/test_workflow_compiler.py`, which gains the list ability (section 7.4).
- Line length 140 (`ruff.toml`).
- Messages exact: `Goto max_loops must be at least 1`, `Goto '<phase>' must name an earlier phase`,
  `` `best_effort` and `on_fail` do not go together ``; `WorkflowError` renders them as `phase '<step>': <message>`.
- Loop-back feedback item: `{"for": <on_fail.phase>, "from": <step name>, "detail": <the gate's message>}`, no id.
- Stop a stuck test with `timeout 600 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A workflow with no looping step keeps its digest, its fresh set and its walk to the byte and the turn: pinned by
   the two contract tests of Task 1, which are green before any source change.
2. A raising step, or a broken gate (raising, or returning a non-mapping), on a step with `on_fail` must escalate,
   never loop: Task 2 pins `gate_failed is False` for every non-verdict failure, the attempt folder that cannot be made
   included; Task 4 pins the escalation through the walk (`test_a_step_that_raises_escalates_though_it_has_on_fail`).
3. The cap: `Goto("fix", n)` runs the fixer `n + 1` times and escalates at the step with the gate's last message, never
   at the agent phase: Task 4, `test_a_steps_gate_failure_escalates_at_the_cap`.
4. A passing looping step reached at `loop > 0` hands `0` on, both to the phase after (Task 4, `after 0` in the
   loop-back test) and to its `skip_to` turn (Task 4, `test_the_phase_after_a_passing_looping_step_starts_at_loop_0`).
5. A step whose `on_fail` names an unknown phase, or is `best_effort`: refused by `validate` (Task 3,
   `test_a_steps_on_fail_is_refused_when_it_cannot_loop`), and `fresh_loop_after` raises `ValueError` rather than
   answering a wrong set (Task 3, `test_a_later_looping_step_keeps_an_earlier_phase_out_of_the_fresh_set`).

## File Structure

| File | Responsibility in this card |
|---|---|
| `unlit/modules/workflow/domain/phases.py` | `Goto` docstring; `Step.on_fail`, `Step.loop_back`; `fresh_loop_after`, `validate`, `digest` |
| `unlit/modules/workflow/domain/step_run.py` | `StepOutcome.gate_failed` |
| `unlit/modules/workflow/application/services/step_runner.py` | `run` sets `gate_failed` on a gate's `fail` verdict only |
| `unlit/modules/workflow/adapters/workflow_compiler.py` | `step_phase` loops back or escalates; loop `0` after a passing looping step |
| `tests/modules/workflow/domain/test_phases.py` | contract digest test; unit tests of `Step.on_fail` |
| `tests/modules/workflow/domain/test_step_run.py` | unit test of the `gate_failed` default |
| `tests/modules/workflow/application/services/test_step_runner.py` | integration tests of `gate_failed` |
| `tests/modules/workflow/adapters/test_workflow_compiler.py` | contract walk test; unit tests of `step_phase` |

## Commit trailer

Every commit of this card carries the `Plan-Hash` trailer of the `docs:` commit that added this plan. Each commit step
below reads it first:

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-2-workflow-a-step-531ed433.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
```

If `test -n "$HASH"` fails, stop and report: the plan was not committed by the workflow's `docs_commit` step.

---

### Task 1: The two contract tests, green against today's code

These pin "no checker, no difference" before anything changes. They are written and run **green now**, and must stay
green after every later task unchanged.

**Files:**
- Modify: `tests/modules/workflow/domain/test_phases.py` (imports at lines 1-9; append the test at the end)
- Modify: `tests/modules/workflow/adapters/test_workflow_compiler.py` (append the test at the end)

**Interfaces:**
- Consumes: today's `Workflow.digest()`; the test file's existing helpers `wf`, `agent`, `step_fn`, `gate_ok`,
  `other_when` (test_phases.py) and `task_shaped`, `a_run`, `walk`, `StubSteps`, `StubRunner`, `failed`, `loops`,
  `pool_ids` (test_workflow_compiler.py).
- Produces: nothing new for later tasks.

- [ ] **Step 1: Write the digest contract test**

In `tests/modules/workflow/domain/test_phases.py`, change the import block at the top to:

```python
import dataclasses
import hashlib
from datetime import timedelta

import pytest
from pydantic import BaseModel

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN, AgentPhase, Goto, Retry, Step, Workflow
```

Append at the end of the file:

```python
def test_the_digest_of_a_step_without_on_fail_is_what_it_was():
    workflow = wf(
        Step("a", step_fn, args={"x": 1}, gates=(gate_ok,), when=other_when, skip_to="b"),
        Step("b", step_fn, best_effort=True),
        agent("c", on_fail=Goto("a")),
    )
    records = [
        ["step", "a", f"{__name__}.step_fn", "[('x', 1)]", f"{__name__}.gate_ok", "False", f"{__name__}.other_when", "b"],
        ["step", "b", f"{__name__}.step_fn", "[]", "True", "-", "-"],
        ["agent", "c", "explorer", "card", "-", "None", "-", str(timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN),
         "Goto(phase='a', max_loops=1)"],
    ]
    expected = hashlib.sha256(b"t")
    for record in records:
        expected.update("\x1f".join(record).encode() + b"\x1e")

    assert workflow.digest() == expected.hexdigest()
```

- [ ] **Step 2: Write the walk contract test**

Append at the end of `tests/modules/workflow/adapters/test_workflow_compiler.py`:

```python
@pytest.mark.parametrize("plan_found, step_loops, agent_loops, skipped, pooled", [
    pytest.param(
        True,
        [("worktree", 0), ("mark_in_progress", 0), ("plan_check", 0), ("docs_commit", 0), ("verify", 0),
         ("mark_done", 0)],
        [("explore", 0), ("implement", 0), ("review", 0)],
        ["spec", "validate_spec", "plan", "validate_plan", "mark_validated"],
        ["subtask", "worktree", "explore", "mark_in_progress", "plan_check", "docs_commit", "implement", "review",
         "verify", "mark_done"],
        id="plan found",
    ),
    pytest.param(
        False,
        [("worktree", 0), ("mark_in_progress", 0), ("plan_check", 0), ("mark_validated", 0), ("docs_commit", 0),
         ("verify", 0), ("mark_done", 0)],
        [("explore", 0), ("spec", 0), ("validate_spec", 0), ("spec", 1), ("validate_spec", 1), ("plan", 0),
         ("validate_plan", 0), ("implement", 0), ("review", 0)],
        [],
        ["subtask", "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan",
         "validate_plan", "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"],
        id="no plan",
    ),
])
def test_a_task_shaped_workflow_walks_as_before(plan_found, step_loops, agent_loops, skipped, pooled):
    steps = StubSteps(answers={"plan_check": StepOutcome(ok=True, result={}, skip_to="docs_commit")} if plan_found else {})
    runner = StubRunner(answers={} if plan_found else {"validate_spec": [failed("validate_spec", "validate_spec blocks")]})
    deps = a_run(task_shaped(), steps=steps, agent_runner=runner)

    agent = walk(deps)

    assert loops(deps.steps) == step_loops
    assert loops(deps.agent_runner) == agent_loops
    assert deps.skipped == skipped
    assert pool_ids(agent) == pooled
```

(`answers` is built inside the test, not in the parameters, because `StubRunner` pops from its lists: a shared list
would be spent by the first run.)

- [ ] **Step 3: Run both tests; they pass against today's code**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_phases.py::test_the_digest_of_a_step_without_on_fail_is_what_it_was "tests/modules/workflow/adapters/test_workflow_compiler.py::test_a_task_shaped_workflow_walks_as_before"`
Expected: `3 passed`. If one fails, the literal is wrong, not the code: no source file has changed yet. Fix the literal
only by re-reading today's code (`phases.py` `digest`, the `task_shaped` workflow), never by changing source.

- [ ] **Step 4: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-2-workflow-a-step-531ed433.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add tests/modules/workflow/domain/test_phases.py tests/modules/workflow/adapters/test_workflow_compiler.py
git commit -m "workflow: pin today's step digest and task walk before a step can loop" -m "Plan-Hash: $HASH"
```

---

### Task 2: `StepOutcome.gate_failed`, set by the step runner for a gate's verdict only

**Files:**
- Modify: `unlit/modules/workflow/domain/step_run.py:38-50` (`StepOutcome`)
- Modify: `unlit/modules/workflow/application/services/step_runner.py:40-78` (`run`, its docstring and the failing-gate
  return)
- Test: `tests/modules/workflow/domain/test_step_run.py`
- Test: `tests/modules/workflow/application/services/test_step_runner.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `StepOutcome(ok: bool, result: Any = None, detail: str | None = None, warnings: list[str] = [],
  skip_to: str | None = None, gate_failed: bool = False)`; `StepRunnerService.run(phase, table) -> StepOutcome` returns
  `gate_failed=True` only when a gate's verdict is `fail`. Task 4 reads `outcome.gate_failed`.

- [ ] **Step 1: Write the failing domain test**

Append to `tests/modules/workflow/domain/test_step_run.py`:

```python
def test_a_step_outcome_is_not_a_gate_failure_by_default():
    assert StepOutcome(ok=False).gate_failed is False
    assert StepOutcome(ok=True).gate_failed is False
```

- [ ] **Step 2: Write the failing service tests**

Append to `tests/modules/workflow/application/services/test_step_runner.py`:

```python
def test_a_failing_gate_marks_the_outcome_a_gate_failure():
    def g(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.gate_failed, outcome.detail) == (False, True, "phase 'a' gate 'g' failed: k=v")
    assert phase_rows(rig.journal) == [("a", "started", None), ("a", "failed", "phase 'a' gate 'g' failed: k=v")]


def raising_step():
    raise RuntimeError("boom")


def raising_gate(result):
    raise ValueError("gate blew up")


def chatty_gate(result):
    return 3


def unbindable_step(missing):
    return {}


def listing_step():
    return []


def raising_when(result):
    raise RuntimeError("x")


@pytest.mark.parametrize("phase, files, ok", [
    pytest.param(Step("a", lambda: {}), None, True, id="a passing step"),
    pytest.param(Step("a", raising_step), None, False, id="a raising step"),
    pytest.param(Step("a", lambda: {}, gates=(raising_gate,)), None, False, id="a raising gate"),
    pytest.param(Step("a", lambda: {}, gates=(chatty_gate,)), None, False, id="a gate returning a non-mapping"),
    pytest.param(Step("a", unbindable_step), None, False, id="an unbindable step"),
    pytest.param(Step("a", listing_step), None, False, id="a non-mapping result"),
    pytest.param(Step("a", lambda: {}, when=raising_when, skip_to="c"), None, False, id="a raising predicate"),
    pytest.param(Step("a", logging_step([])), {attempt(1, "a"): b"in the way"}, False,
                 id="an attempt folder that cannot be made"),
])
def test_only_a_gate_verdict_marks_a_gate_failure(phase, files, ok):
    outcome = a_rig(files=files).runner.run(phase, {})
    assert (outcome.ok, outcome.gate_failed) == (ok, False)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/services/test_step_runner.py`
Expected: FAIL, each new test with `AttributeError: 'StepOutcome' object has no attribute 'gate_failed'`; every
existing test still passes.

- [ ] **Step 4: Add the field**

In `unlit/modules/workflow/domain/step_run.py`, replace the `StepOutcome` class with:

```python
@dataclass(frozen=True)
class StepOutcome:
    """One deterministic phase's verdict, already recorded.

    `result` and `skip_to` are set only when `ok`; `detail` only when not `ok`. `warnings` are the gate warnings of
    this run of the phase, kept on failure too; each outcome has its own list. `gate_failed` is `True` only when the
    outcome is not `ok` because a gate returned a failing verdict.
    """

    ok: bool
    result: Any = None
    detail: str | None = None
    warnings: list[str] = field(default_factory=list)
    skip_to: str | None = None
    gate_failed: bool = False
```

- [ ] **Step 5: Set it on the failing-gate path**

In `unlit/modules/workflow/application/services/step_runner.py`, in `run`, replace

```python
        if failure is not None:
            self._record(phase, "failed", started_at, self._clock.now(), failure)
            return StepOutcome(ok=False, detail=failure, warnings=warnings)
```

with

```python
        if failure is not None:
            self._record(phase, "failed", started_at, self._clock.now(), failure)
            return StepOutcome(ok=False, detail=failure, warnings=warnings, gate_failed=True)
```

and in its docstring replace the whole second paragraph (from `The step must return a mapping;` to the closing
`"""`, exclusive) with this text, which adds only the clause `, and its outcome alone has `gate_failed` set` after
`A failing gate records `failed` with its message` and re-wraps the lines:

```
        The step must return a mapping; its gates are then run over `table` with the result under `result` and the
        phase's name. When the gates pass and both `when` and `skip_to` are set, `when` is bound the same way and called:
        a truthy answer gives `skip_to`. A passing phase is recorded `done` and returns `ok` with the result, the gate
        warnings and `skip_to`. A failing gate records `failed` with its message, and its outcome alone has `gate_failed`
        set. Any other `Exception` (a binding error, a non-mapping result, an attempt folder that cannot be made, the
        step's own error, a broken gate's error, the predicate's error) records `failed` with `"<class>: <text>"`. A
        failed outcome carries `detail` and the warnings gathered before the failure. A `JournalBusy` raised by the step,
        a gate or the predicate, and a `BaseException` that is not an `Exception`, propagate with nothing more recorded;
        so does an error of the `done` or `failed` write. When `cancelled` (the constructor's) answers `True`,
        `WalkCancelled` is raised instead of any write, so a step abandoned by its caller records nothing more. The clock
        is read when the phase starts and when it ends. Whether a failure stops the walk is the caller's to decide.
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/services/test_step_runner.py`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the Task 1 contract tests included).

- [ ] **Step 8: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-2-workflow-a-step-531ed433.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/domain/step_run.py unlit/modules/workflow/application/services/step_runner.py \
  tests/modules/workflow/domain/test_step_run.py tests/modules/workflow/application/services/test_step_runner.py
git commit -m "workflow: a step outcome says when a gate's verdict failed it" -m "Plan-Hash: $HASH"
```

---

### Task 3: `Step.on_fail` in the domain: the record, `validate`, `digest`, `fresh_loop_after`

**Files:**
- Modify: `unlit/modules/workflow/domain/phases.py` (`Goto` l. 21-26, `Step` l. 37-47, `fresh_loop_after` l. 109-126,
  `validate` l. 128-172, `digest` l. 174-191)
- Test: `tests/modules/workflow/domain/test_phases.py`

**Interfaces:**
- Consumes: nothing from Task 2.
- Produces: `Step(name, run, args={}, gates=(), best_effort=False, when=None, skip_to=None, on_fail: Goto | None = None)`;
  `Step.loop_back(loop: int) -> Goto | None`; `Workflow.fresh_loop_after() -> frozenset[str]` holding looping steps
  too. Task 4 calls `p.loop_back(loop)` on a `Step` and reads `fresh_loop_after()`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/domain/test_phases.py`:

```python
@pytest.mark.parametrize("on_fail, loop, loops", [
    pytest.param(None, 0, False, id="no on_fail never loops"),
    pytest.param(Goto("a", max_loops=2), 0, True, id="first loop"),
    pytest.param(Goto("a", max_loops=2), 1, True, id="last loop of the budget"),
    pytest.param(Goto("a", max_loops=2), 2, False, id="budget spent"),
])
def test_a_step_loops_back_while_its_loop_is_below_the_cap(on_fail, loop, loops):
    assert Step("a", step_fn).on_fail is None
    assert Step("b", step_fn, on_fail=on_fail).loop_back(loop) is (on_fail if loops else None)


@pytest.mark.parametrize("phases, message", [
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("fix", 0))), "Goto max_loops must be at least 1",
                 id="zero loops"),
    pytest.param((Step("s", step_fn, on_fail=Goto("later")), agent("later")), "Goto 'later' must name an earlier phase",
                 id="a later phase"),
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("s"))), "Goto 's' must name an earlier phase",
                 id="itself"),
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("nowhere"))), "Goto 'nowhere' must name an earlier phase",
                 id="an unknown phase"),
    pytest.param((agent("fix"), Step("s", step_fn, best_effort=True, on_fail=Goto("fix"))),
                 "`best_effort` and `on_fail` do not go together", id="best effort"),
])
def test_a_steps_on_fail_is_refused_when_it_cannot_loop(phases, message):
    with pytest.raises(WorkflowError) as info:
        check(wf(*phases))
    assert (str(info.value), info.value.phase) == (f"phase 's': {message}", "s")


@pytest.mark.parametrize("phases, message", [
    pytest.param((Step("s", step_fn, best_effort=True, on_fail=Goto("later", 0)), agent("later")),
                 "Goto max_loops must be at least 1", id="max_loops before earlier and best_effort"),
    pytest.param((Step("s", step_fn, best_effort=True, on_fail=Goto("later", 1)), agent("later")),
                 "Goto 'later' must name an earlier phase", id="earlier before best_effort"),
    pytest.param((Step("s", step_fn, when=other_when, on_fail=Goto("nowhere", 0)), agent("later")),
                 "`when` and `skip_to` must be given together", id="when and skip_to before on_fail"),
])
def test_a_steps_on_fail_refusals_come_in_order(phases, message):
    with pytest.raises(WorkflowError) as info:
        check(wf(*phases))
    assert (str(info.value), info.value.phase) == (f"phase 's': {message}", "s")


def test_a_step_that_loops_to_an_earlier_phase_passes():
    check(wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix", 2))))


def test_the_digest_changes_with_a_steps_on_fail():
    def looping(on_fail):
        return wf(agent("a"), agent("b"), Step("s", step_fn, on_fail=on_fail))

    assert looping(None).digest() != looping(Goto("a")).digest()
    assert looping(Goto("a")).digest() != looping(Goto("a", 2)).digest()
    assert looping(Goto("a")).digest() != looping(Goto("b")).digest()


def test_a_looping_step_resets_the_loop_of_what_follows():
    workflow = wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix")), agent("after"))
    assert workflow.fresh_loop_after() == {"recheck"}


@pytest.mark.parametrize("phases, fresh", [
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("fix"), Step("recheck", step_fn, on_fail=Goto("spec"))),
                 frozenset({"recheck"}), id="a later step loops back before an earlier critic"),
    pytest.param((agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix")), agent("plan"), critic("validate_plan", "fix")),
                 frozenset({"validate_plan"}), id="a later critic loops back before an earlier looping step"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), Step("recheck", step_fn, on_fail=Goto("nowhere"))),
                 None, id="a later step loops to no phase"),
])
def test_a_later_looping_step_keeps_an_earlier_phase_out_of_the_fresh_set(phases, fresh):
    workflow = wf(*phases)
    if fresh is None:
        with pytest.raises(ValueError, match="not in tuple"):
            workflow.fresh_loop_after()
    else:
        assert workflow.fresh_loop_after() == fresh
```

(`critic` is the helper already defined in this file at line 247.) The row `id="itself"` names the step `s` and
loops to `s`, so the expected text is `Goto 's' must name an earlier phase`.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: collection ERROR, `TypeError: Step.__init__() got an unexpected keyword argument 'on_fail'` (the
parameters build `Step(..., on_fail=...)` at import). The existing tests cannot run either until Step 3.

- [ ] **Step 3: Add the field, `loop_back` and the docstrings**

In `unlit/modules/workflow/domain/phases.py`, replace the `Goto` class with:

```python
@dataclass(frozen=True)
class Goto:
    """Send a failed agent phase, or a step a gate failed, back to an earlier phase, at most `max_loops` times."""

    phase: str
    max_loops: int = 1
```

and replace the `Step` class with:

```python
@dataclass(frozen=True)
class Step:
    """A deterministic phase of a workflow.

    A step may run more than once for one walk (a resume re-runs a step whose completion was not checkpointed); it must
    be idempotent. When a gate fails it, the walk goes back to `on_fail` while its `max_loops` lasts; only a gate's
    verdict loops, a step that raises never does.
    """

    name: str
    run: Callable[..., Any]
    args: Mapping[str, Any] = field(default_factory=dict)
    gates: tuple[Callable[..., Any], ...] = ()
    best_effort: bool = False
    when: Callable[..., bool] | None = None
    skip_to: str | None = None
    on_fail: Goto | None = None

    def loop_back(self, loop: int) -> Goto | None:
        """Where a gate failure at `loop` goes: `on_fail` while `loop` is below its `max_loops`, else `None`."""
        if self.on_fail is not None and loop < self.on_fail.max_loops:
            return self.on_fail
        return None
```

- [ ] **Step 4: `validate` refuses a step's `on_fail` that cannot loop**

Add this module-level function directly below `_qual`:

```python
def _refuse_a_goto_that_cannot_loop(goto: Goto, phase: str, index: int, order: Mapping[str, int]) -> None:
    """Raise a `WorkflowError` at `phase` when `goto` loops less than once or names no phase declared before `index`."""
    if goto.max_loops < 1:
        raise WorkflowError("Goto max_loops must be at least 1", phase=phase)
    if order.get(goto.phase, index) >= index:
        raise WorkflowError(f"Goto {goto.phase!r} must name an earlier phase", phase=phase)
```

In `validate`, replace the step branch

```python
            if isinstance(p, Step):
                if (p.when is None) != (p.skip_to is None):
                    raise WorkflowError("`when` and `skip_to` must be given together", phase=p.name)
                if p.skip_to is not None and order.get(p.skip_to, -1) <= index:
                    raise WorkflowError(f"skip_to {p.skip_to!r} must name a later phase", phase=p.name)
```

with

```python
            if isinstance(p, Step):
                if (p.when is None) != (p.skip_to is None):
                    raise WorkflowError("`when` and `skip_to` must be given together", phase=p.name)
                if p.skip_to is not None and order.get(p.skip_to, -1) <= index:
                    raise WorkflowError(f"skip_to {p.skip_to!r} must name a later phase", phase=p.name)
                if p.on_fail is not None:
                    _refuse_a_goto_that_cannot_loop(p.on_fail, p.name, index, order)
                    if p.best_effort:
                        raise WorkflowError("`best_effort` and `on_fail` do not go together", phase=p.name)
```

and replace the agent branch's

```python
                if p.on_fail is not None:
                    if p.on_fail.max_loops < 1:
                        raise WorkflowError("Goto max_loops must be at least 1", phase=p.name)
                    if order.get(p.on_fail.phase, index) >= index:
                        raise WorkflowError(f"Goto {p.on_fail.phase!r} must name an earlier phase", phase=p.name)
```

with

```python
                if p.on_fail is not None:
                    _refuse_a_goto_that_cannot_loop(p.on_fail, p.name, index, order)
```

Replace `validate`'s docstring with:

```python
        """Refuse a workflow that must not run, with a `WorkflowError` naming the first phase at fault.

        Phase names must be unique. A step's `when` and `skip_to` go together, and `skip_to` names a later phase; its
        `on_fail` loops at least once back to an earlier phase and is not given with `best_effort`. An agent phase's role
        must not be a key of `role_errors`, whose value is the error that role's loader raised and becomes the refusal's
        cause. Each of its inputs is in `input_names` or names an earlier phase, its `timeout` exceeds
        `launcher_timeout`, and its `on_fail` loops at least once back to an earlier phase.
        """
```

- [ ] **Step 5: `digest` ends a step's record with its `on_fail` only when it has one**

In `digest`, replace

```python
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
```

with

```python
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
                if p.on_fail is not None:
                    parts.append(repr(p.on_fail))
```

and replace its docstring with:

```python
        """The sha256 hex digest of the name and one record per phase, in declared order.

        Fields are joined by `\\x1f` and each record ends with `\\x1e`, so no two different workflows can concatenate to
        the same bytes by shifting a value across a field boundary. A step's record ends with its `on_fail` only when it
        has one.
        """
```

- [ ] **Step 6: `fresh_loop_after` reads a looping step as a looping agent phase**

Replace the whole `fresh_loop_after` method with:

```python
    def fresh_loop_after(self) -> frozenset[str]:
        """The names of the looping phases whose pass resets the loop count of what follows.

        A looping phase is a step or an agent phase with an `on_fail`. It is in the set unless a later looping phase's
        `on_fail` names it or a phase before it. A phase without an `on_fail` never is. A later looping phase's
        `on_fail` naming no phase of the workflow raises `ValueError`.
        """
        names = self.phase_names
        fresh: set[str] = set()
        for index, p in enumerate(self.phases):
            if p.on_fail is None:
                continue
            if not any(q.on_fail is not None and names.index(q.on_fail.phase) <= index for q in self.phases[index + 1:]):
                fresh.add(p.name)
        return frozenset(fresh)
```

- [ ] **Step 7: Run the domain tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: all pass, `test_the_digest_of_a_step_without_on_fail_is_what_it_was` and the existing
`test_fresh_loop_after` rows included, unchanged.

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass. If `xarch check --strict` flags `_refuse_a_goto_that_cannot_loop` (for example as a function no
test reaches directly), follow its `fix:` line; it is reached through `validate` by the tests of Step 1.

- [ ] **Step 9: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-2-workflow-a-step-531ed433.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/domain/phases.py tests/modules/workflow/domain/test_phases.py
git commit -m "workflow: a step declares an on_fail, validated, digested and in the fresh-loop set" -m "Plan-Hash: $HASH"
```

---

### Task 4: `step_phase` loops back on a gate failure, escalates otherwise, resets the loop after a pass

**Files:**
- Modify: `unlit/modules/workflow/adapters/workflow_compiler.py:165-188` (`step_phase`)
- Modify: `tests/modules/workflow/adapters/test_workflow_compiler.py:65-83` (`StubSteps`); append tests at the end

**Interfaces:**
- Consumes: `StepOutcome.gate_failed` (Task 2); `Step.loop_back(loop) -> Goto | None` and the looping steps in
  `Workflow.fresh_loop_after()` (Task 3); existing `Compiled.turn_for(name, loop, allowance)`,
  `Compiled.after(name, loop, allowance)`.
- Produces: the walk behavior of spec section 6. Nothing later in this card consumes it.

- [ ] **Step 1: Give `StubSteps` answers in turn**

In `tests/modules/workflow/adapters/test_workflow_compiler.py`, replace the `StubSteps` class with:

```python
@dataclass
class StubSteps:
    """A step runner: records each call and answers from `answers` by phase name, raising an answer that is an
    exception; an answer that is a list is answered in turn, one item per call. A phase with no answer, or whose list
    is spent, gets `StepOutcome(ok=True, result={})`."""

    answers: dict[str, Any] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    agent: Any = None

    def run(self, phase, table):
        self.calls.append(Call(phase, dict(table), current_turn(self.agent)))
        answer = self.answers.get(phase.name, StepOutcome(ok=True, result={}))
        if isinstance(answer, list):
            answer = answer.pop(0) if answer else StepOutcome(ok=True, result={})
        if isinstance(answer, BaseException):
            raise answer
        return answer

    @property
    def names(self) -> list[str]:
        return [call.phase.name for call in self.calls]
```

- [ ] **Step 2: Write the failing tests**

Append at the end of `tests/modules/workflow/adapters/test_workflow_compiler.py`:

```python
def gate_fails(detail: str) -> StepOutcome:
    return StepOutcome(ok=False, detail=detail, gate_failed=True)


def fix_loop(max_loops: int) -> Workflow:
    return Workflow(a_name(), (
        AgentPhase("fix", "fixer", ("feedback",), None, timeout=DECLARED),
        Step("recheck", noop, on_fail=Goto("fix", max_loops)),
        AgentPhase("after", "reviewer", (), None, timeout=DECLARED),
    ))


def test_a_steps_gate_failure_loops_back_with_feedback():
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": [gate_fails("found 1")]}))

    agent = walk(deps)

    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("after", 0)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1)]
    assert deps.render.seen == [
        ("fix", []), ("fix", [{"for": "fix", "from": "recheck", "detail": "found 1"}]), ("after", []),
    ]
    assert pool_ids(agent) == ["subtask", "fix", "recheck", "after"]


def test_a_steps_gate_failure_escalates_at_the_cap():
    failures = [gate_fails("found 1"), gate_fails("found 2"), gate_fails("found 3")]
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": failures}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail, caught.value.result) == ("recheck", "found 3", None)
    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("fix", 2)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1), ("recheck", 2)]


def test_a_step_that_raises_escalates_though_it_has_on_fail():
    deps = a_run(fix_loop(2), steps=StubSteps(answers={"recheck": StepOutcome(ok=False, detail="CheckError: broken")}))

    with pytest.raises(Escalated) as caught:
        walk(deps)

    assert (caught.value.phase, caught.value.detail) == ("recheck", "CheckError: broken")
    assert deps.agent_runner.names == ["fix"]


def test_the_phase_after_a_passing_looping_step_starts_at_loop_0():
    workflow = Workflow(a_name(), (
        AgentPhase("fix", "fixer", ("feedback",), None, timeout=DECLARED),
        Step("recheck", noop, on_fail=Goto("fix", 2), when=always, skip_to="last"),
        AgentPhase("between", "reviewer", (), None, timeout=DECLARED),
        AgentPhase("last", "reviewer", (), None, timeout=DECLARED),
    ))
    answers = [gate_fails("found 1"), StepOutcome(ok=True, result={}, skip_to="last")]
    deps = a_run(workflow, steps=StubSteps(answers={"recheck": answers}))

    walk(deps)

    assert loops(deps.agent_runner) == [("fix", 0), ("fix", 1), ("last", 0)]
    assert loops(deps.steps) == [("recheck", 0), ("recheck", 1)]
    assert deps.skipped == ["between"]
```

- [ ] **Step 3: Run them to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py -k "gate_failure or raises_escalates or starts_at_loop_0"`
Expected:
- `test_a_steps_gate_failure_loops_back_with_feedback`: FAIL, `Escalated: recheck: found 1` (today a failed step
  escalates).
- `test_a_steps_gate_failure_escalates_at_the_cap`: FAIL, agents `[("fix", 0)]` and detail `found 1`.
- `test_the_phase_after_a_passing_looping_step_starts_at_loop_0`: FAIL, `Escalated: recheck: found 1`.
- `test_a_step_that_raises_escalates_though_it_has_on_fail`: PASSES already. It is the guard of review focus 2: it
  must stay green after Step 4, and goes red if the loop-back fires on any failure instead of on `gate_failed`.

- [ ] **Step 4: Change `step_phase`**

In `unlit/modules/workflow/adapters/workflow_compiler.py`, replace the whole `step_phase` function (inside `_build`)
with:

```python
        async def step_phase(phase: str, loop: int, pool: ContextPool):
            """Run the step `phase` through the run's step runner; pool its result and queue the next turn.

            A gate failure with a loop left goes back to the step's `on_fail` with feedback; any other failure escalates,
            or warns when the step is best effort. The turn after a passing step that is in `fresh_loop_after` starts at
            loop 0.
            """
            deps = WorkflowCompiler._enter(phase)
            compiled = deps.compiled or own["compiled"]
            if deps.steps is None:
                raise EngineError("is a deterministic phase, but no step runner was injected", phase=phase)
            deps.take_adoption(phase, loop)
            p = deps.workflow.phase(phase)
            table = PoolCodec.binding_table(pool, ContextQueue(limit=1), phase)
            outcome = await ThreadBridge.call_step(deps.steps.run, {"phase": p, "table": table})
            deps.warnings.extend(outcome.warnings)
            next_loop = loop
            if not outcome.ok:
                goto = p.loop_back(loop) if outcome.gate_failed else None
                if goto is not None:
                    yield ContextItem(content={"for": goto.phase, "from": phase, "detail": outcome.detail})
                    yield compiled.turn_for(goto.phase, loop + 1, deps.turn_allowance)
                    return
                if not p.best_effort:
                    raise Escalated(phase, outcome.detail)
                deps.warnings.append(f"best-effort phase {phase!r} failed: {outcome.detail}")
            else:
                yield ContextItem(id=phase, description=f"{phase} result", content=ContextCodec.encode(outcome.result))
                next_loop = 0 if phase in fresh_loop_after else loop
                if outcome.skip_to is not None:
                    deps.skipped.extend(compiled.workflow.skipped_between(phase, outcome.skip_to))
                    yield compiled.turn_for(outcome.skip_to, next_loop, deps.turn_allowance)
                    return
            nxt = compiled.after(phase, next_loop, deps.turn_allowance)
            if nxt is not None:
                yield nxt
```

(`ContextItem` with no id goes to the agent's context queue, as `agent_phase`'s feedback does; the named phase reads it
as its `feedback` input through `PoolCodec.binding_table`.)

- [ ] **Step 5: Run the compiler tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/adapters/test_workflow_compiler.py`
Expected: all pass, `test_a_task_shaped_workflow_walks_as_before` (both rows) included and unchanged. If
`test_a_steps_gate_failure_loops_back_with_feedback` fails only on the `pool_ids` line, print `pool_ids(agent)`: the
pool replaces an item of the same id in place, so `fix` appears once, at its first position; `recheck` must appear
exactly once.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 7: Check the engine names no checker**

Run: `grep -rn "xarch" unlit/ ; echo "exit $?"`
Expected: no line printed, `exit 1`.

- [ ] **Step 8: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-2-workflow-a-step-531ed433.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/adapters/workflow_compiler.py tests/modules/workflow/adapters/test_workflow_compiler.py
git commit -m "workflow: a step's gate failure loops back to its on_fail with feedback" -m "Plan-Hash: $HASH"
```

---

## Self-review against the spec

| Spec section | Task |
|---|---|
| 3 `Step.on_fail`, `Step.loop_back`, `Step` and `Goto` docstrings | Task 3, Steps 1 and 3 |
| 4.1 the three refusals, exact texts, `phase` the step | Task 3, Steps 1 and 4 |
| 4.2 order: `when`/`skip_to`, `max_loops`, earlier, `best_effort` | Task 3, Steps 1 and 4 (`test_a_steps_on_fail_refusals_come_in_order`) |
| 4.3 `validate` docstring | Task 3, Step 4 |
| 5.1 digest: `repr(on_fail)` only when set; today's digest unchanged | Task 1 (contract), Task 3 Steps 1 and 5 |
| 5.2 `StepOutcome.gate_failed`, set only on a gate's `fail`; journal rows unchanged; `run` docstring | Task 2 |
| 5.3 `fresh_loop_after` with looping steps; `ValueError` for an unknown later target; docstring | Task 3, Steps 1 and 6 |
| 6.1 loop back with feedback, else escalate or warn | Task 4 |
| 6.2 loop `0` after a passing step in the set, both the `skip_to` turn and the turn after | Task 4 |
| 6.3 `step_phase` docstring | Task 4, Step 4 |
| 7 every named test, in the named file and tier | Tasks 1-4 (names copied verbatim) |
| 8 review focus | Review Focus above, each line pinned to a test |
| Constraint: no `xarch` under `unlit/` | Task 4, Step 7 |
<!-- task-pipeline: validated -->
