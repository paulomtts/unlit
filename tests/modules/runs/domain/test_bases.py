import dataclasses

import pytest

from unlit.modules.runs.domain.bases import BASES_STORY_ID, BASES_STORY_TITLE, BaseResult


def test_a_base_result_keeps_its_fields_in_order_and_is_frozen():
    result = BaseResult("m7/base-s9", ("m7/b",), ("m7/c",), ("m7/b",))
    assert ([field.name for field in dataclasses.fields(BaseResult)], dataclasses.astuple(result)) == (
        ["branch", "merged", "already_merged", "resolved"],
        ("m7/base-s9", ("m7/b",), ("m7/c",), ("m7/b",)),
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.branch = "other"


def test_the_bases_story_is_named_bases_and_titled_merged_bases():
    assert (BASES_STORY_ID, BASES_STORY_TITLE) == ("bases", "Merged bases")
