import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.size_rule import counted_files, size_findings
from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.published import Finding

_TOO_MANY_FILES = f"names {MAX_FILES + 1} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"
_TOO_MANY_LINES = f"est_lines is {MAX_LINES + 1}; at most {MAX_LINES}"


def _app_files(count: int) -> tuple[str, ...]:
    return tuple(f"unlit/app_{place}.py" for place in range(count))


def _one_subtask(**changes: object):
    return proposal(milestone(), story("a"), subtask("a1", "a", **changes))


def test_a_card_at_the_limits_passes():
    assert size_findings(_one_subtask(est_lines=MAX_LINES, files=_app_files(MAX_FILES))) == []


def test_a_card_over_300_lines_is_reported():
    assert size_findings(_one_subtask(est_lines=MAX_LINES + 1)) == [Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES)]


def test_a_card_over_ten_counted_files_is_reported():
    assert size_findings(_one_subtask(files=_app_files(MAX_FILES + 1))) == [Finding("SIZE", "cards[2].files", _TOO_MANY_FILES)]


def test_package_files_and_test_files_are_not_counted():
    packages = ("unlit/__init__.py", "unlit/modules/__init__.py", "unlit/modules/planning/__init__.py")
    tests = tuple(f"tests/test_{place}.py" for place in range(6))
    given = _one_subtask(files=packages[:1] + _app_files(MAX_FILES)[:5] + tests + _app_files(MAX_FILES)[5:] + packages[1:])

    assert size_findings(given) == []
    assert counted_files(given.cards[2]) == _app_files(MAX_FILES)


def test_a_card_over_both_limits_is_reported_twice():
    given = _one_subtask(est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1))

    assert size_findings(given) == [Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),
                                    Finding("SIZE", "cards[2].files", _TOO_MANY_FILES)]


def test_a_nested_tests_folder_is_counted():
    card = subtask("a1", "a", files=("tests/x.py", "unlit/tests/x.py", "unlit/__init__.py", "testsuite/x.py",
                                     "unlit/my__init__.py", "__init__.py", "tests/__init__.py"))

    assert counted_files(card) == ("unlit/tests/x.py", "testsuite/x.py", "unlit/my__init__.py")


def test_a_card_with_no_est_lines_is_not_reported():
    assert size_findings(_one_subtask(est_lines=None)) == []


@pytest.mark.parametrize("given", [
    pytest.param(proposal(dataclasses.replace(milestone(), est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1)),
                          story("a"), subtask("a1", "a")), id="milestone"),
    pytest.param(proposal(milestone(), dataclasses.replace(story("a"), est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1)),
                          subtask("a1", "a")), id="story"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"),
                          subtask("a2", "a1", est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1))), id="unplaced"),
    pytest.param(proposal(), id="empty"),
])
def test_only_subtasks_are_judged(given):
    assert size_findings(given) == []
