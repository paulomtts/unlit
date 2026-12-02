CHECKPOINT_FLOORS = (
    """CREATE TABLE IF NOT EXISTS checkpoint_floors (
    project_id INTEGER NOT NULL REFERENCES projects(id),
    run_id TEXT NOT NULL,
    card_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    phase TEXT NOT NULL,
    loop INTEGER NOT NULL,
    source_run TEXT NOT NULL,
    floor INTEGER NOT NULL CHECK (floor >= 0),
    PRIMARY KEY (run_id, card_id, seq)
)""",
)
