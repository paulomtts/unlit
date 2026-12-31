"""Random sequences of runs and board edits, judged by a model that knows nothing of the rule: what the joined result holds is
read from the files each build commits, and what it should hold from the board.

`python -m tests.modules.runs.application.services.build_sequences FIRST LAST` runs the seeds from `FIRST` up to `LAST` and
prints, for each that fails, its seed, the shortest sequence that still fails and what went wrong."""
import contextlib
import os
import random
import re
import shlex
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any
from unittest import mock

from tests.fakes.edges import REPO, fresh_sandbox
from tests.modules.runs.application.services.expected_ends import ASIDE, ENDS, OUT, REDS, met
from tests.modules.runs.application.services.milestone_program import (
    GREEN_SUITE,
    INTEGRATED_BRANCH,
    INTEGRATED_WORKTREE,
    PREFIX,
    RED_SUITE,
    CallingAgent,
    a_board,
    a_story,
    joined,
)
from tests.modules.runs.application.wired import CardSeed, Wired, deleted, git, marked, moved, rechained, retitled
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import CardShapeError, NotResumableError, StoryBlockedError

MARKERS = "markers"
"""The folder in which every build commits one file of its own, `<card's name>.<number>`."""
SUBJECT = re.compile(r"^(?:the work of )?card (?P<card>[0-9a-f-]{8,36}) (?!was edited)")
MISSING = re.compile(r"card (?P<card>[0-9a-f-]{8,36}) is finished and ")
BASED = re.compile(r"a build of card (?P<card>[0-9a-f]{8}) ")
PLANS = "docs/superpowers/plans"
NAMED = re.compile(r"(?:the work|another build) of card (?P<card>[0-9a-f-]{8,36})")


@dataclass(frozen=True)
class Step:
    """One run of the milestone: the `edits` a person makes before it, those made `during` it, each at the building of the
    `at`-th card, whether the joined suite is `red`, whether a person then does what a stopped run says, and whether the
    suite is red on a merged base."""

    edits: tuple[tuple[str, int], ...]
    during: tuple[tuple[int, str, int], ...]
    red: bool
    resumes: bool
    follows: bool
    red_base: bool = False


@dataclass(frozen=True)
class Sequence_:
    """A milestone with one story per number of `cards`, each blocked by the stories of `blockers`, and its `steps`."""

    cards: tuple[int, ...]
    blockers: tuple[tuple[int, ...], ...]
    steps: tuple[Step, ...]


EDITS = (
    "rename", "rename", "again", "again", "tell", "tell", "cancel", "cancel", "archive", "cancel_story", "delete", "move", "move_out",
    "add", "add", "insert", "add_story", "by_hand", "done_again", "unblock", "block", "lose_branch",
    "lose_and_tell", "lose_and_tell", "reword", "reword",
)


def drawn(seed: int) -> Sequence_:
    """The sequence of `seed`, always the same. One in some four starts with a merged base that is red and one of its
    blockers told otherwise."""
    r, bases = random.Random(seed), random.Random(-seed - 1)
    stories = r.randint(2, 4)

    def edits(most: int) -> tuple[tuple[str, int], ...]:
        return tuple((r.choice(EDITS), r.randrange(10**6)) for _ in range(r.randint(0, most)))

    steps = [
        Step(
            edits(3) if k else (), tuple((r.randint(1, 5), name, n) for name, n in edits(1)) if r.random() < 0.4 else (),
            r.random() < 0.55, r.random() < 0.6, r.random() < 0.7, bases.random() < 0.3,
        )
        for k in range(r.randint(3, 6))
    ]
    steps.append(Step((), (), red=False, resumes=True, follows=True))
    steps.append(Step((), (), red=False, resumes=False, follows=True))
    cards = tuple(r.randint(1, 3) for _ in range(stories))
    blockers = tuple(tuple(j for j in range(k) if r.random() < 0.4) for k in range(stories))
    if stories > 2 and bases.random() < 0.35:
        blockers = (*blockers[:-1], (0, 1))
        again = ("tell_last", bases.randrange(10**6))
        steps[:2] = [Step((), (), red=False, resumes=False, follows=True, red_base=True), replace(steps[1], edits=(again,), resumes=True)]
    return Sequence_(cards, blockers, tuple(steps))


class NothingToTouch(Exception):
    """An edit found nothing on the board it could be made to."""


def one_of[T](r: random.Random, choices: Sequence[T]) -> T:
    if not choices:
        raise NothingToTouch
    return r.choice(choices)


class Anywhere(set[str]):
    """Every folder there is, for a command runner."""

    def __contains__(self, item: object) -> bool:
        return True


class BuildingAgent(CallingAgent):
    """An agent whose every `implement` first calls `built` with the card's id and the folder it builds in."""

    def __init__(self, built: Callable[[str, Path], None]) -> None:
        super().__init__({}, {})
        self.built = built

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        attempt = stdout_path.parent
        if attempt.name.partition(".")[0] == "implement":
            self.built(attempt.parent.name, cwd)
        return super().play(argv, cwd, stdout_path)


@dataclass
class World:
    """One sequence as it is driven, and the model: `newest` maps each card's name to the markers of it that its newest build
    holds, `whole` to the markers of every card that build holds; `building` while an agent builds
    one; `by_agents` are the cards an agent built, `left` the
    merged bases there were before the run that is driven, with their markers. `gone` are the cards whose newest build a person
    deleted the branch of: nothing need tell of it. `known` are the cards that were in play when the run that is driven, or a
    resume of it, started."""

    w: Wired
    number: int = 0
    builds: int = 0
    newest: dict[str, set[str]] = field(default_factory=dict)
    whole: dict[str, set[str]] = field(default_factory=dict)
    building: bool = False
    by_agents: set[str] = field(default_factory=set)
    built_under: dict[str, str] = field(default_factory=dict)
    ended: Counter[str] = field(default_factory=Counter)
    pending: list[tuple[int, str, int]] = field(default_factory=list)
    gone: set[str] = field(default_factory=set)
    known: set[str] = field(default_factory=set)
    left: dict[str, set[str]] = field(default_factory=dict)
    misused: list[str] = field(default_factory=list)
    red: bool = False
    red_base: bool = False
    log: list[str] = field(default_factory=list)

    def name_of(self, card: str) -> str:
        return next(name for name, each in self.w.ids.items() if each == card)

    def built(self, card: str, cwd: Path) -> None:
        self.w.fakes.clock.advance(1)
        self.builds += 1
        story = self.cards()[card][1].id
        self.judge_base(self.name_of(card), story, cwd)
        self.building = True
        while self.pending and self.pending[0][0] <= self.builds:
            _, edit, n = self.pending.pop(0)
            self.edit(edit, n)
        self.building = False
        name = self.name_of(card)
        self.mark(name, cwd)
        self.built_under[card] = story
        self.by_agents.add(name)
        self.log.append(f"  build {name}")

    def judge_base(self, name: str, story: str, cwd: Path) -> None:
        """Note in `misused` a merged base that an earlier run left, and that this first card of its story got from it what no
        finished card in play holds as the board is now."""
        base = f"{PREFIX}/base-{story[:8]}"
        held = {each.name for each in (cwd / MARKERS).glob("*")}
        tree = self.tree()
        if base in self.left and not any(tree[each][1].id == story for each in map(card_of, held) if each in tree):
            wrong = (self.left[base] & held) - self.kept() - self.whole.get(name, set())
            if wrong:
                self.misused.append(f"{base} was used again for {name} with {sorted(wrong)}")

    def mark(self, name: str, cwd: Path) -> None:
        self.number += 1
        os.environ["GIT_COMMITTER_DATE"] = f"{1_800_000_000 + self.number} +0000"
        (cwd / MARKERS).mkdir(exist_ok=True)
        (cwd / MARKERS / f"{name}.{self.number}").touch()
        self.gone.discard(name)
        self.whole[name] = {each.name for each in (cwd / MARKERS).iterdir()}
        self.newest[name] = {each for each in self.whole[name] if card_of(each) == name}

    def tree(self) -> dict[str, Any]:
        """Each card of the board by name, with its node, its story's node and its milestone's name."""
        board = {root.id: root for root in self.w.app.ports.runs.board.roots(repo_dir=REPO)}
        names = {card: name for name, card in self.w.ids.items()}
        return {
            names[card.id]: (card, story, names[root.id])
            for root in board.values() for story in root.children for card in story.children
        }

    def cards(self) -> dict[str, tuple[Any, Any, str]]:
        """`tree` by card id."""
        return {node[0].id: node for node in self.tree().values()}

    def stories(self) -> list[Any]:
        """The nodes of the stories of `M`."""
        return next(each for each in self.w.app.ports.runs.board.roots(repo_dir=REPO) if each.id == self.w.ids["M"]).children

    def marker(self, card: str) -> str | None:
        """The newest marker of the build of the card whose id is `card`, the id in place of its name."""
        own = self.newest.get(self.name_of(card), set())
        return None if not own else f"{card}.{max(int(each.rsplit('.', 1)[1]) for each in own)}"

    def build_of(self, card: str) -> set[str]:
        """The markers in the newest build of the card whose id is `card`, each with its card's id in place of its name."""
        return self.by_id(self.whole.get(self.name_of(card), set()))

    def markers(self, name: str) -> set[str]:
        """`held` of the branch `name`, each with its card's id in place of its name."""
        return self.by_id(self.held(name))

    def by_id(self, markers: set[str]) -> set[str]:
        return {f"{self.w.ids[card_of(each)]}.{each.rsplit('.', 1)[1]}" for each in markers}

    def live(self) -> dict[str, list[str]]:
        """The names of the cards in play of each story in play of `M`, first to last."""
        root = next(each for each in self.w.app.ports.runs.board.roots(repo_dir=REPO) if each.id == self.w.ids["M"])
        found: dict[str, list[str]] = {}
        for story in root.children:
            if story.status in OUT:
                continue
            cards = [card for card in story.children if card.status not in OUT]
            order: list[str] = []
            while cards:
                free = next((card for card in cards if not {each.id for each in cards} & set(card.blocked_by)), cards[0])
                cards.remove(free)
                order.append(self.name_of(free.id))
            found[self.name_of(story.id)] = order
        return found

    def chain(self, names: Sequence[str]) -> None:
        for before, name in zip((None, *names), names):
            rechained(self.w, name, *(() if before is None else (before,)))

    def reopen(self, story: str) -> None:
        marked(self.w, story, "todo")
        marked(self.w, "M", "todo")

    def edit(self, edit: str, n: int) -> None:
        """Make the edit `edit` of the board, `n` choosing what it touches; with nothing to touch there is no edit."""
        r = random.Random(n)
        with contextlib.suppress(NothingToTouch):
            self.log.append(f"  {edit} {getattr(self, f'_{edit}')(r, self.live())}")

    def _card(self, r: random.Random, live: dict[str, list[str]]) -> tuple[str, str]:
        return one_of(r, [(story, card) for story, cards in live.items() for card in cards])

    def _rename(self, r: random.Random, live: dict[str, list[str]]) -> str:
        _, card = self._card(r, live)
        self.number += 1
        retitled(self.w, card, f"title {self.number}")
        return card

    def _again(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        marked(self.w, card, "todo")
        self.reopen(story)
        return card

    def _tell(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        self.number += 1
        retitled(self.w, card, f"title {self.number}")
        marked(self.w, card, "todo")
        self.reopen(story)
        return card

    def _tell_last(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """`_tell` of the last card of the first or the second story."""
        story = one_of(r, [each for each in ("A", "B") if live.get(each)])
        return self._tell(r, {story: live[story][-1:]})

    def _cancel(self, r: random.Random, live: dict[str, list[str]], status: str = "canceled") -> str:
        story, card = self._card(r, live)
        marked(self.w, card, status)
        if r.random() < 0.5:
            self.chain([each for each in live[story] if each != card])
        return card

    def _archive(self, r: random.Random, live: dict[str, list[str]]) -> str:
        return self._cancel(r, live, "archived")

    def _cancel_story(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = one_of(r, [*live])
        marked(self.w, story, r.choice(OUT))
        return story

    def _delete(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        self.chain([each for each in live[story] if each != card])
        deleted(self.w, card)
        return card

    def _move(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        to = one_of(r, [each for each in live if each != story])
        self.chain([each for each in live[story] if each != card])
        moved(self.w, card, to)
        self.chain([*live[to], card])
        return f"{card} to {to}"

    def _move_out(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = one_of(r, [*live])
        for other in live:
            root = next(each for each in self.w.app.ports.runs.board.roots(repo_dir=REPO) if each.id == self.w.ids["M"])
            node = next(each for each in root.children if each.id == self.w.ids[other])
            waits = [self.name_of(each) for each in node.blocked_by]
            rechained(self.w, other, *([] if other == story else [each for each in waits if each != story]))
        moved(self.w, story, "N")
        return story

    def _new(self, story: str, before: str | None) -> str:
        self.number += 1
        card = f"n{self.number}"
        joined(self.w, CardSeed(card, parent=story, blocked_by=[] if before is None else [before]))
        return card

    def _add(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = one_of(r, [*live])
        card = self._new(story, live[story][-1] if live[story] else None)
        self.reopen(story)
        return f"{card} to {story}"

    def _insert(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = one_of(r, [*live])
        at = r.randint(0, len(live[story]))
        card = self._new(story, None)
        self.chain([*live[story][:at], card, *live[story][at:]])
        self.reopen(story)
        return f"{card} into {story} at {at}"

    def _add_story(self, r: random.Random, live: dict[str, list[str]]) -> str:
        self.number += 1
        story = f"S{self.number}"
        joined(self.w, CardSeed(story, parent="M", blocked_by=[each for each in live if r.random() < 0.3]))
        self._new(story, None)
        marked(self.w, "M", "todo")
        return story

    def _by_hand(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """The last card of a story, not finished, built by a person on the branch of the one before it and set `done`."""
        tree = self.tree()
        story = one_of(r, [
            each for each, cards in live.items() if cards and tree[cards[-1]][0].status not in ("done", "merged")
        ])
        card, before = live[story][-1], live[story][-2:-1]
        name, base = self.branch(card), self.branch(before[0]) if before else "main"
        if f"branch refs/heads/{name}\n" in git(REPO, "worktree", "list", "--porcelain") or not self.exists(base):
            raise NothingToTouch
        folder = REPO.parent / f"hand-{self.number}"
        git(REPO, "worktree", "add", "-q", *(["-b", name, str(folder), base] if not self.exists(name) else [str(folder), name]))
        self.mark(card, folder)
        git(folder, "add", "--all")
        git(folder, "commit", "-q", "-m", f"build {card} by hand")
        git(REPO, "worktree", "remove", "--force", str(folder))
        marked(self.w, card, "done")
        return card

    def _done_again(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """A card out of play that has a build set `done` again."""
        out = [name for name, (card, _, _) in self.tree().items() if card.status in OUT and name in self.newest]
        card = one_of(r, out)
        marked(self.w, card, "done")
        return card

    def _unblock(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = one_of(r, [*live])
        rechained(self.w, story)
        return story

    def _block(self, r: random.Random, live: dict[str, list[str]]) -> str:
        first, second = sorted((one_of(r, [*live]), one_of(r, [*live])))
        if first == second:
            raise NothingToTouch
        rechained(self.w, second, first)
        return f"{second} by {first}"

    def _built(self, r: random.Random) -> tuple[str, str]:
        """A card that has a build and a branch, by name, with that branch."""
        heads = git(REPO, "for-each-ref", "--format=%(refname:short)", f"refs/heads/{PREFIX}/").split()
        found = [(name, head) for name in self.newest for head in heads if head.endswith(self.w.ids[name][:8]) and "/task-" in head]
        return one_of(r, found)

    def _lose_branch(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """A card's branch deleted by hand, and its worktree; not while a card is built, which may stand on it."""
        if self.building:
            raise NothingToTouch
        name, head = self._built(r)
        without_worktree(head)
        git(REPO, "branch", "-D", head)
        self.gone.add(name)
        return head

    def _lose_and_tell(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """`_lose_branch` of a card in play, then `_tell` of it."""
        built = [(story, card) for story, cards in live.items() for card in cards if self.exists(self.branch(card))]
        story, card = one_of(r, [each for each in built if not self.building])
        without_worktree(self.branch(card))
        git(REPO, "branch", "-D", self.branch(card))
        return self._tell(r, {story: [card]})

    def _reword(self, r: random.Random, live: dict[str, list[str]]) -> str:
        """The message of the last commit of a card's branch amended by hand, the branches above left as they are."""
        _, head = self._built(r)
        message = git(REPO, "log", "-1", "--format=%B", head)
        author = git(REPO, "log", "-1", "--format=%at +0000", head).strip()
        parents = [word for each in git(REPO, "log", "-1", "--format=%P", head).split() for word in ("-p", each)]
        with mock.patch.dict(os.environ, {"GIT_AUTHOR_DATE": author}):
            new = git(REPO, "commit-tree", f"{head}^{{tree}}", *parents, "-m", f"reworded: {message}").strip()
        git(REPO, "update-ref", f"refs/heads/{head}", new)
        return head

    def branch(self, name: str) -> str:
        card, _, _ = self.tree()[name]
        return subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))

    def exists(self, name: str) -> bool:
        return git(REPO, "branch", "--list", name).strip() != ""

    def held(self, name: str = INTEGRATED_BRANCH, folder: str = MARKERS) -> set[str]:
        """The names of the files in `folder` of the branch `name`, the markers of the integration branch when none are given;
        none when there is no such branch."""
        if not self.exists(name):
            return set()
        return {Path(each).name for each in git(REPO, "ls-tree", "-r", "--name-only", name, "--", folder).split()}

    def planned(self, card: str) -> bool:
        """Whether the files of the integration branch hold a plan of the card `card`: its work, if only the first of it."""
        return any(each.endswith(f"{self.w.ids[card][:8]}.md") for each in self.held(folder=PLANS))

    def bases(self) -> dict[str, set[str]]:
        """The markers in the files of each merged base."""
        names = git(REPO, "for-each-ref", "--format=%(refname:short)", f"refs/heads/{PREFIX}/").split()
        return {name: self.held(name) for name in names if name.startswith(f"{PREFIX}/base-") and "-old" not in name}

    def covered(self) -> set[str]:
        """The markers in the newest builds of the finished cards in play, and of those `judged` allows to stay unnamed: what
        joining the stories afresh would hold."""
        _, _, silent = self.judged()
        return {each for name in self.newest if name in silent or right(self, name) for each in self.whole[name]}

    def kept(self) -> set[str]:
        """The markers that the builds of the finished cards in play hold, and of the canceled cards the run started with, whose
        work it and its resumes keep in their story's stack; a new run plans without them. A merged base may hold them as the
        joined result may: merging it afresh, or a card in play that stands on it already, would hold them all the same."""
        stay = {
            name for name, (card, story, milestone) in self.tree().items()
            if name in self.known and milestone == "M" and card.status in OUT and story.status not in OUT
        }
        return {each for name in self.newest if name in stay or right(self, name) for each in self.whole[name]}

    def judged(self) -> tuple[dict[str, str], dict[str, str], set[str]]:
        """By name: the cards whose work is held against the board, with why; those in play and finished whose newest build
        is not held; and those a report may name or not: a card taken out on whose work no card in play stands, which is
        the last link of its own stack, or one whose newest build a card in play holds though the result does not."""
        held, tree = self.held(), self.tree()
        wrong: dict[str, str] = {}
        missing: dict[str, str] = {}
        silent: set[str] = set()
        right = {
            name for name, (card, story, milestone) in tree.items()
            if milestone == "M" and card.status in ("done", "merged") and story.status not in OUT
        }
        for name, newest in self.newest.items():
            mine = {each for each in held if card_of(each) == name}
            if name in self.gone:
                silent.add(name)
            if name in right:
                if not mine <= newest:
                    wrong[name] = f"holds {sorted(mine - newest)} beside {sorted(newest)}"
                if not newest <= held:
                    missing[name] = f"lacks {sorted(newest - held)}"
            elif mine or self.planned(name):
                wrong[name] = f"holds {sorted(mine) or 'the plan'} of a card that is no finished card in play"
                node = tree.get(name)
                if node is not None and node[0].status in OUT and node[1].status not in OUT and node[2] == "M":
                    silent.add(name)
        return wrong, missing, silent


def card_of(marker: str) -> str:
    return marker.rsplit(".", 1)[0]


def ran(world: World, step: Step, run: str | None) -> dict[str, Any]:
    """The report of a resume of `run`, or of a new run of the milestone when it cannot be resumed or none is given."""
    pauses = 0

    async def pause(_seconds: float) -> None:
        nonlocal pauses
        pauses += 1

    world.w.fakes.clock.advance(60)
    world.builds, world.red, world.red_base = 0, step.red, step.red_base
    world.pending = sorted(step.during)
    runs = world.w.milestone_runs(replans=world.w.replans(pause))
    known = world.known
    in_play = {
        name for name, (card, story, milestone) in world.tree().items()
        if milestone == "M" and card.status not in OUT and story.status not in OUT
    }
    if run is not None and step.resumes:
        world.known = known | in_play
        with contextlib.suppress(NotResumableError):
            return runs.run(None, root=REPO, commands=["true"], resume_run_id=run)
    world.known = in_play
    return runs.run(world.w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])


def without_worktree(head: str) -> None:
    """The worktree that has the branch `head` checked out removed, when there is one."""
    lines = git(REPO, "worktree", "list", "--porcelain").split("\n\n")
    for folder in [each.split("\n")[0].removeprefix("worktree ") for each in lines if f"branch refs/heads/{head}\n" in f"{each}\n"]:
        git(REPO, "worktree", "remove", "--force", folder)


def followed(detail: str) -> None:
    """The `git` commands of `detail` run as they are written, a worktree moved only when its folder exists."""
    for command in (shlex.split(each) for each in detail.split("`") if each.startswith("git ")):
        if command[3] != "worktree" or Path(command[5]).exists():
            git(REPO, *command[3:])


CLOSING = Step((), (), red=False, resumes=True, follows=True)
"""The step repeated at the end of a sequence, until a run ends `done` or in a way only an edit settles."""


def failures(sequence: Sequence_, ended: Counter[str] | None = None) -> list[str]:
    """What went wrong in `sequence`, driven from a new sandbox with its own commit dates; `[]` when the model and every
    report agree and the sequence can be brought to an end. How each run ended is counted in `ended`."""
    with mock.patch.dict(os.environ):
        return _driven(sequence, Counter() if ended is None else ended)


def _driven(sequence: Sequence_, ended: Counter[str]) -> list[str]:
    fresh_sandbox()
    letters = "ABCD"
    world = World(a_board(*(
        a_story(letters[k], *(f"{letters[k].lower()}{n + 1}" for n in range(cards)), blocked_by=[letters[j] for j in blockers])
        for k, (cards, blockers) in enumerate(zip(sequence.cards, sequence.blockers))
    )))
    w = world.w
    joined(w, CardSeed("N"))
    w.fakes.launcher.agent = BuildingAgent(world.built)
    commands = w.fakes.commands
    commands.directories = Anywhere()
    real = commands.run

    def run_command(argv: list[str], cwd: str, *rest: Any, **named: Any) -> Any:
        real(argv, cwd, *rest, **named)
        on_base = f"/worktrees/{PREFIX}/base-" in cwd
        return RED_SUITE if (world.red and cwd == str(INTEGRATED_WORKTREE)) or (world.red_base and on_base) else GREEN_SUITE

    commands.run = run_command
    run: str | None = None
    stopped, how = "", ""
    for step in (*sequence.steps, *[CLOSING] * 8):
        if step is CLOSING and how in ("done", "for a person"):
            break
        for edit, n in step.edits:
            world.edit(edit, n)
        before, world.left, world.misused, known = world.held(), world.bases(), [], world.known
        try:
            report = ran(world, step, run)
            detail = str(report.get("detail", ""))
            run = report["run_id"]
            world.log.append(f"run {'done' if report.get('done') else 'escalated: ' + detail[:260]} | {report['warnings']}")
        except (CardShapeError, StoryBlockedError) as error:
            world.known = known
            report, detail = {}, f"{type(error).__name__}: {error}"
            world.log.append(f"  refused: {detail[:260]}")
        except Exception as error:
            return [f"the run raised {type(error).__name__}: {error}", *world.log]
        how, wrongs = judged_end(world, report, detail, ended)
        if report:
            wrongs += [*disagreements(world, report, detail), *unmade_stops(world, report, before)]
        if how == "done":
            wrongs += as_a_blocker(world)
        if detail and detail == stopped:
            wrongs.append(f"the way out was followed and the same stop came again: {detail}")
        if wrongs:
            return [*wrongs, *world.log]
        stopped = ""
        if "do these steps in order" in detail and step.follows:
            followed(detail)
            stopped = detail
    return [] if how in ("done", "for a person") else ["no green run brought the sequence to an end", *world.log]


def as_a_blocker(world: World) -> list[str]:
    """What the board's check of the finished milestone says against the model: whether another one may be built on it."""
    wrong, missing, _ = world.judged()
    ports = world.w.app.ports.runs
    roots = ports.board.roots(repo_dir=REPO)
    card = next(each for each in roots if each.id == world.w.ids["M"])
    tree = world.tree()
    lacks = {name for name in missing if name not in world.gone}
    unsure = world.gone | {name for name in wrong if name not in tree or tree[name][2] != "M" or tree[name][0].status not in (
        *OUT, "done", "merged",
    )}
    reason, _ = world.w.blocker_bases().base(REPO, card, roots, ports.statuses.own_milestone_runs(REPO), PREFIX)
    if reason is None:
        return [f"a base for another milestone, though it lacks {sorted(lacks)}"] if lacks else []
    return [] if lacks or unsure else [f"no base for another milestone for nothing: {reason}"]


def judged_end(world: World, report: dict[str, Any], detail: str, ended: Counter[str]) -> tuple[str, list[str]]:
    """How a run ended, `done`, `for a person` when only an edit helps, or `again` when another run does, and what is wrong with
    that end: words the model does not know, or that board and git do not bear out."""
    if report.get("done"):
        ended["done"] += 1
        return "done", []
    if "do these steps in order" in detail:
        ended["stopped at a merged base" if "this story starts from" in detail else "stopped before the join"] += 1
        return "again", []
    if MISSING.search(detail):
        ended["missing work"] += 1
        return "for a person", []
    settled, wrong = met(world, detail, ENDS)
    reds, unshown = met(world, detail, (*REDS, *ASIDE))
    for end in ASIDE:
        for head in dict.fromkeys(found[1] for found in re.finditer(end.words, detail)):
            without_worktree(head)
            git(REPO, "branch", "-m", head, f"by-hand-{world.number}-{head.rsplit('/', 1)[1]}")
    for name in settled | reds:
        ended[f"{'escalated' if report else 'refused'}: {name}"] += 1
    if not settled | reds:
        return "", [f"an end the model does not know: {detail}"]
    return "for a person" if settled else "again", [*wrong, *unshown]


def disagreements(world: World, report: dict[str, Any], detail: str) -> list[str]:
    """What `report` says or keeps silent about against the model."""
    names = {card: name for name, card in world.w.ids.items()} | {card[:8]: name for name, card in world.w.ids.items()}
    wrong, missing, silent = world.judged()
    said = {names.get(found["card"], found["card"]) for each in report["warnings"] if (found := SUBJECT.match(each))}
    if report.get("done"):
        return [
            *(f"done, and nobody is told: {name} {why}" for name, why in wrong.items() if name not in said | silent),
            *(f"done, and nobody is told: {name} {why}" for name, why in missing.items() if name not in said | world.gone),
            *(f"done, and {name} is named for nothing" for name in said - {*wrong, *missing} if right(world, name)),
        ]
    if "the stories are joined on" in detail:
        told = {names.get(each, each) for each in NAMED.findall(detail)}
        return [f"stopped for {name}, whose work is right" for name in told if name not in wrong]
    if "this story starts from" in detail:
        base = re.search(r"nothing was changed on (\S+)\.", detail)
        held = world.held(base[1]) if base is not None else set()
        told = {names.get(each, each) for each in BASED.findall(detail)}
        covered = world.kept()
        return [f"stopped at a base for {name}, whose work is right" for name in told if {
            each for each in held if card_of(each) == name
        } <= covered]
    lost = {names.get(each, each) for each in MISSING.findall(detail)}
    return [f"escalated for {name} as missing, which is held" for name in lost if name not in missing]


def unmade_stops(world: World, report: dict[str, Any], held: set[str]) -> list[str]:
    """The stops the model expects and the run did not make: at a merged base (`misused`), and before the join, when `report`
    is `done` and the integration branch, whose markers before the run were `held`, had work against the board that joining
    afresh would drop."""
    wrong, _, silent = world.judged()
    tree, covered = world.tree(), world.covered()
    found = [*world.misused]
    for name in wrong if report.get("done") else ():
        node = tree.get(name)
        opened = node is not None and node[2] == "M" and node[0].status not in (*OUT, "done", "merged") and node[1].status not in OUT
        only_warned = node is not None and node[2] != "M" and name not in world.by_agents
        if name not in silent and not opened and not only_warned and {each for each in held if card_of(each) == name} - covered:
            found.append(f"done, and the stop before the join did not happen for {name}")
    return found


def right(world: World, name: str) -> bool:
    """Whether the card `name` is a finished card in play of the milestone."""
    node = world.tree().get(name)
    return node is not None and node[2] == "M" and node[0].status in ("done", "merged") and node[1].status not in OUT


def shrunk(sequence: Sequence_) -> tuple[Sequence_, list[str]]:
    """The shortest sequence found that still fails, steps and edits left out one at a time, and what goes wrong in it."""
    found = failures(sequence)
    smaller = True
    while smaller:
        smaller = False
        for candidate in _smaller(sequence):
            again = failures(candidate)
            if again:
                sequence, found, smaller = candidate, again, True
                break
    return sequence, found


def _smaller(sequence: Sequence_) -> list[Sequence_]:
    steps = sequence.steps
    fewer = [replace(sequence, steps=(*steps[:k], *steps[k + 1:])) for k in range(len(steps)) if len(steps) > 1]
    for k, step in enumerate(steps):
        lighter = [
            *(replace(step, edits=(*step.edits[:j], *step.edits[j + 1:])) for j in range(len(step.edits))),
            *(replace(step, during=(*step.during[:j], *step.during[j + 1:])) for j in range(len(step.during))),
        ]
        fewer.extend(replace(sequence, steps=(*steps[:k], each, *steps[k + 1:])) for each in lighter)
    return fewer


def main(first: int, last: int) -> int:
    failed = 0
    ended: Counter[str] = Counter()
    for seed in range(first, last):
        if failures(drawn(seed), ended):
            failed += 1
            sequence, found = shrunk(drawn(seed))
            sys.stdout.write("\n".join([f"seed {seed} fails:", str(sequence), *found, ""]))
            sys.stdout.flush()
    sys.stdout.write(f"{last - first} sequences, {failed} failed\n" + "".join(f"{n} runs {how}\n" for how, n in ended.most_common()))
    return min(failed, 1)


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), int(sys.argv[2])))
