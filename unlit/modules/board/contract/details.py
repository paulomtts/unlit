from dataclasses import dataclass

from unlit.modules.board.domain.published import BlockedCard, Blocker, Card, Comment, Issue, Owner, Reference, Rendered


@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back), its blockers, ascending by id, its
    comments, oldest first, the references it makes (`refs`) and those made to it from any project (`referenced_by`),
    each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with their links
    rendered (`rendered`); `None` from any other command."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None


@dataclass(frozen=True)
class IssueDetail:
    """What the issue commands answer: the issue as stored, the project that owns it, the cards it blocks, ascending by
    card id, its comments, oldest first, the references it makes (`refs`) and those made to it from any project
    (`referenced_by`), each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with
    their links rendered (`rendered`); `None` from any other command."""

    issue: Issue
    owner: Owner
    blocks: tuple[BlockedCard, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None
