import dataclasses

import pytest

from unlit.modules.runs.domain.comment import Comment


def test_comment_is_frozen():
    comment = Comment(card_id="card-476f1040", key="k", body="b")
    with pytest.raises(dataclasses.FrozenInstanceError):
        comment.body = "x"
    assert comment == Comment(card_id="card-476f1040", key="k", body="b")
