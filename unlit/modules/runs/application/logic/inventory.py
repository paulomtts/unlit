from collections.abc import Collection, Mapping, Sequence

from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.build_history import current_branch
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.left_out import out_of_play
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.application.logic.recorded_work import has_finished
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.build_history import Build, BuildHistory
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, LeftOut
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.published import CardNode

OPEN = "is open again"
"""Why a build is wrong whose card is in play and not finished."""


def missing_work(
    root: CardNode, run: Run, tips: Mapping[str, str], branch: str, held: set[str], history: BuildHistory,
    planned: Collection[str] = (),
) -> LeftOut:
    """The finished work the integration branch `branch`, which holds the commits `held`, does not hold.

    First the cards `run` finished, in its order, whose recorded branch is not held: a card in play is one of `missing`,
    its text naming the tip in `tips` to merge the branch into; one out of play in the milestone `root` is one of
    `warnings`. Then, in the order of `root`, each finished card in play of a story `tips` names whose branch by its title,
    or without that its `current_branch`, is not held: `missing` when `run` finished a card of its story, else a warning.
    A branch that is gone, or whose commit a base holds, is no evidence.
    """
    joined = history.covered(held)
    unheld = {name for name, sha in history.heads.items() if sha in history.commits and sha not in joined}
    places = {card.id: (story, card) for story in root.children for card in story.children}
    rows = [
        (story.card_id, row) for story in run.stories if story.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
        for row in story.subtasks if has_finished(row)
    ]
    missing: list[str] = []
    warnings: list[str] = []
    for story_id, row in rows:
        if row.branch not in unheld:
            continue
        reason = out_of_play(places.get(row.card_id))
        if reason is not None:
            warnings.append(f"the work of card {row.card_id} is left out: {reason}, and {branch} does not hold its branch {row.branch}")
        else:
            tip = tips.get(places[row.card_id][0].id, tips.get(story_id, branch))
            missing.append(_missing(row.card_id, row.branch, tip, branch, run.id))
    told = {row.branch for _, row in rows}
    for story, card in places.values():
        if story.id not in tips or not is_finished(card.status) or out_of_play((story, card)) is not None:
            continue
        titled = subtask_branch(run.branch_prefix, SubtaskPlan(card.id, card.title, card.status))
        name = titled if titled in history.heads else current_branch(card, history, planned, run.branch_prefix)
        if name is None or name not in unheld or name in told:
            continue
        if any(story_id == story.id for story_id, _ in rows):
            missing.append(_missing(card.id, name, tips[story.id], branch, run.id))
        else:
            warnings.append(
                f"card {card.id} is finished, this run did not build it, and {branch} does not hold its branch {name}; "
                f"merge {name} into {tips[story.id]}, the tip of its story, if that work is needed"
            )
    return LeftOut(tuple(missing), tuple(warnings))


def _missing(card: str, held: str, tip: str, branch: str, run_id: str) -> str:
    return (
        f"card {card} is finished and {branch} does not hold its branch {held}, because {tip}, the tip of its "
        f"story, does not; merge {held} into {tip}, or cancel card {card} to leave its work out, then "
        f"`unlit resume {run_id}`"
    )


def wrong_builds(
    root: CardNode, held: set[str], history: BuildHistory, planned: Collection[str], prefix: str, foreign: Mapping[str, str],
    built: Collection[str] | None = None,
) -> list[tuple[Build, str, str | None]]:
    """Each build among the commits `held` that the milestone `root` does not account for, with its card's id and why the
    card is out of play, `None` when it is another build of a card in play.

    A build is right when its card is in play and it is the card's `current_branch` or stands under it, written
    anew or not, or when it is the
    one another finished card in play goes by: a branch at that commit holds nothing of its own. With `built`, the
    cards the run finished, a card must be finished too: on the board, or in `built` when it only missed its mark. A card
    the milestone does not hold is named by `foreign`, the cards of other milestones by short id, else by its short id.
    """
    cards = {short_id(card.id): (story, card) for story in root.children for card in story.children}
    going = [
        current_branch(card, history, planned, prefix) for story, card in cards.values()
        if is_finished(card.status) and out_of_play((story, card)) is None
    ]
    right = {history.heads[name] for name in going if name is not None}
    found: list[tuple[Build, str, str | None]] = []
    order = [*cards]
    builds = [build for build in history.builds_in(held) if build.sha not in right]
    for build in sorted(builds, key=lambda each: order.index(each.name[-8:]) if each.name[-8:] in cards else len(order)):
        short = build.name[-8:]
        place = cards.get(short)
        if place is None or (reason := out_of_play(place)) is not None:
            elsewhere = "it is on another milestone now" if short in foreign else out_of_play(place)
            found.append((build, foreign.get(short, short) if place is None else place[1].id, elsewhere))
            continue
        card = place[1]
        now = current_branch(card, history, planned, prefix)
        status = card.status.lower()
        if built is not None and not is_finished(status) and not (status == "in_progress" and card.id in built):
            found.append((build, card.id, OPEN))
        elif now is not None and build.sha not in history.covered([history.heads[now]]):
            found.append((build, card.id, reason))
    return found


def with_judged(warnings: Sequence[str], judged: Sequence[str]) -> list[str]:
    """`warnings` of a run, then `judged`, the `held_text`s of its end, each card built again told once: a warning of the live
    run that a card is built again stays only when the end found another build of it, whose own text is then left out."""
    live = {text: text.split()[1] for text in warnings if " is built again while " in text}
    ended = {text: text.split()[1] for text in judged if " was built again after " in text}
    return [
        *(text for text in warnings if text not in live or live[text] in ended.values()),
        *(text for text in judged if text not in ended or ended[text] not in live.values()),
    ]


def held_text(build: Build, card: str, reason: str | None, above: str | None, branch: str) -> str:
    """The warning that `branch` still holds `build` of the card `card`, out of play for `reason` or built again since,
    under the card `above`, when one in play stands on it."""
    what = f"is out of the milestone ({reason})" if reason else f"was built again after commit {build.sha[:8]}"
    what = OPEN if reason == OPEN else what
    drop = "set that branch aside and run the milestone again to drop it" if above is None else (
        "only a later card that reverts its commits drops that work"
    )
    why = "" if above is None else f", because card {above} stands on it"
    return f"card {card} {what}, but {branch} still holds its work{'' if reason else ' of then'}{why}; {drop}"


def going_by(root: CardNode, history: BuildHistory, planned: Collection[str], prefix: str) -> list[str]:
    """The commit of the `current_branch` of each card in play of the milestone `root` that has one."""
    in_play = (card for story in root.children for card in story.children if out_of_play((story, card)) is None)
    return [history.heads[name] for card in in_play if (name := current_branch(card, history, planned, prefix)) is not None]


def stands_on(root: CardNode, build: Build, held: set[str], history: BuildHistory) -> str | None:
    """The first card in play of `root`, in the board's order, with a branch among `held` that stands on `build`."""
    over = {
        name[-8:] for name, sha in history.heads.items()
        if sha in held and sha != build.sha and name[-8:] != build.name[-8:] and build.sha in history.reach([sha])
    }
    in_play = (card.id for story in root.children for card in story.children if out_of_play((story, card)) is None)
    return next((card for card in in_play if short_id(card) in over), None)


def stopped_text(build: Build, card: str, reason: str | None) -> str:
    """How the text of a run that stops before it joins names `build`; the arguments are those of `held_text`."""
    return f"the work of card {card} ({reason}, branch {build.name})" if reason else (
        f"another build of card {card} (commit {build.sha[:8]})"
    )


def kept_again(root: CardNode, builds: Collection[Build], heads: Mapping[str, str], branch_prefix: str) -> str | None:
    """What to set `done` again so that the work of `builds` stays: the one story or card that was canceled or archived.
    `None` when that is not all it takes: more than one was, a card in play took the place of the card, the story holds a
    card in play that is not finished, or a build is not what the branch of its card, by its title now, stands on."""
    shorts = {build.name[-8:] for build in builds}
    out = [(story, card) for story in root.children for card in story.children if short_id(card.id) in shorts]
    now = {heads.get(subtask_branch(branch_prefix, SubtaskPlan(card.id, card.title, card.status))) for _, card in out}
    if len({story.id for story, _ in out}) != 1 or len(out) != len(shorts) or {build.sha for build in builds} != now:
        return None
    story, card = out[0]
    live = order_siblings([each for each in story.children if not is_out_of_play(each.status)])
    if is_out_of_play(story.status):
        return f"story {story.id}" if live and all(is_finished(each.status) for each in live) else None
    last = not live or live[-1].id in card.blocked_by
    return f"card {card.id}" if len(out) == 1 and is_out_of_play(card.status) and last else None
