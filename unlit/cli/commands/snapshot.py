import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, astuple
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
    Held,
    ImportBoard,
    Imported,
    ImportedProject,
    ImportReport,
    Inconsistent,
    Occupied,
    Outside,
    Owned,
    ProjectSnapshot,
    Repeated,
    Replacement,
    Rootless,
    Unreadable,
)

_All = typer.Option(False, "--all", help="Export every registered project, not just the current one; works from any directory.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_File = typer.Argument(..., help="Path to a `brd export` file (or an older `brd tree` snapshot).")
_Yes = typer.Option(False, "--yes", help="Replace target projects that already have entities without asking.")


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


def import_snapshot(ctx: typer.Context, file: Path = _File, yes: bool = _Yes, pretty: bool = _Pretty) -> None:
    """Restore a snapshot. A one-project snapshot lands in the current project, registering the current directory if it is
    not in one. A multi-project snapshot places each entry in the registered project with its id, else registers it at its
    recorded root; it works from any directory. A target project that already has entities is replaced after a y/N
    confirmation; --yes skips it, and without a terminal and without --yes import refuses, writing nothing."""
    board = board_controller(ctx)
    command = ImportBoard(Path.cwd().resolve(), file)
    result = board.load(command)
    if isinstance(result, Occupied):
        result = board.load(ImportBoard(command.cwd, file, _agreed(result.replacements, yes, pretty=pretty)))
    match result:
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
        case Held(recorded, holder):
            refuse("ProjectAlreadyExistsError", f"{recorded.root_path} is already the root of project {holder.name} ({holder.id}), not of "
                   f"the snapshot's {recorded.name} ({recorded.id}); import that entry alone from its directory", pretty=pretty)
        case Rootless(projects):
            named = ", ".join(f"{project.name} ({project.root_path})" for project in projects)
            refuse("ProjectRootNotFoundError", f"no directory at the recorded root of {named}; create those directories, or import each "
                   "entry alone from its directory", pretty=pretty)


def _stdin_is_tty() -> bool:
    return sys.stdin.isatty()


def _agreed(replacements: Sequence[Replacement], yes: bool, *, pretty: bool) -> tuple[str, ...]:
    if not yes and not _stdin_is_tty():
        _not_empty(replacements, pretty=pretty)
    for item in replacements:
        typer.echo(_replacing(item), err=True)
    if not yes and not _confirmed(len(replacements)):
        refuse("Aborted", "Import cancelled; nothing was written.", pretty=pretty)
    return tuple(item.project.id for item in replacements)


def _confirmed(count: int) -> bool:
    try:
        return typer.confirm(f"Replace {count} project(s)? This cannot be undone.", default=False, err=True)
    except typer.Abort:
        return False


def _replacing(replacement: Replacement) -> str:
    project, removed, added = replacement.project, replacement.removed, replacement.added
    return (f"unlit: replacing {project.name} ({project.root_path}): -{removed.cards} cards, -{removed.issues} issues, "
            f"-{removed.documents} documents, -{removed.comments} comments / +{added.cards} cards, +{added.issues} issues, "
            f"+{added.documents} documents, +{added.comments} comments")


def _import_text(report: ImportReport) -> str:
    lines = [f"{line.project.name} ({line.project.root_path}): +{line.cards} cards, +{line.issues} issues, +{line.documents} "
             f"documents, +{line.comments} comments{_tag(line)}" for line in report.projects]
    return "\n".join([*lines, f"not-found edge targets: {report.not_found_edges}"])


def _tag(line: ImportedProject) -> str:
    if line.registered:
        return " [registered]"
    return " [replaced]" if any(astuple(line.removed)) else ""


def register(cli: typer.Typer) -> None:
    """Add `export` and `import` to `cli` as top-level commands."""
    cli.command()(export)
    cli.command(name="import")(import_snapshot)


def _not_empty(replacements: Sequence[Replacement], *, pretty: bool) -> NoReturn:
    held = "; ".join(f"{item.project.name} ({item.project.id}) has {item.removed.cards} cards, {item.removed.issues} issues and "
                     f"{item.removed.documents} documents" for item in replacements)
    refuse("ProjectNotEmptyError", f"target project already has entities: {held}; pass --yes to replace their contents", pretty=pretty)
