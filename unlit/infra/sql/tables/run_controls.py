RUN_CONTROLS = (
    """CREATE TABLE IF NOT EXISTS run_controls (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    lease TEXT NOT NULL,
    command TEXT NOT NULL CHECK (command IN ('pause', 'cancel')),
    requested_at TEXT NOT NULL,
    handled_at TEXT,
    PRIMARY KEY (run_id, seq)
)""",
)
