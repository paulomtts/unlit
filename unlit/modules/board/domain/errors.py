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


class StatusIsDerived(Exception):
    def __init__(self) -> None:
        super().__init__()


class UnknownStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


class ParentCycle(Exception):
    def __init__(self, card_id: str, parent_id: str) -> None:
        super().__init__(card_id, parent_id)
        self.card_id = card_id
        self.parent_id = parent_id


class CardHasChildren(Exception):
    def __init__(self, card_id: str) -> None:
        super().__init__(card_id)
        self.card_id = card_id


class UnknownBlocker(Exception):
    def __init__(self, blocker_id: str) -> None:
        super().__init__(blocker_id)
        self.blocker_id = blocker_id


class UnfitBlocker(Exception):
    def __init__(self, blocker_id: str, kind: str) -> None:
        super().__init__(blocker_id, kind)
        self.blocker_id = blocker_id
        self.kind = kind


class BlockCycle(Exception):
    def __init__(self, card_id: str, blocker_id: str) -> None:
        super().__init__(card_id, blocker_id)
        self.card_id = card_id
        self.blocker_id = blocker_id


class UnknownIssueStatus(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


class IssueNotFound(Exception):
    def __init__(self, issue_id: str) -> None:
        super().__init__(issue_id)
        self.issue_id = issue_id


class IssueInOtherProject(Exception):
    def __init__(self, issue_id: str, owner: Owner) -> None:
        super().__init__(issue_id, owner)
        self.issue_id = issue_id
        self.owner = owner


class UnknownCloseReason(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason
