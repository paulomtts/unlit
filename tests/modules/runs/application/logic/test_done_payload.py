from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.application.logic.done_payload import done_payload
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def planned(story_id: str, level: int = 0) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={}, tip=f"m3/{story_id}")


def test_the_keys_come_in_order_and_each_wave_is_numbered_from_zero():
    completed = ["a1", "b1"]
    tips = [{"story": "c", "tip": "m3/c"}]
    warnings = ["w1"]

    payload = done_payload("r1", [[planned("a", 5), planned("b")], [planned("c", 0)]], completed, tips, warnings)

    assert list(payload.items()) == [
        ("done", True),
        ("run_id", "r1"),
        ("levels", [{"level": 0, "stories": ["a", "b"]}, {"level": 1, "stories": ["c"]}]),
        ("completed", ["a1", "b1"]),
        ("tips", [{"story": "c", "tip": "m3/c"}]),
        ("warnings", ["w1"]),
    ]


def test_no_wave_gives_no_levels():
    payload = done_payload("r1", [], [], [], [])

    assert payload["levels"] == []


def test_the_three_lists_are_the_very_objects_given():
    completed: list[str] = []
    tips: list[dict[str, str]] = []
    warnings: list[str] = []

    payload = done_payload("r1", [[planned("a")]], completed, tips, warnings)

    assert (payload["completed"] is completed, payload["tips"] is tips, payload["warnings"] is warnings) == (
        True, True, True,
    )


def test_there_is_no_integrated_key():
    payload = done_payload("r1", [[planned("a")]], ["a1"], [], [])

    assert "integrated" not in payload
