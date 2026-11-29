import pytest

from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.domain.published import Owner, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=LATER)
RECORDED = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/elsewhere/source", created_at=LATER)
FRESH = "7c9e6679-7425-40de-944b-e07fc1f90ae7"


@pytest.mark.parametrize("owner, registered, recorded, cwd, expected", [
    pytest.param(Owner(HOME.id, "home"), (HOME, AWAY), RECORDED, "/r/home/src/deep", (HOME, False),
                 id="the current project wins, as registered, the recorded root ignored (brd test_snapshot.py:553)"),
    pytest.param(Owner(AWAY.id, "away"), (HOME, AWAY), ProjectRecord(HOME.id, "home", "/r/home", OLD), "/r/away", (AWAY, False),
                 id="the current project wins whatever id the entry records"),
    pytest.param(None, (HOME, AWAY), RECORDED, "/r/fresh", (ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True),
                 id="none: registered with the recorded id, name and created_at at the working directory (brd test_snapshot.py:499)"),
    pytest.param(None, (HOME, AWAY), ProjectRecord(HOME.id, "source", "/x", LATER), "/r/fresh",
                 (ProjectRecord(FRESH, "source", "/r/fresh", LATER), True),
                 id="none, the recorded id taken: the fresh id (brd test_snapshot.py:520)"),
    pytest.param(None, (), RECORDED, "/r/fresh", (ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True),
                 id="none registered at all"),
])
def test_import_target(owner, registered, recorded, cwd, expected):
    assert import_target(owner, registered, recorded, cwd, FRESH) == expected
