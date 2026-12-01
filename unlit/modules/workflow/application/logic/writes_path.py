"""Expanding a phase's `writes:` template into a path inside the worktree."""

import re
from pathlib import PurePosixPath

from unlit.modules.workflow.domain.errors import EngineError

_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")


def expand_writes(template: str, stem: str, *, phase: str, input_name: str) -> str:
    """`template` with every `{stem}` replaced by `stem`, as a repository-relative path.

    Any other placeholder, or a result that is absolute or climbs out with `..`, raises `EngineError` naming `phase`
    and `input_name`.
    """
    unknown = sorted({found for found in _PLACEHOLDER.findall(template) if found != "stem"})
    if unknown:
        raise EngineError(
            f"the writes template {template!r} uses "
            f"{', '.join(repr(name) for name in unknown)}; the only placeholder this "
            "engine expands is {stem}",
            phase=phase,
            parameter=input_name,
        )
    expanded = template.replace("{stem}", stem)
    parts = PurePosixPath(expanded)
    if parts.is_absolute() or ".." in parts.parts:
        raise EngineError(
            f"the writes template {template!r} resolves to {expanded!r}, which leaves "
            "the worktree; a document-path input must name a file inside the worktree "
            "the agent runs in",
            phase=phase,
            parameter=input_name,
        )
    return expanded
