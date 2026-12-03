"""Unit: how verification commands become argument lists, which ids a command is handed, and its child's environment."""

import re

import pytest

from unlit.modules.workflow.application.logic.command_plan import (
    CARD_ID_ENV,
    RUN_ID_ENV,
    argv_for,
    child_environment,
    id_overlay,
    is_none_like,
    plan_commands,
    plan_explore_commands,
)

REDIRECT = "uv run pytest -k 'not slow' > /tmp/out"
REDIRECT_ARGV = ["uv", "run", "pytest", "-k", "not slow", ">", "/tmp/out"]
MYPY = ("uv run mypy", ["uv", "run", "mypy"])
RUFF = ("uv run ruff check", ["uv", "run", "ruff", "check"])
RUFF_FORMAT = ("uv run ruff format --check", ["uv", "run", "ruff", "format", "--check"])
UNSPLITTABLE = "verify.run_suite could not split command \"uv run 'mypy\": No closing quotation"
NONE_LIKE = [
    "none",
    "None",
    "NONE (CLAUDE.md: there is no separate lint or typecheck command)",
    "none - this repo has no typecheck",
    "n/a",
    "N/A: nothing to run",
    "null",
    "nil",
]
MALFORMED_EXPLORE = [
    None,
    "nonsense",
    7,
    [],
    {},
    {"other": {"typecheck": "uv run mypy"}},
    {"verification": None},
    {"verification": "uv run mypy"},
    {"verification": ["uv run mypy"]},
    {"verification": {}},
    {"verification": {"typecheck": None, "lint": None}},
]
CLEAN = {"PATH": "/usr/bin", "UNLIT_TEST_SENTINEL": "kept"}
STALE = {**CLEAN, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}
BOTH = {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"}


def _refused(message: str):
    return pytest.raises(ValueError, match=f"^{re.escape(message)}$")


@pytest.mark.parametrize("command, argv", [
    pytest.param("", None, id="the empty string is skipped"),
    pytest.param("   \t", None, id="a blank string is skipped"),
    pytest.param([], None, id="an empty list is skipped"),
    pytest.param((), None, id="an empty tuple is skipped"),
    pytest.param("echo hi", ["echo", "hi"], id="a string is split on whitespace"),
    pytest.param(REDIRECT, REDIRECT_ARGV, id="quoted words and a redirect stay argv words"),
    pytest.param("echo a ; touch b", ["echo", "a", ";", "touch", "b"], id="a semicolon is an argv word"),
    pytest.param(("echo", "hi"), ["echo", "hi"], id="a tuple of strings becomes a list"),
    pytest.param(["echo", "hi there"], ["echo", "hi there"], id="a list of strings is used as given"),
])
def test_argv_for(command, argv):
    assert argv_for(command) == argv


@pytest.mark.parametrize("command, message", [
    pytest.param("uv run 'mypy", UNSPLITTABLE, id="an unclosed quote is refused"),
    pytest.param(["echo", 7], "verify.run_suite needs a command of strings, got ['echo', 7]",
                 id="a sequence with a non-string is refused"),
    pytest.param(7, "verify.run_suite needs a command string or argv, got 7", id="an int is refused"),
    pytest.param(b"echo hi", "verify.run_suite needs a command string or argv, got b'echo hi'", id="bytes are refused not decoded"),
    pytest.param(bytearray(b"echo"), "verify.run_suite needs a command string or argv, got bytearray(b'echo')",
                 id="a bytearray is refused not decoded"),
    pytest.param(None, "verify.run_suite needs a command string or argv, got None", id="none is refused"),
    pytest.param({"echo": "hi"}, "verify.run_suite needs a command string or argv, got {'echo': 'hi'}", id="a dict is refused"),
])
def test_argv_for_refuses_a_malformed_command(command, message):
    with _refused(message):
        argv_for(command)


def test_an_unsplittable_command_chains_the_split_error():
    with _refused(UNSPLITTABLE) as raised:
        argv_for("uv run 'mypy")
    assert isinstance(raised.value.__cause__, ValueError)
    assert str(raised.value.__cause__) == "No closing quotation"


@pytest.mark.parametrize("commands, planned", [
    pytest.param(["", "   ", "echo hi", []], [("echo hi", ["echo", "hi"])], id="blank and empty entries are dropped"),
    pytest.param((("echo", "hi"),), [(("echo", "hi"), ["echo", "hi"])], id="an argv entry stays a tuple beside its list"),
    pytest.param([REDIRECT], [(REDIRECT, REDIRECT_ARGV)], id="a redirect and quoted words stay argv words"),
    pytest.param(["none"], [("none", ["none"])], id="a none-like command of the card is planned as given"),
    pytest.param(["a b", "c"], [("a b", ["a", "b"]), ("c", ["c"])], id="entries keep their order"),
    pytest.param([], [], id="no commands plan nothing"),
])
def test_plan_commands_keeps_entries_in_order_and_drops_blanks(commands, planned):
    assert plan_commands(commands) == planned


@pytest.mark.parametrize("commands, message", [
    pytest.param(7, "verify.run_suite needs a sequence of commands, got 7", id="an int is not a sequence of commands"),
    pytest.param(None, "verify.run_suite needs a sequence of commands, got None", id="none is not a sequence of commands"),
    pytest.param("echo hi", "verify.run_suite needs a sequence of commands, got 'echo hi'",
                 id="a bare string is never split into letters"),
    pytest.param(b"x", "verify.run_suite needs a sequence of commands, got b'x'", id="bytes are not a sequence of commands"),
    pytest.param(["echo hi", 7], "verify.run_suite needs a command string or argv, got 7",
                 id="a later wrong-typed entry refuses the whole list"),
    pytest.param([["echo", 7]], "verify.run_suite needs a command of strings, got ['echo', 7]",
                 id="an argv entry with a non-string is refused"),
])
def test_plan_commands_refuses_a_malformed_list_before_planning_any(commands, message):
    with _refused(message):
        plan_commands(commands)


@pytest.mark.parametrize("command, none_like", [
    *[pytest.param(text, True, id=f"{text!r} is none-like") for text in NONE_LIKE],
    pytest.param("  none", True, id="leading whitespace is allowed"),
    pytest.param("nonexistent-checker --strict", False, id="a program starting with none letters is not"),
    pytest.param("uv run mypy", False, id="a real command is not"),
    pytest.param("", False, id="the empty string is not"),
    pytest.param(7, False, id="an int is not"),
    pytest.param(["none"], False, id="a list holding none is not"),
])
def test_is_none_like(command, none_like):
    assert is_none_like(command) is none_like


@pytest.mark.parametrize("explore, planned", [
    pytest.param({"verification": {"fullSuite": ["uv run pytest"], "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}},
                 [MYPY, RUFF], id="typecheck comes before lint and fullSuite is ignored"),
    pytest.param({"verification": {"typecheck": "uv run mypy", "lint": ["uv run ruff check", "uv run ruff format --check"]}},
                 [MYPY, RUFF, RUFF_FORMAT], id="every lint entry is planned in list order"),
    pytest.param({"verification": {"full_suite": ["uv run pytest", "uv run pytest tests/e2e"], "typecheck": "uv run mypy",
                                   "lint": ["uv run ruff check"]}},
                 [MYPY, RUFF], id="the snake case dump is read and full_suite is ignored"),
    pytest.param({"verification": {"typecheck": "", "lint": []}}, [], id="an empty typecheck and an empty lint plan nothing"),
    pytest.param({"verification": {"typecheck": "   ", "lint": ["", "  ", "uv run ruff check"]}}, [RUFF],
                 id="a blank typecheck and blank lint entries are skipped"),
    *[pytest.param({"verification": {"typecheck": text, "lint": [text, "uv run ruff check"]}}, [RUFF],
                   id=f"the none-like {text!r} is skipped as typecheck and as a lint entry") for text in NONE_LIKE],
    pytest.param({"verification": {"typecheck": "", "lint": ("none", "uv run ruff check")}}, [RUFF],
                 id="a tuple lint has its none-like entries removed"),
    pytest.param({"verification": {"typecheck": "nonexistent-checker --strict", "lint": []}},
                 [("nonexistent-checker --strict", ["nonexistent-checker", "--strict"])],
                 id="a program that merely starts with none letters is planned"),
    *[pytest.param(explore, [], id=f"the malformed or absent explore {explore!r} plans nothing") for explore in MALFORMED_EXPLORE],
])
def test_plan_explore_commands(explore, planned):
    assert plan_explore_commands(explore) == planned


@pytest.mark.parametrize("verification, message", [
    pytest.param({"typecheck": "", "lint": [7]}, "verify.run_suite needs a command string or argv, got 7",
                 id="a lint entry that is an int"),
    pytest.param({"typecheck": "", "lint": ["uv run ruff check", ["ruff", 7]]},
                 "verify.run_suite needs a command of strings, got ['ruff', 7]", id="a lint argv entry with a non-string"),
    pytest.param({"typecheck": 7, "lint": []}, "verify.run_suite needs a command string or argv, got 7",
                 id="a typecheck that is an int"),
    pytest.param({"typecheck": "", "lint": 7}, "verify.run_suite needs a sequence of commands, got 7", id="a lint that is an int"),
    pytest.param({"typecheck": "", "lint": "uv run ruff check"},
                 "verify.run_suite needs a sequence of commands, got 'uv run ruff check'",
                 id="a bare string lint is never split into letters"),
    pytest.param({"typecheck": "uv run 'mypy", "lint": []}, UNSPLITTABLE, id="an unsplittable typecheck"),
])
def test_plan_explore_commands_refuses_a_wrong_typed_entry(verification, message):
    with _refused(message):
        plan_explore_commands({"verification": verification})


@pytest.mark.parametrize("run_id, card, overlay", [
    pytest.param(None, "c-1", {"UNLIT_CARD_ID": "c-1"}, id="only the card"),
    pytest.param("r-1", None, {"UNLIT_RUN_ID": "r-1"}, id="only the run"),
    pytest.param("", "c-1", {"UNLIT_CARD_ID": "c-1"}, id="an empty run id is absent"),
    pytest.param("r-1", "   ", {"UNLIT_RUN_ID": "r-1"}, id="a blank card is absent"),
    pytest.param("", "", {}, id="two empty ids give nothing"),
    pytest.param("   ", "\t", {}, id="two blank ids give nothing"),
    pytest.param(None, "  ", {}, id="no run and a blank card give nothing"),
    pytest.param(None, None, {}, id="no ids give nothing"),
    pytest.param("r-1", "c-1", BOTH, id="both ids with the run first"),
    pytest.param(" r-1 ", "c-1\n", {"UNLIT_RUN_ID": " r-1 ", "UNLIT_CARD_ID": "c-1\n"}, id="a present id is kept as given"),
])
def test_id_overlay(run_id, card, overlay):
    assert list(id_overlay(run_id, card).items()) == list(overlay.items())


@pytest.mark.parametrize("run_id, card, message", [
    pytest.param(None, 123, "verify.run_suite needs card to be a string, got 123", id="an int card"),
    pytest.param(["r-1"], None, "verify.run_suite needs run_id to be a string, got ['r-1']", id="a list run id"),
    pytest.param(None, b"c-1", "verify.run_suite needs card to be a string, got b'c-1'", id="a bytes card"),
    pytest.param(7, b"c-1", "verify.run_suite needs run_id to be a string, got 7", id="both wrong names the run id"),
])
def test_id_overlay_refuses_a_non_string_id(run_id, card, message):
    with _refused(message):
        id_overlay(run_id, card)


@pytest.mark.parametrize("parent, overlay, child", [
    pytest.param(CLEAN, BOTH, {**CLEAN, **BOTH}, id="both ids are overlaid and every other key is kept"),
    pytest.param(STALE, BOTH, {**CLEAN, **BOTH}, id="the overlay replaces stale inherited ids"),
    pytest.param(STALE, None, CLEAN, id="no overlay never leaks an inherited id"),
    pytest.param(STALE, {"UNLIT_CARD_ID": "c-1"}, {**CLEAN, "UNLIT_CARD_ID": "c-1"},
                 id="one overlaid id still drops the other inherited one"),
    pytest.param({}, None, {}, id="an empty parent and no overlay give an empty child"),
    pytest.param({}, BOTH, BOTH, id="an empty parent gives only the overlay"),
    pytest.param(CLEAN, {"EXTRA": "x"}, {**CLEAN, "EXTRA": "x"}, id="an overlay key other than the ids is applied"),
    pytest.param(CLEAN, {}, CLEAN, id="an empty overlay changes nothing"),
])
def test_child_environment(parent, overlay, child):
    assert child_environment(parent, overlay) == child


def test_child_environment_leaves_its_inputs_alone():
    parent = dict(STALE)
    overlay = {"UNLIT_CARD_ID": "c-1"}
    child = child_environment(parent, overlay)
    bare = child_environment(parent, None)
    child["PATH"] = "changed"
    bare["PATH"] = "changed"
    assert (parent, overlay) == (STALE, {"UNLIT_CARD_ID": "c-1"})
    assert (child is not parent, bare is not parent) == (True, True)


def test_the_id_variables_speak_as_unlit():
    assert (RUN_ID_ENV, CARD_ID_ENV) == ("UNLIT_RUN_ID", "UNLIT_CARD_ID")
