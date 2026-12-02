import dataclasses

import pytest

from unlit.modules.runstore.domain.comment_row import COMMENT_ATTEMPTS, CommentRow

_ROW = CommentRow(
    run_id="run-a", card_id="card-a", key="k1", body="b", state="pending", comment_id=None, failed_attempts=0
)


def test_a_comment_row_is_frozen_and_equal_by_fields():
    with pytest.raises(dataclasses.FrozenInstanceError):
        _ROW.run_id = "run-b"
    same = CommentRow(
        run_id="run-a", card_id="card-a", key="k1", body="b", state="pending", comment_id=None, failed_attempts=0
    )
    posted = dataclasses.replace(_ROW, state="posted", comment_id="c-1")
    assert (same == _ROW, posted == _ROW) == (True, False)


def test_a_comment_is_abandoned_after_three_failed_posts():
    assert COMMENT_ATTEMPTS == 3
