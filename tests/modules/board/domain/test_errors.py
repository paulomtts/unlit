import pytest

from unlit.modules.board.domain.errors import (
    CommentTaken,
    EntityTaken,
    ProjectNotEmpty,
    RootHeld,
    RootsMissing,
    SnapshotInconsistent,
    SnapshotMalformed,
    SnapshotUnreadable,
)
from unlit.modules.board.domain.published import Owner, ProjectRecord, Removed, Replacement

AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
RECORD = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home",
                       created_at="2026-01-02T03:04:05.000006+00:00")
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
REPLACEMENT = Replacement(RECORD, Removed(2, 1, 0, 0), Removed(1, 0, 0, 0))
RECORDED = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/home",
                         created_at="2026-01-02T03:04:05.000006+00:00")


@pytest.mark.parametrize("error, kept", [
    pytest.param(SnapshotUnreadable("s.json", "boom"), {"path": "s.json", "reason": "boom"},
                 id="an unreadable file keeps its path and why"),
    pytest.param(SnapshotMalformed("snapshot contains duplicate ids"), {"detail": "snapshot contains duplicate ids"},
                 id="a malformed snapshot keeps the whole refusal"),
    pytest.param(SnapshotInconsistent("FOREIGN KEY constraint failed"), {"reason": "FOREIGN KEY constraint failed"},
                 id="an inconsistent snapshot keeps the store's reason"),
    pytest.param(EntityTaken(C1, AWAY), {"entity_id": C1, "owner": AWAY}, id="a taken entity id keeps its owner"),
    pytest.param(CommentTaken(M1, AWAY), {"comment_id": M1, "owner": AWAY}, id="a taken comment id keeps its owner"),
    pytest.param(CommentTaken(M1, None), {"comment_id": M1, "owner": None}, id="a taken comment id may have no owner"),
    pytest.param(ProjectNotEmpty((REPLACEMENT,)), {"replacements": (REPLACEMENT,)},
                 id="projects that are not empty keep every replacement"),
    pytest.param(RootHeld(RECORDED, RECORD), {"recorded": RECORDED, "holder": RECORD},
                 id="a held root keeps the entry's record and the holder"),
    pytest.param(RootsMissing((RECORDED,)), {"projects": (RECORDED,)}, id="missing roots keep every entry's record"),
])
def test_an_import_error_keeps_its_fields(error, kept):
    assert vars(error) == kept
