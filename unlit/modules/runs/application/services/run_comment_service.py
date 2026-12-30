from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.comment import Comment


class RunCommentService:
    """Posts the comments of the run `run_id`, which holds the lease `token`: each is queued in the outbox at the
    clock's now and posted on its card at once. Construction does nothing."""

    def __init__(self, outbox: CommentOutboxService, clock: Clock, run_id: str, token: str) -> None:
        self._outbox = outbox
        self._clock = clock
        self._run_id = run_id
        self._token = token

    @property
    def run_id(self) -> str:
        """The run every comment is queued under."""
        return self._run_id

    @property
    def token(self) -> str:
        """The lease token the run holds."""
        return self._token

    def post(self, comment: Comment, repo_dir: Path) -> list[str]:
        """Queue `comment` for the run at the clock's now, then post every pending comment of its card in the
        repository at `repo_dir`, an earlier run's included, and answer the flush's warnings, in order.

        A board refusal is a warning, the comment staying queued; any other exception propagates unchanged, the comment
        staying queued.
        """
        self._outbox.enqueue(comment, run_id=self._run_id, now=self._clock.now())
        return self._outbox.flush(repo_dir, card_ids=[comment.card_id])

    def post_together(self, comments: Sequence[Comment], repo_dir: Path) -> list[str]:
        """Queue every one of `comments`, in order, before the first is posted, so a run killed while they are posted
        leaves none of them unknown: its resume posts the rest of the cards its plan holds. Then
        post and answer as `post` does, once for all their cards. With no comment, nothing is read or written and the answer is `[]`."""
        if not comments:
            return []
        now = self._clock.now()
        for comment in comments:
            self._outbox.enqueue(comment, run_id=self._run_id, now=now)
        return self._outbox.flush(repo_dir, card_ids=list(dict.fromkeys(comment.card_id for comment in comments)))
