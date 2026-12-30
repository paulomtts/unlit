import shlex
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.card_status import is_landed
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.published import CardNode


def blockers_below(
    card: CardNode, by_id: Mapping[str, CardNode], own: OwnRuns, also_open: Collection[str] = (),
) -> list[tuple[CardNode, CardNode]]:
    """Each milestone whose work the finished milestone `card` must hold, with the milestone it blocks, the nearest first.

    They are the blockers of `card`, of those, and so on, each once, `card` never: only one that is neither open
    (`milestone_is_open`) nor landed and has an own run counts, and any other ends the walk there.
    """
    found: list[tuple[CardNode, CardNode]] = []
    seen, waiting = {card.id}, [card]
    while waiting:
        above = waiting.pop(0)
        for blocker in (by_id[each] for each in above.blocked_by if each in by_id and each not in seen):
            if blocker.id in seen or is_landed(blocker.status) or milestone_is_open(blocker, also_open):
                continue
            if own.newest(blocker.id) is not None:
                seen.add(blocker.id)
                found.append((blocker, above))
                waiting.append(blocker)
    return found


def rebuild_steps(repo_dir: Path, branch: str, free: str, run: str) -> str:
    """The three steps that build `branch` of the repository at `repo_dir` afresh: it and its worktree set aside under the
    name `free`, then the command `run`."""
    git = f"git -C {shlex.quote(str(repo_dir))}"
    folder, aside = (shlex.quote(str(worktree_for(repo_dir, name))) for name in (branch, free))
    return (
        f"do these steps in order. 1. If the folder {folder} exists: `{git} worktree move {folder} {aside}`. 2. `{git} branch"
        f" -m {branch} {free}`. 3. `{run}`. What was done by hand on the old branch stays on {free}"
    )


def taken_out_text(card: CardNode, branch: str, held: Sequence[str], steps: str, keep: str | None) -> str:
    """Why no milestone may be built on `branch` of the finished milestone `card`, which holds the work `held` tells and
    joining it afresh would not, and what to do, worded to follow `milestone <id> is blocked by milestone <id>, `. `keep`
    names what to set `done` again to keep that work, when that is all it takes."""
    again = "" if keep is None else f". To keep that work instead, set {keep} to `done` again"
    return (
        f"whose branch {branch} still holds {' and '.join(held)}: nothing is lost, and nothing was changed. To join the"
        f" milestone again without it, {steps}{again}. Or mark {card.id} merged if its work has landed"
    )


def nothing_left_text(card: CardNode, branch: str, held: Sequence[str], below: Sequence[str]) -> str:
    """`taken_out_text` for a milestone with no card in play left; `below` are the blockers it was built on."""
    instead = f", and block what waits for it by {', '.join(below)} instead" if below else ""
    return (
        f"whose branch {branch} still holds {' and '.join(held)}, and no card of it is in play any more: cancel milestone"
        f" {card.id} to go on without its work{instead}, or mark it merged if its work has landed"
    )


def lacking_text(card: CardNode, above: CardNode, below: CardNode, own: OwnRuns, prefix: str, steps: str) -> str:
    """Why no milestone may be built on the finished milestone `card`: the integrate branch of `above`, `card` itself or a
    milestone under it, whose prefix is `prefix`, does not hold the one of its blocker `below`; `steps` join it again."""
    newest = own.newest(below.id)
    under = "" if newest is None else newest.branch_prefix
    first = (
        f"first run milestone {below.id} again until it ends `done`, with"
        f" `unlit run --milestone {below.id} --branch-prefix {under}`; then " if newest is not None and newest.status != "done" else ""
    )
    whose = "whose" if above.id == card.id else f"which is built on milestone {above.id}, whose"
    return (
        f"{whose} branch {integration_branch(prefix)} does not hold {integration_branch(under)}, the result of milestone"
        f" {below.id} it is blocked by: nothing was changed. To join milestone {above.id} again on it, {first}{steps}. Or mark"
        f" {below.id} merged if its work has landed"
    )
