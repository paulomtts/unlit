from collections.abc import Collection
from dataclasses import dataclass

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import Census, StoryPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, SubtaskRun


@dataclass(frozen=True)
class _Places:
    story_of: dict[str, str]
    before: dict[str, str | None]
    opens: dict[str, tuple[str, ...]]


def built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]:
    """One text for each way the plan `census` would put a card that `run` built where its work would be lost.

    `elsewhere` holds the ids of the board's cards outside the milestone. A built card is a `done` subtask row of a story
    row other than `integrate` whose story is in `census`; other story rows are not judged. An open card is a census
    subtask neither `done`/`merged` nor `canceled`/`archived`, in any case. The first rule that holds decides:

    1. In `elsewhere`: `card <id>, which this run built under story <story id>, is now under another milestone; move it
       back`.
    2. Under no story of `census`: not judged, no text.
    3. Under another census story: `card <id>, which this run built under story <story id>, is now under story <other id>`.
    4. After open cards of its census story: per open card not yet named, in census order, `card <open id> is open and
       stands before card <id>, which this run already built; set it done again, or move it after the built cards`; an
       open card is named with the first built card after it in census order, so a later one may answer nothing.
    5. Not first, and its row's `base_branch` does not end with the short id of the card before it: `card <id> was built
       on <base_branch> and the board now puts it after card <id before>`.

    Ids are full card ids, `<story id>` the row's story. Texts follow `run.stories`, then the subtask rows; `[]` when
    there is none. A census id that is not a card id raises `short_id`'s `ValueError`. No argument is changed.
    """
    stories = {story.id: story for story in census.stories}
    places = _places(census)
    problems: list[str] = []
    for story_row in run.stories:
        story = stories.get(story_row.card_id)
        if story_row.card_id == INTEGRATE_STORY_ID or story is None:
            continue
        built = [row for row in story_row.subtasks if row.status == "done"]
        in_place = {row.card_id for row in built if row.card_id not in elsewhere and places.story_of.get(row.card_id) == story.id}
        claims = _claims(story, in_place, places)
        for row in built:
            problems.extend(_judged(row, story.id, elsewhere, places, claims))
    return problems


def _places(census: Census) -> _Places:
    story_of: dict[str, str] = {}
    before: dict[str, str | None] = {}
    opens: dict[str, tuple[str, ...]] = {}
    for story in census.stories:
        previous: str | None = None
        opened: list[str] = []
        for subtask in story.subtasks:
            story_of[subtask.id] = story.id
            before[subtask.id] = previous
            opens[subtask.id] = tuple(opened)
            if not is_finished(subtask.status) and not is_out_of_play(subtask.status):
                opened.append(subtask.id)
            previous = subtask.id
    return _Places(story_of, before, opens)


def _claims(story: StoryPlan, in_place: set[str], places: _Places) -> dict[str, list[str]]:
    named: set[str] = set()
    claims: dict[str, list[str]] = {}
    for subtask in story.subtasks:
        if subtask.id in in_place:
            claims[subtask.id] = [open_id for open_id in places.opens[subtask.id] if open_id not in named]
            named.update(claims[subtask.id])
    return claims


def _judged(row: SubtaskRun, story_id: str, elsewhere: Collection[str], places: _Places, claims: dict[str, list[str]]) -> list[str]:
    card = row.card_id
    if card in elsewhere:
        return [f"card {card}, which this run built under story {story_id}, is now under another milestone; move it back"]
    other = places.story_of.get(card)
    if other is None:
        return []
    if other != story_id:
        return [f"card {card}, which this run built under story {story_id}, is now under story {other}"]
    if places.opens[card]:
        return [
            f"card {open_id} is open and stands before card {card}, which this run already built; "
            "set it done again, or move it after the built cards"
            for open_id in claims[card]
        ]
    previous = places.before[card]
    if previous is None or row.base_branch.endswith(short_id(previous)):
        return []
    return [f"card {card} was built on {row.base_branch} and the board now puts it after card {previous}"]
