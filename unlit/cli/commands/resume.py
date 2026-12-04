from pathlib import Path
from typing import Literal

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_report
from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunResumed


def resume(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run to pick back up."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository and unlit board to work in."),
    allow_no_verification: bool = typer.Option(
        False,
        "--allow-no-verification",
        help=(
            "A run started with the opt-out keeps it. Passed, this adds the opt-out to a run that lacked it, and the run"
            " records it."
        ),
    ),
    verify: list[str] = typer.Option(
        [],
        "--verify",
        help=(
            "Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh"
            " and is recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in"
            " `warnings` when a passed one differs."
        ),
    ),
    isolation: Literal["none"] | None = typer.Option(
        None,
        "--isolation",
        help=(
            "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if"
            " this host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records"
            " that."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.

    No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task` run
    continues its one subtask; a `milestone` run continues the whole milestone under the same run id.
    """
    cmd = ResumeRun(
        run_id, repo_dir, verify=tuple(verify), allow_no_verification=allow_no_verification, isolation=isolation,
    )
    match runs_controller(ctx).resume(cmd):
        case RunResumed(data):
            engine_report(data, pretty=pretty)
        case ResumeRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `resume` to `cli` as a top-level command."""
    cli.command()(resume)
