ATTEMPTS = (
    """CREATE TABLE IF NOT EXISTS attempts (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    story_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    n INTEGER NOT NULL,
    status TEXT NOT NULL,
    exit_code INTEGER,
    duration REAL,
    prompt_path TEXT,
    result_path TEXT,
    stdout_path TEXT,
    dispatch TEXT NOT NULL,
    PRIMARY KEY (run_id, story_id, card_id, phase, n)
)""",
)
