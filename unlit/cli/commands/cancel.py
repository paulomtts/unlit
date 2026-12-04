from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import CancelRun, ControlRefused, ControlRequested


def cancel(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The running run to stop."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is written."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Ask a running run to stop at its next phase boundary and close it for good."""
    match runs_controller(ctx).cancel(CancelRun(run_id, repo_dir)):
        case ControlRequested(data):
            engine_show(data, pretty=pretty)
        case ControlRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `cancel` to `cli` as a top-level command."""
    cli.command()(cancel)
