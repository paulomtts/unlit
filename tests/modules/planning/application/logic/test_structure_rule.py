import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.structure_rule import structure_findings
from unlit.modules.planning.domain.published import Finding

_NO_MILESTONE = "no card has parent null; a proposal has exactly one milestone"


def _finding(path: str, message: str) -> Finding:
    return Finding("STRUCTURE", path, message)


def test_a_well_shaped_proposal_has_no_finding():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)),
                     story("b", blocked_by=("a",)), subtask("b1", "b"), subtask("b2", "b", blocked_by=("b1",)))

    assert structure_findings(given) == []


def test_a_key_used_twice_is_reported_at_the_second_card():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("b"), subtask("a1", "b"))

    assert structure_findings(given) == [_finding("cards[4].key", '"a1" is already the key of cards[2]')]


@pytest.mark.parametrize("given, expected", [
    pytest.param(proposal(story("a"), subtask("a1", "a", kind=None), story("b", parent="zz")),
                 [_finding("cards", _NO_MILESTONE)], id="none"),
    pytest.param(proposal(), [_finding("cards", _NO_MILESTONE)], id="empty"),
    pytest.param(proposal(milestone("m"), story("a"), subtask("a1", "a"), milestone("n")),
                 [_finding("cards[3].parent", 'a second milestone: "m" (cards[0]) already has parent null')], id="two"),
])
def test_a_proposal_needs_exactly_one_milestone(given, expected):
    assert structure_findings(given) == expected


def test_a_milestone_with_a_blocker_is_reported():
    given = proposal(dataclasses.replace(milestone(), blocked_by=("a",)), story("a"), subtask("a1", "a"))

    assert structure_findings(given) == [_finding("cards[0].blocked_by", "the milestone has no blocker")]


def test_a_parent_that_names_no_card_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("b", parent="zz"))

    assert structure_findings(given) == [_finding("cards[3].parent", 'names no card: "zz"')]


def test_a_card_under_a_subtask_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), subtask("deep", "a1"))

    assert structure_findings(given) == [_finding("cards[3].parent", '"a1" is a subtask; no card sits under a subtask')]


@pytest.mark.parametrize("given, expected", [
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("zz",)), subtask("a2", "a")),
                 [_finding("cards[2].blocked_by[0]", 'names no card: "zz"')], id="names-no-card"),
    pytest.param(proposal(milestone(), story("a", blocked_by=("a",)), subtask("a1", "a")),
                 [_finding("cards[1].blocked_by[0]", "a card is not blocked by itself")], id="itself"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b", blocked_by=("a", "a")), subtask("b1", "b")),
                 [_finding("cards[3].blocked_by[1]", '"a" is named twice')], id="named-twice"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b", blocked_by=("a1",)), subtask("b1", "b")),
                 [_finding("cards[3].blocked_by[0]", '"a1" is a subtask; a story is blocked only by stories')],
                 id="story-blocked-by-a-subtask"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("m",))),
                 [_finding("cards[2].blocked_by[0]", '"m" is a milestone; a subtask is blocked only by subtasks of its story')],
                 id="subtask-blocked-by-the-milestone"),
    pytest.param(proposal(milestone(), story("a", blocked_by=("b",)), subtask("a1", "a"), story("b", parent="zz")),
                 [_finding("cards[1].blocked_by[0]", '"b" is not under the milestone; a story is blocked only by stories'),
                  _finding("cards[3].parent", 'names no card: "zz"')], id="story-blocked-by-a-card-not-placed"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b"), subtask("b1", "b", blocked_by=("a1",))),
                 [_finding("cards[4].blocked_by[0]",
                           '"a1" is a subtask of "a"; a subtask is blocked only by subtasks of its story')],
                 id="subtask-blocked-by-a-subtask-of-another-story"),
])
def test_a_blocker_must_be_a_card_of_the_same_level(given, expected):
    assert structure_findings(given) == expected


def test_a_cycle_among_stories_is_reported_with_its_trail():
    given = proposal(milestone(), story("a", blocked_by=("c",)), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    assert structure_findings(given) == [_finding("cards[1].blocked_by", "cycle: a -> c -> b -> a")]


def test_a_cycle_among_a_story_s_subtasks_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("a2",)), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("a3", "a"), subtask("a4", "a"))

    assert structure_findings(given) == [_finding("cards[2].blocked_by", "cycle: a1 -> a2 -> a1")]


def test_each_sibling_group_reports_its_own_cycle():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)),
                     subtask("a1", "a", blocked_by=("a2",)), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("b1", "b", blocked_by=("b2",)), subtask("b2", "b", blocked_by=("b1",)))

    assert structure_findings(given) == [_finding("cards[1].blocked_by", "cycle: a -> b -> a"),
                                         _finding("cards[3].blocked_by", "cycle: a1 -> a2 -> a1"),
                                         _finding("cards[5].blocked_by", "cycle: b1 -> b2 -> b1")]


def test_a_story_without_subtasks_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("b"))

    assert structure_findings(given) == [_finding("cards[3]", "the story has no subtask")]


@pytest.mark.parametrize("subtasks, expected", [
    pytest.param((subtask("t1", "s"), subtask("t2", "s")),
                 [_finding("cards[3].blocked_by", '"t1" is already the subtask of "s" with no blocker; subtasks are one chain')],
                 id="two-with-no-blocker"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t1", "t2"))),
                 [_finding("cards[4].blocked_by", "blocked by 2 siblings; a subtask is blocked by exactly one")],
                 id="blocked-by-two-siblings"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t1",))),
                 [_finding("cards[4].blocked_by", '"t1" already blocks "t2"; a subtask blocks at most one sibling')],
                 id="two-blocked-by-the-same-sibling"),
    pytest.param((subtask("t1", "s"),), [], id="one"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t2",))), [],
                 id="a-path-in-file-order"),
    pytest.param((subtask("t3", "s", blocked_by=("t2",)), subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",))), [],
                 id="a-path-shuffled"),
])
def test_a_story_s_subtasks_are_one_chain(subtasks, expected):
    assert structure_findings(proposal(milestone(), story("s"), *subtasks)) == expected


def test_a_group_with_a_bad_blocker_draws_no_chain_finding():
    given = proposal(milestone(), story("s"), subtask("t1", "s"), subtask("t2", "s", blocked_by=("zz",)), subtask("t3", "s"))

    assert structure_findings(given) == [_finding("cards[3].blocked_by[0]", 'names no card: "zz"')]


def test_a_subtask_without_kind_or_est_lines_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a", kind=None, est_lines=None))

    assert structure_findings(given) == [_finding("cards[2].est_lines", "missing; a subtask has est_lines"),
                                         _finding("cards[2].kind", "missing; a subtask has a kind")]


@pytest.mark.parametrize("card, expected", [
    pytest.param(dataclasses.replace(story("a"), files=("unlit/a.py",)), _finding("cards[1].files", "a story has no files"),
                 id="story-files"),
    pytest.param(dataclasses.replace(story("a"), est_lines=10), _finding("cards[1].est_lines", "a story has no est_lines"),
                 id="story-est-lines"),
    pytest.param(dataclasses.replace(story("a"), kind="docs"), _finding("cards[1].kind", "a story has no kind"), id="story-kind"),
    pytest.param(dataclasses.replace(story("a"), spec_refs=("V3",)), _finding("cards[1].spec_refs", "a story has no spec_refs"),
                 id="story-spec-refs"),
    pytest.param(dataclasses.replace(milestone(), kind="docs"), _finding("cards[0].kind", "a milestone has no kind"),
                 id="milestone-kind"),
])
def test_a_story_or_milestone_with_a_subtask_field_is_reported(card, expected):
    cards = {"m": milestone(), "a": story("a")} | {card.key: card}

    assert structure_findings(proposal(*cards.values(), subtask("a1", "a"))) == [expected]


def test_a_loop_of_parents_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("x", parent="y"), story("y", parent="x"),
                     story("z", parent="z"))

    assert structure_findings(given) == [_finding("cards[3].parent", '"y" is not under the milestone'),
                                         _finding("cards[4].parent", '"x" is not under the milestone'),
                                         _finding("cards[5].parent", '"z" is not under the milestone')]


def test_a_blocker_with_a_duplicated_key_resolves_to_the_first_card():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("a", blocked_by=("b",)),
                     subtask("a1", "a"), subtask("b1", "b"))

    assert structure_findings(given) == [_finding("cards[3]", "the story has no subtask"),
                                         _finding("cards[3].key", '"a" is already the key of cards[1]')]


def test_a_story_with_a_duplicated_key_has_no_subtask_of_its_own():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("a"))

    assert structure_findings(given) == [_finding("cards[3]", "the story has no subtask"),
                                         _finding("cards[3].key", '"a" is already the key of cards[1]')]


def test_a_long_chain_of_subtasks_is_walked_to_its_end():
    keys = [f"t{place}" for place in range(1500)]
    chain = [subtask(keys[0], "s")] + [subtask(key, "s", blocked_by=(before,)) for before, key in zip(keys, keys[1:])]
    closed = [dataclasses.replace(chain[0], blocked_by=(keys[-1],)), *chain[1:]]

    assert structure_findings(proposal(milestone(), story("s"), *chain)) == []
    assert structure_findings(proposal(milestone(), story("s"), *closed)) == [
        _finding("cards[2].blocked_by", "cycle: " + " -> ".join([keys[0], *reversed(keys[1:]), keys[0]]))]


def test_findings_come_in_the_file_order_of_the_card_at_fault():
    given = proposal(dataclasses.replace(milestone(), kind="docs"),
                     dataclasses.replace(story("a", blocked_by=("zz",)), files=("unlit/a.py",)),
                     subtask("a1", "a", est_lines=None),
                     story("a"),
                     dataclasses.replace(story("b"), kind="docs"),
                     story("a", parent="zz"))

    assert structure_findings(given) == [
        _finding("cards[0].kind", "a milestone has no kind"),
        _finding("cards[1].blocked_by[0]", 'names no card: "zz"'),
        _finding("cards[1].files", "a story has no files"),
        _finding("cards[2].est_lines", "missing; a subtask has est_lines"),
        _finding("cards[3]", "the story has no subtask"),
        _finding("cards[3].key", '"a" is already the key of cards[1]'),
        _finding("cards[4]", "the story has no subtask"),
        _finding("cards[4].kind", "a story has no kind"),
        _finding("cards[5].key", '"a" is already the key of cards[1]'),
        _finding("cards[5].parent", 'names no card: "zz"'),
    ]
