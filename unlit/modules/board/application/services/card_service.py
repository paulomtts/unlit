from pathlib import Path

from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.board.application.logic.deletion_order import deletion_order
from unlit.modules.board.application.logic.parent_cycle import closes_a_cycle
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.domain.errors import (
    CardHasChildren,
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
)
from unlit.modules.board.domain.published import Card, CardDetail, Owner
from unlit.modules.board.domain.status import StoredStatus


class CardService:
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids

    def add(self, cwd: Path, title: str, description: str | None, parent_id: str | None) -> Card:
        project = self._project(cwd)
        if parent_id is not None:
            self._check_in_project(project, parent_id)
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

    def update(self, cwd: Path, card_id: str, title: str | None, description: str | None, status: str | None,
               parent_id: str | None, clear_parent: bool) -> CardDetail:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        changes: dict[str, str | None] = {}
        if status is not None:
            changes["status"] = StoredStatus(status).value
        if clear_parent:
            changes["parent_id"] = None
        elif parent_id is not None:
            self._check_in_project(project, parent_id)
            if closes_a_cycle(card_id, parent_id, self._repo.parents(project.id)):
                raise ParentCycle(card_id, parent_id)
            changes["parent_id"] = parent_id
        if title is not None:
            changes["title"] = title
        if description is not None:
            changes["description"] = description
        if changes:
            self._repo.update(card_id, {**changes, "updated_at": self._clock.now().isoformat()})
        card = self._repo.get(card_id)
        if card is None:
            raise CardNotFound(card_id)
        return CardDetail(card=card, children=self._repo.children(card_id), owner=project)

    def delete(self, cwd: Path, card_id: str, cascade: bool) -> tuple[str, ...]:
        project = self._project(cwd)
        self._check_in_project(project, card_id)
        order = deletion_order(card_id, self._repo.in_project(project.id, None, None))
        if len(order) > 1 and not cascade:
            raise CardHasChildren(card_id)
        self._repo.delete(order)
        return order

    def _project(self, cwd: Path) -> Owner:
        project = self._current.at(cwd)
        if project is None:
            raise NoCurrentProject(str(cwd))
        return project

    def _check_in_project(self, project: Owner, card_id: str) -> None:
        if self._repo.get(card_id) is None:
            raise CardNotFound(card_id)
        owner = self._repo.owner(card_id)
        if owner is not None and owner.id != project.id:
            raise CardInOtherProject(card_id, owner)
