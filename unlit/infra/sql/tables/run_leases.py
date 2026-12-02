RUN_LEASES = (
    """CREATE TABLE IF NOT EXISTS run_leases (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT PRIMARY KEY,
    token TEXT NOT NULL,
    pid INTEGER NOT NULL,
    host TEXT NOT NULL,
    acquired_at TEXT NOT NULL,
    heartbeat_at TEXT NOT NULL,
    accepting INTEGER NOT NULL
)""",
)
