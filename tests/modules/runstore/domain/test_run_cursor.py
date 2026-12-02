import dataclasses

import pytest

from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor


def test_all_projects_is_the_one_sentinel_instance():
    assert (isinstance(ALL_PROJECTS, AllProjects), AllProjects() == ALL_PROJECTS, ALL_PROJECTS is not None) == (
        True,
        True,
        True,
    )


def test_a_run_cursor_is_frozen_and_equal_by_fields():
    cursor = RunCursor(started_at=None, id="run-a")
    with pytest.raises(dataclasses.FrozenInstanceError):
        cursor.id = "run-b"
    assert (
        [field.name for field in dataclasses.fields(RunCursor)],
        cursor == RunCursor(started_at=None, id="run-a"),
        cursor == RunCursor(started_at="2026-10-01T09:00:00+00:00", id="run-a"),
    ) == (["started_at", "id"], True, False)
