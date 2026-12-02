from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ShowStatus:
    """Show one run: `run_id`, or the most recent run of `repo_dir`. `repo_dir` as typed; `None` with a `run_id` looks
    the run up across every project, and with no `run_id` means the current folder."""

    run_id: str | None
    repo_dir: Path | None
