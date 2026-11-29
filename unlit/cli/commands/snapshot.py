import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.commands.board import comment_dict, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    CardTree,
    Corrupt,
    DocumentDetail,
    Escaped,
    ExportBoard,
    Exported,
    ImportBoard,
    Imported,
    ImportReport,
    Inconsistent,
    Occupied,
    Outside,
    Owned,
    ProjectSnapshot,
    Repeated,
    Replacement,
    Unreadable,
)

_All = typer.Option(False, "--all", help="Export every registered project, not just the current one; works from any directory.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_File = typer.Argument(..., help="Path to a `brd export` file (or an older `brd tree` snapshot).")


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


def import_snapshot(ctx: typer.Context, file: Path = _File, pretty: bool = _Pretty) -> None:
    """Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is
    not in one."""
    match board_controller(ctx).load(ImportBoard(Path.cwd().resolve(), file)):
        case Imported(report):
            render(_import_text(report) if pretty else asdict(report), pretty=pretty)
        case Unreadable(path, reason):
            refuse("ImportReadError", f"could not read a JSON snapshot from {path}: {reason}", pretty=pretty)
        case Corrupt(detail):
            refuse("ImportFormatError", detail, pretty=pretty)
        case Inconsistent(reason):
            refuse("ImportFormatError", f"snapshot is internally inconsistent: {reason}", pretty=pretty)
        case Owned(entity_id, owner):
            refuse("EntityAlreadyExistsError", f"entity {entity_id} already exists in project {owner.name} ({owner.id})", pretty=pretty)
        case Repeated(comment_id, None):
            refuse("EntityAlreadyExistsError", f"comment {comment_id} already exists", pretty=pretty)
        case Repeated(comment_id, owner):
            refuse("EntityAlreadyExistsError", f"comment {comment_id} already exists in project {owner.name} ({owner.id})", pretty=pretty)
        case Occupied(replacements):
            _not_empty(replacements, pretty=pretty)


def _import_text(report: ImportReport) -> str:
    lines = [f"{line.project.name} ({line.project.root_path}): +{line.cards} cards, +{line.issues} issues, +{line.documents} "
             f"documents, +{line.comments} comments{' [registered]' if line.registered else ''}" for line in report.projects]
    return "\n".join([*lines, f"not-found edge targets: {report.not_found_edges}"])


def register(cli: typer.Typer) -> None:
    """Add `export` and `import` to `cli` as top-level commands."""
    cli.command()(export)
    cli.command(name="import")(import_snapshot)


def _not_empty(replacements: Sequence[Replacement], *, pretty: bool) -> NoReturn:
    held = "; ".join(f"{item.project.name} ({item.project.id}) has {item.removed.cards} cards, {item.removed.issues} issues and "
                     f"{item.removed.documents} documents" for item in replacements)
    refuse("ProjectNotEmptyError", f"target project already has entities: {held}; pass --yes to replace their contents", pretty=pretty)
