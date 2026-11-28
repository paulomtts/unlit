from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddCard,
    Added,
    Card,
    Cyclic,
    Derived,
    Foreign,
    Invalid,
    ListCards,
    Listed,
    Missing,
    Outside,
    ShowCard,
    Shown,
    UpdateCard,
    Updated,
)

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")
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


def add(ctx: typer.Context, title: str = _Title, description: str | None = _Description, parent: str | None = _Parent) -> None:
    """Create a card."""
    match board_controller(ctx).add(AddCard(Path.cwd().resolve(), title, description, parent)):
        case Added(card):
            render(_detail(card, ()), pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=False)
        case Foreign(card_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )


def show(ctx: typer.Context, entity_id: str = _EntityId) -> None:
    """Show a card, issue, or document in full."""
    match board_controller(ctx).show(ShowCard(Path.cwd().resolve(), entity_id)):
        case Shown(detail):
            owner = {"id": detail.owner.id, "name": detail.owner.name}
            render({**_detail(detail.card, detail.children), "project": owner}, pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card, issue, or document with id {card_id}", pretty=False)


def list_cards(ctx: typer.Context, status: str | None = _StatusFilter, parent: str | None = _ParentFilter) -> None:
    """List cards, optionally filtered."""
    match board_controller(ctx).list_cards(ListCards(Path.cwd().resolve(), status, parent)):
        case Listed(details):
            render([_detail(detail.card, detail.children) for detail in details], pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)


def update(
    ctx: typer.Context,
    card_id: str = _CardId,
    title: str | None = _NewTitle,
    description: str | None = _NewDescription,
    status: str | None = _NewStatus,
    parent: str | None = _NewParent,
    clear_parent: bool = _ClearParent,
) -> None:
    """Edit a card's fields."""
    cmd = UpdateCard(Path.cwd().resolve(), card_id, title, description, status, parent, clear_parent)
    match board_controller(ctx).update(cmd):
        case Updated(detail):
            render(_detail(detail.card, detail.children), pretty=False)
        case Outside(start):
            refuse("ProjectNotFoundError", f"no registered project at or above {start}; run `unlit init` there", pretty=False)
        case Missing(missing_id):
            refuse("CardNotFoundError", f"no card with id {missing_id}", pretty=False)
        case Foreign(foreign_id, owner):
            refuse(
                "CardNotFoundError",
                f"no card with id {foreign_id} in this project; it belongs to project {owner.name} ({owner.id})",
                pretty=False,
            )
        case Derived():
            refuse("InvalidStatusError", "status cannot be set to 'blocked' directly; it is derived", pretty=False)
        case Invalid(invalid):
            refuse(
                "InvalidStatusError",
                f"invalid card status {invalid!r}; use one of todo, in_progress, done, merged, canceled, archived",
                pretty=False,
            )
        case Cyclic(child_id, parent_id):
            refuse("CycleError", f"setting {child_id}'s parent to {parent_id} would create a cycle", pretty=False)


def _detail(card: Card, children: tuple[str, ...]) -> dict[str, object]:
    return {
        "id": card.id,
        "kind": "card",
        "title": card.title,
        "description": card.description,
        "status": card.status,
        "parent_id": card.parent_id,
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "blocked_by": [],
        "blockers": [],
        "children": list(children),
        "comments": [],
        "refs": [],
        "referenced_by": [],
    }


def register(cli: typer.Typer) -> None:
    """Add `add`, `show`, `list` and `update` to `cli` as top-level commands."""
    cli.command()(add)
    cli.command()(show)
    cli.command(name="list")(list_cards)
    cli.command()(update)
