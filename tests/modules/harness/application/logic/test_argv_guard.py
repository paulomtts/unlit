"""Unit: `neutralize` moves every `--verify` value of `unlit run` and `unlit resume` out of argv."""
import json

import pytest

from unlit.modules.harness.application.logic.argv_guard import (
    ARGV_VISIBLE_WARNING,
    COMMANDS,
    FROM_ENV_FLAG,
    VERIFY_ENV,
    VERIFY_FLAG,
    neutralize,
)


def _moved(argv: list[str]) -> tuple[list[str], list[str]]:
    neutral = neutralize(argv, {})
    assert neutral is not None
    new_argv, new_env = neutral
    return new_argv, json.loads(new_env[VERIFY_ENV])


def test_a_verify_pair_moves_to_the_environment():
    moved = _moved(["unlit", "run", "--card", "c", "--branch-prefix", "p", "--verify", "uv run pytest"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--branch-prefix", "p"], ["uv run pytest"])


def test_the_equals_spelling_moves_to_the_environment():
    moved = _moved(["unlit", "run", "--card", "c", "--branch-prefix", "p", "--verify=uv run pytest"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--branch-prefix", "p"], ["uv run pytest"])


def test_repeated_and_mixed_spellings_keep_command_line_order():
    moved = _moved(["unlit", "run", "--verify", "a", "--card", "c", "--verify=b", "--verify", "c2"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c"], ["a", "b", "c2"])


def test_resume_keeps_the_run_id_positional():
    moved = _moved(["unlit", "resume", "R", "--verify=a", "--verify", "b"])
    assert moved == (["unlit", "resume", FROM_ENV_FLAG, "R"], ["a", "b"])


@pytest.mark.parametrize("spell", [
    pytest.param(lambda value: [VERIFY_FLAG, value], id="as a bare verify and its value"),
    pytest.param(lambda value: [f"{VERIFY_FLAG}={value}"], id="as the equals spelling"),
])
@pytest.mark.parametrize("value", [
    pytest.param("uv run pytest -k 'not slow'", id="single quotes round-trip"),
    pytest.param('echo "double"', id="double quotes round-trip"),
    pytest.param("back\\slash", id="a backslash round-trips"),
    pytest.param("line one\nline two", id="a newline round-trips"),
    pytest.param("pytest -k café", id="non-ascii round-trips"),
    pytest.param("", id="the empty string round-trips"),
])
def test_awkward_values_round_trip_through_json(spell, value):
    assert _moved(["unlit", "run", "--card", "c", *spell(value)]) == (["unlit", "run", FROM_ENV_FLAG, "--card", "c"], [value])


def test_the_equals_spelling_splits_on_the_first_equals_only():
    assert _moved(["unlit", "run", "--verify=a=b"]) == (["unlit", "run", FROM_ENV_FLAG], ["a=b"])


def test_a_bare_verify_consumes_a_following_dash_token():
    assert _moved(["unlit", "run", "--verify", "--card", "x"]) == (["unlit", "run", FROM_ENV_FLAG, "x"], ["--card"])


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", "--story", "M", "--branch-prefix", "p"], id="identity options alone are left alone"),
    pytest.param(["unlit", "resume", "R"], id="a resume with only its run id is left alone"),
    pytest.param(["unlit", "run"], id="a bare run is left alone"),
])
def test_no_verify_returns_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", FROM_ENV_FLAG, "--card", "c"], id="the flag alone leaves argv alone"),
    pytest.param(["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--verify", "x"], id="the flag beside a verify leaves argv alone"),
    pytest.param(["unlit", "resume", "R", "--verify=x", FROM_ENV_FLAG], id="the flag last leaves argv alone"),
])
def test_an_already_neutral_argv_returns_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "status", "--verify", "x"], id="status is left alone"),
    pytest.param(["unlit", "logs", "--verify=x"], id="logs is left alone"),
    pytest.param(["unlit"], id="the program alone is left alone"),
    pytest.param([], id="an empty argv is left alone"),
])
def test_other_subcommands_and_short_argv_return_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", "--card", "c", "--verify"], id="a verify last is left to the parser"),
    pytest.param(["unlit", "run", "--card", "c", "--verify", "--", "x"], id="a verify just before the terminator is left to the parser"),
    pytest.param(["unlit", "run", "--verify", "--"], id="a verify whose next token is the terminator is left to the parser"),
])
def test_a_trailing_bare_verify_returns_none(argv):
    assert neutralize(argv, {}) is None


def test_tokens_after_a_terminator_are_copied_and_never_read():
    moved = _moved(["unlit", "run", "--verify", "a", "--", "--verify", "b", FROM_ENV_FLAG])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--", "--verify", "b", FROM_ENV_FLAG], ["a"])


def test_only_a_terminator_after_it_returns_none():
    assert neutralize(["unlit", "run", "--card", "c", "--", "--verify", "x"], {}) is None


def test_an_existing_variable_is_overwritten_and_the_rest_kept():
    neutral = neutralize(["unlit", "run", "--verify", "fresh"], {VERIFY_ENV: '["stale"]', "PATH": "/bin", "HOME": "/h"})
    assert neutral is not None
    assert neutral[1] == {VERIFY_ENV: '["fresh"]', "PATH": "/bin", "HOME": "/h"}


def test_neither_input_is_mutated():
    argv = ["unlit", "run", "--card", "c", "--verify", "x"]
    environ = {VERIFY_ENV: '["stale"]', "PATH": "/bin"}
    argv_before, environ_before = list(argv), dict(environ)
    neutralize(argv, environ)
    assert (argv, environ) == (argv_before, environ_before)


def test_the_names_are_the_unlit_ones():
    assert (VERIFY_ENV, FROM_ENV_FLAG, VERIFY_FLAG, COMMANDS, ARGV_VISIBLE_WARNING) == (
        "UNLIT_VERIFY_JSON",
        "--verify-from-env",
        "--verify",
        ("run", "resume"),
        "argv: verification commands visible in the process command line",
    )
