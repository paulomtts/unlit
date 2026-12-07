from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show, whole_number
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsShown


def runs(
    ctx: typer.Context,
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository whose projection is read."),
    all_projects: bool = typer.Option(False, "--all-projects", help="List every project's runs; --repo-dir is ignored."),
    limit: int | None = typer.Option(
        None, "--limit", metavar="<int>", parser=whole_number, help="List at most this many runs (at least 1)."
    ),
    before: str | None = typer.Option(
        None,
        "--before",
        help="Start the page after this run: pass the last run id of the previous"
        " page. An ISO 8601 timestamp lists runs started strictly before it."
        " Needs --limit.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """List this project's run history, or every project's, newest first."""
    match runstore_controller(ctx).runs(ListRuns(repo_dir, all_projects, limit, before)):
        case RunsShown(data):
            engine_show(data, pretty=pretty)
        case RunsRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `runs` to `cli` as a top-level command."""
    cli.command()(runs)
