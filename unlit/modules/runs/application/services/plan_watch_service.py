import threading
from collections.abc import Collection
from pathlib import Path

from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.pending_work import drifted, misplaced, vanished
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode


class PlanWatchService:
    """Answers, right before a card starts, whether the board still gives the plan in force.

    The measure is `milestone`, the node of the board's tree the plan was made from, exactly as the board gave it; only
    `replanned` changes it, and the watch compares the board read now with it, never with a plan's census. Construction
    reads nothing from the board and raises nothing. A card is settled, and its status and place never compared, when a
    pick took it and it is not still remaining, or when it is in `built`, the cards the plan reads finished and the
    board does not; but one that has vanished from the board is drift. Once `settle` is called the watch is settled for
    good: a pick no longer compares anything and reads only the named card's own presence and status in the held node's
    tree. Safe to call from several threads: one lock is held
    around every read and write of the watch's state and around the board read of a pick, so two picks never interleave
    and `taken` never loses an id.
    """

    def __init__(self, board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ()) -> None:
        self._board = board
        self._root = root
        self._lock = threading.Lock()
        self._milestone = milestone
        self._built = frozenset(built)
        self._remaining: frozenset[str] = frozenset()
        self._taken: set[str] = set()
        self._asked = False
        self._settled = False

    @property
    def asked(self) -> bool:
        """True from a pick that answered `False` for drift until the next `replanned` or `settle`; false at
        construction and always false once the watch is settled."""
        with self._lock:
            return self._asked

    @property
    def taken(self) -> frozenset[str]:
        """Every subtask id a pick ever took, since construction; it never shrinks, not even at `replanned`. A new
        frozenset each read, taken under the watch's lock, so it never shows half a pick."""
        with self._lock:
            return frozenset(self._taken)

    def settle(self) -> None:
        """From now on the watch is settled and `asked` is false, also when it was true. Nothing undoes it, `replanned`
        included; a second call changes nothing. Reads nothing from the board, raises nothing, and leaves `taken`, the
        measure, the built ids and the still remaining ids as they were."""
        with self._lock:
            self._settled = True
            self._asked = False

    def pick(self, subtask_id: str | None) -> bool:
        """Whether `subtask_id` may start.

        When the watch is settled: `None` answers `True` and reads nothing. Any other id reads the held node's tree once
        from the board at the watch's root and looks for the card of that id anywhere in it, the root included. It
        answers `False` when no card has that id, or when that card's own status is out of play (`canceled`,
        `archived`) or finished (`done`, `merged`), or the status of a card it is below, the held node left out, is out of
        play, in any case; such a `False` is not remembered: nothing is taken,
        nothing stops being remaining, and the next pick is judged on its own. Any other status answers `True`, taking
        the id and ending it as still remaining. Drift, cards at the wrong depth, whether the tree can be ordered, and
        the status of any card beside it are never looked at, and `asked` stays false. A `BoardError` of the read
        propagates unchanged, leaving `taken` as it was.

        When it is not settled: true when the board read now has not drifted from the held node. When `asked` is true
        it answers `False` and reads nothing. Otherwise it reads the held node's tree once from the board at the
        watch's root. It is drift when that tree cannot be ordered (a `CensusOrderError` of its
        flatten), when the pending work of both differs, settled cards left out (`drifted`), when the open cards
        below a subtask (`misplaced`) of the held node and of the tree read differ, or when a settled card of the held node
        is nowhere in the tree read, deleted or moved to another milestone (`vanished`). With no drift, a `subtask_id` that
        is not `None` is taken as given, unchecked, and stops being still remaining, so it is settled from then on; the
        answer is `True`. `None` takes and settles nothing. With drift the answer is `False`, `asked` becomes true,
        nothing is taken and nothing stops being remaining. Titles, descriptions, story statuses and a move between
        `todo` and `in_progress` are never drift. The held node is never replaced by the node read, so a change undone
        before the next pick is no drift. A `BoardError` of the read, or a `CensusOrderError` of the held node,
        propagates unchanged, leaving `asked` and `taken` as they were.
        """
        with self._lock:
            if self._settled:
                return self._settled_pick(subtask_id)
            if self._asked:
                return False
            now = self._board.tree(self._milestone.id, repo_dir=self._root)
            held = flatten_milestone(self._milestone)
            if self._drifted(held, now):
                self._asked = True
                return False
            if subtask_id is not None:
                self._taken.add(subtask_id)
                self._remaining = self._remaining - {subtask_id}
            return True

    def _settled_pick(self, subtask_id: str | None) -> bool:
        if subtask_id is None:
            return True
        path = _path_to(self._board.tree(self._milestone.id, repo_dir=self._root), subtask_id)
        if not path or is_finished(path[-1].status) or any(is_out_of_play(card.status) for card in path[1:] or path):
            return False
        self._taken.add(subtask_id)
        self._remaining = self._remaining - {subtask_id}
        return True

    def _drifted(self, held: Census, now: CardNode) -> bool:
        try:
            read = flatten_milestone(now)
        except CensusOrderError:
            return True
        settled = (self._taken - self._remaining) | self._built
        return (
            drifted(held, read, settled)
            or misplaced(self._milestone) != misplaced(now)
            or bool(vanished(self._milestone, now, settled))
        )

    def replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None:
        """From now on `milestone` is the measure, `built` the built cards and `remaining` exactly the still remaining
        ones, the ids the new plan will build: a taken card among them is compared again until a pick names it. The
        previous measure, built and remaining ids are dropped, not merged. `asked` becomes false; `taken` stays as it
        was; a settled watch stays settled. Reads nothing from the board and raises nothing."""
        with self._lock:
            self._milestone = milestone
            self._built = frozenset(built)
            self._remaining = frozenset(remaining)
            self._asked = False


def _path_to(node: CardNode, card_id: str) -> tuple[CardNode, ...]:
    if node.id == card_id:
        return (node,)
    return next(((node, *path) for child in node.children if (path := _path_to(child, card_id))), ())
