from unlit.modules.runs.domain.board import BoardComment


def test_a_board_comment_ignores_an_unknown_key():
    comment = BoardComment.model_validate({"id": "c1", "body": "hello\n", "author": "unlit", "created_at": "2026"})
    assert comment.model_dump() == {"id": "c1", "body": "hello\n", "author": "unlit"}
