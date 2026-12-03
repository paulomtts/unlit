from collections.abc import Sequence
from pathlib import Path

from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd


class FakeAgentLauncher:
    """Answers scripted ends and lands scripted result texts in `files`, launch by launch; the last of each repeats.

    Each launch records `(dispatch, mode, stdout_path)` in `calls` and the brief at `dispatch.prompt_path` in
    `prompts`, stores a log line at `stdout_path` and the result text (when not `None`) at `dispatch.result_path`
    straight into `files.files`, never through a port call, then answers its end or raises it.
    """

    def __init__(
        self,
        files: FakeDispatchFiles,
        results: Sequence[str | None],
        ends: Sequence[ProcessEnd | BaseException],
        names: HarnessNames | None = None,
    ) -> None:
        self.files = files
        self.results = list(results)
        self.ends = list(ends)
        self.names = HarnessNames(frozenset({"fake"}), "fake") if names is None else names
        self.calls: list[tuple[Dispatch, str, Path]] = []
        self.prompts: list[str] = []

    def harnesses(self) -> HarnessNames:
        return self.names

    def launch(self, dispatch: Dispatch, *, mode: str, stdout_path: Path) -> ProcessEnd:
        index = len(self.calls)
        self.calls.append((dispatch, mode, stdout_path))
        brief = self.files.files.get(dispatch.prompt_path)
        self.prompts.append(brief.decode("utf-8") if isinstance(brief, bytes) else "")
        self.files.files[stdout_path] = b"fake harness ran\n"
        result = self.results[min(index, len(self.results) - 1)]
        if result is not None:
            self.files.files[dispatch.result_path] = result.encode("utf-8")
        end = self.ends[min(index, len(self.ends) - 1)]
        if isinstance(end, BaseException):
            raise end
        return end
