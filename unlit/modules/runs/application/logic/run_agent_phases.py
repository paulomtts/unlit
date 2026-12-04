from collections.abc import Mapping

from unlit.modules.runs.application.logic.harness_timeouts import TIMEOUT_OPTION
from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW
from unlit.modules.runs.domain.settings import AgentPhases


def run_agent_phases(run: Run, phases: AgentPhases) -> tuple[str, ...]:
    """The agent phases the recorded `run` can dispatch: `phases.task` for a `task` run and for a story run
    (`config.story_id` set), which never reach Integrate; `phases.milestone` otherwise."""
    if run.workflow == CARD_WORKFLOW or run.config.story_id is not None:
        return phases.task
    return phases.milestone


def refuse_undispatchable_harness_phases(run: Run, per_phase: Mapping[str, float], phases: AgentPhases) -> None:
    """Refuse the first name of `per_phase`, in its order, that `run` cannot dispatch, as
    `RunFlagError(TIMEOUT_OPTION, "run <id> cannot dispatch phase '<name>'; its agent phases are: <list>")`; an empty
    map is never refused."""
    allowed = run_agent_phases(run, phases)
    for name in per_phase:
        if name not in allowed:
            raise RunFlagError(
                TIMEOUT_OPTION, f"run {run.id} cannot dispatch phase {name!r}; its agent phases are: {', '.join(allowed)}",
            )
