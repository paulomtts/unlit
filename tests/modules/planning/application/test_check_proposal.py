"""Use case: check a proposal file."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.planning.application.wired import controller
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"


class _Text:
    """Equal to any non-empty `str` that starts with `start`."""

    def __init__(self, start: str = "") -> None:
        self._start = start

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other) and other.startswith(self._start)

    __hash__ = None

    def __repr__(self) -> str:
        return f"<a non-empty text starting {self._start!r}>"


def _shaped(*subtasks):
    return proposal(milestone(), story("s"), *subtasks, requirements=("V1",))


_CLEAN = _shaped(subtask("s1", "s", spec_refs=("V1",)))
_TOO_BIG = _shaped(subtask("s1", "s", spec_refs=("V1",), est_lines=MAX_LINES + 100))
_UNCHAINED = _shaped(subtask("s1", "s", spec_refs=("V1",)), subtask("s2", "s", spec_refs=("V1",)))
_METRICS = PlanMetrics(critical_path=("s1",), lanes=("s",))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({P: text(_CLEAN)}, CheckProposal(P), Checked(_METRICS), id="checked"),
    pytest.param({P: text(_TOO_BIG)}, CheckProposal(P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                         _METRICS),
                 id="invalid"),
    pytest.param({P: text(_UNCHAINED)}, CheckProposal(P),
                 Invalid((Finding("STRUCTURE", "cards[3].blocked_by",
                                  '"s1" is already the subtask of "s" with no blocker; subtasks are one chain'),), None),
                 id="invalid-structure"),
    pytest.param({P: "{,"}, CheckProposal(P), Malformed((ProposalProblem("$", _Text()),)), id="malformed"),
    pytest.param({}, CheckProposal(P), Unreadable(_Text()), id="unreadable"),
])
def test_check(given, when, then):
    assert controller(given).check(when) == then


def test_text_that_is_not_json_is_malformed_at_the_root():
    result = controller({P: "{,"}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_an_empty_file_is_malformed_at_the_root():
    result = controller({P: ""}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_a_file_with_a_byte_order_mark_is_malformed_not_a_crash():
    result = controller({P: "\ufeff" + text(_CLEAN)}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_every_problem_of_a_malformed_file_is_reported_in_order():
    result = controller({P: '{"slug": 1, "colour": "red"}'}).check(CheckProposal(P))

    assert result == Malformed((
        ProposalProblem("colour", "unknown key"),
        ProposalProblem("spec", "missing"),
        ProposalProblem("requirements", "missing"),
        ProposalProblem("cards", "missing"),
        ProposalProblem("slug", "must be a string"),
    ))


def test_checking_twice_gives_equal_results():
    checker = controller({P: text(_TOO_BIG)})

    assert checker.check(CheckProposal(P)) == checker.check(CheckProposal(P))


def test_the_check_writes_no_file():
    checker = controller({P: text(_CLEAN)})
    before = sorted((path, path.stat().st_mtime_ns) for path in SANDBOX.rglob("*"))

    checker.check(CheckProposal(P))

    assert sorted((path, path.stat().st_mtime_ns) for path in SANDBOX.rglob("*")) == before
