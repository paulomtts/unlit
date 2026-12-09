"""The `task`, `integrate` and `repair` workflows, built from the steps of the services they are given, and the check
that a workflow may run."""

from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.application.logic.bundled_workflows import INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import WorkflowDescription
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Retry, Step, Workflow
from unlit.modules.workflow.domain.results import FixResult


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

    def describe(self, max_fixes: int | None = None) -> tuple[WorkflowDescription, ...]:
        """Each declared workflow with its name, its digest and its agent phase names: with no `max_fixes`, `task` then
        `integrate`; with a `max_fixes` of at least 1, `task(max_fixes)`, `integrate`, then `repair(max_fixes)`. Builds
        the workflows and nothing else."""
        workflows = (self.task(), self.integrate()) if max_fixes is None else (
            self.task(max_fixes), self.integrate(), self.repair(max_fixes)
        )
        return tuple(WorkflowDescription(each.name, each.digest(), agent_phase_names(each)) for each in workflows)

    def task(self, max_fixes: int | None = None) -> Workflow:
        """The `task` workflow, its steps the bound methods of the held services; two calls with the same `max_fixes`
        give equal workflows.

        With no `max_fixes`, the fourteen phases from `worktree` to `mark_done`. With a `max_fixes` of at least 1,
        seventeen: `check`, `fix` and `recheck` between `review` and `verify`, `check` skipping to `verify` on a clean
        report, and the fixer running at most `max_fixes` times."""
        workflow = read_bundled(TASK, self.registry()).workflow
        if max_fixes is None:
            return workflow
        at = workflow.phase_names.index("verify")
        checked = (
            Step("check", self._checks.run, when=check_is_clean, skip_to="verify"),
            *self._fix_and_recheck(max_fixes),
        )
        return Workflow(workflow.name, workflow.phases[:at] + checked + workflow.phases[at:])

    def integrate(self) -> Workflow:
        """The `integrate` workflow: `resolve`, judged by the held merge gate, then the `task` workflow's `verify`; two
        calls give equal workflows."""
        return read_bundled(INTEGRATE, self.registry()).workflow

    def repair(self, max_fixes: int) -> Workflow:
        """The `repair` workflow: the checked `task`'s `fix` then `recheck` for a `max_fixes` of at least 1, equal to
        those of `task(max_fixes)`; its caller seeds the context key `check`. Two calls with the same `max_fixes` give
        equal workflows."""
        return Workflow("repair", self._fix_and_recheck(max_fixes))

    def registry(self, checked: bool = False) -> Registry:
        """The words a declaration may use and the code each stands for, the very code `task()` and `integrate()` use;
        with `checked`, also the step `run_check`, the gates `no_findings`, `protected_untouched`, `fix_committed`, the
        predicate `check_is_clean` and the result `fix` of `task(max_fixes)`. Each call returns a new `Registry` with
        new tables; two calls with the same `checked` compare equal."""
        steps = {
            "ensure_worktree": StepEntry(self._worktree.ensure, {"fast_forward": (True, False)}),
            "set_card_status": StepEntry(self._rollup.set_status, {"status": ("in_progress", "done")}),
            "find_validated_plan": StepEntry(self._plan_check.find_validated_plan),
            "mark_validated": StepEntry(self._plan_check.mark_validated),
            "commit_documents": StepEntry(self._docs_commit.commit_documents),
            "run_suite": StepEntry(self._verify.run_suite),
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

        Each distinct role of its agent phases is loaded once, in declared order; a role whose load raises
        `RoleBundleError` is refused, that error the refusal's `__cause__`, and any other exception of the load
        propagates as it is. The inputs are checked against `INPUT_NAMES` and every timeout against `LAUNCHER_TIMEOUT`.
        """
        role_errors: dict[str, Exception] = {}
        for role in dict.fromkeys(phase.role for phase in workflow.phases if isinstance(phase, AgentPhase)):
            try:
                self._roles.load(role)
            except RoleBundleError as error:
                role_errors[role] = error
        workflow.validate(launcher_timeout=LAUNCHER_TIMEOUT, input_names=INPUT_NAMES, role_errors=role_errors)

    def _fix_and_recheck(self, max_fixes: int) -> tuple[AgentPhase, Step]:
        fix = AgentPhase(
            "fix",
            role="fixer",
            inputs=("branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"),
            result=FixResult,
            gates=(self._checks.protected_untouched_gate, self._checks.fix_committed_gate),
            retry=Retry(2, ("schema_invalid",)),
            timeout=agent_timeout(30),
        )
        recheck = Step(
            "recheck",
            self._checks.run,
            gates=(no_findings_gate,),
            on_fail=Goto("fix", max_fixes - 1) if max_fixes > 1 else None,
        )
        return fix, recheck
