import json

import pytest

from unlit.modules.runs.application.logic.verify_commands import FROM_ENV_OPTION, VERIFY_VARIABLE, verify_commands
from unlit.modules.runs.domain.errors import RunFlagError

HOSTILE = ["pytest -k 'not slow'", 'echo "q"', "back\\slash", "a\nb", "café", ""]
NOT_A_LIST = "UNLIT_VERIFY_JSON is not a JSON list of strings"
EXCLUSIVE = "--verify and --verify-from-env are exclusive"


def test_the_variable_and_the_option():
    assert (VERIFY_VARIABLE, FROM_ENV_OPTION) == ("UNLIT_VERIFY_JSON", "--verify-from-env")


@pytest.mark.parametrize("verify, raw", [
    pytest.param((), None, id="nothing"),
    pytest.param(("uv run pytest", "ruff check"), None, id="verify-in-order"),
    pytest.param(("uv run pytest",), "not json at all", id="a-stray-raw-is-not-read"),
    pytest.param((), '["SECRET", 1]', id="a-stray-bad-raw-is-not-refused"),
])
def test_without_the_flag_the_suite_is_verify(verify, raw):
    assert verify_commands(verify, from_env=False, raw=raw) == verify


@pytest.mark.parametrize("raw, suite", [
    pytest.param(json.dumps(HOSTILE), tuple(HOSTILE), id="hostile-values-round-trip"),
    pytest.param("[]", (), id="empty-list"),
    pytest.param('["uv run pytest"]', ("uv run pytest",), id="one"),
])
def test_with_the_flag_the_suite_is_the_variable_s_list(raw, suite):
    assert verify_commands((), from_env=True, raw=raw) == suite


@pytest.mark.parametrize("verify, raw, message", [
    pytest.param(("x",), "[]", EXCLUSIVE, id="with-verify"),
    pytest.param(("x",), None, EXCLUSIVE, id="with-verify-and-unset"),
    pytest.param((), None, "--verify-from-env needs UNLIT_VERIFY_JSON, and it is unset", id="unset"),
    pytest.param((), "", NOT_A_LIST, id="empty-string"),
    pytest.param((), "SECRET", NOT_A_LIST, id="not-json"),
    pytest.param((), '{"a": "SECRET"}', NOT_A_LIST, id="an-object"),
    pytest.param((), '"SECRET"', NOT_A_LIST, id="a-string"),
    pytest.param((), "null", NOT_A_LIST, id="null"),
    pytest.param((), '["SECRET", 1]', NOT_A_LIST, id="a-non-string-item"),
    pytest.param((), '[["SECRET"]]', NOT_A_LIST, id="a-nested-list"),
])
def test_a_bad_from_env_is_refused_and_never_echoes_the_value(verify, raw, message):
    with pytest.raises(RunFlagError) as caught:
        verify_commands(verify, from_env=True, raw=raw)

    assert (caught.value.option, caught.value.message, "SECRET" in str(caught.value)) == ("--verify-from-env", message, False)
