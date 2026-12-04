"""The replay's support for the contract and feed families (the seams, the form a check reads, the new expectations, the
help pins and the renamed backup mask) does what it says, without running `unlit`."""

import copy
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from tests.scenario import contract_reads, feed_contract
from tests.scenario.replay_seams import (
    CONTRACT_NAMES,
    SEAMS,
    as_am_read,
    check_form,
    reads_as_am,
    replace_unlit_database,
    stamp_read_as_am,
)
from tests.scenario.replay_subject import as_am, mask_unlit_backups


@pytest.mark.parametrize("text, expected", [
    pytest.param("run 'x' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
                 "run 'x' is not in the projection (`agent-manager runs --all-projects` lists the ones that are)",
                 id="the-runs-refusal"),
    pytest.param("no card 'c' in run 'r1' (`unlit status r1` lists the cards that are)",
                 "no card 'c' in run 'r1' (`agent-manager status r1` lists the cards that are)", id="the-bracketed-status"),
    pytest.param("nothing to pick up (found: s1=done); `unlit status r1` shows the run as it stands",
                 "nothing to pick up (found: s1=done); `agent-manager status r1` shows the run as it stands",
                 id="the-resume-refusal"),
    pytest.param("/tmp/x/sandbox/data/unlit/backups/unlit-20261204T184137Z.db",
                 "/tmp/x/sandbox/data/am/backups/am-20261204T184137Z.db", id="the-default-backup"),
    pytest.param("r1 is running; `unlit status r1` shows it", "r1 is running; `am status r1` shows it",
                 id="a-plain-status-is-as-am"),
    pytest.param("data/unlit/runs/r1", "data/am/runs/r1", id="any-other-text-is-as-am"),
])
def test_as_am_read_renames_each_form_back(text, expected):
    assert as_am_read(text) == expected


def test_as_am_read_rebuilds_lists_and_dicts_and_leaves_its_input():
    value = {"(`unlit runs": ["(`unlit runs", 3, None, {"unlit": True}]}
    kept = copy.deepcopy(value)

    renamed = as_am_read(value)

    assert (renamed, value) == ({"(`agent-manager runs": ["(`agent-manager runs", 3, None, {"am": True}]}, kept)


@pytest.mark.parametrize("name, form", [
    pytest.param("contract_status", as_am_read, id="a-contract-scenario"),
    pytest.param("contract_am", as_am_read, id="the-first-contract-scenario"),
    pytest.param("feed_refusals", as_am, id="a-feed-scenario"),
    pytest.param("one_card_run", as_am, id="a-replayed-scenario-of-card-03-5-9-1"),
])
def test_check_form_reads_the_contract_scenarios_with_the_read_renames(name, form):
    assert check_form(name) is form


def test_the_contract_names_are_the_twelve_contract_scenarios():
    assert sorted(CONTRACT_NAMES) == sorted(
        f"contract_{part}"
        for part in ("am", "run", "status", "runs", "events", "logs", "watch", "backup", "resume", "pause", "cancel", "reset")
    )


@pytest.mark.parametrize("seam", [
    pytest.param(seam, id=f"{name}-{seam.name}") for name, seams in SEAMS.items() for seam in seams
])
def test_each_seam_names_an_attribute_its_owner_has(seam):
    assert (seam.name in seam.owner) if isinstance(seam.owner, dict) else hasattr(seam.owner, seam.name)


def test_every_contract_scenario_has_its_inline_check_read_as_am():
    reading = {name for name, seams in SEAMS.items() for seam in seams if seam.wrap is reads_as_am}

    assert reading == CONTRACT_NAMES


def test_a_check_read_as_am_is_given_the_body_in_ams_form():
    seen: list[object] = []

    reads_as_am(lambda body: seen.append(body) or [])({"message": "(`unlit runs` lists the ones that are)"})

    assert seen == [{"message": "(`agent-manager runs` lists the ones that are)"}]


def test_the_stamp_seam_reads_unlits_default_backup_as_ams():
    near = stamp_read_as_am(contract_reads.stamp_near)
    at = datetime(2026, 12, 4, 18, 41, 37, tzinfo=UTC)

    assert (
        near("/d/backups/unlit-20261204T184137Z.db", at, at),
        near("/d/backups/other-20261204T184137Z.db", at, at),
        near(None, at, at),
    ) == (True, False, False)


def test_the_replaced_database_seam_removes_runs_db_and_its_siblings_only(tmp_path):
    folder = tmp_path / "agent-manager"
    folder.mkdir()
    for name in ("runs.db", "runs.db-wal", "runs.db-shm", "unlit.db"):
        (folder / name).write_text("", encoding="utf-8")
    feed = SimpleNamespace(sandbox=SimpleNamespace(data_home=tmp_path))

    replace_unlit_database(feed)
    replace_unlit_database(feed)

    assert sorted(path.name for path in folder.iterdir()) == ["unlit.db"]


@pytest.mark.parametrize("name", ["feed_replaced_larger", "feed_replaced_smaller"])
def test_the_replaced_feeds_remove_unlits_store(name):
    assert [seam.wrap(feed_contract.Feed.replace_database) for seam in SEAMS[name]] == [replace_unlit_database]


@pytest.mark.parametrize("value, expected", [
    pytest.param("<tmp>/sandbox/data/unlit/backups/unlit-20261204T184137Z.db",
                 "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db", id="the-default-backup"),
    pytest.param({"unlit-20261204T184137Z.db": ["unlit-20261204T184137Z.db", 7]}, {"unlit-<stamp>.db": ["unlit-<stamp>.db", 7]},
                 id="in-keys-and-lists"),
    pytest.param("unlit-2026.db", "unlit-2026.db", id="not-a-stamp"),
    pytest.param("xunlit-20261204T184137Z.db", "xunlit-20261204T184137Z.db", id="not-after-a-letter"),
    pytest.param("unlit-20261204T184137Z.dbx", "unlit-20261204T184137Z.dbx", id="not-before-a-letter"),
    pytest.param("am-20261204T184137Z.db", "am-20261204T184137Z.db", id="not-ams-name"),
])
def test_the_renamed_backup_mask(value, expected):
    kept = copy.deepcopy(value)

    assert (mask_unlit_backups(value), value) == (expected, kept)
