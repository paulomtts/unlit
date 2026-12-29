from collections.abc import Iterable
from typing import Any

from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import NODE_KINDS, JournalLine
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

_RETIRED_ATTEMPT_KEYS: frozenset[str] = frozenset({"tokens_in", "tokens_out", "cost"})
"""Attempt payload keys dropped before validation, whatever their values: journals written before usage tracking was
removed carry them on each `attempt_upsert` line, as null. A named allow-list: any other unknown key still fails, and
only attempt payloads are touched."""

_NodeKey = tuple[str | None, str | None, str | None, int | None]
"""(story, card, phase, attempt): one node of the run tree in `JournalLine`'s coordinates. The run is all `None`."""

_RUN_KEY: _NodeKey = (None, None, None, None)

_NODE_MODELS: dict[str, type[Run] | type[StoryRun] | type[SubtaskRun] | type[PhaseRun] | type[Attempt]] = {
    "run_upsert": Run,
    "story_upsert": StoryRun,
    "subtask_upsert": SubtaskRun,
    "phase_upsert": PhaseRun,
    "attempt_upsert": Attempt,
}
"""The record each event's payload validates as, exactly as `RunReplay.replay` reads it (an `attempt_upsert` payload
first sheds `_RETIRED_ATTEMPT_KEYS`)."""

_LEVELS: tuple[tuple[str, str], ...] = (
    ("stories", "card_id"),
    ("subtasks", "card_id"),
    ("phases", "name"),
    ("attempts", "n"),
)
"""Below the run, each level's child list and the field siblings are matched by. The identity value of a node at level
`i` fills slot `i` of its `_NodeKey`."""


def _current_attempt_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """`payload` without `_RETIRED_ATTEMPT_KEYS`, as a new dict; `payload` itself is never mutated."""
    return {key: value for key, value in payload.items() if key not in _RETIRED_ATTEMPT_KEYS}


def _upsert(items: list[Any], key: str, node: Any, children: str | None) -> Any:
    """Replace the sibling with the same `key` in place, keeping its `children`, or append `node`."""
    for index, existing in enumerate(items):
        if getattr(existing, key) == getattr(node, key):
            if children is not None:
                node = node.model_copy(update={children: getattr(existing, children)})
            items[index] = node
            return node
    items.append(node)
    return node


def _find(items: list[Any], key: str, value: str | None, what: str, seq: int) -> Any:
    """The item whose `key` is `value`, else `JournalError` naming line `seq` and the missing `what`."""
    for existing in items:
        if getattr(existing, key) == value:
            return existing
    raise JournalError(f"journal line {seq} names {what} {value!r}, which no earlier line created")


def _coords(key: _NodeKey) -> dict[str, str | int | None]:
    """`key` as the four-key coordinate dict of a `Mismatch`."""
    story, card, phase, attempt = key
    return {"story": story, "card": card, "phase": phase, "attempt": attempt}


def _child_key(key: _NodeKey, depth: int, value: Any) -> _NodeKey:
    """`key` with the child's identity `value` in the slot for level `depth`."""
    slots = list(key)
    slots[depth] = value
    return (slots[0], slots[1], slots[2], slots[3])


def _line_node(line: JournalLine, node: Any) -> _NodeKey:
    """The node a line describes, located the way `RunReplay.replay` places it: the envelope names its ancestors, the
    payload's identity field names it."""
    if line.event == "run_upsert":
        return _RUN_KEY
    if line.event == "story_upsert":
        return (node.card_id, None, None, None)
    if line.event == "subtask_upsert":
        return (line.story, node.card_id, None, None)
    if line.event == "phase_upsert":
        return (line.story, line.card, node.name, None)
    return (line.story, line.card, line.phase, node.n)


def _node_lines(lines: Iterable[JournalLine]) -> list[JournalLine]:
    return [line for line in lines if line.event in NODE_KINDS]


def _journaled_statuses(lines: list[JournalLine]) -> dict[_NodeKey, set[str]]:
    """Every status each node was ever journaled at, at any seq."""
    seen: dict[_NodeKey, set[str]] = {}
    for line in sorted(_node_lines(lines), key=lambda item: item.seq):
        payload = _current_attempt_payload(line.payload) if line.event == "attempt_upsert" else line.payload
        node: Any = _NODE_MODELS[line.event].model_validate(payload)
        seen.setdefault(_line_node(line, node), set()).add(node.status)
    return seen


def _walk(
    key: _NodeKey,
    depth: int,
    journal_node: Any,
    projection_node: Any,
    seen: dict[_NodeKey, set[str]],
    found: list[Mismatch],
) -> None:
    """Append to `found` the mismatches of one node both sides have, then of its children, in tree order.

    The node's own status mismatch comes first. A child only the journal has is one `stale` shape mismatch; a child only
    the projection has is one `foreign` shape mismatch, listed after the journal's children in the projection's order.
    Neither's descendants are reported.
    """
    if journal_node.status != projection_node.status:
        found.append(
            Mismatch(
                node=_coords(key),
                field="status",
                journal=journal_node.status,
                projection=projection_node.status,
                kind="stale" if projection_node.status in seen.get(key, set()) else "foreign",
            )
        )
    if depth == len(_LEVELS):
        return
    children, identity = _LEVELS[depth]
    theirs = {getattr(child, identity): child for child in getattr(projection_node, children)}
    journal_ids: set[Any] = set()
    for child in getattr(journal_node, children):
        value = getattr(child, identity)
        journal_ids.add(value)
        other = theirs.get(value)
        if other is None:
            found.append(
                Mismatch(
                    node=_coords(_child_key(key, depth, value)),
                    field=None,
                    journal=child.status,
                    projection=None,
                    kind="stale",
                )
            )
        else:
            _walk(_child_key(key, depth, value), depth + 1, child, other, seen, found)
    for child in getattr(projection_node, children):
        value = getattr(child, identity)
        if value not in journal_ids:
            found.append(
                Mismatch(
                    node=_coords(_child_key(key, depth, value)),
                    field=None,
                    journal=None,
                    projection=child.status,
                    kind="foreign",
                )
            )


class RunReplay:
    """Folds a run's journal lines back into its run tree, and compares that tree with the projection the database holds.

    Pure: neither method reads a file, the clock or the database, and neither mutates its arguments.
    """

    def replay(self, lines: Iterable[JournalLine]) -> Run:
        """Fold `lines`, in ascending `seq` order whatever order they come in, back into the run tree.

        A line whose event is not in `NODE_KINDS` is skipped before anything else: it never counts as a head, a node or
        an attempt.

        A `run_upsert` is the run, and a later one replaces it keeping its stories; a story, subtask or phase line
        replaces the sibling with the same `card_id` (or `name`) in place, keeping its children, or is appended; an
        attempt line replaces the attempt with the same `n` whole, or is appended. Raises `JournalError` when a line
        precedes the first `run_upsert`, when a line names a story, subtask or phase no earlier line created, and when
        there is no `run_upsert` at all. Nothing is defensive: a payload the run records refuse raises
        `pydantic.ValidationError` straight out. The one exception: an attempt payload first sheds `tokens_in`,
        `tokens_out` and `cost`, whatever their values; any other unknown key still raises.
        """
        run: Run | None = None

        for line in sorted(_node_lines(lines), key=lambda item: item.seq):
            if line.event == "run_upsert":
                fresh = Run.model_validate(line.payload)
                run = fresh if run is None else fresh.model_copy(update={"stories": run.stories})
                continue

            if run is None:
                raise JournalError(
                    f"journal line {line.seq} is a {line.event} but no run_upsert preceded it: the head of the journal"
                    " is missing"
                )

            if line.event == "story_upsert":
                _upsert(run.stories, "card_id", StoryRun.model_validate(line.payload), "subtasks")
                continue

            story = _find(run.stories, "card_id", line.story, "story", line.seq)

            if line.event == "subtask_upsert":
                _upsert(story.subtasks, "card_id", SubtaskRun.model_validate(line.payload), "phases")
                continue

            subtask = _find(story.subtasks, "card_id", line.card, "subtask", line.seq)

            if line.event == "phase_upsert":
                _upsert(subtask.phases, "name", PhaseRun.model_validate(line.payload), "attempts")
                continue

            phase = _find(subtask.phases, "name", line.phase, "phase", line.seq)
            _upsert(phase.attempts, "n", Attempt.model_validate(_current_attempt_payload(line.payload)), None)

        if run is None:
            raise JournalError("journal contains no run_upsert line")
        return run

    def diverging(self, lines: Iterable[JournalLine], projection: Run) -> list[Mismatch]:
        """Every place `projection` disagrees with the tree `lines` replay to, in tree-walk order; `[]` when they agree.

        `lines` is read once; a line whose event is not in `NODE_KINDS` is skipped. `replay`'s errors (`JournalError`,
        `pydantic.ValidationError`) propagate unchanged. Only `status` is compared, at every level, plus shape. Nodes
        are matched as `replay` matches them: the run by itself, a story by `card_id`, a subtask by its story and
        `card_id`, a phase by `name`, an attempt by `n`. A differing status is `stale` if any line ever recorded the
        projection's value for that node, else `foreign`; a child only the replayed tree has is one `stale` shape
        mismatch, a child only the projection has one `foreign` shape mismatch, and neither's descendants are
        reported. A node's own status mismatch comes before its children's, and the replayed tree's children before
        the projection-only ones.
        """
        lines = list(lines)
        journal = self.replay(lines)
        seen = _journaled_statuses(lines)
        found: list[Mismatch] = []
        _walk(_RUN_KEY, 0, journal, projection, seen, found)
        return found
