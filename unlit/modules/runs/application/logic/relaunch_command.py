import shlex

from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def relaunch_command(run: Run) -> str:
    """The command that starts new work in place of `run`: `unlit run --card` for a `task` run, `unlit run --story`
    for a run whose settings name a story, `unlit run --milestone` for any other."""
    if run.workflow == CARD_WORKFLOW:
        return "unlit run --card"
    return "unlit run --milestone" if run.config.story_id is None else "unlit run --story"


def with_run_flags(command: str, branch_prefix: str | None, base_branch: str | None) -> str:
    """`command` followed by `--branch-prefix` and `--base-branch` with the values given, shell-quoted; a flag with
    no value is left out."""
    flags = (("--branch-prefix", branch_prefix), ("--base-branch", base_branch))
    return " ".join([command, *(f"{flag} {shlex.quote(value)}" for flag, value in flags if value)])
