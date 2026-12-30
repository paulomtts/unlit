import re
import shlex
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.left_out import out_of_play
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.integration import JoinedBuild
from unlit.modules.runs.domain.published import CardNode

HEADS, STALE = "refs/heads/", "refs/unlit/stale/"


def is_card_branch(name: str, branch_prefix: str) -> bool:
    """Whether `name` is one a run under `branch_prefix` gives a card's branch: it ends in a short id."""
    return re.fullmatch(rf"{re.escape(branch_prefix)}/task-(.+-)?[0-9a-f]{{8}}", name) is not None


def current_builds(root: CardNode, refs: Mapping[str, str], planned: Collection[str]) -> list[str]:
    """The branches among `refs` that hold the build a run goes by of each card in play of the milestone `root`: the one
    of the card in `planned`, the branches of the run's plan, when it exists, else every branch of the card, which was then
    only renamed."""
    heads = [ref for ref in refs if ref.startswith(HEADS)]
    found: list[str] = []
    for story in root.children:
        for card in story.children:
            if out_of_play((story, card)) is None:
                own = [ref for ref in heads if ref.endswith(short_id(card.id))]
                found.extend([ref for ref in own if ref.removeprefix(HEADS) in planned] or own)
    return found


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
        if start == "Merge branch " and is_card_branch(name, branch_prefix):
            merged.extend(JoinedBuild(name, parent) for parent in parents[1:])
    named = [
        JoinedBuild(ref.removeprefix(HEADS), sha) if ref.startswith(HEADS)
        else JoinedBuild(ref.removeprefix(STALE).rpartition("/")[0], sha, stale=True)
        for ref, sha in refs.items()
    ]
    return [build for build in (*named, *merged) if build.sha in held]


def taken_out(root: CardNode, builds: Sequence[JoinedBuild], current: Collection[str], foreign: Collection[str]) -> list[str]:
    """One text for each of `builds`, held by an integration branch and by no base, no story's tip and none of `current`
    (`current_builds`), that a person took out of the milestone `root`.

    A card out of play is told once, with its branch. A card in play is told by the commit of each other build it has: one
    a stale ref names, or any one when `current` holds a branch of the card. A card whose short id is in `foreign` is never
    told.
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
        elif build.stale or short in built:
            texts.setdefault(build.sha, f"another build of card {card} (commit {build.sha[:8]})")
    return list(texts.values())


def kept_again(root: CardNode, builds: Sequence[JoinedBuild], refs: Mapping[str, str], branch_prefix: str) -> str | None:
    """What to set `done` again so that the work of `builds` stays: the one story or card that was canceled or archived.
    `None` when that is not all it takes: more than one was, a card in play took the place of the card, the story holds a
    card in play that is not finished, or a build is not what the branch of its card, by its title now, stands on."""
    shorts = {build.name[-8:] for build in builds}
    out = [(story, card) for story in root.children for card in story.children if short_id(card.id) in shorts]
    stories = {story.id: story for story, _ in out}
    now = {refs.get(HEADS + subtask_branch(branch_prefix, SubtaskPlan(card.id, card.title, card.status))) for _, card in out}
    if len(stories) != 1 or len(out) != len(shorts) or {build.sha for build in builds} != now:
        return None
    [story] = stories.values()
    live = [card for card in story.children if not is_out_of_play(card.status)]
    if is_out_of_play(story.status):
        return f"story {story.id}" if live and all(is_finished(card.status) for card in live) else None
    if len(out) != 1 or not is_out_of_play(out[0][1].status):
        return None
    before = {card.id: card.blocked_by for card in story.children}
    found: set[str] = set()
    waiting = [out[0][1].id]
    while waiting:
        new = [each for each in before.get(waiting.pop(), ()) if each not in found]
        found.update(new)
        waiting.extend(new)
    return f"card {out[0][1].id}" if all(card.id in found for card in live) else None


def taken_out_detail(
    repo_dir: Path, branch: str, held: Collection[str], free: str, run_id: str, keep: str | None,
) -> str:
    """Why nothing is joined into `branch`, which holds the work `held` tells, and how to join the stories afresh: the
    commands that set `branch` and its worktree aside under the name `free`; then, when `keep` names the story or the card
    to set `done` again, how to keep that work instead."""
    git = f"git -C {shlex.quote(str(repo_dir))}"
    folder, aside = (shlex.quote(str(worktree_for(repo_dir, name))) for name in (branch, free))
    return (
        f"Nothing is lost, and nothing was changed on {branch}. The run stopped because {branch}, the branch the stories are"
        f" joined on, still holds {' and '.join(held)}, so the result would hold it too. To join the stories again without it,"
        f" do these steps in order. 1. If the folder {folder} exists: `{git} worktree move {folder} {aside}`."
        f" 2. `{git} branch -m {branch} {free}`. 3. `unlit resume {run_id}`, or run the milestone again. What was done by hand"
        f" on the old branch stays on {free}."
        + (f" To keep that work instead, skip steps 1 and 2, set {keep} to `done` again and do step 3." if keep else "")
    )
