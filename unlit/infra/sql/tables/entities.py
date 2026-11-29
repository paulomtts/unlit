ENTITIES = (
    """CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('card', 'issue', 'document')),
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE
)""",
    "CREATE INDEX entities_project ON entities(project_id, kind)",
)
