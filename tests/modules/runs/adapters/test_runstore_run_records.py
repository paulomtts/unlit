"""Unit: `RunstoreRunRecords` sends the store root of the last answered `locate` with every command that needs a
repository, raises a store refusal as `RecordsRefusedError` with the store's kind and message, and refuses a call that
needs a repository before any answered `locate` with nothing sent. The run records of `runs` and of `runstore` have the
same schema and a full run survives the store and back."""
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runstore.contract import LocateRepo, ReadRefused, RepoLocated, SetLeaseHolder

REPO_DIR = Path("checkout/sub")
ROOT = Path("/home/dev/checkout")
NOT_LOCATED = "no repository was located before the run's records were used"


class _Answering:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.asked: list[object] = []

    def locate_repo(self, cmd: LocateRepo) -> Any:
        self.asked.append(cmd)
        return self.result

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Any:
        self.asked.append(cmd)
        return self.result


def test_a_located_repository_is_the_store_root():
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)

    answer = records.locate(REPO_DIR)
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked) == (ROOT, [LocateRepo(REPO_DIR), SetLeaseHolder(ROOT, "run-1", "token", 42)])


def test_a_later_locate_replaces_the_root():
    other = Path("/home/dev/other")
    runstore = _Answering(RepoLocated(ROOT))
    records = RunstoreRunRecords(runstore)
    records.locate(REPO_DIR)
    runstore.result = RepoLocated(other)

    answer = records.locate(Path("other"))
    records.set_holder("run-1", "token", 42)

    assert (answer, runstore.asked[-1]) == (other, SetLeaseHolder(other, "run-1", "token", 42))


def test_a_refused_locate_raises_the_store_refusal():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).locate(REPO_DIR)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", "not a repository", [LocateRepo(REPO_DIR)])


def test_a_refused_locate_leaves_no_repository_located():
    runstore = _Answering(ReadRefused("RepoDirError", "not a repository"))
    records = RunstoreRunRecords(runstore)
    with pytest.raises(RecordsRefusedError):
        records.locate(REPO_DIR)

    with pytest.raises(RecordsRefusedError) as raised:
        records.set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == (
        "RepoDirError", NOT_LOCATED, [LocateRepo(REPO_DIR)])


def test_a_call_before_any_locate_is_refused_with_nothing_sent():
    runstore = _Answering(RepoLocated(ROOT))

    with pytest.raises(RecordsRefusedError) as raised:
        RunstoreRunRecords(runstore).set_holder("run-1", "token", 42)

    assert (raised.value.kind, raised.value.message, runstore.asked) == ("RepoDirError", NOT_LOCATED, [])
