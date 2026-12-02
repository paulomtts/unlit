from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ShowStatus:
    """Show one run: `run_id`, or the most recent run of `repo_dir`. `repo_dir` as typed; `None` with a `run_id` looks
    the run up across every project, and with no `run_id` means the current folder."""

    run_id: str | None
    repo_dir: Path | None


@dataclass(frozen=True)
class ListRuns:
    """List `repo_dir`'s runs, or every project's with `all_projects` (then `repo_dir` is ignored), newest first.
    `repo_dir` as typed. `limit` keeps at most that many; `before` (which needs `limit`) starts the page after a run id,
    or before an ISO 8601 timestamp."""

    repo_dir: Path
    all_projects: bool
    limit: int | None
    before: str | None
