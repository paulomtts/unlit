from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.overlap_rule import overlap_findings
from unlit.modules.planning.domain.published import Finding

_ADVICE = "with no blocked_by path between them; add a blocked_by edge between the stories or merge them"


def test_stories_with_disjoint_files_pass():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a"), subtask("t2", "b"))

    assert overlap_findings(given) == []


def test_two_unrelated_stories_sharing_a_file_are_reported_once():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/y.py", "unlit/x.py")), subtask("t3", "b", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[4].files[1]", f'stories "a" and "b" both name unlit/x.py {_ADVICE}'),
    ]


def test_stories_joined_by_an_edge_may_share_a_file():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_stories_joined_through_a_third_may_share_a_file():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                     subtask("t1", "a", files=("unlit/x.py",)), subtask("t2", "b"), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_siblings_under_one_blocker_sharing_a_file_are_reported():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("a",)),
                     subtask("t1", "a"), subtask("t2", "b", files=("unlit/x.py",)), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[6].files[0]", f'stories "b" and "c" both name unlit/x.py {_ADVICE}'),
    ]


def test_a_file_shared_inside_one_story_is_not_reported():
    given = proposal(milestone(), story("a"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "a", blocked_by=("t1",), files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_the_composition_root_is_not_exempt():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a", files=("unlit/bootstrap/app.py",)),
                     subtask("t2", "b", files=("unlit/bootstrap/app.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[4].files[0]", f'stories "a" and "b" both name unlit/bootstrap/app.py {_ADVICE}'),
    ]


def test_three_unrelated_stories_sharing_a_file_give_one_finding_per_pair():
    given = proposal(milestone(), story("a"), story("b"), story("c"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/x.py",)), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[5].files[0]", f'stories "a" and "b" both name unlit/x.py {_ADVICE}'),
        Finding("OVERLAP", "cards[6].files[0]", f'stories "a" and "c" both name unlit/x.py {_ADVICE}'),
        Finding("OVERLAP", "cards[6].files[0]", f'stories "b" and "c" both name unlit/x.py {_ADVICE}'),
    ]


def test_an_earlier_story_blocked_by_a_later_one_may_share_a_file():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/x.py",)))

    assert overlap_findings(given) == []
