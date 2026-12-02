import dataclasses
import inspect
import re
import typing
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from tests.modules.harness.stub_dispatch import StubDispatch
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.logic import claude
from unlit.modules.harness.domain.adapter import HarnessAdapter, LimitReporting

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

EXPECTED_PROMPT_ARGUMENT = (
    "Read /runs/run-1/9a2524a8/implement.1/prompt.md and follow the instructions in it exactly."
    " It is your complete brief for this task."
)


def _wrong_harness(harness: str) -> str:
    return (f"dispatch is routed to harness {harness!r}, not 'claude': building a 'claude' argv for it would run the wrong"
            " program against a real worktree")


def _relative(field: str, path: Path) -> str:
    return (f"Dispatch.{field} must be absolute, got {str(path)!r}: the harness starts in the worktree, so a relative path"
            " would resolve inside it -- and a result file written there gets committed (D4 keeps it outside)")


def test_the_adapter_satisfies_both_protocols_structurally():
    members = typing.get_protocol_members(HarnessAdapter) | typing.get_protocol_members(LimitReporting)

    for member in members:
        assert hasattr(claude, member), member
    assert list(inspect.signature(claude.build_command).parameters) == ["d"]
    assert typing.get_type_hints(claude.build_command) == typing.get_type_hints(HarnessAdapter.build_command)
    assert list(inspect.signature(claude.limit_hit).parameters) == ["text", "now"]
    assert typing.get_type_hints(claude.limit_hit) == typing.get_type_hints(LimitReporting.limit_hit)


def test_the_name_is_the_one_key_routing_and_policy_both_use():
    assert claude.name == "claude"
    assert claude.build_command(StubDispatch(harness=claude.name))[0] == "claude"


def test_capabilities_is_a_frozenset_of_non_empty_strings():
    assert isinstance(claude.capabilities, frozenset)
    assert claude.capabilities
    for capability in claude.capabilities:
        assert isinstance(capability, str) and capability.strip()
    assert claude.capabilities == frozenset({"bash", "edit"})


def test_build_command_returns_the_whole_expected_argv():
    assert claude.build_command(StubDispatch()) == [
        "claude",
        "--model",
        "sonnet",
        "--dangerously-skip-permissions",
        "-p",
        EXPECTED_PROMPT_ARGUMENT,
    ]


def test_the_argv_is_a_list_of_plain_strings():
    argv = claude.build_command(StubDispatch())

    assert type(argv) is list
    for word in argv:
        assert type(word) is str


@pytest.mark.parametrize("model", [
    pytest.param("a-model-that-ships-in-2030", id="unknown-alias"),
    pytest.param("", id="empty"),
])
def test_the_model_is_passed_through_verbatim(model):
    argv = claude.build_command(StubDispatch(model=model))

    assert argv[argv.index("--model") + 1] == model
    assert len(argv) == 6


def test_the_prompt_is_referenced_by_path_and_never_opened():
    prompt = Path("/nonexistent/prompt.md")

    argv = claude.build_command(StubDispatch(prompt_path=prompt))

    assert str(prompt) in argv[-1]
    assert argv[-1] == claude.PROMPT_INSTRUCTION.format(path=prompt)


def test_the_argv_carries_no_cwd_and_no_timeout():
    d = StubDispatch()

    argv = claude.build_command(d)

    joined = " ".join(argv)
    for forbidden in ("--cwd", "--add-dir", "--directory", "-C", "--timeout"):
        assert forbidden not in argv
    assert str(d.cwd) not in joined
    assert str(d.result_path) not in joined


def test_build_command_is_pure():
    d = StubDispatch()
    before = dataclasses.replace(d)

    first = claude.build_command(d)
    second = claude.build_command(d)

    assert first == second
    assert first is not second
    assert d == before


@pytest.mark.parametrize("harness", [
    pytest.param("codex", id="another-harness"),
    pytest.param("Claude", id="another-case"),
    pytest.param("claude ", id="trailing-space"),
])
def test_build_command_refuses_a_dispatch_for_another_harness(harness):
    with pytest.raises(ValueError, match=re.escape(_wrong_harness(harness))):
        claude.build_command(StubDispatch(harness=harness))


@pytest.mark.parametrize("field, value", [
    pytest.param("cwd", Path("wt/9a2524a8"), id="cwd"),
    pytest.param("prompt_path", Path("prompt.md"), id="prompt-path"),
    pytest.param("result_path", Path("result.json"), id="result-path"),
])
def test_build_command_refuses_a_relative_path(field, value):
    with pytest.raises(ValueError, match=re.escape(_relative(field, value))):
        claude.build_command(StubDispatch(**{field: value}))


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"harness": "codex", "cwd": Path("wt")}, _wrong_harness("codex"), id="wrong-harness-before-relative-cwd"),
    pytest.param({"cwd": Path("wt"), "prompt_path": Path("prompt.md"), "result_path": Path("result.json")},
                 _relative("cwd", Path("wt")), id="cwd-before-prompt-path-and-result-path"),
    pytest.param({"prompt_path": Path("prompt.md"), "result_path": Path("result.json")},
                 _relative("prompt_path", Path("prompt.md")), id="prompt-path-before-result-path"),
])
def test_the_first_failed_check_is_the_one_reported(overrides, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        claude.build_command(StubDispatch(**overrides))


def test_an_absolute_path_with_dot_dot_is_accepted_as_it_is():
    prompt = Path("/runs/run-1/../run-2/prompt.md")

    argv = claude.build_command(StubDispatch(cwd=Path("/repo/wt/../wt-2"), prompt_path=prompt))

    assert argv[-1] == claude.PROMPT_INSTRUCTION.format(path="/runs/run-1/../run-2/prompt.md")


def test_a_prompt_path_with_spaces_and_quotes_is_not_escaped():
    weird = Path("/runs/run 1/o'brien's plan/prompt.md")

    argv = claude.build_command(StubDispatch(prompt_path=weird))

    assert str(weird) in argv[-1]
    assert "\\" not in argv[-1]
    assert '"' not in argv[-1]


def test_a_model_that_looks_like_a_flag_stays_its_own_argv_element():
    argv = claude.build_command(StubDispatch(model="--help"))

    assert argv[:3] == ["claude", "--model", "--help"]
    assert len(argv) == 6


def test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one():
    line = "You've hit your session limit · resets 10pm (UTC)"

    assert claude.limit_hit(line + "\n", NOON_ISH) == LimitHit("session", datetime(2026, 10, 7, 22, 0, tzinfo=UTC), line)
    assert claude.limit_hit("all fine\n", NOON_ISH) is None
    assert claude.limit_hit("", NOON_ISH) is None
