from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown


def status(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(None, metavar="[RUN_ID]", help="The run to report on. Defaults to the most recent."),
    repo_dir: Path | None = typer.Option(
        None,
        "--repo-dir",
        help="The repository whose projection is read (default: the current"
        " directory). Without it, a RUN_ID is looked up across every project.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Report one run as story / subtask / phase / attempt / state.

    With RUN_ID and no --repo-dir the run is found by id alone, whichever
    repository recorded it; with --repo-dir it must be that repository's.
    With no RUN_ID it is the most recent run of --repo-dir (default `.`).
    """
    match runstore_controller(ctx).status(ShowStatus(run_id, repo_dir)):
        case StatusShown(data):
            engine_show(data, pretty=pretty)
        case StatusRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `status` to `cli` as a top-level command."""
    cli.command()(status)
