BLOCKED_BY = (
    """CREATE TABLE blocked_by (
    card_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    blocks_on_id TEXT NOT NULL,
    PRIMARY KEY (card_id, blocks_on_id)
)""",
    "CREATE INDEX blocked_by_target ON blocked_by(blocks_on_id)",
)
