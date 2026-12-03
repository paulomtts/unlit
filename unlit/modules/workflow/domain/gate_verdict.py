"""What one pass over a phase's gates concluded, and the context keys no phase result may replace."""

from dataclasses import dataclass
from typing import Any, Literal

RESERVED_CONTEXT_KEYS = (
    "card",
    "card_details",
    "parent_story_details",
    "branch",
    "base",
    "base_branch",
    "worktree",
    "repo_dir",
    "commands",
    "spec_path",
    "plan_path",
)
"""The context keys the engine owns: `subtask_context` sets all but `spec_path` and `plan_path`, which `document_paths`
sets; a phase named after one does not bind its result under its own name."""

GateKind = Literal["pass", "warn", "fail", "broken"]
"""What a pass over the gates concluded."""


@dataclass(frozen=True)
class GateVerdict:
    """What one pass over a phase's gates concluded.

    `detail` is `None` for `pass`. For `fail` it holds `gate` (the gate's name), `verdict` (the mapping it returned) and
    `message`. For `broken` it holds `gate`, `reason` (`"raised"` or `"not_a_mapping"`), `error` (the gate's exception,
    or the `EngineError` that names a value that is not a mapping) and, for `not_a_mapping`, `returned_type`. For
    `warn` it holds `warnings`, the messages this pass added.
    """

    kind: GateKind
    detail: dict[str, Any] | None
