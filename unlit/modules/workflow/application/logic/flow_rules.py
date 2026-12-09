"""The rules a flow's composition is judged by."""

from collections.abc import Mapping

from unlit.modules.workflow.application.logic.document_paths import DOCUMENT_INPUTS
from unlit.modules.workflow.application.logic.prompt import INPUT_PRODUCERS

STEP_NEEDS: Mapping[str, str] = {"validate_spec": "spec", "validate_plan": "plan"}
"""The built-in steps that need another step before them, and that step."""

INPUT_SOURCES: Mapping[str, str] = {"explore": "explore", **DOCUMENT_INPUTS, **INPUT_PRODUCERS}
"""The inputs a step of the flow produces, and that step."""

REPAIR_INPUTS: frozenset[str] = frozenset({"card", "parent_story", "repo_docs", "verification", "branch", "base_branch",
                                           "feedback", "findings", "checks", "protected"})
"""The inputs the `repair` walk gives `fix` when it runs again after Integrate: no step's answer, no document path."""

INPUT_FALLBACKS: Mapping[str, tuple[str, ...]] = {"plan_path": ("spec_path",), "spec_path": ("card", "parent_story")}
"""The inputs a built-in step reads in place of an input whose producer does not come before it."""

ABSENT_NOTES: Mapping[str, str] = {"explore": "no_explore", "spec_path": "no_spec", "plan_path": "no_plan",
                                   "plan_hash": "no_plan_hash"}
"""The note a built-in step gets for each input it lost."""

GATE_NEEDS: Mapping[str, str] = {"plan_hash": "docs_commit", "review": "docs_commit", "verification": "verify"}
"""The gates that read another step, and that step."""

GATE_FALLBACKS: Mapping[str, str] = {"review": "review_commits"}
"""The gate that stands for a gate of `GATE_NEEDS` whose step is not in the flow; a gate with none is dropped."""

VERIFICATION_HOME: str = "worktree"
"""The step that holds the `verification` gate when no other step does and the flow has `verify`."""

STEP_FALLBACKS: Mapping[str, Mapping[str, str]] = {"commit_documents": {"spec": "commit_plan", "plan": "commit_spec"}}
"""A step word, then by the work step missing from the flow, the word that stands for it."""
