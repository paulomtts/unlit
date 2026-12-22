from collections.abc import Mapping

from unlit.modules.profile.application.logic.prompt_paths import prompt_path_problem
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASE_KEY, Problem, Profile
from unlit.modules.profile.domain.settings import PHASES, SETTINGS, Setting

_BY_NAME = {setting.name: setting for setting in SETTINGS}
_PHASE_PREFIX = PHASE_KEY.removesuffix("<phase>")
_TOP = tuple(dict.fromkeys(name.split(".")[0] for name in _BY_NAME))
_FLOW_PREFIX = "workflow.<flow>."
_FLOW_KEYS = tuple(name.removeprefix(_FLOW_PREFIX) for name in _BY_NAME if name.startswith(_FLOW_PREFIX))
_ENGINE_FLOWS = ("integrate", "repair")
_FIRST_CHARACTERS = "abcdefghijklmnopqrstuvwxyz"
_NAME_CHARACTERS = _FIRST_CHARACTERS + "0123456789_"
_NOT_A_FLOW_NAME = "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"

_Found = tuple[object, tuple[Problem, ...]]
_Table = tuple[Mapping[str, object], tuple[Problem, ...]]
_Flow = tuple[str, Mapping[str, object]]


def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default, the three keys of resources being
    `None` when left out. Refuses with `ProfileInvalid`, naming
    every problem at once, when the document holds a key the profile does not have, a table that is not one, a value its
    setting does not accept, a time limit under a name that is not a phase, a flow under a name that is not a flow name
    or is the engine's own workflow, a flow that writes both steps and remove, or a step's prompt that is not a path or
    not a relative path with no '..' part. The problems come in this order: the unknown top-level keys, in the
    document's order; then, for each of the tables run, verify, harness, docs, check, resources in that order, that it
    is not a table or its unknown keys, in the document's order; then that workflow is not a table, or, for each flow in the
    document's order, that its name is refused, that it is not a table or its unknown keys, a table refused being
    neither read nor reported further; then the values, in the order of the keys of the profile, so those of resources
    after check.protected, those of harness.timeouts being first the names that are not phases and then the values of the
    phases, both in the document's order; then, flow by flow in the document's order, the values of steps, remove, verify and step, that
    steps and remove are both written, and the prompts of its step tables in their order. Each flow is handed on as
    `{"name": <flow>}` followed by the keys the file wrote, each the value it held; nothing of a step table but its
    prompt is judged."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
    resources, resources_table = _table(document, "resources")
    flows, flows_table = _workflow(document)
    version, version_problems = _value(document, "version")
    base_branch, base_branch_problems = _value(run, "run.base_branch")
    max_concurrent, max_concurrent_problems = _value(run, "run.max_concurrent")
    isolation, isolation_problems = _value(run, "run.isolation")
    commands, commands_problems = _value(verify, "verify.commands")
    timeout, timeout_problems = _value(harness, "harness.timeout")
    timeouts, timeouts_problems = _timeouts(harness)
    specs, specs_problems = _value(docs, "docs.specs")
    plans, plans_problems = _value(docs, "docs.plans")
    checkers, checkers_problems = _value(check, "check.commands")
    max_fixes, max_fixes_problems = _value(check, "check.max_fixes")
    protected, protected_problems = _value(check, "check.protected")
    agents_max, agents_max_problems = _value(resources, "resources.agents_max")
    gates_max, gates_max_problems = _value(resources, "resources.gates_max")
    gate_nice, gate_nice_problems = _value(resources, "resources.gate_nice")
    read = tuple(_flow(name, table) for name, table in flows)
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *resources_table, *flows_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems, *agents_max_problems, *gates_max_problems, *gate_nice_problems,
        *(problem for _, flow_problems in read for problem in flow_problems),
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
        agents_max=agents_max, gates_max=gates_max, gate_nice=gate_nice,
        flows=tuple(flow for flow, _ in read),
    )


def _known(table: str) -> tuple[str, ...]:
    prefix = table + "."
    return tuple(dict.fromkeys(name.removeprefix(prefix).split(".")[0] for name in _BY_NAME if name.startswith(prefix)))


def _table(document: Mapping[str, object], name: str) -> _Table:
    value = document.get(name.rpartition(".")[2], {})
    if not isinstance(value, Mapping):
        return {}, (Problem(name, "must be a table"),)
    return value, _unknown(value, _known(name), name + ".")


def _unknown(table: Mapping[str, object], known: tuple[str, ...], prefix: str) -> tuple[Problem, ...]:
    return tuple(Problem(prefix + name, "is not a key of the profile") for name in table if name not in known)


def _value(table: Mapping[str, object], key: str) -> _Found:
    return _read(table, key.rpartition(".")[2], key, _BY_NAME[key])


def _read(table: Mapping[str, object], name: str, path: str, setting: Setting) -> _Found:
    if name not in table:
        return setting.default, ()
    if setting.rule.holds(table[name]):
        return table[name], ()
    return setting.default, (Problem(path, "must be " + setting.accepts),)


def _timeouts(harness: Mapping[str, object]) -> tuple[tuple[tuple[str, int], ...], tuple[Problem, ...]]:
    raw = harness.get("timeouts", {})
    if not isinstance(raw, Mapping):
        return (), (Problem("harness.timeouts", "must be a table of phase name to seconds"),)
    strangers = tuple(
        Problem(_PHASE_PREFIX + name, f"is not a phase; the phases are {', '.join(PHASES)}") for name in raw if name not in PHASES
    )
    found = {name: _read(raw, name, _PHASE_PREFIX + name, _BY_NAME[PHASE_KEY]) for name in raw if name in PHASES}
    seconds = tuple(sorted((name, value) for name, (value, _) in found.items() if isinstance(value, int)))
    return seconds, (*strangers, *(problem for _, problems in found.values() for problem in problems))


def _is_flow_name(name: object) -> bool:
    return (
        isinstance(name, str)
        and 1 <= len(name) <= 40
        and name[0] in _FIRST_CHARACTERS
        and all(character in _NAME_CHARACTERS for character in name)
    )


def _workflow(document: Mapping[str, object]) -> tuple[tuple[_Flow, ...], tuple[Problem, ...]]:
    value = document.get("workflow", {})
    if not isinstance(value, Mapping):
        return (), (Problem("workflow", "must be a table"),)
    flows: list[_Flow] = []
    problems: list[Problem] = []
    for name, table in value.items():
        key = f"workflow.{name}"
        if not _is_flow_name(name):
            problems.append(Problem(key, _NOT_A_FLOW_NAME))
        elif name in _ENGINE_FLOWS:
            problems.append(Problem(key, "is the engine's own workflow"))
        elif not isinstance(table, Mapping):
            problems.append(Problem(key, "must be a table"))
        else:
            flows.append((name, table))
            problems.extend(_unknown(table, _FLOW_KEYS, key + "."))
    return tuple(flows), tuple(problems)


def _flow(name: str, table: Mapping[str, object]) -> tuple[_Flow, tuple[Problem, ...]]:
    prefix = f"workflow.{name}."
    values = tuple(
        problem
        for key in _FLOW_KEYS
        for problem in _read(table, key, prefix + key, _BY_NAME[_FLOW_PREFIX + key])[1]
    )
    combined = (Problem(prefix + "steps", "cannot be combined with remove"),) if "steps" in table and "remove" in table else ()
    return (name, {"name": name, **table}), (*values, *combined, *_prompts(prefix, table.get("step")))


def _prompts(prefix: str, steps: object) -> tuple[Problem, ...]:
    if not isinstance(steps, Mapping) or not _BY_NAME[_FLOW_PREFIX + "step"].rule.holds(steps):
        return ()
    found = ((step, prompt_path_problem(table["prompt"])) for step, table in steps.items() if "prompt" in table)
    return tuple(Problem(f"{prefix}step.{step}.prompt", message) for step, message in found if message is not None)
