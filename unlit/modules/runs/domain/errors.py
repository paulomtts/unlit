from collections.abc import Sequence


class StoryNotFoundError(ValueError):
    """No story card, or more than one, matches what the caller typed, or the card it names is not a story."""


class StoryBlockedError(ValueError):
    """A story run refused because a direct blocker of the story is still open.

    `blockers` are `(id, title)` pairs; only their ids are kept, as `blockers`, in the order given.
    """

    def __init__(self, story_id: str, story_title: str, blockers: Sequence[tuple[str, str]]) -> None:
        self.story_id = story_id
        self.blockers = tuple(blocker_id for blocker_id, _title in blockers)
        named = ", ".join(f'"{title}" ({blocker_id})' for blocker_id, title in blockers)
        super().__init__(
            f'story "{story_title}" ({story_id}) is blocked by {named}'
            " — run them first, or run the milestone"
        )


class MilestoneNotFoundError(ValueError):
    """No root card, or more than one, matches the milestone the caller typed."""


class CensusOrderError(ValueError):
    """Some siblings could not be ordered: their `blocked_by` edges form a cycle."""


class DependencyCycleError(ValueError):
    """The `blocked_by` edges among stories, or among milestone roots, form a cycle, so no order exists."""
