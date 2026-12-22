"""The test map against the pinned `am`'s inventory, the committed recordings and `NOT_RECORDED.md`, read without `am`."""

import ast
from pathlib import Path

import pytest

from tests.scenario.map_checks import map_failures
from tests.scenario.pin_inventory import AM_TESTS, PIN_TESTS
from tests.scenario.recorder import SCENARIOS
from tests.scenario.recording import RECORDINGS_DIR, load
from tests.scenario.seam_recording import SEAMS_DIR

SCENARIO_DIR = Path(__file__).parent
"""The folder of the scenario tests, the map and `NOT_RECORDED.md`."""


def _inputs():
    recorded = {path.stem for path in RECORDINGS_DIR.glob("*.json")}
    for path in SEAMS_DIR.glob("*.json"):
        recorded |= {f"{path.stem}:{case['id']}" for case in load(path)["cases"]}
    entries = [line[3:] for line in (SCENARIO_DIR / "NOT_RECORDED.md").read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
    defined = {}
    for path in SCENARIO_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        defined[f"tests/scenario/{path.name}"] = {
            node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
    return {
        "text": (SCENARIO_DIR / "TEST_MAP.md").read_text(encoding="utf-8"),
        "recorded": recorded,
        "entries": entries,
        "defined": defined,
        "scenarios": set(SCENARIOS),
    }


def test_the_map_has_no_failures():
    assert map_failures(**_inputs()) == []


def _line(text, start):
    return next(line for line in text.splitlines() if line.startswith(start))


def _drop(start):
    def change(inputs):
        line = _line(inputs["text"], start)
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", "", 1)}

    return change


def _duplicate(start):
    def change(inputs):
        line = _line(inputs["text"], start)
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line}\n", 1)}

    return change


def _swap(first, second):
    def change(inputs):
        a, b = _line(inputs["text"], first), _line(inputs["text"], second)
        return {**inputs, "text": inputs["text"].replace(f"{a}\n{b}\n", f"{b}\n{a}\n", 1)}

    return change


def _edit(start, old, new):
    def change(inputs):
        line = _line(inputs["text"], start)
        assert old in line, f"{old!r} is not in {line!r}"
        return {**inputs, "text": inputs["text"].replace(line, line.replace(old, new, 1), 1)}

    return change


def _recorded(add=(), remove=()):
    def change(inputs):
        return {**inputs, "recorded": (inputs["recorded"] | set(add)) - set(remove)}

    return change


def _entry(name):
    def change(inputs):
        return {**inputs, "entries": [*inputs["entries"], name]}

    return change


def _case_row(start, case):
    def change(inputs):
        line = _line(inputs["text"], start)
        test = line.split("`")[1]
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line.replace(test, f'{test}[{case}]', 1)}\n", 1)}

    return change


def _renamed_row(start, name):
    def change(inputs):
        line = _line(inputs["text"], start)
        test = line.split("`")[1]
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line.replace(test, name, 1)}\n", 1)}

    return change


def _without_findings(inputs):
    return {**inputs, "text": inputs["text"].replace("## Findings\n", "## Findings, gone\n", 1)}


def _findings_without_bullets(inputs):
    lines, inside = [], False
    for line in inputs["text"].splitlines():
        if line.startswith("## "):
            inside = line == "## Findings"
        lines.append(f"* {line[2:]}" if inside and line.startswith("- ") else line)
    return {**inputs, "text": "\n".join(lines) + "\n"}


FAKE_ROW = "| `test_the_hold_names_are_pinned_and_are_the_conftest_twins` |"
LAUNCHER_ROW = "| `test_stderr_is_merged_into_the_same_log` |"
STEPS_FIRST = "| `test_worktree_paths_takes_only_the_worktree_lines` |"
STEPS_SECOND = "| `test_worktree_paths_of_empty_output_is_empty` |"
REDUCERS_ROW = "| `test_a_single_blocker_is_counted_and_named` |"
INTEGRATE_ROW = "| `test_bad_arguments_raise_before_any_git_invocation` | `steps:integrate."
PROBE_ROW = "| `test_only_the_isolating_modes_can_be_probed` |"
IN_PART_ROW = "| `test_a_missing_git_executable_becomes_a_git_error` |"
NO_TEST_ROW = "| `one_card_run` |"
HYGIENE_FIRST = "| `test_wait_for_file_fails_fast_with_the_output_of_a_child_that_exited` |"
HYGIENE_SECOND = "| `test_wait_for_file_fails_at_its_deadline_while_the_child_lives` |"
MILESTONE_HEADING = "## tests/e2e/test_real_harness_milestone.py"

MUTATIONS = [
    pytest.param(
        _drop(FAKE_ROW), "missing test:", "test_the_hold_names_are_pinned_and_are_the_conftest_twins", id="F2-drop-a-fake-claude-row"
    ),
    pytest.param(_duplicate(LAUNCHER_ROW), "twice:", "test_stderr_is_merged_into_the_same_log", id="F3-duplicate-a-launcher-row"),
    pytest.param(_swap(STEPS_FIRST, STEPS_SECOND), "out of order:", "test_worktree_paths", id="F2-swap-two-steps-rows"),
    pytest.param(
        _edit(FAKE_ROW, "::test_the_hold_names_are_pinned`", "::test_no_such_function`"),
        "carried:",
        "test_no_such_function",
        id="F6-carried-names-a-missing-function",
    ),
    pytest.param(
        _edit(REDUCERS_ROW, "| the pure gates; carried and reshaped by milestone 1 (design l. 171) |", "|  |"),
        "left:",
        "test_a_single_blocker_is_counted_and_named",
        id="F7-left-with-an-empty-reason",
    ),
    pytest.param(
        _edit(INTEGRATE_ROW, "`steps:integrate.bad_arguments_raise_before_any_git_invocation_*`", "`steps:no_such_case`"),
        "missing recording:",
        "steps:no_such_case",
        id="F5-a-seam-row-names-a-missing-case",
    ),
    pytest.param(
        _edit(PROBE_ROW, "`launcher:probe_refuses_*`", "`launcher:probe_never_*`"),
        "missing recording:",
        "launcher:probe_never_*",
        id="F5-a-star-matching-nothing",
    ),
    pytest.param(_without_findings, "findings:", "Findings", id="F1-no-findings-section"),
    pytest.param(
        _entry("launcher: test_no_such_launcher_test"),
        "seam entry:",
        "test_no_such_launcher_test",
        id="F9-a-launcher-heading-cited-by-no-row",
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "`launcher.direct_stderr_is_merged_into_the_log`"),
        "bad row:",
        "test_stderr_is_merged_into_the_same_log",
        id="F10-a-malformed-row",
    ),
    pytest.param(
        _recorded(add={"steps:worktree.a_new_case"}), "unmapped recording:", "steps:worktree.a_new_case", id="F4-an-extra-recorded-name"
    ),
    pytest.param(_recorded(remove={"wiring_card_run"}), "missing recording:", "wiring_card_run", id="F5-a-removed-recorded-name"),
    pytest.param(_entry("an_unlisted_scenario"), "not recorded:", "an_unlisted_scenario", id="F8-an-entry-no-row-cites"),
    pytest.param(
        _case_row(LAUNCHER_ROW, "x"),
        "twice:",
        "test_stderr_is_merged_into_the_same_log has a whole row",
        id="F3-a-whole-row-and-a-case-row",
    ),
    pytest.param(
        _renamed_row(LAUNCHER_ROW, "test_no_such_pin_test"), "unknown test:", "test_no_such_pin_test", id="F2-a-row-for-an-unknown-test"
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "not recorded"),
        "seam entry:",
        "test_stderr_is_merged_into_the_same_log",
        id="F9-a-seam-row-not-recorded-without-an-entry",
    ),
    pytest.param(
        _edit(IN_PART_ROW, "`steps, in part: ", "`steps, partly: "),
        "seam entry:",
        "test_a_missing_git_executable_becomes_a_git_error",
        id="F9-an-in-part-row-without-its-entry",
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "carryed"),
        "bad row:",
        "carryed",
        id="F10-a-typo-in-the-proof-cell",
    ),
    pytest.param(_findings_without_bullets, "findings:", "has no bullet", id="F1-findings-without-a-bullet"),
    pytest.param(
        _drop(MILESTONE_HEADING),
        "missing test:",
        "tests/e2e/test_real_harness_milestone.py: the section is missing",
        id="F2-a-missing-section",
    ),
    pytest.param(
        _edit(NO_TEST_ROW, "`one_card_run`", "`no_such_run`"),
        "missing recording:",
        "no_such_run",
        id="F5-the-no-test-section-names-a-missing-recording",
    ),
    pytest.param(
        _edit(NO_TEST_ROW, "`one_card_run`", "one_card_run"),
        "bad row:",
        "Recordings with no am test",
        id="F10-a-malformed-no-test-row",
    ),
    pytest.param(
        _edit(FAKE_ROW, "`tests/scenario/test_fake_claude.py::test_the_hold_names_are_pinned`", "the hold names"),
        "carried:",
        "test_the_hold_names_are_pinned_and_are_the_conftest_twins names no",
        id="F6-carried-names-no-test",
    ),
    pytest.param(
        _swap(HYGIENE_FIRST, HYGIENE_SECOND),
        "not recorded:",
        "UNRECORDED's order",
        id="F8-not-recorded-rows-out-of-order",
    ),
]


@pytest.mark.parametrize("change, start, name", MUTATIONS)
def test_each_map_check_names_its_failure(change, start, name):
    failures = map_failures(**change(_inputs()))

    assert [failure for failure in failures if failure.startswith(start) and name in failure] != [], failures


def test_the_inventory_counts():
    assert {file: len(tests) for file, tests in PIN_TESTS.items()} == {
        "tests/e2e/test_fake_claude.py": 99,
        "tests/e2e/test_real_harness.py": 2,
        "tests/e2e/test_real_harness_integrate.py": 1,
        "tests/e2e/test_real_harness_milestone.py": 1,
        "tests/e2e/test_real_harness_parallel.py": 1,
        "tests/harness/test_launcher.py": 61,
        "tests/steps/test_docs_commit.py": 37,
        "tests/steps/test_integrate.py": 39,
        "tests/steps/test_plan_check.py": 41,
        "tests/steps/test_rollup.py": 35,
        "tests/steps/test_stale_base.py": 9,
        "tests/steps/test_verify.py": 87,
        "tests/steps/test_worktree.py": 44,
        "tests/steps/test_reducers.py": 100,
    }
    assert sum(len(tests) for file, tests in AM_TESTS.items() if file.startswith("tests/e2e/")) == 86
    assert [file for file, tests in PIN_TESTS.items() if len(set(tests)) != len(tests)] == []
