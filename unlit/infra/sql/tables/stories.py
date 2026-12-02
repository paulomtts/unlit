STORIES = (
    """CREATE TABLE IF NOT EXISTS stories (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    title TEXT NOT NULL,
    level INTEGER NOT NULL,
    status TEXT NOT NULL,
    tip_branch TEXT,
    position INTEGER NOT NULL,
    PRIMARY KEY (run_id, card_id)
)""",
)
