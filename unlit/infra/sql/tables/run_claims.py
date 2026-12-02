RUN_CLAIMS = (
    """CREATE TABLE IF NOT EXISTS run_claims (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    key TEXT NOT NULL,
    run_id TEXT NOT NULL,
    token TEXT NOT NULL,
    claimed_at TEXT NOT NULL,
    PRIMARY KEY (project_id, key)
)""",
)
