from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.logic.brief import FEEDBACK_HEADING, PROCESS_SAFETY_BLOCK, compose_brief
from unlit.modules.workflow.application.logic.dispatch import (
    append_feedback,
    broken_gate_message,
    build_dispatch,
    exit_verdict,
    resolve_target,
    timeout_for,
)
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessAssignment, ProcessEnd, Target, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet", "fake": "fake-model"}, max_attempts=2)
EXPLORER = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY)
FAKE_ONLY = RoleBundle(
    name="explorer",
    system="Standing instructions for explorer.\n",
    policy=Policy(allowed_tools=["Read"], default_model={"fake": "fake-model"}, max_attempts=2),
)
TDD = "# Test-driven development\n\n## Red\n\nWrite the failing test.\n"
ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
LIMIT = LimitHit("session", None, "You've hit your session limit")
TIMED_OUT = Verdict("harness_error", detail="the harness timed out and was killed after 1.2s", timed_out=True)
BROKEN_TAIL_RAISED = (
    "; a gate returns None to pass or a mapping verdict to fail, so this is a broken gate rather than a failed attempt"
)
BROKEN_TAIL_RETURNED = (
    "; a gate returns None to pass or a mapping verdict to fail, and anything else would be read as a pass by accident"
)


@pytest.mark.parametrize("harness_map, harnesses, then", [
    pytest.param({"explorer": HarnessAssignment(harness="fake", model="chosen-model")}, {"claude", "fake"},
                 Target("fake", "chosen-model"), id="an explicit harness assignment wins"),
    pytest.param({}, {"claude"}, Target("claude", "sonnet"),
                 id="an unassigned role falls back to the default harness and its policy model"),
])
def test_resolve_target(harness_map, harnesses, then):
    assert resolve_target(EXPLORER, harness_map, harnesses, default_harness="claude", phase="explore") == then


@pytest.mark.parametrize("role, harness_map, harnesses, reason", [
    pytest.param(EXPLORER, {"explorer": HarnessAssignment(harness="codex", model="o-whatever")}, {"fake", "claude"},
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: claude, fake)",
                 id="a harness with no adapter is a named engine error"),
    pytest.param(EXPLORER, {}, set(),
                 "role 'explorer' is routed to harness 'claude', which has no adapter (adapters: none)",
                 id="no adapters at all lists none"),
    pytest.param(FAKE_ONLY, {}, {"claude", "fake"},
                 "role 'explorer' has no default model for harness 'claude' in its policy.toml (it has: fake) and the "
                 "run's harness_map assigns none",
                 id="a role with no default model for the harness is a named engine error"),
])
def test_resolve_target_refuses(role, harness_map, harnesses, reason):
    with pytest.raises(EngineError) as caught:
        resolve_target(role, harness_map, harnesses, default_harness="claude", phase="explore")

    assert (caught.value.phase, caught.value.reason) == ("explore", reason)


def test_build_dispatch_points_at_the_attempt_folders_result_file():
    built = build_dispatch(
        target=Target("fake", "fake-model"),
        role=EXPLORER,
        cwd=Path("/w/task-bf8e415b"),
        prompt_path=ATTEMPT / "prompt.txt",
        attempt_dir=ATTEMPT,
        timeout=90.0,
    )

    assert built == Dispatch(
        harness="fake",
        model="fake-model",
        role="explorer",
        cwd=Path("/w/task-bf8e415b"),
        prompt_path=ATTEMPT / "prompt.txt",
        result_path=ATTEMPT / "result.json",
        timeout=90.0,
    )


@pytest.mark.parametrize("end, then", [
    pytest.param(ProcessEnd(None, True, 1.25, None), TIMED_OUT, id="a timeout is a harness error marked timed out"),
    pytest.param(ProcessEnd(None, True, 1.25, LIMIT), TIMED_OUT, id="a timeout drops a limit"),
    pytest.param(ProcessEnd(2, False, 1.25, None), Verdict("harness_error", detail="the harness exited 2"),
                 id="a non-zero exit is a harness error not timed out"),
    pytest.param(ProcessEnd(1, False, 1.25, LIMIT), Verdict("harness_error", detail="the harness exited 1", limit=LIMIT),
                 id="a non-zero exit carries its limit hit"),
    pytest.param(ProcessEnd(1, False, 1.25, None), Verdict("harness_error", detail="the harness exited 1"),
                 id="a non-zero exit without a limit has none"),
    pytest.param(ProcessEnd(None, False, 1.25, None), Verdict("harness_error", detail="the harness exited None"),
                 id="a missing exit code that is not a timeout is a harness error"),
    pytest.param(ProcessEnd(0, False, 1.25, None), None, id="a clean exit leaves the verdict to the result file"),
    pytest.param(ProcessEnd(0, False, 1.25, LIMIT), None, id="a clean exit drops a limit"),
])
def test_exit_verdict(end, then):
    assert exit_verdict(end) == then


@pytest.mark.parametrize("brief, feedback, then", [
    pytest.param("the brief\n", ["fix the tests"],
                 "the brief\n\n## feedback on the previous attempt\nfix the tests\n",
                 id="one block follows the brief under the heading"),
    pytest.param("the brief", ["first", "second"],
                 f"the brief\n\n{FEEDBACK_HEADING}\nfirst\n\n{FEEDBACK_HEADING}\nsecond\n",
                 id="blocks keep their order, one heading each"),
    pytest.param("\n\nthe brief\n\nmore\n\n", ["\nline one\n\nline two\n\n"],
                 "the brief\n\nmore\n\n## feedback on the previous attempt\nline one\n\nline two\n",
                 id="surrounding newlines are stripped and interior text kept"),
    pytest.param("the brief\n\n\n", [], "the brief\n", id="no feedback is the brief with one newline"),
])
def test_append_feedback(brief, feedback, then):
    assert append_feedback(brief, feedback) == then


def test_append_feedback_follows_the_process_safety_block():
    role = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY,
                      methodology={"test-driven-development.md": TDD})
    brief = compose_brief(role, RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n"))

    retry = append_feedback(brief, ["first complaint", "second complaint"])

    assert retry.startswith(brief)
    assert retry.count(PROCESS_SAFETY_BLOCK) == 1
    assert retry.index(PROCESS_SAFETY_BLOCK) < retry.index(FEEDBACK_HEADING)
    assert retry.count(FEEDBACK_HEADING) == 2


@pytest.mark.parametrize("detail, then", [
    pytest.param({"gate": "raising_gate", "reason": "raised", "error": RuntimeError("the gate itself is broken")},
                 "phase 'explore' gate 'raising_gate' raised RuntimeError: the gate itself is broken" + BROKEN_TAIL_RAISED,
                 id="a gate that raised names the error class and message"),
    pytest.param({"gate": "chatty_gate", "reason": "not_a_mapping", "returned_type": "str"},
                 "phase 'explore' gate 'chatty_gate' returned str" + BROKEN_TAIL_RETURNED,
                 id="a gate that returned something else names the type"),
])
def test_broken_gate_message(detail, then):
    assert broken_gate_message("explore", detail) == then


@pytest.mark.parametrize("phase, overrides, run_default, declared, then", [
    pytest.param("explore", {"explore": 120.0}, 600.0, None, 120.0, id="the phase override wins"),
    pytest.param("spec", {"explore": 120.0}, 600.0, None, 600.0, id="the run default is next"),
    pytest.param("explore", {}, None, None, 1800.0, id="neither is 1800"),
    pytest.param("spec", {"explore": 120.0}, None, None, 1800.0, id="only another phase's override is 1800"),
    pytest.param("explore", {"integrate": 300.0}, 600.0, None, 600.0, id="an override for another phase is not read"),
    pytest.param("explore", {"explore": 2.0}, 2.5, None, 2.0, id="a sub-floor override passes through"),
    pytest.param("spec", {"explore": 2.0}, 2.5, None, 2.5, id="a sub-floor run default passes through"),
    pytest.param("implement", {"implement": 120.0}, None, 3600.0, 120.0, id="an override beats the declared limit"),
    pytest.param("implement", {}, 600.0, 3600.0, 3600.0, id="the declared limit beats the run default"),
    pytest.param("implement", {}, None, 60.0, 60.0, id="the declared limit beats 1800"),
    pytest.param("implement", {"explore": 5.0}, None, 90.0, 90.0, id="another phase's override does not beat it"),
])
def test_timeout_for(phase, overrides, run_default, declared, then):
    assert timeout_for(phase, overrides, run_default, declared) == then
