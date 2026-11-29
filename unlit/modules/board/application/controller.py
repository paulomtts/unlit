from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    Cyclic,
    DeleteCard,
    DeleteCardResult,
    Deleted,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    ListCardsResult,
    Listed,
    Missing,
    Outside,
    Parental,
    ShowCard,
    ShowCardResult,
    Shown,
    UpdateCard,
    UpdateCardResult,
    Updated,
)
from unlit.modules.board.domain.errors import (
    CardHasChildren,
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
            detail = self._service.add(cmd.cwd, cmd.title, cmd.description, cmd.parent_id)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        return Added(detail)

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

    def delete(self, cmd: DeleteCard) -> DeleteCardResult:
        try:
            card_ids = self._service.delete(cmd.cwd, cmd.card_id, cmd.cascade)
        except NoCurrentProject as error:
            return Outside(error.start)
        except CardNotFound as error:
            return Missing(error.card_id)
        except CardInOtherProject as error:
            return Foreign(error.card_id, error.owner)
        except CardHasChildren as error:
            return Parental(error.card_id)
        return Deleted(card_ids)
