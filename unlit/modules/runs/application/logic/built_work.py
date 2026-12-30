from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.recorded_work import LAST_PHASE, has_begun, has_finished
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import Run, SubtaskRun


@dataclass(frozen=True)
class _Places:
    story_of: dict[str, str]
    cards: dict[str, SubtaskPlan]
    before: dict[str, str | None]
    opens: dict[str, tuple[str, ...]]
    branches: dict[str, SubtaskRun]
    begun: tuple[SubtaskRun, ...]
    rows_of: dict[str, str]
    waits: dict[str, set[str]]


def built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]:
    """One text for each way the plan `census` would put a card that `run` built or began where work would be lost.

    `elsewhere` holds the ids of the board's cards in play outside the milestone. A built card is a `done` subtask row of
    any story row but `integrate`. An open card is a census subtask neither `done`/`merged` nor `canceled`/`archived`, in
    any case. A card holds another when the bases of the run's begun rows lead down from it to a branch that ends with
    the other's short id, or to the merged base of a story that waits for the other's story and that was merged after the
    other was finished. The first rule that holds decides:

    1. In `elsewhere`: `card <id>, which this run built under story <story id>, is now under another milestone; move it
       back, or cancel it to leave its work out`; when a begun card of `census` holds it, the end is `or cancel it: its work
       stays all the same, because card <that id> stands on it`.
    2. Under no story of `census`: not judged, no text.
    3. Under another census story: `card <id>, which this run built under story <story id>, is now under story <other id>`,
       with the same end.
    4. After open cards of its census story: per open card not yet named, in census order, `card <open id> is open and
       stands before card <id>, which this run already built; set it done again, or move it after the built cards`; an
       open card is named with the first built card after it in census order, so a later one may answer nothing.
    5. Not first, and it does not hold the card before it: `card <id> was built on <base_branch> and the board now puts it
       after card <id before>; put the cards before it back as they were`. When the run worked on both under one
       story and neither holds the other: `card <id> and card <id before>, which the board now puts before it, were built
       side by side: neither holds the other's work; cancel card <one>, which leaves its work out, and add it again after
       card <the other>`, `<one>` being the card before unless another card stands on it.

    A begun card is one whose row is not `done` and `has_begun`, under any story row but `integrate`. It is judged when it
    is an open card of `census`, not in `elsewhere`, not the first of its story, and before no built card:

    6. It does not hold the card before it: `card <id>, which this run already started on branch <its branch>, was cut from
       <base_branch> and the board now puts it after card <id before>, on <the branch before>; `, then `move card <id
       before> after card <id>, or ` when that card is open and the run did not work on it, or `put the cards before it back
       as they were, or ` when that card is finished and was not built side by side with it, then `cancel card <id> and add it
       again`.
    7. Else the card before it is open: `card <id before> is open and stands before card <id>, which this run already
       started on branch <its branch>; set it done again to keep its work, or, to build it again, cancel card <id> and add
       it again`.

    Ids are full card ids, `<story id>` the row's story. Texts follow `run.stories`, a story's begun cards first, then
    the subtask rows; `[]` when there is none. A census id that is not a card id raises `short_id`'s `ValueError`. No
    argument is changed.
    """
    stories = {story.id: story for story in census.stories}
    places = _places(census, run)
    ahead = _ahead(run, places)
    problems: list[str] = []
    for story_row in run.stories:
        if story_row.card_id == INTEGRATE_STORY_ID:
            continue
        for row in story_row.subtasks:
            if row.card_id not in ahead and row.card_id not in elsewhere:
                problems.extend(_begun(row, run.branch_prefix, places))
        story_id = story_row.card_id
        built = [row for row in story_row.subtasks if row.status == "done"]
        in_place = {row.card_id for row in built if row.card_id not in elsewhere and places.story_of.get(row.card_id) == story_id}
        claims = _claims(stories[story_id], in_place, places) if in_place else {}
        for row in built:
            problems.extend(_judged(row, story_id, elsewhere, places, claims))
    return problems


def built_again_problems(census: Census, run: Run) -> list[str]:
    """One text for each built card of `run` that `census` would build again under a card of another story, so that both
    builds would be joined.

    Such a card is open in `census`, its row is `done`, and no card the run built or began stands after it in its story
    (`built_work_problems` names those). It is judged against the first begun card of `census` that holds it and whose
    story waits for its story, over any number of `blocked_by` steps. A card cut from the merged base of a story holds
    each card of the stories that one waits for that was built before the first card on that base started:

    `card <id> is open and card <that id> of story <its story id>, which this run already built, stands on it; set card
    <id> done again to keep its work, and put what is to change in a new card after card <that id>`; when that card is not
    built, `which this run already started on branch <its branch>`, and the end is `; set card <id> done again to keep its
    work, or, to build it again, cancel card <that id> and add it again`.

    Texts follow `census`; `[]` when there is none. No argument is changed.
    """
    places = _places(census, run)
    built = {row.card_id for row in places.begun if row.status == "done"}
    followed = {open_id for row in places.begun for open_id in places.opens.get(row.card_id, ())}
    texts: list[str] = []
    for story in census.stories:
        for card in story.subtasks:
            if not _is_open(card) or card.id not in built or card.id in followed:
                continue
            above = next((
                row for row in places.begun
                if row.card_id in places.cards and story.id in places.waits[places.story_of[row.card_id]]
                and _holds(row, card.id, places)
            ), None)
            if above is not None:
                texts.append(_stood_on(card.id, above, places.story_of[above.card_id]))
    return texts


def rebuilt_under_others(census: Census, run: Run) -> dict[str, str]:
    """What to say of each card of `census` that is built a second time while begun cards of `run` in other stories of
    `census` stand on its earlier build, by card id, in census order.

    Such a card is one `run` once finished that is open again, or whose last phase started after a card cut from its
    branch did. Every card that stands on it counts, over any number of cards and, for an open card, over the merged base
    of a story that waits for its story, when it was finished before the first card on that base started. The text names
    the card, those cards, that the joined result holds both builds, and how to have only the new one. No argument is
    changed.
    """
    places = _places(census, run)
    begun = {row.card_id: row for row in places.begun}
    texts: dict[str, str] = {}
    for story in census.stories:
        for card in story.subtasks:
            row = begun.get(card.id)
            if row is None or not has_finished(row):
                continue
            above = [
                each.card_id for each in places.begun
                if each.card_id in places.cards and places.story_of[each.card_id] != story.id
                and _on_earlier_build(each, row, places, opened=_is_open(card))
            ]
            if above:
                texts[card.id] = _rebuilt(card.id, story.id, above, run.id, places)
    return texts


def _on_earlier_build(above: SubtaskRun, card: SubtaskRun, places: _Places, *, opened: bool) -> bool:
    if opened:
        return _holds(above, card.card_id, places)
    step: SubtaskRun | None = above
    seen: set[str] = set()
    while step is not None and step.card_id not in seen:
        if step.base_branch.endswith(short_id(card.card_id)):
            began, ended = min(_starts(step), default=None), max(_starts(card), default=None)
            return began is not None and ended is not None and began < ended
        seen.add(step.card_id)
        step = places.branches.get(step.base_branch[-8:])
    return False


def _rebuilt(card: str, story_id: str, above: list[str], run_id: str, places: _Places) -> str:
    stories = dict.fromkeys(places.story_of[each] for each in above)
    return (
        f"card {card} is built again while {', '.join(f'card {each}' for each in above)} "
        f"{'stands' if len(above) == 1 else 'stand'} on its earlier build, so the joined result holds both builds; "
        "to have that work stand on the new build alone, pause the run, cancel "
        f"{', '.join(f'story {each}' for each in stories)}, add their cards again as new stories blocked by story {story_id}, "
        f"then `unlit resume {run_id}`"
    )


def _places(census: Census, run: Run) -> _Places:
    own = [story for story in run.stories if story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)]
    begun = tuple(row for story in own for row in story.subtasks if has_begun(row))
    rows_of = {row.card_id: story.card_id for story in own for row in story.subtasks if has_begun(row)}
    story_of: dict[str, str] = {}
    cards: dict[str, SubtaskPlan] = {}
    before: dict[str, str | None] = {}
    opens: dict[str, tuple[str, ...]] = {}
    for story in census.stories:
        previous: str | None = None
        opened: list[str] = []
        for subtask in story.subtasks:
            story_of[subtask.id] = story.id
            cards[subtask.id] = subtask
            before[subtask.id] = previous
            opens[subtask.id] = tuple(opened)
            if _is_open(subtask):
                opened.append(subtask.id)
            previous = subtask.id
    waits = {story.id: _waits_for(story.id, census) for story in census.stories}
    return _Places(story_of, cards, before, opens, {row.branch[-8:]: row for row in begun}, begun, rows_of, waits)


def _is_open(card: SubtaskPlan) -> bool:
    return not is_finished(card.status) and not is_out_of_play(card.status)


def _ahead(run: Run, places: _Places) -> set[str]:
    built = [row.card_id for story in run.stories for row in story.subtasks if row.status == "done"]
    return {open_id for card in built for open_id in places.opens.get(card, ())}


def _claims(story: StoryPlan, in_place: set[str], places: _Places) -> dict[str, list[str]]:
    named: set[str] = set()
    claims: dict[str, list[str]] = {}
    for subtask in story.subtasks:
        if subtask.id in in_place:
            claims[subtask.id] = [open_id for open_id in places.opens[subtask.id] if open_id not in named]
            named.update(claims[subtask.id])
    return claims


def _holds(row: SubtaskRun, before: str, places: _Places) -> bool:
    step: SubtaskRun | None = row
    seen: set[str] = set()
    while step is not None and step.base_branch not in seen:
        if step.base_branch.endswith(short_id(before)) or _on_a_base_over(step, before, places):
            return True
        seen.add(step.base_branch)
        step = places.branches.get(step.base_branch[-8:])
    return False


def _judged(row: SubtaskRun, story_id: str, elsewhere: Collection[str], places: _Places, claims: dict[str, list[str]]) -> list[str]:
    card = row.card_id
    if card in elsewhere:
        return [f"card {card}, which this run built under story {story_id}, is now under another milestone; {_back(row, places)}"]
    other = places.story_of.get(card)
    if other is None:
        return []
    if other != story_id:
        return [f"card {card}, which this run built under story {story_id}, is now under story {other}; {_back(row, places)}"]
    if places.opens[card]:
        return [
            f"card {open_id} is open and stands before card {card}, which this run already built; "
            "set it done again, or move it after the built cards"
            for open_id in claims[card]
        ]
    previous = places.before[card]
    if previous is None or _holds(row, previous, places):
        return []
    beside = _beside(row, previous, places)
    if beside is not None:
        out, stays = (row, previous) if _above(beside, places) is not None else (beside, card)
        return [
            f"card {card} and card {previous}, which the board now puts before it, were built side by side: neither holds the "
            f"other's work; cancel card {out.card_id}, which leaves its work out, and add it again after card {stays}"
        ]
    return [
        f"card {card} was built on {row.base_branch} and the board now puts it after card {previous}; "
        "put the cards before it back as they were"
    ]


def _above(row: SubtaskRun, places: _Places) -> str | None:
    return next((
        other.card_id for other in places.begun
        if other.card_id != row.card_id and other.card_id in places.cards and _holds(other, row.card_id, places)
    ), None)


def _beside(row: SubtaskRun, before: str, places: _Places) -> SubtaskRun | None:
    if places.rows_of.get(before) != places.rows_of.get(row.card_id):
        return None
    other = next((each for each in places.begun if each.card_id == before), None)
    return None if other is None or _holds(other, row.card_id, places) else other


def _back(row: SubtaskRun, places: _Places) -> str:
    above = _above(row, places)
    if above is None:
        return "move it back, or cancel it to leave its work out"
    return f"move it back, or cancel it: its work stays all the same, because card {above} stands on it"


def _way_back(row: SubtaskRun, before: SubtaskPlan, places: _Places) -> str:
    beside = _beside(row, before.id, places)
    if _is_open(before):
        return "" if beside is not None else f"move card {before.id} after card {row.card_id}, or "
    return "" if beside is not None else "put the cards before it back as they were, or "


def _begun(row: SubtaskRun, prefix: str, places: _Places) -> list[str]:
    card = places.cards.get(row.card_id)
    previous = None if card is None else places.before[card.id]
    if row.status == "done" or not has_begun(row) or card is None or previous is None or not _is_open(card):
        return []
    before = places.cards[previous]
    again = f"cancel card {card.id} and add it again"
    if not _holds(row, previous, places):
        return [
            f"card {card.id}, which this run already started on branch {row.branch}, was cut from {row.base_branch} and "
            f"the board now puts it after card {previous}, on {subtask_branch(prefix, before)}; {_way_back(row, before, places)}{again}"
        ]
    if _is_open(before):
        return [
            f"card {previous} is open and stands before card {card.id}, which this run already started on branch "
            f"{row.branch}; set it done again to keep its work, or, to build it again, {again}"
        ]
    return []


def _stood_on(card: str, above: SubtaskRun, story_id: str) -> str:
    if above.status == "done":
        did = "built"
        out = f", and put what is to change in a new card after card {above.card_id}"
    else:
        did = f"started on branch {above.branch}"
        out = f", or, to build it again, cancel card {above.card_id} and add it again"
    return (
        f"card {card} is open and card {above.card_id} of story {story_id}, which this run already {did}, stands on it; "
        f"set card {card} done again to keep its work{out}"
    )


def _waits_for(story_id: str, census: Census) -> set[str]:
    blockers = {story.id: story.blocked_by for story in census.stories}
    found: set[str] = set()
    waiting = [story_id]
    while waiting:
        new = [each for each in blockers.get(waiting.pop(), ()) if each not in found]
        found.update(new)
        waiting.extend(new)
    return found


def _on_a_base_over(row: SubtaskRun, card: str, places: _Places) -> bool:
    """Whether `row`, cut from the merged base of a story, holds `card` through it: the card's story is one that story waits
    for, and the card was finished before `row` started, or nothing tells when."""
    over = next((waits for story, waits in places.waits.items() if row.base_branch.endswith(f"/base-{short_id(story)}")), set())
    if places.story_of.get(card, places.rows_of.get(card)) not in over and places.rows_of.get(card) not in over:
        return False
    built = next((each for each in places.begun if each.card_id == card), None)
    phases = [] if built is None else built.phases
    finished = [phase.started_at for phase in phases if phase.name == LAST_PHASE and phase.started_at is not None]
    ended = max(finished or ([] if built is None else _starts(built)), default=None)
    began = min(_starts(row), default=None)
    return ended is None or began is None or ended <= began


def _starts(row: SubtaskRun) -> list[datetime]:
    return [phase.started_at for phase in row.phases if phase.started_at is not None]
