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
