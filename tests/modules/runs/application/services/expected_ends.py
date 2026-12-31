"""How a run of a random sequence may end other than `done`: each refusal and each escalation the driver of
`build_sequences` accepts, by its words, with what the board and git must show for it to be right."""
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any, Protocol

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import INTEGRATED_BRANCH
from tests.modules.runs.application.wired import git

OUT = ("canceled", "archived")
FINISHED = ("done", "merged")
CARD = r"([0-9a-f-]{36})"


class Board(Protocol):
    """What a condition may ask: `cards` maps each card's id to its node, its story's node and its milestone's name;
    `built_under` the id of the story each card was built under; `marker` answers the newest marker of a card's build and
    `markers` those in the files of a branch, each with its card's id in place of its name."""

    red: bool
    red_base: bool
    built_under: dict[str, str]

    def cards(self) -> dict[str, tuple[Any, Any, str]]: ...

    def stories(self) -> list[Any]: ...

    def marker(self, card: str) -> str | None: ...

    def build_of(self, card: str) -> set[str]: ...

    def exists(self, name: str) -> bool: ...

    def markers(self, name: str) -> set[str]: ...


@dataclass(frozen=True)
class End:
    """An end by its `words`, a pattern whose groups are handed to `right`, which says whether board and git make it so."""

    name: str
    words: str
    right: Callable[..., bool]


def _open(board: Board, card: str) -> bool:
    node = board.cards().get(card)
    return node is not None and node[0].status not in (*OUT, *FINISHED) and node[1].status not in OUT


def _after(board: Board, card: str, before: str) -> bool:
    """Whether `card` stands after `before`, over any number of `blocked_by` steps between cards of one story."""
    cards = board.cards()
    waiting, seen = [card], set[str]()
    while waiting:
        for each in cards[waiting.pop()][0].blocked_by:
            if each == before:
                return True
            if each in cards and each not in seen:
                seen.add(each)
                waiting.append(each)
    return False


def _worked(board: Board, card: str) -> bool:
    return card in board.built_under or board.cards()[card][0].status in FINISHED


def _open_before(board: Board, card: str, later: str) -> bool:
    return _open(board, card) and _after(board, later, card) and _worked(board, later)


def _moved(board: Board, card: str, *_: str) -> bool:
    node = board.cards().get(card)
    return node is not None and (node[2] != "M" or node[1].id != board.built_under.get(card))


def _not_on(board: Board, card: str, before: str) -> bool:
    """Whether the build of `card` does not hold the newest build of `before`."""
    marker = board.marker(before)
    return marker is None or marker not in board.build_of(card)


def _built_elsewhere(board: Board, card: str, base: str, before: str) -> bool:
    """Whether the build of `card` lacks the one of `before`, or the card whose branch `base` is stands before `card` no more, in
    play: a run knows of a card another run built only that `base` was its branch, not what stood under it."""
    return _not_on(board, card, before) or not any(
        base.endswith(each[:8]) and node[0].status not in OUT and _after(board, card, each) for each, node in board.cards().items()
    )


def _stands_on(board: Board, card: str, above: str) -> bool:
    return _open(board, card) and any(each.startswith(f"{card}.") for each in board.build_of(above))


def _foreign(board: Board, card: str, held: str, _base: str, planned: str, _again: str) -> bool:
    """Whether the branch `held` of the open card `card` exists and holds the work of another card that `planned`, the branch the
    board now puts it on, does not hold: built there again, the card would bring that work along."""
    if not _open(board, card) or not board.exists(held):
        return False
    under = board.markers(planned) if board.exists(planned) else set()
    return any(not each.startswith(f"{card}.") and each not in under for each in board.build_of(card))


def _lacks(board: Board, branch: str, _card: str, held: str) -> bool:
    if not board.exists(branch) or not board.exists(held):
        return False
    return git(REPO, "merge-base", held, branch).strip() != git(REPO, "rev-parse", held).strip()


def _apart(board: Board, first: str, second: str) -> bool:
    return first not in board.cards()[second][0].blocked_by


def _empty(board: Board, story: str) -> bool:
    return any(each.id == story and all(card.status in OUT for card in each.children) for each in board.stories())


def _waits_outside(board: Board, story: str) -> bool:
    inside = {each.id for each in board.stories()}
    return any(each.id == story and set(each.blocked_by) - inside for each in board.stories())


def _all_gone(board: Board, names: str) -> bool:
    return all(not board.exists(name) for name in names.split(", "))


def _other_plans(_board: Board, branch: str) -> bool:
    """Whether commits of `branch` carry another plan than its last one, or none."""
    plans = git(REPO, "log", "--no-merges", "--format=%(trailers:key=Plan-Hash,valueonly,separator=%x2C)", branch, "--not", "main")
    return len(set(plans.split("\n")[:-1])) > 1


ENDS = (
    End("open before built", rf"card {CARD} is open and stands before card {CARD}", _open_before),
    End("open under another story", rf"card {CARD} is open and card {CARD} of story", _stands_on),
    End("built work moved", rf"card {CARD}, which this run built under story {CARD}, is now under", _moved),
    End("base lacks the old one", rf"card {CARD}, which this run already built on branch (\S+), is open again; its branch was cut "
        r"from (\S+) and the board now puts it on (\S+), which does not hold ([^\s;]+);", _foreign),
    End("order changed", rf"card {CARD} was built on (\S+) and the board now puts it after card {CARD}", _built_elsewhere),
    End("order changed", rf"card {CARD}, which this run already started on branch \S+, was cut from \S+ and the board now puts it "
        rf"after card {CARD}", _not_on),
    End("side by side", rf"card {CARD} and card {CARD}, which the board now puts before it, were built side by side", _not_on),
    End("not on the card before", rf"branch (\S+) of done card {CARD}, which this run did not build, does not hold ([^\s,]+)", _lacks),
    End("branch gone", rf"card {CARD} is done, this run did not build it, and its branch (\S+) does not exist",
        lambda board, _card, branch: not board.exists(branch)),
    End("no chain", rf'subtasks "[^"]*" \({CARD}\) and "[^"]*" \({CARD}\) of story', _apart),
    End("empty story", rf'story "[^"]*" \({CARD}\) has no subtask', _empty),
    End("waits outside", rf"story {CARD}[^;]* is blocked by", _waits_outside),
    End("tip gone", r"story tip (.+?) does not exist in", _all_gone),
    End("tip gone", r"blocker tip (.+?) does not exist in", _all_gone),
    End("base gone", r"cannot cut \S+: (\S+) does not exist in", _all_gone),
)
"""The refusals and escalations that a person's next edit settles, not another run."""

ASIDE = (
    End("plans mixed", r"commits on (\S+) carry their Plan-Hash", _other_plans),
    End("shared branch", r"(\S+) holds only commits of other plans, and among them", _other_plans),
)
"""The escalations a person settles by setting the card's branch, the first group, aside: its work is kept, and the next run
builds the card anew."""

REDS = (
    End("red suite", r"the integrated branch failed its final verification", lambda board: board.red),
    End("red suite", rf"did not finish merging \S+ into {INTEGRATED_BRANCH}: phase 'verify'", lambda board: board.red),
    End("red base", r"into the merged base \S+: phase 'verify'", lambda board: board.red_base),
    End("red base", r"the merged base \S+ failed its verification", lambda board: board.red_base),
)
"""The escalations a green suite settles."""


def met(board: Board, text: str, ends: Iterable[End]) -> tuple[set[str], list[str]]:
    """The names of the `ends` whose words `text` has, and one line for each time board and git do not make it right."""
    names: set[str] = set()
    wrong: list[str] = []
    for end in ends:
        for found in re.finditer(end.words, text):
            names.add(end.name)
            if not end.right(board, *found.groups()):
                wrong.append(f"{end.name}, which board and git do not show: {found[0]}")
    return names, wrong
