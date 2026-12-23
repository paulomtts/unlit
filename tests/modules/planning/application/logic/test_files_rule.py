import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.files_rule import files_findings
from unlit.modules.planning.domain.published import Finding


def _finding(path: str, message: str) -> Finding:
    return Finding("FILES", path, message)


def _one_subtask(files: tuple[str, ...]):
    return proposal(milestone(), story("a"), subtask("a1", "a", files=files))


@pytest.mark.parametrize("entry, expected", [
    pytest.param("", [_finding("cards[2].files[0]", "is empty; an entry names a file")], id="empty"),
    pytest.param("/abs/x.py", [_finding("cards[2].files[0]", '"/abs/x.py" is absolute; a path is relative to the repository')],
                 id="absolute"),
    pytest.param("../x.py", [_finding("cards[2].files[0]", '"../x.py" has a ".." segment; a path has no . or .. segment')],
                 id="dot-dot"),
    pytest.param("a/./x.py", [_finding("cards[2].files[0]", '"a/./x.py" has a "." segment; a path has no . or .. segment')],
                 id="dot"),
    pytest.param("a\\x.py", [_finding("cards[2].files[0]", '"a\\x.py" has a backslash; a path uses / as its separator')],
                 id="backslash"),
    pytest.param("a//x.py", [_finding("cards[2].files[0]", '"a//x.py" has an empty segment')], id="double-slash"),
    pytest.param("a/", [_finding("cards[2].files[0]", '"a/" has an empty segment')], id="trailing-slash"),
    pytest.param("   ", [_finding("cards[2].files[0]", '"   " has whitespace at an end; an entry names a file as written in '
                                    'the repository')], id="blank"),
    pytest.param(" unlit/a.py", [_finding("cards[2].files[0]", '" unlit/a.py" has whitespace at an end; an entry names a '
                                          'file as written in the repository')], id="leading-space"),
    pytest.param("unlit/a.py\t", [_finding("cards[2].files[0]", '"unlit/a.py\t" has whitespace at an end; an entry names '
                                            'a file as written in the repository')], id="trailing-tab"),
    pytest.param("unlit/modules/planning/domain/proposal.py", [], id="nested"),
    pytest.param("README.md", [], id="top-level"),
])
def test_each_named_path_is_repository_relative(entry, expected):
    assert files_findings(_one_subtask((entry,))) == expected


def test_a_subtask_with_no_file_is_reported():
    assert files_findings(_one_subtask(())) == [_finding("cards[2].files", "a subtask names at least one file")]


def test_a_file_named_twice_in_one_card_is_reported():
    in_two_cards = proposal(milestone(), story("a"), subtask("a1", "a", files=("unlit/a.py",)),
                            subtask("a2", "a", blocked_by=("a1",), files=("unlit/a.py",)))

    assert files_findings(_one_subtask(("unlit/a.py", "unlit/a.py"))) == [
        _finding("cards[2].files[1]", '"unlit/a.py" is already cards[2].files[0]')]
    assert files_findings(in_two_cards) == []


def test_every_later_repeat_names_the_first_entry():
    given = _one_subtask(("/a.py", "/a.py", "unlit/b.py", "unlit/b.py", "unlit/b.py"))

    assert files_findings(given) == [
        _finding("cards[2].files[0]", '"/a.py" is absolute; a path is relative to the repository'),
        _finding("cards[2].files[1]", '"/a.py" is absolute; a path is relative to the repository'),
        _finding("cards[2].files[3]", '"unlit/b.py" is already cards[2].files[2]'),
        _finding("cards[2].files[4]", '"unlit/b.py" is already cards[2].files[2]'),
    ]


@pytest.mark.parametrize("given", [
    pytest.param(proposal(milestone(), dataclasses.replace(story("a"), files=("/abs.py",)), subtask("a1", "a")), id="story"),
    pytest.param(proposal(dataclasses.replace(milestone(), files=("/abs.py",)), story("a"), subtask("a1", "a")),
                 id="milestone"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a")), id="no-files"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), subtask("a2", "a1", files=())), id="unplaced"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), subtask("z1", "zz", files=("/abs.py",))),
                 id="orphan"),
])
def test_a_story_is_not_judged(given):
    assert files_findings(given) == []


def test_findings_come_in_file_order():
    given = proposal(milestone(), story("a"), subtask("a1", "a", files=("x//y.py",)), story("b"),
                     subtask("b1", "b", files=()))

    assert files_findings(given) == [
        _finding("cards[2].files[0]", '"x//y.py" has an empty segment'),
        _finding("cards[4].files", "a subtask names at least one file"),
    ]


def test_an_empty_proposal_has_no_finding():
    assert files_findings(proposal()) == []


@pytest.mark.parametrize("entries, expected", [
    pytest.param(("/a\\x.py",), [_finding("cards[2].files[0]", '"/a\\x.py" has a backslash; a path uses / as its separator')],
                 id="backslash-before-absolute"),
    pytest.param(("/../x.py",), [_finding("cards[2].files[0]", '"/../x.py" is absolute; a path is relative to the repository')],
                 id="absolute-before-dot"),
    pytest.param(("a//../x.py",), [_finding("cards[2].files[0]", '"a//../x.py" has a ".." segment; a path has no . or .. segment')],
                 id="dot-before-empty-segment"),
    pytest.param(("a/./../x.py",), [_finding("cards[2].files[0]", '"a/./../x.py" has a "." segment; a path has no . or .. segment')],
                 id="first-dot-segment"),
    pytest.param(("a//x.py", "a//x.py"), [_finding("cards[2].files[0]", '"a//x.py" has an empty segment'),
                                          _finding("cards[2].files[1]", '"a//x.py" has an empty segment')],
                 id="shape-before-repeat"),
])
def test_the_first_matching_row_gives_the_one_finding(entries, expected):
    assert files_findings(_one_subtask(entries)) == expected
