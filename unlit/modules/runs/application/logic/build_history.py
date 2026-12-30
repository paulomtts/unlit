import re
import shlex
from collections.abc import Collection, Iterable, Mapping
from dataclasses import replace
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.build_history import Build, BuildHistory
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.settings import DEFAULT_PLANS_DIR

HEADS, STALE = "refs/heads/", "refs/unlit/stale/"
_PLAN = re.compile(rf"{re.escape(DEFAULT_PLANS_DIR)}/(?:[^/]+-)?([0-9a-f]{{8}})\.md")


def is_card_branch(name: str, branch_prefix: str) -> bool:
    """Whether `name` is one a run under `branch_prefix` gives a card's branch: it ends in a short id."""
    return re.fullmatch(rf"{re.escape(branch_prefix)}/task-(.+-)?[0-9a-f]{{8}}", name) is not None


def build_history(refs: Mapping[str, str], log: str, plans: str, branch_prefix: str) -> BuildHistory:
    """What `refs`, full ref names mapped to their commits, `log` and `plans` tell of the cards' builds under `branch_prefix`.

    `log` has one line a commit: its sha and its parents', a tab, what it holds, a tab, its subject. `plans` has the commits
    that added a file to the plans' folder: a line with a tab and the sha, then the files. A build is the commit of a card's
    branch, of a stale ref that keeps one, what a merge took in from a card's branch, as its subject says, or the commit
    that added the plan of the card and of no other, for a card any of the others tells of. A plan written again is none: one
    no build of the card holds that has an earlier one, or a build, of the card below it, or that lies between the plan and
    the end of another card. A line that is no commit's is skipped. A branch still at the merge its story's base ends on holds
    no build yet."""
    commits: dict[str, tuple[str, ...]] = {}
    found: list[tuple[str, Build]] = []
    content: dict[str, str] = {}
    for line in (each for each in log.split("\n") if each.count("\t") >= 2):
        shas, made, subject = line.split("\t", 2)
        sha, *parents = shas.split()
        commits[sha], content[sha] = tuple(parents), made
        start, _, rest = subject.partition("'")
        name = rest.partition("'")[0]
        if start == "Merge branch " and is_card_branch(name, branch_prefix):
            found.extend((sha, Build(name, parent)) for parent in parents[1:])
    trees = {sha: made.partition(" ")[0] for sha, made in content.items()}
    content = {sha: " ".join([made, *(trees.get(each, "") for each in commits[sha])]) for sha, made in content.items()}
    bases = {sha for ref, sha in refs.items() if ref.startswith(f"{HEADS}{branch_prefix}/base-") and len(commits.get(sha, ())) > 1}
    heads = {ref.removeprefix(HEADS): sha for ref, sha in refs.items() if ref.startswith(HEADS) and sha not in bases}
    heads = {name: sha for name, sha in heads.items() if is_card_branch(name, branch_prefix)}
    stale = [Build(ref.removeprefix(STALE).rpartition("/")[0], sha) for ref, sha in refs.items() if ref.startswith(STALE)]
    stale = [build for build in stale if is_card_branch(build.name, branch_prefix)]
    known = [*(build for _, build in found), *stale, *(Build(name, sha) for name, sha in heads.items())]
    names = {build.name[-8:]: build.name for build in known}
    history = BuildHistory(heads=heads, stale=tuple(stale), found=(), commits=commits, content=content)
    built = [(build.name[-8:], build.sha, history.reach([build.sha])) for build in known]
    written: list[tuple[str, str]] = []
    for added in plans.split("\t")[1:]:
        sha, *files = added.split("\n")
        cards = {plan[1] for file in files if (plan := _PLAN.fullmatch(file)) is not None}
        written.extend((card, sha) for card in cards if len(cards) == 1)
    for card, sha in written:
        below = history.reach([sha]) - {sha}
        within = {each for each, _, held in built if sha in held}
        again = {each for each, plan in written if plan in below} | ({card} if any(
            each == card and top in below for each, top, _ in built
        ) else set())
        if card in names and (card in within or not again & (within | {card})):
            found.append((sha, Build(names[card], sha)))
    return replace(history, found=tuple(found))


def current_branch(card: CardNode, history: BuildHistory, planned: Collection[str], branch_prefix: str) -> str | None:
    """The branch that holds the build of `card` a run goes by: the one in `planned`, the branches of the run's plan, else
    the one its title gives, else the newest; `None` when the card has no branch."""
    own = [name for name in history.heads if name.endswith(short_id(card.id))]
    titled = subtask_branch(branch_prefix, SubtaskPlan(card.id, card.title, card.status))
    return next((name for name in own if name in planned), titled if titled in own else next(iter(own), None))


def set_aside_steps(repo_dir: Path, branch: str, free: str, last: str) -> str:
    """The three steps that build `branch` of the repository at `repo_dir` afresh: it and its worktree set aside under the
    name `free`, then `last`."""
    git = f"git -C {shlex.quote(str(repo_dir))}"
    folder, aside = (shlex.quote(str(worktree_for(repo_dir, name))) for name in (branch, free))
    return (
        f"do these steps in order. 1. If the folder {folder} exists: `{git} worktree move {folder} {aside}`. 2. `{git} branch"
        f" -m {branch} {free}`. 3. {last}. What was done by hand on the old branch stays on {free}"
    )


def set_aside_detail(branch: str, role: str, held: Iterable[str], goal: str, steps: str) -> str:
    """Why a run stopped at `branch`, whose part is `role` and which holds the work `held` tells, and the `set_aside_steps`
    to `goal`."""
    return (
        f"Nothing is lost, and nothing was changed on {branch}. The run stopped because {branch}, the branch {role}, still"
        f" holds {' and '.join(held)}, so the result would hold it too. When git refuses step 1 below, for a locked worktree"
        " or one with a submodule, do not do step 2: read \"When git does not move the worktree\" in the README."
        f" {goal}, {steps}."
    )
