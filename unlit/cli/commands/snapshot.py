import json
from dataclasses import asdict
from pathlib import Path

import typer

from unlit.cli.commands.board import comment_dict, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import render
from unlit.modules.board.contract import CardTree, DocumentDetail, Escaped, ExportBoard, Exported, Outside, ProjectSnapshot

_All = typer.Option(False, "--all", help="Export every registered project, not just the current one; works from any directory.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


def export(ctx: typer.Context, everything: bool = _All, pretty: bool = _Pretty) -> None:
    """Print a JSON snapshot: a list of project entries, each with its cards, issues, documents, comments, tags and refs.
    Only the current project unless --all."""
    match board_controller(ctx).export(ExportBoard(Path.cwd().resolve(), everything)):
        case Exported(snapshots):
            data = {"brd_export": 2, "projects": [_entry(snapshot) for snapshot in snapshots]}
            render(json.dumps(data, indent=2) if pretty else data, pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(path, root):
            escaped(path, root, pretty=pretty)


def _entry(snapshot: ProjectSnapshot) -> dict[str, object]:
    return {
        "project": asdict(snapshot.project),
        "cards": [_node(tree) for tree in snapshot.cards],
        "issues": [asdict(issue) for issue in snapshot.issues],
        "documents": [_document(detail) for detail in snapshot.documents],
        "comments": [comment_dict(comment) for comment in snapshot.comments],
        "tags": [asdict(tag) for tag in snapshot.tags],
        "refs": [asdict(ref) for ref in snapshot.refs],
    }


def _node(tree: CardTree) -> dict[str, object]:
    card = tree.card
    return {
        "id": card.id,
        "title": card.title,
        "description": card.description,
        "status": tree.status,
        "blocked_by": [blocker.id for blocker in tree.blockers],
        "created_at": card.created_at,
        "updated_at": card.updated_at,
        "children": [_node(child) for child in tree.children],
    }


def _document(detail: DocumentDetail) -> dict[str, object]:
    document = detail.document
    return {"id": document.id, "title": document.title, "source_path": document.source_path, "content": detail.content,
            "content_hash": document.content_hash, "created_at": document.created_at, "updated_at": document.updated_at}


def register(cli: typer.Typer) -> None:
    """Add `export` to `cli` as a top-level command."""
    cli.command()(export)
