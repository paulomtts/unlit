"""The bundled `task` and `integrate` workflows and the check phases, written as declarations in the phase-table
grammar, and the reading of one such declaration into its workflow and the names of its fixed phases."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.read_phase import read_phase
from unlit.modules.workflow.domain.declaration import Bundled, DeclarationProblem, Registry
from unlit.modules.workflow.domain.errors import WorkflowDeclarationError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow

_TABLE = "must be a table"
_NAME = "must be a non-empty string"
_PHASES = "must be a list of tables"
_FIXED = "must be a boolean"

TASK: Mapping[str, Any] = {
    "name": "task",
    "phases": [
        {"name": "worktree", "step": "ensure_worktree", "args": {"fast_forward": True}, "fixed": True},
        {
            "name": "explore",
            "role": "explorer",
            "inputs": ["card", "parent_story", "repo_docs", "verification"],
            "result": "explore",
            "gates": ["exploration_output", "verification"],
            "retry": {"max_attempts": 2, "on": ["schema_invalid", "gate_failed"]},
            "timeout_minutes": 20,
        },
        {"name": "mark_in_progress", "step": "set_card_status", "args": {"status": "in_progress"}, "best_effort": True},
        {"name": "plan_check", "step": "find_validated_plan", "when": "has_validated_plan", "skip_to": "docs_commit"},
        {
            "name": "spec",
            "role": "spec_author",
            "inputs": ["card", "explore", "spec_path", "feedback"],
            "result": "spec",
            "writes": "docs/superpowers/specs/{stem}.md",
            "timeout_minutes": 30,
        },
        {
            "name": "validate_spec",
            "role": "spec_critic",
            "inputs": ["card", "spec_path"],
            "result": "critic",
            "gates": ["critic_blockers"],
            "timeout_minutes": 20,
            "on_fail": {"phase": "spec"},
        },
        {
            "name": "plan",
            "role": "planner",
            "inputs": ["spec_path", "plan_path", "feedback"],
            "result": "plan",
            "writes": "docs/superpowers/plans/{stem}.md",
            "timeout_minutes": 30,
        },
        {
            "name": "validate_plan",
            "role": "plan_critic",
            "inputs": ["spec_path", "plan_path"],
            "result": "critic",
            "gates": ["critic_blockers"],
            "timeout_minutes": 20,
            "on_fail": {"phase": "plan"},
        },
        {"name": "mark_validated", "step": "mark_validated"},
        {"name": "docs_commit", "step": "commit_documents", "gates": ["stale_branch"]},
        {
            "name": "implement",
            "role": "coder",
            "inputs": ["plan_path", "spec_path", "branch", "base_branch", "plan_hash"],
            "result": "implement",
            "gates": ["implement_blocked"],
            "timeout_minutes": 90,
        },
        {
            "name": "review",
            "role": "reviewer",
            "inputs": ["branch", "base_branch", "plan_path", "plan_hash"],
            "result": "review",
            "gates": ["review_blockers", "review", "plan_hash"],
            "timeout_minutes": 45,
        },
        {"name": "verify", "step": "run_suite", "gates": ["verification_passed"], "fixed": True},
        {"name": "mark_done", "step": "set_card_status", "args": {"status": "done"}, "best_effort": True},
    ],
}
"""The `task` workflow as a declaration: fourteen phase tables from `worktree` to `mark_done`, `worktree` and `verify`
marked `fixed`; it names only words of the unchecked registry."""

INTEGRATE: Mapping[str, Any] = {
    "name": "integrate",
    "phases": [
        {
            "name": "resolve",
            "role": "resolver",
            "inputs": ["branch", "base_branch", "merge_tip", "conflict_files", "verification"],
            "result": "resolve",
            "gates": ["merge_completed"],
            "retry": {"max_attempts": 2, "on": ["gate_failed", "schema_invalid"]},
            "timeout_minutes": 30,
        },
        {"name": "verify", "step": "run_suite", "gates": ["verification_passed"]},
    ],
}
"""The `integrate` workflow as a declaration: `resolve`, then the `task` declaration's `verify` table without `fixed`;
it names only words of the unchecked registry."""

CHECK_PHASES: list[Mapping[str, Any]] = [
    {"name": "check", "step": "run_check", "when": "check_is_clean", "skip_to": "verify"},
    {
        "name": "fix",
        "role": "fixer",
        "inputs": ["branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"],
        "result": "fix",
        "gates": ["protected_untouched", "fix_committed"],
        "retry": {"max_attempts": 2, "on": ["schema_invalid"]},
        "timeout_minutes": 30,
    },
    {
        "name": "recheck",
        "step": "run_check",
        "gates": ["no_findings", "fix_committed"],
        "on_fail": {"phase": "fix", "max_loops": 1},
    },
]
"""The check phases as three phase tables, `check`, `fix` and `recheck`, none `fixed`; they name only words of the
checked registry."""


def read_bundled(document: object, registry: Registry) -> Bundled:
    """The workflow `document` declares and the names of its phases whose `fixed` is true, or a
    `WorkflowDeclarationError` with every problem it has; never a partial workflow.

    `document` is a table with `name`, a non-empty string, and `phases`, a list of phase tables. The table at index `n`
    is read by `read_phase` with the key `phases[n]` and `bundled`; its `fixed`, when present, must be a boolean. The
    problems come in this order: the document's own (`""` when it is not a table, else `name` then `phases`), then
    table by table in index order, each table's `read_phase` problems followed by its `fixed` problem. The tables are
    not read when `phases` is not a list.

    It reads no file or clock, never calls what the registry's names stand for and leaves `document` as it was. What
    only the whole workflow can judge (a duplicate name, where `skip_to` and `on_fail.phase` point, roles, inputs) is
    left to `Workflow.validate`.
    """
    if not isinstance(document, Mapping):
        raise WorkflowDeclarationError([DeclarationProblem("", _TABLE)])
    problems: list[DeclarationProblem] = []
    name = document.get("name")
    if not isinstance(name, str) or not name:
        problems.append(DeclarationProblem("name", _NAME))
    tables = document.get("phases")
    if not isinstance(tables, list):
        problems.append(DeclarationProblem("phases", _PHASES))
        tables = []
    phases: list[Step | AgentPhase] = []
    fixed: set[str] = set()
    for index, table in enumerate(tables):
        key = f"phases[{index}]"
        phase, found = read_phase(table, registry, key=key, bundled=True)
        problems.extend(found)
        flag = table.get("fixed", False) if isinstance(table, Mapping) else False
        if not isinstance(flag, bool):
            problems.append(DeclarationProblem(f"{key}.fixed", _FIXED))
        if phase is not None:
            phases.append(phase)
            if flag is True:
                fixed.add(phase.name)
    if problems:
        raise WorkflowDeclarationError(problems)
    return Bundled(Workflow(str(name), tuple(phases)), frozenset(fixed))
