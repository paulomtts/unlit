from pathlib import Path

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked


def check(
    ctx: typer.Context,
    milestone: str | None = typer.Argument(
        None, metavar="MILESTONE", help="A milestone card id or title substring; every open milestone when omitted.",
    ),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose board is checked."),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Check that the board has the shape a run accepts, and plan nothing."""
    match runs_controller(ctx).check(CheckShape(repo_dir, milestone)):
        case ShapeChecked(data):
            engine_show(data, pretty=pretty)
        case CheckRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `check` to `cli` as a top-level command."""
    cli.command()(check)
