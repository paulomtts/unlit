import dataclasses
import hashlib
from datetime import timedelta

import pytest
from pydantic import BaseModel

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT
from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN, AgentPhase, Goto, Retry, Step, Workflow

LAUNCHER = timedelta(minutes=10)
INPUTS = frozenset({"card", "explore", "branch"})


def step_fn(worktree): return {"ok": True}
def gate_ok(result): return None
def other_gate(result): return None
def other_step_fn(worktree): return {"ok": True}
def other_when(state): return True


def wf(*phases): return Workflow("t", tuple(phases))


def agent(name, **kw):
    kw.setdefault("role", "explorer")
    kw.setdefault("inputs", ("card",))
    kw.setdefault("result", None)
    return AgentPhase(name, **kw)


def check(workflow, *, role_errors=None):
    workflow.validate(launcher_timeout=LAUNCHER, input_names=INPUTS, role_errors=role_errors or {})


class ResultA(BaseModel):
    ok: bool


class ResultB(BaseModel):
    ok: bool


def test_the_launcher_margin_is_five_minutes():
    assert LAUNCHER_MARGIN == timedelta(minutes=5)


def test_defaults_match_the_declared_shape():
    step = Step("a", step_fn)
    assert (step.args, step.gates, step.best_effort, step.when, step.skip_to) == ({}, (), False, None, None)
    assert Step("a", step_fn).args is not Step("b", step_fn).args
    phase = agent("b")
    assert phase.gates == () and phase.retry is None and phase.writes is None
    assert phase.timeout == timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN and phase.on_fail is None
    assert Goto("b").max_loops == 1
    assert Retry(2, ("gate_failed",)).on == ("gate_failed",)


@pytest.mark.parametrize("record, name, value", [
    pytest.param(Step("a", step_fn), "name", "b", id="step"),
    pytest.param(agent("a"), "timeout", timedelta(0), id="agent phase"),
    pytest.param(wf(Step("a", step_fn)), "name", "u", id="workflow"),
    pytest.param(Goto("a"), "max_loops", 2, id="goto"),
    pytest.param(Retry(2, ("gate_failed",)), "max_attempts", 3, id="retry"),
])
def test_each_record_is_frozen(record, name, value):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(record, name, value)


def test_phase_names_and_lookup():
    a, b = Step("a", step_fn), agent("b")
    workflow = wf(a, b)
    assert workflow.phase_names == ("a", "b")
    assert workflow.phase("b") is b


def test_unknown_phase_lookup_lists_known_names():
    with pytest.raises(WorkflowError, match=r"no phase named 'zz'.*a, b") as info:
        wf(Step("a", step_fn), agent("b")).phase("zz")
    assert info.value.phase is None


def test_a_valid_workflow_passes():
    check(wf(Step("a", step_fn), agent("b"), agent("c", on_fail=Goto("b"))))


@pytest.mark.parametrize("phases, role_errors, needle", [
    pytest.param((Step("a", step_fn), Step("a", step_fn)), {}, "duplicate", id="duplicate"),
    pytest.param((Step("a", step_fn, skip_to="a", when=gate_ok),), {}, "skip_to", id="skip_to to itself"),
    pytest.param((Step("a", step_fn, when=gate_ok),), {}, "when", id="when without skip_to"),
    pytest.param((Step("a", step_fn, skip_to="b"), Step("b", step_fn)), {}, "when", id="skip_to without when"),
    pytest.param((agent("a", on_fail=Goto("b")), agent("b")), {}, "Goto", id="goto to a later phase"),
    pytest.param((agent("a"), agent("b", on_fail=Goto("a", max_loops=0))), {}, "max_loops", id="goto with zero loops"),
    pytest.param((agent("a", role="no_such_role"),), {"no_such_role": LookupError("no such role bundle")}, "role",
                 id="role does not load"),
    pytest.param((agent("a", inputs=("nonsense",)),), {}, "input", id="unknown input"),
    pytest.param((agent("a", timeout=timedelta(minutes=10)),), {}, "timeout", id="timeout equal to the launcher"),
    pytest.param((Step("a", step_fn), Step("b", step_fn, when=gate_ok, skip_to="a")), {}, "skip_to .* must name a later phase",
                 id="skip_to to an earlier phase"),
    pytest.param((Step("a", step_fn, when=gate_ok, skip_to="nowhere"),), {}, "skip_to .* must name a later phase",
                 id="skip_to to an unknown phase"),
    pytest.param((agent("a", on_fail=Goto("a")),), {}, "Goto .* must name an earlier phase", id="goto to itself"),
    pytest.param((agent("a"), agent("b", on_fail=Goto("nowhere"))), {}, "Goto .* must name an earlier phase",
                 id="goto to an unknown phase"),
])
def test_validate_refuses(phases, role_errors, needle):
    with pytest.raises(WorkflowError, match=needle) as info:
        check(wf(*phases), role_errors=role_errors)
    assert info.value.phase is not None


def test_duplicate_is_checked_before_any_other_rule():
    with pytest.raises(WorkflowError, match="duplicate") as info:
        check(wf(agent("a", role="no_such_role"), Step("a", step_fn)), role_errors={"no_such_role": LookupError("missing")})
    assert info.value.phase == "a"


def test_when_without_skip_to_names_both_fields():
    with pytest.raises(WorkflowError, match=r"when.*skip_to") as info:
        check(wf(Step("a", step_fn, when=gate_ok), Step("b", step_fn)))
    assert info.value.phase == "a"


def test_an_earlier_phase_name_is_a_valid_input():
    check(wf(agent("explore"), agent("spec", inputs=("explore",))))


def test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input():
    check(wf(agent("design"), agent("impl", inputs=("card", "design"))))


def test_an_input_naming_a_later_or_same_phase_is_refused():
    with pytest.raises(WorkflowError, match="input 'b' has no resolver and no earlier phase") as info:
        check(wf(agent("a", inputs=("b",)), agent("b")))
    assert info.value.phase == "a"
    with pytest.raises(WorkflowError, match="input 'a'"):
        check(wf(agent("a", inputs=("a",))))


def test_a_role_that_does_not_load_is_refused_with_its_error_chained():
    cause = LookupError("no bundle at roles/explorer")
    with pytest.raises(WorkflowError) as info:
        check(wf(agent("a")), role_errors={"explorer": cause})
    assert str(info.value) == "phase 'a': role 'explorer' does not load: no bundle at roles/explorer"
    assert info.value.phase == "a"
    assert info.value.__cause__ is cause


def test_a_role_absent_from_role_errors_counts_as_loading():
    check(wf(agent("a"), agent("b", role="planner")), role_errors={"other_role": LookupError("x")})


@pytest.mark.parametrize("phases, needle, at", [
    pytest.param((agent("a", role="broken"), agent("b", inputs=("nonsense",))), "role 'broken'", "a",
                 id="an earlier phase's role before a later phase's input"),
    pytest.param((agent("a", role="broken", inputs=("nonsense",), timeout=LAUNCHER),), "role 'broken'", "a",
                 id="role before input and timeout"),
    pytest.param((agent("a", inputs=("nonsense",), timeout=LAUNCHER),), "input 'nonsense'", "a",
                 id="input before timeout"),
    pytest.param((agent("a", timeout=LAUNCHER, on_fail=Goto("b", max_loops=0)), agent("b")), "timeout", "a",
                 id="timeout before on_fail"),
])
def test_the_first_fault_in_declared_order_is_reported(phases, needle, at):
    with pytest.raises(WorkflowError, match=needle) as info:
        check(wf(*phases), role_errors={"broken": LookupError("no bundle")})
    assert info.value.phase == at


def test_a_phase_declared_without_a_timeout_passes_against_the_default_launcher_timeout():
    wf(agent("a")).validate(launcher_timeout=timedelta(seconds=DEFAULT_TIMEOUT), input_names=INPUTS, role_errors={})


def test_timeout_just_above_the_launcher_passes():
    check(wf(agent("a", timeout=LAUNCHER + timedelta(seconds=1))))
    with pytest.raises(WorkflowError, match="timeout .* must exceed the launcher timeout"):
        check(wf(agent("a", timeout=LAUNCHER - timedelta(seconds=1))))


def base_workflow():
    return wf(Step("a", step_fn, gates=(gate_ok,)), agent("b"))


def test_digest_is_stable():
    assert base_workflow().digest() == base_workflow().digest()


@pytest.mark.parametrize("changed", [
    pytest.param(wf(agent("b"), Step("a", step_fn, gates=(gate_ok,))), id="reorder"),
    pytest.param(wf(Step("a2", step_fn, gates=(gate_ok,)), agent("b")), id="rename"),
    pytest.param(wf(Step("a", step_fn, gates=(other_gate,)), agent("b")), id="gate swap"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", retry=Retry(2, ("gate_failed",)))), id="retry"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", timeout=timedelta(minutes=31))), id="timeout"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", role="planner")), id="role"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", inputs=("card", "branch"))), id="inputs"),
])
def test_digest_is_sensitive(changed):
    assert changed.digest() != base_workflow().digest()


def test_digest_is_a_sha256_hex_string():
    digest = wf(Step("a", step_fn)).digest()
    assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest)


def test_digest_changes_when_skip_to_or_on_fail_is_retargeted():
    def skipping(target):
        return wf(Step("a", step_fn, when=gate_ok, skip_to=target), Step("b", step_fn), Step("c", step_fn))

    assert skipping("b").digest() != skipping("c").digest()

    def looping(target, max_loops=1):
        return wf(agent("a"), agent("b"), agent("c", on_fail=Goto(target, max_loops=max_loops)))

    assert looping("a").digest() != looping("b").digest()
    assert looping("a").digest() != looping("a", max_loops=2).digest()


def test_digest_ignores_args_order():
    first = wf(Step("a", step_fn, args={"x": 1, "y": 2}))
    second = wf(Step("a", step_fn, args={"y": 2, "x": 1}))
    assert first.digest() == second.digest()
    assert first.digest() != wf(Step("a", step_fn, args={"x": 1, "y": 3})).digest()


@pytest.mark.parametrize("changed", [
    pytest.param(Step("s", other_step_fn), id="run"),
    pytest.param(Step("s", step_fn, best_effort=True), id="best_effort"),
    pytest.param(Step("s", step_fn, when=other_when, skip_to="z"), id="when"),
    pytest.param(Step("s", step_fn, gates=(gate_ok, other_gate)), id="gates"),
])
def test_digest_covers_every_step_field(changed):
    base = Step("s", step_fn, when=gate_ok, skip_to="z") if changed.when else Step("s", step_fn)
    tail = (agent("z"),)
    assert wf(changed, *tail).digest() != wf(base, *tail).digest()


@pytest.mark.parametrize("name, before, after", [
    pytest.param("result", ResultA, ResultB, id="result"),
    pytest.param("writes", None, "docs/plan.md", id="writes"),
    pytest.param("gates", (gate_ok,), (other_gate,), id="gates"),
])
def test_digest_covers_every_agent_field(name, before, after):
    assert wf(agent("a", **{name: before})).digest() != wf(agent("a", **{name: after})).digest()


def critic(name, target):
    return agent(name, on_fail=Goto(target))


@pytest.mark.parametrize("phases, fresh", [
    pytest.param((Step("a", step_fn), Step("b", step_fn)), frozenset(), id="steps only"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("plan")), frozenset({"validate_spec"}),
                 id="one critic, then a phase without on_fail"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("plan"), critic("validate_plan", "plan"),
                  agent("review")),
                 frozenset({"validate_spec", "validate_plan"}), id="two critics, each looping to its own phase"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("plan"), critic("validate_plan", "spec")),
                 frozenset({"validate_plan"}), id="a later critic loops back before the earlier critic"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("plan"),
                  critic("validate_plan", "validate_spec")),
                 frozenset({"validate_plan"}), id="a later critic loops back to the earlier critic"),
])
def test_fresh_loop_after(phases, fresh):
    assert wf(*phases).fresh_loop_after() == fresh


def test_fresh_loop_after_refuses_a_later_goto_to_no_phase():
    workflow = wf(agent("spec"), critic("validate_spec", "spec"), critic("validate_plan", "nowhere"))

    with pytest.raises(ValueError, match="not in tuple"):
        workflow.fresh_loop_after()


@pytest.mark.parametrize("declared, launcher, allowance, expected", [
    pytest.param(timedelta(minutes=40), None, 0.0, 2400.0, id="no launcher keeps the declared timeout"),
    pytest.param(timedelta(minutes=40), 1800.0, 0.0, 2400.0, id="a declared timeout above launcher plus margin wins"),
    pytest.param(timedelta(minutes=40), 2100.0, 0.0, 2400.0, id="launcher plus margin equal to the declared"),
    pytest.param(timedelta(minutes=40), 7200.0, 0.0, 7500.0, id="launcher plus margin above the declared wins"),
    pytest.param(timedelta(minutes=40), 7200.0, 3600.0, 11100.0, id="the allowance is added last"),
    pytest.param(timedelta(minutes=40), None, 60.0, 2460.0, id="the allowance with no launcher"),
])
def test_a_turn_timeout_is_the_declared_or_launcher_plus_margin_then_the_allowance(declared, launcher, allowance,
                                                                                  expected):
    assert agent("a", timeout=declared).turn_timeout(launcher, allowance) == expected


@pytest.mark.parametrize("on_fail, loop, loops", [
    pytest.param(None, 0, False, id="no on_fail never loops"),
    pytest.param(Goto("a", max_loops=2), 0, True, id="first loop"),
    pytest.param(Goto("a", max_loops=2), 1, True, id="last loop of the budget"),
    pytest.param(Goto("a", max_loops=2), 2, False, id="budget spent"),
])
def test_an_agent_phase_loops_back_while_its_on_fail_budget_lasts(on_fail, loop, loops):
    assert agent("b", on_fail=on_fail).loop_back(loop) is (on_fail if loops else None)


@pytest.mark.parametrize("phase, skip_to, expected", [
    pytest.param("a", "d", ("b", "c"), id="every phase between"),
    pytest.param("a", "b", (), id="the next phase skips nothing"),
    pytest.param("b", "d", ("c",), id="from the middle"),
])
def test_skipped_between_names_the_phases_strictly_between(phase, skip_to, expected):
    workflow = wf(Step("a", step_fn), agent("b"), agent("c"), Step("d", step_fn))
    assert workflow.skipped_between(phase, skip_to) == expected


def test_the_digest_of_a_step_without_on_fail_is_what_it_was():
    workflow = wf(
        Step("a", step_fn, args={"x": 1}, gates=(gate_ok,), when=other_when, skip_to="b"),
        Step("b", step_fn, best_effort=True),
        agent("c", on_fail=Goto("a")),
    )
    records = [
        ["step", "a", f"{__name__}.step_fn", "[('x', 1)]", f"{__name__}.gate_ok", "False", f"{__name__}.other_when", "b"],
        ["step", "b", f"{__name__}.step_fn", "[]", "True", "-", "-"],
        ["agent", "c", "explorer", "card", "-", "None", "-", str(timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN),
         "Goto(phase='a', max_loops=1)"],
    ]
    expected = hashlib.sha256(b"t")
    for record in records:
        expected.update("\x1f".join(record).encode() + b"\x1e")

    assert workflow.digest() == expected.hexdigest()


@pytest.mark.parametrize("on_fail, loop, loops", [
    pytest.param(None, 0, False, id="no on_fail never loops"),
    pytest.param(Goto("a", max_loops=2), 0, True, id="first loop"),
    pytest.param(Goto("a", max_loops=2), 1, True, id="last loop of the budget"),
    pytest.param(Goto("a", max_loops=2), 2, False, id="budget spent"),
])
def test_a_step_loops_back_while_its_loop_is_below_the_cap(on_fail, loop, loops):
    assert Step("a", step_fn).on_fail is None
    assert Step("b", step_fn, on_fail=on_fail).loop_back(loop) is (on_fail if loops else None)


@pytest.mark.parametrize("phases, message", [
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("fix", 0))), "Goto max_loops must be at least 1",
                 id="zero loops"),
    pytest.param((Step("s", step_fn, on_fail=Goto("later")), agent("later")), "Goto 'later' must name an earlier phase",
                 id="a later phase"),
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("s"))), "Goto 's' must name an earlier phase",
                 id="itself"),
    pytest.param((agent("fix"), Step("s", step_fn, on_fail=Goto("nowhere"))), "Goto 'nowhere' must name an earlier phase",
                 id="an unknown phase"),
    pytest.param((agent("fix"), Step("s", step_fn, best_effort=True, on_fail=Goto("fix"))),
                 "`best_effort` and `on_fail` do not go together", id="best effort"),
])
def test_a_steps_on_fail_is_refused_when_it_cannot_loop(phases, message):
    with pytest.raises(WorkflowError) as info:
        check(wf(*phases))
    assert (str(info.value), info.value.phase) == (f"phase 's': {message}", "s")


@pytest.mark.parametrize("phases, message", [
    pytest.param((Step("s", step_fn, best_effort=True, on_fail=Goto("later", 0)), agent("later")),
                 "Goto max_loops must be at least 1", id="max_loops before earlier and best_effort"),
    pytest.param((Step("s", step_fn, best_effort=True, on_fail=Goto("later", 1)), agent("later")),
                 "Goto 'later' must name an earlier phase", id="earlier before best_effort"),
    pytest.param((Step("s", step_fn, when=other_when, on_fail=Goto("nowhere", 0)), agent("later")),
                 "`when` and `skip_to` must be given together", id="when and skip_to before on_fail"),
])
def test_a_steps_on_fail_refusals_come_in_order(phases, message):
    with pytest.raises(WorkflowError) as info:
        check(wf(*phases))
    assert (str(info.value), info.value.phase) == (f"phase 's': {message}", "s")


def test_a_step_that_loops_to_an_earlier_phase_passes():
    check(wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix", 2))))


def test_the_digest_changes_with_a_steps_on_fail():
    def looping(on_fail):
        return wf(agent("a"), agent("b"), Step("s", step_fn, on_fail=on_fail))

    assert looping(None).digest() != looping(Goto("a")).digest()
    assert looping(Goto("a")).digest() != looping(Goto("a", 2)).digest()
    assert looping(Goto("a")).digest() != looping(Goto("b")).digest()


def test_a_looping_step_resets_the_loop_of_what_follows():
    workflow = wf(agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix")), agent("after"))
    assert workflow.fresh_loop_after() == {"recheck"}


@pytest.mark.parametrize("phases, fresh", [
    pytest.param((agent("spec"), critic("validate_spec", "spec"), agent("fix"), Step("recheck", step_fn, on_fail=Goto("spec"))),
                 frozenset({"recheck"}), id="a later step loops back before an earlier critic"),
    pytest.param((agent("fix"), Step("recheck", step_fn, on_fail=Goto("fix")), agent("plan"), critic("validate_plan", "fix")),
                 frozenset({"validate_plan"}), id="a later critic loops back before an earlier looping step"),
    pytest.param((agent("spec"), critic("validate_spec", "spec"), Step("recheck", step_fn, on_fail=Goto("nowhere"))),
                 None, id="a later step loops to no phase"),
])
def test_a_later_looping_step_keeps_an_earlier_phase_out_of_the_fresh_set(phases, fresh):
    workflow = wf(*phases)
    if fresh is None:
        with pytest.raises(ValueError, match="not in tuple"):
            workflow.fresh_loop_after()
    else:
        assert workflow.fresh_loop_after() == fresh


@pytest.mark.parametrize("phase, loop, after", [
    pytest.param("recheck", 2, 0, id="a phase in the fresh set starts what follows at loop 0"),
    pytest.param("fix", 2, 2, id="a phase out of the fresh set keeps the loop"),
    pytest.param("a", 1, 1, id="a phase without an on_fail keeps the loop"),
])
def test_loop_after(phase, loop, after):
    workflow = wf(agent("a"), agent("fix", on_fail=Goto("a")), Step("recheck", step_fn, on_fail=Goto("a")))
    assert (workflow.fresh_loop_after(), workflow.loop_after(phase, loop)) == ({"recheck"}, after)


def test_a_phase_with_none_of_the_six_keeps_its_digest():
    workflow = wf(
        agent("a"),
        agent("b", retry=Retry(2, ("gate_failed",)), writes="docs/{stem}.md", timeout=timedelta(minutes=50),
              on_fail=Goto("a")),
    )
    assert workflow.digest() == "16822632fff2c1f97906151a1019bf57143fc2479c390d73fb196224d47f3b49"


SIX = {
    "prompt": "Review the change.",
    "instructions": "Keep it short.",
    "model": "claude-sonnet-5-5",
    "limit": timedelta(minutes=30),
    "blocks": False,
    "notes": ("suite",),
}


def test_an_agent_phase_defaults_the_six():
    phase = AgentPhase("b", "explorer", ("card",), None)
    assert (phase.prompt, phase.instructions, phase.model, phase.limit, phase.blocks, phase.notes) == (
        None, None, None, None, True, ())
    assert agent("b", on_fail=Goto("a")).notes == ()


@pytest.mark.parametrize("field_name", [pytest.param(name, id=name) for name in SIX])
def test_each_of_the_six_changes_the_digest(field_name):
    assert wf(agent("a", **{field_name: SIX[field_name]})).digest() != wf(agent("a")).digest()


def test_the_six_give_six_different_digests():
    digests = {wf(agent("a", **{name: value})).digest() for name, value in SIX.items()}
    assert len(digests) == 6


def todays_record(name):
    return ["agent", name, "explorer", "card", "-", "None", "-", str(timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN),
            "None"]


def digest_of(*records):
    expected = hashlib.sha256(b"t")
    for record in records:
        expected.update("\x1f".join(record).encode() + b"\x1e")
    return expected.hexdigest()


def test_the_prompt_text_is_hashed_not_written():
    assert wf(agent("a", prompt="a")).digest() != wf(agent("a", prompt="b")).digest()
    record = [*todays_record("a"), f"prompt={hashlib.sha256(b'a').hexdigest()}", "instructions=-", "model=-", "limit=-",
              "blocks=True", "notes="]
    assert wf(agent("a", prompt="a")).digest() == digest_of(record)


def test_the_six_are_written_after_todays_record():
    phase = agent("a", prompt="p", instructions="i", model="claude-sonnet-5-5", limit=timedelta(minutes=30),
                  blocks=False, notes=("suite", "diff"))
    record = [*todays_record("a"), f"prompt={hashlib.sha256(b'p').hexdigest()}",
              f"instructions={hashlib.sha256(b'i').hexdigest()}", "model=claude-sonnet-5-5", "limit=1800.0",
              "blocks=False", "notes=suite,diff"]
    assert wf(phase).digest() == digest_of(record)


def test_a_phase_with_the_six_at_their_declared_defaults_keeps_todays_record():
    defaults = {f.name: f.default for f in dataclasses.fields(AgentPhase) if f.name in SIX}
    assert (len(defaults), wf(agent("a", **defaults)).digest()) == (6, digest_of(todays_record("a")))


def test_a_phase_with_its_defaults_spelled_out_keeps_todays_record():
    phase = agent("a", prompt=None, instructions=None, model=None, limit=None, blocks=True, notes=())
    assert wf(phase).digest() == digest_of(todays_record("a"))
