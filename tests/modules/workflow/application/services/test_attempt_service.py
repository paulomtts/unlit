from collections.abc import Iterable, Mapping
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.workflow.application.wired import wired
from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.domain.dispatch import ProcessEnd, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import SpecResult

CARD = DATA / "unlit" / "runs" / "r1" / "bf8e415b"
ATTEMPT = CARD / "explore.1"
RESULT = ATTEMPT / "result.json"
PROMPT = ATTEMPT / "prompt.txt"
LOG = ATTEMPT / "stdout.log"
TEXT = "# phase: explore\nrésumé — ✓\n"
VALID = b'{"path": "docs/spec.md", "note": null}'
VALID_OK = Verdict("ok", result={"path": "docs/spec.md", "note": None})
REFUSED_TEXT = '{"note": null}'
REFUSED_VERDICT = Verdict.of_result_text(RESULT, REFUSED_TEXT, SpecResult)
NO_FILE = Verdict("harness_error", detail=f"the harness wrote no result file at {RESULT}")
LIMIT = LimitHit("session", None, "You've hit your session limit")
CLEAN = ProcessEnd(0, False, 1.25, None)
TIMEOUT = ProcessEnd(None, True, 1.25, None)
EXIT_2 = ProcessEnd(2, False, 1.25, None)
TIMED_OUT = Verdict("harness_error", detail="the harness timed out and was killed after 1.2s", timed_out=True)
EXITED_2 = Verdict("harness_error", detail="the harness exited 2")
READ = [("is_file", RESULT), ("read_text", RESULT)]
LOOKED = [("is_file", RESULT)]


class Watched:
    """The real attempt files of the wired program, as the attempt service sees them: `calls` holds `(name, path)` of
    each `is_file` and `read_text` asked, `writes` the path of each `write_text` and `make_folder` asked; each is noted
    before the real call, so a call that raises is noted too."""

    def __init__(self, files: DispatchFiles) -> None:
        self.files = files
        self.calls: list[tuple[str, Path]] = []
        self.writes: list[Path] = []

    def is_folder(self, path: Path) -> bool:
        return self.files.is_folder(path)

    def is_file(self, path: Path) -> bool:
        self.calls.append(("is_file", path))
        return self.files.is_file(path)

    def read_text(self, path: Path) -> str:
        self.calls.append(("read_text", path))
        return self.files.read_text(path)

    def write_text(self, path: Path, text: str) -> None:
        self.writes.append(path)
        self.files.write_text(path, text)

    def make_folder(self, path: Path) -> None:
        self.writes.append(path)
        self.files.make_folder(path)


def on_disk(
    files: Mapping[Path, bytes] | None = None, folders: Iterable[Path] = (), refused: Iterable[Path] = ()
) -> Watched:
    """The real attempt files of a program wired over `files` and `folders`, each file of `refused` left with mode 000."""
    w = wired(files=files, folders=folders)
    for path in refused:
        path.chmod(0o000)
    return Watched(w.app.ports.workflow.dispatch_files)


def folders_now() -> list[Path]:
    """Every folder under the sandbox, sorted."""
    return sorted(path for path in SANDBOX.rglob("*") if path.is_dir())


@pytest.mark.parametrize("given, phase, then", [
    pytest.param({}, "explore", 1, id="the first attempt is numbered one"),
    pytest.param({"folders": [CARD / "explore.1", CARD / "explore.2"]}, "explore", 3,
                 id="existing attempts are never reused"),
    pytest.param({"folders": [CARD / "explore.1"]}, "implement", 1, id="numbers are per phase"),
    pytest.param({"folders": [CARD / "explore.1"]}, "explore", 2, id="one attempt existing is two"),
    pytest.param({"folders": [CARD / f"explore.{n}" for n in (1, 2, 3)]}, "explore", 4,
                 id="three attempts existing is four"),
    pytest.param({"folders": [CARD / "explore.1", CARD / "explore.3"]}, "explore", 2, id="a gap stops the count"),
    pytest.param({"files": {CARD / "explore.1": b""}}, "explore", 1, id="a plain file is not an attempt"),
])
def test_next_attempt(given, phase, then):
    files = on_disk(**given)
    assert (AttemptService(files).next_attempt(CARD, phase), files.writes) == (then, [])


@pytest.mark.parametrize("given", [
    pytest.param({"folders": [ATTEMPT]}, id="the prompt lands in the attempt folder as utf-8"),
    pytest.param({"folders": [ATTEMPT], "files": {PROMPT: b"from attempt 1\n"}}, id="an earlier prompt is replaced"),
])
def test_write_prompt(given):
    files = on_disk(**given)

    written = AttemptService(files).write_prompt(RenderedPrompt(phase="explore", text=TEXT), ATTEMPT)

    assert (written, PROMPT.read_bytes()) == (PROMPT, TEXT.encode("utf-8"))


@pytest.mark.parametrize("given, reason, cause", [
    pytest.param({}, f"cannot write the prompt to {PROMPT}: FileNotFoundError: [Errno 2] No such file or directory: "
                     f"'{PROMPT}'", FileNotFoundError, id="a missing folder is named and not created"),
    pytest.param({"folders": [ATTEMPT], "files": {PROMPT: b"from attempt 1\n"}, "refused": [PROMPT]},
                 f"cannot write the prompt to {PROMPT}: PermissionError: [Errno 13] Permission denied: '{PROMPT}'",
                 PermissionError, id="a refused write names its error class"),
])
def test_write_prompt_refuses(given, reason, cause):
    files = on_disk(**given)
    folders = folders_now()

    with pytest.raises(EngineError) as caught:
        AttemptService(files).write_prompt(RenderedPrompt(phase="explore", text=TEXT), ATTEMPT)

    assert (caught.value.phase, caught.value.reason, type(caught.value.__cause__), folders_now()) == (
        "explore", reason, cause, folders)


@pytest.mark.parametrize("given, result_path, model, then, calls", [
    pytest.param({"files": {RESULT: VALID}}, RESULT, None, Verdict("ok"), [],
                 id="no model is ok without touching the path"),
    pytest.param({}, None, None, Verdict("ok"), [], id="no model and no path is ok"),
    pytest.param({"folders": [ATTEMPT]}, RESULT, SpecResult, NO_FILE, LOOKED, id="a missing file is a harness error"),
    pytest.param({"folders": [ATTEMPT, RESULT]}, RESULT, SpecResult, NO_FILE, LOOKED,
                 id="a folder is not a result file"),
    pytest.param({}, None, SpecResult, Verdict("harness_error", detail="the harness wrote no result file at None"), [],
                 id="no path with a model is a harness error"),
    pytest.param({"files": {RESULT: b'{"path": "caf\xe9"}'}}, RESULT, SpecResult,
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid UTF-8 text: 'utf-8' codec can't decode byte "
                                                  "0xe9 in position 13: invalid continuation byte"),
                 READ, id="bytes that are not utf-8 are schema invalid"),
    pytest.param({"files": {RESULT: VALID}, "refused": [RESULT]}, RESULT, SpecResult,
                 Verdict("schema_invalid",
                         detail=f"{RESULT} cannot be read: PermissionError: [Errno 13] Permission denied: '{RESULT}'"),
                 READ, id="an unreadable file is schema invalid naming its error class"),
    pytest.param({"files": {RESULT: b"I could not produce JSON, sorry."}}, RESULT, SpecResult,
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
                 READ, id="text that is not json is schema invalid"),
    pytest.param({"files": {RESULT: REFUSED_TEXT.encode()}}, RESULT, SpecResult, REFUSED_VERDICT, READ,
                 id="json the model refuses is schema invalid"),
    pytest.param({"files": {RESULT: VALID}}, RESULT, SpecResult, VALID_OK, READ, id="a valid file is ok with its dump"),
])
def test_read_result(given, result_path, model, then, calls):
    files = on_disk(**given)
    assert (AttemptService(files).read_result(result_path, model), files.calls) == (then, calls)


@pytest.mark.parametrize("given, end, result_path, model, then, calls", [
    pytest.param({"files": {RESULT: VALID}}, CLEAN, RESULT, SpecResult, VALID_OK, READ,
                 id="a valid result after a clean exit is ok"),
    pytest.param({"files": {RESULT: VALID}}, TIMEOUT, RESULT, SpecResult, TIMED_OUT, [],
                 id="a timeout never reads the result"),
    pytest.param({"files": {RESULT: VALID}}, EXIT_2, RESULT, SpecResult, EXITED_2, [],
                 id="a non-zero exit never reads the result"),
    pytest.param({"files": {RESULT: VALID}}, ProcessEnd(1, False, 1.25, LIMIT), RESULT, SpecResult,
                 Verdict("harness_error", detail="the harness exited 1", limit=LIMIT), [],
                 id="a non-zero exit keeps its limit hit"),
    pytest.param({"files": {RESULT: VALID}}, ProcessEnd(0, False, 1.25, LIMIT), RESULT, SpecResult, VALID_OK, READ,
                 id="a clean exit with a limit is judged on the file"),
    pytest.param({}, CLEAN, None, None, Verdict("ok"), [], id="a result-less phase is ok with no result at all"),
    pytest.param({}, TIMEOUT, None, None, TIMED_OUT, [], id="a result-less phase judges a timeout on status alone"),
    pytest.param({}, EXIT_2, None, None, EXITED_2, [], id="a result-less phase judges exit 2 on status alone"),
    pytest.param({"files": {RESULT: b'{"wrote": "docs/spec.md"}'}}, CLEAN, RESULT, None, Verdict("ok"), [],
                 id="a result-less phase never reads a result file that is there"),
    pytest.param({}, CLEAN, RESULT, None, Verdict("ok"), [], id="a result-less phase with no file is ok"),
    pytest.param({"folders": [ATTEMPT]}, CLEAN, RESULT, SpecResult, NO_FILE, LOOKED,
                 id="a missing result after exit zero is a harness error"),
    pytest.param({"files": {RESULT: REFUSED_TEXT.encode(), LOG: VALID}}, CLEAN, RESULT, SpecResult, REFUSED_VERDICT, READ,
                 id="a good log does not rescue a bad result file"),
])
def test_classify(given, end, result_path, model, then, calls):
    files = on_disk(**given)
    assert (AttemptService(files).classify(end, result_path, model), files.calls) == (then, calls)


def test_classify_after_a_clean_exit_is_read_result():
    service = AttemptService(on_disk(files={RESULT: VALID}))

    assert service.classify(CLEAN, RESULT, SpecResult) == service.read_result(RESULT, SpecResult) == VALID_OK


@pytest.mark.parametrize("given, phase, then", [
    pytest.param({}, "explore", (1, CARD / "explore.1"), id="the first attempt makes phase dot one in the card folder"),
    pytest.param({"folders": [CARD / "explore.1"]}, "explore", (2, CARD / "explore.2"),
                 id="an existing attempt gives the next number"),
])
def test_open_attempt(given, phase, then):
    opened = AttemptService(on_disk(**given)).open_attempt(CARD, phase)

    assert (opened, then[1].is_dir(), CARD.is_dir()) == (then, True, True)


def test_open_attempt_refuses():
    files = on_disk(folders=[CARD])
    CARD.chmod(0o555)
    try:
        with pytest.raises(EngineError) as caught:
            AttemptService(files).open_attempt(CARD, "explore")
    finally:
        CARD.chmod(0o755)

    assert (caught.value.phase, caught.value.reason, type(caught.value.__cause__)) == (
        "explore", f"cannot make the attempt folder {ATTEMPT}: PermissionError: [Errno 13] Permission denied: '{ATTEMPT}'",
        PermissionError)
