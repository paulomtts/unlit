import pytest

from tests.fakes.fake_git import FakeGitPort
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError

STATUS = ("-C", "/abs/repo", "status", "--short")
HEAD = ("-C", "/abs/repo", "rev-parse", "HEAD")
REFUSED = GitError("fatal: not a git repository", argv=list(HEAD), exit_code=128)


def test_a_scripted_answer_is_returned_as_it_is():
    port: GitPort = FakeGitPort({STATUS: " M README.md\n"})

    assert port.run(list(STATUS)) == " M README.md\n"
    assert port.run(list(STATUS)) == " M README.md\n"


def test_a_scripted_git_error_is_raised_as_that_object():
    port: GitPort = FakeGitPort({HEAD: REFUSED})

    with pytest.raises(GitError) as raised:
        port.run(list(HEAD))

    assert raised.value is REFUSED


def test_every_argv_is_recorded_in_order_as_a_copy_a_failing_one_included():
    fake = FakeGitPort({STATUS: "", HEAD: REFUSED})
    argv = list(STATUS)

    fake.run(argv)
    argv.append("--porcelain")
    with pytest.raises(GitError, match="not a git repository"):
        fake.run(list(HEAD))

    assert fake.calls == [list(STATUS), list(HEAD)]


def test_an_unscripted_argv_is_a_bug_of_the_test():
    fake = FakeGitPort({STATUS: ""})

    with pytest.raises(LookupError) as raised:
        fake.run(["-C", "/abs/repo", "log"])

    assert str(raised.value) == "no git answer scripted for ['-C', '/abs/repo', 'log']"
    assert fake.calls == [["-C", "/abs/repo", "log"]]


def test_a_list_answers_one_item_per_call_then_runs_out():
    fake = FakeGitPort({STATUS: ["first\n", REFUSED, "third\n"]})

    assert fake.run(list(STATUS)) == "first\n"
    with pytest.raises(GitError) as raised:
        fake.run(list(STATUS))
    assert raised.value is REFUSED
    assert fake.run(list(STATUS)) == "third\n"
    with pytest.raises(LookupError) as exhausted:
        fake.run(list(STATUS))
    assert str(exhausted.value) == "no git answer scripted for ['-C', '/abs/repo', 'status', '--short']"


def test_a_scripted_list_is_not_used_up_in_the_callers_hands():
    script = ["first\n"]
    FakeGitPort({STATUS: script}).run(list(STATUS))

    assert script == ["first\n"]


def test_a_scripted_tuple_answers_one_item_per_call_like_a_list():
    fake = FakeGitPort({STATUS: ("first\n", "second\n")})

    assert [fake.run(list(STATUS)), fake.run(list(STATUS))] == ["first\n", "second\n"]
    with pytest.raises(LookupError):
        fake.run(list(STATUS))
