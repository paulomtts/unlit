CARDS = (
    """CREATE TABLE cards (
    id TEXT PRIMARY KEY REFERENCES entities(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL CHECK (status IN ('todo', 'in_progress', 'done', 'merged', 'canceled', 'archived')),
    parent_id TEXT REFERENCES cards(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)""",
    "CREATE INDEX cards_parent ON cards(parent_id, created_at)",
    """CREATE TRIGGER cards_parent_project_insert BEFORE INSERT ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END""",
    """CREATE TRIGGER cards_parent_project_update BEFORE UPDATE OF parent_id ON cards
    WHEN NEW.parent_id IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT NULL
     AND (SELECT project_id FROM entities WHERE id = NEW.parent_id) IS NOT (SELECT project_id FROM entities WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'a card''s parent must be in the same project as the card'); END""",
)
