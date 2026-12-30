"""Random sequences of runs and board edits, judged by a model that knows nothing of the rule: what the joined result holds is
read from the files each build commits, and what it should hold from the board.

`python -m tests.modules.runs.application.services.build_sequences FIRST LAST` runs the seeds from `FIRST` up to `LAST` and
prints, for each that fails, its seed, the shortest sequence that still fails and what went wrong."""
import contextlib
import os
import random
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any
from unittest import mock

from tests.fakes.edges import REPO, fresh_sandbox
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
OUT = ("canceled", "archived")
SUBJECT = re.compile(r"^(?:the work of )?card (?P<card>[0-9a-f-]{8,36}) (?!was edited)")
NAMED = re.compile(r"(?:the work|another build) of card (?P<card>[0-9a-f-]{8,36})")


@dataclass(frozen=True)
class Step:
    """One run of the milestone: the `edits` a person makes before it, those made `during` it, each at the building of the
    `at`-th card, whether the joined suite is `red`, and whether a person then does what a stopped run says."""

    edits: tuple[tuple[str, int], ...]
    during: tuple[tuple[int, str, int], ...]
    red: bool
    resumes: bool
    follows: bool


@dataclass(frozen=True)
class Sequence_:
    """A milestone with one story per number of `cards`, each blocked by the stories of `blockers`, and its `steps`."""

    cards: tuple[int, ...]
    blockers: tuple[tuple[int, ...], ...]
    steps: tuple[Step, ...]


EDITS = (
    "rename", "rename", "again", "again", "tell", "tell", "cancel", "cancel", "archive", "cancel_story", "delete", "move", "move_out",
    "add", "add", "insert", "add_story", "by_hand", "done_again", "unblock", "block",
)


def drawn(seed: int) -> Sequence_:
    """The sequence of `seed`, always the same."""
    r = random.Random(seed)
    stories = r.randint(2, 4)

    def edits(most: int) -> tuple[tuple[str, int], ...]:
        return tuple((r.choice(EDITS), r.randrange(10**6)) for _ in range(r.randint(0, most)))

    steps = [
        Step(
            edits(3) if k else (), tuple((r.randint(1, 5), name, n) for name, n in edits(1)) if r.random() < 0.4 else (),
            r.random() < 0.55, r.random() < 0.6, r.random() < 0.7,
        )
        for k in range(r.randint(3, 6))
    ]
    steps.append(Step((), (), red=False, resumes=True, follows=True))
    steps.append(Step((), (), red=False, resumes=False, follows=True))
    return Sequence_(
        tuple(r.randint(1, 3) for _ in range(stories)),
        tuple(tuple(j for j in range(k) if r.random() < 0.4) for k in range(stories)), tuple(steps),
    )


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
    """One sequence as it is driven, and the model: `newest` maps each card's name to the markers its newest build holds."""

    w: Wired
    number: int = 0
    builds: int = 0
    newest: dict[str, set[str]] = field(default_factory=dict)
    pending: list[tuple[int, str, int]] = field(default_factory=list)
    red: bool = False
    log: list[str] = field(default_factory=list)

    def name_of(self, card: str) -> str:
        return next(name for name, each in self.w.ids.items() if each == card)

    def built(self, card: str, cwd: Path) -> None:
        self.w.fakes.clock.advance(1)
        self.builds += 1
        while self.pending and self.pending[0][0] <= self.builds:
            _, edit, n = self.pending.pop(0)
            self.edit(edit, n)
        name = self.name_of(card)
        self.mark(name, cwd)
        self.log.append(f"  build {name}")

    def mark(self, name: str, cwd: Path) -> None:
        self.number += 1
        os.environ["GIT_COMMITTER_DATE"] = f"{1_800_000_000 + self.number} +0000"
        (cwd / MARKERS).mkdir(exist_ok=True)
        (cwd / MARKERS / f"{name}.{self.number}").touch()
        self.newest[name] = {each.name for each in (cwd / MARKERS).glob(f"{name}.*")}

    def tree(self) -> dict[str, Any]:
        """Each card of the board by name, with its node, its story's node and its milestone's name."""
        board = {root.id: root for root in self.w.app.ports.runs.board.roots(repo_dir=REPO)}
        names = {card: name for name, card in self.w.ids.items()}
        return {
            names[card.id]: (card, story, names[root.id])
            for root in board.values() for story in root.children for card in story.children
        }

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
        """Make the edit `edit` of the board, `n` choosing what it touches; one the board refuses, or with nothing to touch,
        is no edit."""
        r = random.Random(n)
        with contextlib.suppress(AssertionError, IndexError, subprocess.CalledProcessError):
            self.log.append(f"  {edit} {getattr(self, f'_{edit}')(r, self.live())}")

    def _card(self, r: random.Random, live: dict[str, list[str]]) -> tuple[str, str]:
        return r.choice([(story, card) for story, cards in live.items() for card in cards])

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

    def _cancel(self, r: random.Random, live: dict[str, list[str]], status: str = "canceled") -> str:
        story, card = self._card(r, live)
        marked(self.w, card, status)
        if r.random() < 0.5:
            self.chain([each for each in live[story] if each != card])
        return card

    def _archive(self, r: random.Random, live: dict[str, list[str]]) -> str:
        return self._cancel(r, live, "archived")

    def _cancel_story(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = r.choice([*live])
        marked(self.w, story, r.choice(OUT))
        return story

    def _delete(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        self.chain([each for each in live[story] if each != card])
        deleted(self.w, card)
        return card

    def _move(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story, card = self._card(r, live)
        to = r.choice([each for each in live if each != story])
        self.chain([each for each in live[story] if each != card])
        moved(self.w, card, to)
        self.chain([*live[to], card])
        return f"{card} to {to}"

    def _move_out(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = r.choice([*live])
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
        story = r.choice([*live])
        card = self._new(story, live[story][-1] if live[story] else None)
        self.reopen(story)
        return f"{card} to {story}"

    def _insert(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = r.choice([*live])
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
        story = r.choice([
            each for each, cards in live.items() if cards and tree[cards[-1]][0].status not in ("done", "merged")
        ])
        card, before = live[story][-1], live[story][-2:-1]
        name, base = self.branch(card), self.branch(before[0]) if before else "main"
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
        card = r.choice(out)
        marked(self.w, card, "done")
        return card

    def _unblock(self, r: random.Random, live: dict[str, list[str]]) -> str:
        story = r.choice([*live])
        rechained(self.w, story)
        return story

    def _block(self, r: random.Random, live: dict[str, list[str]]) -> str:
        first, second = sorted(r.choices([*live], k=2))
        if first == second:
            raise IndexError
        rechained(self.w, second, first)
        return f"{second} by {first}"

    def branch(self, name: str) -> str:
        card, _, _ = self.tree()[name]
        return subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))

    def exists(self, name: str) -> bool:
        return git(REPO, "branch", "--list", name).strip() != ""

    def held(self) -> set[str]:
        """The markers in the files of the integration branch, none when there is no such branch."""
        if not self.exists(INTEGRATED_BRANCH):
            return set()
        files = git(REPO, "ls-tree", "-r", "--name-only", INTEGRATED_BRANCH, "--", MARKERS).split()
        return {Path(each).name for each in files}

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
            mine = {each for each in held if each.rsplit(".", 1)[0] == name}
            if name in right:
                if not mine <= newest:
                    wrong[name] = f"holds {sorted(mine - newest)} beside {sorted(newest)}"
                if not newest <= held:
                    missing[name] = f"lacks {sorted(newest - held)}"
            elif mine:
                wrong[name] = f"holds {sorted(mine)} of a card that is no finished card in play"
                node = tree.get(name)
                if node is not None and node[0].status in OUT and node[1].status not in OUT and node[2] == "M":
                    silent.add(name)
        return wrong, missing, silent


def ran(world: World, step: Step, run: str | None) -> dict[str, Any]:
    """The report of a resume of `run`, or of a new run of the milestone when it cannot be resumed or none is given."""
    pauses = 0

    async def pause(_seconds: float) -> None:
        nonlocal pauses
        pauses += 1

    world.w.fakes.clock.advance(60)
    world.builds, world.red = 0, step.red
    world.pending = sorted(step.during)
    runs = world.w.milestone_runs(replans=world.w.replans(pause))
    if run is not None and step.resumes:
        with contextlib.suppress(NotResumableError):
            return runs.run(None, root=REPO, commands=["true"], resume_run_id=run)
    return runs.run(world.w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])


def followed(detail: str) -> None:
    """The `git` commands of `detail` run as they are written, a worktree moved only when its folder exists."""
    for command in (shlex.split(each) for each in detail.split("`") if each.startswith("git ")):
        if command[3] != "worktree" or Path(command[5]).exists():
            git(REPO, *command[3:])


def failures(sequence: Sequence_) -> list[str]:
    """What went wrong in `sequence`, driven from a new sandbox with its own commit dates; `[]` when the model and every
    report agree."""
    with mock.patch.dict(os.environ):
        return _driven(sequence)


def _driven(sequence: Sequence_) -> list[str]:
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
        return RED_SUITE if world.red and cwd == str(INTEGRATED_WORKTREE) else GREEN_SUITE

    commands.run = run_command
    run: str | None = None
    stopped = ""
    wrongs: list[str] = []
    for step in sequence.steps:
        for edit, n in step.edits:
            world.edit(edit, n)
        try:
            report = ran(world, step, run)
        except (CardShapeError, StoryBlockedError) as error:
            world.log.append(f"  refused: {str(error)[:200]}")
            continue
        except Exception as error:
            return [f"the run raised {type(error).__name__}: {error}", *world.log]
        run = report["run_id"]
        detail = str(report.get("detail", ""))
        world.log.append(f"run {'done' if report.get('done') else 'escalated: ' + detail[:260]} | {report['warnings']}")
        wrongs = disagreements(world, report, detail)
        if detail and detail == stopped:
            wrongs.append(f"the way out was followed and the same stop came again: {detail}")
        if wrongs:
            return [*wrongs, *world.log]
        stopped = ""
        if "do these steps in order" in detail and step.follows:
            followed(detail)
            stopped = detail
    return []


def disagreements(world: World, report: dict[str, Any], detail: str) -> list[str]:
    """What `report` says or keeps silent about against the model."""
    names = {card: name for name, card in world.w.ids.items()} | {card[:8]: name for name, card in world.w.ids.items()}
    wrong, missing, silent = world.judged()
    said = {names.get(found["card"], found["card"]) for each in report["warnings"] if (found := SUBJECT.match(each))}
    if report.get("done"):
        return [
            *(f"done, and nobody is told: {name} {why}" for name, why in wrong.items() if name not in said | silent),
            *(f"done, and nobody is told: {name} {why}" for name, why in missing.items() if name not in said),
            *(f"done, and {name} is named for nothing" for name in said - {*wrong, *missing} if right(world, name)),
        ]
    if "the stories are joined on" in detail:
        told = {names.get(each, each) for each in NAMED.findall(detail)}
        return [f"stopped for {name}, whose work is right" for name in told if name not in wrong]
    return []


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
    for seed in range(first, last):
        if failures(drawn(seed)):
            failed += 1
            sequence, found = shrunk(drawn(seed))
            sys.stdout.write("\n".join([f"seed {seed} fails:", str(sequence), *found, ""]))
            sys.stdout.flush()
    sys.stdout.write(f"{last - first} sequences, {failed} failed\n")
    return min(failed, 1)


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), int(sys.argv[2])))
