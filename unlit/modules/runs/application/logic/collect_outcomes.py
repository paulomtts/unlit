from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace

from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def collect_outcomes(
    plan: SupervisorPlan,
    succeeded: Collection[str],
    errors: Sequence[BaseException],
    finished: Mapping[str, LaneOutcome],
) -> list[LaneOutcome]:
    """One outcome per lane after the graph ran: the planned stories in wave order, then the base-only lanes in census
    order, then every error no lane raised, in error order.

    `succeeded` holds the ids of the stories whose node produced an output; `errors` are the graph's errors in the order
    it collected them; `finished` is each lane's own outcome when it ended clean. A `LaneEscalated` gives its outcome,
    the first of `errors` marked `primary` (a copy; the raised outcome is untouched); a `LaneStopped` gives its outcome;
    per story the first of each counts. Any other error becomes an escalated outcome tied to no story (`story` and
    `level` `None`) with `detail` `"<Type>: <message>"`. A planned story is its finished outcome when it is in
    `succeeded` and in `finished`, else its escalated, else its stopped outcome, else `pending` at its level. A story
    in no wave is its finished, else its escalated, else its stopped outcome, and adds nothing when it has none.
    """
    escalated: dict[str | None, LaneOutcome] = {}
    stopped: dict[str | None, LaneOutcome] = {}
    foreign: list[LaneOutcome] = []
    for error in errors:
        if isinstance(error, LaneEscalated):
            outcome = error.outcome if escalated else replace(error.outcome, primary=True)
            escalated.setdefault(outcome.story, outcome)
        elif isinstance(error, LaneStopped):
            stopped.setdefault(error.outcome.story, error.outcome)
        else:
            foreign.append(
                LaneOutcome(kind="escalated", story=None, level=None, detail=f"{type(error).__name__}: {error}")
            )
    outcomes: list[LaneOutcome] = []
    for level in plan.levels:
        for planned in level:
            story_id = planned.story.id
            if story_id in succeeded and story_id in finished:
                outcomes.append(finished[story_id])
            elif story_id in escalated:
                outcomes.append(escalated[story_id])
            elif story_id in stopped:
                outcomes.append(stopped[story_id])
            else:
                outcomes.append(LaneOutcome(kind="pending", story=story_id, level=planned.level))
    planned_ids = plan.planned
    for story in plan.stories:
        if story.id in planned_ids:
            continue
        if story.id in finished:
            outcomes.append(finished[story.id])
        elif story.id in escalated:
            outcomes.append(escalated[story.id])
        elif story.id in stopped:
            outcomes.append(stopped[story.id])
    return outcomes + foreign
