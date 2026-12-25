from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.dispatch import timeout_for
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.note_card import note_path
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.application.logic.protected_paths import prompt_paths, protected_entries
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
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import AgentSettings, WalkSubtask
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import NextTurn, SavedCheckpoint
from unlit.modules.workflow.domain.declaration import FlowPlan
from unlit.modules.workflow.domain.dispatch import RunnerSettings
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

REPAIR_NEEDS_CHECKER = "the repair workflow needs a checker, and the walk was given none"
NO_VERIFICATION = "no verification: this flow has no verify step, so no suite ran on {branch}"
"""The warning a `task` walk with a flow that has no `verify` step ends with."""


class WalkService:
    """Prepares one subtask's walk, refusing it before anything runs, and hands it to the engine."""

    def __init__(
        self,
        *,
        engine: SubtaskEngine,
        workflows: DeclaredWorkflowsService,
        worktree: WorktreeService,
        files: Files,
        repo_docs: RepoDocReader,
        agent_runner: Callable[[RunnerSettings, StopSignal], AgentRunnerService],
        checkpoints: Callable[[RunPlace], CheckpointService],
        steps: Callable[[StepSettings, StopSignal | None], StepRunnerService],
        clock: Clock,
        project_caps: ProjectCaps,
    ) -> None:
        self._engine = engine
        self._workflows = workflows
        self._worktree = worktree
        self._files = files
        self._repo_docs = repo_docs
        self._agent_runner = agent_runner
        self._checkpoints = checkpoints
        self._steps = steps
        self._clock = clock
        self._project_caps = project_caps

    def walk(self, cmd: WalkSubtask) -> SubtaskSummary:
        """Walk the subtask `cmd` names through its workflow and return the engine's summary, `resumed_at` set.

        The workflow is `repair` for `cmd.max_fixes`; `integrate`; or `task`, the checked `task` for `cmd.max_fixes`
        when `cmd.check_commands` is not empty. With `cmd.task_edits`, `task` and `repair` are those the flow composes
        into (`integrate` does not read it), and a flow that does not resolve raises `WorkflowDeclarationError` before
        anything is recorded, run or asked of git. A `repair` walk with no `cmd.check_commands` raises `EngineError`
        (no phase) before the flow is read. Nothing is recorded, run or asked of git before the engine is called, but a resume's
        worktree check. The binding is the subtask's context, then `cmd.extra_context`, then the workflow's document
        paths, then `repo_documents`, the conventions documents read through the `RepoDocReader` (the subtask's worktree
        when its folder exists, else the repository); with `cmd.check_commands`, `checks` (those commands, as a list) and
        `protected` (`protected_entries` of `cmd.protected`, followed, with `cmd.task_edits` and for a `task` or `repair`
        walk, by the prompt path of every table of the flow's plan, each normalized and once) follow last,
        over any extra key of those names,
        and a protected path `protected_entries` refuses raises its `ValueError`. An extra key the engine owns raises
        `EngineError` (no phase), and so does an unresolvable document path. A resume saved under another digest of the
        workflow raises `CheckpointMismatch`. A resume whose worktree folder is missing asks git to add it again: a
        branch that survived keeps the resume, with one warning; a gone branch or an error declines it, with one warning,
        and the walk starts over; the check never raises. A kept resume continues from the saved agent with its floor
        and names its pending phase as `resumed_at` (`None` when it holds no turn); a declined one is a fresh walk. An
        agent phase's launcher timeout is the run's `harness_timeouts` entry for it, else its `limit`, else the run's
        `harness_timeout`, else the default. The walk's step runner is given `cmd.stop`, so a stop ends a heavy step's
        wait for a `gate` slot and the walk parks before that step; with no stop that wait is never ended by one. The
        walk's agent launches claim their `agent` slots with at most the `agents_max` of the profile of `cmd.repo_dir`
        held by this process, and its heavy steps their `gate` slots with at most its `gates_max`; one not set is no
        project ceiling. A step that declares `nice` runs at the profile's `gate_nice` when it sets one. The profile is
        read once per repository and process; one that cannot be read caps nothing and adds one warning, after any
        resume warning. The saved agent's name is freed before the walk. The summary's warnings are the engine's, then
        every warning the walk's agent runner collected, then, for a `task` walk with `cmd.task_edits` whose workflow
        has no `verify` phase, one `NO_VERIFICATION` warning naming the subtask's branch. When `cmd.card` declares a note
        (`note_path`) and the subtask has a worktree, the summary's `results` holds `"note": {"path": str(<worktree> /
        <declared path>)}`, whatever its status, unless it already holds a `"note"` entry; no file is read for it. The
        engine's `EngineError` and `JournalBusy` propagate.
        """
        workflow, flow_plan = self._workflow(cmd)
        binding = self._binding(cmd, workflow, flow_plan)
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
        launcher_timeout = partial(self._launcher_timeout, workflow, cmd.agents)
        plan = WalkPlan(
            self._deps(cmd, workflow, warnings, adopt),
            binding,
            f"{cmd.run.run_id}:{cmd.subtask.card_id}",
            saved_agent,
            stale_name,
            launcher_timeout,
        )
        summary = self._engine.walk(plan)
        summary.warnings = [*summary.warnings, *plan.deps.agent_runner.warnings, *self._unverified(cmd, workflow)]
        summary.resumed_at = resumed_at
        note = self._note(cmd)
        if note is not None:
            summary.results.setdefault("note", note)
        return summary

    def _workflow(self, cmd: WalkSubtask) -> tuple[Workflow, FlowPlan | None]:
        if cmd.workflow == "repair":
            if not cmd.check_commands:
                raise EngineError(REPAIR_NEEDS_CHECKER)
            repair = self._workflows.repair(cmd.max_fixes, cmd.task_edits)
            if cmd.task_edits is None:
                return repair, None
            return repair, self._workflows.explain(cmd.max_fixes, cmd.task_edits)[1]
        if cmd.workflow == "integrate":
            return self._workflows.integrate(), None
        max_fixes = cmd.max_fixes if cmd.check_commands else None
        if cmd.task_edits is None:
            return self._workflows.task(max_fixes), None
        return self._workflows.explain(max_fixes, cmd.task_edits)

    def _binding(self, cmd: WalkSubtask, workflow: Workflow, flow_plan: FlowPlan | None) -> dict[str, Any]:
        binding = subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)
        refused = reserved_keys_error(cmd.extra_context)
        if refused is not None:
            raise refused
        binding.update(cmd.extra_context)
        binding.update(document_paths(workflow, cmd.card))
        binding["repo_documents"] = self._repo_docs.read(cmd.subtask.worktree_path, cmd.repo_dir)
        if cmd.check_commands:
            protected = protected_entries(cmd.protected)
            if flow_plan is not None:
                protected = protected_entries([*protected, *prompt_paths(flow_plan)])
            binding.pop("checks", None)
            binding.pop("protected", None)
            binding["checks"] = list(cmd.check_commands)
            binding["protected"] = protected
        return binding

    @staticmethod
    def _unverified(cmd: WalkSubtask, workflow: Workflow) -> list[str]:
        if cmd.workflow != "task" or cmd.task_edits is None or "verify" in workflow.phase_names:
            return []
        return [NO_VERIFICATION.format(branch=cmd.subtask.branch)]

    @staticmethod
    def _note(cmd: WalkSubtask) -> dict[str, str] | None:
        declared = note_path(cmd.card)
        worktree = cmd.subtask.worktree_path
        if declared is None or worktree is None:
            return None
        return {"path": str(Path(worktree) / declared)}

    @staticmethod
    def _launcher_timeout(workflow: Workflow, agents: AgentSettings, name: str) -> float:
        phase = workflow.phase(name)
        limit = phase.limit if isinstance(phase, AgentPhase) else None
        declared = None if limit is None else limit.total_seconds()
        return timeout_for(name, agents.harness_timeouts, agents.harness_timeout, declared)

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
        caps, warning = self._project_caps.caps(cmd.repo_dir)
        if warning is not None:
            warnings.append(warning)
        settings = RunnerSettings(
            story_id=cmd.story_id,
            card_id=cmd.subtask.card_id,
            run_folder=cmd.run.folder,
            launcher_mode=agents.launcher_mode,
            harness_map=agents.harness_map,
            harness_timeout=agents.harness_timeout,
            harness_timeouts=agents.harness_timeouts,
            max_limit_wait_hours=agents.max_limit_wait_hours,
            agents_max=caps.agents_max,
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
            steps=self._steps(
                StepSettings(cmd.story_id, cmd.subtask, cmd.run, gates_max=caps.gates_max, gate_nice=caps.gate_nice),
                cmd.stop,
            ),
            render=render_prompt,
            turn_allowance=turn_allowance(settings),
            cut_ref=partial(self._worktree.cut_ref, str(cmd.repo_dir)),
        )
