from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import alien, nowhere, outside, reference_dict
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddRef,
    Alien,
    Nowhere,
    Outside,
    Reference,
    Referenced,
    Reflexive,
    RemoveRef,
    Unreferenced,
)

app = typer.Typer(help="Explicit references between entities.", no_args_is_help=True)

_Source = typer.Argument(..., metavar="SRC_ID", help="Referencing entity id.")
_Target = typer.Argument(..., metavar="DST_ID", help="Referenced entity id.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, src_id: str = _Source, dst_id: str = _Target, pretty: bool = _Pretty) -> None:
    """Add an explicit reference."""
    match board_controller(ctx).add_ref(AddRef(Path.cwd().resolve(), src_id, dst_id)):
        case Referenced(entity_id, refs):
            render(_answer(entity_id, refs), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)
        case Reflexive(entity_id):
            refuse("SelfReferenceError", f"{entity_id} can't reference itself", pretty=pretty)


@app.command(name="remove")
def remove(ctx: typer.Context, src_id: str = _Source, dst_id: str = _Target, pretty: bool = _Pretty) -> None:
    """Remove an explicit reference ([[links]] are managed by editing text)."""
    match board_controller(ctx).remove_ref(RemoveRef(Path.cwd().resolve(), src_id, dst_id)):
        case Unreferenced(entity_id, refs):
            render(_answer(entity_id, refs), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Alien(foreign_id, kind, owner):
            alien(foreign_id, kind, owner, pretty=pretty)


def _answer(entity_id: str, refs: Sequence[Reference]) -> dict[str, object]:
    return {"id": entity_id, "refs": [reference_dict(ref) for ref in refs]}
