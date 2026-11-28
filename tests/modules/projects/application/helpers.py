from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from unittest.mock import Mock
from uuid import UUID

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_project_repo import FakeProjectRepo
from tests.modules.projects.builders import AN_ID, NOW
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.application.ports.document_backups import DocumentBackups
from unlit.modules.projects.application.services.project_service import ProjectService
from unlit.modules.projects.domain.published import Project


def controller(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    backups: DocumentBackups | None = None,
) -> ProjectsController:
    repo = FakeProjectRepo(projects, documents)
    return ProjectsController(ProjectService(repo, FakeClock(now), FakeIdSource(*ids), backups or Mock(spec=DocumentBackups)))
