BOARD_COMMENTS = (
    """CREATE TABLE IF NOT EXISTS board_comments (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    key TEXT NOT NULL,
    body TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('pending', 'posted', 'abandoned')),
    comment_id TEXT,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    posted_at TEXT,
    PRIMARY KEY (project_id, key)
)""",
)
