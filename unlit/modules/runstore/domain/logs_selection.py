from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LogsSelection:
    """The attempt `logs` reports on, and the file `--follow` reads: `stdout_path`.

    An agent attempt (`deterministic` false) carries its row's `n` as `attempt`, its `status`, `exit_code` and three
    paths, and no `stderr_path` (the launcher merges stderr into stdout). A deterministic attempt carries its `<phase>.N`
    number as `attempt`, no `status`, `exit_code`, `prompt_path` or `result_path`, and its folder's `stdout.log` and
    `stderr.log`.
    """

    run_id: str
    story_id: str
    card: str
    phase: str
    deterministic: bool
    attempt: int
    status: str | None
    exit_code: int | None
    prompt_path: Path | None
    result_path: Path | None
    stdout_path: Path | None
    stderr_path: Path | None
