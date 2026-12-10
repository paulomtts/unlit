"""The board's controller as `bootstrap/` wires it, over the edge fakes, from a starting state written through the
real stores in the sandbox."""
import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any
from uuid import UUID

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.board import builders
from unlit.bootstrap.app import App
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, ProjectRecord

ROOT = REPO / "home"
"""The sandbox root of `builders.HOME`; a `cwd` at or under it makes HOME the current project."""

AWAY_ROOT = REPO / "away"
"""The sandbox root of `builders.AWAY`; neither root is above the other."""

HOME_RECORD = replace(builders.HOME_RECORD, root_path=str(ROOT))
"""HOME as the registry stores it, rooted at `ROOT`."""

AWAY_RECORD = replace(builders.AWAY_RECORD, root_path=str(AWAY_ROOT))
"""AWAY as the registry stores it, rooted at `AWAY_ROOT`."""

_EMPTY_HASH = hashlib.sha256(b"").hexdigest()
_NOTHING: Mapping[Any, Any] = MappingProxyType({})


@dataclass(frozen=True)
class Wired:
    """The board's real controller and the app it was wired in, whose `ports` a test may read after the call."""

    board: BoardController
    app: App


def wired(
    *,
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
    cards: Iterable[tuple[str, Card]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
    comments: Iterable[Comment] = (),
    edges: Iterable[tuple[str, str]] = (),
    tags: Iterable[tuple[str, str]] = (),
    refs: Iterable[tuple[str, str, str]] = (),
    documents: Iterable[tuple[str, Document]] = (),
    sources: Mapping[Path, bytes] = _NOTHING,
    links: Mapping[Path, Path] = _NOTHING,
    folders: Iterable[Path] = (),
    backups: Mapping[str, bytes] = _NOTHING,
    now: datetime = builders.NOW,
    ids: tuple[UUID, ...] = (builders.AN_ID,),
    author: str | None = "alice",
) -> Wired:
    """The app over `fake_edges` whose clock reads `now` and whose id source answers `ids`, with `registered` in the
    registry, and written through the real stores in this order: each `(project_id, card)` of `cards`, a card's parent
    before the card whatever the order given, a card whose parent is given but lies on a cycle (or under one) added
    without its parent, which is set once every card of `cards` is written, and a card whose parent is not given last;
    each `(project_id, entity_id, kind, title, status)` of `others`; each `(project_id, issue)` of `issues`; each
    `(project_id, document)` of `documents`; each comment of `comments`; each `(card_id, blocker_id)` edge of `edges`;
    each `(entity_id, tag)` of `tags`; each `(src_id, dst_id, origin)` of `refs`, an `explicit` one added and the `link`
    ones of a source stored together in the order given. Then, on disk: each `path: bytes` of `sources` written as a new
    file, its missing folders made; each `link: target` of `links` made a symlink to `target`, which need not exist, its
    missing folders made; each path of `folders` made a folder, its missing parents made; each `document_id: bytes` of
    `backups` stored through the app's document backups.

    An `others` kind other than `"document"` or `"issue"`, and a `refs` origin other than `"explicit"` or `"link"`, raise
    `ValueError`; a state the stores refuse raises the store's error, and a `sources` path or `links` link that already
    exists raises `FileExistsError`."""
    app = wired_app(fake_edges(clock=FakeClock(now), ids=FakeIdSource(*ids)), author=author)
    for record in registered:
        app.ports.projects.repo.register(record)
    in_order, parents_later = _parents_first(cards)
    for project_id, card in in_order:
        app.ports.board.cards.add(project_id, card)
    for card_id, parent_id in parents_later.items():
        app.ports.board.cards.update(card_id, {"parent_id": parent_id})
    for project_id, entity_id, kind, title, status in others:
        _write_other(app, project_id, entity_id, kind, title, status)
    for project_id, issue in issues:
        app.ports.board.issues.open(project_id, issue)
    for project_id, document in documents:
        app.ports.board.documents.add(project_id, document)
    for comment in comments:
        app.ports.board.comments.add(comment)
    for card_id, blocker_id in edges:
        app.ports.board.cards.block(card_id, blocker_id)
    for entity_id, tag in tags:
        app.ports.board.tags.add(entity_id, (tag,))
    _write_refs(app, refs)
    for path, data in sources.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    for link, target in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    for document_id, data in backups.items():
        app.ports.board.backups.write(document_id, data)
    return Wired(board=app.board, app=app)


def _parents_first(cards: Iterable[tuple[str, Card]]) -> tuple[list[tuple[str, Card]], dict[str, str]]:
    pending = list(cards)
    given = {card.id for _, card in pending}
    ordered: list[tuple[str, Card]] = []
    placed: set[str] = set()
    while pending:
        ready = [row for row in pending if row[1].parent_id is None or row[1].parent_id in placed]
        if not ready:
            looped = [(project_id, card) for project_id, card in pending if card.parent_id in given]
            unknown = [(project_id, card) for project_id, card in pending if card.parent_id not in given]
            later = {card.id: card.parent_id for _, card in looped if card.parent_id is not None}
            return ordered + [(project_id, replace(card, parent_id=None)) for project_id, card in looped] + unknown, later
        ordered.extend(ready)
        placed.update(card.id for _, card in ready)
        pending = [row for row in pending if row[1].id not in placed]
    return ordered, {}


def _write_other(app: App, project_id: str, entity_id: str, kind: str, title: str, status: str | None) -> None:
    if kind == "document":
        app.ports.board.documents.add(project_id, Document(
            id=entity_id, title=title, source_path=f"{entity_id}.md", stem=entity_id, content_hash=_EMPTY_HASH,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    elif kind == "issue":
        app.ports.board.issues.open(project_id, Issue(
            id=entity_id, title=title, body=None, status=status, close_reason=None,
            created_at=builders.OLD, updated_at=builders.OLD,
        ))
    else:
        raise ValueError(f"wired() cannot write an entity of kind {kind!r}")


def _write_refs(app: App, refs: Iterable[tuple[str, str, str]]) -> None:
    links: dict[str, list[str]] = {}
    for src_id, dst_id, origin in refs:
        if origin == "explicit":
            app.ports.board.refs.add(src_id, dst_id)
        elif origin == "link":
            links.setdefault(src_id, []).append(dst_id)
        else:
            raise ValueError(f"wired() cannot write a reference of origin {origin!r}")
    for src_id, dst_ids in links.items():
        app.ports.board.refs.relink(src_id, dst_ids)


def controller(**given: Any) -> BoardController:
    """The board controller of `wired(**given)`."""
    return wired(**given).board
