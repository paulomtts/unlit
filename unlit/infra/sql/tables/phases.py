PHASES = (
    """CREATE TABLE IF NOT EXISTS phases (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT,
    ended_at TEXT,
    position INTEGER NOT NULL,
    detail TEXT,
    PRIMARY KEY (run_id, story_id, card_id, name)
)""",
)
