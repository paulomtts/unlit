from collections.abc import Callable, Mapping
from functools import partial
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.dispatch import timeout_for
from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.application.logic.limit_wait import turn_allowance
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.application.logic.protected_paths import protected_entries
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
from unlit.modules.workflow.application.ports.repo_doc_reader import RepoDocReader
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
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError
from unlit.modules.workflow.domain.phases import Workflow
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

REPAIR_NEEDS_CHECKER = "the repair workflow needs a checker, and the walk was given none"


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
        steps: Callable[[StepSettings], StepRunnerService],
        clock: Clock,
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

    def walk(self, cmd: WalkSubtask) -> SubtaskSummary:
        """Walk the subtask `cmd` names through its workflow and return the engine's summary, `resumed_at` set.

        The workflow is `repair` for `cmd.checks.max_fixes`; `integrate`; or `task`, the checked `task` for
        `cmd.checks.max_fixes` when `cmd.checks` is set. A `repair` walk with no `cmd.checks` raises `EngineError` (no
        phase) before anything else. Nothing is recorded, run or asked of git before the engine is called, but a resume's
        worktree check. The binding is the subtask's context, then `cmd.extra_context`, then the workflow's document
        paths, then `repo_documents`, the conventions documents read through the `RepoDocReader` (the subtask's worktree
        when its folder exists, else the repository); with `cmd.checks` set, `checks` (its commands, as a list) and
        `protected` (`protected_entries` of its protected paths) follow last, over any extra key of those names, and a
        protected path `protected_entries` refuses raises its `ValueError`. An extra key the engine owns raises
        `EngineError` (no phase), and so does an unresolvable document path. A resume saved under another digest of the
        workflow raises `CheckpointMismatch`. A resume whose worktree folder is missing asks git to add it again: a
        branch that survived keeps the resume, with one warning; a gone branch or an error declines it, with one warning,
        and the walk starts over; the check never raises. A kept resume continues from the saved agent with its floor
        and names its pending phase as `resumed_at` (`None` when it holds no turn); a declined one is a fresh walk.
        Either way the saved agent's name is freed before the walk. The summary's warnings are the engine's, then every
        warning the walk's agent runner collected. The engine's `EngineError` and `JournalBusy` propagate.
        """
        workflow = self._workflow(cmd)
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
        summary.warnings = [*summary.warnings, *plan.deps.agent_runner.warnings]
        summary.resumed_at = resumed_at
        return summary

    def _workflow(self, cmd: WalkSubtask) -> Workflow:
        checks = cmd.checks
        if cmd.workflow == "repair":
            if checks is None:
                raise EngineError(REPAIR_NEEDS_CHECKER)
            return self._workflows.repair(checks.max_fixes)
        if cmd.workflow == "integrate":
            return self._workflows.integrate()
        return self._workflows.task(None if checks is None else checks.max_fixes)

    def _binding(self, cmd: WalkSubtask, workflow: Workflow) -> dict[str, Any]:
        binding = subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)
        refused = reserved_keys_error(cmd.extra_context)
        if refused is not None:
            raise refused
        binding.update(cmd.extra_context)
        binding.update(document_paths(workflow, cmd.card))
        binding["repo_documents"] = self._repo_docs.read(cmd.subtask.worktree_path, cmd.repo_dir)
        checks = cmd.checks
        if checks is not None:
            protected = protected_entries(checks.protected)
            binding.pop("checks", None)
            binding.pop("protected", None)
            binding["checks"] = list(checks.commands)
            binding["protected"] = protected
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
            cut_ref=partial(self._worktree.cut_ref, str(cmd.repo_dir)),
        )
