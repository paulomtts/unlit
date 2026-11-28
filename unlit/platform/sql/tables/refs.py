REFS = (
    """CREATE TABLE refs (
    src_id TEXT NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    dst_id TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('explicit', 'link')),
    PRIMARY KEY (src_id, dst_id, origin)
)""",
    "CREATE INDEX refs_target ON refs(dst_id)",
)
