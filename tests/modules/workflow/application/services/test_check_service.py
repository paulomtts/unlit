"""Integration: `CheckService` over a fake runner, fake logs, fake files and a fake git."""

import hashlib
import inspect
import json
import re
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import CheckError, GitError, UncommittedError

WT = "/case/wt"
ROOT = Path(WT)
OUTSIDE = Path("/case/outside")
LOGS = Path("/case/run/check.1")
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n'
TWO_FINDINGS = '{"findings": [{"message": "too long", "file": "b.py"}, {"message": "no docstring", "fix": "add one"}]}\n'
ROWS = [
    {"command": "lint-a", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "too long", "file": "b.py", "line": None, "rule": None, "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "no docstring", "file": None, "line": None, "rule": None, "fix": "add one",
     "hint": None},
]
BRIEF = "3 finding(s) from the check:\n- a.py:3: unused import [F401]\n- b.py: too long\n- no docstring Fix: add one"
NOT_A_DOCUMENT = 'lint printed no findings document (one JSON object with a "findings" list): '
PROTECTED = ("architecture/", "missing", "pyproject.toml", "linked", "architecture/sub")
STATUS = ("-C", WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
HIDDEN = ("-C", WT, "--no-replace-objects", "ls-files", "-v", "-z")
PROFILE_BLOB = "100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad"
OTHER_BLOB = "100644 9e2f8a1c0b3d4e5f60718293a4b5c6d7e8f90a1b"
LINK_BLOB = "120000 1f2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c"
NO_FINGERPRINT = {
    "blocked": "protected",
    "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted.",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def held(working: str, committed: str = PROFILE_BLOB) -> str:
    """A fingerprint's value: what the working tree holds at the path, then what `HEAD` holds there."""
    return f"{working} | {committed}"


def ls_files(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
        "--exclude-per-directory=.gitignore", "--", "unlit.toml", *entries, *ignores,
    )


def ls_ignored(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
        "--exclude-per-directory=.gitignore", "--", "unlit.toml", *entries, *ignores,
    )


def ls_tree(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--", "unlit.toml",
        *entries, *ignores,
    )


def tree(entries: dict[str, str]) -> str:
    return "".join(f"{mode_object.split()[0]} blob {mode_object.split()[1]}\t{path}\0" for path, mode_object in entries.items())


def a_git(
    listed: tuple[str, ...] = ("unlit.toml",),
    committed: dict[str, str] | None = None,
    entries: tuple[str, ...] = (),
    more: dict[tuple[str, ...], str] | None = None,
    ignores: tuple[str, ...] = (".gitignore",),
    ignored: tuple[str, ...] = (),
) -> FakeGitPort:
    """A git that lists `listed` as tracked or not ignored, `ignored` as untracked and ignored, and holds `committed` at
    `HEAD`, for the protected `entries` after `unlit.toml` and the `ignores` above them; `more` adds answers by argv."""
    held_at_head = {"unlit.toml": PROFILE_BLOB} if committed is None else committed
    return FakeGitPort({
        ls_files(*entries, ignores=ignores): "".join(f"{path}\0" for path in listed),
        ls_ignored(*entries, ignores=ignores): "".join(f"{path}\0" for path in ignored),
        ls_tree(*entries, ignores=ignores): tree(held_at_head),
        **(more or {}),
    })


def a_runner(*answers) -> FakeCommandRunner:
    return FakeCommandRunner([*answers, ([], NONE_FOUND)], directories=[WT])


def two_linters() -> FakeCommandRunner:
    return a_runner((["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint-b"], CommandResult(1, TWO_FINDINGS, "b warned\n")))


def a_service(runner=None, logs=None, files=None, git=None) -> CheckService:
    return CheckService(
        runner if runner is not None else a_runner(),
        logs if logs is not None else FakeSuiteLogs([LOGS]),
        files if files is not None else FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS]),
        git if git is not None else a_git(),
    )


TREE_ENTRIES = ("architecture", "missing", "pyproject.toml", "linked", "architecture/sub")
"""The protected entries of `a_tree`, after `unlit.toml`, as the listings name them."""

TREE_IGNORES = (".gitignore", "architecture/.gitignore")
"""The `.gitignore` files above `a_tree`'s protected entries."""

TREE_LISTED = (
    "unlit.toml", ".gitignore", "architecture/gone.md", "architecture/link.md", "architecture/new.md", "architecture/rules.md",
    "architecture/sub/deep.md", "linked", "pyproject.toml",
)
"""What git lists of `a_tree`'s protected entries: tracked, or untracked and not ignored."""

TREE_IGNORED = ("architecture/__pycache__/rules.cpython-313.pyc",)
"""What git lists of `a_tree`'s protected entries as untracked and ignored: the cache file, which the committed root
`.gitignore` ignores."""

TREE_COMMITTED = {
    "unlit.toml": PROFILE_BLOB,
    ".gitignore": OTHER_BLOB,
    "architecture/gone.md": OTHER_BLOB,
    "architecture/link.md": LINK_BLOB,
    "architecture/rules.md": OTHER_BLOB,
    "architecture/sub/deep.md": OTHER_BLOB,
    "linked": LINK_BLOB,
    "pyproject.toml": OTHER_BLOB,
}
"""What `HEAD` holds of `a_tree`'s protected entries."""


def a_tree() -> FakeFiles:
    """A worktree whose protected entries hold a file, a folder with a deeper folder, a link to a file outside, a file
    committed but deleted, an untracked file, an ignored cache file and a protected folder that is a link out."""
    return FakeFiles(
        files={
            ROOT / "unlit.toml": PROFILE,
            ROOT / ".gitignore": b"__pycache__/\n",
            ROOT / "architecture" / "rules.md": b"rules",
            ROOT / "architecture" / "new.md": b"new",
            ROOT / "architecture" / "sub" / "deep.md": b"deep",
            ROOT / "architecture" / "__pycache__" / "rules.cpython-313.pyc": b"cache",
            ROOT / "pyproject.toml": b"project",
            OUTSIDE / "secret.md": b"secret",
        },
        links={
            ROOT / "architecture" / "link.md": OUTSIDE / "secret.md",
            ROOT / "linked": OUTSIDE,
        },
    )


def tree_git(ignored: tuple[str, ...] = TREE_IGNORED) -> FakeGitPort:
    """The git of `a_tree`, listing `ignored` as untracked and ignored."""
    return a_git(TREE_LISTED, TREE_COMMITTED, TREE_ENTRIES, ignores=TREE_IGNORES, ignored=ignored)


TREE_PRINT = {
    ".gitignore": held(f"file {sha(b'__pycache__/' + bytes([10]))}", OTHER_BLOB),
    "architecture/gone.md": held("missing", OTHER_BLOB),
    "architecture/link.md": held("link /case/outside/secret.md", LINK_BLOB),
    "architecture/new.md": held(f"file {sha(b'new')}", "uncommitted"),
    "architecture/rules.md": held(f"file {sha(b'rules')}", OTHER_BLOB),
    "architecture/sub/deep.md": held(f"file {sha(b'deep')}", OTHER_BLOB),
    "linked": held("link /case/outside", LINK_BLOB),
    "pyproject.toml": held(f"file {sha(b'project')}", OTHER_BLOB),
    "unlit.toml": held(f"file {sha(PROFILE)}"),
}
"""The fingerprint of `a_tree`."""


def test_run_takes_the_keyword_only_options_after_protected():
    parameters = inspect.signature(CheckService.run).parameters
    shape = [(name, parameter.kind.name, parameter.default) for name, parameter in parameters.items()]
    assert shape == [
        ("self", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("checks", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("worktree", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("protected", "POSITIONAL_OR_KEYWORD", ()),
        ("log_dir", "KEYWORD_ONLY", None),
        ("run_id", "KEYWORD_ONLY", None),
        ("card", "KEYWORD_ONLY", None),
        ("committed", "KEYWORD_ONLY", False),
    ]


def test_a_clean_check_reports_clean_and_the_fingerprint():
    report = a_service().run(["lint"], WT)

    assert report == {
        "clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": held(f"file {sha(PROFILE)}")},
    }
    assert list(report) == ["clean", "count", "findings", "detail", "protected"]
    nothing = a_service(files=FakeFiles(folders=[ROOT]), git=a_git(listed=(), committed={}))
    assert nothing.run(["lint"], WT)["protected"] == {}


def test_findings_of_every_command_are_reported_in_order():
    runner = two_linters()

    report = a_service(runner).run(["lint-a", "lint-b --json"], WT)

    assert [call[0] for call in runner.calls] == [["lint-a"], ["lint-b", "--json"]]
    assert report == {
        "clean": False, "count": 3, "findings": ROWS, "detail": BRIEF,
        "protected": {"unlit.toml": held(f"file {sha(PROFILE)}")},
    }


@pytest.mark.parametrize("commands, answers, message, argv, ran", [
    pytest.param(["lint", "after"], [(["lint"], CommandResult(0, "oops\n", ""))],
                 NOT_A_DOCUMENT + "the output is not JSON: Expecting value: line 1 column 1 (char 0)", ["lint"], [["lint"]],
                 id="not json on exit 0"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(1, '{"other": []}\n', ""))],
                 NOT_A_DOCUMENT + 'it has no "findings" key', ["lint"], [["lint"]], id="no findings key on exit 1"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(2, '{"findings": []}\n', "boom\n"))],
                 "lint exited 2 but reported no finding", ["lint"], [["lint"]], id="non-zero with no finding"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult.timed_out(600.0, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint"]], id="timed out with nothing printed"),
    pytest.param(["lint", "after"], [(["lint"], FileNotFoundError(2, "No such file or directory", "lint"))],
                 "could not run lint: [Errno 2] No such file or directory: 'lint'", ["lint"], [["lint"]],
                 id="cannot start"),
    pytest.param(["lint-a", "lint", "after"],
                 [(["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint"], CommandResult(3, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint-a"], ["lint"]],
                 id="findings then a broken command"),
])
def test_a_broken_checker_raises(commands, answers, message, argv, ran):
    runner = a_runner(*answers)
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE})

    with pytest.raises(CheckError) as raised:
        a_service(runner, files=files).run(commands, WT)

    assert (raised.value.message, raised.value.argv) == (message, argv)
    assert [call[0] for call in runner.calls] == ran
    assert files.read == []


@pytest.mark.parametrize("arguments, message", [
    pytest.param(dict(worktree=3), "check.run needs an absolute worktree path, got 3", id="a worktree that is not a path"),
    pytest.param(dict(worktree="  "), "check.run needs an existing absolute worktree directory, got '  '",
                 id="a blank worktree"),
    pytest.param(dict(worktree="case/wt"), "check.run needs an existing absolute worktree directory, got 'case/wt'",
                 id="a relative worktree"),
    pytest.param(dict(worktree="/case/missing"),
                 "check.run needs an existing absolute worktree directory, got '/case/missing'", id="a missing worktree"),
    pytest.param(dict(checks="lint"), "verify.run_suite needs a sequence of commands, got 'lint'", id="checks as a string"),
    pytest.param(dict(checks=["lint 'unclosed"]),
                 "verify.run_suite could not split command \"lint 'unclosed\": No closing quotation",
                 id="a command that cannot be split"),
    pytest.param(dict(checks=[]), "check.run needs at least one checker command, got []", id="no command"),
    pytest.param(dict(checks=["", "  "]), "check.run needs at least one checker command, got ['', '  ']",
                 id="only blank commands"),
    pytest.param(dict(run_id=3), "verify.run_suite needs run_id to be a string, got 3", id="a run id not a string"),
    pytest.param(dict(card=["c"]), "verify.run_suite needs card to be a string, got ['c']", id="a card not a string"),
    pytest.param(dict(protected="architecture"),
                 "the protected paths need a list of relative paths, got 'architecture'", id="protected as a string"),
    pytest.param(dict(protected=["/etc"]),
                 "a protected path must be a relative path inside the repository, got '/etc'", id="an absolute entry"),
])
def test_a_malformed_command_or_worktree_is_refused_before_anything_runs(arguments, message):
    runner = a_runner()
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    call = {"checks": ["lint"], "worktree": WT, **arguments}

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        a_service(runner, logs, files).run(call.pop("checks"), call.pop("worktree"), log_dir=LOGS, **call)

    assert str(raised.value) == message
    assert (runner.calls, logs.asked, files.read, files.asked) == ([], [], [], [])


def test_a_check_with_an_attempt_folder_writes_its_logs_and_findings():
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])

    report = a_service(two_linters(), logs, files).run(["lint-a", "lint-b --json"], WT, log_dir=LOGS)

    assert logs.asked == [LOGS, LOGS, LOGS]
    assert logs.files == {
        LOGS / "stdout.log": "==> lint-a (exit 0)\n" + ONE_FINDING + "==> lint-b --json (exit 1)\n" + TWO_FINDINGS,
        LOGS / "stderr.log": "==> lint-a (exit 0)\n" + "==> lint-b --json (exit 1)\nb warned\n",
    }
    assert files.files[LOGS / "findings.json"] == (json.dumps(ROWS, indent=2) + "\n").encode("utf-8")
    assert report["findings"] == ROWS
    assert report["detail"] == BRIEF + "\nAll of them: /case/run/check.1/findings.json"


def test_a_clean_check_with_an_attempt_folder_writes_an_empty_findings_list():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])

    report = a_service(files=files).run(["lint"], WT, log_dir=LOGS)

    assert report["clean"] is True
    assert report["detail"] == ""
    assert files.files[LOGS / "findings.json"] == b"[]\n"


def test_a_broken_checker_keeps_its_log_section_and_writes_no_findings():
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    runner = a_runner((["lint"], CommandResult(2, '{"findings": []}\n', "boom\n")))

    with pytest.raises(CheckError):
        a_service(runner, logs, files).run(["lint"], WT, log_dir=LOGS)

    assert logs.files == {
        LOGS / "stdout.log": '==> lint (exit 2)\n{"findings": []}\n',
        LOGS / "stderr.log": "==> lint (exit 2)\nboom\n",
    }
    assert LOGS / "findings.json" not in files.files


def test_a_finding_that_is_not_ascii_is_written_escaped():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    runner = a_runner((["lint"], CommandResult(1, '{"findings": [{"message": "caf\\u00e9 \\udcff"}]}\n', "")))

    report = a_service(runner, files=files).run(["lint"], WT, log_dir=LOGS)

    assert report["findings"][0]["message"] == "caf\u00e9 \udcff"
    written = files.files[LOGS / "findings.json"]
    assert b'"message": "caf\\u00e9 \\udcff"' in written
    assert written.isascii()


@pytest.mark.parametrize("worktree, ids, env", [
    pytest.param(WT, dict(run_id="r1", card="c1"), {"UNLIT_RUN_ID": "r1", "UNLIT_CARD_ID": "c1"}, id="both ids"),
    pytest.param(WT, dict(card="c1"), {"UNLIT_CARD_ID": "c1"}, id="only the card"),
    pytest.param(WT, dict(), None, id="no ids"),
    pytest.param(f"  {WT} ", dict(run_id=" ", card=None), None, id="a padded worktree and blank ids"),
])
def test_each_command_gets_the_run_and_card_ids(worktree, ids, env):
    runner = a_runner()

    a_service(runner).run(["lint", "lint-b --json"], worktree, **ids)

    assert runner.calls == [(["lint"], WT, env), (["lint-b", "--json"], WT, env)]


def test_the_fingerprint_holds_each_listed_path_s_kind_and_what_head_holds_there():
    files = a_tree()
    git = tree_git()

    report = a_service(files=files, git=git).run(["lint"], WT, PROTECTED)

    assert report["protected"] == TREE_PRINT
    assert list(report["protected"]) == sorted(report["protected"])
    assert git.calls == [
        list(ls_files(*TREE_ENTRIES, ignores=TREE_IGNORES)), list(ls_ignored(*TREE_ENTRIES, ignores=TREE_IGNORES)),
        list(ls_tree(*TREE_ENTRIES, ignores=TREE_IGNORES)),
    ]
    assert sorted(files.read) == [
        ROOT / ".gitignore", ROOT / "architecture" / "new.md", ROOT / "architecture" / "rules.md",
        ROOT / "architecture" / "sub" / "deep.md", ROOT / "pyproject.toml", ROOT / "unlit.toml",
    ]
    assert files.listed == []


def test_a_listed_path_under_a_linked_folder_is_not_read():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE, OUTSIDE / "secret.md": b"secret"}, links={ROOT / "linked": OUTSIDE})
    git = a_git(("unlit.toml", "linked/secret.md"), {"unlit.toml": PROFILE_BLOB, "linked/secret.md": OTHER_BLOB}, ("linked",))

    report = a_service(files=files, git=git).run(["lint"], WT, ["linked"])

    assert report["protected"] == {
        "linked/secret.md": held("beyond a link", OTHER_BLOB), "unlit.toml": held(f"file {sha(PROFILE)}"),
    }
    assert files.read == [ROOT / "unlit.toml"]


def test_a_protected_entry_spelled_with_dots_or_doubled_slashes_is_listed_in_posix_form():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "a" / "b.md": b"b", ROOT / "c.md": b"c"})
    git = a_git(
        ("unlit.toml", "c.md", "a/b.md"), {"unlit.toml": PROFILE_BLOB}, ("c.md", "a/b.md"), ignores=(".gitignore", "a/.gitignore"),
    )

    report = a_service(files=files, git=git).run(["lint"], WT, ["./c.md", "a//b.md"])

    assert report["protected"] == {
        "a/b.md": held(f"file {sha(b'b')}", "uncommitted"),
        "c.md": held(f"file {sha(b'c')}", "uncommitted"),
        "unlit.toml": held(f"file {sha(PROFILE)}"),
    }


def test_a_changed_added_or_removed_protected_path_fails_the_fix():
    files = a_tree()
    check = a_service(files=files, git=tree_git()).run(["lint"], WT, PROTECTED)
    files.write(ROOT / "architecture" / "rules.md", b"rules, edited")
    files.write(ROOT / "architecture" / "added.md", b"added")
    del files.files[ROOT / "pyproject.toml"]
    files.write(ROOT / "unlit.toml", b"[check]\n")
    git = a_git((*TREE_LISTED, "architecture/added.md"), TREE_COMMITTED, TREE_ENTRIES, ignores=TREE_IGNORES)

    verdict = a_service(files=files, git=git).protected_untouched_gate(check, WT, PROTECTED)

    assert verdict == {
        "blocked": "protected",
        "detail": "the fixer changed protected path(s): architecture/added.md, architecture/rules.md, pyproject.toml, "
        "unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.",
    }


def test_a_link_that_replaces_a_protected_file_fails_the_fix_committed_or_not():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "copy.toml": PROFILE})
    check = a_service(files=files).run(["lint"], WT)
    del files.files[ROOT / "unlit.toml"]
    files.links[ROOT / "unlit.toml"] = ROOT / "copy.toml"
    blocked = {
        "blocked": "protected",
        "detail": "the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as "
        "they were, then resume.",
    }

    assert a_service(files=files).protected_untouched_gate(check, WT, ()) == blocked
    committed = a_git(committed={"unlit.toml": LINK_BLOB})
    assert a_service(files=files, git=committed).protected_untouched_gate(check, WT, ()) == blocked


def test_a_committed_change_the_working_tree_does_not_show_fails_the_fix():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE})
    check = a_service(files=files).run(["lint"], WT)

    verdict = a_service(files=files, git=a_git(committed={"unlit.toml": OTHER_BLOB})).protected_untouched_gate(
        check, WT, (),
    )

    assert verdict is not None and verdict["detail"].startswith("the fixer changed protected path(s): unlit.toml.")


def test_an_ignored_file_that_appears_under_a_protected_folder_does_not_fail_the_fix():
    files = a_tree()
    check = a_service(files=files, git=tree_git()).run(["lint"], WT, PROTECTED)
    files.write(ROOT / "architecture" / "sub" / "__pycache__" / "deep.cpython-313.pyc", b"new cache")
    later = tree_git((*TREE_IGNORED, "architecture/sub/__pycache__/deep.cpython-313.pyc"))

    assert a_service(files=files, git=later).protected_untouched_gate(check, WT, PROTECTED) is None


@pytest.mark.parametrize("planted", [
    pytest.param(("architecture/.gitignore", "architecture/planted.md"), id="a gitignore inside the entry"),
    pytest.param((".gitignore",), id="a change to the committed gitignore above"),
    pytest.param(("architecture/sub/.gitignore", "architecture/sub/conftest.py"), id="a gitignore in a deeper folder"),
])
def test_a_file_hidden_by_a_gitignore_head_does_not_hold_fails_the_fix(planted):
    files = a_tree()
    check = a_service(files=files, git=tree_git()).run(["lint"], WT, PROTECTED)
    for path in planted:
        files.write(ROOT / path, b"*\n")
    hidden = tuple(path for path in planted if path != ".gitignore")

    verdict = a_service(files=files, git=tree_git((*TREE_IGNORED, *hidden))).protected_untouched_gate(
        check, WT, PROTECTED,
    )

    assert verdict is not None, planted
    named = verdict["detail"].removeprefix("the fixer changed protected path(s): ").split(". Nothing")[0].split(", ")
    assert set(planted) <= set(named), verdict


def test_untouched_protected_paths_pass():
    files = a_tree()
    check = a_service(files=files, git=tree_git()).run(["lint"], WT, PROTECTED)

    assert a_service(files=files, git=tree_git()).protected_untouched_gate(check, WT, PROTECTED) is None
    nothing = a_service(files=FakeFiles(folders=[ROOT]), git=a_git(listed=(), committed={}))
    assert nothing.protected_untouched_gate({"protected": {}}, WT, ()) is None


@pytest.mark.parametrize("check", [
    pytest.param(None, id="no check"),
    pytest.param("text", id="a string"),
    pytest.param({}, id="no protected key"),
    pytest.param({"protected": None}, id="protected none"),
    pytest.param({"protected": ["a"]}, id="protected a list"),
])
def test_a_check_without_a_fingerprint_fails_the_fix(check):
    files = a_tree()

    git = tree_git()

    verdict = a_service(files=files, git=git).protected_untouched_gate(check, WT, PROTECTED)

    assert verdict == NO_FINGERPRINT
    assert (files.read, files.listed, files.asked, git.calls) == ([], [], [], [])


@pytest.mark.parametrize("worktree, protected, message", [
    pytest.param(3, (), "check.protected_untouched_gate needs an absolute worktree path, got 3", id="not a path"),
    pytest.param("/case/missing", (),
                 "check.protected_untouched_gate needs an existing absolute worktree directory, got '/case/missing'",
                 id="a missing worktree"),
    pytest.param(WT, ["../x"], "a protected path must be a relative path inside the repository, got '../x'",
                 id="an entry outside"),
])
def test_the_protected_gate_refuses_a_bad_worktree_or_protected_list(worktree, protected, message):
    files = a_tree()

    git = tree_git()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        a_service(files=files, git=git).protected_untouched_gate({"protected": {}}, worktree, protected)

    assert str(raised.value) == message
    assert (files.read, files.asked, git.calls) == ([], [], [])


def test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes():
    git = FakeGitPort({STATUS: ["", "?? new.py\nM  a.py\n"], HIDDEN: "H a.py\0H new.py\0"})
    service = a_service(git=git)

    assert service.fix_committed_gate(WT) is None
    assert service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "the fix is not committed, so the branch would not hold it: ?? new.py; M a.py (staged)",
    }
    assert git.calls == [list(STATUS), list(HIDDEN), list(STATUS), list(HIDDEN)]


def test_a_file_the_index_hides_from_git_status_fails_the_fix():
    git = FakeGitPort({STATUS: ["", "?? new.py\n"], HIDDEN: "H a.py\0S unlit.toml\0h b.py\0"})
    service = a_service(git=git)

    assert service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "git status cannot see unlit.toml (skip-worktree), b.py (assume-unchanged), so the branch may not "
        "hold what the tree does",
    }
    assert service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "the fix is not committed, so the branch would not hold it: ?? new.py. git status cannot see "
        "unlit.toml (skip-worktree), b.py (assume-unchanged), so the branch may not hold what the tree does",
    }


@pytest.mark.parametrize("failing", [STATUS, HIDDEN])
def test_a_git_error_in_the_commit_gate_propagates(failing):
    error = GitError("fatal: not a git repository", argv=list(failing), exit_code=128)
    answers = {STATUS: "", HIDDEN: "", failing: error}

    with pytest.raises(GitError) as raised:
        a_service(git=FakeGitPort(answers)).fix_committed_gate(WT)

    assert raised.value is error


def test_neither_gate_takes_the_fixers_result():
    protected = list(inspect.signature(CheckService.protected_untouched_gate).parameters)
    committed = list(inspect.signature(CheckService.fix_committed_gate).parameters)

    assert protected == ["self", "check", "worktree", "protected"]
    assert committed == ["self", "worktree"]


def test_a_committed_check_refuses_uncommitted_work_before_any_command_and_otherwise_runs():
    runner = a_runner()
    logs = FakeSuiteLogs([LOGS])
    dirty = a_service(runner, logs, git=a_git(more={STATUS: "?? checked-ok\n", HIDDEN: "S unlit.toml\0"}))

    with pytest.raises(UncommittedError) as raised:
        dirty.run(["lint"], WT, committed=True, log_dir=LOGS)

    assert str(raised.value) == (
        "the worktree holds work no commit holds, so the check would not judge what the branch holds: ?? checked-ok. git "
        "status cannot see unlit.toml (skip-worktree), so the branch may not hold what the tree does"
    )
    assert (runner.calls, logs.asked) == ([], [])
    clean = a_service(git=a_git(more={STATUS: "", HIDDEN: "H unlit.toml\0"}))
    assert clean.run(["lint"], WT, committed=True)["clean"] is True


def test_a_changed_gitignore_above_a_protected_entry_fails_the_fix():
    files = a_tree()
    check = a_service(files=files, git=tree_git()).run(["lint"], WT, PROTECTED)
    files.write(ROOT / ".gitignore", b"__pycache__/\narchitecture/planted.md\n")

    verdict = a_service(files=files, git=tree_git()).protected_untouched_gate(check, WT, PROTECTED)

    assert verdict is not None and verdict["detail"].startswith("the fixer changed protected path(s): .gitignore.")
