from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    Abroad,
    AddCard,
    Added,
    BlockCard,
    Blocked,
    Blocker,
    CardDetail,
    CardTree,
    Comment,
    Cyclic,
    DeleteCard,
    Deleted,
    Derived,
    Displayed,
    DocumentDetail,
    Elsewhere,
    Escaped,
    Foreign,
    Grown,
    Invalid,
    IssueDetail,
    ListCards,
    Listed,
    Looped,
    Missing,
    NextCards,
    Outside,
    Owner,
    Parental,
    Ready,
    Reference,
    Rendered,
    ShowCard,
    Shown,
    ShowTree,
    UnblockCard,
    Unblocked,
    Unfit,
    Unknown,
    UpdateCard,
    Updated,
    Viewed,
)

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
_BlockedBy = typer.Option([], "--blocked-by", help="Id of a card this one is blocked by (repeatable).")
_EntityId = typer.Argument(..., help="Id of the card, issue, or document to show.")
_StatusFilter = typer.Option(None, "--status", help="Filter by stored status.")
_ParentFilter = typer.Option(None, "--parent", help="Only cards whose parent is this card id.")
_CardId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to update.")
_NewTitle = typer.Option(None, "--title", help="New title.")
_NewDescription = typer.Option(None, "--description", help="New description.")
_NewStatus = typer.Option(
    None, "--status", help="New stored status: todo, in_progress, done, merged, canceled or archived (cannot be 'blocked')."
)
_NewParent = typer.Option(None, "--parent", help="New parent card id.")
_ClearParent = typer.Option(False, "--clear-parent", help="Detach the card from its parent.")
_DeletedId = typer.Argument(..., metavar="ENTITY_ID", help="Id of the card, issue, or document to delete.")
_Cascade = typer.Option(False, "--cascade", help="Also delete all descendant cards (cards only).")
_BlockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to block.")
_By = typer.Option(..., "--by", help="Id of the card or issue blocking it; it may belong to another project.")
_UnblockedId = typer.Argument(..., metavar="CARD_ID", help="Id of the card to unblock.")
_UnblockBy = typer.Option(..., "--by", help="Id of the blocker to remove.")
_TreeRoot = typer.Argument(None, help="Root the tree at this card id (default: whole board).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_Limit = typer.Option(None, "--limit", help="Return at most this many cards.")
_ReadyParent = typer.Option(
    None, "--parent", help="Ready direct children of this card id, instead of leaf cards across the whole board."
)


def add(
    ctx: typer.Context,
    title: str = _Title,
    description: str | None = _Description,
    parent: str | None = _Parent,
    blocked_by: list[str] = _BlockedBy,
    pretty: bool = _Pretty,
) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent, tuple(blocked_by))):
        case Added(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(card_id):
            _missing(card_id, pretty=pretty)
        case Foreign(card_id, owner):
            _foreign(card_id, owner, pretty=pretty)
        case Unknown(blocker_id):
            _unknown(blocker_id, pretty=pretty)
        case Unfit(kind):
            _unfit(kind, pretty=pretty)


def show(ctx: typer.Context, entity_id: str = _EntityId, pretty: bool = _Pretty) -> None:
    """Show a card, issue, or document in full."""
    match board_controller(ctx).show(ShowCard(Path.cwd().resolve(), entity_id)):
        case Shown(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render(_described(detail) if pretty else {**_detail(detail), "project": owner}, pretty=pretty)
        case Viewed(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render(_issue_text(detail) if pretty else {**issue_detail(detail), "project": owner}, pretty=pretty)
        case Displayed(detail):
            render(_document_text(detail) if pretty else _document_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {card_id}", pretty=pretty)
        case Escaped(path, root):
            escaped(path, root, pretty=pretty)


def list_cards(
    ctx: typer.Context,
    status: str | None = _StatusFilter,
    parent: str | None = _ParentFilter,
    pretty: bool = _Pretty,
) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render(_lines(details) if pretty else [_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)


def update(
    ctx: typer.Context,
    card_id: str = _CardId,
    title: str | None = _NewTitle,
    description: str | None = _NewDescription,
    status: str | None = _NewStatus,
    parent: str | None = _NewParent,
    clear_parent: bool = _ClearParent,
    pretty: bool = _Pretty,
) -> None:
    """Edit a card's fields."""
    cmd = UpdateCard(Path.cwd().resolve(), card_id, title, description, status, parent, clear_parent)
    match board_controller(ctx).update(cmd):
        case Updated(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Derived():
            refuse("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived", pretty=pretty)
        case Invalid(invalid):
            refuse(
                "InvalidStatusError",
                f"invalid card status {invalid!r}; use one of todo, in_progress, done, merged, canceled, archived",
                pretty=pretty,
            )
        case Cyclic(child_id, parent_id):
            refuse("CycleError", f"setting {child_id}'s parent to {parent_id} would create a cycle", pretty=pretty)


def delete(ctx: typer.Context, entity_id: str = _DeletedId, cascade: bool = _Cascade, pretty: bool = _Pretty) -> None:
    """Delete a card, issue, or document (a document's source file is kept)."""
    match board_controller(ctx).delete(DeleteCard(Path.cwd().resolve(), entity_id, cascade)):
        case Deleted(card_ids):
            render({"deleted": list(card_ids)}, pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {missing_id}", pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Parental(parent_id):
            refuse("CardHasChildrenError", f"card {parent_id} has children; use --cascade to delete them too", pretty=pretty)
        case Elsewhere(issue_id, owner):
            elsewhere(issue_id, owner, pretty=pretty)
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)


def block(ctx: typer.Context, card_id: str = _BlockedId, by: str = _By, pretty: bool = _Pretty) -> None:
    """Mark a card as blocked by another card or an open issue."""
    match board_controller(ctx).block(BlockCard(Path.cwd().resolve(), card_id, by)):
        case Blocked(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)
        case Unknown(blocker_id):
            _unknown(blocker_id, pretty=pretty)
        case Unfit(kind):
            _unfit(kind, pretty=pretty)
        case Looped(blocked_id, blocker_id):
            refuse("CycleError", f"blocking {blocked_id} on {blocker_id} would create a cycle", pretty=pretty)


def unblock(ctx: typer.Context, card_id: str = _UnblockedId, by: str = _UnblockBy, pretty: bool = _Pretty) -> None:
    """Remove a blocked-by relationship."""
    match board_controller(ctx).unblock(UnblockCard(Path.cwd().resolve(), card_id, by)):
        case Unblocked(detail):
            render(_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)


def tree(ctx: typer.Context, card_id: str | None = _TreeRoot, pretty: bool = _Pretty) -> None:
    """Print the hierarchy and dependency tree."""
    match board_controller(ctx).tree(ShowTree(Path.cwd().resolve(), card_id)):
        case Grown(trees):
            render(_drawn(trees) if pretty else [_tree(grown) for grown in trees], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)


def next_cards(
    ctx: typer.Context,
    limit: int | None = _Limit,
    parent: str | None = _ReadyParent,
    pretty: bool = _Pretty,
) -> None:
    """List unblocked todo cards, oldest first."""
    match board_controller(ctx).next_cards(NextCards(Path.cwd().resolve(), limit, parent)):
        case Ready(details):
            render(_lines(details) if pretty else [_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(missing_id):
            _missing(missing_id, pretty=pretty)
        case Foreign(foreign_id, owner):
            _foreign(foreign_id, owner, pretty=pretty)


def outside(start: str, *, pretty: bool = False) -> NoReturn:
    refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=pretty)


def _missing(card_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)


def _foreign(card_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse("CardNotFoundError", foreign_message("card", card_id, owner), pretty=pretty)


def elsewhere(issue_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse("IssueNotFoundError", foreign_message("issue", issue_id, owner), pretty=pretty)


def abroad(document_id: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse("DocumentNotFoundError", foreign_message("document", document_id, owner), pretty=pretty)


_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


def nowhere(entity_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("EntityNotFoundError", f"no entity with id {entity_id}", pretty=pretty)


def alien(entity_id: str, kind: str, owner: Owner, *, pretty: bool = False) -> NoReturn:
    refuse(_NOT_FOUND[kind], foreign_message(kind, entity_id, owner), pretty=pretty)


def malformed(tag: str, *, pretty: bool = False) -> NoReturn:
    refuse("InvalidTagError", f"invalid tag {tag!r}: use lowercase letters, digits, '-', '_' and '/'", pretty=pretty)


def foreign_message(what: str, item_id: str, owner: Owner) -> str:
    """`brd`'s refusal of an id another project owns: `what` names its kind."""
    return f"no {what} with id {item_id} in this project; it belongs to project {owner.name} ({owner.id})"


def escaped(path: str, root: str, *, pretty: bool = False) -> NoReturn:
    refuse("PathOutsideProjectError", f"{path} is outside the project root {root}", pretty=pretty)


def document_summary(detail: DocumentDetail) -> dict[str, object]:
    """A document as `doc add`, `doc list` and `show` answer it, keys in `brd`'s order, its tags ascending."""
    document = detail.document
    return {"id": document.id, "kind": "document", "title": document.title, "source_path": document.source_path,
            "source_state": detail.state, "tags": list(detail.tags), "created_at": document.created_at,
            "updated_at": document.updated_at}


def _document_detail(detail: DocumentDetail) -> dict[str, object]:
    owner = {"id": detail.owner.id, "name": detail.owner.name}
    return {**document_summary(detail), "content": detail.content, "refs": [reference_dict(ref) for ref in detail.refs],
            "referenced_by": [reference_dict(ref) for ref in detail.referenced_by], "project": owner}


def _document_text(detail: DocumentDetail) -> str:
    parts = [f"{detail.document.title}  [{detail.state}]  ({detail.document.id})", f"path: {detail.document.source_path}"]
    if detail.tags:
        parts.append("tags: " + " ".join(f"#{tag}" for tag in detail.tags))
    if detail.content:
        parts += ["", _own_text(detail.rendered, detail.content)]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    return "\n".join(parts)


def _unknown(blocker_id: str, *, pretty: bool = False) -> NoReturn:
    refuse("CardNotFoundError", f"no card or issue with id {blocker_id}", pretty=pretty)


def _unfit(kind: str, *, pretty: bool = False) -> NoReturn:
    refuse("InvalidBlockerError", f"a {kind} can't block a card; only cards and issues can", pretty=pretty)


def _detail(detail: CardDetail) -> dict[str, object]:
    card = detail.card
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": detail.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [blocker.id for blocker in detail.blockers],
        "blockers": [_blocker(blocker) for blocker in detail.blockers],
        "children": list(detail.children),
        "comments": [comment_dict(comment) for comment in detail.comments],
        "refs": [reference_dict(ref) for ref in detail.refs],
        "referenced_by": [reference_dict(ref) for ref in detail.referenced_by],
    }


def issue_detail(detail: IssueDetail) -> dict[str, object]:
    """The issue detail as every issue command answers it, keys in `brd`'s order, its references both ways; `show`
    adds `project`."""
    issue = detail.issue
    return {
        "id": issue.id,
        "kind": "issue",
        "title": issue.title,
        "body": issue.body,
        "status": issue.status,
        "close_reason": issue.close_reason,
        "blocks": [card.id for card in detail.blocks],
        "created_at": issue.created_at,
        "updated_at": issue.updated_at,
        "comments": [comment_dict(comment) for comment in detail.comments],
        "refs": [reference_dict(ref) for ref in detail.refs],
        "referenced_by": [reference_dict(ref) for ref in detail.referenced_by],
    }


def reference_dict(reference: Reference) -> dict[str, object]:
    """A reference as every detail and `ref add`/`ref remove` answer it, keys in `brd`'s order; `kind` and `title` are
    `None` for an id that is no entity."""
    return {"id": reference.id, "kind": reference.kind, "title": reference.title, "origin": reference.origin}


def _reference_lines(refs: Sequence[Reference], referenced_by: Sequence[Reference]) -> list[str]:
    lines = [f"{label}: {items}" for label, items in (("refs", _items(refs)), ("referenced by", _items(referenced_by))) if items]
    return ["", *lines] if lines else []


def _items(references: Sequence[Reference]) -> str:
    first: dict[str, Reference] = {}
    for reference in references:
        first.setdefault(reference.id, reference)
    return ", ".join(f"not-found {item.id}" if item.kind is None else f"{item.title} ({item.kind})" for item in first.values())


def comment_dict(comment: Comment) -> dict[str, object]:
    """A comment as every comment command and every detail answers it, keys in `brd`'s order."""
    return {"id": comment.id, "entity_id": comment.entity_id, "author": comment.author, "body": comment.body,
            "created_at": comment.created_at}


def comment_lines(comments: Sequence[Comment], bodies: Sequence[str] = ()) -> list[str]:
    """`brd`'s text of `comments`, in their order: for each, `author · YYYY-MM-DD HH:MM`, then each line of its body
    after two spaces, the body being the one of `bodies` at the comment's position, its links rendered, or the stored
    one when `bodies` is empty."""
    lines: list[str] = []
    for comment, body in zip(comments, bodies or [comment.body for comment in comments], strict=True):
        lines.append(f"{comment.author} · {comment.created_at[:16].replace('T', ' ')}")
        lines += [f"  {line}" for line in body.splitlines()]
    return lines


def _tree(tree: CardTree) -> dict[str, object]:
    card = tree.card
    return {
        "id": card.id,
        "title": card.title,
        "description": card.description,
        "status": tree.status,
        "blocked_by": [blocker.id for blocker in tree.blockers],
        "blockers": [_blocker(blocker) for blocker in tree.blockers],
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "children": [_tree(child) for child in tree.children],
    }


def _drawn(trees: Sequence[CardTree], prefix: str = "") -> str:
    lines: list[str] = []
    for index, tree in enumerate(trees):
        last = index == len(trees) - 1
        lines.append(f"{prefix}{'└── ' if last else '├── '}{tree.card.title} [{tree.status}] ({tree.card.id})")
        if tree.children:
            lines.append(_drawn(tree.children, prefix + ("    " if last else "│   ")))
    return "\n".join(lines)


def _lines(details: Sequence[CardDetail]) -> str:
    return "\n".join(f"{detail.card.id}  [{detail.status}]  {detail.card.title}" for detail in details)


def _described(detail: CardDetail) -> str:
    parts = [f"{detail.card.title}  [{detail.status}]  ({detail.card.id})"]
    if detail.blockers:
        parts.append("blocked by: " + ", ".join(_entry(blocker, detail.owner) for blocker in detail.blockers))
    if detail.card.description:
        parts += ["", _own_text(detail.rendered, detail.card.description)]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments, _bodies(detail.rendered))]
    return "\n".join(parts)


def _issue_text(detail: IssueDetail) -> str:
    issue = detail.issue
    status = issue.status if issue.close_reason is None else f"{issue.status}: {issue.close_reason}"
    parts = [f"{issue.title}  [{status}]  ({issue.id})"]
    if detail.blocks:
        parts.append("blocks: " + ", ".join(f"[[{card.title}]]" for card in detail.blocks))
    if issue.body:
        parts += ["", _own_text(detail.rendered, issue.body)]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments, _bodies(detail.rendered))]
    return "\n".join(parts)


def _own_text(rendered: Rendered | None, stored: str) -> str:
    return stored if rendered is None else rendered.body


def _bodies(rendered: Rendered | None) -> tuple[str, ...]:
    return () if rendered is None else rendered.comments


def _entry(blocker: Blocker, owner: Owner) -> str:
    if blocker.kind is None or blocker.project is None:
        return f"not-found {blocker.id}"
    if blocker.project.id != owner.id:
        return f"{blocker.project.name}: {blocker.title}"
    if blocker.kind == "issue":
        return f"[[{blocker.title}]] (issue, {blocker.status})"
    return f"[[{blocker.title}]] (card)"


def _blocker(blocker: Blocker) -> dict[str, object]:
    project = None if blocker.project is None else {"id": blocker.project.id, "name": blocker.project.name}
    return {"id": blocker.id, "kind": blocker.kind, "project": project, "title": blocker.title, "status": blocker.status,
            "released": blocker.released}


def register(cli: typer.Typer) -> None:
    """Add `add`, `show`, `list`, `update`, `delete`, `block`, `unblock`, `tree` and `next` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
    cli.command()(update)
    cli.command()(delete)
    cli.command()(block)
    cli.command()(unblock)
    cli.command()(tree)
    cli.command(name="next")(next_cards)
