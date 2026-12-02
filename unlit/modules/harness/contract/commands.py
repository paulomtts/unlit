from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class ReexecNeutral:
    """Re-exec this process with no verification text in its argv: `argv` as the process received it, `argv[0]` the
    program, and `environ` the process's current environment. Neither is mutated."""

    argv: tuple[str, ...]
    environ: Mapping[str, str]
