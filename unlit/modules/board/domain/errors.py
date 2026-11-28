from unlit.modules.board.domain.published import Owner


class NoCurrentProject(Exception):
    def __init__(self, start: str) -> None:
        super().__init__(start)
        self.start = start


class CardNotFound(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id


class CardInOtherProject(Exception):
    def __init__(self, card_id: str, owner: Owner) -> None:
        super().__init__(card_id, owner)
        self.card_id = card_id
        self.owner = owner
