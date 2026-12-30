from collections.abc import Mapping, Sequence
from dataclasses import replace

from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneOutcome


def carried_outcomes(
    earlier: Sequence[LaneOutcome], latest: Sequence[LaneOutcome], stories: Sequence[StoryPlan]
) -> list[LaneOutcome]:
    """The outcomes of every round so far, each completed card once, as one list.

    `earlier` is what this function answered for the round before (empty for the first round), `latest` what the last
    round answered, `stories` the stories of the plan in force. An outcome's story is matched by its `story` id; an
    outcome whose `story` is `None` matches nothing. When `earlier` holds a story more than once, its first outcome for
    that story is the one merged.

    The answer is, in this order:

    1. Each outcome of `latest`, in `latest`'s order. With no outcome of `earlier` for its story, the outcome itself.
       With one, a copy of the latest outcome whose `completed` is the earlier `completed` followed by the latest one,
       each card id once at its first place; whose `warnings` are the earlier followed by the latest, none removed;
       whose `base` is the latest `base`, or the earlier one when the latest is `None`; every other field the latest's.
    2. Then each outcome of `earlier` whose story `latest` does not hold, in `earlier`'s order, by the first rule that
       applies: `story` `None`: kept; `done`: kept; `pending` and nothing completed: dropped; its story not in
       `stories` and nothing completed: dropped; `stopped`, or `pending` with cards completed, with its story in
       `stories` and nothing left to do (`remaining_subtasks` empty), or with its story not in `stories`: a copy with
       `kind` `done`, `subtask` and `before_phase` `None`, every other field kept; anything else (an
       `escalated` outcome, one of a story that has work left): kept.

    Kept outcomes are the very objects given. The inputs are not changed, and nothing is raised.
    """
    before: dict[str, LaneOutcome] = {}
    for outcome in earlier:
        if outcome.story is not None:
            before.setdefault(outcome.story, outcome)
    held = {outcome.story for outcome in latest if outcome.story is not None}
    planned = {story.id: story for story in stories}
    answer = [_merged(before.get(outcome.story) if outcome.story is not None else None, outcome) for outcome in latest]
    for outcome in earlier:
        if outcome.story is None or outcome.story not in held:
            carried = _carried(outcome, planned)
            if carried is not None:
                answer.append(carried)
    return answer


def _merged(prior: LaneOutcome | None, outcome: LaneOutcome) -> LaneOutcome:
    if prior is None:
        return outcome
    return replace(
        outcome,
        completed=tuple(dict.fromkeys(prior.completed + outcome.completed)),
        warnings=prior.warnings + outcome.warnings,
        base=prior.base if outcome.base is None else outcome.base,
    )


def _carried(outcome: LaneOutcome, planned: Mapping[str, StoryPlan]) -> LaneOutcome | None:
    if outcome.story is None or outcome.kind == "done":
        return outcome
    if outcome.kind == "pending" and not outcome.completed:
        return None
    story = planned.get(outcome.story)
    if story is None and not outcome.completed:
        return None
    if outcome.kind in ("stopped", "pending") and (story is None or not remaining_subtasks(story)):
        return replace(outcome, kind="done", subtask=None, before_phase=None)
    return outcome
