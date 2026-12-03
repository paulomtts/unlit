from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from unlit.modules.harness.domain.published import LaunchHandle


@dataclass(frozen=True)
class ReadLimit:
    """Read the usage-limit hit that the end of the `claude` log at `log` reports."""

    log: Path


@dataclass(frozen=True)
class ReexecNeutral:
    """Re-exec this process with no verification text in its argv: `argv` as the process received it, `argv[0]` the
    program, and `environ` the process's current environment. Neither is mutated."""

    argv: tuple[str, ...]
    environ: Mapping[str, str]


@dataclass(frozen=True)
class OpenRunLog:
    """Open the log of the detached run `run_id`, `run.log` in its folder, and name its report, `report.json` there."""

    run_id: str


@dataclass(frozen=True)
class OpenBoardLog:
    """Create the log of a detached board run, `<stem>.log` in the boards folder, and name its report,
    `<stem>.report.json` there. `stem` is joined as given."""

    stem: str


@dataclass(frozen=True)
class WriteReport:
    """Replace the report at `report`, the path `LogOpened.report` gave, with `text` and one newline."""

    report: Path
    text: str


@dataclass(frozen=True)
class Detach:
    """Start a child in its own session that runs `body` once told to go, its output appended to `log`."""

    body: Callable[[], None]
    log: Path


@dataclass(frozen=True)
class ResolveIsolation:
    """Resolve the isolation request `requested` into the launcher mode this host can run."""

    requested: str


@dataclass(frozen=True)
class HoldProjectLock:
    """Take the project lock `name` of the repository at `repo_dir`, waiting at most `timeout` seconds (the default
    wait, ten minutes, when `None`; a zero or negative wait tries once). Every spelling of one repository (relative,
    through a symlink, with `..`) is the same lock; `repo_dir` need not exist and nothing is created in it. `name` is
    one path component, such as `board` or `git`."""

    repo_dir: Path
    name: str
    timeout: float | None = None


@dataclass(frozen=True)
class Launch:
    """Start `argv` in `cwd` under the launcher mode `mode`, its output in `stdout_path`, end it after `timeout`
    seconds, and answer what happened.

    `mode` is a launcher mode as recorded for a run (`direct`, `bwrap`, `unshare`; `container` and any other name cannot
    run), not an isolation request: `ResolveIsolation` turns a request (`auto`, `none`, ...) into a mode, once per run.
    `handle` is the caller's, made before the call: `handle.kill()`, from any thread, ends the process and every
    process it started while the launch waits.
    """

    mode: str
    argv: tuple[str, ...]
    cwd: Path
    timeout: float
    stdout_path: Path
    handle: LaunchHandle


@dataclass(frozen=True)
class ListHarnesses:
    """List the harnesses that have an adapter, and the harness a role with no assignment goes to."""


@dataclass(frozen=True)
class BuildCommand:
    """Build the argv that runs the harness `harness` with `model` on the brief at `prompt_path`, its result file at
    `result_path`, started in `cwd`. Nothing is read, made or started."""

    harness: str
    model: str
    prompt_path: Path
    result_path: Path
    cwd: Path
