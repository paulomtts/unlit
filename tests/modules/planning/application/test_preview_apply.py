"""Use case: preview the apply of a proposal file to the board."""
from functools import partial

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.planning.application.wired import board, controller, planted, tree
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.contract import (
    ApplyPlan,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    PreviewApply,
    Previewed,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"
OUT = SANDBOX / "elsewhere"


class _Text:
    """Equal to any non-empty `str`."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other)

    __hash__ = None

    def __repr__(self) -> str:
        return "<a non-empty text>"


def _added(plan):
    return tuple(("add", "--title", card.title, "--description", card_text(plan, card)) for card in plan.cards)


_CHAINED = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)),
                    subtask("s2", "s", blocked_by=("s1",), spec_refs=("V1",)), requirements=("V1",))
_ONE = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)), requirements=("V1",))
_TOO_BIG = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",), est_lines=MAX_LINES + 100),
                    requirements=("V1",))
_ADDED = _added(_ONE)
_M, _S, _S1, _S2 = _CHAINED.cards
_ONE_STEPS = (PlannedCard("m", "Milestone m", card_text(_ONE, _ONE.cards[0]), None, ()),
              PlannedCard("s", "Story s", card_text(_ONE, _ONE.cards[1]), "m", ()),
              PlannedCard("s1", "Subtask s1", card_text(_ONE, _ONE.cards[2]), "s", ()))
_KEPT = ("x/m", "x/s", "x/s1")
_MOVED = proposal(milestone(), story("s"), story("t"), subtask("s1", "s", spec_refs=("V1",)),
                  subtask("s2", "t", spec_refs=("V1",)), requirements=("V1",))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(({P: text(_CHAINED)}, partial(board)), PreviewApply(REPO, P),
                 Previewed(ApplyPlan(steps=(PlannedCard("m", "Milestone m", card_text(_CHAINED, _M), None, ()),
                                            PlannedCard("s", "Story s", card_text(_CHAINED, _S), "m", ()),
                                            PlannedCard("s1", "Subtask s1", card_text(_CHAINED, _S1), "s", ()),
                                            PlannedCard("s2", "Subtask s2", card_text(_CHAINED, _S2), "s", ("s1",))),
                                     kept=(), unplanned=())),
                 id="empty-board"),
    pytest.param(({P: text(_ONE)}, partial(planted, _ONE)), PreviewApply(REPO, P), Previewed(ApplyPlan((), _KEPT, ())),
                 id="all-applied"),
    pytest.param(({P: text(_ONE)}, partial(planted, _ONE)), PreviewApply(REPO / "sub", P),
                 Previewed(ApplyPlan((), _KEPT, ())),
                 id="below-the-project"),
    pytest.param(({P: text(_ONE)}, partial(board, ("add", "--title", "by hand"))), PreviewApply(REPO, P),
                 Previewed(ApplyPlan(_ONE_STEPS, (), ())), id="hand-made-card"),
    pytest.param(({P: text(_CHAINED)}, partial(planted, _CHAINED)), PreviewApply(REPO, P),
                 Previewed(ApplyPlan((PlannedEdge("s2", "s1"),), (*_KEPT, "x/s2"), ())), id="edge-missing"),
    pytest.param(({P: text(_ONE)}, partial(planted, _CHAINED)), PreviewApply(REPO, P),
                 Previewed(ApplyPlan((), _KEPT, ("x/s2",))),
                 id="unplanned"),
    pytest.param(({P: text(_MOVED)}, partial(planted, _CHAINED)), PreviewApply(REPO, P),
                 Refused("x/s2 moved: on the board it is not below x/t as the file says; fix it by hand"),
                 id="moved-card"),
    pytest.param(({P: text(_TOO_BIG)}, partial(board)), PreviewApply(REPO, P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                         PlanMetrics(critical_path=("s1",), lanes=("s",))),
                 id="invalid"),
    pytest.param(({P: "{,"}, partial(board)), PreviewApply(REPO, P), Malformed((ProposalProblem("$", _Text()),)), id="malformed"),
    pytest.param(({}, partial(board)), PreviewApply(REPO, P), Unreadable(_Text()), id="unreadable"),
    pytest.param(({OUT / "proposal.json": text(_ONE)}, partial(board)), PreviewApply(OUT, OUT / "proposal.json"),
                 Refused(f"no registered project at or above {OUT}; run `unlit init` there"), id="no-project"),
    pytest.param(({OUT / "proposal.json": "{,"}, partial(board)), PreviewApply(OUT, OUT / "proposal.json"),
                 Malformed((ProposalProblem("$", _Text()),)), id="not-accepted-outside-every-project"),
])
def test_preview(given, when, then):
    files, arranged = given
    arranged()

    assert controller(files).preview(when) == then


def test_a_preview_leaves_the_board_as_it_was():
    board(*_ADDED[:1])
    before = tree()

    result = controller({P: text(_ONE)}).preview(PreviewApply(REPO, P))

    assert tree() == before
    assert result == Previewed(ApplyPlan(steps=_ONE_STEPS[1:], kept=("x/m",), unplanned=()))
