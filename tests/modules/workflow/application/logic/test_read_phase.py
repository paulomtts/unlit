import dataclasses
from datetime import date, timedelta
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.read_phase import read_phase
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
from unlit.modules.workflow.domain.phases import DEFAULT_AGENT_TIMEOUT, AgentPhase, Goto, Retry, Step
from unlit.modules.workflow.domain.results import ExploreResult


def find(*args, **kwargs):
    return None


def mark(*args, **kwargs):
    return None


def plain(*args, **kwargs):
    return None


def found(*args, **kwargs):
    return True


def gate(*args, **kwargs):
    return None


def other_gate(*args, **kwargs):
    return None


REGISTRY = Registry(
    steps={
        "find": StepEntry(find, {"status": ("in_progress", "done")}),
        "mark": StepEntry(mark, {"fast_forward": (True, False)}),
        "plain": StepEntry(plain),
    },
    gates={"gate": gate, "other_gate": other_gate},
    predicates={"found": found},
    results={"explore": ExploreResult},
)


def run(*args, **kwargs):
    return None


TEXTS_REGISTRY = dataclasses.replace(
    REGISTRY, steps={**REGISTRY.steps, "run": StepEntry(run, {"shell": ("bash", "sh")}, texts=("commands",))})
RUN = {"name": "lint", "step": "run"}

STEP = {"name": "plan_check", "step": "find"}
AGENT = {"name": "explore", "role": "explorer", "inputs": ["card"]}

NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
ONE_KIND = "must have exactly one of `step` and `role`"
TOGETHER = "`when` and `skip_to` must be given together"
TEXT = "must be a non-empty string"
TEXTS = "must be a list of non-empty strings"
FEW = "must be an integer from 1 to 5"
MINUTES = "must be an integer from 1 to 1440"
OUTCOMES = "schema_invalid, gate_failed, harness_error"
WRITES = "must be a relative path with no .. and no placeholder but {stem}"
NO_GATE = "names no gate; the gates are: gate, other_gate"
PROMPT = "must be a table with path and text"
BOOLEAN = "must be true or false"


def pairs(problems):
    return tuple((problem.key, problem.message) for problem in problems)


def test_a_step_table_becomes_the_step():
    phase, problems = read_phase(
        {"name": "plan_check", "step": "find", "when": "found", "skip_to": "docs_commit", "gates": ["gate"],
         "best_effort": True, "args": {"status": "done"}}, REGISTRY, key="")
    assert problems == ()
    assert phase == Step("plan_check", find, args={"status": "done"}, gates=(gate,), best_effort=True,
                         when=found, skip_to="docs_commit")


def test_an_agent_table_becomes_the_agent_phase():
    phase, problems = read_phase(
        {"name": "explore", "role": "explorer", "inputs": ["card", "verification"], "result": "explore",
         "gates": ["other_gate", "gate"], "retry": {"max_attempts": 2, "on": ["gate_failed", "schema_invalid"]},
         "writes": "docs/{stem}.md", "timeout_minutes": 50, "on_fail": {"phase": "spec"}}, REGISTRY, key="")
    assert problems == ()
    assert phase == AgentPhase("explore", role="explorer", inputs=("card", "verification"), result=ExploreResult,
                               gates=(other_gate, gate), retry=Retry(2, ("gate_failed", "schema_invalid")),
                               writes="docs/{stem}.md", timeout=agent_timeout(50), on_fail=Goto("spec", 1))


@pytest.mark.parametrize("table, expected", [
    pytest.param(["name"], (("", "must be a table"),), id="a list is not a table"),
    pytest.param("name = 'x'", (("", "must be a table"),), id="a string is not a table"),
    pytest.param(None, (("", "must be a table"),), id="none is not a table"),
    pytest.param({"step": "find"}, (("name", "is required"),), id="name absent"),
    pytest.param({**STEP, "name": "Plan"}, (("name", NAME_FORM),), id="name with a capital"),
    pytest.param({**STEP, "name": "a\n"}, (("name", NAME_FORM),), id="name with a trailing newline"),
    pytest.param({**STEP, "name": "a" * 41}, (("name", NAME_FORM),), id="name of 41 characters"),
    pytest.param({**STEP, "name": "1a"}, (("name", NAME_FORM),), id="name starting with a digit"),
    pytest.param({**STEP, "name": 7}, (("name", NAME_FORM),), id="name not a string"),
    pytest.param({**STEP, "name": "checks"}, (("name", "'checks' is a name the engine's binding owns"),),
                 id="name the binding owns"),
    pytest.param({"name": "x"}, (("", ONE_KIND),), id="neither step nor role"),
    pytest.param({"name": "x", "step": "find", "role": "r"}, (("", ONE_KIND),), id="both step and role"),
    pytest.param({"name": "X", "step": "find", "role": "r", "inputs": [], "gates": ["nope"]},
                 (("name", NAME_FORM), ("", ONE_KIND)), id="both step and role with a bad name"),
    pytest.param({**STEP, "inputs": ["card"]}, (("inputs", "is not a key of a step"),),
                 id="a key of an agent phase on a step"),
    pytest.param({**AGENT, "best_effort": True}, (("best_effort", "is not a key of an agent phase"),),
                 id="a key of a step on an agent phase"),
    pytest.param({**STEP, "colour": "red"}, (("colour", "is not a key of a step"),), id="a key of neither kind"),
    pytest.param({**STEP, "step": "nope"}, (("step", "names no step; the steps are: find, mark, plain"),),
                 id="step unknown"),
    pytest.param({**STEP, "step": ""}, (("step", TEXT),), id="step empty"),
    pytest.param({**STEP, "step": ["find"]}, (("step", TEXT),), id="step a list"),
    pytest.param({**STEP, "args": "done"}, (("args", "must be a table"),), id="args not a table"),
    pytest.param({**STEP, "args": {"speed": 1}},
                 (("args.speed", "is not an argument a declaration may set for this step (it may set: status)"),),
                 id="args key not declarable"),
    pytest.param({**STEP, "step": "plain", "args": {"status": "done"}},
                 (("args.status", "is not an argument a declaration may set for this step (it may set: nothing)"),),
                 id="args key on a step that declares no argument"),
    pytest.param({**STEP, "args": {"status": "open"}}, (("args.status", 'must be one of "in_progress", "done"'),),
                 id="args value not listed"),
    pytest.param({**STEP, "step": "mark", "args": {"fast_forward": 1}},
                 (("args.fast_forward", "must be one of true, false"),), id="args 1 is not true"),
    pytest.param({**STEP, "step": "mark", "args": {"fast_forward": 0}},
                 (("args.fast_forward", "must be one of true, false"),), id="args 0 is not false"),
    pytest.param({**STEP, "args": {"status": ["done"]}}, (("args.status", 'must be one of "in_progress", "done"'),),
                 id="args value a list"),
    pytest.param({**STEP, "step": "nope", "args": {"speed": 1}},
                 (("step", "names no step; the steps are: find, mark, plain"),),
                 id="args keys are not judged when step is at fault"),
    pytest.param({**STEP, "step": "nope", "args": "done"},
                 (("step", "names no step; the steps are: find, mark, plain"), ("args", "must be a table")),
                 id="args not a table is judged when step is at fault"),
    pytest.param({**STEP, "best_effort": 1}, (("best_effort", "must be a boolean"),), id="best_effort 1"),
    pytest.param({**STEP, "when": "found"}, (("when", TOGETHER),), id="when alone"),
    pytest.param({**STEP, "skip_to": "docs_commit"}, (("when", TOGETHER),), id="skip_to alone"),
    pytest.param({**STEP, "when": "nope", "skip_to": "docs_commit"},
                 (("when", "names no predicate; the predicates are: found"),), id="when unknown"),
    pytest.param({**STEP, "when": "nope"},
                 (("when", TOGETHER), ("when", "names no predicate; the predicates are: found")),
                 id="when alone and unknown"),
    pytest.param({**STEP, "when": "found", "skip_to": ""}, (("skip_to", TEXT),), id="skip_to empty"),
    pytest.param({**AGENT, "role": ""}, (("role", TEXT),), id="role empty"),
    pytest.param({"name": "explore", "role": "explorer"}, (("inputs", "is required"),), id="inputs absent"),
    pytest.param({**AGENT, "inputs": "card"}, (("inputs", TEXTS),), id="inputs a string"),
    pytest.param({**AGENT, "inputs": ["card", ""]}, (("inputs[1]", TEXT),), id="inputs entry empty"),
    pytest.param({**AGENT, "result": "nope"}, (("result", "names no result; the results are: explore"),),
                 id="result unknown"),
    pytest.param({**AGENT, "result": ""}, (("result", TEXT),), id="result empty"),
    pytest.param({**AGENT, "retry": 2}, (("retry", "must be a table"),), id="retry not a table"),
    pytest.param({**AGENT, "retry": {"on": ["gate_failed"]}}, (("retry.max_attempts", "is required"),),
                 id="retry max_attempts absent"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2}}, (("retry.on", "is required"),), id="retry on absent"),
    pytest.param({**AGENT, "retry": {"max_attempts": 0, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts 0"),
    pytest.param({**AGENT, "retry": {"max_attempts": 6, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts 6"),
    pytest.param({**AGENT, "retry": {"max_attempts": True, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts true"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": []}},
                 (("retry.on", f"must be a non-empty list of {OUTCOMES}"),), id="retry on empty"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": "gate_failed"}},
                 (("retry.on", f"must be a non-empty list of {OUTCOMES}"),), id="retry on a string"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": ["gate_failed", "ok"]}},
                 (("retry.on[1]", f"must be one of {OUTCOMES}"),), id="retry on entry ok"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": ["gate_failed"], "delay": 3}},
                 (("retry.delay", "is not a key of retry"),), id="retry unknown key"),
    pytest.param({**AGENT, "retry": {"delay": 3, "on": [], "max_attempts": 9}},
                 (("retry.max_attempts", FEW), ("retry.on", f"must be a non-empty list of {OUTCOMES}"),
                  ("retry.delay", "is not a key of retry")), id="retry keys in order then its unknown keys"),
    pytest.param({**AGENT, "writes": ""}, (("writes", TEXT),), id="writes empty"),
    pytest.param({**AGENT, "writes": "/abs"}, (("writes", WRITES),), id="writes absolute"),
    pytest.param({**AGENT, "writes": "../x"}, (("writes", WRITES),), id="writes climbs out"),
    pytest.param({**AGENT, "writes": "{card}.md"}, (("writes", WRITES),), id="writes another placeholder"),
    pytest.param({**AGENT, "timeout_minutes": 0}, (("timeout_minutes", MINUTES),), id="timeout_minutes 0"),
    pytest.param({**AGENT, "timeout_minutes": 1441}, (("timeout_minutes", MINUTES),), id="timeout_minutes 1441"),
    pytest.param({**AGENT, "timeout_minutes": True}, (("timeout_minutes", MINUTES),), id="timeout_minutes true"),
    pytest.param({**AGENT, "gates": "gate"}, (("gates", TEXTS),), id="gates a string"),
    pytest.param({**AGENT, "gates": ["gate", "nope"]}, (("gates[1]", NO_GATE),), id="gates entry unknown"),
    pytest.param({**STEP, "gates": [["gate"]]}, (("gates[0]", TEXT),), id="gates entry a list"),
    pytest.param({**STEP, "gates": [""]}, (("gates[0]", TEXT),), id="gates entry empty"),
    pytest.param({**STEP, "on_fail": "spec"}, (("on_fail", "must be a table"),), id="on_fail not a table"),
    pytest.param({**STEP, "on_fail": {"max_loops": 2}}, (("on_fail.phase", "is required"),), id="on_fail phase absent"),
    pytest.param({**AGENT, "on_fail": {"phase": ""}}, (("on_fail.phase", TEXT),), id="on_fail phase empty"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": 0}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops 0"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": 6}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops 6"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": True}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops true"),
    pytest.param({**AGENT, "on_fail": {"phase": "spec", "tries": 2}}, (("on_fail.tries", "is not a key of on_fail"),),
                 id="on_fail unknown key"),
])
def test_read_phase_refuses(table, expected):
    phase, problems = read_phase(table, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, expected)


def test_every_problem_of_a_table_is_named():
    phase, problems = read_phase(
        {"colour": "red", "gates": ["nope"], "name": "X", "role": "explorer", "inputs": ["card"],
         "timeout_minutes": 0}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("name", NAME_FORM),
        ("timeout_minutes", MINUTES),
        ("gates[0]", NO_GATE),
        ("colour", "is not a key of an agent phase"),
    ))


@pytest.mark.parametrize("value", [
    pytest.param(date(2026, 12, 8), id="a date"),
    pytest.param(1.5, id="a float"),
    pytest.param({"a": 1}, id="a nested table"),
])
@pytest.mark.parametrize("key, message", [
    pytest.param("role", TEXT, id="role"),
    pytest.param("timeout_minutes", MINUTES, id="timeout_minutes"),
    pytest.param("gates", TEXTS, id="gates"),
])
def test_a_value_of_another_type_is_a_problem(key, message, value):
    phase, problems = read_phase({**AGENT, key: value}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((key, message),))


@pytest.mark.parametrize("value", [
    pytest.param(["find"], id="a list"),
    pytest.param({"find": 1}, id="a table"),
])
@pytest.mark.parametrize("table, path, message", [
    pytest.param(lambda v: {**STEP, "step": v}, "step", TEXT, id="step"),
    pytest.param(lambda v: {**STEP, "when": v, "skip_to": "docs_commit"}, "when", TEXT, id="when"),
    pytest.param(lambda v: {**AGENT, "result": v}, "result", TEXT, id="result"),
    pytest.param(lambda v: {**AGENT, "gates": [v]}, "gates[0]", TEXT, id="a gate entry"),
    pytest.param(lambda v: {**AGENT, "retry": {"max_attempts": 2, "on": [v]}}, "retry.on[0]",
                 f"must be one of {OUTCOMES}", id="a retry.on entry"),
])
def test_an_unhashable_value_is_a_problem(table, path, message, value):
    phase, problems = read_phase(table(value), REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((path, message),))


def test_an_agent_phase_without_a_time_limit_has_the_default():
    unlimited, _ = read_phase(AGENT, REGISTRY, key="")
    one_minute, _ = read_phase({**AGENT, "timeout_minutes": 1}, REGISTRY, key="")
    assert (unlimited.timeout, one_minute.timeout) == (DEFAULT_AGENT_TIMEOUT, agent_timeout(1))


def test_an_absent_key_takes_the_phase_default():
    assert read_phase(STEP, REGISTRY, key="") == (Step("plan_check", find), ())
    assert read_phase(AGENT, REGISTRY, key="") == (AgentPhase("explore", "explorer", ("card",), None), ())


@pytest.mark.parametrize("table, kind", [
    pytest.param(STEP, "a step", id="a step"),
    pytest.param(AGENT, "an agent phase", id="an agent phase"),
])
def test_fixed_is_a_key_only_of_a_bundled_table(table, kind):
    plain_phase, _ = read_phase(table, REGISTRY, key="")
    assert pairs(read_phase({**table, "fixed": True}, REGISTRY, key="")[1]) == (("fixed", f"is not a key of {kind}"),)
    assert read_phase({**table, "fixed": True}, REGISTRY, key="", bundled=True) == (plain_phase, ())
    assert read_phase({**table, "fixed": "x"}, REGISTRY, key="", bundled=True) == (plain_phase, ())


@pytest.mark.parametrize("bundled", [False, True])
@pytest.mark.parametrize("value", ["explore", 3, ["explore"], {"phase": "explore"}])
@pytest.mark.parametrize("table", [STEP, AGENT])
def test_after_and_before_are_not_judged(table, value, bundled):
    plain_phase, _ = read_phase(table, REGISTRY, key="")
    assert read_phase({**table, "after": value, "before": value}, REGISTRY, key="", bundled=bundled) == (plain_phase, ())


@pytest.mark.parametrize("table, expected", [
    pytest.param({**STEP, "step": "nope"}, "add[2].step", id="a key of the table"),
    pytest.param({**AGENT, "gates": ["nope"]}, "add[2].gates[0]", id="a list entry"),
    pytest.param({**AGENT, "retry": {"max_attempts": 1, "on": ["gate_failed", "ok"]}}, "add[2].retry.on[1]",
                 id="an entry of an inner table"),
    pytest.param("x", "add[2]", id="not a table"),
    pytest.param({"name": "x"}, "add[2]", id="not exactly one kind"),
])
def test_the_key_prefixes_every_problem(table, expected):
    _, problems = read_phase(table, REGISTRY, key="add[2]")
    assert tuple(problem.key for problem in problems) == (expected,)


def refuse(*args, **kwargs):
    raise AssertionError("a registered callable was called")


class Refused:
    def __init__(self, *args, **kwargs):
        raise AssertionError("a registered result was built")


def test_no_registered_code_is_called():
    refusing = Registry(steps={"find": StepEntry(refuse, {"status": ("done",)})}, gates={"gate": refuse},
                        predicates={"found": refuse}, results={"explore": Refused})
    step, step_problems = read_phase(
        {**STEP, "args": {"status": "done"}, "gates": ["gate"], "when": "found", "skip_to": "docs_commit"},
        refusing, key="")
    agent, agent_problems = read_phase({**AGENT, "result": "explore", "gates": ["gate"]}, refusing, key="")
    assert (step_problems, agent_problems) == ((), ())
    assert (step.run, step.when, step.gates, agent.result, agent.gates) == (refuse, refuse, (refuse,), Refused, (refuse,))


def test_a_step_may_loop_back():
    looped, _ = read_phase({**STEP, "on_fail": {"phase": "spec", "max_loops": 3}}, REGISTRY, key="")
    once, _ = read_phase({**STEP, "on_fail": {"phase": "spec"}}, REGISTRY, key="")
    assert (looped, once) == (Step("plan_check", find, on_fail=Goto("spec", 3)),
                              Step("plan_check", find, on_fail=Goto("spec", 1)))


def test_what_only_the_whole_workflow_can_judge_is_accepted():
    step, step_problems = read_phase(
        {**STEP, "best_effort": True, "on_fail": {"phase": "plan_check"}, "when": "found", "skip_to": "nowhere"},
        REGISTRY, key="")
    agent, agent_problems = read_phase(
        {"name": "checks_done", "role": "no_such_role", "inputs": ["no_such_input"], "on_fail": {"phase": "later"}},
        REGISTRY, key="")
    assert (step_problems, agent_problems) == ((), ())
    assert (step.skip_to, step.on_fail, agent.role, agent.inputs) == (
        "nowhere", Goto("plan_check", 1), "no_such_role", ("no_such_input",))


def test_the_limits_themselves_are_accepted():
    phase, problems = read_phase(
        {"name": "a" + "b" * 39, "role": "explorer", "inputs": [], "timeout_minutes": 1440,
         "retry": {"max_attempts": 5, "on": ["harness_error"]}, "on_fail": {"phase": "spec", "max_loops": 5}},
        REGISTRY, key="")
    assert problems == ()
    assert (phase.name, phase.inputs, phase.timeout, phase.retry, phase.on_fail) == (
        "a" + "b" * 39, (), agent_timeout(1440), Retry(5, ("harness_error",)), Goto("spec", 5))


def test_a_read_only_mapping_reads_as_a_table():
    phase, problems = read_phase(MappingProxyType({**STEP, "args": MappingProxyType({"status": "done"})}), REGISTRY,
                                 key="")
    assert (phase, problems) == (Step("plan_check", find, args={"status": "done"}), ())
    assert type(phase.args) is dict


def test_a_key_that_is_not_a_string_is_a_problem():
    phase, problems = read_phase({**STEP, 1: "x"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("1", "is not a key of a step"),))


def test_the_problems_of_a_step_come_in_the_order_of_its_keys():
    phase, problems = read_phase(
        {"colour": "red", "on_fail": "spec", "gates": ["nope"], "skip_to": "", "when": "nope", "best_effort": 1,
         "args": {"status": "open"}, "step": "find", "name": "X"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("name", NAME_FORM),
        ("args.status", 'must be one of "in_progress", "done"'),
        ("best_effort", "must be a boolean"),
        ("when", "names no predicate; the predicates are: found"),
        ("skip_to", TEXT),
        ("gates[0]", NO_GATE),
        ("on_fail", "must be a table"),
        ("colour", "is not a key of a step"),
    ))


def test_the_problems_of_an_agent_phase_come_in_the_order_of_its_keys():
    phase, problems = read_phase(
        {"colour": "red", "on_fail": "spec", "gates": ["nope"], "timeout_minutes": 0, "writes": "", "retry": 2,
         "result": "nope", "inputs": "card", "role": "", "name": "X"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("name", NAME_FORM),
        ("role", TEXT),
        ("inputs", TEXTS),
        ("result", "names no result; the results are: explore"),
        ("retry", "must be a table"),
        ("writes", TEXT),
        ("timeout_minutes", MINUTES),
        ("gates[0]", NO_GATE),
        ("on_fail", "must be a table"),
        ("colour", "is not a key of an agent phase"),
    ))


def test_a_bundled_table_may_take_a_name_the_binding_owns():
    assert read_phase({**STEP, "name": "worktree"}, REGISTRY, key="", bundled=True) == (Step("worktree", find), ())


@pytest.mark.parametrize("table, expected", [
    pytest.param({**STEP, "name": "Worktree"}, (("name", NAME_FORM),), id="capital letter"),
    pytest.param({**STEP, "name": "worktree!"}, (("name", NAME_FORM),), id="punctuation"),
    pytest.param({**STEP, "name": 3}, (("name", NAME_FORM),), id="not a string"),
    pytest.param({"step": "find"}, (("name", "is required"),), id="no name"),
])
def test_a_bundled_table_still_has_its_name_judged(table, expected):
    phase, problems = read_phase(table, REGISTRY, key="", bundled=True)
    assert (phase, pairs(problems)) == (None, expected)


SIX = {
    "prompt": {"path": ".unlit/prompts/review.md", "text": "Review the change.\n"},
    "instructions": "Keep it short.",
    "model": "claude-sonnet-5-5",
    "limit_minutes": 45,
    "blocks": False,
    "notes": ["suite", "diff"],
}


def test_read_phase_reads_what_a_repository_gave_a_step():
    phase, problems = read_phase({**AGENT, **SIX}, REGISTRY, key="")
    assert problems == ()
    assert phase == AgentPhase("explore", "explorer", ("card",), None, prompt="Review the change.\n",
                               instructions="Keep it short.", model="claude-sonnet-5-5", limit=timedelta(minutes=45),
                               blocks=False, notes=("suite", "diff"))
    assert phase.timeout == DEFAULT_AGENT_TIMEOUT


def test_read_phase_accepts_the_edges_of_the_six():
    shortest, _ = read_phase({**AGENT, "limit_minutes": 1, "notes": [], "blocks": True}, REGISTRY, key="")
    longest, _ = read_phase({**AGENT, "limit_minutes": 1440, "timeout_minutes": 50,
                             "instructions": "  padded  "}, REGISTRY, key="")
    assert (shortest.limit, shortest.notes, shortest.blocks, shortest.timeout) == (
        timedelta(minutes=1), (), True, DEFAULT_AGENT_TIMEOUT)
    assert (longest.limit, longest.timeout, longest.instructions) == (
        timedelta(minutes=1440), agent_timeout(50), "  padded  ")


@pytest.mark.parametrize("key, value, message", [
    pytest.param("prompt", ".unlit/prompts/review.md", PROMPT, id="prompt not a table"),
    pytest.param("prompt", {"path": "p.md"}, PROMPT, id="prompt missing text"),
    pytest.param("prompt", {"text": "t"}, PROMPT, id="prompt missing path"),
    pytest.param("prompt", {"path": "p.md", "text": "t", "role": "x"}, PROMPT, id="prompt with a third key"),
    pytest.param("prompt", {"path": "  ", "text": "t"}, PROMPT, id="prompt with a blank path"),
    pytest.param("prompt", {"path": "p.md", "text": "\n"}, PROMPT, id="prompt with a blank text"),
    pytest.param("prompt", {"path": "p.md", "text": 3}, PROMPT, id="prompt text not a string"),
    pytest.param("instructions", "   ", TEXT, id="instructions blank"),
    pytest.param("instructions", ["a"], TEXT, id="instructions not a string"),
    pytest.param("model", 3, TEXT, id="model not a string"),
    pytest.param("model", "", TEXT, id="model empty"),
    pytest.param("limit_minutes", 0, MINUTES, id="limit_minutes 0"),
    pytest.param("limit_minutes", 1441, MINUTES, id="limit_minutes 1441"),
    pytest.param("limit_minutes", True, MINUTES, id="limit_minutes True"),
    pytest.param("limit_minutes", 1.5, MINUTES, id="limit_minutes a float"),
    pytest.param("blocks", "yes", BOOLEAN, id="blocks yes"),
    pytest.param("blocks", 1, BOOLEAN, id="blocks 1"),
    pytest.param("notes", "suite", TEXTS, id="notes not a list"),
    pytest.param("notes", ["suite", ""], TEXTS, id="notes with an empty-string entry"),
    pytest.param("notes", ["suite", 3, ""], TEXTS, id="notes with two bad entries is one problem"),
])
def test_read_phase_refuses_a_bad_repository_key(key, value, message):
    phase, problems = read_phase({**AGENT, key: value}, REGISTRY, key="add[0]")
    assert (phase, pairs(problems)) == (None, ((f"add[0].{key}", message),))


@pytest.mark.parametrize("key", [pytest.param(key, id=key) for key in SIX])
def test_the_six_keys_are_not_keys_of_a_step(key):
    phase, problems = read_phase({**STEP, key: SIX[key]}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((key, "is not a key of a step"),))


def test_the_six_keys_come_after_on_fail():
    phase, problems = read_phase(
        {**AGENT, "colour": "red", "notes": "suite", "prompt": 3, "on_fail": "spec"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("on_fail", "must be a table"),
        ("prompt", PROMPT),
        ("notes", TEXTS),
        ("colour", "is not a key of an agent phase"),
    ))


def test_a_texts_argument_takes_a_list_of_strings():
    phase, problems = read_phase(
        {**RUN, "args": {"shell": "bash", "commands": ["uv run ruff check", "uv run pytest -q"]}}, TEXTS_REGISTRY, key="")
    assert problems == ()
    assert phase == Step("lint", run, args={"shell": "bash", "commands": ("uv run ruff check", "uv run pytest -q")})
    assert type(phase.args["commands"]) is tuple


@pytest.mark.parametrize("value", [
    pytest.param("uv run pytest -q", id="not a list"),
    pytest.param([], id="an empty list"),
    pytest.param(["uv run pytest -q", "  "], id="a blank entry"),
    pytest.param(["uv run pytest -q", 3], id="an entry not a string"),
])
def test_a_bad_texts_argument_is_one_problem(value):
    phase, problems = read_phase({**RUN, "args": {"commands": value}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("args.commands", TEXTS),))


def test_an_unknown_argument_lists_the_texts_too():
    phase, problems = read_phase({**RUN, "args": {"speed": 1}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("args.speed", "is not an argument a declaration may set for this step (it may set: shell, commands)"),))


def test_an_args_argument_beside_texts_is_judged_as_today():
    phase, problems = read_phase({**RUN, "args": {"shell": ["bash"]}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("args.shell", 'must be one of "bash", "sh"'),))


def test_a_step_of_a_heavy_entry_is_heavy():
    registry = dataclasses.replace(REGISTRY, steps={**REGISTRY.steps, "suite": StepEntry(run, heavy=True)})

    heavy, heavy_problems = read_phase({"name": "verify", "step": "suite"}, registry, key="")
    light, light_problems = read_phase({"name": "plan_check", "step": "plain"}, registry, key="")

    assert (heavy_problems, light_problems) == ((), ())
    assert heavy == Step("verify", run, heavy=True)
    assert (heavy.heavy, light.heavy) == (True, False)


def test_heavy_is_not_a_key_of_a_step():
    registry = dataclasses.replace(REGISTRY, steps={**REGISTRY.steps, "suite": StepEntry(run, heavy=True)})

    for step in ("suite", "plain"):
        phase, problems = read_phase({"name": "verify", "step": step, "heavy": step == "plain"}, registry, key="")
        assert (phase, pairs(problems)) == (None, (("heavy", "is not a key of a step"),))
