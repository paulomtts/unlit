import pytest
from pydantic import ValidationError

from unlit.modules.runs.domain import models, published, settings
from unlit.modules.runs.domain.published import Card, CardNode


def test_card_parses_a_show_payload_and_ignores_unknown_fields():
    card = Card.model_validate(
        {
            "id": "141c96e6-4a08-4905-b7a6-c0c993d1c20d",
            "title": "Add the unlit board adapter",
            "description": "the only caller of unlit",
            "status": "todo",
            "parent_id": "492ac463-8d23-4699-847c-31dc0aebd80f",
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T10:00:00+00:00",
            "blocked_by": [],
            "children": [],
        }
    )
    assert card.id == "141c96e6-4a08-4905-b7a6-c0c993d1c20d"
    assert card.title == "Add the unlit board adapter"
    assert card.status == "todo"
    assert card.parent_id == "492ac463-8d23-4699-847c-31dc0aebd80f"
    assert card.description == "the only caller of unlit"


@pytest.mark.parametrize("board_status", [
    pytest.param("todo", id="todo is kept as given"),
    pytest.param("in_progress", id="in_progress is kept as given"),
    pytest.param("done", id="done is kept as given"),
    pytest.param("blocked", id="blocked is kept as given"),
    pytest.param("on_hold", id="a status outside the run lifecycle is kept as given"),
])
def test_card_status_is_an_open_string_not_the_run_lifecycle_literal(board_status):
    assert Card(id="c1", title="t", status=board_status).status == board_status


def test_card_defaults_a_top_level_card_to_no_parent():
    card = Card(id="352e955b", title="Milestone 1", status="todo")
    assert card.parent_id is None
    assert card.description is None


def test_card_requires_id_title_and_status():
    with pytest.raises(ValidationError) as excinfo:
        Card.model_validate({"description": "no identity at all"})
    assert {error["loc"] for error in excinfo.value.errors()} == {("id",), ("title",), ("status",)}


@pytest.mark.parametrize("field", [
    pytest.param("id", id="an empty id is rejected"),
    pytest.param("status", id="an empty status is rejected"),
])
def test_card_rejects_empty_id_and_status(field):
    with pytest.raises(ValidationError) as excinfo:
        Card(**{"id": "c1", "title": "t", "status": "todo", field: ""})
    assert [error["loc"] for error in excinfo.value.errors()] == [(field,)]


def test_card_node_nests_milestone_story_subtask_depth():
    node = CardNode.model_validate(
        {
            "id": "352e955b",
            "title": "Milestone 1",
            "description": None,
            "status": "in_progress",
            "blocked_by": [],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T10:00:00+00:00",
            "children": [
                {
                    "id": "492ac463",
                    "title": "Naming and the unlit board adapter",
                    "description": None,
                    "status": "in_progress",
                    "blocked_by": [],
                    "children": [
                        {
                            "id": "141c96e6",
                            "title": "Add the unlit board adapter",
                            "description": None,
                            "status": "todo",
                            "blocked_by": [],
                            "children": [],
                        }
                    ],
                }
            ],
        }
    )
    assert node.id == "352e955b"
    assert [child.id for child in node.children] == ["492ac463"]
    assert [grandchild.id for grandchild in node.children[0].children] == ["141c96e6"]
    assert node.children[0].children[0].title == "Add the unlit board adapter"


def test_card_node_has_no_parent_id_field():
    assert "parent_id" not in CardNode.model_fields
    assert CardNode(id="c1", title="t", status="todo").children == []


def test_card_node_children_default_is_per_instance():
    first = CardNode(id="c1", title="t", status="todo")
    second = CardNode(id="c2", title="t", status="todo")
    first.children.append(CardNode(id="c3", title="t", status="todo"))
    assert second.children == []


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="a card defaults to no blockers and no creation time"),
    pytest.param(CardNode, id="a card node defaults to no blockers and no creation time"),
])
def test_board_card_models_default_blocked_by_to_empty_and_created_at_to_none(record):
    instance = record(id="c1", title="t", status="todo")
    assert instance.blocked_by == []
    assert instance.created_at is None


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="each card gets its own blockers list"),
    pytest.param(CardNode, id="each card node gets its own blockers list"),
])
def test_board_card_models_blocked_by_default_is_per_instance(record):
    first = record(id="c1", title="t", status="todo")
    second = record(id="c2", title="t", status="todo")
    first.blocked_by.append("c9")
    assert second.blocked_by == []


def test_card_parses_blocked_by_and_created_at_from_a_show_payload():
    card = Card.model_validate(
        {
            "id": "c1",
            "title": "t",
            "status": "blocked",
            "parent_id": "p1",
            "description": None,
            "blocked_by": ["b1", "b2"],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T11:00:00+00:00",
        }
    )
    assert card.blocked_by == ["b1", "b2"]
    assert card.created_at == "2026-09-23T10:00:00+00:00"
    assert isinstance(card.created_at, str)


def test_card_node_parses_blocked_by_and_created_at_at_every_depth():
    node = CardNode.model_validate(
        {
            "id": "m1",
            "title": "Milestone 1",
            "status": "todo",
            "blocked_by": [],
            "created_at": "2026-09-23T10:00:00+00:00",
            "children": [
                {
                    "id": "s1",
                    "title": "story",
                    "status": "blocked",
                    "blocked_by": ["s0"],
                    "created_at": "2026-09-23T10:01:00+00:00",
                    "children": [
                        {
                            "id": "t1",
                            "title": "subtask",
                            "status": "blocked",
                            "blocked_by": ["t0", "x9"],
                            "created_at": "2026-09-23T10:02:00+00:00",
                            "children": [],
                        }
                    ],
                }
            ],
        }
    )
    assert node.blocked_by == []
    assert node.created_at == "2026-09-23T10:00:00+00:00"
    story = node.children[0]
    assert story.blocked_by == ["s0"]
    assert story.created_at == "2026-09-23T10:01:00+00:00"
    subtask = story.children[0]
    assert subtask.blocked_by == ["t0", "x9"]
    assert subtask.created_at == "2026-09-23T10:02:00+00:00"


@pytest.mark.parametrize("record", [
    pytest.param(Card, id="a card drops unknown keys and keeps the new fields"),
    pytest.param(CardNode, id="a card node drops unknown keys and keeps the new fields"),
])
def test_board_card_models_still_ignore_unknown_keys_alongside_the_new_fields(record):
    instance = record.model_validate(
        {
            "id": "c1",
            "title": "t",
            "status": "todo",
            "blocked_by": ["b1"],
            "created_at": "2026-09-23T10:00:00+00:00",
            "updated_at": "2026-09-23T11:00:00+00:00",
            "assignee": "paulo",
        }
    )
    assert instance.blocked_by == ["b1"]
    assert instance.created_at == "2026-09-23T10:00:00+00:00"
    assert not hasattr(instance, "assignee")
    assert "updated_at" not in instance.model_dump()
    assert "assignee" not in instance.model_dump()


PUBLISHED_NAMES = {
    "Attempt",
    "Card",
    "CardNode",
    "CheckConfig",
    "Dispatch",
    "HarnessAssignment",
    "IsolationRequest",
    "Launcher",
    "PhaseRun",
    "RecordedSettings",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
}


@pytest.mark.parametrize("handed_out, defined", [
    pytest.param(published.Attempt, models.Attempt, id="Attempt is the run record itself, not a copy"),
    pytest.param(published.CheckConfig, models.CheckConfig, id="CheckConfig is the run record itself, not a copy"),
    pytest.param(published.Dispatch, models.Dispatch, id="Dispatch is the run record itself, not a copy"),
    pytest.param(published.HarnessAssignment, models.HarnessAssignment, id="HarnessAssignment is the run record itself, not a copy"),
    pytest.param(published.Launcher, models.Launcher, id="Launcher is the run record itself, not a copy"),
    pytest.param(published.PhaseRun, models.PhaseRun, id="PhaseRun is the run record itself, not a copy"),
    pytest.param(published.Run, models.Run, id="Run is the run record itself, not a copy"),
    pytest.param(published.RunConfig, models.RunConfig, id="RunConfig is the run record itself, not a copy"),
    pytest.param(published.Status, models.Status, id="Status is the run record itself, not a copy"),
    pytest.param(published.StoryRun, models.StoryRun, id="StoryRun is the run record itself, not a copy"),
    pytest.param(published.SubtaskRun, models.SubtaskRun, id="SubtaskRun is the run record itself, not a copy"),
])
def test_published_hands_out_the_run_records_themselves(handed_out, defined):
    assert set(published.__all__) == PUBLISHED_NAMES
    assert handed_out is defined


@pytest.mark.parametrize("handed_out, defined", [
    pytest.param(published.RecordedSettings, settings.RecordedSettings, id="RecordedSettings is the settings record itself"),
    pytest.param(published.IsolationRequest, settings.IsolationRequest, id="IsolationRequest is the settings literal itself"),
])
def test_published_hands_out_the_recorded_settings_and_the_isolation_request(handed_out, defined):
    assert handed_out is defined
