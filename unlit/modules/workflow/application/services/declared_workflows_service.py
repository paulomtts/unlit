"""The `task`, `integrate` and `repair` workflows, built from the steps of the services they are given, and the check
that a workflow may run."""

from collections.abc import Mapping
from dataclasses import replace

from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT
from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.compose_flow import compose_flow
from unlit.modules.workflow.application.logic.flow_lines import flow_line
from unlit.modules.workflow.application.logic.phase_role import base_role, phase_role
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.read_flow import read_flow
from unlit.modules.workflow.application.logic.read_phase import read_phase
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import TaskExplained, WorkflowDescription
from unlit.modules.workflow.domain.declaration import DeclarationProblem, Flow, FlowPlan, Registry, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowDeclarationError, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.results import FixResult
from unlit.modules.workflow.domain.roles import RoleBundle


class DeclaredWorkflowsService:
    """Builds the declared workflows over the services it holds, and refuses a workflow that must not run."""

    def __init__(
        self,
        worktree: WorktreeService,
        plan_check: PlanCheckService,
        docs_commit: DocsCommitService,
        rollup: RollupService,
        verify: VerifyService,
        merge_gate: MergeGateService,
        checks: CheckService,
        roles: RoleFiles,
    ) -> None:
        self._worktree = worktree
        self._plan_check = plan_check
        self._docs_commit = docs_commit
        self._rollup = rollup
        self._verify = verify
        self._merge_gate = merge_gate
        self._checks = checks
        self._roles = roles

    def describe(
        self, max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None
    ) -> tuple[WorkflowDescription, ...]:
        """Each declared workflow with its name, its digest and its agent phase names: with no `max_fixes`, `task` then
        `integrate`; with a `max_fixes` of at least 1, `task(max_fixes)`, `integrate`, then `repair(max_fixes)`. With
        `task_edits`, `task` and `repair` are those of `task(max_fixes, task_edits)` and
        `repair(max_fixes, task_edits)`, and it raises what `task` raises for them. Builds the workflows and nothing
        else."""
        if max_fixes is None:
            workflows: tuple[Workflow, ...] = (self.task(None, task_edits), self.integrate())
        else:
            workflows = (
                self.task(max_fixes, task_edits), self.integrate(), self.repair(max_fixes, task_edits)
            )
        return tuple(WorkflowDescription(each.name, each.digest(), agent_phase_names(each)) for each in workflows)

    def task(self, max_fixes: int | None = None, edits: Mapping[str, object] | None = None) -> Workflow:
        """The `task` workflow, its steps the bound methods of the held services; two calls with equal `max_fixes` and
        equal `edits` give equal workflows. `edits` is never changed.

        With no `edits` and no `max_fixes`, the fourteen phases from `worktree` to `mark_done`. With a `max_fixes` of
        at least 1, seventeen: `check`, `fix` and `recheck` between `review` and `verify`, `check` skipping to `verify`
        on a clean report, `recheck` passing only on a clean report over a worktree that holds nothing uncommitted, and
        the fixer running at most `max_fixes` times.

        With `edits`, one flow's document of any type, the workflow named `task` that the flow composes into, the check
        phases directly after its last work step when `max_fixes` is given, `recheck` capped as above; `{}` gives the
        workflow of no `edits`. The first of these stages with problems raises one `WorkflowDeclarationError` holding
        that stage's problems only, in its order: the flow's form (`read_flow`), its composition (`compose_flow`), each
        composed table (`read_phase`, keys `step.<name>.<path>`, every table's problems together), and the whole
        workflow (`check`: its `WorkflowError` becomes the one problem `("", <its text>)`, that error the `__cause__`).
        Any other exception of `check` propagates unchanged."""
        if edits is not None:
            return self._compose(max_fixes, edits)[0]
        workflow = read_bundled(TASK, self.registry()).workflow
        if max_fixes is None:
            return workflow
        at = workflow.phase_names.index("verify")
        return Workflow(workflow.name, workflow.phases[:at] + self._check_phases(max_fixes) + workflow.phases[at:])

    def explain(
        self, max_fixes: int | None, edits: Mapping[str, object] | None
    ) -> tuple[Workflow, FlowPlan]:
        """`task(max_fixes, edits)` and the `FlowPlan` it was composed from: its tables, the built-in steps it leaves
        out and its warnings. With no `edits`, the plan of the empty flow, which leaves nothing out and warns of
        nothing; it then loads no role file. It raises what `task(max_fixes, edits)` raises."""
        if edits is not None:
            return self._compose(max_fixes, edits)
        return self.task(max_fixes), self._plan(max_fixes, Flow(None, None, (), True, {}))

    def explain_task(self, max_fixes: int | None, edits: Mapping[str, object] | None) -> TaskExplained:
        """`explain(max_fixes, edits)` line by line: one `flow_line` per phase of the workflow, in order, each built
        from the phase, the plan's table of the same name and, for an agent phase, the bundle it runs on, `phase_role`
        of the bundle `base_role` names, with no harness; then the plan's `left_out` and `warnings`, and the workflow's
        digest. Each bundle is loaded once and `names()` asked at most once. It raises what `explain` raises; a role
        whose load fails raises that error."""
        workflow, plan = self.explain(max_fixes, edits)
        tables = {str(table["name"]): table for table in plan.tables}
        bundles: list[str] | None = None
        loaded: dict[str, RoleBundle] = {}
        lines = []
        for phase in workflow.phases:
            role: RoleBundle | None = None
            if isinstance(phase, AgentPhase):
                if bundles is None:
                    bundles = self._roles.names()
                name = base_role(phase, bundles)
                if name not in loaded:
                    loaded[name] = self._roles.load(name)
                role = phase_role(phase, loaded[name], "")
            lines.append(flow_line(phase, tables[phase.name], role))
        return TaskExplained(tuple(lines), plan.left_out, plan.warnings, workflow.digest())

    def integrate(self) -> Workflow:
        """The `integrate` workflow: `resolve`, judged by the held merge gate, then the `task` workflow's `verify`; two
        calls give equal workflows."""
        return read_bundled(INTEGRATE, self.registry()).workflow

    def repair(self, max_fixes: int, edits: Mapping[str, object] | None = None) -> Workflow:
        """The `repair` workflow: the checked `task`'s `fix` then `recheck` for a `max_fixes` of at least 1, equal to
        those of `task(max_fixes, edits)` but that `fix` reads no `plan_hash` and has no `trailer` note, since no
        `docs_commit` runs before it, and has no `on_fail` naming a phase other than `fix` and `recheck`; its caller
        seeds the context key `check`. With `edits`, it raises what
        `task(max_fixes, edits)` raises. Two calls with equal `max_fixes` and equal `edits` give equal workflows."""
        if edits is not None:
            phases = {phase.name: phase for phase in self.task(max_fixes, edits).phases}
            if "fix" in phases and "recheck" in phases:
                return Workflow("repair", (_repaired(phases["fix"]), phases["recheck"]))
        return Workflow("repair", self._check_phases(max_fixes)[1:])

    def registry(self, checked: bool = False) -> Registry:
        """The words a declaration may use and the code each stands for, bound to the held services: every word `task()`
        and `integrate()` use, with the very code they use, and the steps `commit_plan`, `commit_spec` and
        `run_commands` (whose `step_commands` a declaration sets as a list of texts) and the gate `review_commits`, which
        no bundled workflow uses; with `checked`, also the step `run_check`, the gates `no_findings`,
        `protected_untouched`, `fix_committed`, the predicate `check_is_clean` and the result `fix` of `task(max_fixes)`.
        The entries `run_suite` and `run_commands` are heavy and no other is. Each call returns a new `Registry` with new
        tables; two calls with the same `checked` compare equal."""
        steps = {
            "ensure_worktree": StepEntry(self._worktree.ensure, {"fast_forward": (True, False)}),
            "set_card_status": StepEntry(self._rollup.set_status, {"status": ("in_progress", "done")}),
            "find_validated_plan": StepEntry(self._plan_check.find_validated_plan),
            "mark_validated": StepEntry(self._plan_check.mark_validated),
            "commit_documents": StepEntry(self._docs_commit.commit_documents),
            "commit_plan": StepEntry(self._docs_commit.commit_plan),
            "commit_spec": StepEntry(self._docs_commit.commit_spec),
            "run_suite": StepEntry(self._verify.run_suite, heavy=True),
            "run_commands": StepEntry(self._verify.run_commands, texts=("step_commands",), heavy=True),
        }
        gates = {**GATES, "merge_completed": self._merge_gate.merge_completed_gate}
        predicates = dict(PREDICATES)
        results = dict(RESULTS)
        if checked:
            steps["run_check"] = StepEntry(self._checks.run)
            gates |= {
                "no_findings": no_findings_gate,
                "protected_untouched": self._checks.protected_untouched_gate,
                "fix_committed": self._checks.fix_committed_gate,
            }
            predicates["check_is_clean"] = check_is_clean
            results["fix"] = FixResult
        return Registry(steps, gates, predicates, results)

    def check(self, workflow: Workflow) -> None:
        """Refuse `workflow` with a `WorkflowError` naming the first phase at fault, or return `None`.

        Each distinct role of its agent phases is loaded once, in declared order, except a role that is not one of the
        role files' `names()` and whose every phase has a `prompt`: such a step runs on the reviewer's bundle and is not
        loaded. `names()` is asked at most once. A role whose load raises `RoleBundleError` is refused, that error the
        refusal's `__cause__`, and any other exception of the load propagates as it is. The inputs are checked against
        `INPUT_NAMES` and every timeout against `LAUNCHER_TIMEOUT`.
        """
        agents = [phase for phase in workflow.phases if isinstance(phase, AgentPhase)]
        bundles: list[str] | None = None
        role_errors: dict[str, Exception] = {}
        for role in dict.fromkeys(phase.role for phase in agents):
            if all(phase.prompt is not None for phase in agents if phase.role == role):
                if bundles is None:
                    bundles = self._roles.names()
                if role not in bundles:
                    continue
            try:
                self._roles.load(role)
            except RoleBundleError as error:
                role_errors[role] = error
        workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=role_errors)

    def _check_phases(self, max_fixes: int) -> tuple[Step | AgentPhase, ...]:
        check, fix, recheck = read_bundled(
            {"name": "check", "phases": CHECK_PHASES}, self.registry(checked=True)
        ).workflow.phases
        return check, fix, _capped(recheck, max_fixes)

    def _compose(self, max_fixes: int | None, edits: object) -> tuple[Workflow, FlowPlan]:
        """The `task` workflow `edits` composes into and its plan, as `task` describes; raises what `task` raises."""
        flow, problems = read_flow(edits)
        if flow is None:
            raise WorkflowDeclarationError(problems)
        plan = self._plan(max_fixes, flow)
        registry = self.registry(checked=max_fixes is not None)
        phases: list[Step | AgentPhase] = []
        found: list[DeclarationProblem] = []
        for table in plan.tables:
            phase, problems = read_phase(table, registry, key=f"step.{table['name']}", bundled=True)
            found.extend(problems)
            if phase is not None:
                phases.append(phase if max_fixes is None or phase.name != "recheck" else _capped(phase, max_fixes))
        if found:
            raise WorkflowDeclarationError(found)
        workflow = Workflow("task", tuple(phases))
        try:
            self.check(workflow)
        except WorkflowError as error:
            raise WorkflowDeclarationError([DeclarationProblem("", str(error))]) from error
        return workflow, plan

    def _plan(self, max_fixes: int | None, flow: Flow) -> FlowPlan:
        """The plan `compose_flow` gives for `flow` over the bundled `task` tables, with the check tables when
        `max_fixes` is given; a `WorkflowDeclarationError` with its problems when it gives none."""
        plan, problems = compose_flow(TASK["phases"], CHECK_PHASES if max_fixes is not None else (), flow)
        if plan is None:
            raise WorkflowDeclarationError(problems)
        return plan


def _capped(phase: Step | AgentPhase, max_fixes: int) -> Step | AgentPhase:
    """`phase` going back to `fix` at most `max_fixes - 1` times on a failure, or not at all for a `max_fixes` of 1."""
    return replace(phase, on_fail=Goto("fix", max_fixes - 1) if max_fixes > 1 else None)


_REPAIR_PHASES = ("fix", "recheck")


def _repaired(fix: Step | AgentPhase) -> Step | AgentPhase:
    """`fix` as the `repair` walk runs it, after no `docs_commit` and with only `fix` and `recheck`: an agent phase
    without the input `plan_hash`, without the note `trailer`, and without an `on_fail` naming any other phase; any
    other phase as it is."""
    if not isinstance(fix, AgentPhase):
        return fix
    on_fail = fix.on_fail if fix.on_fail is not None and fix.on_fail.phase in _REPAIR_PHASES else None
    return replace(fix, inputs=tuple(name for name in fix.inputs if name != "plan_hash"),
                   notes=tuple(note for note in fix.notes if note != "trailer"), on_fail=on_fail)
