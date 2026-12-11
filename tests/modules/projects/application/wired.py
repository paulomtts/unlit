"""The projects use cases over the real program, with the test's projects in its SQLite and the test's documents in
its SQLite and its backup folder, all in the sandbox."""
import hashlib
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from uuid import UUID

from tests.fakes.edges import DATA, fake_edges, wired_app
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.projects.builders import AN_ID, NOW
from unlit.bootstrap.app import App
from unlit.modules.projects.application.controller import ProjectsController
from unlit.modules.projects.domain.published import Project

BACKUPS: Path = DATA / "unlit" / "docs"
"""The folder the wired program keeps document backups in, one `<document id>.md` file each."""


def wired(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    store: bool = False,
) -> App:
    """The app `wired_app()` builds over edge fakes whose clock answers `now` and whose id source answers `ids` in
    order, after each of `projects` is registered as given and each document of `documents` (a project id mapped to the
    ids of its documents) is stored as the board stores one: its `entities` and `documents` rows and its backup file
    `BACKUPS / "<id>.md"`. `store=True` opens the store, so its file exists, migrated; with no `projects`, no
    `documents` and `store=False` nothing is written."""
    app = wired_app(fake_edges(now=now, ids=FakeIdSource(*ids)))
    for project in projects:
        app.ports.projects.repo.register(project)
    for project_id, document_ids in (documents or {}).items():
        for document_id in document_ids:
            _document(app, project_id, document_id, now)
    if store:
        with app.store.connect():
            pass
    return app


def controller(
    projects: Iterable[Project] = (),
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    documents: Mapping[str, Sequence[str]] | None = None,
    store: bool = False,
) -> ProjectsController:
    """The projects controller of `wired(projects, now, ids, documents, store)`."""
    return wired(projects, now, ids, documents, store).projects


def _document(app: App, project_id: str, document_id: str, now: datetime) -> None:
    data = f"# {document_id}\n".encode()
    stamp = now.isoformat()
    with app.store.connect() as connection:
        connection.execute("INSERT INTO entities (id, kind, project_id) VALUES (?, 'document', ?)", (document_id, project_id))
        connection.execute(
            "INSERT INTO documents (id, project_id, title, source_path, stem, content_hash, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (document_id, project_id, document_id, f"docs/{document_id}.md", document_id,
             hashlib.sha256(data).hexdigest(), stamp, stamp),
        )
        connection.commit()
    app.ports.board.backups.write(document_id, data)
