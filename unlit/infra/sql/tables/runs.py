RUNS = (
    """CREATE TABLE IF NOT EXISTS runs (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    id TEXT PRIMARY KEY,
    workflow TEXT NOT NULL,
    repo_dir TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    branch_prefix TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT,
    config TEXT NOT NULL,
    milestone_id TEXT
)""",
)
