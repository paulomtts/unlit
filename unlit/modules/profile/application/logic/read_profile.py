from collections.abc import Mapping

from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASE_KEY, Problem, Profile
from unlit.modules.profile.domain.settings import PHASES, SETTINGS, Setting

_BY_NAME = {setting.name: setting for setting in SETTINGS}
_PHASE_PREFIX = PHASE_KEY.removesuffix("<phase>")
_TOP = tuple(dict.fromkeys(name.split(".")[0] for name in _BY_NAME))

_Found = tuple[object, tuple[Problem, ...]]
_Table = tuple[Mapping[str, object], tuple[Problem, ...]]


def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default. Refuses with `ProfileInvalid`, naming
    every problem at once, when the document holds a key the profile does not have, a table that is not one, a value its
    setting does not accept, or a time limit under a name that is not a phase. The problems come in this order: the
    unknown top-level keys, in the document's order; then, for each of the tables run, verify, harness, docs, check,
    workflow and workflow.task in that order, that it is not a table or its unknown keys, in the document's order, a
    table under one that is not a table being neither read nor reported; then the values, in the order of the keys of
    the profile, those of harness.timeouts being first the names that are not phases and then the values of the phases,
    both in the document's order. The tables of workflow.task.add are handed on as they are, unjudged."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
    workflow, workflow_table = _table(document, "workflow")
    task, task_table = _table(workflow, "workflow.task")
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
    remove, remove_problems = _value(task, "workflow.task.remove")
    add, add_problems = _value(task, "workflow.task.add")
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *workflow_table, *task_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems, *remove_problems, *add_problems,
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
        task_remove=tuple(remove), task_add=tuple(add),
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
