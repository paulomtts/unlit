import typer

from unlit.modules.board.application.controller import BoardController
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.workflow.application.controller import WorkflowController


def profile_controller(ctx: typer.Context) -> ProfileController:
    return ctx.obj.profile


def projects_controller(ctx: typer.Context) -> ProjectsController:
    return ctx.obj.projects


def board_controller(ctx: typer.Context) -> BoardController:
    return ctx.obj.board


def runstore_controller(ctx: typer.Context) -> RunstoreController:
    return ctx.obj.runstore


def resources_controller(ctx: typer.Context) -> ResourcesController:
    return ctx.obj.resources


def runs_controller(ctx: typer.Context) -> RunsController:
    return ctx.obj.runs


def workflow_controller(ctx: typer.Context) -> WorkflowController:
    return ctx.obj.workflow


def planning_controller(ctx: typer.Context) -> PlanningController:
    return ctx.obj.planning


def verify_json(ctx: typer.Context) -> str | None:
    return ctx.obj.verify_json


def argv_warnings(ctx: typer.Context) -> tuple[str, ...]:
    return ctx.obj.argv_warnings
