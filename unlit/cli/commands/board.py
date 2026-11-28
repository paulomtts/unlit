from pathlib import Path

import typer

from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import AddCard, Added, Card, Foreign, Missing, Outside

_Title = typer.Option(..., "--title", help="Card title.")
_Description = typer.Option(None, "--description", help="Card description.")
_Parent = typer.Option(None, "--parent", help="Parent card id.")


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
    """Add `add` to `cli` as a top-level command."""
    cli.command()(add)
