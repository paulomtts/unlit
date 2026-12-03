"""A dispatch for harness tests: the five fields an adapter reads, set to one representative `claude` attempt."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StubDispatch:
    """Satisfies `HarnessDispatch`; `dataclasses.replace` or keyword arguments give the overrides."""

    harness: str = "claude"
    model: str = "sonnet"
    cwd: Path = Path("/repo/wt/9a2524a8")
    prompt_path: Path = Path("/runs/run-1/9a2524a8/implement.1/prompt.md")
    result_path: Path = Path("/runs/run-1/9a2524a8/implement.1/result.json")
