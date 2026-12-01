"""The test map against the pinned `am`'s inventory, the committed recordings and `NOT_RECORDED.md`, read without `am`."""

from tests.scenario.pin_inventory import AM_TESTS, PIN_TESTS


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
