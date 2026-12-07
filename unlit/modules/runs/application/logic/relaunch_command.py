from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def relaunch_command(run: Run) -> str:
    """The command that starts new work in place of `run`: `unlit run --card` for a `task` run, `unlit run --story`
    for a run whose settings name a story, `unlit run --milestone` for any other."""
    if run.workflow == CARD_WORKFLOW:
        return "unlit run --card"
    return "unlit run --milestone" if run.config.story_id is None else "unlit run --story"
