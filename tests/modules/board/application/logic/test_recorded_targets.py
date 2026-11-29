import pytest

from unlit.modules.board.application.logic.recorded_targets import recorded_targets
from unlit.modules.board.domain.errors import RootHeld, RootsMissing
from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=LATER)
SOURCE = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=LATER)
OTHER = ProjectRecord(id="5f5f5f5f-5f5f-45f5-85f5-5f5f5f5f5f5f", name="other", root_path="/r/other", created_at=OLD)
THIRD = ProjectRecord(id="5d5d5d5d-5d5d-45d5-85d5-5d5d5d5d5d5d", name="third", root_path="/r/third", created_at=OLD)
RENAMED_HOME = ProjectRecord(id=HOME.id, name="renamed", root_path="/elsewhere", created_at=LATER)
SQUATTING = ProjectRecord(id=SOURCE.id, name="source", root_path=AWAY.root_path, created_at=LATER)
RELATIVE = ProjectRecord(id=OTHER.id, name="other", root_path="relative/dir", created_at=OLD)
REGISTERED = (HOME, AWAY)


def _entry(project: ProjectRecord) -> IncomingEntry:
    return IncomingEntry(project, (), (), (), (), (), ())


@pytest.mark.parametrize("entries, folders, expected", [
    pytest.param([RENAMED_HOME], set(), [PlacedEntry(HOME, False, _entry(RENAMED_HOME))],
                 id="a registered id lands there as registered, its recorded name and root ignored (brd test_snapshot.py:725)"),
    pytest.param([SOURCE], {"/r/source"}, [PlacedEntry(SOURCE, True, _entry(SOURCE))],
                 id="a new project at its recorded root, the four recorded fields (brd test_snapshot.py:702)"),
    pytest.param([SOURCE, RENAMED_HOME, OTHER], {"/r/source", "/r/other"},
                 [PlacedEntry(SOURCE, True, _entry(SOURCE)), PlacedEntry(HOME, False, _entry(RENAMED_HOME)),
                  PlacedEntry(OTHER, True, _entry(OTHER))], id="in file order"),
])
def test_recorded_targets(entries, folders, expected):
    assert recorded_targets(REGISTERED, [_entry(project) for project in entries], folders) == tuple(expected)


@pytest.mark.parametrize("entries", [
    pytest.param([SQUATTING, OTHER], id="a root another project holds (brd test_snapshot.py:793)"),
    pytest.param([OTHER, SQUATTING], id="raised at once, before the missing root of an earlier entry is reported"),
])
def test_a_root_another_project_holds_is_refused_at_once(entries):
    with pytest.raises(RootHeld) as raised:
        recorded_targets(REGISTERED, [_entry(project) for project in entries], set())
    assert (raised.value.recorded, raised.value.holder) == (SQUATTING, AWAY)


@pytest.mark.parametrize("entries, folders, missing", [
    pytest.param([SOURCE, OTHER], set(), (SOURCE, OTHER), id="roots with no folder, all named in order (brd test_snapshot.py:743)"),
    pytest.param([SOURCE, OTHER, THIRD], {"/r/other"}, (SOURCE, THIRD), id="named even around a valid entry"),
    pytest.param([SOURCE, RELATIVE], {"/r/source", "relative/dir"}, (RELATIVE,),
                 id="a relative root is missing even where a folder answers (brd test_snapshot.py:760)"),
])
def test_roots_with_no_folder_are_all_named_in_one_refusal(entries, folders, missing):
    with pytest.raises(RootsMissing) as raised:
        recorded_targets(REGISTERED, [_entry(project) for project in entries], folders)
    assert raised.value.projects == missing
