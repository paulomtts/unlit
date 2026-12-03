import pytest

from tests.fakes.fake_repository_lock import FakeRepositoryLock
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

REPO = "/abs/repo"
OTHER = "/abs/other-repo"


def hold(lock: RepositoryLock, repo: str, ran: list[str]) -> None:
    with lock.held(repo):
        ran.append(repo)


def raise_inside(lock: RepositoryLock, error: Exception) -> None:
    with lock.held(REPO):
        raise error


def test_holding_journals_the_lock_and_its_release():
    given: list[list[str]] = []
    lock: RepositoryLock = FakeRepositoryLock(journal=given)
    own = FakeRepositoryLock()

    with lock.held(REPO):
        given.append(["inside"])
    hold(own, REPO, [])

    assert FakeRepositoryLock(journal=given).journal is given
    assert given == [["lock", REPO], ["inside"], ["unlock", REPO]]
    assert own.journal == [["lock", REPO], ["unlock", REPO]]


def test_a_block_that_raises_releases_the_lock_and_the_error_propagates():
    fake = FakeRepositoryLock()
    failure = GitError("fatal: not a git repository", argv=["-C", REPO, "status", "--porcelain"], exit_code=128)

    with pytest.raises(GitError) as raised:
        raise_inside(fake, failure)

    assert raised.value is failure
    assert fake.journal == [["lock", REPO], ["unlock", REPO]]


def test_a_busy_repository_times_out_holding_nothing():
    fake = FakeRepositoryLock(busy=[REPO])
    ran: list[str] = []

    with pytest.raises(RepositoryLockTimeoutError) as raised:
        hold(fake, REPO, ran)

    assert (str(raised.value), raised.value.reason, raised.value.repo) == (
        f"the git lock of {REPO} is held by another holder", f"the git lock of {REPO} is held by another holder", REPO)
    assert (fake.journal, ran) == ([], [])


def test_another_repository_is_not_busy():
    fake = FakeRepositoryLock(busy=[OTHER])
    ran: list[str] = []

    hold(fake, REPO, ran)

    assert (fake.journal, ran) == ([["lock", REPO], ["unlock", REPO]], [REPO])


def test_busy_may_change_between_holds():
    fake = FakeRepositoryLock()
    ran: list[str] = []

    fake.busy.add(REPO)
    with pytest.raises(RepositoryLockTimeoutError):
        hold(fake, REPO, ran)
    fake.busy.discard(REPO)
    hold(fake, REPO, ran)

    assert (fake.journal, ran) == ([["lock", REPO], ["unlock", REPO]], [REPO])


@pytest.mark.parametrize("spelling", [
    pytest.param(f"{REPO}/", id="a trailing separator"),
    pytest.param("/abs/elsewhere/../repo", id="a .. hop"),
    pytest.param("/abs/./repo", id="a . segment"),
])
def test_every_spelling_of_a_busy_repository_is_busy(spelling):
    fake = FakeRepositoryLock(busy=[REPO])
    ran: list[str] = []

    with pytest.raises(RepositoryLockTimeoutError) as raised:
        hold(fake, spelling, ran)

    assert (raised.value.repo, fake.journal, ran) == (spelling, [], [])


def test_a_symlink_to_a_busy_repository_is_busy(tmp_path):
    real = tmp_path / "repo"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    fake = FakeRepositoryLock(busy=[str(real)])

    with pytest.raises(RepositoryLockTimeoutError):
        hold(fake, str(link), [])

    assert fake.journal == []


def test_a_busy_repository_given_as_a_spelling_blocks_the_plain_path():
    fake = FakeRepositoryLock(busy=[f"{REPO}/"])

    with pytest.raises(RepositoryLockTimeoutError):
        hold(fake, REPO, [])

    assert fake.journal == []
