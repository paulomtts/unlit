"""The read commands' contract checks without `am`: each hand-built passing value passes raw and masked, each label's
clause broken alone fails naming the label, and each further clause names its failure."""

import copy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.scenario.contract_reads import (
    BACKUP_CREATED,
    BACKUP_EXPECTS,
    BACKUP_PRETTY,
    CASES,
    CHECKS,
    EVENTS_CREATED,
    EVENTS_EXPECTS,
    LOGS_CREATED,
    LOGS_EXPECTS,
    RUNS_CREATED,
    RUNS_EXPECTS,
    SCENARIOS,
    STATUS_CREATED,
    STATUS_EXPECTS,
    STATUS_PRETTY,
    WATCH_CREATED,
    WATCH_EXPECTS,
    stamp_near,
)
from tests.scenario.contract_setup import example_value
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-contract_reads-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
SECOND = f"{ROOT}/sandbox/second"
BACKUPS = f"{ROOT}/sandbox/data/agent-manager/backups"

NAMES = ("M", "S", "s1", "s2", "s3", "s4", "loose", "M2", "S2", "t1")
CARDS = {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}
RUN_R = "20261130T120001Z-0a0a0a0a"
RUN_B = "20261130T120002Z-0b0b0b0b"
PLACES = {"R": RUN_R, "B": RUN_B, "root_resolved": PROJECT, "second_resolved": SECOND}


def _ids(*run_ids):
    return {"runs": [{"id": run_id} for run_id in run_ids]}


def _status(run_id, repo_dir=PROJECT):
    return {"run": {"id": run_id, "repo_dir": repo_dir}}


def _status_value():
    data = {
        **{label: _ids(RUN_R) for label in ("scoped-runs", "dotted-runs", "under-lock-runs")},
        **{label: _status(RUN_R) for label in ("scoped-status", "machine-wide-plain", "cwd-latest", "relative-repo", "under-lock")},
        "machine-wide": _status(RUN_B, SECOND),
    }
    return example_value(
        CARDS, PLACES, STATUS_EXPECTS, created=STATUS_CREATED, pretty=STATUS_PRETTY, data=data, observed={"store_created": True}
    )


def _runs_value():
    both = {"runs": [{"id": RUN_B, "project": {"repo_dir": SECOND}}, {"id": RUN_R, "project": {"repo_dir": PROJECT}}]}
    data = {
        "all-projects-no-db": _ids(),
        "empty-unknown": _ids(),
        "all-projects": both,
        "all-projects-missing": _ids(RUN_B, RUN_R),
        "before-other-all": _ids(RUN_R),
    }
    return example_value(CARDS, PLACES, RUNS_EXPECTS, created=RUNS_CREATED, data=data)


def _events_value():
    events = {"events": [{"seq": 1, "gseq": 1, "event": "run_upsert"}]}
    data = {"here": events, "there": copy.deepcopy(events), "escalations-empty-1": {"events": []}, "escalations-empty-2": {"events": []}}
    return example_value(CARDS, PLACES, EVENTS_EXPECTS, created=EVENTS_CREATED, data=data)


def _logs_value():
    return example_value(CARDS, PLACES, LOGS_EXPECTS, created=LOGS_CREATED)


def _watch_value():
    return example_value(CARDS, PLACES, WATCH_EXPECTS, created=WATCH_CREATED)


def _backup_value():
    names = {"b1": f"{ROOT}/sandbox/b1.db", "b2": f"{ROOT}/sandbox/b2.db", "backups": BACKUPS}
    data = {
        "explicit": {"path": names["b1"], "size_bytes": 4096},
        "default": {"path": f"{BACKUPS}/am-20261130T120000Z.db", "size_bytes": 4096},
        "pretty": {"path": names["b2"], "size_bytes": 4096},
    }
    observed = {"size_matches": True, "default_stamp_near": True}
    return example_value(CARDS, names, BACKUP_EXPECTS, created=BACKUP_CREATED, pretty=BACKUP_PRETTY, data=data, observed=observed)


VALUES = {
    "contract_status": (_status_value, STATUS_EXPECTS),
    "contract_runs": (_runs_value, RUNS_EXPECTS),
    "contract_events": (_events_value, EVENTS_EXPECTS),
    "contract_logs": (_logs_value, LOGS_EXPECTS),
    "contract_watch": (_watch_value, WATCH_EXPECTS),
    "contract_backup": (_backup_value, BACKUP_EXPECTS),
}


def _index(value, label):
    return value["observed"]["labels"].index(label)


def _data(value, label):
    return value["commands"][_index(value, label)]["envelope"]["data"]


def test_the_cases_are_named_in_order_and_registered():
    assert [case.name for case in CASES] == list(VALUES)
    assert list(SCENARIOS) == list(CHECKS) == list(VALUES)


@pytest.mark.parametrize("name", list(VALUES))
def test_a_passing_value_passes_raw_and_masked(name):
    value = VALUES[name][0]()

    assert CHECKS[name](value) == []
    assert CHECKS[name](mask(value, ROOT)) == []


@pytest.mark.parametrize(
    "name, label",
    [pytest.param(name, label, id=f"{name}-{label}") for name, (_, expects) in VALUES.items() for label in expects],
)
def test_each_label_s_clause_names_its_label(name, label):
    value = VALUES[name][0]()
    value["commands"][_index(value, label)]["exit_code"] = 99

    assert [failure for failure in CHECKS[name](value) if failure.startswith(f"{label}:")] != []


def _set(path, item):
    def change(value):
        *keys, last = path
        target = value["observed"] if keys == ["observed"] else _data(value, keys[0])
        target[last] = item

    return change


def _other_run_listed(value):
    _data(value, "scoped-runs")["runs"].append({"id": RUN_B})


def _pretty_differs(value):
    value["commands"][_index(value, "machine-wide-pretty")]["envelope"]["error"]["message"] += "!"


def _created(label):
    def change(value):
        value["observed"]["created"][label] = ["agent-manager"]

    return change


def _there_differs(value):
    _data(value, "there")["events"].append({"seq": 2, "gseq": 2, "event": "run_end"})


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("contract_status", _other_run_listed, "scoped-runs:", id="status-another-repo-s-run-listed"),
        pytest.param("contract_status", _set(["machine-wide", "run"], {"id": RUN_R}), "machine-wide:", id="status-machine-wide-wrong-run"),
        pytest.param(
            "contract_status",
            _set(["machine-wide", "run"], {"id": RUN_B, "repo_dir": PROJECT}),
            "machine-wide:",
            id="status-machine-wide-wrong-repo",
        ),
        pytest.param("contract_status", _pretty_differs, "machine-wide-pretty:", id="status-pretty-differs"),
        pytest.param(
            "contract_status",
            _set(["observed", "pretty"], {"machine-wide-pretty": False}),
            "machine-wide-pretty:",
            id="status-not-indented",
        ),
        pytest.param("contract_status", _set(["observed", "store_created"], False), "store_created:", id="status-no-store-made"),
        pytest.param("contract_status", _created("other-repo-reset"), "other-repo-reset:", id="status-a-refusal-that-wrote"),
        pytest.param(
            "contract_runs",
            _set(["all-projects", "runs"], [{"id": RUN_R, "project": {"repo_dir": PROJECT}}]),
            "all-projects:",
            id="runs-one-project-only",
        ),
        pytest.param("contract_runs", _set(["before-other-all", "runs"], []), "before-other-all:", id="runs-before-other-empty"),
        pytest.param("contract_runs", _set(["empty-unknown", "runs"], [{"id": RUN_R}]), "empty-unknown:", id="runs-unknown-repo-not-empty"),
        pytest.param("contract_events", _there_differs, "there:", id="events-working-directory-matters"),
        pytest.param(
            "contract_events",
            _set(["escalations-empty-2", "events"], [{"seq": 1}]),
            "escalations-empty-2:",
            id="events-escalations-not-empty",
        ),
        pytest.param("contract_logs", _created("unknown-repo-3"), "unknown-repo-3:", id="logs-follow-created-something"),
        pytest.param("contract_watch", _created("all-before"), "all-before:", id="watch-all-made-the-store"),
        pytest.param("contract_backup", _set(["observed", "size_matches"], False), "explicit:", id="backup-size-differs"),
        pytest.param("contract_backup", _set(["explicit", "path"], f"{ROOT}/sandbox/other.db"), "explicit:", id="backup-wrong-path"),
        pytest.param("contract_backup", _set(["observed", "default_stamp_near"], False), "default:", id="backup-stamp-far"),
        pytest.param("contract_backup", _set(["default", "path"], f"{ROOT}/sandbox/am-x.db"), "default:", id="backup-default-elsewhere"),
        pytest.param("contract_backup", _created("no-database"), "no-database:", id="backup-made-the-data-folder"),
    ],
)
def test_each_further_clause_names_its_failure(name, change, start):
    value = VALUES[name][0]()
    change(value)

    failures = CHECKS[name](value)

    assert [failure for failure in failures if failure.startswith(start)] != [], failures


@pytest.mark.parametrize(
    "path, expected",
    [
        pytest.param("/d/agent-manager/backups/am-20261130T120005Z.db", True, id="inside the window"),
        pytest.param("/d/agent-manager/backups/am-20261130T120000Z.db", True, id="the first second of the window"),
        pytest.param("/d/agent-manager/backups/am-20261130T115959Z.db", False, id="before the command"),
        pytest.param("/d/agent-manager/backups/am-20261130T120011Z.db", False, id="after the command"),
        pytest.param("/d/agent-manager/backups/am-<stamp>.db", False, id="already masked"),
        pytest.param(None, False, id="no path"),
    ],
)
def test_stamp_near_wants_the_stamp_between_the_two_readings(path, expected):
    started = datetime(2026, 11, 30, 12, 0, 0, 400000, tzinfo=UTC)
    ended = datetime(2026, 11, 30, 12, 0, 10, 900000, tzinfo=UTC)

    assert stamp_near(path, started, ended) is expected
