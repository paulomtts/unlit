from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import ControlRefused, ControlRequested, PauseRun


def pause(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The running run to park."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is written."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Ask a running run to park at its next phase boundary; `unlit resume` continues it."""
    match runs_controller(ctx).pause(PauseRun(run_id, repo_dir)):
        case ControlRequested(data):
            engine_show(data, pretty=pretty)
        case ControlRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `pause` to `cli` as a top-level command."""
    cli.command()(pause)
