from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.dependencies import projects_controller
from unlit.cli.terminal import render
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, Registered

_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Name = typer.Option(None, "--name", help="Override the default project name.")


def init(ctx: typer.Context, name: str | None = _Name, pretty: bool = _Pretty) -> None:
    """Register the current directory as an unlit project."""
    match projects_controller(ctx).init(InitProject(Path.cwd(), name)):
        case Registered(project):
            render(asdict(project), pretty=pretty)


def projects(ctx: typer.Context, pretty: bool = _Pretty) -> None:
    """List all registered projects."""
    match projects_controller(ctx).list_projects(ListProjects()):
        case Listed(found):
            render([asdict(project) for project in found], pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `init` and `projects` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
