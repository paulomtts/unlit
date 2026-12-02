from collections.abc import Iterator
from pathlib import Path

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    attempt_end_status,
    find_subtask,
    log_chunk,
    logs_hello,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_end_status,
    step_selection,
    utf8_complete_length,
)
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.domain.errors import CliError, UnknownCardError, UnknownPhaseError, UnknownRunError
from unlit.modules.runstore.domain.logs_selection import LogsSelection


class LogsService(RepoFolderService[LogsReader]):
    def __init__(self, reader: LogsReader, files: AttemptFiles, folders: RepoFolders, polls: Polls) -> None:
        super().__init__(reader, folders)
        self._files = files
        self._polls = polls

    def show(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> dict[str, object]:
        """The `logs` payload of the selected attempt, each artifact's text read after the run database read is over.

        `repo_dir` is located first; `RepoDirError` when it is no folder, before anything is read. Then the run of that
        project (`UnknownRunError` when absent), its card (`UnknownCardError`), and the attempt: a `phase` naming a
        deterministic phase is answered from its `<phase>.N` folders on disk, any other choice from the attempt rows
        (`UnknownPhaseError`, `UnknownAttemptError`). Writes nothing.
        """
        selection = self._select(run_id, card, phase, attempt, repo_dir)
        texts = {name: None if path is None else self._files.read_text(path) for name, path in artifact_paths(selection).items()}
        return logs_payload(selection, texts)

    def follow(
        self, run_id: str, card: str, phase: str | None, attempt: int | None, since_offset: int, repo_dir: Path
    ) -> tuple[dict[str, object], Iterator[dict[str, object]]]:
        """The hello line and the stream of the selected attempt's stdout from byte `since_offset`.

        Refused, in this order: `CliError` for a negative `since_offset`, before `repo_dir` is located; `show`'s
        refusals; `CliError` when the attempt recorded no stdout path. Nothing of the stream runs until it is iterated.
        Each round of the stream looks the attempt's end status up afresh before it reads (the folder, the run, the card,
        the phase and the attempt must all still be there, or their error ends the stream), then reads from its byte
        cursor: complete characters are yielded as one chunk; an attempt over drains with no wait, then yields a held-back
        partial character as one chunk, then `{event: end, status}`; an attempt still running waits for the next poll,
        and the stream stops with no `end` line once `Polls.wait` says so.
        """
        if since_offset < 0:
            raise CliError(f"--since-offset must be 0 or more, got {since_offset}")
        selection = self._select(run_id, card, phase, attempt, repo_dir)
        path = selection.stdout_path
        if path is None:
            raise CliError(
                f"attempt {selection.attempt} of phase {selection.phase!r} of card {selection.card!r} recorded no stdout"
                " path, so there is no file to follow"
            )
        return logs_hello(path, since_offset), self._stream(selection, path, since_offset, repo_dir)

    def _select(self, run_id: str, card: str, phase: str | None, attempt: int | None, repo_dir: Path) -> LogsSelection:
        root = self._root(repo_dir)
        tree = self._reader.run_tree(run_id, root)
        if tree is None:
            raise UnknownRunError(run_id, root)
        found = find_subtask(tree, card)
        if found is None:
            raise UnknownCardError(f"card {card!r} is not in run {run_id!r} (`unlit status {run_id}` lists the cards that are)")
        story, subtask = found
        step = next((item for item in subtask["phases"] if item["name"] == phase and item["kind"] == "deterministic"), None)
        if step is not None:
            steps = self._files.step_attempts(run_id, card, step["name"])
            n = select_step_attempt(subtask, step, sorted(steps), attempt)
            return step_selection(run_id, story, subtask, step, n, steps[n])
        chosen_phase, chosen_attempt = select_attempt(subtask, phase, attempt)
        return agent_selection(run_id, story, subtask, chosen_phase, chosen_attempt)

    def _stream(self, selection: LogsSelection, path: Path, offset: int, repo_dir: Path) -> Iterator[dict[str, object]]:
        cursor = offset
        while True:
            ended = self._end_status(selection, repo_dir)
            data = self._files.read_bytes(path, cursor)
            complete = utf8_complete_length(data)
            if complete:
                yield log_chunk(cursor, data[:complete])
                cursor += complete
                if ended is not None:
                    continue
            if ended is not None:
                if data:
                    yield log_chunk(cursor, data)
                yield {"event": "end", "status": ended}
                return
            if not self._polls.wait():
                return

    def _end_status(self, selection: LogsSelection, repo_dir: Path) -> str | None:
        root = self._root(repo_dir)
        tree = self._reader.run_tree(selection.run_id, root)
        if tree is None:
            raise UnknownRunError(selection.run_id, root, gone=True)
        found = find_subtask(tree, selection.card)
        if found is None:
            raise UnknownCardError(f"card {selection.card!r} is not in run {selection.run_id!r} any more")
        _, subtask = found
        phase = next((item for item in subtask["phases"] if item["name"] == selection.phase), None)
        if phase is None:
            raise UnknownPhaseError(f"card {selection.card!r} has no phase {selection.phase!r} any more")
        if selection.deterministic:
            steps = self._files.step_attempts(selection.run_id, selection.card, selection.phase)
            return step_end_status(subtask, phase, selection.attempt, sorted(steps))
        return attempt_end_status(phase, selection.card, selection.attempt)
