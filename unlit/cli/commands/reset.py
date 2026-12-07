from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import ResetRefused, ResetRun, RunReset


def reset(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run nobody is driving to close."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is written."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Close a run nobody is driving: record it canceled under its own lease.

    A running run wants `unlit cancel` instead; a finished one needs nothing.
    """
    match runs_controller(ctx).reset(ResetRun(run_id, repo_dir)):
        case RunReset(data):
            engine_show(data, pretty=pretty)
        case ResetRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `reset` to `cli` as a top-level command."""
    cli.command()(reset)
