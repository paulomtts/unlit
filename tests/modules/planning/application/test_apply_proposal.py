"""Use case: apply a proposal file to the board."""
import dataclasses
from uuid import UUID

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.fakes.fake_id_source import FakeIdSource
from tests.modules.planning.application.wired import board, controller, tree
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.plan_key import plan_key_of
from unlit.modules.planning.contract import (
    Applied,
    ApplyProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"
OUT = SANDBOX / "elsewhere"
V = ("V1",)


class _Text:
    """Equal to any non-empty `str`."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other)

    __hash__ = None

    def __repr__(self) -> str:
        return "<a non-empty text>"


def _nodes(trees, parent=None):
    return [each for node in trees for each in ((node, parent), *_nodes(node["children"], node["id"]))]


def _ids(trees) -> dict[str, str]:
    return {plan_key_of(node["description"]): node["id"] for node, _ in _nodes(trees)}


def _cards(trees):
    keys = {node["id"]: plan_key_of(node["description"]) for node, _ in _nodes(trees)}
    return tuple(sorted((keys[node["id"]], keys.get(parent), tuple(sorted(keys[by] for by in node["blocked_by"])),
                         node["description"].endswith(f"\n\nPlan-Key: {keys[node['id']]}")) for node, parent in _nodes(trees)))


def _seen(result, trees):
    keys = {node["id"]: plan_key_of(node["description"]) for node, _ in _nodes(trees)}
    match result:
        case Applied(milestone_id):
            return dataclasses.replace(result, milestone_id=keys[milestone_id]), _cards(trees)
    return result, _cards(trees)


_PLAN = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("a1", "a", spec_refs=V),
                 subtask("a2", "a", blocked_by=("a1",), spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
_SIX = ("x/m", "x/a", "x/b", "x/a1", "x/a2", "x/b1")
_TREE = (("x/a", "x/m", (), True), ("x/a1", "x/a", (), True), ("x/a2", "x/a", ("x/a1",), True),
         ("x/b", "x/m", ("x/a",), True), ("x/b1", "x/b", (), True), ("x/m", None, (), True))
_TOO_BIG = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=V, est_lines=MAX_LINES + 100), requirements=V)


@pytest.mark.parametrize("given, when, then, after", [
    pytest.param(({P: text(_PLAN)}, ()), ApplyProposal(REPO, P),
                 Applied("x/m", created=_SIX, blocked=(), kept=(), unplanned=()), _TREE, id="applied"),
    pytest.param(({P: text(_PLAN)}, (ApplyProposal(REPO, P),)), ApplyProposal(REPO, P),
                 Applied("x/m", created=(), blocked=(), kept=_SIX, unplanned=()), _TREE, id="applied-twice"),
    pytest.param(({P: text(_PLAN)}, ()), ApplyProposal(REPO / "sub", P),
                 Applied("x/m", created=_SIX, blocked=(), kept=(), unplanned=()), _TREE, id="below-the-project"),
    pytest.param(({P: text(_TOO_BIG)}, ()), ApplyProposal(REPO, P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                          PlanMetrics(critical_path=("s1",), lanes=("s",))), (),
                 id="invalid"),
    pytest.param(({P: "{,"}, ()), ApplyProposal(REPO, P), Malformed((ProposalProblem("$", _Text()),)), (), id="malformed"),
    pytest.param(({}, ()), ApplyProposal(REPO, P), Unreadable(_Text()), (), id="unreadable"),
    pytest.param(({OUT / "proposal.json": text(_PLAN)}, ()), ApplyProposal(OUT, OUT / "proposal.json"),
                 Refused(f"no registered project at or above {OUT}; run `unlit init` there", ()), (), id="no-project"),
])
def test_apply(given, when, then, after):
    files, before = given
    board()
    planning = controller(files)
    tuple(map(planning.apply, before))

    assert _seen(planning.apply(when), tree()) == (then, after)


def test_an_apply_after_a_refusal_half_way_creates_only_the_rest():
    first = proposal(milestone(), story("a"), story("b"), subtask("a1", "a", spec_refs=V), subtask("b1", "b", spec_refs=V),
                     requirements=V)
    second = proposal(milestone(), story("a"), story("c"), story("b", blocked_by=("a",)), subtask("a1", "a", spec_refs=V),
                      subtask("c1", "c", spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(first)})
    applied = planning.apply(ApplyProposal(REPO, P))
    ids = _ids(tree())
    (outside,) = board(("add", "--title", "Another project's card"), at=OUT,
                       ids=FakeIdSource(*(UUID(int=n) for n in range(100, 102))))
    board(("block", ids["x/a"], "--by", outside["id"]))
    board(("block", outside["id"], "--by", ids["x/b"]), at=OUT)
    P.write_bytes(text(second).encode("utf-8"))

    refused = planning.apply(ApplyProposal(REPO, P))
    halfway = _ids(tree())
    board(("unblock", ids["x/a"], "--by", outside["id"]))
    rest = planning.apply(ApplyProposal(REPO, P))

    assert applied == Applied(ids["x/m"], created=("x/m", "x/a", "x/b", "x/a1", "x/b1"), blocked=(), kept=(), unplanned=())
    assert refused == Refused(f"x/b blocked by x/a: {ids['x/b']} blocked by {ids['x/a']} would close a loop", ("x/c",))
    assert sorted(halfway) == ["x/a", "x/a1", "x/b", "x/b1", "x/c", "x/m"]
    assert rest == Applied(ids["x/m"], created=("x/c1",), blocked=(("x/b", "x/a"),),
                           kept=("x/m", "x/a", "x/c", "x/b", "x/a1", "x/b1"), unplanned=())
    assert _cards(tree()) == (("x/a", "x/m", (), True), ("x/a1", "x/a", (), True), ("x/b", "x/m", ("x/a",), True),
                              ("x/b1", "x/b", (), True), ("x/c", "x/m", (), True), ("x/c1", "x/c", (), True),
                              ("x/m", None, (), True))


def test_an_edge_the_file_reverses_is_refused_by_plan_key_before_any_write():
    first = proposal(milestone(), story("a"), story("b"), subtask("a1", "a", spec_refs=V), subtask("b1", "b", spec_refs=V),
                     requirements=V)
    second = proposal(milestone(), story("a"), story("c"), story("b", blocked_by=("a",)), subtask("a1", "a", spec_refs=V),
                      subtask("c1", "c", spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(first)})
    planning.apply(ApplyProposal(REPO, P))
    ids = _ids(tree())
    board(("block", ids["x/a"], "--by", ids["x/b"]))
    before = tree()
    P.write_bytes(text(second).encode("utf-8"))

    refused = planning.apply(ApplyProposal(REPO, P))

    assert refused == Refused("x/b blocked by x/a would close a loop with x/a blocked by x/b on the board, which the "
                              "file does not have; remove it with `unlit unblock` first", ())
    assert tree() == before


def test_a_kept_card_moved_to_another_story_is_refused_before_any_write():
    moved = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("a2", "a", spec_refs=V),
                     subtask("b1", "b", spec_refs=V), subtask("a1", "b", blocked_by=("b1",), spec_refs=V),
                     subtask("b2", "b", blocked_by=("a1",), spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(_PLAN)})
    planning.apply(ApplyProposal(REPO, P))
    before = tree()
    P.write_bytes(text(moved).encode("utf-8"))

    refused = planning.apply(ApplyProposal(REPO, P))

    assert refused == Refused("x/a1 moved: on the board it is not below x/b as the file says; fix it by hand", ())
    assert tree() == before


def test_a_reused_slug_does_not_adopt_the_old_milestone_s_stories():
    reused = proposal(milestone("m2"), story("a", parent="m2"), subtask("a1", "a", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(_PLAN)})
    planning.apply(ApplyProposal(REPO, P))
    before = tree()
    P.write_bytes(text(reused).encode("utf-8"))

    refused = planning.apply(ApplyProposal(REPO, P))

    assert refused == Refused("x/a moved: on the board it is not below x/m2 as the file says; fix it by hand", ())
    assert tree() == before


def test_a_card_removed_from_the_file_is_unplanned_and_stays():
    renamed = proposal(milestone(), dataclasses.replace(story("a"), title="Story a, renamed"), story("b", blocked_by=("a",)),
                       subtask("a1", "a", spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(_PLAN)})
    planning.apply(ApplyProposal(REPO, P))
    before = tree()
    P.write_bytes(text(renamed).encode("utf-8"))

    result = planning.apply(ApplyProposal(REPO, P))

    assert result == Applied(_ids(before)["x/m"], created=(), blocked=(), kept=("x/m", "x/a", "x/b", "x/a1", "x/b1"),
                             unplanned=("x/a2",))
    assert tree() == before
