from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.modules.board.builders import AN_ID, AWAY, HOME, NOW
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.domain.published import Card, Issue, Owner


def controller(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
) -> BoardController:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current), FakeClock(now), FakeIdSource(*ids)
    issue_service = IssueService(FakeIssueRepo(repo, issues), repo, project, clock, source)
    return BoardController(CardService(repo, project, clock, source, issue_service), issue_service)
