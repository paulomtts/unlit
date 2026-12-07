"""The replay's support for the contract and feed families (the seams, the form a check reads, the new expectations, the
help pins and the renamed backup mask) does what it says, without running `unlit`."""

import copy
import importlib.metadata
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from tests.scenario import contract_reads, feed_contract, recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS
from tests.scenario.replay_help import HELP_TEXTS
from tests.scenario.replay_seams import (
    CONTRACT_NAMES,
    SEAMS,
    as_am_read,
    check_form,
    reads_as_am,
    replace_unlit_database,
    stamp_read_as_am,
)
from tests.scenario.replay_subject import REPLAYED, as_am, mask_unlit_backups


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


INSTALLED = importlib.metadata.version("unlit")
"""The version of the `unlit` this interpreter runs."""

CONTRACT_REFUSALS = frozenset({
    "contract_cancel", "contract_events", "contract_logs", "contract_pause", "contract_reset", "contract_resume",
    "contract_run", "contract_runs", "contract_status", "contract_watch",
})
"""The recordings holding a refusal that names `agent-manager`."""

FOLLOWED = frozenset({
    "feed_snapshot_race", "feed_cursor_above_head", "feed_cursor_at_head", "feed_replaced_larger", "feed_replaced_smaller",
    "feed_from_now", "feed_since_seq_resume", "detached_board_pause_resume", "detached_milestone_pause_resume",
})
"""The recordings holding a follower's hello."""

CONTRACT_HELPS = frozenset({
    "contract_am", "contract_run", "contract_status", "contract_runs", "contract_events", "contract_logs",
    "contract_watch", "contract_pause", "contract_cancel", "contract_reset",
})
"""The recordings whose help commands `HELP_TEXTS` pins."""

NEW_SCOPES: dict[str, frozenset[str]] = {
    "refusals-name-unlit": CONTRACT_REFUSALS,
    "board-error-argv": frozenset({"board_down_comments", "contract_run"}),
    "board-init-names-unlit": frozenset({"contract_run"}),
    "store-file": frozenset({"contract_backup"}),
    "backup-name": frozenset({"contract_backup"}),
    "hello-version": FOLLOWED,
    "help-text": CONTRACT_HELPS,
    "usage-width": frozenset({"contract_resume", "contract_run"}),
}
"""Each expectation of this card, to every recording whose expected form it changes."""


@pytest.mark.parametrize("name, before, after", [
    pytest.param("refusals-name-unlit", "run 'r' is not in the projection (`agent-manager runs` lists the ones that are)",
                 "run 'r' is not in the projection (`unlit runs` lists the ones that are)", id="refusals-rewrites-a-refusal"),
    pytest.param("refusals-name-unlit", "<tmp>/sandbox/data/agent-manager/runs", "<tmp>/sandbox/data/agent-manager/runs",
                 id="refusals-leaves-a-path"),
    pytest.param("board-error-argv", "no card, issue, or document with id nope (argv=['brd', 'show', 'nope'], exit_code=1)",
                 "no card, issue, or document with id nope", id="board-error-argv-drops-the-command-line"),
    pytest.param("board-error-argv", "a message (argv is a word here)", "a message (argv is a word here)",
                 id="board-error-argv-leaves-a-look-alike"),
    pytest.param("board-init-names-unlit", "no registered project at or above <tmp>/x; run `brd init` there",
                 "no registered project at or above <tmp>/x; run `unlit init` there", id="board-init-rewrites-the-refusal"),
    pytest.param("board-init-names-unlit", {"subject": "brd init"}, {"subject": "brd init"},
                 id="board-init-leaves-a-commit-subject"),
    pytest.param("store-file", "refused (no_database): <tmp>/sandbox/data/unlit/unlit.db; nothing has been written",
                 "refused (no_database): <tmp>/sandbox/data/unlit/runs.db; nothing has been written", id="store-file-rewrites-the-store"),
    pytest.param("store-file", "<tmp>/sandbox/project/unlit.db", "<tmp>/sandbox/project/unlit.db",
                 id="store-file-leaves-another-unlit-db"),
    pytest.param("backup-name", {"path": "<tmp>/sandbox/data/unlit/backups/am-<stamp>.db"},
                 {"path": "<tmp>/sandbox/data/unlit/backups/unlit-<stamp>.db"}, id="backup-name-rewrites-the-default"),
    pytest.param("backup-name", {"path": "<tmp>/sandbox/b1.db"}, {"path": "<tmp>/sandbox/b1.db"},
                 id="backup-name-leaves-a-given-target"),
    pytest.param("hello-version", [{"event": "watch", "unlit": "0.2.0", "head": 3}], [{"event": "watch", "am": INSTALLED, "head": 3}],
                 id="hello-version-gives-the-key-am-and-the-installed-version"),
    pytest.param("hello-version", [{"event": "lease_acquired", "unlit": "0.2.0"}], [{"event": "lease_acquired", "unlit": "0.2.0"}],
                 id="hello-version-leaves-another-event"),
])
def test_each_new_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)


def test_each_new_expectation_changes_only_the_recordings_it_names():
    changed: dict[str, set[str]] = {name: set() for name in NEW_SCOPES}
    for path in sorted(recording.RECORDINGS_DIR.glob("*.json")):
        renamed = as_unlit(recording.load(path))
        value: object = {key: item for key, item in renamed.items() if key != "am"}
        for expectation in EXPECTATIONS:
            rewritten = expectation.rewrite(value)
            if expectation.name in changed and rewritten != value:
                changed[expectation.name].add(path.stem)
            value = rewritten

    assert changed == {name: set(scope) for name, scope in NEW_SCOPES.items()}


BOX_LINE = "│ x" + " " * 99 + "│"
"""A 103-character box line padded with spaces before its edge."""

NARROWED = "│ x" + " " * 96 + "│"
"""`BOX_LINE` at the terminal's 100 characters."""

TEXT_LINE = "│" + "y" * 101 + "│"
"""A 103-character box line with text up to its edge."""


@pytest.mark.parametrize("name, before, after", [
    pytest.param("help-text", {"argv": ["status", "--help"], "stdout": "am's help"},
                 {"argv": ["status", "--help"], "stdout": HELP_TEXTS[("status", "--help")]}, id="help-text-pins-a-help-command"),
    pytest.param("help-text", {"argv": ["status"], "stdout": "x"}, {"argv": ["status"], "stdout": "x"},
                 id="help-text-leaves-another-command"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 2, "stderr": f"Usage: unlit run\n{BOX_LINE}\n"},
                 {"argv": ["run"], "exit_code": 2, "stderr": f"Usage: unlit run\n{NARROWED}\n"}, id="usage-width-trims-the-padding"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 2, "stderr": f"{TEXT_LINE}\n"},
                 {"argv": ["run"], "exit_code": 2, "stderr": f"{TEXT_LINE}\n"}, id="usage-width-leaves-a-line-of-text"),
    pytest.param("usage-width", {"argv": ["run"], "exit_code": 0, "stderr": f"{BOX_LINE}\n"},
                 {"argv": ["run"], "exit_code": 0, "stderr": f"{BOX_LINE}\n"}, id="usage-width-leaves-another-exit"),
])
def test_each_help_and_width_expectation_rewrites_only_its_form(name, before, after):
    expectation = {each.name: each for each in EXPECTATIONS}[name]
    kept = copy.deepcopy(before)

    rewritten = expectation.rewrite(before)

    assert (rewritten, before) == (after, kept)


def _help_argvs() -> set[tuple[str, ...]]:
    return {
        tuple(entry["argv"])
        for name in REPLAYED
        for entry in recording.load(recording.RECORDINGS_DIR / f"{name}.json").get("commands", [])
        if entry["argv"][-1:] == ["--help"]
    }


def test_every_help_pin_is_a_help_command_of_a_replayed_recording():
    assert set(HELP_TEXTS) - _help_argvs() == set()


def test_every_help_command_of_a_replayed_recording_is_pinned():
    assert _help_argvs() - set(HELP_TEXTS) == set()
