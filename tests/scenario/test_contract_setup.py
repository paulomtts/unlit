"""What the contract families share, without `am`: the data-folder probe, labels, the four kinds of clause on
hand-built entries, the folders a command names, and the labelled log against a stand-in `uv`."""

import shutil
import sys
from pathlib import Path

import pytest

from tests.scenario.contract_setup import (
    BLANK,
    CONTRACT_BOARD,
    Holds,
    Log,
    Row,
    add_cards,
    answered,
    by_label,
    canceled_card_run,
    clear_marks,
    contract_failures,
    created_failures,
    data_tree,
    entry_of,
    example_entry,
    example_value,
    expect_failures,
    expects_of,
    filled,
    flatten,
    git_only_dir,
    help_text,
    labels_failures,
    meets,
    missing_dir,
    names_of,
    numbered,
    plain_dir,
    prettied,
    pretty_failures,
    probed,
    refusal,
    repo_file,
    run_listed,
    run_shown,
    same_refusal,
    second_repo,
    usage,
)
from tests.scenario.drive import Pin, RecordingError
from tests.scenario.fake_claude import HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.masking import mask
from tests.scenario.sandbox import brd, build_sandbox, git

FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
"""A commit a faked pin claims; no real checkout is at it."""

ROOT = Path("/tmp/unlit-contract-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

CARD = "0affffff-0000-4000-8000-000000000001"
RUN = "20261130T120001Z-0a0a0a0a"


def _entry(argv, exit_code, envelope=None, stdout=None, stderr=""):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": envelope, "stdout": stdout, "stderr": stderr}


def _value(commands, labels, cards=None, names=None, **observed):
    return {"cards": cards or {"s1": CARD}, "commands": commands, "observed": {"labels": labels, "names": names or {}, **observed}}


def _with_uv(tmp_path, script):
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    uv = tools / "uv"
    uv.write_text(f"#!{sys.executable}\nimport json, os, sys, pathlib\n{script}\n", encoding="utf-8")
    uv.chmod(0o755)
    return build_sandbox(tmp_path / "sandbox", search_path=str(tools))


def test_data_tree_lists_the_data_folder_relative_to_the_data_home(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    absent = data_tree(sandbox)
    (sandbox.data_home / "agent-manager").mkdir()
    empty = data_tree(sandbox)
    (sandbox.data_home / "agent-manager" / "runs" / "r1").mkdir(parents=True)
    (sandbox.data_home / "agent-manager" / "am.db").write_text("", encoding="utf-8")
    (sandbox.data_home / "other.txt").write_text("", encoding="utf-8")

    nested = data_tree(sandbox)

    assert (absent, empty) == ([], ["agent-manager"])
    assert nested == ["agent-manager", "agent-manager/am.db", "agent-manager/runs", "agent-manager/runs/r1"]


def test_by_label_finds_a_command_and_a_missing_label_is_a_failure():
    first, second = _entry(["a"], 0, {"ok": True, "data": {}}), _entry(["b"], 0, {"ok": True, "data": {}})
    value = _value([first, second], ["one", "two"])

    assert by_label(value, "two") is second
    assert by_label(value, "three") is None
    assert entry_of(value, "three") == BLANK
    assert expect_failures(value, "three", answered()) == ["label: three missing"]


@pytest.mark.parametrize(
    "labels, failure",
    [
        pytest.param(["one"], "labels: ['one'] for 2 commands, expected one label per command", id="fewer labels than commands"),
        pytest.param(["one", "one"], "labels: ['one'] repeated, expected each label once", id="a repeated label"),
        pytest.param(None, "labels: None for 2 commands, expected one label per command", id="no labels"),
    ],
)
def test_the_label_check_names_what_is_wrong(labels, failure):
    entry = _entry(["a"], 0, {"ok": True, "data": {}})

    assert labels_failures(_value([entry, entry], labels)) == [failure]


def test_flatten_reads_a_boxed_wrapped_panel_as_one_line():
    text = "\n Usage: am resume [OPTIONS] RUN_ID\n\n╭─ Options ─╮\n│ --verify  TEXT  the recorded │\n│ suite is used   │\n╰──────╯\n"

    assert flatten(text) == "Usage: am resume [OPTIONS] RUN_ID ╭─ Options ─╮ --verify TEXT the recorded suite is used ╰──────╯"


def test_a_help_clause_reads_fragments_and_forbidden_words_on_the_flattened_text():
    stdout = "\n Usage: am run [OPTIONS]\n\n│ --verify  TEXT  the recorded │\n│ suite is used │\n"
    entry = _entry(["run", "--help"], 0, stdout=stdout)

    assert meets(entry, help_text("recorded suite is used", "--verify", absent=("--engine",)), {})
    assert not meets(entry, help_text("--verify", absent=("suite is",)), {})
    assert not meets(_entry(["run", "--help"], 0, stdout="no usage line\n│ --verify │"), help_text("--verify"), {})
    assert not meets(_entry(["run", "--help"], 2, stdout=stdout), help_text("--verify"), {})


def test_a_usage_clause_wants_exit_2_no_envelope_and_its_words_on_stderr():
    entry = _entry(["run"], 2, stdout="", stderr="Usage: am run [OPTIONS]\n│ Error: Missing option '--branch-prefix'. │\n")

    assert meets(entry, usage("--branch-prefix"), {})
    assert not meets(entry, usage("--branch-prefix", absent=("Missing",)), {})
    assert not meets({**entry, "stderr": ""}, usage("--branch-prefix"), {})
    assert not meets({**entry, "stdout": '{"ok": false'}, usage("--branch-prefix"), {})
    assert not meets(_entry(["run"], 3, {"ok": False, "error": {"type": "E", "message": "--branch-prefix"}}), usage("--branch-prefix"), {})


def test_a_refusal_clause_reads_its_fragments_in_the_message_with_names_filled():
    message = f"run '{RUN}' is not in the projection"
    entry = _entry(["status", RUN], 3, {"ok": False, "error": {"type": "UnknownRunError", "message": message}})

    assert meets(entry, refusal("UnknownRunError", "run '{R}' is not in the projection"), {"R": RUN})
    assert not meets(entry, refusal("UnknownRunError", "run '{R}' is not in the projection"), {"R": "other"})
    assert not meets(entry, refusal("RepoDirError"), {})
    assert not meets(entry, refusal("UnknownRunError", exit_code=1), {})


def test_an_answered_clause_wants_its_exit_code_and_ok_true():
    escalated = _entry(["run"], 1, {"ok": True, "data": {"status": "escalated"}})

    assert meets(escalated, answered(1), {})
    assert not meets(escalated, answered(), {})
    assert not meets(_entry(["run"], 1, {"ok": False, "error": {"type": "E", "message": "m"}}), answered(1), {})


def test_filled_leaves_a_fragment_whose_name_is_unknown_as_written():
    assert filled("card {s2} and run {R}", {"s2": CARD, "R": RUN}) == f"card {CARD} and run {RUN}"
    assert filled("card {nobody}", {}) == "card {nobody}"


def test_names_of_joins_the_cards_and_the_observed_names():
    value = _value([], [], cards={"s1": CARD}, names={"R": RUN})

    assert names_of(value) == {"s1": CARD, "R": RUN}


def test_numbered_keeps_a_single_label_and_numbers_a_table():
    assert numbered("help", ["x"]) == [("help", "x")]
    assert numbered("form", ["x", "y"]) == [("form-1", "x"), ("form-2", "y")]


def test_created_and_pretty_failures_start_with_their_label():
    value = _value([], [], created={"probe": ["agent-manager"], "clean": []}, pretty={"p": False, "q": True})

    assert created_failures(value, ["probe", "clean", "gone"]) == [
        "probe: created ['agent-manager'], expected nothing",
        "gone: created None, expected nothing",
    ]
    assert pretty_failures(value, ["p", "q"]) == ["p: pretty False, expected the envelope indented by two with sorted keys"]


def test_same_refusal_ignores_only_the_heartbeat_age():
    def claimed(age):
        return _entry(["run"], 3, {"ok": False, "error": {"type": "ClaimedError", "message": f"(pid 7 on h, heartbeat {age}s ago)"}})

    assert same_refusal(claimed("0"), claimed("1.5"))
    assert not same_refusal(
        claimed("0"), _entry(["run"], 3, {"ok": False, "error": {"type": "ClaimedError", "message": "(pid 8 on h, heartbeat 0s ago)"}})
    )


def test_run_listed_and_run_shown_read_ids_or_nothing():
    listing = _entry(["runs"], 0, {"ok": True, "data": {"runs": [{"id": "a"}, {"id": "b"}]}})
    status = _entry(["status"], 0, {"ok": True, "data": {"run": {"id": "a"}}})

    assert (run_listed(listing), run_shown(status)) == (["a", "b"], "a")
    assert (run_listed(BLANK), run_shown(BLANK)) == ([], None)


@pytest.mark.parametrize(
    "expect",
    [
        pytest.param(help_text("--verify", absent=("--engine",)), id="help"),
        pytest.param(usage("unset", absent=("SECRET",)), id="usage"),
        pytest.param(refusal("UnknownRunError", "run '{R}' is", "{s1}"), id="refusal"),
        pytest.param(answered(1), id="answered"),
    ],
)
def test_an_example_entry_meets_its_expect_raw_and_masked(expect):
    names = {"R": RUN, "s1": CARD}
    value = example_value({"s1": CARD}, {"R": RUN}, {"only": expect})

    assert meets(example_entry(["x"], expect, names), expect, names)
    assert contract_failures(value, {"only": expect}) == []
    assert contract_failures(mask(value, ROOT), {"only": expect}) == []


def test_contract_failures_names_every_broken_clause_by_its_label():
    expects = {"help": help_text("--verify"), "gone": refusal("UnknownRunError", "{R}")}
    value = example_value({"s1": CARD}, {"R": RUN}, expects, created=("gone",), pretty=("gone",))
    value["commands"][1]["exit_code"] = 99
    value["observed"]["created"]["gone"] = ["agent-manager"]
    value["observed"]["pretty"]["gone"] = False

    failures = contract_failures(value, expects, created=("gone",), pretty=("gone",))

    assert [failure.split(":")[0] for failure in failures] == ["gone", "gone", "gone"]


def test_clear_marks_removes_a_pair_s_hold_and_release_markers(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    holds = Holds(sandbox, [(CARD, "implement")])
    for suffix in (HOLD_SUFFIX, RELEASE_SUFFIX):
        (holds.folder / f"{short_id(CARD)}.implement{suffix}").write_text("1", encoding="utf-8")

    clear_marks(holds, CARD)
    clear_marks(holds, CARD)

    assert sorted(path.name for path in holds.folder.iterdir()) == []


def test_the_folders_a_command_names(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    plain, missing, file = plain_dir(sandbox.base), missing_dir(sandbox.base), repo_file(sandbox.base)
    only_git = git_only_dir(sandbox, sandbox.base)

    assert (plain.is_dir(), list(plain.iterdir())) == (True, [])
    assert not missing.exists()
    assert file.is_file()
    assert git(sandbox.env, only_git, "branch", "--show-current").strip() == "main"
    assert sorted(path.name for path in only_git.iterdir()) == [".git"]


def test_a_second_repository_is_a_board_on_main_in_the_first_sandbox_s_environment(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    second = second_repo(sandbox, sandbox.base)
    cards = add_cards(second, [("M2", "Second milestone", None), ("t1", "Second subtask", "M2")])

    assert second.root == sandbox.base / "second"
    assert (second.env, second.data_home) == (sandbox.env, sandbox.data_home)
    assert git(sandbox.env, second.root, "branch", "--show-current").strip() == "main"
    assert [card["id"] for card in brd(second, "list")] == [cards["M2"], cards["t1"]]
    assert [card["id"] for card in brd(sandbox, "list")] == []


def test_the_contract_board_has_a_milestone_story_four_subtasks_and_a_loose_card(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    cards = add_cards(sandbox, CONTRACT_BOARD)

    parents = {card["id"]: card["parent_id"] for card in brd(sandbox, "list")}
    assert list(cards) == ["M", "S", "s1", "s2", "s3", "s4", "loose"]
    assert [parents[cards[name]] for name in ("M", "S", "s1", "s4", "loose")] == [None, cards["M"], cards["S"], cards["S"], None]


def test_rows_give_their_expects_and_which_are_probed_or_pretty():
    rows = (
        Row("a", ("status",), answered()),
        Row("b", ("runs",), answered(), probe=True),
        Row("c", ("status", "--pretty"), refusal("E"), pretty=True),
    )

    assert expects_of(rows) == {"a": answered(), "b": answered(), "c": refusal("E")}
    assert (probed(rows), prettied(rows)) == (["b"], ["c"])


def test_a_row_runs_with_its_names_filled_its_folder_and_its_switches(tmp_path):
    script = "print(json.dumps({'ok': True, 'data': {'argv': sys.argv[5:], 'cwd': os.getcwd(), 'env': os.environ.get('AM_VERIFY_JSON')}}))"
    sandbox = _with_uv(tmp_path, script)
    log = Log(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT))
    row = Row("one", ("status", "{R}", "--repo-dir", "{root}"), answered(), switches=(("AM_VERIFY_JSON", '["a"]'),), cwd="{here}")

    entry = log.row(row, {"R": RUN, "root": "/r", "here": str(tmp_path)})

    assert entry["envelope"]["data"] == {"argv": ["status", RUN, "--repo-dir", "/r"], "cwd": str(tmp_path.resolve()), "env": '["a"]'}
    assert log.labels == ["one"]


def test_the_log_labels_probes_and_reads_pretty_output(tmp_path):
    script = (
        "folder = pathlib.Path(os.environ['XDG_DATA_HOME']) / 'agent-manager'\n"
        "if 'make' in sys.argv: folder.mkdir(parents=True, exist_ok=True)\n"
        "envelope = {'ok': True, 'data': {'cwd': os.getcwd()}}\n"
        "print(json.dumps(envelope, indent=2 if '--pretty' in sys.argv else None, sort_keys=True))"
    )
    sandbox = _with_uv(tmp_path, script)
    log = Log(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT))

    log.probe("quiet", "runs")
    log.probe("makes", "runs", "make", cwd=tmp_path)
    log.pretty_run("indented", "runs", "--pretty")
    log.run("plain", "runs")
    log.name("R", RUN)

    observed = log.observed(extra=1)
    assert observed == {
        "labels": ["quiet", "makes", "indented", "plain"],
        "created": {"quiet": [], "makes": ["agent-manager"]},
        "pretty": {"indented": True},
        "names": {"R": RUN},
        "extra": 1,
    }
    assert log.commands[1]["envelope"]["data"]["cwd"] == str(tmp_path.resolve())
    with pytest.raises(RecordingError, match="label plain is used twice"):
        log.run("plain", "runs")


def test_a_canceled_setup_run_is_released_only_once_the_run_applied_the_cancel(tmp_path):
    held = f"{short_id(CARD)}.implement"
    script = (
        "import time\n"
        "args, state = sys.argv[5:], pathlib.Path(os.environ['XDG_DATA_HOME'])\n"
        "def say(data): print(json.dumps({'ok': True, 'data': data}))\n"
        "if args[0] == 'run':\n"
        "    holds = pathlib.Path(os.environ['FAKE_CLAUDE_HOLD_DIR'])\n"
        "    (state / 'started').write_text('')\n"
        f"    (holds / '{held}{HOLD_SUFFIX}').write_text(str(os.getpid()))\n"
        f"    while not (holds / '{held}{RELEASE_SUFFIX}').exists(): time.sleep(0.01)\n"
        "    say({'status': 'canceled' if (state / 'applied').exists() else 'done'})\n"
        "elif args[0] == 'runs':\n"
        "    say({'runs': [{'id': 'r1'}] if (state / 'started').exists() else []})\n"
        "elif args[0] == 'cancel':\n"
        "    say({})\n"
        "else:\n"
        "    probes = state / 'probes'\n"
        "    seen = len(probes.read_text()) if probes.exists() else 0\n"
        "    probes.write_text('.' * (seen + 1))\n"
        "    if seen >= 2: (state / 'applied').write_text('')\n"
        "    applied = (state / 'applied').exists()\n"
        "    say({'run': {'id': 'r1', 'status': 'canceled' if applied else 'started'},\n"
        "         'control': {'requests': [{'command': 'cancel', 'handled_at': 'now' if applied else None}]}})"
    )
    sandbox = _with_uv(tmp_path, script)

    (cancel, finished), run_id = canceled_card_run(sandbox, Pin(tmp_path / "pin", FAKE_PIN_COMMIT), CARD)

    assert (run_id, cancel["argv"][:2], finished["envelope"]["data"]) == ("r1", ["cancel", "r1"], {"status": "canceled"})
