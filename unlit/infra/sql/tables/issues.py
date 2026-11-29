ISSUES = (
    """CREATE TABLE issues (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    close_reason TEXT CHECK (close_reason IN ('resolved', 'wontfix', 'duplicate')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)""",
)
