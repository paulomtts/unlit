# 03.4.5.1 workflow: the task and integrate workflows as declared data

Card `6eaf7a21`, story S5 (the declared workflows) of phase 03 milestone 4. Its only card.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 (l. 50-136) bind this card. Its subject: §2, l. 34 (`workflow/task.py`, `workflow/integrate.py`, 152 lines, 56
  `am` tests) and l. 45-48 (the three maps milestone 1 left whole, and the findings marked "Milestone 4"); §3,
  l. 67-68 (the declared workflows go where `xarch where` lets a module import its own services: **Call 5**, l. 164);
  §8, l. 151 (S5 after S1, S2, S3; S6 after S4 and S5) and l. 154-155 (controller use cases land with S6).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7
  (l. 95-205); in particular §5, l. 112-116 (the engine speaks as `unlit`), §6, l. 135-140 (placement), §7,
  l. 177-191 (how `am`'s tests come over; the test map).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`.

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/workflow/task.py` (120 lines), `src/agent_manager/workflow/integrate.py` (32), and the tests
`tests/workflow/test_declared.py` (10), `tests/workflow/test_task.py` (30), `tests/workflow/test_integrate.py` (10),
`tests/test_integrate_workflow.py` (6). Read them; never edit them, never import them.

## 1. What this card delivers

1. `LAUNCHER_TIMEOUT`, `AGENT_TIMEOUT_FLOOR` and `agent_timeout(minutes)` as a pure rule.
2. `DeclaredWorkflowsService`: builds the fourteen-phase `task` workflow and the two-phase `integrate` workflow from
   the real step callables of cards 03.4.1.x, 03.4.2.x and 03.4.3.1, and checks a workflow against the role files and
   the real prompt resolver table (`INPUT_NAMES`) before it may run.
3. The reshaped `am` tests (§6), a fifth half-test in the critic brief tests, and the test that `test_prompt.md` left
   waiting for `TASK`.
4. The test maps: `test_declared.md`, `test_task.md`, `test_integrate.md` rewritten; `test_integrate_workflow.md` new;
   the findings this card closes updated in `README.md`, `test_phases.md`, `test_prompt.md`, `test_loader.md` (§7).

Why this shape (the explore report, section 1): in `unlit` every step is an instance method of a `*Service` that holds
ports (`WorktreeService.ensure`, `PlanCheckService.find_validated_plan`/`mark_validated`,
`DocsCommitService.commit_documents`, `RollupService.set_status`, `VerifyService.run_suite`,
`MergeGateService.merge_completed_gate`). `TASK` and `INTEGRATE` therefore cannot be module constants: they are built
from service instances, by a service.

## 2. Out of scope

- **The runtime** (S6, cards `efdcbfa8` … `6215a331`): `walk.subtask_context`, `RESERVED_CONTEXT_KEYS`,
  `bind_arguments`, `gate_values`, `run_subtask`, the engine. Nothing here imitates them. The `am` tests that need
  them are `left`, with findings that name the S6 card (§6, §7).
- **Dispatch** (S4, cards `d0d50a8e`, `bc8bb7ca`, `cc440b98`): not in this card's base. `dispatch.DEFAULT_TIMEOUT`
  (1800.0, `unlit/modules/workflow/domain/dispatch.py` on S4's branches) is not importable here; `LAUNCHER_TIMEOUT`
  is declared with the same value (§4.1) and the equality is a finding.
- **The controller and `contract/`**: `unlit/modules/workflow/application/controller.py` and
  `unlit/modules/workflow/contract/__init__.py` stay untouched; the "walk a subtask" and "run the integrate workflow"
  use cases are S6's (milestone design l. 154-155).
- **Bootstrap wiring** (`unlit/bootstrap/app.py`): untouched. Nothing calls the workflows until S6.
- **No new port, adapter or fake.** `RoleFiles`, `PackagedRoleFiles` and `FakeRoleFiles` exist.
- **Milestone 4's section of the map README** (story S7, card `b71967cd`): `test_integrate_workflow.md` is not added
  to any README table here. Only milestone 1's table and findings change (§7).
- `test_critic_briefs.md` Finding 2 (`VALIDATED_MARKER` literal) and `test_prompt.md` Findings 1, 3, 5 stay as they
  are.
- No step seam replay: this card brings no step (`steps.json` has no `task` or `integrate`-workflow call), so there is
  no `steps_seam_*.md`.

## 3. Inherited constraints

- Placement by the profile; run `uv run xarch where <path>` before creating any file (milestone design l. 52-53). The
  placements in §5 were checked with it.
- The declared workflows live in `application/services/` (milestone design l. 67-68, Call 5, l. 164).
  `application/workflows/` is not a part of the profile: do not create it.
- `pygents` is not used (only `workflow/adapters/` may import it; milestone design l. 69). `pydantic` is not needed.
- Text a person or an agent sees speaks as `unlit` (phase design l. 112-116). No such text is added by this card.
- Code is brought over as it is: the layout changes (services instead of module constants), never what the workflows
  declare, except an obvious defect, which is fixed and recorded in `docs/project/engine-deviations.md` (milestone
  design l. 123-124; `CLAUDE.md`). None is expected.
- Tests reshaped to `docs/project/testing.md`: each in its folder's tier, no private names, nothing skipped or
  `xfail`, no wall clock (phase design l. 177-181; milestone design l. 126-131).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`, no history, no "spec G2/G4").
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. Run pytest as
  `timeout 600 uv run pytest -q`.

## 4. Behaviour

### 4.1 The agent timeout rule (`application/logic/agent_timeout.py`)

- `LAUNCHER_TIMEOUT: timedelta = timedelta(seconds=1800)`: how long the launcher lets one agent process run.
- `AGENT_TIMEOUT_FLOOR: timedelta = LAUNCHER_TIMEOUT + LAUNCHER_MARGIN` (`LAUNCHER_MARGIN` from
  `unlit/modules/workflow/domain/phases.py:13`, five minutes; the margin is not written a second time): 2100 s, the
  lowest agent-phase timeout, strictly above `LAUNCHER_TIMEOUT`.
- `agent_timeout(minutes: int) -> timedelta`: `max(timedelta(minutes=minutes), AGENT_TIMEOUT_FLOOR)`.
  `agent_timeout(20) == agent_timeout(35) == AGENT_TIMEOUT_FLOOR`; `agent_timeout(36) == timedelta(minutes=36)`;
  `agent_timeout(90) == timedelta(minutes=90)`.

### 4.2 `DeclaredWorkflowsService` (`application/services/declared_workflows_service.py`)

```
DeclaredWorkflowsService(
    worktree: WorktreeService, plan_check: PlanCheckService, docs_commit: DocsCommitService,
    rollup: RollupService, verify: VerifyService, merge_gate: MergeGateService, roles: RoleFiles,
)
```

`task() -> Workflow` and `integrate() -> Workflow` build the workflows below; two calls return equal workflows.
`check(workflow: Workflow) -> None` refuses a workflow that must not run.

**`task()`**: `Workflow("task", …)`, these fourteen phases in this order (field for field as `am`
`workflow/task.py:43-119`; a field not listed has its default):

| # | Phase | Kind | Declaration |
|---|---|---|---|
| 1 | `worktree` | Step | run `worktree.ensure`, args `{"fast_forward": True}` |
| 2 | `explore` | AgentPhase | role `explorer`; inputs `card, parent_story, repo_docs, verification`; result `ExploreResult`; gates `exploration_output_gate, verification_gate`; retry `Retry(2, ("schema_invalid", "gate_failed"))`; timeout `agent_timeout(20)` |
| 3 | `mark_in_progress` | Step | run `rollup.set_status`, args `{"status": "in_progress"}`, `best_effort=True` |
| 4 | `plan_check` | Step | run `plan_check.find_validated_plan`, `when=has_validated_plan` (the logic function, `application/logic/plan_check.py:55`), `skip_to="docs_commit"` |
| 5 | `spec` | AgentPhase | role `spec_author`; inputs `card, explore, spec_path, feedback`; result `SpecResult`; writes `docs/superpowers/specs/{stem}.md`; timeout `agent_timeout(30)` |
| 6 | `validate_spec` | AgentPhase | role `spec_critic`; inputs `card, spec_path`; result `CriticResult`; gates `critic_blockers_gate`; timeout `agent_timeout(20)`; `on_fail=Goto("spec")` |
| 7 | `plan` | AgentPhase | role `planner`; inputs `spec_path, plan_path, feedback`; result `PlanResult`; writes `docs/superpowers/plans/{stem}.md`; timeout `agent_timeout(30)` |
| 8 | `validate_plan` | AgentPhase | role `plan_critic`; inputs `spec_path, plan_path`; result `CriticResult`; gates `critic_blockers_gate`; timeout `agent_timeout(20)`; `on_fail=Goto("plan")` |
| 9 | `mark_validated` | Step | run `plan_check.mark_validated` |
| 10 | `docs_commit` | Step | run `docs_commit.commit_documents`, gates `stale_branch_gate` |
| 11 | `implement` | AgentPhase | role `coder`; inputs `plan_path, spec_path, branch, base_branch, plan_hash`; result `ImplementResult`; gates `implement_blocked_gate`; timeout `agent_timeout(90)` |
| 12 | `review` | AgentPhase | role `reviewer`; inputs `branch, base_branch, plan_path, plan_hash`; result `ReviewResult`; gates `review_blockers_gate, review_gate, plan_hash_gate_adapter` (in that order); timeout `agent_timeout(45)` |
| 13 | `verify` | Step | run `verify.run_suite`, gates `verification_passed_gate` |
| 14 | `mark_done` | Step | run `rollup.set_status`, args `{"status": "done"}`, `best_effort=True` |

Step runs are the bound methods of the injected services; gates are the functions of
`application/logic/gates.py`; result models are those of `domain/results.py` (the ones `RESULT_MODELS` holds).
Effective agent timeouts: 35 min for `explore`, `spec`, `validate_spec`, `plan`, `validate_plan`; 90 for `implement`;
45 for `review`.

**`integrate()`**: `Workflow("integrate", …)`:

| # | Phase | Kind | Declaration |
|---|---|---|---|
| 1 | `resolve` | AgentPhase | role `resolver`; inputs `branch, base_branch, merge_tip, conflict_files, verification`; result `ResolveResult`; gates `merge_gate.merge_completed_gate` (the bound method); retry `Retry(2, ("gate_failed", "schema_invalid"))`; timeout `agent_timeout(30)` (35 min) |
| 2 | `verify` | Step | equal to `task()`'s `verify` phase (same service, same gate) |

**Identity.** `Workflow.digest()` names a callable by `module.qualname`; a bound method reports its function's, so
the digest of `task()` (and of `integrate()`) is the same for two services built over different port instances. The
digest differs from `am`'s, whose callables lived in other modules; no recording stores a workflow digest (the only
match for `digest` in `tests/scenario/recordings/` outside `seams/` is the boolean `digest_matches` of
`detached_board.json`), so this is a finding, not a deviation.

**`check(workflow)`**:

1. For each distinct role of the workflow's agent phases, in declared order, call `roles.load(role)` once. A
   `RoleBundleError` is collected as `role_errors[role]`; any other exception propagates unchanged.
2. Call `workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=role_errors)`
   (`INPUT_NAMES` from `application/logic/prompt.py:145`).
3. Return `None`, or let the `WorkflowError` raise: `phase` names the first phase at fault, and for a role that did
   not load, `__cause__` is that role's `RoleBundleError`.

Observable consequences, each pinned by a test (§6): `check(task())` and `check(integrate())` pass when every role
loads; a role missing from the role files, or one whose load raises `RoleBundleError`, is refused naming its first
phase; an agent phase whose input is not in `INPUT_NAMES` and is no earlier phase is refused (and one whose input is
`merge_tip`, which only the real table holds, passes); an agent phase whose timeout equals `LAUNCHER_TIMEOUT` is
refused.

## 5. Files

| File | Part (`xarch where`) | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/agent_timeout.py` (new) | logic | §4.1 |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` (new) | services | §4.2 |
| `tests/modules/workflow/application/logic/test_agent_timeout.py` (new) | unit | the rule |
| `tests/modules/workflow/application/services/declared_workflows.py` (new) | test support, like `worktree_answers.py` | builds the service over fakes: `FakeGitPort`, `FakeFiles`, `FakeRepositoryLock`, `FakeScratch`, `FakeClock`, `FakeBoardPort`, `FakeCommandRunner`, `FakeSuiteLogs`, and `FakeRoleFiles` holding one valid `RoleBundle` per role of both workflows unless the caller passes its own |
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` (new) | integration | `check`, digest identity, timeouts, loops (`am` `test_declared.py` and the added tests) |
| `tests/modules/workflow/application/services/test_task_declared.py` (new) | integration | `task()`'s shape and its gates' verdicts (`am` `test_task.py`), and `test_prompt.md`'s waiting test |
| `tests/modules/workflow/application/services/test_integrate_declared.py` (new) | integration | `integrate()`'s shape, its gates and its brief (`am` `tests/workflow/test_integrate.py`) |
| `tests/modules/workflow/adapters/test_critic_briefs.py` (modify) | unit | the brief half of `am` `test_each_critic_brief_names_only_its_phases_inputs` |
| `docs/project/engine-test-map/test_declared.md`, `test_task.md`, `test_integrate.md` (rewrite) | | maps |
| `docs/project/engine-test-map/test_integrate_workflow.md` (new) | | map of `am` `tests/test_integrate_workflow.py` |
| `docs/project/engine-test-map/README.md`, `test_phases.md`, `test_prompt.md`, `test_loader.md` (modify) | | §7 |

The test file names avoid `test_integrate_workflow.py` and `test_task.py` so they cannot be read as the `am` files of
the same name. Every test file imports only what its tier allows (the services tests: services, logic, domain, ports,
`tests/fakes/`; never an adapter). A service test that only needs one service may construct it directly, as
`test_rollup.py` does.

## 6. Tests

Tier reasons: `agent_timeout` is a pure rule (unit). Everything that needs `task()` or `integrate()` needs service
instances over fakes, so it lives under `tests/modules/workflow/application/services/` (integration). The shipped
role files can be read only by an adapter test (unit tier, `adapters/`), which may not import a service: so a check
that needs both the real bundles and `task()` is split into two halves sharing a literal, and the joint gap is a
finding.

"Gates verdict" tests call the gate that the declared phase holds (taken from `task().phase(...).gates`, never imported
on its own) with keyword arguments taken by parameter name from a table the test writes out: the phase's own result
under `result` and under the phase's name, earlier results under their phase names, `branch`, `base_branch`,
`suite_cmds`, `allow_no_verification=False`, `caller_provided=False`, `provided_verification=None`. Results are real
result models dumped with `model_dump(mode="json")`, the values of `am` `test_task.py:311-415`. This proves the
verdicts on real dumped results, not that the runtime's table holds those keys (finding, §7).

### 6.1 `test_agent_timeout.py` (unit)

| Test | Proves | `am` row |
|---|---|---|
| launcher timeout is thirty minutes | `LAUNCHER_TIMEOUT == timedelta(minutes=30)` | declared:34 (part) |
| floor is launcher plus the one margin | `LAUNCHER_MARGIN == 5 min`; `AGENT_TIMEOUT_FLOOR == LAUNCHER_TIMEOUT + LAUNCHER_MARGIN == timedelta(seconds=2100)` | declared:55 |
| agent_timeout table | rows 20→floor, 35→floor, 36→36 min, 90→90 min, each with an `id` | declared:39 (part) |

### 6.2 `test_declared_workflows_service.py` (integration)

| Test | Proves | `am` row |
|---|---|---|
| both workflows pass the check | `check(task())`, `check(integrate())` return `None` with every role held | declared:29 |
| task agent timeouts | the seven timeouts of §4.2 | declared:39 |
| integrate agent timeout | `{"resolve": 35 min}` | declared:64 |
| each validation phase names its own critic | roles `spec_critic`, `plan_critic` | declared:83 |
| task critics loop back once | `Goto("spec", 1)`, `Goto("plan", 1)`; review has none; only those two loop; only `spec` and `plan` read `feedback`; their full input tuples | declared:88 |
| integrate declares no loop and no feedback | | declared:104 |
| a role that does not load is refused (table) | rows: role absent from the role files; role held as a `RoleBundleError`; each `WorkflowError.phase` is the role's first phase (`explore` for `explorer`, `resolve` for `resolver`), `__cause__` is the `RoleBundleError` | added |
| the real resolver table is checked (table) | an agent phase with input `nonsense` is refused naming it; one with input `merge_tip` (outside `test_phases`' stand-in set) passes | added |
| a timeout at the launcher timeout is refused | an agent phase with `timeout=LAUNCHER_TIMEOUT` | added |
| the declared roles are the eight shipped roles | the roles of `task()` and `integrate()` together are exactly `coder, explorer, plan_critic, planner, resolver, reviewer, spec_author, spec_critic`, the literal `SHIPPED` of `tests/modules/workflow/adapters/test_packaged_role_files.py`, whose `test_every_shipped_bundle_loads` is the other half | added |
| digest does not depend on the instances | two services over distinct fakes give equal `task().digest()` and equal `integrate().digest()` | added |

### 6.3 `test_task_declared.py` (integration)

One test per `am` row, names kept where they still read true:

- shape (moved): fourteen phases in order (59); worktree phase is `worktree.ensure` with `fast_forward` (64); no agent
  phase precedes `worktree`, with the non-vacuity of 7 agent phases (71); `plan_check` skips to `docs_commit` with
  `has_validated_plan` (88); `docs_commit` between `mark_validated` and `implement`, no args, gate `stale_branch_gate`,
  not best-effort (96); `mark_validated` between `validate_plan` and `implement`, no gates (120); rollup phases
  best-effort with their status (146, parametrised); verify runs the suite gated on passing (156); explore's gates
  and retry (165); spec's result and `writes` (175); plan's result and `writes` (191); every agent phase declares a
  result (201); review's three gates in order and inputs (210); the plan-hash gate is the adapter, not
  `plan_hash_gate` (225); implement is handed the plan hash last (235); no phase declares `plan_hash` before
  `docs_commit`, driven from `task()` (256); every declared result model is the one `RESULT_MODELS` holds, 7 checked
  (272); both validation phases declare `CriticResult` (287); the gate list is exactly the ten (phase, gate) pairs
  (449).
- critic inputs (reshaped, 295): `validate_spec.inputs == ("card", "spec_path")`, `validate_plan.inputs ==
  ("spec_path", "plan_path")`. The other half is in §6.5.
- gates verdicts (reshaped): every gate passes on a healthy run (479, parametrised over the ten pairs, ids by gate
  name); `review_gate` blocks a dumped zero commit count (486) and an untagged count (498); `plan_hash_gate_adapter`
  warns naming both hashes (508); `exploration_output_gate` passes with `{"fullSuite": SUITE}` (530) and catches the
  implausible suite `["a"]` (543); `critic_blockers_gate` blocks on both validation phases (553); 
  `verification_passed_gate` blocks a red suite (566); `implement_blocked_gate` blocks a dumped blocked result (575).
  Expected verdicts are `am`'s, verbatim.
- from `test_prompt.md`: `test_the_real_review_brief_carries_the_hash_docs_commit_recorded`:
  `render_prompt(task().phase("review"), context)` with `docs_commit: {"plan_hash": PLAN_HASH}` in the context renders
  a `plan_hash` section equal to `PLAN_HASH` (`am` `tests/test_prompt.py:1223`; the context keys as
  `tests/modules/workflow/application/logic/test_prompt.py` builds them).

### 6.4 `test_integrate_declared.py` (integration)

Moved: resolve then verify, no `worktree` phase (47); resolve is the resolver with `merge_gate.merge_completed_gate`
(the injected instance's bound method), `ResolveResult` (and `RESULT_MODELS["ResolveResult"]`), no `writes`, its
retry (60); verify equals `task()`'s verify from the same service (72); the gate list is exactly
`[("resolve", merge_completed_gate), ("verify", verification_passed_gate)]` (137).
Reshaped: no resolve input is produced by another phase (`RESOLVE_INPUTS` is the test's literal
`("branch", "base_branch", "merge_tip", "conflict_files", "verification")`, also asserted equal to
`integrate().phase("resolve").inputs`; `not set(RESOLVE_INPUTS) & set(INPUT_PRODUCERS)`; the
reserved-key half is left, 84); `verification_passed_gate` passes a green suite `{"passed": True, "verified": [],
"detail": ""}` (172); every resolve input renders through the shipped table: `render_prompt(integrate().phase("resolve"),
context)` with `branch`, `base`, `merge_tip`, `conflict_files`, `commands` set by hand gives inputs in order, the
header `# phase: resolve\n# role: resolver\n`, and the five section bodies of `am` (180).

### 6.5 `test_critic_briefs.py` (unit, adapter; modify)

Add `test_each_critic_brief_names_only_its_phases_inputs`, parametrised `spec_critic → ("card", "spec_path")`,
`plan_critic → ("spec_path", "plan_path")`: the set of `` `## (\w+)` `` matches in the shipped bundle's `system`
(through the existing `shipped(role)`) is non-empty and a subset of the tuple.

### 6.6 What is `left`

| `am` row | Reason, closing |
|---|---|
| declared:34 `test_launcher_timeout_is_the_dispatch_default` | the dispatch half: `DEFAULT_TIMEOUT` is not in this card's base; names the §6.1 test (finding) |
| declared:69 `test_integrate_reuses_the_task_timeout_floor` | a source scan; one `agent_timeout` serves both workflows by construction |
| declared:77 `test_declared_modules_never_import_pygents` | held by `xarch check --strict` (`pygents-only-in-workflow`; services may import no library) |
| integrate:84 (reserved-key half), integrate:153, integrate:162, integrate:195 | `walk.RESERVED_CONTEXT_KEYS`, `bind_arguments`, `gate_values`, `subtask_context` do not exist (finding) |
| task:467 `test_every_gate_binds_every_parameter_against_real_results` | as above (finding) |
| all six of `tests/test_integrate_workflow.py` | need `run_subtask` and the runner of an agent phase over a real git conflict (finding) |

Count: `test_declared.md` 7 mapped, 3 left, 5 added; `test_task.md` 29 mapped, 1 left; `test_integrate.md` 6 mapped,
4 left (integrate:84 is `left` naming its test, as a part-proof counts left); `test_integrate_workflow.md` 0 mapped, 6
left.

## 7. Maps and findings

Row format, verdict words and the `path::name` references (with parametrised ids, as `test_phases.md` l. 38 does)
follow `docs/project/engine-test-map/README.md` l. 7-21. Every row of the three rewritten maps changes from the
milestone-1 `left` rows; the `## Where each class went` sections name the new places (`task.py` →
`DeclaredWorkflowsService.task` and `logic/agent_timeout.py`; `integrate.py` → `DeclaredWorkflowsService.integrate`).
Each map's `Source:` line names card `6eaf7a21` next to `a7d41c09`.

New findings (every entry ends with one of the closings `tests/architecture/test_findings_name_their_closing.py`
accepts):

- `test_declared.md`:
  1. `LAUNCHER_TIMEOUT` is declared as 1800 s, not derived from dispatch's `DEFAULT_TIMEOUT`, which is not in this
     card's base; no test proves the two agree. Milestone 4: the first card whose base holds both, at the latest
     card `b71967cd` (03.4.7.1).
  2. No single test checks `task()` and `integrate()` against the shipped bundles through `PackagedRoleFiles`: no
     tier may import both a service and an adapter. The two halves are §6.2's "declared roles are the eight shipped
     roles" and `test_every_shipped_bundle_loads`. Milestone 5: the wiring of `bootstrap/` that hands the service
     `PackagedRoleFiles`, and the `run` command's acceptance tests.
  3. The workflows are built by a service from bound methods, not declared as module constants; the digest names
     `<module>.<Class>.<method>` and differs from `am`'s; no recording stores a workflow digest. None, by design.
- `test_task.md`:
  1. Binding (rows 467, and the table of 479 and the verdict rows, which bind from the test's own table): no test
     proves that the runtime's table holds every parameter `task()`'s gates take. Milestone 4, cards `c4d3cf88`
     (03.4.6.3) and `ce03275f` (03.4.6.4).
  2. The critic-brief check (row 295) is split in two tests, one per tier. None, by design.
- `test_integrate.md`:
  1. Binding (rows 84, 153, 162, 195): reserved context keys, the merge gate binding the integration worktree, and
     verify binding the synthetic subtask's `card` are not proved. Milestone 4, cards `c4d3cf88` (03.4.6.3) and
     `ce03275f` (03.4.6.4).
- `test_integrate_workflow.md` (new file, all six rows `left`):
  1. The integrate workflow end to end (a resolver that finishes the merge, leftover markers retried once with the
     gate's feedback, a resolved claim without a finished merge, a schema failure twice, a red suite after resolve, a
     missing `merge_tip`) is not proved. Milestone 4, card `e12a99f9` (03.4.6.7).

Closed by this card (rewrite the closing of each; keep its number and link):

- `test_phases.md` Finding 1 and README Finding 5: `DeclaredWorkflowsService.check` loads every role through
  `RoleFiles` and passes the errors as `role_errors`; a missing or broken bundle is refused (§6.2); `PackagedRoleFiles`
  raising `RoleBundleError` and honouring a root is proved by `test_packaged_role_files.py`. "Closed by card
  `6eaf7a21`."
- `test_phases.md` Finding 2 and README Finding 6: `check` passes `INPUT_NAMES` (§6.2, the `merge_tip` row). "Closed
  by card `6eaf7a21`."
- `test_loader.md` Finding 3 and README Finding 17: `RoleFiles` has its first user, `DeclaredWorkflowsService.check`.
  "Closed by card `6eaf7a21`."
- `test_prompt.md` Finding 6 and README Finding 38, and `test_prompt.md`'s row
  `test_the_real_review_brief_carries_the_hash_docs_commit_recorded:1223` (`left` → `moved`, naming §6.3's test).
  "Closed by card `6eaf7a21`."

README milestone 1 table: `test_declared` 10 / 7 / 3 / 5; `test_integrate` 10 / 6 / 4 / 0; `test_task` 30 / 29 / 1 /
0; `test_prompt` 87 / 83 / 4 / 0; Total 652 / 629 / 23 / 45. Replace the paragraph "`test_declared.md`,
`test_integrate.md` and `test_task.md` are `left` as a whole …" with one saying what is left and why (binding, S6), and
drop those three names from the "have no findings" line. Add the new findings under their map headings in the README's
findings list, numbered after the last, each with its closing and link, as the list does.

`docs/project/engine-deviations.md`: no section, unless the implementer fixes a defect; then one section in the
file's style (the `am` behaviour, the `unlit` behaviour, what it differs from, the commit, the line for milestone 5).

## 8. Done when

- `task()` and `integrate()` declare exactly §4.2; `check` behaves as §4.2.
- The tests of §6 exist and pass; the maps and findings of §7 are written and the three meta-tests pass.
- `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
