from dataclasses import dataclass


@dataclass(frozen=True)
class PendingComment:
    """One queued board comment as the outbox holds it: the run that queued it, its card, its key, its body exactly as
    queued, and how many posts of it have failed."""

    run_id: str
    card_id: str
    key: str
    body: str
    failed_attempts: int


@dataclass(frozen=True)
class FailureCount:
    """The failed posts of one queued comment, `attempts`, and the store's `limit` of them."""

    attempts: int
    limit: int

    @property
    def abandoned(self) -> bool:
        """True once `attempts` reached `limit`: the comment is never posted again."""
        return self.attempts >= self.limit
