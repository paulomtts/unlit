# 06.1.5 workflow: the checked task and the repair workflow

Card `5c3b950c`, story S1 (`4dbd9e76`) of milestone M06, blocked by 06.1.4 (`f52d59c5`, done). Parent design:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **D**, with line
numbers from that file). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`,
section `## 06.1.5` (lines 129-151, cited as **P**).

## 1. What this card delivers

The checked workflows as declared data, and the question that describes them; nothing that walks them.

1. `DeclaredWorkflowsService` holds a `CheckService` (D 141-148, built by 06.1.3).
2. `task(max_fixes=None)`: today's `task` with no cap; with a cap, the three phases `check`, `fix`, `recheck` between
   `review` and `verify` (D 170-192).
3. `repair(max_fixes)`: a third workflow, named `repair`, of `fix` then `recheck` (D 194-198).
4. `describe(max_fixes=None)` and `DescribeWorkflows(max_fixes=None)` (D 207-208).
5. The wiring that builds `CheckService` and hands it to the service, in `unlit/bootstrap/app.py` (`_workflow`) and in
   the test helpers that construct the service.

No walk asks for a cap after this card (06.1.6 does, P 153-170). A run, with or without a checker, behaves exactly as
today: every workflow a walk can reach, every digest, event, run row and binding is what it was (D 30-31, D 320-322).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| With no cap, `task()` is today's workflow, equal to it and with its digest | D 172-173, D 320 |
| The three phases' declarations, verbatim (section 3.2 below) | D 175-183 |
| `recheck` loops to `fix` with `max_loops = max_fixes - 1` when `max_fixes > 1`, and has no `on_fail` when it is 1; the fixer runs at most `max_fixes` times | D 182, D 189-190 |
| `check` skips to `verify` on a clean report; the summary's `skipped` then names `fix` and `recheck` | D 185-186 |
| `repair` is `fix` and `recheck` "exactly as above"; its caller seeds the context key `check` | D 196-197 |
| `DescribeWorkflows(max_fixes: int \| None = None)`: `None` is today's answer (`task` then `integrate`); a number is the checked `task`, `integrate`, then `repair` | D 207-208 |
| A step's digest record ends with `repr(on_fail)` only when `on_fail` is set | D 129-130 |
| `Step.validate`: `when` and `skip_to` together, `skip_to` later; a step's `on_fail` names an earlier phase and loops at least once | D 125-127 |
| The engine names no checker: `xarch` is not written under `unlit/` | D 27-28 |
| `bootstrap/` gets no new file and no new class; `app.py` builds `CheckService` | D 303-307 |
| Tests turned by this milestone are only the pins of a growing table; `ROLES` already grew in 06.1.4 | D 326-331 |
| Fixed code is not reviewed again: `recheck` goes to `verify`, never back to `review` | D 187-188, D 388 (Q8) |
| The cap's range, 1 to 5, is the profile's rule (card 06.2.1) | D 384 (Q4) |

## 3. Observable behaviour

### 3.1 The constructor

`DeclaredWorkflowsService(worktree, plan_check, docs_commit, rollup, verify, merge_gate, checks, roles)`:
`checks: CheckService` is a new positional parameter placed **after `merge_gate` and before `roles`** (D fixes no
position; this one keeps the services together and the role files last). Every caller is updated in this card:
`unlit/bootstrap/app.py`, `tests/modules/workflow/application/services/declared_workflows.py` and
`tests/modules/workflow/walk_rig.py`.

### 3.2 `task(max_fixes: int | None = None)`

- **`None` (the default).** The same fourteen phases, in the same order, field for field, as today. Its digest is
  `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, and `integrate()`'s stays
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (both computed on this checkout before any change
  of this card, over `declared()` of the test helpers; the digest covers phase shapes and callable names, not fake
  instances).
- **A number `n >= 1`.** Seventeen phases: today's fourteen with, between `review` (index 11) and `verify`, exactly:

  ```python
  Step("check", self._checks.run, when=check_is_clean, skip_to="verify"),
  AgentPhase("fix", role="fixer",
             inputs=("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"),
             result=FixResult, gates=(self._checks.protected_untouched_gate, self._checks.fix_committed_gate),
             retry=Retry(2, ("schema_invalid",)), timeout=agent_timeout(30)),
  Step("recheck", self._checks.run, gates=(no_findings_gate,),
       on_fail=Goto("fix", n - 1) if n > 1 else None),
  ```

  So the names are `worktree, explore, mark_in_progress, plan_check, spec, validate_spec, plan, validate_plan,
  mark_validated, docs_commit, implement, review, check, fix, recheck, verify, mark_done`. Every other phase is equal to
  its unchecked counterpart. The other fields of the three phases keep their record defaults (`check`: no gates, not
  `best_effort`, no `args`, no `on_fail`; `fix`: no `writes`, no `on_fail`; `recheck`: no `when`/`skip_to`, not
  `best_effort`, no `args`).
- `check` and `recheck` hold the **same** bound method `CheckService.run` of the held service; the two gates of `fix`
  are that service's bound methods. Two calls with the same argument give equal workflows (bound methods of one
  instance compare equal).
- **A number below 1** is outside the contract: this service adds no guard, no refusal and no test for it. The cap's
  range is the rule of the settings that carry it (D 384; cards 06.2.1 and later), and D pins no refusal here. The
  docstrings of `task`, `repair` and `describe` state that the cap is at least 1.

### 3.3 `repair(max_fixes: int)`

`Workflow("repair", (fix, recheck))`, the two phases equal, field for field, to the `fix` and `recheck` of
`task(max_fixes)`; no `check` step, no `verify`. One private builder makes the pair for both workflows (it does real
work: it builds two phases from the cap, so the `xarch` rule against forwarding-only methods is not hit).

### 3.4 `describe(max_fixes: int | None = None)`

- `None`: today's answer, unchanged: `(task(), integrate())` described as `WorkflowDescription(name, digest(),
  agent_phase_names(...))`.
- A number `n`: three descriptions, in order: `task(n)` (agent phases `explore, spec, validate_spec, plan,
  validate_plan, implement, review, fix`), `integrate()` (`resolve`), `repair(n)` (`fix`), each with its own digest.
- It reads no file and compiles nothing, as today.

### 3.5 The contract and the controller

- `DescribeWorkflows` in `unlit/modules/workflow/contract/commands.py` gains `max_fixes: int | None = None`. `DescribeWorkflows()` is equal to what it was, so
  `unlit/bootstrap/app.py:655`'s call stays unchanged and reads the unchecked digests.
- `WorkflowController.describe_workflows(cmd)` answers `WorkflowsDescribed(self._workflows.describe(cmd.max_fixes))`;
  its docstring states both answers.

### 3.6 The wiring

- `unlit/bootstrap/app.py`, `_workflow` only: the `SubprocessCommandRunner(...)` and `LocalSuiteLogs(files)` that are
  built inline for `VerifyService` are named once and shared; `CheckService(runner, logs, disk, git)` is built (the
  `Files` port there is `disk`, the `DiskFiles`, not `files`, the `LocalFiles`) and passed to
  `DeclaredWorkflowsService`. One import is added. Nothing else in `bootstrap/` changes; no new file or class.
- `tests/modules/workflow/application/services/declared_workflows.py`: `declared()` builds
  `CheckService(FakeCommandRunner(), FakeSuiteLogs(), files, git)` over the same `files` and `git` it already holds,
  passes it, and `Declared` gains a field `checks: CheckService` so tests can compare bound methods.
- `tests/modules/workflow/walk_rig.py`: `declared_over` builds `CheckService(runner, logs, files, git)` from its own
  arguments.
- `tests/modules/workflow/application/helpers.py` is **not** changed: it does not construct the service, it uses
  `declared().service` (lines 60, 156). P 138-139 names it; the code wins.

## 4. Where the card and the code disagree

- The card and P list `helpers.py` among the files that build the service. It does not build one; it needs no change.

## 5. Tests

All are integration tier: the folders mirror `application/services/` and `application/`, they build the real service
over fakes (`tests/fakes/`, `tests/modules/workflow/application/services/declared_workflows.py`), and the tier
(`docs/project/testing.md`) is the one their folder gives. `uv run xarch where` is run on the new file's path before it
is created. Each new test file starts with a one-line `"""Integration: ..."""` docstring. No test reaches a private name.

### 5.1 First, before any code change

`tests/modules/workflow/application/services/test_task_declared.py`:

- `test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had`: `TASK` has the names of `EXPECTED_PHASES`,
  `BUILT.service.task(None) == TASK`, `TASK.digest()` equals the literal `1c951e88…de62` of 3.2 and
  `BUILT.service.integrate().digest()` equals `cb44e780…c4d1`. Written and run green on today's code (it uses
  `task(None)` only after the parameter exists; before the change it is written with `task()` and the `task(None)`
  assertion is added with the parameter in the same task). It stays green when the card is done.

### 5.2 `tests/modules/workflow/application/services/test_checked_declared.py` (new)

Over `BUILT = declared()`; `CHECKED = BUILT.service.task(2)`.

- `test_the_checked_task_has_the_three_phases_between_review_and_verify`: the seventeen names of 3.2 in order; every
  phase other than the three equals the phase of the same name in `task()`.
- `test_the_check_step_skips_to_verify_when_clean`: `check` is a `Step` with `run == BUILT.checks.run`,
  `when is check_is_clean`, `skip_to == "verify"`, no gates, `on_fail is None`, not `best_effort`; and
  `CHECKED.skipped_between("check", "verify") == ("fix", "recheck")`.
- `test_the_fix_phase_is_the_fixer_judged_by_the_two_gates`: `fix` is an `AgentPhase` with `role == "fixer"`, the seven
  inputs in order, `result is FixResult`, `gates == (BUILT.checks.protected_untouched_gate,
  BUILT.checks.fix_committed_gate)`, `retry == Retry(2, ("schema_invalid",))`, `timeout == agent_timeout(30)`,
  `on_fail is None`, `writes is None`.
- `test_the_recheck_step_loops_back_to_fix_below_the_cap`: `recheck` is a `Step` with `run == BUILT.checks.run`,
  `gates == (no_findings_gate,)`, `on_fail == Goto("fix", 1)` for cap 2 and `Goto("fix", 4)` for cap 5, no `when`.
- `test_a_cap_of_one_gives_recheck_no_loop`: `task(1)`'s and `repair(1)`'s `recheck` have `on_fail is None`.
- `test_repair_is_fix_then_recheck`: `repair(3).name == "repair"`, its phases are exactly `(task(3)'s fix, task(3)'s
  recheck)`.
- `test_the_checked_workflows_pass_the_check`: `BUILT.service.check(w)` returns `None` for `task(1)`, `task(2)`,
  `task(5)`, `repair(1)`, `repair(2)` (the `fixer` bundle is in `role_files()`; the three inputs are in `INPUT_NAMES`;
  the step `on_fail` and `skip_to` validate).
- `test_each_cap_has_its_own_digest`: the digests of `task()`, `task(1)`, `task(2)`, `task(3)` are four distinct
  values, and those of `repair(1)`, `repair(2)` two distinct values not among the task digests; two calls with the same
  cap give equal workflows and equal digests.

### 5.3 `tests/modules/workflow/application/test_describe_workflows.py`

- The two existing tests stay as they are, byte for byte.
- New: `test_with_a_cap_the_checked_task_integrate_then_repair`:
  `walk_parts().controller.describe_workflows(DescribeWorkflows(max_fixes=2))` equals
  `WorkflowsDescribed((WorkflowDescription("task", task(2).digest(), TASK_AGENTS + ("fix",)),
  WorkflowDescription("integrate", integrate().digest(), ("resolve",)), WorkflowDescription("repair",
  repair(2).digest(), ("fix",))))`, the expected digests taken from `declared().service`.
- New: `test_without_a_cap_the_command_is_today_s`: `DescribeWorkflows() == DescribeWorkflows(max_fixes=None)`.

### 5.4 Tests that stay green untouched

Every other test, in particular `test_task_declared.py`'s existing tests, `tests/modules/workflow/walk_rig.py`'s users,
`tests/acceptance/` and the scenarios: no walk reaches a checked workflow. A red test outside this list means something
is wrong: stop and say so (D 331).

## 6. Error paths

| Input | Behaviour |
|---|---|
| `task(None)`, `describe(None)`, `DescribeWorkflows()` | Today's answer, today's digests |
| `check()` on a checked workflow whose `fixer` bundle is missing or broken | The existing refusal, a `WorkflowError` naming phase `fix`, its text unchanged |
| A cap above 5 | Built as declared; the range is the profile's rule (D 384), not this service's |

## 7. Out of scope

- `WalkSubtask`, `CheckSettings`, the workflow name `repair` in a walk, the binding keys `checks` and `protected`,
  `CheckWorktree`, and `WalkService` asking for a cap: card 06.1.6 (P 153-170). `walk_service.py` keeps calling
  `task()` and `integrate()` with no cap.
- The profile's `check` table and the cap's range: 06.2.1. `runs`, the digests by cap (D 309-316), Integrate: S2/S3.
- `docs/project/engine-deviations.md`'s section on the check loop: the card the plan names for it (P 294), not this one.
- Any edit under `tests/scenario/`; any `xarch` under `unlit/`; any new file or class in `bootstrap/`; any new command,
  flag, exit code, event kind or refusal text visible through the envelope.

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.
