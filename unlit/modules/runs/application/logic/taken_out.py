import shlex
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.left_out import out_of_play
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.integration import JoinedBuild
from unlit.modules.runs.domain.published import CardNode

HEADS, STALE = "refs/heads/", "refs/unlit/stale/"


def current_builds(root: CardNode, refs: Mapping[str, str]) -> list[str]:
    """The refs of `refs` that are a branch of a finished card in play of the milestone `root`."""
    ids = {
        short_id(card.id) for story in root.children for card in story.children
        if is_finished(card.status) and out_of_play((story, card)) is None
    }
    return [ref for ref in refs if ref.startswith(HEADS) and ref[-8:] in ids]


def joined_builds(refs: Mapping[str, str], log: str, branch_prefix: str) -> list[JoinedBuild]:
    """The builds of cards among the commits of `log`, one line a commit: its sha and its parents', a tab, its subject.

    A build is a commit that `refs`, the branches and stale refs of cards by name, maps one of them to, or that a merge of
    `log` took in from the branch of a card under `branch_prefix`, as its subject says.
    """
    held: set[str] = set()
    merged: list[JoinedBuild] = []
    for line in log.splitlines():
        shas, _, subject = line.partition("\t")
        sha, *parents = shas.split()
        held.add(sha)
        start, _, rest = subject.partition("'")
        name = rest.partition("'")[0]
        if start == "Merge branch " and name.startswith(f"{branch_prefix}/task-"):
            merged.extend(JoinedBuild(name, parent, "merge") for parent in parents[1:])
    named = [
        JoinedBuild(ref.removeprefix(HEADS), sha, "branch") if ref.startswith(HEADS)
        else JoinedBuild(ref.removeprefix(STALE).rpartition("/")[0], sha, "stale")
        for ref, sha in refs.items()
    ]
    return [build for build in (*named, *merged) if build.sha in held]


def taken_out(root: CardNode, builds: Sequence[JoinedBuild], current: Collection[str], foreign: Collection[str]) -> list[str]:
    """One text for each of `builds`, held by an integration branch and by no base, no story's tip and none of `current`
    (`current_builds`), that a person took out of the milestone `root`.

    A card out of play is told once, with its branch. A card in play is told by its commit when the build is an earlier
    one: a stale ref names it, or it was merged and is not held by the branch the card has in `current`. A card whose
    short id is in `foreign` is never told.
    """
    cards = {short_id(card.id): (story, card) for story in root.children for card in story.children}
    built = {ref[-8:] for ref in current}
    texts: dict[str, str] = {}
    for build in builds:
        short = build.name[-8:]
        if short in foreign:
            continue
        place = cards.get(short)
        reason = out_of_play(place)
        card = short if place is None else place[1].id
        if reason is not None:
            texts.setdefault(short, f"the work of card {card} ({reason}, branch {build.name})")
        elif build.source == "stale" or (build.source == "merge" and short in built):
            texts.setdefault(build.sha, f"an earlier build of card {card} (commit {build.sha[:8]})")
    return list(texts.values())


def taken_out_detail(repo_dir: Path, branch: str, held: Collection[str], refs: Collection[str], run_id: str) -> str:
    """Why nothing is joined into `branch`, which holds the work `held` tells, and how to join the stories afresh: the
    commands that set `branch` and its worktree aside under the first `<branch>-old` name that `refs` leaves free."""
    free, count = f"{branch}-old", 2
    while HEADS + free in refs:
        free, count = f"{branch}-old-{count}", count + 1
    git = f"git -C {shlex.quote(str(repo_dir))}"
    folder, aside = (shlex.quote(str(worktree_for(repo_dir, name))) for name in (branch, free))
    return (
        f"Nothing is lost, and nothing was changed on {branch}. The run stopped because {branch}, the branch the stories are"
        f" joined on, still holds {' and '.join(held)}, so the result would hold it too. To join the stories again without it,"
        f" do these steps in order. 1. If the folder {folder} exists: `{git} worktree move {folder} {aside}`."
        f" 2. `{git} branch -m {branch} {free}`. 3. `unlit resume {run_id}`, or run the milestone again. What was done by hand"
        f" on the old branch stays on {free}."
    )
