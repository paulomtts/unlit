from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.integrate_answers import (
    IN_PROGRESS_DETAIL,
    MARKED,
    PLAIN,
    RESOLVED,
    WT,
    absent,
    diff_merge,
    finished,
    finished_calls,
    first_parent,
    held,
    in_progress,
    in_progress_calls,
    merge_head,
    nul,
    status,
)
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.phases import Step

BINARY = b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n"
UNDERLINED = "Title\n=======\n\nBody.\n"
READ_ONLY = ("rev-parse", "status", "diff")


def measured(in_progress_: bool, printed: str, marked: list[str]) -> dict[str, object]:
    return {"merge_in_progress": in_progress_, "status": printed, "marked_files": marked}


MEASURES = [
    pytest.param(in_progress(), {"a.js": MARKED}, measured(True, "UU a.js\n", ["a.js"]), in_progress_calls(), ["a.js"],
                 id="a merge left in progress reports MERGE_HEAD its status and the marked file"),
    pytest.param(finished(), {"a.js": PLAIN}, measured(False, "", []), finished_calls(), ["a.js"], id="a finished merge reports nothing"),
    pytest.param(finished(diffed=nul("notes.md")), {"notes.md": MARKED}, measured(False, "", ["notes.md"]), finished_calls(),
                 ["notes.md"], id="a touched file holding both markers is marked"),
    pytest.param(finished(), {"a.js": PLAIN, "legacy.md": MARKED}, measured(False, "", []), finished_calls(), ["a.js"],
                 id="markers in a file the merge did not touch are ignored"),
    pytest.param(finished(diffed=nul("my notes.md")), {"my notes.md": MARKED}, measured(False, "", ["my notes.md"]),
                 finished_calls(), ["my notes.md"], id="an unusual name is read by its real name with a space"),
    pytest.param(finished(diffed=nul("café.md")), {"café.md": MARKED}, measured(False, "", ["café.md"]), finished_calls(),
                 ["café.md"], id="an unusual name is read by its real name with an accent"),
    pytest.param(finished(diffed=nul('say "hi".md')), {'say "hi".md': MARKED}, measured(False, "", ['say "hi".md']),
                 finished_calls(), ['say "hi".md'], id="an unusual name is read by its real name with a double quote"),
    pytest.param(finished(diffed=nul("\udcff.md")), {"\udcff.md": MARKED}, measured(False, "", ["\udcff.md"]), finished_calls(),
                 ["\udcff.md"], id="a name that is not utf-8 is read by its real bytes"),
    pytest.param(finished(diffed=nul("blob.bin")), {"blob.bin": BINARY}, measured(False, "", ["blob.bin"]), finished_calls(),
                 ["blob.bin"], id="a touched binary file is scanned as bytes"),
    pytest.param(finished(diffed=nul("b.js")), {"a.js": PLAIN}, measured(False, "", []), finished_calls(), [],
                 id="a touched file that was deleted is skipped and never read"),
    pytest.param({**finished(), first_parent(): absent(first_parent())}, {"notes.md": MARKED}, measured(False, "", []),
                 [merge_head(), status(), first_parent()], [], id="a head with no parent touched nothing"),
    pytest.param(in_progress(printed="UU b.js\n", unmerged_names=nul("a.js", "b.js")), {"a.js": PLAIN, "b.js": MARKED},
                 measured(True, "UU b.js\n", ["b.js"]), in_progress_calls(), ["a.js", "b.js"],
                 id="an unmerged path missing from the diff is still read"),
    pytest.param(finished(diffed=nul("sub")), {"sub/inner.md": MARKED}, measured(False, "", []), finished_calls(), [],
                 id="a touched name that is a folder is skipped and never read"),
]

GATES = [
    pytest.param(finished(), {"a.js": PLAIN}, RESOLVED, None, finished_calls(), id="a finished merge passes"),
    pytest.param(in_progress(), {"a.js": MARKED}, None, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(),
                 id="a merge still in progress fails"),
    pytest.param(finished(printed="?? scratch.txt\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: ?? scratch.txt."}, finished_calls(),
                 id="an untracked file fails a finished merge"),
    pytest.param(finished(printed=" M b.js\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: M b.js."}, finished_calls(),
                 id="a modified file fails a finished merge"),
    pytest.param(finished(), {"a.js": MARKED}, RESOLVED, {"detail": "The merge is not complete. Conflict markers remain in: a.js."},
                 finished_calls(), id="a committed resolution that kept the markers fails"),
    pytest.param(finished(diffed=nul("README.md")), {"README.md": UNDERLINED}, RESOLVED, None, finished_calls(),
                 id="a touched file with only an underline passes"),
    pytest.param(in_progress(), {"a.js": MARKED}, RESOLVED, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(),
                 id="a resolver claiming resolved does not pass an unfinished merge"),
    pytest.param(finished(), {"a.js": PLAIN, "legacy.md": MARKED}, RESOLVED, None, finished_calls(),
                 id="markers in an untouched file are ignored"),
    pytest.param(in_progress(printed="UU a.js\n?? scratch.txt\n"), {"a.js": MARKED}, RESOLVED,
                 {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict "
                            "markers remain in: a.js. The working tree is not clean: UU a.js; ?? scratch.txt."},
                 in_progress_calls(), id="every failure is named in order"),
]


@pytest.mark.parametrize("answers, files, then, calls, read", MEASURES)
def test_measure_merge(answers, files, then, calls, read):
    git = FakeGitPort(answers)
    fake = held(files)

    outcome = MergeGateService(git, fake).measure_merge(WT)

    assert outcome == then
    assert list(outcome) == ["merge_in_progress", "status", "marked_files"]
    assert git.calls == [list(argv) for argv in calls]
    assert fake.read == [Path(WT) / name for name in read]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_merge_completed_gate(answers, files, result, then, calls):
    git = FakeGitPort(answers)

    assert MergeGateService(git, held(files)).merge_completed_gate(result, WT) == then
    assert git.calls == [list(argv) for argv in calls]


def forced(argv: tuple[str, ...], exit_code: int, message: str = "forced failure") -> GitError:
    return GitError(message, argv=list(argv), exit_code=exit_code)


PROBE_BROKE = forced(merge_head(), 128)
STATUS_FAILED = forced(status(), 1)
DIFF_FAILED = forced(diff_merge(), 1)
PARENT_BROKE = forced(first_parent(), 128)
NOT_A_REPOSITORY = forced(merge_head(), 128, "fatal: not a git repository (or any of the parent directories): .git")
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(merge_head()), exit_code=None)


@pytest.mark.parametrize("answers, failure, calls", [
    pytest.param({merge_head(): PROBE_BROKE}, PROBE_BROKE, [merge_head()], id="MERGE_HEAD probe exit 128"),
    pytest.param({**finished(), status(): STATUS_FAILED}, STATUS_FAILED, [merge_head(), status()], id="status exit 1"),
    pytest.param({**finished(), diff_merge(): DIFF_FAILED}, DIFF_FAILED, finished_calls(), id="diff exit 1"),
    pytest.param({**finished(), first_parent(): PARENT_BROKE}, PARENT_BROKE, [merge_head(), status(), first_parent()],
                 id="first parent probe exit 128"),
    pytest.param({merge_head(): NOT_A_REPOSITORY}, NOT_A_REPOSITORY, [merge_head()], id="not a repository"),
    pytest.param({merge_head(): NO_GIT}, NO_GIT, [merge_head()], id="git that cannot start"),
])
def test_a_git_failure_propagates_from_the_gate(answers, failure, calls):
    git = FakeGitPort(answers)

    with pytest.raises(GitError) as raised:
        MergeGateService(git, held({"a.js": PLAIN})).merge_completed_gate(RESOLVED, WT)

    assert raised.value is failure
    assert git.calls == [list(argv) for argv in calls]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_the_gate_asks_git_only_read_only_questions_about_the_worktree(answers, files, result, then, calls):
    git = FakeGitPort(answers)

    MergeGateService(git, held(files)).merge_completed_gate(result, WT)

    assert git.calls
    assert [argv for argv in git.calls if argv[:2] != ["-C", WT] or argv[2] not in READ_ONLY] == []


def test_measure_merge_reads_a_worktree_given_as_a_path_as_text():
    git = FakeGitPort(finished())

    outcome = MergeGateService(git, held({"a.js": MARKED})).measure_merge(Path(WT))

    assert outcome == measured(False, "", ["a.js"])
    assert git.calls == [list(argv) for argv in finished_calls()]


def test_a_touched_file_that_cannot_be_read_breaks_the_gate_naming_it() -> None:
    unreadable = Path(WT) / "a.js"
    files = FakeFiles({unreadable: PLAIN}, refused={unreadable: PermissionError(13, "Permission denied", str(unreadable))})
    gate = MergeGateService(FakeGitPort(finished()), files).merge_completed_gate
    phase = Step(name="resolve", run=lambda: None, gates=(gate,))

    verdict = GateEvaluationService().evaluate(phase, {"result": RESOLVED, "worktree": WT}, [])

    assert (verdict.kind, type(verdict.detail["error"]), str(unreadable) in str(verdict.detail["error"])) == (
        "broken", PermissionError, True,
    )
