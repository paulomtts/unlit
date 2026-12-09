from datetime import date
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.read_flow import read_flow
from unlit.modules.workflow.domain.declaration import (
    BOOKKEEPING,
    BUILT_IN_STEPS,
    MAX_COMMANDS,
    MAX_INSTRUCTIONS,
    MAX_STEPS,
    WORK_STEPS,
    Flow,
    FlowStep,
)

TEXTS = "must be a list of non-empty strings"
TEXT = "must be a non-empty string"
BOOLEAN = "must be true or false"
STEP_NAME = "must be a step name"
FLOW_KEY = "is not a key of a flow; the keys are steps, remove, verify, step"
COMBINED = "cannot be combined with remove: list the steps, or remove from the built-in ones"
TWICE = "is named twice"
NOT_WORK = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
TABLES = "must be a table of tables"
NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
NO_KIND = "is no built-in step: give it a prompt or run"
NEEDS_AFTER = "needs after: say which step it follows"
STEP_KEY = "is not a key of a step"
NOT_BUILT_IN = "is not a key of a built-in step"
NOT_AGENT = "is not a key of an own agent step"
NOT_COMMAND = "is not a key of a command step"
WITH_PROMPT = "cannot be combined with prompt"
INSTRUCTIONS_WITH_PROMPT = "cannot be combined with prompt: put the rule in the prompt file"
AFTER_WITH_STEPS = "is for a flow with no steps list: place the step in steps"
PROMPT = "must be a table with path and text"
RUN = "must be a list of 1 to 8 non-empty strings"
INSTRUCTIONS = "must be a non-empty string of at most 2000 characters"
LOOPS = "must be an integer from 1 to 5"
MINUTES = "must be an integer from 1 to 1440"

PROMPT_TABLE = {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}
AGENT = {"prompt": PROMPT_TABLE}
COMMAND = {"run": ["cargo build --locked"]}
OWN_NAMES = [f"own_{index}" for index in range(21)]


def placed(name):
    return f"{name!r} is placed by the engine and is not written"


def owned(name):
    return f"{name!r} is a name the engine's binding owns"


def pairs(problems):
    return [(problem.key, problem.message) for problem in problems]


def test_the_names_a_flow_is_judged_by():
    assert (MAX_STEPS, MAX_COMMANDS, MAX_INSTRUCTIONS) == (20, 8, 2000)
    assert WORK_STEPS == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
    assert BUILT_IN_STEPS == frozenset(WORK_STEPS) | {"fix"}
    assert BOOKKEEPING == ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "check",
                           "recheck", "verify", "mark_done")
    assert FlowStep("build", {"run": ["make"]}).table == {"run": ["make"]}


@pytest.mark.parametrize("document, expected", [
    pytest.param(["steps"], [("", "must be a table")], id="a list is not a table"),
    pytest.param("steps = []", [("", "must be a table")], id="a string is not a table"),
    pytest.param({"colour": "red"}, [("colour", FLOW_KEY)], id="an unknown key"),
    pytest.param({"add": []}, [("add", FLOW_KEY)], id="the old add key"),
    pytest.param({1: "x"}, [("1", FLOW_KEY)], id="a non-string key"),
    pytest.param({"name": ""}, [("name", TEXT)], id="name empty"),
    pytest.param({"name": "  "}, [("name", TEXT)], id="name blank"),
    pytest.param({"name": 3}, [("name", TEXT)], id="name not a string"),
    pytest.param({"steps": "explore"}, [("steps", TEXTS)], id="steps a string"),
    pytest.param({"steps": []}, [("steps", TEXTS)], id="steps empty"),
    pytest.param({"steps": ["explore", date(2026, 12, 8)]}, [("steps", TEXTS)], id="a date in steps"),
    pytest.param({"steps": ["explore", " "]}, [("steps", TEXTS)], id="a blank name in steps"),
    pytest.param({"steps": ["explore", ["implement"]]}, [("steps", TEXTS)], id="a list in steps"),
    pytest.param({"remove": "spec"}, [("remove", TEXTS)], id="remove a string"),
    pytest.param({"remove": [""]}, [("remove", TEXTS)], id="an empty name in remove"),
    pytest.param({"steps": ["explore"], "remove": ["spec"]}, [("steps", COMBINED)], id="steps and remove"),
    pytest.param({"remove": [], "steps": []}, [("steps", COMBINED), ("steps", TEXTS)],
                 id="steps and remove of any value"),
    pytest.param({"steps": [*WORK_STEPS, *OWN_NAMES[:14]], "step": {name: AGENT for name in OWN_NAMES[:14]}},
                 [("steps", "holds 21 steps; at most 20")], id="twenty-one steps"),
    pytest.param({"steps": ["explore", "implement", "explore", "explore"]},
                 [("steps[2]", TWICE), ("steps[3]", TWICE)], id="a name of steps twice"),
    pytest.param({"remove": ["spec", "plan", "spec"]}, [("remove[2]", TWICE)], id="a name of remove twice"),
    pytest.param({"steps": ["explore", "mark_done"]}, [("steps[1]", placed("mark_done"))], id="bookkeeping in steps"),
    pytest.param({"steps": ["card"]}, [("steps[0]", owned("card"))], id="a binding name in steps"),
    pytest.param({"steps": ["worktree"]}, [("steps[0]", placed("worktree"))], id="worktree in steps"),
    pytest.param({"remove": ["fix"]}, [("remove[0]", NOT_WORK)], id="remove fix"),
    pytest.param({"remove": ["security_review"]}, [("remove[0]", NOT_WORK)], id="remove an own step"),
    pytest.param({"remove": ["verify"]}, [("remove[0]", placed("verify"))], id="bookkeeping in remove"),
    pytest.param({"remove": ["feedback"]}, [("remove[0]", owned("feedback"))], id="a binding name in remove"),
    pytest.param({"verify": "yes"}, [("verify", BOOLEAN)], id="verify a string"),
    pytest.param({"verify": 1}, [("verify", BOOLEAN)], id="verify an integer"),
    pytest.param({"step": "build"}, [("step", TABLES)], id="step a string"),
    pytest.param({"step": [AGENT]}, [("step", TABLES)], id="step a list"),
    pytest.param({"steps": ["build"], "step": {"build": ["make"]}}, [("step.build", "must be a table")],
                 id="a list as a step table"),
    pytest.param({"steps": ["x"], "step": {"Build": COMMAND}}, [("step.Build", NAME_FORM)], id="a capital name"),
    pytest.param({"steps": ["x"], "step": {"a" * 41: COMMAND}}, [(f"step.{'a' * 41}", NAME_FORM)],
                 id="a name of 41 characters"),
    pytest.param({"steps": ["x"], "step": {"1a": COMMAND}}, [("step.1a", NAME_FORM)], id="a name with a digit first"),
    pytest.param({"steps": ["x"], "step": {"a\n": COMMAND}}, [("step.a\n", NAME_FORM)], id="a trailing newline"),
    pytest.param({"steps": ["x"], "step": {3: COMMAND}}, [("step.3", NAME_FORM)], id="a non-string step name"),
    pytest.param({"steps": ["x"], "step": {"check": COMMAND}}, [("step.check", placed("check"))],
                 id="bookkeeping as a step table"),
    pytest.param({"steps": ["x"], "step": {"feedback": "x"}}, [("step.feedback", owned("feedback"))],
                 id="a binding name as a step table"),
    pytest.param({"steps": ["x"], "step": {"lint": {}}}, [("step.lint", NO_KIND)], id="an own step of no kind"),
    pytest.param({"step": {"lint": COMMAND}}, [("step.lint", NEEDS_AFTER)], id="an own step without after"),
    pytest.param({"step": {"lint": {"model": "m"}}}, [("step.lint", NO_KIND), ("step.lint", NEEDS_AFTER)],
                 id="no kind and no after"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "gates": ["review"]}}}, [("step.lint.gates", STEP_KEY)],
                 id="the engine's gates in a step table"),
    pytest.param({"steps": ["x"], "step": {"review": {"result": "review", "role": "critic"}}},
                 [("step.review.result", STEP_KEY), ("step.review.role", STEP_KEY)], id="the engine's grammar"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, 7: 1}}}, [("step.lint.7", STEP_KEY)],
                 id="a non-string key in a step table"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, **AGENT}}}, [("step.lint.run", WITH_PROMPT)],
                 id="run and prompt together"),
    pytest.param({"steps": ["x"], "step": {"review": {**AGENT, "instructions": "Be brief."}}},
                 [("step.review.instructions", INSTRUCTIONS_WITH_PROMPT)], id="instructions with prompt"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "after": "implement"}}},
                 [("step.lint.after", AFTER_WITH_STEPS)], id="after in a flow with steps"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "after": 3}}},
                 [("step.lint.after", AFTER_WITH_STEPS)], id="after of any value in a flow with steps"),
    pytest.param({"step": {"lint": {"prompt": "lint.md", "after": "implement"}}}, [("step.lint.prompt", PROMPT)],
                 id="prompt a bare string"),
    pytest.param({"step": {"lint": {"prompt": {"path": "a.md"}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt without text"),
    pytest.param({"step": {"lint": {"prompt": {**PROMPT_TABLE, "extra": "x"}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt with another key"),
    pytest.param({"step": {"lint": {"prompt": {"path": "a.md", "text": " "}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt with a blank text"),
    pytest.param({"step": {"lint": {"run": [], "after": "implement"}}}, [("step.lint.run", RUN)], id="run empty"),
    pytest.param({"step": {"lint": {"run": ["make"] * 9, "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="nine commands"),
    pytest.param({"step": {"lint": {"run": "make", "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="run a string"),
    pytest.param({"step": {"lint": {"run": ["make", ""], "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="a blank command"),
    pytest.param({"step": {"review": {"instructions": "x" * 2001}}}, [("step.review.instructions", INSTRUCTIONS)],
                 id="instructions of 2001 characters"),
    pytest.param({"step": {"review": {"instructions": " "}}}, [("step.review.instructions", INSTRUCTIONS)],
                 id="instructions blank"),
    pytest.param({"step": {"review": {"model": ""}}}, [("step.review.model", TEXT)], id="model empty"),
    pytest.param({"step": {"review": {"inputs": "card"}}}, [("step.review.inputs", TEXTS)], id="inputs a string"),
    pytest.param({"step": {"review": {"inputs": ["card", 3]}}}, [("step.review.inputs", TEXTS)],
                 id="an integer in inputs"),
    pytest.param({"step": {"lint": {**AGENT, "after": "implement", "blocks": "no"}}},
                 [("step.lint.blocks", BOOLEAN)], id="blocks a string"),
    pytest.param({"step": {"review": {"on_fail": ""}}}, [("step.review.on_fail", STEP_NAME)], id="on_fail empty"),
    pytest.param({"step": {"review": {"on_fail": ["implement"]}}}, [("step.review.on_fail", STEP_NAME)],
                 id="a list as on_fail"),
    pytest.param({"step": {"lint": {**AGENT, "after": 3}}}, [("step.lint.after", STEP_NAME)], id="after a number"),
    pytest.param({"step": {"review": {"max_loops": True}}}, [("step.review.max_loops", LOOPS)], id="max_loops true"),
    pytest.param({"step": {"review": {"max_loops": 0}}}, [("step.review.max_loops", LOOPS)], id="max_loops 0"),
    pytest.param({"step": {"review": {"max_loops": 6}}}, [("step.review.max_loops", LOOPS)], id="max_loops 6"),
    pytest.param({"step": {"review": {"max_loops": 2.0}}}, [("step.review.max_loops", LOOPS)],
                 id="max_loops a float"),
    pytest.param({"step": {"review": {"timeout_minutes": 0}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes 0"),
    pytest.param({"step": {"review": {"timeout_minutes": 1441}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes 1441"),
    pytest.param({"step": {"review": {"timeout_minutes": False}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes false"),
    pytest.param({"step": {"review": {"on_fail": "mark_done"}}}, [("step.review.on_fail", placed("mark_done"))],
                 id="on_fail bookkeeping"),
    pytest.param({"step": {"review": {"on_fail": "result"}}}, [("step.review.on_fail", owned("result"))],
                 id="on_fail a binding name"),
])
def test_read_flow_refuses(document, expected):
    flow, problems = read_flow(document)
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("document, name", [
    pytest.param({}, None, id="nothing"),
    pytest.param({"name": "task"}, "task", id="a name only"),
])
def test_a_flow_with_nothing_written(document, name):
    assert read_flow(document) == (Flow(name=name, steps=None, remove=(), verify=True, tables={}), ())


def test_the_owners_flow_is_read():
    table = {"prompt": PROMPT_TABLE, "blocks": True, "on_fail": "implement"}
    flow, problems = read_flow({"steps": ["explore", "implement", "security_review"],
                                "step": {"security_review": table}})
    assert problems == ()
    assert flow == Flow(name=None, steps=("explore", "implement", "security_review"), remove=(), verify=True,
                        tables={"security_review": table})


CHANGELOG = {"path": ".unlit/prompts/changelog.md", "text": "Write the changelog entry."}


@pytest.mark.parametrize("document, expected", [
    pytest.param({"name": "quick", "remove": ["spec", "validate_spec", "plan", "validate_plan"]},
                 Flow(name="quick", steps=None, remove=("spec", "validate_spec", "plan", "validate_plan"), verify=True,
                      tables={}), id="quick"),
    pytest.param({"step": {"review": {"instructions": "Reject any new dependency."},
                           "build": {"after": "implement", "run": ["cargo build --locked"], "on_fail": "implement"},
                           "changelog": {"after": "review", "prompt": CHANGELOG, "blocks": False}}},
                 Flow(name=None, steps=None, remove=(), verify=True,
                      tables={"review": {"instructions": "Reject any new dependency."},
                              "build": {"after": "implement", "run": ["cargo build --locked"], "on_fail": "implement"},
                              "changelog": {"after": "review", "prompt": CHANGELOG, "blocks": False}}),
                 id="task with review, build and changelog"),
    pytest.param({"name": "task", "verify": False, "remove": [],
                  "step": {"fix": {"model": "opus", "max_loops": 5, "timeout_minutes": 1440, "inputs": []}}},
                 Flow(name="task", steps=None, remove=(), verify=False,
                      tables={"fix": {"model": "opus", "max_loops": 5, "timeout_minutes": 1440, "inputs": []}}),
                 id="every value at its edge"),
])
def test_the_three_first_flows_are_read(document, expected):
    assert read_flow(document) == (expected, ())


def test_the_tables_keep_the_documents_order():
    flow, _ = read_flow({"step": {"zeta": {**COMMAND, "after": "implement"}, "alpha": {**AGENT, "after": "zeta"}}})
    assert flow is not None
    assert list(flow.tables) == ["zeta", "alpha"]


def test_every_problem_is_named_in_the_documents_order():
    document = {
        "verify": "no",
        "steps": ["explore", "explore", "worktree"],
        "remove": ["spec"],
        "step": {
            "b": {"timeout_minutes": 0, "after": "x", "model": ""},
            "a": "not a table",
        },
        "colour": "red",
    }
    assert pairs(read_flow(document)[1]) == [
        ("verify", BOOLEAN),
        ("steps", COMBINED),
        ("steps[1]", TWICE),
        ("steps[2]", placed("worktree")),
        ("step.b", NO_KIND),
        ("step.b.timeout_minutes", MINUTES),
        ("step.b.after", AFTER_WITH_STEPS),
        ("step.b.model", TEXT),
        ("step.a", "must be a table"),
        ("colour", FLOW_KEY),
    ]


def test_a_long_list_still_has_its_entries_judged():
    steps = [*WORK_STEPS, *OWN_NAMES[:13], "explore"]
    flow, problems = read_flow({"steps": steps, "step": {name: AGENT for name in OWN_NAMES[:13]}})
    assert (flow, pairs(problems)) == (None, [("steps", "holds 21 steps; at most 20"), ("steps[20]", TWICE)])


@pytest.mark.parametrize("name", BOOKKEEPING)
def test_a_bookkeeping_name_is_refused_everywhere(name):
    message = placed(name)
    assert pairs(read_flow({"steps": ["explore", name]})[1]) == [("steps[1]", message)]
    assert pairs(read_flow({"remove": [name]})[1]) == [("remove[0]", message)]
    assert pairs(read_flow({"step": {name: COMMAND}})[1]) == [(f"step.{name}", message)]
    assert pairs(read_flow({"step": {"lint": {**COMMAND, "after": name}}})[1]) == [("step.lint.after", message)]
    assert pairs(read_flow({"step": {"review": {"on_fail": name}}})[1]) == [("step.review.on_fail", message)]


@pytest.mark.parametrize("document, expected", [
    pytest.param({"steps": ["card"]}, [("steps[0]", owned("card"))], id="card in steps"),
    pytest.param({"step": {"feedback": AGENT}}, [("step.feedback", owned("feedback"))], id="feedback as a table"),
    pytest.param({"steps": ["worktree"]}, [("steps[0]", placed("worktree"))], id="worktree is bookkeeping first"),
    pytest.param({"step": {"worktree": COMMAND}}, [("step.worktree", placed("worktree"))],
                 id="worktree as a table is bookkeeping first"),
    pytest.param({"remove": ["card", "card"]}, [("remove[0]", owned("card")), ("remove[1]", owned("card"))],
                 id="a binding name before twice"),
    pytest.param({"remove": ["fix", "fix"]}, [("remove[0]", NOT_WORK), ("remove[1]", NOT_WORK)],
                 id="no built-in step before twice"),
])
def test_a_name_the_binding_owns_is_refused(document, expected):
    flow, problems = read_flow(document)
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("name, table, expected", [
    pytest.param("review", {"run": ["make"]}, [("step.review.run", NOT_BUILT_IN)], id="built-in run"),
    pytest.param("review", {"blocks": True}, [("step.review.blocks", NOT_BUILT_IN)], id="built-in blocks"),
    pytest.param("review", {"after": "implement"}, [("step.review.after", NOT_BUILT_IN)], id="built-in after"),
    pytest.param("lint", {**AGENT, "after": "review", "instructions": "x"}, [("step.lint.instructions", NOT_AGENT)],
                 id="own agent instructions"),
    pytest.param("lint", {**COMMAND, "after": "review", "instructions": "x"},
                 [("step.lint.instructions", NOT_COMMAND)], id="command instructions"),
    pytest.param("lint", {**COMMAND, "after": "review", "model": "opus"}, [("step.lint.model", NOT_COMMAND)],
                 id="command model"),
    pytest.param("lint", {**COMMAND, "after": "review", "inputs": ["card"]}, [("step.lint.inputs", NOT_COMMAND)],
                 id="command inputs"),
    pytest.param("lint", {**COMMAND, "after": "review", "timeout_minutes": 5},
                 [("step.lint.timeout_minutes", NOT_COMMAND)], id="command timeout_minutes"),
    pytest.param("lint", {"after": "review", "instructions": "x"}, [("step.lint", NO_KIND)],
                 id="an undetermined kind refuses nothing"),
    pytest.param("review", {"run": "make"}, [("step.review.run", NOT_BUILT_IN)], id="a refused key's value is not judged"),
])
def test_each_kind_refuses_its_column(name, table, expected):
    flow, problems = read_flow({"step": {name: table}})
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("name, table", [
    pytest.param("lint", {**AGENT, "after": "review", "model": "opus", "inputs": ["card"], "blocks": False,
                          "on_fail": "implement", "max_loops": 1, "timeout_minutes": 30}, id="an own agent step"),
    pytest.param("lint", {**COMMAND, "after": "review", "blocks": True, "on_fail": "implement", "max_loops": 5},
                 id="a command step"),
    pytest.param("implement", {**AGENT, "model": "opus", "inputs": ["card", "feedback"], "on_fail": "explore",
                               "max_loops": 2, "timeout_minutes": 60}, id="a built-in step"),
])
def test_each_kind_takes_its_column(name, table):
    assert read_flow({"step": {name: table}}) == (Flow(name=None, steps=None, remove=(), verify=True,
                                                       tables={name: table}), ())


def test_the_kind_comes_from_the_name_first():
    assert pairs(read_flow({"step": {"review": {"run": ["make"]}}})[1]) == [("step.review.run", NOT_BUILT_IN)]
    assert read_flow({"step": {"fix": AGENT}}) == (Flow(name=None, steps=None, remove=(), verify=True,
                                                        tables={"fix": AGENT}), ())


def test_the_flow_is_a_copy():
    table = {"run": ["make"], "after": "implement"}
    step = {"build": table}
    flow, _ = read_flow(MappingProxyType({"step": step}))
    step["lint"] = {"run": ["ruff check"], "after": "build"}
    step["build"] = {"run": ["other"], "after": "implement"}
    table["run"] = ["replaced"]
    table["on_fail"] = "implement"
    assert flow == Flow(name=None, steps=None, remove=(), verify=True,
                        tables={"build": {"run": ["make"], "after": "implement"}})


@pytest.mark.parametrize("document", [
    pytest.param(None, id="none"),
    pytest.param(3, id="an integer"),
    pytest.param({"steps"}, id="a set"),
    pytest.param([[["x"]]], id="nested lists"),
    pytest.param(date(2026, 12, 8), id="a date"),
    pytest.param({"name": date(2026, 12, 8), "steps": date(2026, 12, 8), "remove": date(2026, 12, 8),
                  "verify": date(2026, 12, 8), "step": date(2026, 12, 8)}, id="a date for every key"),
    pytest.param({"step": {"lint": date(2026, 12, 8)}}, id="a date as a step table"),
    pytest.param({"steps": ["lint"], "step": {"lint": {key: date(2026, 12, 8) for key in (
        "prompt", "run", "instructions", "model", "inputs", "blocks", "on_fail", "max_loops", "timeout_minutes",
        "after")}}}, id="a date for every key of a step"),
    pytest.param({"steps": [[1], {2}], "remove": [None], "step": {"lint": {"prompt": {"path": [], "text": {}}}}},
                 id="unhashable values where names go"),
    pytest.param({"step": {"review": {"on_fail": {"x": 1}}, "lint": {**AGENT, "after": [[]]}}},
                 id="unhashable on_fail and after"),
    pytest.param({(1, 2): None, None: None, 3.5: [], frozenset(): set()}, id="hashable non-string keys"),
    pytest.param({"step": {(1, 2): COMMAND, None: {}}}, id="hashable non-string step names"),
])
def test_read_flow_never_raises(document):
    flow, problems = read_flow(document)
    assert flow is None
    assert problems != ()
    assert all(isinstance(problem.key, str) and isinstance(problem.message, str) for problem in problems)


def test_each_limit_takes_its_edge():
    steps = [*WORK_STEPS, *OWN_NAMES[:12], "lint"]
    tables = {name: AGENT for name in OWN_NAMES[:12]}
    tables["lint"] = {"run": ["make"] * 8}
    tables["review"] = {"instructions": "x" * 2000, "max_loops": 5, "timeout_minutes": 1440}
    tables["fix"] = {"max_loops": 1, "timeout_minutes": 1}
    flow, problems = read_flow({"steps": steps, "step": tables})
    assert problems == ()
    assert flow == Flow(name=None, steps=tuple(steps), remove=(), verify=True, tables=tables)
