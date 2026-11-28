from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import CardInOtherProject, CardNotFound, NoCurrentProject
from unlit.modules.board.domain.published import Card, CardDetail, Owner


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_parent(project, parent_id)
        now = self._clock.now().isoformat()
        card = Card(
            id=str(self._ids.new()),
            title=title,
            description=description,
            status="todo",
            parent_id=parent_id,
            created_at=now,
            updated_at=now,
        )
        self._repo.add(project.id, card)
        return card

    def show(self, cwd: Path, card_id: str) -> CardDetail:
        self._project(cwd)
        card = self._repo.get(card_id)
        owner = self._repo.owner(card_id)
        if card is None or owner is None:
            raise CardNotFound(card_id)
        return CardDetail(card=card, children=self._repo.children(card_id), owner=owner)

    def list_cards(self, cwd: Path, status: str | None, parent_id: str | None) -> tuple[CardDetail, ...]:
        project = self._project(cwd)
        cards = self._repo.in_project(project.id, status, parent_id)
        return tuple(CardDetail(card=card, children=self._repo.children(card.id), owner=project) for card in cards)

    def _project(self, cwd: Path) -> Owner:
        project = self._current.at(cwd)
        if project is None:
            raise NoCurrentProject(str(cwd))
        return project

    def _check_parent(self, project: Owner, parent_id: str) -> None:
        if self._repo.get(parent_id) is None:
            raise CardNotFound(parent_id)
        owner = self._repo.owner(parent_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(parent_id, owner)
