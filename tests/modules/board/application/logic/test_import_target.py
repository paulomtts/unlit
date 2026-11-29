from pathlib import PurePosixPath

import pytest

from unlit.modules.board.application.logic.import_target import import_target
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Owner, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
NOW = "2026-11-28T20:10:15.123456+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=LATER)
RECORDED = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/elsewhere/source", created_at=LATER)
FRESH = "7c9e6679-7425-40de-944b-e07fc1f90ae7"


def _entry(project: ProjectRecord | None) -> IncomingEntry:
    return IncomingEntry(project, (), (), (), (), (), ())


@pytest.mark.parametrize("owner, registered, entry, cwd, expected", [
    pytest.param(Owner(HOME.id, "home"), (HOME, AWAY), _entry(RECORDED), PurePosixPath("/r/home/src/deep"),
                 PlacedEntry(HOME, False, _entry(RECORDED)),
                 id="the current project wins, as registered, the recorded root ignored (brd test_snapshot.py:553)"),
    pytest.param(Owner(AWAY.id, "away"), (HOME, AWAY), _entry(HOME), PurePosixPath("/r/away"), PlacedEntry(AWAY, False, _entry(HOME)),
                 id="the current project wins whatever id the entry records"),
    pytest.param(None, (HOME, AWAY), _entry(RECORDED), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True, _entry(RECORDED)),
                 id="none: registered with the recorded id, name and created_at at the working directory (brd test_snapshot.py:499)"),
    pytest.param(None, (HOME, AWAY), _entry(ProjectRecord(HOME.id, "source", "/x", LATER)), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(FRESH, "source", "/r/fresh", LATER), True,
                             _entry(ProjectRecord(HOME.id, "source", "/x", LATER))),
                 id="none, the recorded id taken: the fresh id (brd test_snapshot.py:520)"),
    pytest.param(None, (), _entry(RECORDED), PurePosixPath("/r/fresh"),
                 PlacedEntry(ProjectRecord(RECORDED.id, "source", "/r/fresh", LATER), True, _entry(RECORDED)), id="none registered at all"),
    pytest.param(None, (HOME, AWAY), _entry(None), PurePosixPath("/x/restored"),
                 PlacedEntry(ProjectRecord(FRESH, "restored", "/x/restored", NOW), True, _entry(None)),
                 id="none, and nothing recorded: the fresh id, the folder's name, its path and now (brd test_snapshot.py:538)"),
    pytest.param(Owner(HOME.id, "home"), (HOME, AWAY), _entry(None), PurePosixPath("/r/home"), PlacedEntry(HOME, False, _entry(None)),
                 id="nothing recorded lands in the current project"),
])
def test_import_target(owner, registered, entry, cwd, expected):
    assert import_target(owner, registered, entry, cwd, FRESH, NOW) == expected
