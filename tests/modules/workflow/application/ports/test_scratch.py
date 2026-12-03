from pathlib import Path

import pytest

from tests.fakes.fake_scratch import FakeScratch
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.domain.errors import GitError

HELD = "/scratch/unlit-docs-commit-fake/commit"


def raise_inside(scratch: Scratch, error: Exception) -> None:
    with scratch.holding(b"tree x\n"):
        raise error


def test_the_fake_holds_the_content_and_releases_it():
    fake = FakeScratch()
    scratch: Scratch = fake
    inside: list[list[list[str]]] = []

    with scratch.holding(b"tree x\n\nm\n") as path:
        inside.append([list(entry) for entry in fake.journal])

    assert path == Path(HELD)
    assert fake.written == [b"tree x\n\nm\n"]
    assert inside == [[["hold", HELD]]]
    assert fake.journal == [["hold", HELD], ["release", HELD]]


def test_the_fake_releases_when_the_block_raises():
    fake = FakeScratch()
    failure = GitError("fatal: bad object", argv=["-C", "/abs/wt", "hash-object", "-t", "commit", "-w", HELD], exit_code=128)

    with pytest.raises(GitError) as raised:
        raise_inside(fake, failure)

    assert raised.value is failure
    assert fake.journal == [["hold", HELD], ["release", HELD]]


def test_the_fake_journals_into_a_given_list():
    given: list[list[str]] = [["-C", "/abs/wt", "cat-file", "commit", "a" * 40]]
    fake = FakeScratch(path=Path("/elsewhere/commit"), journal=given)

    with fake.holding(b"x"):
        pass

    assert fake.journal is given
    assert given == [["-C", "/abs/wt", "cat-file", "commit", "a" * 40], ["hold", "/elsewhere/commit"],
                     ["release", "/elsewhere/commit"]]
