from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.dependencies import projects_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.projects.contract import (
    Counted,
    CountProjects,
    ForgetProject,
    Forgotten,
    InitProject,
    Listed,
    ListProjects,
    NotFound,
    NothingAbove,
    NotRegisteredAt,
    Purged,
    PurgeData,
    Registered,
    Relinked,
    RelinkProject,
    RootTaken,
)

_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Name = typer.Option(None, "--name", help="Override the default project name.")
_Relink = typer.Option(
    None,
    "--relink",
    metavar="OLD-ROOT-OR-ID",
    help="Point an existing project (by id or old root path) at the current directory instead of registering a new one, "
    "e.g. after moving the repo.",
)
_ForgetPath = typer.Argument(
    None, help="Root path of the project to forget, matched exactly (defaults to the project the current directory belongs to)."
)
_ForgetId = typer.Option(None, "--project", help="Id of the project to forget (see `unlit projects`), e.g. one whose directory is gone.")
_Yes = typer.Option(False, "--yes", help="Skip the confirmation prompt.")


def init(ctx: typer.Context, name: str | None = _Name, relink: str | None = _Relink, pretty: bool = _Pretty) -> None:
    """Register the current directory as an unlit project."""
    if relink is not None:
        _relink(ctx, relink, name, pretty)
        return
    match projects_controller(ctx).init(InitProject(Path.cwd(), name)):
        case Registered(project):
            render(asdict(project), pretty=pretty)


def _relink(ctx: typer.Context, ref: str, name: str | None, pretty: bool) -> None:
    match projects_controller(ctx).relink(RelinkProject(Path.cwd(), ref, name)):
        case Relinked(project):
            render(asdict(project), pretty=pretty)
        case NotFound(missing):
            refuse("ProjectNotFoundError", f"no project with id or root path {missing}; see `unlit projects`", pretty=pretty)
        case RootTaken(root, other):
            refuse("ProjectAlreadyExistsError", f"{root} is already the root of project {other.name} ({other.id})", pretty=pretty)


def projects(ctx: typer.Context, pretty: bool = _Pretty) -> None:
    """List all registered projects."""
    match projects_controller(ctx).list_projects(ListProjects()):
        case Listed(found):
            render([asdict(project) for project in found], pretty=pretty)


def forget(ctx: typer.Context, path: Path | None = _ForgetPath, project_id: str | None = _ForgetId, pretty: bool = _Pretty) -> None:
    """Un-register a project and delete its stored data. Forgets the current project unless a path or --project
    is given."""
    if path is not None and project_id is not None:
        refuse("UsageError", "give either a path or --project, not both", pretty=pretty)
    match projects_controller(ctx).forget(ForgetProject(Path.cwd().resolve(), path, project_id)):
        case Forgotten(project):
            render(asdict(project), pretty=pretty)
        case NotFound(missing):
            refuse("ProjectNotFoundError", f"no project with id {missing}; see `unlit projects`", pretty=pretty)
        case NotRegisteredAt(root):
            refuse("ProjectNotFoundError", f"no registered project at {root}", pretty=pretty)
        case NothingAbove(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=pretty)


def purge(ctx: typer.Context, yes: bool = _Yes, pretty: bool = _Pretty) -> None:
    """Delete ALL unlit data for every project. Cannot be undone."""
    controller = projects_controller(ctx)
    match controller.count_projects(CountProjects()):
        case Counted(count):
            if not yes and not typer.confirm(f"Delete all unlit data for {count} project(s)? This cannot be undone."):
                refuse("Aborted", "Purge cancelled.", pretty=pretty)
    match controller.purge(PurgeData()):
        case Purged(removed):
            render({"projects_removed": removed}, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `init`, `projects`, `forget` and `purge` to `cli` as top-level commands."""
    cli.command()(init)
    cli.command()(projects)
    cli.command()(forget)
    cli.command()(purge)
