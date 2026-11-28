from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_project_repo import FakeProjectRepo
from tests.modules.projects.builders import AN_ID, NOW
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.domain.published import Project


def controller(projects: Iterable[Project] = (), now: datetime = NOW, ids: tuple[UUID, ...] = (AN_ID,)) -> ProjectsController:
    return ProjectsController(ProjectService(FakeProjectRepo(projects), FakeClock(now), FakeIdSource(*ids)))
