CHECKPOINTS = (
    """CREATE TABLE IF NOT EXISTS checkpoints (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    workflow TEXT NOT NULL,
    digest TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('turn', 'parked', 'done', 'escalated')),
    agent TEXT NOT NULL,
    saved_at TEXT NOT NULL,
    PRIMARY KEY (run_id, card_id, seq)
)""",
)
