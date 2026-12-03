from pathlib import Path

from unlit.modules.workflow.application.logic.dispatch import exit_verdict
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.domain.dispatch import ProcessEnd, ResultModel, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt


class AttemptService:
    """One attempt's files: its number, its prompt, and the verdict on how it ended."""

    def __init__(self, files: DispatchFiles) -> None:
        self._files = files

    def next_attempt(self, card_folder: Path, phase: str) -> int:
        """One more than the number of folders `<phase>.1`, `<phase>.2`, ... that exist in a row in `card_folder`.

        A gap, or something at `<phase>.N` that is not a folder, stops the count. Numbers are per phase. Creates nothing.
        """
        count = 0
        while self._files.is_folder(card_folder / f"{phase}.{count + 1}"):
            count += 1
        return count + 1

    def write_prompt(self, rendered: RenderedPrompt, attempt_dir: Path) -> Path:
        """Write `rendered.text` as UTF-8 to `prompt.txt` in `attempt_dir`, replacing an earlier file, and return its path.

        Any `OSError`, a missing `attempt_dir` included (it is not created), raises `EngineError` naming the rendered
        phase, the path and the error, from that `OSError`.
        """
        path = attempt_dir / "prompt.txt"
        try:
            self._files.write_text(path, rendered.text)
        except OSError as error:
            raise EngineError(
                f"cannot write the prompt to {path}: {type(error).__name__}: {error}",
                phase=rendered.phase,
            ) from error
        return path

    def read_result(self, result_path: Path | None, model: type[ResultModel] | None) -> Verdict:
        """The verdict on the result file at `result_path`, judged by `model`.

        With no model it is `ok` and nothing is looked at. With no file there (`None`, missing, or not a regular file)
        it is `harness_error`. A file that is not UTF-8 or cannot be read is `schema_invalid` naming why; otherwise its
        text is judged by `Verdict.of_result_text`.
        """
        if model is None:
            return Verdict("ok")
        if result_path is None or not self._files.is_file(result_path):
            return Verdict("harness_error", detail=f"the harness wrote no result file at {result_path}")
        try:
            text = self._files.read_text(result_path)
        except UnicodeDecodeError as error:
            return Verdict("schema_invalid", detail=f"{result_path} is not valid UTF-8 text: {error}")
        except OSError as error:
            return Verdict("schema_invalid", detail=f"{result_path} cannot be read: {type(error).__name__}: {error}")
        return Verdict.of_result_text(result_path, text, model)

    def classify(self, end: ProcessEnd, result_path: Path | None, model: type[ResultModel] | None) -> Verdict:
        """How one attempt ended: `exit_verdict(end)` when the process's end decides, and then nothing is read;
        otherwise `read_result(result_path, model)`. A verdict of `ok` means the result file is good; gates may still
        fail it."""
        verdict = exit_verdict(end)
        if verdict is not None:
            return verdict
        return self.read_result(result_path, model)

    def open_attempt(self, card_folder: Path, phase: str) -> tuple[int, Path]:
        """Number the next attempt of `phase` in `card_folder` (as `next_attempt`) and make its folder,
        `<card_folder>/<phase>.<n>`, with any missing parent; return `(n, folder)`.

        Any `OSError` raises `EngineError` naming `phase`, the folder and the error, from that `OSError`.
        """
        n = self.next_attempt(card_folder, phase)
        folder = card_folder / f"{phase}.{n}"
        try:
            self._files.make_folder(folder)
        except OSError as error:
            raise EngineError(
                f"cannot make the attempt folder {folder}: {type(error).__name__}: {error}", phase=phase
            ) from error
        return n, folder
