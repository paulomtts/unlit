"""Integration: whole runs with random board edits between and during them, judged by the model of `build_sequences`."""

import pytest

from tests.modules.runs.application.services.build_sequences import Sequence_, Step, drawn, failures

FOUND = [
    pytest.param(Sequence_((1, 1, 1, 2), ((), (0,), (0,), (1,)), (
        Step((), (), red=False, resumes=True, follows=True),
        Step((('again', 389853),), (), red=True, resumes=True, follows=True),
        Step((('tell', 798936),), (), red=True, resumes=False, follows=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a first build under another story, its branch grown and cut again"),
    pytest.param(Sequence_((1, 3, 1), ((), (), (0,)), (
        Step((), (), red=False, resumes=False, follows=False),
        Step((('again', 808224),), (), red=False, resumes=False, follows=True),
        Step((('delete', 223137),), (), red=True, resumes=True, follows=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a deleted card built twice, the first under another story"),
    pytest.param(Sequence_((2, 2), ((), ()), (
        Step((), ((4, 'tell', 585680),), red=False, resumes=False, follows=False),
    )), id="the last card of a story set back while its run goes on"),
    pytest.param(Sequence_((2, 1, 3, 3), ((), (), (), (2,)), (
        Step((), (), red=False, resumes=False, follows=True),
        Step((('again', 772390), ('cancel', 271939)), (), red=False, resumes=False, follows=True),
        Step((('add', 114122), ('tell', 722756)), (), red=False, resumes=False, follows=True),
    )), id="two builds on one branch before a third on a new one"),
    pytest.param(Sequence_((3, 2, 3, 1), ((), (0,), (1,), (1,)), (
        Step((), (), red=False, resumes=False, follows=True),
        Step((('again', 1418),), (), red=True, resumes=False, follows=True),
        Step((('rename', 604989),), (), red=True, resumes=True, follows=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a card built again under a finished one and then renamed"),
    pytest.param(Sequence_((2, 2), ((), ()), (
        Step((), (), red=True, resumes=True, follows=True),
        Step((('again', 238541),), (), red=True, resumes=True, follows=False),
        Step((('cancel_story', 448822),), (), red=True, resumes=False, follows=True),
        Step((('rename', 191113),), (), red=True, resumes=True, follows=False),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="the same after its story was joined afresh"),
    pytest.param(Sequence_((2, 2), ((), ()), (
        Step((), (), red=False, resumes=True, follows=False),
        Step((('again', 119554), ('move', 481793)), (), red=True, resumes=True, follows=True),
        Step((('rename', 695121),), (), red=True, resumes=False, follows=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="the same with a card moved behind it"),
    pytest.param(Sequence_((2, 3), ((), ()), (
        Step((), ((4, 'by_hand', 278440),), red=True, resumes=True, follows=True),
        Step((), (), red=True, resumes=False, follows=True),
        Step((('move_out', 69612),), (), red=False, resumes=False, follows=False),
    )), id="a card built by hand on the plan alone of the one before it, both moved away"),
    pytest.param(Sequence_((1, 2, 3), ((), (0,), ()), (
        Step((), (), red=True, resumes=False, follows=True),
        Step((('tell', 974880), ('by_hand', 571436)), (), red=False, resumes=False, follows=True),
        Step((('again', 389166),), (), red=True, resumes=True, follows=False),
    )), id="a joined card built by hand, then built again on top by a run that stamps the commits of the hand"),
    pytest.param(Sequence_((3, 3, 3), ((), (), ()), (
        Step((), (), red=True, resumes=True, follows=True),
        Step((('add_story', 527525), ('by_hand', 421742), ('add', 682760)), (), red=True, resumes=False, follows=False),
        Step((('cancel', 326060),), (), red=False, resumes=True, follows=False),
        Step((('again', 299231),), (), red=False, resumes=False, follows=True),
    )), id="the same with the card of a new story"),
    pytest.param(Sequence_((2, 3, 2, 2), ((), (), (0, 1), (0,)), (
        Step((), (), red=False, resumes=True, follows=False, red_base=True),
        Step((('insert', 171787),), ((3, 'move', 985207),), red=True, resumes=False, follows=True),
        Step((('tell', 403723),), (), red=False, resumes=True, follows=True, red_base=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a merged base that holds finished cards no tip holds any more"),
    pytest.param(Sequence_((2, 3, 2), ((), (0,), ()), (
        Step((), ((3, 'move_out', 962838),), red=False, resumes=True, follows=False, red_base=True),
        Step((('cancel_story', 103560),), (), red=False, resumes=False, follows=True),
        Step((('rename', 844132),), (), red=True, resumes=False, follows=True),
        Step((('again', 200348),), (), red=False, resumes=True, follows=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a card set back whose base was renamed"),
    pytest.param(Sequence_((3, 2), ((), (0,)), (
        Step((('add', 845066),), (), red=True, resumes=True, follows=False),
        Step((('again', 98169), ('rename', 514770), ('move', 296418)), (), red=True, resumes=True, follows=False, red_base=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="the same with a card moved"),
    pytest.param(Sequence_((1, 1, 1), ((), (), (0, 1)), (
        Step((), (), red=False, resumes=False, follows=True, red_base=True),
        Step((('tell_last', 9556),), (), red=False, resumes=True, follows=True),
    )), id="a merged base whose resolver is to go on over a blocker told otherwise"),
    pytest.param(Sequence_((2, 1, 2, 3), ((), (0,), (), (0, 1)), (
        Step((), (), red=False, resumes=False, follows=False, red_base=True),
        Step((('add', 820924),), (), red=True, resumes=True, follows=True),
        Step((('tell', 171444),), (), red=True, resumes=True, follows=True),
    )), id="a merged base whose first blocker gained a card"),
    pytest.param(Sequence_((3, 3, 3), ((), (), (0, 1)), (
        Step((), (), red=False, resumes=False, follows=True, red_base=True),
        Step((('move', 71972),), (), red=False, resumes=True, follows=False, red_base=True),
        Step((), (), red=False, resumes=False, follows=True),
    )), id="a card of a merged base moved into the story that stands on it"),
    pytest.param(Sequence_((2, 3, 1), ((), (), (0, 1)), (
        Step((), (), red=True, resumes=True, follows=True),
        Step((('add', 102342),), ((1, 'move_out', 203348),), red=False, resumes=False, follows=True),
    )), id="a card after one that stands on a merged base whose blocker is moved out"),
    pytest.param(Sequence_((1, 3, 1), ((), (0,), ()), (
        Step((), ((2, 'move_out', 910379),), red=True, resumes=False, follows=False),
        Step((('move', 909270),), (), red=False, resumes=False, follows=False),
    )), id="an open card moved under a finished story another one waits for"),
]
"""The shortest form of each sequence the random test found a fault with."""


@pytest.mark.parametrize("sequence", FOUND)
def test_a_sequence_that_once_found_a_fault_finds_none(sequence):
    assert failures(sequence) == []


@pytest.mark.parametrize("seed", [2, 11, 23])
def test_a_random_sequence_ends_as_its_model_says(seed):
    assert failures(drawn(seed)) == []
