from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root
from unlit.cli.commands import backup as backup_commands
from unlit.cli.commands import board as board_commands
from unlit.cli.commands import cancel as cancel_commands
from unlit.cli.commands import check as check_commands
from unlit.cli.commands import comments as comments_commands
from unlit.cli.commands import documents as documents_commands
from unlit.cli.commands import events as events_commands
from unlit.cli.commands import issues as issues_commands
from unlit.cli.commands import logs as logs_commands
from unlit.cli.commands import pause as pause_commands
from unlit.cli.commands import plan as plan_commands
from unlit.cli.commands import profile as profile_commands
from unlit.cli.commands import projects as projects_commands
from unlit.cli.commands import prompt as prompt_commands
from unlit.cli.commands import refs as refs_commands
from unlit.cli.commands import reset as reset_commands
from unlit.cli.commands import resume as resume_commands
from unlit.cli.commands import run as run_commands
from unlit.cli.commands import runs as runs_commands
from unlit.cli.commands import snapshot as snapshot_commands
from unlit.cli.commands import status as status_commands
from unlit.cli.commands import tags as tags_commands
from unlit.cli.commands import watch as watch_commands
from unlit.cli.commands import workflow as workflow_commands
from unlit.modules.board.application.controller import BoardController
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.workflow.application.controller import WorkflowController


class _Obj:
    def __init__(self, version: str, profile: ProfileController | None, projects: ProjectsController | None,
                 board: BoardController | None, runstore: RunstoreController | None, runs: RunsController | None,
                 verify_json: str | None = None, argv_warnings: tuple[str, ...] = (),
                 workflow: WorkflowController | None = None, resources: ResourcesController | None = None,
                 planning: PlanningController | None = None) -> None:
        self.version = version
        self.profile = profile
        self.projects = projects
        self.board = board
        self.runstore = runstore
        self.runs = runs
        self.verify_json = verify_json
        self.argv_warnings = argv_warnings
        self.workflow = workflow
        self.resources = resources
        self.planning = planning


@pytest.fixture
def client():
    def build(profile: ProfileController | None = None, version: str = "0.0.0", projects: ProjectsController | None = None,
              board: BoardController | None = None, runstore: RunstoreController | None = None,
              runs: RunsController | None = None, verify_json: str | None = None,
              argv_warnings: tuple[str, ...] = (), workflow: WorkflowController | None = None,
              resources: ResourcesController | None = None, planning: PlanningController | None = None):
        cli = Typer()
        root.register(cli)
        cli.add_typer(profile_commands.app, name="profile")
        cli.add_typer(workflow_commands.app, name="workflow")
        cli.add_typer(plan_commands.app, name="plan")
        prompt_commands.register(cli)
        projects_commands.register(cli)
        board_commands.register(cli)
        snapshot_commands.register(cli)
        cli.add_typer(issues_commands.app, name="issue")
        cli.add_typer(comments_commands.app, name="comment")
        cli.add_typer(documents_commands.app, name="doc")
        cli.add_typer(tags_commands.app, name="tag")
        cli.add_typer(refs_commands.app, name="ref")
        status_commands.register(cli)
        runs_commands.register(cli)
        events_commands.register(cli)
        logs_commands.register(cli)
        watch_commands.register(cli)
        backup_commands.register(cli)
        pause_commands.register(cli)
        cancel_commands.register(cli)
        reset_commands.register(cli)
        check_commands.register(cli)
        resume_commands.register(cli)
        run_commands.register(cli)
        return partial(
            CliRunner().invoke, cli,
            obj=_Obj(version, profile, projects, board, runstore, runs, verify_json, argv_warnings, workflow, resources,
                     planning=planning),
        )
    return build
