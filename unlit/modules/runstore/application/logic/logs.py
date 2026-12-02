from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runstore.domain.errors import UnknownAttemptError, UnknownPhaseError
from unlit.modules.runstore.domain.logs_selection import LogsSelection
from unlit.modules.runstore.domain.store_layout import STDERR_LOG, STDOUT_LOG

Node = Mapping[str, Any]
"""A run, story, subtask, phase or attempt of a run's `model_dump()` tree."""


def find_subtask(tree: Node, card: str) -> tuple[Node, Node] | None:
    """The first subtask whose `card_id` is `card`, in tree order (stories, then their subtasks), with its story; `None`
    when no subtask has it."""
    for story in tree["stories"]:
        for subtask in story["subtasks"]:
            if subtask["card_id"] == card:
                return story, subtask
    return None


def _numbers(recorded: Sequence[int]) -> str:
    return ", ".join(str(n) for n in recorded) or "none"


def _no_attempt_yet(phase: Node, card: str) -> UnknownAttemptError:
    return UnknownAttemptError(f"phase {phase['name']!r} of card {card!r} has no recorded attempt yet")


def _no_such_attempt(phase: Node, card: str, attempt: int, recorded: Sequence[int]) -> UnknownAttemptError:
    return UnknownAttemptError(
        f"phase {phase['name']!r} of card {card!r} has no attempt {attempt}; recorded attempts: {_numbers(recorded)}"
    )


def select_attempt(subtask: Node, phase: str | None, attempt: int | None) -> tuple[Node, Node]:
    """The phase and attempt `logs` reports on for an agent phase.

    With no `phase`, the last phase in order that has attempts, else `UnknownAttemptError`; with one, the first phase of
    that name, else `UnknownPhaseError` naming the phases there are. With no `attempt`, the attempt with the highest
    `n` (not the last in the list), else `UnknownAttemptError`; with one, the attempt of that `n`, else
    `UnknownAttemptError` naming the attempts there are, in list order.
    """
    card = subtask["card_id"]
    if phase is None:
        chosen = next((item for item in reversed(subtask["phases"]) if item["attempts"]), None)
        if chosen is None:
            raise UnknownAttemptError(f"no attempt has been recorded for card {card!r} yet (`unlit status` shows which phases exist)")
    else:
        chosen = next((item for item in subtask["phases"] if item["name"] == phase), None)
        if chosen is None:
            names = ", ".join(item["name"] for item in subtask["phases"]) or "none"
            raise UnknownPhaseError(f"card {card!r} has no phase {phase!r}; recorded phases: {names}")
    if attempt is None:
        if not chosen["attempts"]:
            raise _no_attempt_yet(chosen, card)
        return chosen, max(chosen["attempts"], key=lambda item: item["n"])
    for candidate in chosen["attempts"]:
        if candidate["n"] == attempt:
            return chosen, candidate
    raise _no_such_attempt(chosen, card, attempt, [item["n"] for item in chosen["attempts"]])


def select_step_attempt(subtask: Node, phase: Node, recorded: Sequence[int], attempt: int | None) -> int:
    """The `<phase>.N` number `logs` reports on for a deterministic phase whose attempts on disk are `recorded`: the
    highest with no `attempt`, else `attempt` when recorded; `UnknownAttemptError` otherwise, worded as
    `select_attempt`'s."""
    card = subtask["card_id"]
    if attempt is None:
        if not recorded:
            raise _no_attempt_yet(phase, card)
        return max(recorded)
    if attempt in recorded:
        return attempt
    raise _no_such_attempt(phase, card, attempt, recorded)


def agent_selection(run_id: str, story: Node, subtask: Node, phase: Node, attempt: Node) -> LogsSelection:
    """The selection of an agent phase's attempt row: its `n`, `status`, `exit_code` and three paths; no stderr path."""
    return LogsSelection(
        run_id=run_id,
        story_id=story["card_id"],
        card=subtask["card_id"],
        phase=phase["name"],
        deterministic=False,
        attempt=attempt["n"],
        status=attempt["status"],
        exit_code=attempt["exit_code"],
        prompt_path=attempt["prompt_path"],
        result_path=attempt["result_path"],
        stdout_path=attempt["stdout_path"],
        stderr_path=None,
    )


def step_selection(run_id: str, story: Node, subtask: Node, phase: Node, n: int, folder: Path) -> LogsSelection:
    """The selection of a deterministic phase's attempt `n` in `folder`: no status, exit code, prompt or result; the
    folder's `stdout.log` and `stderr.log`."""
    return LogsSelection(
        run_id=run_id,
        story_id=story["card_id"],
        card=subtask["card_id"],
        phase=phase["name"],
        deterministic=True,
        attempt=n,
        status=None,
        exit_code=None,
        prompt_path=None,
        result_path=None,
        stdout_path=folder / STDOUT_LOG,
        stderr_path=folder / STDERR_LOG,
    )


def step_end_status(subtask: Node, phase: Node, n: int, recorded: Sequence[int]) -> str | None:
    """How deterministic attempt `n` ended, or `None` while it runs: `UnknownAttemptError` when `n` is not in `recorded`;
    `gate_failed` when a higher number is recorded; `None` while the phase is `pending` or `started`; `ok` when it is
    `done`; `gate_failed` for any other status."""
    if n not in recorded:
        raise UnknownAttemptError(
            f"phase {phase['name']!r} of card {subtask['card_id']!r} has no attempt {n} any more;"
            f" recorded attempts: {_numbers(recorded)}"
        )
    if max(recorded) > n:
        return "gate_failed"
    if phase["status"] in ("pending", "started"):
        return None
    return "ok" if phase["status"] == "done" else "gate_failed"


def attempt_end_status(phase: Node, card: str, n: int) -> str | None:
    """How agent attempt `n` of `phase` ended, or `None` while it is `started`; `UnknownAttemptError` when the phase has
    no attempt `n` any more. Keyed by `n`, never by the latest attempt."""
    row = next((item for item in phase["attempts"] if item["n"] == n), None)
    if row is None:
        raise UnknownAttemptError(f"phase {phase['name']!r} of card {card!r} has no attempt {n} any more")
    return None if row["status"] == "started" else row["status"]


def artifact_paths(selection: LogsSelection) -> dict[str, Path | None]:
    """The selection's four artifacts by name, in payload order: `prompt`, `result`, `stdout`, `stderr`."""
    return {
        "prompt": selection.prompt_path,
        "result": selection.result_path,
        "stdout": selection.stdout_path,
        "stderr": selection.stderr_path,
    }


def logs_payload(selection: LogsSelection, texts: Mapping[str, str | None]) -> dict[str, object]:
    """`logs`' payload: what was selected, and each artifact as `{path, present, text}`. `texts` maps an artifact's name
    to the text read for it; a name it lacks, or whose path is `None`, is absent. Paths stay `Path`s; the result is text,
    never parsed."""
    artifacts: dict[str, object] = {}
    for name, path in artifact_paths(selection).items():
        text = None if path is None else texts.get(name)
        artifacts[name] = {"path": path, "present": text is not None, "text": text}
    return {
        "run_id": selection.run_id,
        "story_id": selection.story_id,
        "card": selection.card,
        "phase": selection.phase,
        "attempt": selection.attempt,
        "status": selection.status,
        "exit_code": selection.exit_code,
        "artifacts": artifacts,
    }


def utf8_complete_length(data: bytes) -> int:
    """How many leading bytes of `data` end on a UTF-8 character boundary. Only a trailing sequence whose lead byte is
    valid and whose continuation bytes have not all arrived is held back (at most 3 bytes); a stray continuation byte or
    an invalid lead byte counts as complete."""
    end = len(data)
    for index in range(end - 1, max(end - 4, 0) - 1, -1):
        byte = data[index]
        if byte & 0xC0 == 0x80:
            continue
        if byte < 0x80:
            return end
        if 0xC2 <= byte <= 0xDF:
            needed = 2
        elif 0xE0 <= byte <= 0xEF:
            needed = 3
        elif 0xF0 <= byte <= 0xF4:
            needed = 4
        else:
            return end
        return index if end - index < needed else end
    return end


def logs_hello(path: Path, offset: int) -> dict[str, object]:
    """The first line of `logs --follow`: the followed file and the byte offset it starts at, under `schema` 1."""
    return {"event": "logs", "schema": 1, "path": str(path), "offset": offset}


def log_chunk(offset: int, data: bytes) -> dict[str, object]:
    """One stream line: `data` decoded as UTF-8 with invalid bytes replaced, at the raw byte `offset` it was read from."""
    return {"offset": offset, "text": data.decode("utf-8", errors="replace")}
