from tests.modules.runs.application.services.story_rig import Rig
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.services.control_service import ControlService
from unlit.modules.runs.application.services.reset_service import ResetService
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.application.services.story_run_service import StoryRunService


def controller(rig: Rig) -> RunsController:
    """A `RunsController` over `rig`'s fakes, its control requests, resets and resumes asked of `rig.records`, a
    resume's and a settle's isolation of `rig.isolation`, a settle's base branch of `rig.steps`, its flags checked
    against `rig.phases`, its settings read from `rig.profiles`, and its shape checks read from `rig.records` and
    `rig.board`."""
    return RunsController(
        rig.card_runs(), StoryRunService(rig.preflights(), rig.engine()), rig.milestone_runs(), rig.board_runs(),
        rig.detach_runs(), rig.detach_boards(), rig.dry_runs(), control=ControlService(rig.records),
        reset=ResetService(rig.records, rig.clock), resume=rig.resumes(), flags=rig.flags(),
        check=ShapeCheckService(rig.records, rig.board),
    )
