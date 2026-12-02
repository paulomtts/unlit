from collections.abc import Iterable
from typing import Any

from unlit.modules.runs.contract import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.journal import JournalLine

_RETIRED_ATTEMPT_KEYS: frozenset[str] = frozenset({"tokens_in", "tokens_out", "cost"})
"""Attempt payload keys dropped before validation, whatever their values: journals written before usage tracking was
removed carry them on each `attempt_upsert` line, as null. A named allow-list: any other unknown key still fails, and
only attempt payloads are touched."""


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


class RunReplay:
    """Folds a run's journal lines back into its run tree.

    Pure: `replay` reads no file, clock or database, and mutates neither its argument nor any line's payload.
    """

    def replay(self, lines: Iterable[JournalLine]) -> Run:
        """Fold `lines`, in ascending `seq` order whatever order they come in, back into the run tree.

        A `run_upsert` is the run, and a later one replaces it keeping its stories; a story, subtask or phase line
        replaces the sibling with the same `card_id` (or `name`) in place, keeping its children, or is appended; an
        attempt line replaces the attempt with the same `n` whole, or is appended. Raises `JournalError` when a line
        precedes the first `run_upsert`, when a line names a story, subtask or phase no earlier line created, and when
        there is no `run_upsert` at all. Nothing is defensive: a payload the run records refuse raises
        `pydantic.ValidationError` straight out. The one exception: an attempt payload first sheds `tokens_in`,
        `tokens_out` and `cost`, whatever their values; any other unknown key still raises.
        """
        run: Run | None = None

        for line in sorted(lines, key=lambda item: item.seq):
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
