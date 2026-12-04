from unlit.modules.runs.domain.outbox import FailureCount


def outbox_warning(key: str, card_id: str, count: FailureCount, error: BaseException) -> str:
    """The one warning for a queued comment whose post failed: abandoned once `count` reached its limit, else a retry
    with the attempt and the limit; the error's text ends it."""
    where = f"board comment {key} on card {card_id}"
    if count.abandoned:
        return f"{where} abandoned after {count.attempts} failed attempts: {error}"
    return f"{where} not posted (attempt {count.attempts} of {count.limit}), will retry: {error}"
