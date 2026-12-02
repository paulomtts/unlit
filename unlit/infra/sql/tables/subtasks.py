SUBTASKS = (
    """CREATE TABLE IF NOT EXISTS subtasks (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    branch TEXT NOT NULL,
    base_branch TEXT NOT NULL,
    status TEXT NOT NULL,
    worktree_path TEXT,
    position INTEGER NOT NULL,
    PRIMARY KEY (run_id, story_id, card_id)
)""",
)
