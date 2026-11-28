from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    ShowCard,
    ShowCardResult,
    Shown,
    UpdateCard,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.errors import (
    CardInOtherProject,
    CardNotFound,
    NoCurrentProject,
    ParentCycle,
    StatusIsDerived,
    UnknownStatus,
)


class BoardController:
    def __init__(self, service: CardService) -> None:
        self._service = service

    def add(self, cmd: AddCard) -> AddCardResult:
        try:
            card = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Added(card)

    def show(self, cmd: ShowCard) -> ShowCardResult:
        try:
            detail = self._service.show(cmd.cwd, cmd.card_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        return Shown(detail)

    def list_cards(self, cmd: ListCards) -> ListCardsResult:
        try:
            details = self._service.list_cards(cmd.cwd, cmd.status, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        return Listed(details)

    def update(self, cmd: UpdateCard) -> UpdateCardResult:
        try:
            detail = self._service.update(cmd.cwd, cmd.card_id, cmd.title, cmd.description, cmd.status, cmd.parent_id,
                                          cmd.clear_parent)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except StatusIsDerived:
            return Derived()
        except UnknownStatus as error:
            return Invalid(error.status)
        except ParentCycle as error:
            return Cyclic(error.card_id, error.parent_id)
        return Updated(detail)
