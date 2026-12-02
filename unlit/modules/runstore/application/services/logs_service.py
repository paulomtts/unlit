from pathlib import Path

from unlit.modules.runstore.application.logic.logs import (
    agent_selection,
    artifact_paths,
    find_subtask,
    logs_payload,
    select_attempt,
    select_step_attempt,
    step_selection,
)
from unlit.modules.runstore.application.ports.attempt_files import AttemptFiles
from unlit.modules.runstore.application.ports.logs_reader import LogsReader
from unlit.modules.runstore.application.ports.repo_folders import RepoFolders
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.domain.errors import UnknownCardError, UnknownRunError
from unlit.modules.runstore.domain.logs_selection import LogsSelection


class LogsService(RepoFolderService[LogsReader]):
    def __init__(self, reader: LogsReader, files: AttemptFiles, folders: RepoFolders) -> None:
        super().__init__(reader, folders)
        self._files = files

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
