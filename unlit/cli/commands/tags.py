from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import alien, malformed, nowhere, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddTags,
    Alien,
    Labels,
    ListTags,
    Malformed,
    Nowhere,
    Outside,
    RemoveTags,
    Tagged,
    Tally,
    Untaggable,
    Untagged,
)

app = typer.Typer(help="Tag documents.", no_args_is_help=True)

_DocumentId = typer.Argument(..., metavar="ENTITY_ID", help="Document id.")
_Added = typer.Argument(..., metavar="TAG...", help="Tags to add.")
_Removed = typer.Argument(..., metavar="TAG...", help="Tags to remove.")
_Only = typer.Argument(None, metavar="ENTITY_ID", help="Only this entity's tags.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, entity_id: str = _DocumentId, tags: list[str] = _Added, pretty: bool = _Pretty) -> None:
    """Add tags."""
    match board_controller(ctx).add_tags(AddTags(Path.cwd().resolve(), entity_id, tuple(tags))):
        case Tagged(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Untaggable(kind):
            refuse("NotTaggableError", f"{kind}s can't be tagged", pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="remove")
def remove(ctx: typer.Context, entity_id: str = _DocumentId, tags: list[str] = _Removed, pretty: bool = _Pretty) -> None:
    """Remove tags."""
    match board_controller(ctx).remove_tags(RemoveTags(Path.cwd().resolve(), entity_id, tuple(tags))):
        case Untagged(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Untaggable(kind):
            refuse("NotTaggableError", f"{kind}s can't be tagged", pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="list")
def list_tags(ctx: typer.Context, entity_id: str | None = _Only, pretty: bool = _Pretty) -> None:
    """List one entity's tags, or every tag in the project with counts."""
    match board_controller(ctx).list_tags(ListTags(Path.cwd().resolve(), entity_id)):
        case Labels(tagged_id, held):
            render(_labels(tagged_id, held), pretty=pretty)
        case Tally(counts):
            render([{"tag": count.tag, "count": count.count} for count in counts], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)


def _labels(entity_id: str, tags: Sequence[str]) -> dict[str, object]:
    return {"id": entity_id, "tags": list(tags)}
