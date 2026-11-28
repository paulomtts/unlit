DOCUMENTS = (
    """CREATE TABLE documents (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    stem TEXT NOT NULL COLLATE NOCASE,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (project_id, source_path),
    UNIQUE (project_id, stem COLLATE NOCASE)
)""",
    """CREATE TRIGGER documents_project_insert BEFORE INSERT ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END""",
    """CREATE TRIGGER documents_project_update BEFORE UPDATE OF id, project_id ON documents
    WHEN NEW.project_id IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a document must be in the same project as its entity'); END""",
)
