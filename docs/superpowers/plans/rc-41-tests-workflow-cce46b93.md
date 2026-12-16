# RC.41 tests(workflow): attempt_service, merge_gate_service, gate_evaluation run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `services/test_attempt_service.py`, `services/test_merge_gate_service.py` and `services/test_gate_evaluation.py` run `AttemptService`, `MergeGateService` and `GateEvaluationService` over the real adapters of a `wired(...)` program in the sandbox, with every test id kept.

**Architecture:** Each test builds a wired program (`tests/modules/workflow/application/wired.py`) that writes its `given` to real disk under `SANDBOX`, then builds the service from `w.app.ports.workflow.dispatch_files` / `w.app.ports.workflow.files` and the edge fake `w.fakes.git`. A refusal of the file system is a real one (mode `000` on a file, mode `0o555` on a folder). The two assertions that read what an own-code fake recorded (`FakeDispatchFiles.calls/.writes`, `FakeFiles.read`) become assertions on a small pass-through recorder over the real adapter (same pattern as `Watched` in `services/test_rollup.py`) or on what a real read of the disk gives.

**Tech Stack:** Python 3, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 41, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_attempt_service.py`, `services/test_merge_gate_service.py`, `services/test_gate_evaluation.py`.
- Deliverable: the files run the real code over `wired(...)`, ids kept or named under `Dropped:`; a fake or helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- The migration recipe, steps 1–9 (record ids, read, swap wiring, see each test fail for the right reason, move the assertions, inject failures at the edge or as a real sandbox condition, delete what nothing names, check, gates and commit).

### What the code says (code wins over the card)

- `test_gate_evaluation.py` uses no fake at all: it already runs `GateEvaluationService` as it is. It is checked (recipe steps 1, 4, 8) and left unchanged.
- `FakeDispatchFiles` keeps users after this card (`helpers.py`, `test_step_runner.py`, `test_checkpoint_service.py`, `test_agent_runner.py`, `fake_agent_launcher.py`, `ports/test_dispatch_files.py`): it is **not** deleted.
- `FakeFiles` keeps users after this card (`helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_integrate_service.py`, `test_integrate_replay.py`, `test_docs_commit_replay.py`, `test_check_service.py`, `declared_workflows.py`, `docs_commit_answers.py`): it is **not** deleted.
- `held(...)` in `services/integrate_answers.py` has `test_merge_gate_service.py` as its only user: it is deleted, with the `FakeFiles` and `Path` imports only it uses.
- A real refused read or write names its path: `"[Errno 13] Permission denied: '<path>'"` in place of the scripted `"[Errno 13] Permission denied"`. Three expected texts change accordingly (named in each task).
- `wired()` issues no git call while it builds (checked: `wired().fakes.git.calls == []`), so `w.fakes.git.calls` holds only the service's calls.
- No id is dropped.

## Global Constraints

- Tests run real code and fake only the edges (spec 4.1: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. Docstrings state the contract only.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under `Dropped:`.
- A row of `docs/project/engine-test-map/` that names a renamed or removed test is updated in the same card (none here: no id changes).
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited. Never loosen a guard, gate or test.
- Run `uv run xarch where <path>` before creating any file (no file is created in this card).
- No private name or personal path in code, tests or docs.
- A card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. **A refusal row that no longer reaches its path.** A mode-`000` file is still `is_file` (stat needs only the folder), so the read is reached and refused; if the refused file were the folder instead, `is_file` would answer `False` and the row would silently become "no result file". Pinned: the PermissionError row of `test_read_result` asserts `calls == READ` (both `is_file` and `read_text` asked).
2. **The recorder records only after the real call returns.** A raising `read_text`/`read_bytes` must still be recorded, or a refused-read row would show `LOOKED` and pass for the wrong reason. Pinned: `Watched.read_text` and `Reads.read_bytes` append *before* delegating, and the PermissionError row of `test_read_result` expects `READ`.
3. **A folder left at mode `0o555` leaking into later tests.** `fresh_sandbox()` moves the sandbox aside, but an unwritable folder blocks removing what is under it. Pinned: `test_open_attempt_refuses` restores `CARD` to `0o755` in `finally`.
4. **A file name that is not UTF-8 written to real disk.** `"\udcff.md"` must reach disk as the byte `0xff` and be read back by the same `Path`. Pinned: the row `a name that is not utf-8 is read by its real bytes` of `test_measure_merge` asserts `reads.read == [WT / "\udcff.md"]` and `marked_files == ["\udcff.md"]`.
5. **A failed prompt write that creates a folder.** `write_prompt` must not make `attempt_dir`. Pinned: `test_write_prompt_refuses` compares every folder under `SANDBOX` before and after.

---

### Task 1: `test_attempt_service.py` runs the real attempt files

**Files:**
- Modify: `tests/modules/workflow/application/services/test_attempt_service.py` (whole file, 165 lines)
- Read only: `unlit/modules/workflow/application/services/attempt_service.py`, `unlit/modules/workflow/adapters/local_dispatch_files.py`, `tests/modules/workflow/application/wired.py`, `tests/fakes/edges.py`

**Interfaces:**
- Consumes: `wired(files: Mapping[Path, bytes | str] | None = None, folders: Iterable[Path] = (), ...) -> Wired` from `tests.modules.workflow.application.wired`; `Wired.app.ports.workflow.dispatch_files: DispatchFiles` (real `LocalDispatchFiles`); `DATA: Path`, `SANDBOX: Path` from `tests.fakes.edges`.
- Produces: nothing other tasks use. Test-local names: `Watched(files: DispatchFiles)` with `.calls: list[tuple[str, Path]]` and `.writes: list[Path]`; `on_disk(files=None, folders=(), refused=()) -> Watched`; `folders_now() -> list[Path]`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_attempt_service.py > /tmp/before-attempt.txt; wc -l /tmp/before-attempt.txt`
Expected: 37 ids (7 + 2 + 2 + 10 + 12 + 1 + 2 + 1), then a blank line and `37 tests collected`.

- [ ] **Step 2: Read**

Read `tests/modules/workflow/application/services/test_attempt_service.py` and `unlit/modules/workflow/adapters/local_dispatch_files.py`. The file reaches one fake, `FakeDispatchFiles`. Its `given` means: `folders` are folders on disk, `files` are files with those bytes, a `PermissionError` value is a file (or, for `open_attempt`, a folder) the process may not touch. Assertions on a fake: `files.writes` (`test_next_attempt`), `files.files[PROMPT]` (`test_write_prompt`), `files.folders` (`test_write_prompt_refuses`, `test_open_attempt`), `files.calls` (`test_read_result`, `test_classify`). Run `uv run xarch where tests/modules/workflow/application/services/test_attempt_service.py` and confirm it may import `tests/fakes/`, `tests/modules/workflow/` and the module's `application/ports/`.

- [ ] **Step 3: Swap the wiring — replace the whole file with this**

```python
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
```

Notes for the engineer:
- `CARD` moves from `/data/unlit/runs/r1/bf8e415b` to `DATA / "unlit/runs/r1/bf8e415b"` because `wired()` refuses any path outside `SANDBOX`.
- `test_open_attempt_refuses` was `FakeDispatchFiles(files={ATTEMPT: PermissionError})`; the real condition is `CARD` existing with mode `0o555`, so `mkdir(ATTEMPT)` is refused by the kernel.
- The original had two blank lines plus two more before `test_open_attempt` (4 blank lines): the new file uses the normal two.

- [ ] **Step 4: Run the file and see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_attempt_service.py`
Expected: `37 passed`.

- [ ] **Step 5: See each test fail for the right reason (then put every expectation back)**

Make each flip below on its own, run the named test, read the failure, revert:

1. `test_next_attempt[a gap stops the count]`: change `2` to `3`. Expected FAIL: `assert (2, []) == (3, [])`.
2. `test_write_prompt[an earlier prompt is replaced]`: change the assertion's `TEXT.encode("utf-8")` to `b"from attempt 1\n"`. Expected FAIL showing the real file holds `TEXT`'s bytes.
3. `test_write_prompt_refuses[a refused write names its error class]`: change `PermissionError` (the `cause`) to `FileNotFoundError`. Expected FAIL showing `PermissionError` and the real reason ending `Permission denied: '<sandbox>/.../prompt.txt'`.
4. `test_read_result[an unreadable file is schema invalid naming its error class]`: change `READ` to `LOOKED`. Expected FAIL showing `[('is_file', ...), ('read_text', ...)]` — proves the mode-000 file is seen as a file and its read refused.
5. `test_read_result[a folder is not a result file]`: change `NO_FILE` to `VALID_OK`. Expected FAIL showing `harness_error ... no result file`.
6. `test_classify[a timeout never reads the result]`: change `[]` to `READ`. Expected FAIL showing `[]` calls and `TIMED_OUT`.
7. `test_classify_after_a_clean_exit_is_read_result`: change `VALID_OK` to `NO_FILE`. Expected FAIL.
8. `test_open_attempt[the first attempt makes phase dot one in the card folder]`: change `(then, True, True)` to `(then, False, True)`. Expected FAIL showing the real folder exists.
9. `test_open_attempt_refuses`: change `PermissionError` (last element) to `FileExistsError`. Expected FAIL showing `PermissionError`.

Run each with: `timeout 300 uv run pytest -q "tests/modules/workflow/application/services/test_attempt_service.py::<test>[<id>]"`.
After all flips: `git diff --stat` shows only the Step 3 rewrite (re-run Step 4: `37 passed`).

- [ ] **Step 6: Check ids and speed**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_attempt_service.py > /tmp/after-attempt.txt
diff /tmp/before-attempt.txt /tmp/after-attempt.txt
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_attempt_service.py
```
Expected: `diff` prints nothing; no test over 1 s (name any that is in the report).

- [ ] **Step 7: Delete what nothing names**

Run: `grep -rlw FakeDispatchFiles tests`
Expected: still lists `tests/modules/workflow/application/helpers.py`, `services/test_step_runner.py`, `services/test_checkpoint_service.py`, `services/test_agent_runner.py` (and the fake, its port test, `fake_agent_launcher.py`, `test_fakes_are_edges.py`). So `FakeDispatchFiles`, `tests/fakes/fake_dispatch_files.py`, `ports/test_dispatch_files.py` and its `LEGACY_WORKFLOW` entry all stay.

- [ ] **Step 8: Gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/services/test_attempt_service.py
git commit -m "tests(workflow): attempt_service runs the real code" -m "test_attempt_service runs AttemptService over the real attempt files of a wired program in the sandbox; the given folders and files are written by wired(files=..., folders=...). A refused read or write is the file's mode 000; a refused attempt folder is the card folder's mode 0o555. The assertions on FakeDispatchFiles.calls and .writes became assertions on Watched, a pass-through over the real port that notes each call before it is made; .files and .folders became reads of the disk.

Code wins: the card folder lives under the sandbox's data folder in place of /data; a refused read or write names its path, \"[Errno 13] Permission denied: '<path>'\", in place of the scripted \"[Errno 13] Permission denied\".
FakeDispatchFiles keeps users outside this card, so it is not deleted. No id is dropped.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: `test_merge_gate_service.py` runs the real files; `test_gate_evaluation.py` checked

**Files:**
- Modify: `tests/modules/workflow/application/services/test_merge_gate_service.py` (whole file, 174 lines)
- Modify: `tests/modules/workflow/application/services/integrate_answers.py:6,8,185-187` (delete `held`, and the `Path` and `FakeFiles` imports only it uses)
- Check only: `tests/modules/workflow/application/services/test_gate_evaluation.py` (no change)

**Interfaces:**
- Consumes: `wired(git: Mapping[tuple[str, ...], Answer | Sequence[Answer]] | None = None, files: Mapping[Path, bytes | str] | None = None, ...) -> Wired` and `WT: Path` (`REPO / ".claude/worktrees/m1/task-9"`) from `tests.modules.workflow.application.wired`; `Wired.fakes.git: FakeGitPort` (`.calls: list[list[str]]`); `Wired.app.ports.workflow.files: Files` (real `DiskFiles`); from `integrate_answers`: `IN_PROGRESS_DETAIL, MARKED, PLAIN, RESOLVED, absent, diff_merge, finished, finished_calls, first_parent, in_progress, in_progress_calls, merge_head, nul, status` — every builder takes the worktree as its first argument `worktree: str`.
- Produces: `integrate_answers.held` no longer exists (no other user: `grep -rn "held(" tests/modules/workflow` shows only this file).

- [ ] **Step 1: Record the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_merge_gate_service.py tests/modules/workflow/application/services/test_gate_evaluation.py > /tmp/before-gate.txt
grep -c "::" /tmp/before-gate.txt
```
Expected: 55 (merge gate: 13 + 9 + 6 + 9 + 1 + 1 = 39; gate evaluation: 12 + 1 + 1 + 1 + 1 = 16). The collected list is the record.

- [ ] **Step 2: Read**

Read `test_merge_gate_service.py`, `integrate_answers.py:119-187` and `unlit/modules/workflow/application/services/merge_gate_service.py`. The file reaches `FakeGitPort` (an edge: stays) and `FakeFiles` through `held(...)` and directly in the last test. `held(files)` means: each name is a file of that body under the worktree. `FakeFiles(refused={path: PermissionError})` means the file exists and cannot be read. Assertions on an own-code fake: `fake.read` in `test_measure_merge`. `test_gate_evaluation.py` imports no fake: `grep -n "fake\|Fake" tests/modules/workflow/application/services/test_gate_evaluation.py` prints nothing.

- [ ] **Step 3: Swap the wiring — replace the whole of `test_merge_gate_service.py` with this**

```python
from pathlib import Path

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.integrate_answers import (
    IN_PROGRESS_DETAIL,
    MARKED,
    PLAIN,
    RESOLVED,
    absent,
    diff_merge,
    finished,
    finished_calls,
    first_parent,
    in_progress,
    in_progress_calls,
    merge_head,
    nul,
    status,
)
from tests.modules.workflow.application.wired import WT, wired
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.phases import Step

W = str(WT)
BINARY = b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n"
UNDERLINED = "Title\n=======\n\nBody.\n"
READ_ONLY = ("rev-parse", "status", "diff")


class Reads:
    """The real files of the wired program, as the merge gate sees them: `read` holds the path of each `read_bytes`
    asked, noted before the real read, so a read that raises is noted too."""

    def __init__(self, files: Files) -> None:
        self.files = files
        self.read: list[Path] = []

    def is_file(self, path: Path) -> bool:
        return self.files.is_file(path)

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        return self.files.read_bytes(path)


def merge_gate(answers: dict[tuple[str, ...], object], files: dict[str, bytes | str]) -> tuple[MergeGateService, FakeGitPort, Reads]:
    """The merge gate of a program wired over the git `answers`, with each of `files` written under `WT` by its name,
    and the program's git fake and file reads."""
    w = wired(git=answers, files={WT / name: body for name, body in files.items()})
    reads = Reads(w.app.ports.workflow.files)
    return MergeGateService(w.fakes.git, reads), w.fakes.git, reads


def measured(in_progress_: bool, printed: str, marked: list[str]) -> dict[str, object]:
    return {"merge_in_progress": in_progress_, "status": printed, "marked_files": marked}


MEASURES = [
    pytest.param(in_progress(W), {"a.js": MARKED}, measured(True, "UU a.js\n", ["a.js"]), in_progress_calls(W), ["a.js"],
                 id="a merge left in progress reports MERGE_HEAD its status and the marked file"),
    pytest.param(finished(W), {"a.js": PLAIN}, measured(False, "", []), finished_calls(W), ["a.js"],
                 id="a finished merge reports nothing"),
    pytest.param(finished(W, diffed=nul("notes.md")), {"notes.md": MARKED}, measured(False, "", ["notes.md"]),
                 finished_calls(W), ["notes.md"], id="a touched file holding both markers is marked"),
    pytest.param(finished(W), {"a.js": PLAIN, "legacy.md": MARKED}, measured(False, "", []), finished_calls(W), ["a.js"],
                 id="markers in a file the merge did not touch are ignored"),
    pytest.param(finished(W, diffed=nul("my notes.md")), {"my notes.md": MARKED}, measured(False, "", ["my notes.md"]),
                 finished_calls(W), ["my notes.md"], id="an unusual name is read by its real name with a space"),
    pytest.param(finished(W, diffed=nul("café.md")), {"café.md": MARKED}, measured(False, "", ["café.md"]),
                 finished_calls(W), ["café.md"], id="an unusual name is read by its real name with an accent"),
    pytest.param(finished(W, diffed=nul('say "hi".md')), {'say "hi".md': MARKED}, measured(False, "", ['say "hi".md']),
                 finished_calls(W), ['say "hi".md'], id="an unusual name is read by its real name with a double quote"),
    pytest.param(finished(W, diffed=nul("\udcff.md")), {"\udcff.md": MARKED}, measured(False, "", ["\udcff.md"]),
                 finished_calls(W), ["\udcff.md"], id="a name that is not utf-8 is read by its real bytes"),
    pytest.param(finished(W, diffed=nul("blob.bin")), {"blob.bin": BINARY}, measured(False, "", ["blob.bin"]),
                 finished_calls(W), ["blob.bin"], id="a touched binary file is scanned as bytes"),
    pytest.param(finished(W, diffed=nul("b.js")), {"a.js": PLAIN}, measured(False, "", []), finished_calls(W), [],
                 id="a touched file that was deleted is skipped and never read"),
    pytest.param({**finished(W), first_parent(W): absent(first_parent(W))}, {"notes.md": MARKED}, measured(False, "", []),
                 [merge_head(W), status(W), first_parent(W)], [], id="a head with no parent touched nothing"),
    pytest.param(in_progress(W, printed="UU b.js\n", unmerged_names=nul("a.js", "b.js")), {"a.js": PLAIN, "b.js": MARKED},
                 measured(True, "UU b.js\n", ["b.js"]), in_progress_calls(W), ["a.js", "b.js"],
                 id="an unmerged path missing from the diff is still read"),
    pytest.param(finished(W, diffed=nul("sub")), {"sub/inner.md": MARKED}, measured(False, "", []), finished_calls(W), [],
                 id="a touched name that is a folder is skipped and never read"),
]

GATES = [
    pytest.param(finished(W), {"a.js": PLAIN}, RESOLVED, None, finished_calls(W), id="a finished merge passes"),
    pytest.param(in_progress(W), {"a.js": MARKED}, None, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(W),
                 id="a merge still in progress fails"),
    pytest.param(finished(W, printed="?? scratch.txt\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: ?? scratch.txt."}, finished_calls(W),
                 id="an untracked file fails a finished merge"),
    pytest.param(finished(W, printed=" M b.js\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: M b.js."}, finished_calls(W),
                 id="a modified file fails a finished merge"),
    pytest.param(finished(W), {"a.js": MARKED}, RESOLVED,
                 {"detail": "The merge is not complete. Conflict markers remain in: a.js."},
                 finished_calls(W), id="a committed resolution that kept the markers fails"),
    pytest.param(finished(W, diffed=nul("README.md")), {"README.md": UNDERLINED}, RESOLVED, None, finished_calls(W),
                 id="a touched file with only an underline passes"),
    pytest.param(in_progress(W), {"a.js": MARKED}, RESOLVED, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(W),
                 id="a resolver claiming resolved does not pass an unfinished merge"),
    pytest.param(finished(W), {"a.js": PLAIN, "legacy.md": MARKED}, RESOLVED, None, finished_calls(W),
                 id="markers in an untouched file are ignored"),
    pytest.param(in_progress(W, printed="UU a.js\n?? scratch.txt\n"), {"a.js": MARKED}, RESOLVED,
                 {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict "
                            "markers remain in: a.js. The working tree is not clean: UU a.js; ?? scratch.txt."},
                 in_progress_calls(W), id="every failure is named in order"),
]


@pytest.mark.parametrize("answers, files, then, calls, read", MEASURES)
def test_measure_merge(answers, files, then, calls, read):
    service, git, reads = merge_gate(answers, files)

    outcome = service.measure_merge(W)

    assert outcome == then
    assert list(outcome) == ["merge_in_progress", "status", "marked_files"]
    assert git.calls == [list(argv) for argv in calls]
    assert reads.read == [WT / name for name in read]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_merge_completed_gate(answers, files, result, then, calls):
    service, git, _ = merge_gate(answers, files)

    assert service.merge_completed_gate(result, W) == then
    assert git.calls == [list(argv) for argv in calls]


def forced(argv: tuple[str, ...], exit_code: int, message: str = "forced failure") -> GitError:
    return GitError(message, argv=list(argv), exit_code=exit_code)


PROBE_BROKE = forced(merge_head(W), 128)
STATUS_FAILED = forced(status(W), 1)
DIFF_FAILED = forced(diff_merge(W), 1)
PARENT_BROKE = forced(first_parent(W), 128)
NOT_A_REPOSITORY = forced(merge_head(W), 128, "fatal: not a git repository (or any of the parent directories): .git")
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(merge_head(W)), exit_code=None)


@pytest.mark.parametrize("answers, failure, calls", [
    pytest.param({merge_head(W): PROBE_BROKE}, PROBE_BROKE, [merge_head(W)], id="MERGE_HEAD probe exit 128"),
    pytest.param({**finished(W), status(W): STATUS_FAILED}, STATUS_FAILED, [merge_head(W), status(W)], id="status exit 1"),
    pytest.param({**finished(W), diff_merge(W): DIFF_FAILED}, DIFF_FAILED, finished_calls(W), id="diff exit 1"),
    pytest.param({**finished(W), first_parent(W): PARENT_BROKE}, PARENT_BROKE, [merge_head(W), status(W), first_parent(W)],
                 id="first parent probe exit 128"),
    pytest.param({merge_head(W): NOT_A_REPOSITORY}, NOT_A_REPOSITORY, [merge_head(W)], id="not a repository"),
    pytest.param({merge_head(W): NO_GIT}, NO_GIT, [merge_head(W)], id="git that cannot start"),
])
def test_a_git_failure_propagates_from_the_gate(answers, failure, calls):
    service, git, _ = merge_gate(answers, {"a.js": PLAIN})

    with pytest.raises(GitError) as raised:
        service.merge_completed_gate(RESOLVED, W)

    assert raised.value is failure
    assert git.calls == [list(argv) for argv in calls]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_the_gate_asks_git_only_read_only_questions_about_the_worktree(answers, files, result, then, calls):
    service, git, _ = merge_gate(answers, files)

    service.merge_completed_gate(result, W)

    assert git.calls
    assert [argv for argv in git.calls if argv[:2] != ["-C", W] or argv[2] not in READ_ONLY] == []


def test_measure_merge_reads_a_worktree_given_as_a_path_as_text():
    service, git, _ = merge_gate(finished(W), {"a.js": MARKED})

    outcome = service.measure_merge(WT)

    assert outcome == measured(False, "", ["a.js"])
    assert git.calls == [list(argv) for argv in finished_calls(W)]


def test_a_touched_file_that_cannot_be_read_breaks_the_gate_naming_it() -> None:
    unreadable = WT / "a.js"
    w = wired(git=finished(W), files={unreadable: PLAIN})
    unreadable.chmod(0o000)
    gate = MergeGateService(w.fakes.git, w.app.ports.workflow.files).merge_completed_gate
    phase = Step(name="resolve", run=lambda: None, gates=(gate,))

    verdict = GateEvaluationService().evaluate(phase, {"result": RESOLVED, "worktree": W}, [])

    assert (verdict.kind, type(verdict.detail["error"]), str(unreadable) in str(verdict.detail["error"])) == (
        "broken", PermissionError, True,
    )
```

Notes for the engineer:
- Every builder of `integrate_answers` now gets `W` (the sandbox worktree as text) as its first argument; its default `/abs/wt` is outside the sandbox, and `wired()` refuses files there.
- `held(files)` is replaced by `merge_gate(answers, files)`; `FakeFiles(refused=...)` by the real file at mode `000`.
- If `ruff check` flags the `merge_gate` signature line as too long, wrap it after `files: dict[str, bytes | str]`:
  ```python
  def merge_gate(
      answers: dict[tuple[str, ...], object], files: dict[str, bytes | str]
  ) -> tuple[MergeGateService, FakeGitPort, Reads]:
  ```

- [ ] **Step 4: Delete `held` from `integrate_answers.py`**

Delete line 6 `from pathlib import Path`, line 8 `from tests.fakes.fake_files import FakeFiles`, and the whole function at lines 185–187:

```python
def held(files: dict[str, bytes | str], worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` holding each of `files`, keyed by its name under `worktree`."""
    return FakeFiles(files={Path(worktree) / name: body for name, body in files.items()}, folders=[Path(worktree)])
```

Leave no trailing blank lines at the end of the file (`ruff check` flags `W391`). Then confirm: `grep -rn "integrate_answers import" tests | grep -w held` prints nothing.

- [ ] **Step 5: Run both files and see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_merge_gate_service.py tests/modules/workflow/application/services/test_gate_evaluation.py tests/modules/workflow/application/test_measure_merge.py tests/modules/workflow/application/services/test_integrate_service.py`
Expected: all pass (`test_measure_merge.py` and `test_integrate_service.py` share `integrate_answers.py` and prove Step 4 broke nothing).

- [ ] **Step 6: See each test fail for the right reason (then put every expectation back)**

One flip at a time; run the named test; read the failure; revert:

1. `test_measure_merge[a name that is not utf-8 is read by its real bytes]`: change its `read` list `["\udcff.md"]` to `[]`. Expected FAIL showing `reads.read == [WT / '\udcff.md']` — proves the real file was found and read.
2. `test_measure_merge[a touched file that was deleted is skipped and never read]`: change its `measured(False, "", [])` to `measured(False, "", ["b.js"])`. Expected FAIL showing `marked_files: []`.
3. `test_measure_merge[a touched name that is a folder is skipped and never read]`: change its `read` `[]` to `["sub"]`. Expected FAIL showing `reads.read == []`.
4. `test_merge_completed_gate[a committed resolution that kept the markers fails]`: change `then` to `None`. Expected FAIL showing `{'detail': 'The merge is not complete. Conflict markers remain in: a.js.'}`.
5. `test_a_git_failure_propagates_from_the_gate[diff exit 1]`: change `calls` to `[merge_head(W)]`. Expected FAIL showing the four `finished_calls`.
6. `test_the_gate_asks_git_only_read_only_questions_about_the_worktree[a finished merge passes]`: change `READ_ONLY` to `("status", "diff")` for the run. Expected FAIL listing the `rev-parse` argvs.
7. `test_measure_merge_reads_a_worktree_given_as_a_path_as_text`: change `["a.js"]` to `[]`. Expected FAIL.
8. `test_a_touched_file_that_cannot_be_read_breaks_the_gate_naming_it`: change `"broken"` to `"fail"`. Expected FAIL showing `('broken', <class 'PermissionError'>, True)`.
9. `test_gate_evaluation.py::test_evaluate_gates[a failure stops the later gates]`: change `"fail"` to `"broken"`. Expected FAIL showing `fail`.
10. `test_gate_evaluation.py::test_a_broken_verdict_carries_the_gates_own_exception`: change `is boom` to `is None`. Expected FAIL.

Run each with `timeout 300 uv run pytest -q "<file>::<test>[<id>]"`. After all flips, `git diff tests/modules/workflow/application/services/test_gate_evaluation.py` prints nothing and Step 5's command passes again.

- [ ] **Step 7: Check ids and speed**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_merge_gate_service.py tests/modules/workflow/application/services/test_gate_evaluation.py > /tmp/after-gate.txt
diff /tmp/before-gate.txt /tmp/after-gate.txt
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_merge_gate_service.py tests/modules/workflow/application/services/test_gate_evaluation.py
timeout 300 uv run pytest -q tests/architecture
```
Expected: `diff` prints nothing; no test over 1 s (name any in the report); architecture tests pass (map rows still name real tests: no id changed).

- [ ] **Step 8: Delete what nothing names**

Run: `grep -rlw FakeFiles tests`
Expected: still lists `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_integrate_service.py`, `test_integrate_replay.py`, `test_docs_commit_replay.py`, `test_check_service.py`, `declared_workflows.py`, `docs_commit_answers.py`. So `FakeFiles`, `tests/fakes/fake_files.py`, `ports/test_files.py` and its `LEGACY_WORKFLOW` entry stay. `integrate_answers.py` no longer appears in the list.

- [ ] **Step 9: Gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add tests/modules/workflow/application/services/test_merge_gate_service.py tests/modules/workflow/application/services/integrate_answers.py
git commit -m "tests(workflow): merge_gate_service, gate_evaluation run the real code" -m "test_merge_gate_service runs MergeGateService over the real files of a wired program in the sandbox, with FakeGitPort as its git; the touched files are written under the wired worktree by wired(files=...). The unreadable touched file is the file's mode 000. The assertion on FakeFiles.read became one on Reads, a pass-through over the real port that notes each read before it is made. held() in integrate_answers had no user left and is deleted.
test_gate_evaluation already ran GateEvaluationService with no fake; it is unchanged.

Code wins: the worktree is the wired WT under the sandbox in place of /abs/wt; every integrate_answers builder is given it.
FakeFiles keeps users outside this card, so it is not deleted. No id is dropped.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review (done)

- Spec coverage: recipe steps 1–9 are steps of each task (ids, read, swap, flip, move assertions, failures as real conditions, delete, check, gates/commit). All three files covered; `test_gate_evaluation.py` checked and left as is because it has no fake.
- Placeholders: none; both rewritten files are given whole.
- Type consistency: `Watched(files: DispatchFiles)` with `.calls`/`.writes`; `Reads(files: Files)` with `.read`; `merge_gate(answers, files) -> (MergeGateService, FakeGitPort, Reads)`; `W = str(WT)`; `on_disk(files, folders, refused) -> Watched`.
- Review Focus: five lines, each pinned by a named row or test in Task 1 or 2.
