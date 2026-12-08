from unlit.modules.profile.domain.published import KEYS, PHASES, Key, Profile


def test_the_phases_are_these_eight_in_order():
    assert PHASES == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def test_as_document_has_every_key():
    assert Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    ).as_document() == {
        "version": 1,
        "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"},
        "verify": {"commands": []},
        "harness": {"timeout": None, "timeouts": {}},
        "docs": {"specs": "docs/superpowers/specs", "plans": "docs/superpowers/plans"},
        "check": {"commands": [], "max_fixes": 2, "protected": []},
    }


def test_as_document_shows_the_check_table():
    document = Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
        check_commands=("a", "b"), check_max_fixes=3, check_protected=("x/",),
    ).as_document()
    assert document["check"] == {"commands": ["a", "b"], "max_fixes": 3, "protected": ["x/"]}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check"]


def _profile(**edits) -> Profile:
    return Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans", **edits,
    )


def test_as_document_shows_the_workflow_table():
    document = _profile(task_remove=("a",), task_add=({"name": "x"},)).as_document()
    assert document["workflow"] == {"task": {"remove": ["a"], "add": [{"name": "x"}]}}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check", "workflow"]


def test_a_profile_without_edits_has_no_task_edits():
    profile = _profile()
    assert (profile.task_remove, profile.task_add, profile.task_edits) == ((), (), None)
    assert list(profile.as_document()) == ["version", "run", "verify", "harness", "docs", "check"]


def test_task_edits_always_has_both_keys():
    assert (_profile(task_remove=("a",)).task_edits, _profile(task_add=({},)).task_edits) == (
        {"remove": ["a"], "add": []}, {"remove": [], "add": [{}]},
    )


def test_as_document_hands_on_the_tables_and_fresh_lists():
    table = {"name": "x"}
    profile = _profile(task_add=(table,))
    first = profile.as_document()["workflow"]["task"]
    first["add"].append({"name": "y"})
    first["remove"].append("z")
    again = profile.as_document()["workflow"]["task"]
    assert (again, again["add"][0] is table) == ({"remove": [], "add": [{"name": "x"}]}, True)


def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "workflow.task.remove", "workflow.task.add",
    ]


def test_the_key_catalogue_is_this_table():
    assert KEYS == (
        Key("version", "integer", "1", "exactly 1", "the version of the profile format"),
        Key("run.base_branch", "string", "the repository's default branch", "a non-empty string",
            "the branch stories are based on and merged into"),
        Key("run.max_concurrent", "integer", "4", "1 or more", "how many stories run at once"),
        Key("run.isolation", "string", "auto", "one of auto, bwrap, unshare, none", "how a story's commands are isolated"),
        Key("verify.commands", "list of strings", "[]", "a list of non-empty strings", "the commands that gate a story"),
        Key("harness.timeout", "integer", "the engine's default", "an integer from 60 to 86400",
            "seconds a harness phase may run"),
        Key("harness.timeouts.<phase>", "integer per phase name", "unset",
            "an integer from 60 to 86400, under one of the phases "
            "explore, spec, validate_spec, plan, validate_plan, implement, review, resolve",
            "seconds one named phase may run, overriding harness.timeout"),
        Key("docs.specs", "string", "docs/superpowers/specs", "a non-empty relative path", "the folder holding specs"),
        Key("docs.plans", "string", "docs/superpowers/plans", "a non-empty relative path", "the folder holding plans"),
        Key("check.commands", "list of strings", "[]", "a list of non-empty strings",
            "the checker commands; none means no checker"),
        Key("check.max_fixes", "integer", "2", "an integer from 1 to 5",
            "how many times the fixer may run for one subtask"),
        Key("check.protected", "list of strings", "[]", "a list of non-empty relative paths with no `..` part",
            "what the fixer may not change"),
        Key("workflow.task.remove", "list of strings", "[]", "a list of non-empty strings",
            "the phases of task this repository does not run"),
        Key("workflow.task.add", "list of tables", "[]", "a list of tables", "the phases this repository adds to task"),
    )
