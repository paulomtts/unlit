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
