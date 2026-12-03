import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from unlit.modules.workflow.domain.context_codec import ContextCodec
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RepoDocument, RepoDocuments
from unlit.modules.workflow.domain.results import ExploreResult, Verification


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True)

    where: Path
    at: datetime
    span: tuple[int, int]


class Holder:
    class Nested(BaseModel):
        name: str


def through_json(value):
    return ContextCodec.decode(json.loads(json.dumps(ContextCodec.encode(value))))


def explore_result() -> ExploreResult:
    return ExploreResult(
        refused=False,
        reason=None,
        summary="s" * 80,
        verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[]),
    )


def test_round_trip_through_json():
    value = {
        "worktree": Path("/r/.claude/worktrees/m6/x"),
        "at": datetime(2026, 9, 25, tzinfo=UTC),
        "explore": explore_result(),
    }

    assert through_json(value) == value


def test_encode_tags_each_non_json_type():
    at = datetime(2026, 9, 25, 7, 30, tzinfo=UTC)

    encoded = ContextCodec.encode({"result": explore_result(), "path": Path("/w"), "at": at, "pair": (1, 2), 1: "one"})

    assert encoded["result"]["$model"] == "unlit.modules.workflow.domain.results:ExploreResult"
    assert encoded["result"]["data"]["verification"] == {"full_suite": ["uv run pytest"], "typecheck": "", "lint": []}
    assert encoded["path"] == {"$path": "/w"}
    assert encoded["at"] == {"$dt": at.isoformat()}
    assert encoded["pair"] == [1, 2]
    assert encoded["1"] == "one"


@pytest.mark.parametrize("value", [
    pytest.param("text", id="a string is itself"),
    pytest.param(7, id="an integer is itself"),
    pytest.param(1.5, id="a float is itself"),
    pytest.param(True, id="a boolean is itself"),
    pytest.param(None, id="None is itself"),
    pytest.param({"a": [1, {"b": None}], "c": {"d": "e"}}, id="nested dicts and lists with no tag are themselves"),
])
def test_decode_leaves_plain_json_alone(value):
    assert ContextCodec.decode(value) == value


def test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips():
    record = StrictRecord(where=Path("/w/x"), at=datetime(2026, 9, 25, tzinfo=UTC), span=(1, 2))

    assert through_json({"record": record}) == {"record": record}


def test_a_model_nested_in_a_class_round_trips_by_its_dotted_qualname():
    nested = Holder.Nested(name="n")

    assert ContextCodec.encode(nested)["$model"].endswith(":Holder.Nested")
    assert through_json(nested) == nested


@pytest.mark.parametrize("tag", [
    pytest.param("no-colon", id="a tag without a colon"),
    pytest.param("a:b:c", id="a tag with two colons"),
    pytest.param(":ExploreResult", id="a tag with an empty module"),
    pytest.param("unlit.modules.workflow.domain.results:", id="a tag with an empty qualname"),
    pytest.param(7, id="a tag that is not a string"),
    pytest.param("unlit.no_such_module:X", id="a module that is not loaded"),
    pytest.param("unlit.modules.workflow.domain.results:NoSuchModel", id="a name the module does not hold"),
    pytest.param("pathlib:Path", id="a class that is not a model"),
    pytest.param("json:dumps", id="a function that is not a model"),
])
def test_decode_refuses_a_tag_that_names_no_model(tag):
    with pytest.raises(EngineError) as raised:
        ContextCodec.decode({"$model": tag, "data": {}})

    assert repr(tag) in raised.value.reason


def test_decode_lets_invalid_model_data_fail_validation():
    data = ContextCodec.encode(explore_result())["data"]
    del data["summary"]

    with pytest.raises(ValidationError):
        ContextCodec.decode({"$model": "unlit.modules.workflow.domain.results:ExploreResult", "data": data})


def test_repo_documents_round_trip_through_json():
    value = {
        "repo_documents": RepoDocuments(
            Path("/r"),
            (RepoDocument(Path("/r/CLAUDE.md"), "text\n"), RepoDocument(Path("/r/AGENTS.md"), None, "OSError: nope")),
        ),
        "none": RepoDocuments(Path("/r")),
    }

    assert through_json(value) == value
