import shlex
from collections.abc import Mapping

from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def relaunch_command(run: Run) -> str:
    """The command that starts new work in place of `run`: `unlit run --card` for a `task` run, `unlit run --story`
    for a run whose settings name a story, `unlit run --milestone` for any other."""
    if run.workflow == CARD_WORKFLOW:
        return "unlit run --card"
    return "unlit run --milestone" if run.config.story_id is None else "unlit run --story"


def flow_name(task_edits: Mapping[str, object] | None) -> str | None:
    """The name of the flow whose document is `task_edits`: its `name` when that is a `str`, else `None`; `None` for
    no document."""
    if task_edits is None:
        return None
    name = task_edits.get("name")
    return name if isinstance(name, str) else None


def with_run_flags(
    command: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None,
) -> str:
    """`command` followed by `--branch-prefix`, `--base-branch` and `--workflow` with the values given, in that order,
    shell-quoted; a flag with no value is left out, and so is `--workflow` for the flow `task`."""
    flags = (
        ("--branch-prefix", branch_prefix),
        ("--base-branch", base_branch),
        ("--workflow", None if workflow == "task" else workflow),
    )
    return " ".join([command, *(f"{flag} {shlex.quote(value)}" for flag, value in flags if value)])


def relaunch_with_a_suite(
    card_id: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None,
) -> str:
    """The `unlit run --card` of `card_id` with its run flags and a `--verify <command>` for the reader to fill in."""
    return f"{with_run_flags(f'unlit run --card {card_id}', branch_prefix, base_branch, workflow)} --verify <command>"


def no_suite_advice(
    card_id: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None,
) -> str:
    """What to do about an escalated card whose walk has no verification suite."""
    return (
        "it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
        f" `{relaunch_with_a_suite(card_id, branch_prefix, base_branch, workflow)}`"
    )
