"""The `feed_*` family without `am`: each case's check passes its committed recording and names each broken part."""

import copy

import pytest

from tests.scenario.feed_contract import CASES, CHECKS, RACE_PROPERTIES, REFUSED_ARGS
from tests.scenario.recording import RECORDINGS_DIR, load


def _recording(name):
    return copy.deepcopy(load(RECORDINGS_DIR / f"{name}.json"))


def _hello(value, index=0):
    return value["streams"][index]["lines"][0]


def _snapshot(value, index=0):
    return [entry for entry in value["commands"] if entry["argv"][:2] == ["runs", "--all-projects"]][index]["envelope"]["data"]


def _one_shot(value, index=0):
    return [entry for entry in value["commands"] if entry["argv"][:2] == ["watch", "--all"]][index]["envelope"]["data"]["events"]


def _write(value):
    return next(entry for entry in value["commands"] if entry["argv"][0] == "run")


@pytest.mark.parametrize("case", [pytest.param(case, id=case.name) for case in CASES])
def test_each_case_passes_its_committed_recording(case):
    assert CHECKS[case.name](_recording(case.name)) == []


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param(
            "feed_cursor_above_head",
            lambda r: _write(r)["envelope"]["data"].update(status="done"),
            "writes:",
            id="a write that did not escalate fails",
        ),
        pytest.param(
            "feed_cursor_above_head", lambda r: _hello(r).pop("runs_dir"), "streams[0]: hello", id="a hello missing a key fails"
        ),
        pytest.param(
            "feed_cursor_above_head", lambda r: _hello(r).update(cursor_reset=False), "hello:", id="a stale cursor not reset fails"
        ),
        pytest.param(
            "feed_cursor_above_head", lambda r: r["streams"][0]["lines"].pop(1), "feed:", id="a feed that skips head + 1 fails"
        ),
        pytest.param(
            "feed_cursor_above_head",
            lambda r: _one_shot(r, 1).append(_one_shot(r, 0)[0]),
            "watch above the new head",
            id="events above a cursor past head fail",
        ),
        pytest.param("feed_cursor_at_head", lambda r: _hello(r).update(cursor_reset=True), "hello:", id="a cursor at head reset fails"),
        pytest.param(
            "feed_cursor_at_head", lambda r: r["streams"][0]["lines"].pop(), "feed:", id="a feed missing the write's last event fails"
        ),
        pytest.param(
            "feed_replaced_larger",
            lambda r: _snapshot(r, 0).update(store_id=_snapshot(r, 1)["store_id"]),
            "snapshots: store",
            id="a replaced database with the old store id fails",
        ),
        pytest.param(
            "feed_replaced_larger",
            lambda r: next(e for e in r["commands"] if e["argv"][0] == "status")["envelope"]["data"].update(store_id=None),
            "status: store",
            id="a status without the new store id fails",
        ),
        pytest.param(
            "feed_replaced_larger", lambda r: r["streams"][0]["lines"].pop(1), "feed:", id="a feed missing a new event fails"
        ),
        pytest.param(
            "feed_replaced_smaller", lambda r: _hello(r).update(cursor_reset=False), "hello:", id="a smaller new head not reset fails"
        ),
        pytest.param(
            "feed_replaced_smaller",
            lambda r: _hello(r).update(store_id=_snapshot(r)["store_id"]),
            "hello: store",
            id="a smaller replaced database with the old store id fails",
        ),
        pytest.param(
            "feed_from_now", lambda r: _hello(r).update(head=0), "hello:", id="a from-now hello not at the snapshot's head fails"
        ),
        pytest.param(
            "feed_from_now",
            lambda r: r["streams"][0]["lines"].insert(1, _one_shot(r)[0] | {"gseq": 1}),
            "feed:",
            id="a from-now feed with backlog fails",
        ),
        pytest.param(
            "feed_refusals",
            lambda r: next(e for e in r["commands"] if e["argv"][:2] == ["watch", "--all"]).update(exit_code=0),
            "am watch --all --from-now",
            id="a refusal that exits 0 fails",
        ),
        pytest.param(
            "feed_refusals", lambda r: _snapshot(r, 1).update(as_of_seq=0), "snapshots: head", id="a refusal that moves head fails"
        ),
        pytest.param(
            "feed_since_seq_resume",
            lambda r: _one_shot(r)[-1].update(payload={}),
            "feeds:",
            id="followers that differ from one read since write 2 fail",
        ),
        pytest.param(
            "feed_since_seq_resume",
            lambda r: _hello(r, 1).update(cursor_reset=True),
            "hellos:",
            id="a resume from a read gseq that resets fails",
        ),
        pytest.param(
            "feed_snapshot_race",
            lambda r: r["observed"]["properties"]["snapshot 1"].update(partition=False),
            "observed.properties['snapshot 1']",
            id="a snapshot whose feed is not the rest fails",
        ),
        pytest.param(
            "feed_snapshot_race",
            lambda r: r["streams"].append(r["streams"][0]),
            "streams:",
            id="a recorded racing follower fails",
        ),
    ],
)
def test_each_check_names_its_failure(name, change, start):
    value = _recording(name)
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_race_keeps_its_properties_not_its_timing():
    value = _recording("feed_snapshot_race")

    assert {name: sorted(held) for name, held in value["observed"]["properties"].items()} == {
        "snapshot 1": sorted(RACE_PROPERTIES),
        "snapshot 2": sorted(RACE_PROPERTIES),
    }
    assert [stream["argv"][:3] for stream in value["streams"]] == [["watch", "--all", "--follow"]]
    kept = [["run", "--card"], ["run", "--card"], ["runs", "--all-projects"], ["watch", "--all"]]
    assert [entry["argv"][:2] for entry in value["commands"]] == kept


def test_the_refusals_are_am_s_four_rows():
    value = _recording("feed_refusals")

    refused = [entry["argv"][2:] for entry in value["commands"] if entry["argv"][:2] == ["watch", "--all"]]
    assert refused == [list(args) for _, args in REFUSED_ARGS]
    ids = ["from-now-without-follow", "from-now-with-since-seq", "from-now-with-since", "since-seq-below-0"]
    assert [row_id for row_id, _ in REFUSED_ARGS] == ids
