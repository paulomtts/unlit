import hashlib
from collections.abc import Sequence

from unlit.modules.runs.application.logic.comments import key
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.published import Card


def changed_fields(before: Card, after: Card) -> tuple[str, ...]:
    """Those of `("title", "description")`, in that order, whose values differ between `before` and `after`.

    A `None` description reads as `""`. No other field is compared.
    """
    fields: list[str] = []
    if before.title != after.title:
        fields.append("title")
    if (before.description or "") != (after.description or ""):
        fields.append("description")
    return tuple(fields)


def _text_digest(title: str, description: str | None) -> str:
    """The first 12 lower-case hex digits of the SHA-256 of `title`, a NUL and `description` (`None` as `""`)."""
    text = title + "\0" + (description or "")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _comment(card_id: str, comment_key: str, lines: Sequence[str]) -> Comment:
    """A comment on `card_id` whose body is `lines` then `unlit-key: <comment_key>`, joined with line breaks."""
    return Comment(card_id=card_id, key=comment_key, body="\n".join([*lines, f"unlit-key: {comment_key}"]))


def compose_edited_while_running(
    *,
    run_id: str,
    card_id: str,
    fields: Sequence[str],
    title: str,
    description: str | None,
) -> Comment:
    """A review comment for a card whose `fields` changed while it was built; `title` and `description` are its text now.

    The body names `fields` in the order given and quotes neither text. The key's event is `edited:<digest>`, the
    digest being the first 12 hex digits of the SHA-256 of the title, a NUL and the description (`None` as `""`): the
    same text gives the same key, another text another key.
    """
    comment_key = key(run_id, card_id, f"edited:{_text_digest(title, description)}")
    return _comment(
        card_id,
        comment_key,
        [
            "unlit: review needed, this card was edited while it was built",
            f"changed: {', '.join(fields)}",
            "the run built the text this card had when it started; check its work against the text it has now",
        ],
    )


def compose_canceled_while_running(*, run_id: str, card_id: str, status: str, branch: str) -> Comment:
    """A card that went `status` (`canceled` or `archived`, printed as given) while it was built: its work is kept on
    `branch` and stays in its story's stack, and reverting its commits in a later card is the way to drop it.

    The key's event is `canceled-while-running`.
    """
    return _comment(
        card_id,
        key(run_id, card_id, "canceled-while-running"),
        [
            f"unlit: this card is {status}, but it was already being built, so it was finished",
            f"its work is kept on branch {branch} and stays in its story's stack",
            "leave its blocked_by edges as they are: the cards after it still stand on it",
            "to drop the work, revert its commits in a later card",
        ],
    )


def compose_story_canceled_while_running(*, run_id: str, card_id: str, story_id: str, branch: str) -> Comment:
    """A card finished on `branch` whose story `story_id` went out of play while it was built: no other card of the
    story starts, the story's tip is not merged, and work another story stands on stays there.

    The key's event is `story-canceled-while-running`.
    """
    return _comment(
        card_id,
        key(run_id, card_id, "story-canceled-while-running"),
        [
            f"unlit: the story {story_id} of this card is out of play, but this card was finished on branch {branch}",
            "no other card of the story starts, and the run does not merge the story's tip",
            "work another story already stands on stays in that story",
        ],
    )
