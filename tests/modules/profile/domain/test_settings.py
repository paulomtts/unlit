from types import MappingProxyType

import pytest

from unlit.modules.profile.domain.settings import (
    PHASES,
    SETTINGS,
    Flag,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableOfTables,
    Text,
    TextList,
    Whole,
)


@pytest.mark.parametrize("value, held", [
    pytest.param(1, True, id="the low end is held"),
    pytest.param(0, False, id="under the low end is refused"),
    pytest.param(2, False, id="over a single-value range is refused"),
    pytest.param(True, False, id="a boolean is not a number"),
    pytest.param("1", False, id="text is not a number"),
    pytest.param(1.0, False, id="a float is not a number"),
])
def test_whole_with_equal_ends_holds_exactly_that_value(value, held):
    assert Whole(1, 1).holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param(60, True, id="the low end is held"),
    pytest.param(86400, True, id="the high end is held"),
    pytest.param(59, False, id="under the low end is refused"),
    pytest.param(86401, False, id="over the high end is refused"),
])
def test_whole_with_both_ends_holds_the_range(value, held):
    assert Whole(60, 86400).holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param(1, True, id="the low end is held"),
    pytest.param(10**9, True, id="there is no high end"),
    pytest.param(0, False, id="under the low end is refused"),
])
def test_whole_without_a_high_end_holds_any_larger_value(value, held):
    assert Whole(1).holds(value) is held


@pytest.mark.parametrize("rule, type_, accepts", [
    pytest.param(Whole(1, 1), "integer", "exactly 1", id="a single value"),
    pytest.param(Whole(1), "integer", "1 or more", id="no high end"),
    pytest.param(Whole(60, 86400), "integer", "an integer from 60 to 86400", id="a range"),
    pytest.param(Text(), "string", "a non-empty string", id="text"),
    pytest.param(OneOf(("a", "b")), "string", "one of a, b", id="a choice"),
    pytest.param(TextList(), "list of strings", "a list of non-empty strings", id="a list"),
    pytest.param(RelativePath(), "string", "a non-empty relative path", id="a path"),
    pytest.param(RelativePathList(), "list of strings", "a list of non-empty relative paths with no `..` part",
                 id="a list of paths"),
    pytest.param(Flag(), "boolean", "a boolean", id="a boolean"),
    pytest.param(TableOfTables(), "table of tables", "a table of tables", id="a table of tables"),
])
def test_a_rule_says_its_type_and_what_it_accepts(rule, type_, accepts):
    assert (rule.type, rule.accepts) == (type_, accepts)


@pytest.mark.parametrize("value, held", [
    pytest.param("x", True, id="a word is held"),
    pytest.param("", False, id="empty is refused"),
    pytest.param(3, False, id="a number is refused"),
    pytest.param(None, False, id="nothing is refused"),
])
def test_text(value, held):
    assert Text().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param("a", True, id="an option is held"),
    pytest.param("c", False, id="another word is refused"),
    pytest.param(["a"], False, id="a list is refused"),
])
def test_one_of(value, held):
    assert OneOf(("a", "b")).holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param([], True, id="an empty list is held"),
    pytest.param(["a", "b c"], True, id="commands are held"),
    pytest.param(["a", ""], False, id="an empty command is refused"),
    pytest.param(["a", 1], False, id="a number among them is refused"),
    pytest.param("a", False, id="one command not in a list is refused"),
    pytest.param(("a",), False, id="a tuple is not a list"),
])
def test_text_list(value, held):
    assert TextList().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param("docs/x", True, id="a relative path is held"),
    pytest.param("/abs", False, id="an absolute path is refused"),
    pytest.param("", False, id="empty is refused"),
    pytest.param(3, False, id="a number is refused"),
])
def test_relative_path(value, held):
    assert RelativePath().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param([], True, id="an empty list is held"),
    pytest.param(["architecture/", "tests/architecture/", "pyproject.toml"], True, id="folders and files are held"),
    pytest.param(["a/"], True, id="a trailing slash is held"),
    pytest.param(["..x", "x..y"], True, id="two dots inside a name are held"),
    pytest.param("architecture/", False, id="one path not in a list is refused"),
    pytest.param(("a",), False, id="a tuple is not a list"),
    pytest.param(["a", ""], False, id="an empty path is refused"),
    pytest.param(["a", 1], False, id="a number among them is refused"),
    pytest.param(["/etc"], False, id="an absolute path is refused"),
    pytest.param([".."], False, id="the parent alone is refused"),
    pytest.param(["../x"], False, id="a leading parent part is refused"),
    pytest.param(["a/../b"], False, id="a parent part in the middle is refused"),
    pytest.param(["a/.."], False, id="a trailing parent part is refused"),
])
def test_relative_path_list(value, held):
    assert RelativePathList().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param(True, True, id="true is held"),
    pytest.param(False, True, id="false is held"),
    pytest.param(1, False, id="one is not a boolean"),
    pytest.param(0, False, id="zero is not a boolean"),
    pytest.param("true", False, id="text is not a boolean"),
    pytest.param(None, False, id="nothing is refused"),
])
def test_flag(value, held):
    assert Flag().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param({}, True, id="an empty table is held"),
    pytest.param({"a": {}}, True, id="one empty table is held"),
    pytest.param({"a": {"x": 1}, "b": {}}, True, id="tables with anything in them are held"),
    pytest.param(MappingProxyType({}), True, id="a read-only table is held"),
    pytest.param([], False, id="a list is refused"),
    pytest.param("x", False, id="a string is refused"),
    pytest.param({"a": 1}, False, id="a table holding a number is refused"),
    pytest.param({"a": "x"}, False, id="a table holding a string is refused"),
    pytest.param({"a": []}, False, id="a table holding a list is refused"),
    pytest.param({"a": {}, "b": 1}, False, id="a number among the tables is refused"),
])
def test_table_of_tables(value, held):
    assert TableOfTables().holds(value) is held


def test_the_settings_are_these_nineteen_in_order():
    assert [s.name for s in SETTINGS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "resources.agents_max", "resources.gates_max", "resources.gate_nice",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]


@pytest.mark.parametrize("setting", [s for s in SETTINGS if s.default is not None], ids=lambda s: s.name)
def test_a_default_satisfies_its_own_rule(setting: Setting):
    assert setting.rule.holds(list(setting.default) if isinstance(setting.default, tuple) else setting.default)


def test_the_phases_are_these_eight_in_order():
    assert PHASES == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def test_only_the_per_phase_setting_names_phases():
    assert [s.name for s in SETTINGS if s.per] == ["harness.timeouts.<phase>"]


def test_a_phase_time_limit_is_held_to_the_same_rule_as_the_overall_one():
    rules = {s.name: s.rule for s in SETTINGS}
    assert rules["harness.timeouts.<phase>"] is rules["harness.timeout"]


def test_a_setting_without_a_default_says_what_is_shown_instead():
    shown = {s.name: s.shown_default for s in SETTINGS if s.default is None}
    assert shown == {
        "run.base_branch": "the repository's default branch",
        "harness.timeout": "the engine's default",
        "harness.timeouts.<phase>": "unset",
        "resources.agents_max": "the machine's limit",
        "resources.gates_max": "the machine's limit",
        "resources.gate_nice": "the machine's value",
    }


@pytest.mark.parametrize("setting, shown", [
    pytest.param(next(s for s in SETTINGS if s.name == "workflow.<flow>.verify"), "true", id="verify is shown true"),
    pytest.param(next(s for s in SETTINGS if s.name == "workflow.<flow>.step"), "{}", id="step is shown as a table"),
    pytest.param(Setting("x", Flag(), "a flag that is off", default=False), "false", id="a false flag is shown false"),
])
def test_a_flag_and_a_table_default_are_shown_as_toml(setting: Setting, shown: str):
    assert setting.shown_default == shown


def test_the_default_step_table_of_a_flow_cannot_be_changed():
    default = next(s for s in SETTINGS if s.name == "workflow.<flow>.step").default
    with pytest.raises(TypeError):
        default["x"] = {}
