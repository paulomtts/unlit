"""Use case: delete a card of the current project, with `cascade` its whole subtree, children before their parent."""
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.board.application.wired import ROOT, Wired, controller, wired
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    D1_ID,
    DA_ID,
    F1_ID,
    G1_ID,
    HOME,
    I1_ID,
    I2_ID,
    IA_ID,
    K1_ID,
    K2_ID,
    NOTES,
    P1_ID,
    UNKNOWN,
    a_card,
    a_doc,
    a_shown_detail,
    a_viewed_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    Abroad,
    Blocker,
    Card,
    DeleteCard,
    Deleted,
    Elsewhere,
    Filed,
    Foreign,
    ListIssues,
    Missing,
    Outside,
    Parental,
    Reference,
    ShowCard,
    Shown,
    UpdateCard,
    Viewed,
)

HERE = ROOT
C1 = a_card(id=C1_ID, title="Lone")
P1 = a_card(id=P1_ID, title="Parent")
K1 = a_card(id=K1_ID, title="Child", parent_id=P1_ID, created_at="2026-01-03T00:00:00+00:00")
C2 = a_card(id=C2_ID, title="Second child", parent_id=P1_ID, created_at="2026-01-04T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Grandchild", parent_id=K1_ID, created_at="2026-01-05T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
G1 = a_card(id=G1_ID, title="Far child", parent_id=F1_ID, created_at="2026-01-03T00:00:00+00:00")
FAMILY_ORDER = (K2_ID, K1_ID, C2_ID, P1_ID)
I1 = an_issue_value(id=I1_ID, title="Mine")
I2 = an_issue_value(id=I2_ID, title="Other")
IA = an_issue_value(id=IA_ID, title="Theirs")


def _home(*cards: Card) -> tuple[tuple[str, Card], ...]:
    return tuple((HOME.id, card) for card in cards)


FAMILY = _home(P1, K2, C2, K1)


def _backups() -> dict[str, bytes]:
    folder = DATA / "unlit" / "docs"
    if not folder.exists():
        return {}
    return {p.stem: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _files() -> tuple[tuple[Path, bytes], ...]:
    return tuple(sorted((p, p.read_bytes()) for p in REPO.rglob("*") if p.is_file()))


def _stored_rows(wiring: Wired) -> set[tuple[str, str, str]]:
    refs = wiring.app.ports.board.refs
    both = {**refs.outgoing_in(HOME.id), **refs.outgoing_in(AWAY.id)}
    return {(src, ref.id, ref.origin) for src, made in both.items() for ref in made}


def _delete(card_id: str, cascade: bool = False, cwd: Path = HERE) -> DeleteCard:
    return DeleteCard(cwd, card_id, cascade)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": _home(C1)}, _delete(C1_ID), Deleted((C1_ID,)),
                 id="a leaf card (brd test_core.py:337, test_cli.py:532)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID, True), Deleted((C1_ID,)), id="a leaf card with cascade"),
    pytest.param({"cards": FAMILY}, _delete(P1_ID, True), Deleted(FAMILY_ORDER),
                 id="a subtree, in brd's order (brd test_core.py:357, test_cli.py:564)"),
    pytest.param({"cards": FAMILY}, _delete(K1_ID, True), Deleted((K2_ID, K1_ID)), id="a child's subtree only"),
    pytest.param({"cards": FAMILY}, _delete(P1_ID, cwd=Path("/elsewhere")), Outside("/elsewhere"),
                 id="outside every project, before any other check"),
    pytest.param({}, _delete(UNKNOWN), Missing(UNKNOWN),
                 id="an unknown card (brd test_core.py:344, test_cli.py:545, test_cli_social.py:68)"),
    pytest.param({"cards": _home(C1)}, _delete(C1_ID[:8]), Missing(C1_ID[:8]), id="an id is matched exactly, no prefix"),
    pytest.param({"cards": _home(C1)}, _delete(""), Missing(""), id="an empty id is unknown"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a card of another project (brd test_cli.py:950, test_project_scope.py:238)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, _delete(F1_ID, True), Foreign(F1_ID, AWAY),
                 id="a foreign card with cascade (brd test_cli.py:952, test_project_scope.py:240)"),
    pytest.param({"cards": ((AWAY.id, F1), (AWAY.id, G1))}, _delete(F1_ID), Foreign(F1_ID, AWAY),
                 id="a foreign card with children is refused as foreign"),
    pytest.param({"issues": ((HOME.id, I1),)}, _delete(I1_ID), Deleted((I1_ID,)), id="an issue (brd test_cli_issues.py:55)"),
    pytest.param({"issues": ((HOME.id, I1),)}, _delete(I1_ID, True), Deleted((I1_ID,)), id="an issue, cascade ignored"),
    pytest.param({"issues": ((AWAY.id, IA),)}, _delete(IA_ID), Elsewhere(IA_ID, AWAY),
                 id="another project's issue (brd test_project_scope.py:560)"),
    pytest.param({"issues": ((AWAY.id, IA),)}, _delete(IA_ID, True), Elsewhere(IA_ID, AWAY), id="another project's issue with cascade"),
    pytest.param({"documents": ((HOME.id, a_doc()),)}, _delete(D1_ID), Deleted((D1_ID,)),
                 id="a document of this project (brd test_documents.py:226)"),
    pytest.param({"documents": ((HOME.id, a_doc()),)}, _delete(D1_ID, True), Deleted((D1_ID,)), id="a document, cascade ignored"),
    pytest.param({"documents": ((HOME.id, a_doc(source_path="../outside.md")),)}, _delete(D1_ID), Deleted((D1_ID,)),
                 id="delete does not sync: an escaping document is deleted"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, _delete(DA_ID), Abroad(DA_ID, AWAY),
                 id="another project's document (brd test_project_scope.py:684)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, _delete(DA_ID, True), Abroad(DA_ID, AWAY),
                 id="another project's document with cascade"),
    pytest.param({"cards": _home(P1, K1)}, _delete(P1_ID), Parental(P1_ID),
                 id="a card with children, no cascade (brd test_core.py:349, test_cli.py:553)"),
])
def test_delete_card(given, when, then):
    assert controller(**given).delete(when) == then


@pytest.mark.parametrize("cards, when", [
    pytest.param(_home(C1), _delete(UNKNOWN), id="an unknown card"),
    pytest.param(_home(C1), _delete(C1_ID[:8]), id="a prefix of an id"),
    pytest.param(_home(C1), _delete(""), id="an empty id"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID), id="a foreign card"),
    pytest.param((*_home(C1), (AWAY.id, F1)), _delete(F1_ID, True), id="a foreign leaf card with cascade"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID), id="a foreign card with children"),
    pytest.param((*_home(C1), (AWAY.id, F1), (AWAY.id, G1)), _delete(F1_ID, True), id="a foreign card with children and cascade"),
    pytest.param(FAMILY, _delete(P1_ID), id="a card with children, no cascade (brd test_core.py:354)"),
])
def test_a_refused_delete_deletes_nothing(cards, when):
    board = controller(cards=cards)
    before = [board.show(ShowCard(HERE, card.id)) for _, card in cards]
    board.delete(when)
    assert [board.show(ShowCard(HERE, card.id)) for _, card in cards] == before


def test_deleted_cards_are_gone_and_the_others_are_kept():
    board = controller(cards=(*FAMILY, *_home(C1)))
    assert board.delete(_delete(P1_ID, True)) == Deleted(FAMILY_ORDER)
    gone = [board.show(ShowCard(HERE, card_id)) for card_id in FAMILY_ORDER]
    assert (gone, board.show(ShowCard(HERE, C1_ID))) == ([Missing(card_id) for card_id in FAMILY_ORDER],
                                                         Shown(a_shown_detail(C1)))


def test_deleting_a_blocker_frees_the_card_it_blocked():
    board = controller(cards=_home(C1, P1, C2), edges=((C1_ID, C2_ID),))
    board.delete(_delete(C2_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_shown_detail(C1))


def test_a_deleted_issue_frees_the_card_it_blocked_and_is_listed_no_more():
    board = controller(cards=_home(C1), issues=((HOME.id, I1),), edges=((C1_ID, I1_ID),))
    board.delete(_delete(I1_ID))
    assert (board.show(ShowCard(HERE, C1_ID)), board.list_issues(ListIssues(HERE, None)), board.show(ShowCard(HERE, I1_ID))) == (
        Shown(a_shown_detail(C1)), Filed(()), Missing(I1_ID))


def test_a_card_held_by_two_issues_stays_held_by_the_one_left():
    board = controller(cards=_home(C1), issues=((HOME.id, I1), (HOME.id, I2)), edges=((C1_ID, I1_ID), (C1_ID, I2_ID)))
    board.delete(_delete(I1_ID))
    held = Shown(a_shown_detail(C1, status="blocked", blockers=(Blocker(I2_ID, "issue", HOME, "Other", "open", False),)))
    assert board.show(ShowCard(HERE, C1_ID)) == held


def test_a_refused_delete_of_another_projects_issue_deletes_nothing():
    board = controller(issues=((AWAY.id, IA),))
    board.delete(_delete(IA_ID, True))
    assert board.show(ShowCard(HERE, IA_ID)) == Viewed(a_viewed_detail(IA, AWAY))


def test_a_deleted_document_loses_its_row_and_its_backup_and_keeps_its_source():
    source = ROOT / "docs" / "notes.md"
    wiring = wired(documents=((HOME.id, a_doc()),), sources={source: NOTES}, backups={D1_ID: NOTES, DA_ID: NOTES})
    wiring.board.delete(_delete(D1_ID))
    assert (wiring.board.show(ShowCard(HERE, D1_ID)), _backups(), _files()) == (Missing(D1_ID), {DA_ID: NOTES}, ((source, NOTES),))


def test_a_refused_delete_of_another_projects_document_removes_nothing():
    wiring = wired(documents=((AWAY.id, a_doc(DA_ID)),), backups={DA_ID: NOTES})
    wiring.board.delete(_delete(DA_ID, True))
    assert (wiring.app.ports.board.documents.in_project(AWAY.id), _backups()) == ((a_doc(DA_ID),), {DA_ID: NOTES})


def test_a_deleted_document_no_longer_shows_among_a_cards_blockers():
    board = controller(cards=_home(C1), documents=((HOME.id, a_doc()),), edges=((C1_ID, D1_ID),))
    board.delete(_delete(D1_ID))
    assert board.show(ShowCard(HERE, C1_ID)) == Shown(a_shown_detail(C1))


TWO_WAYS = ((C1_ID, P1_ID, "explicit"), (P1_ID, C1_ID, "link"))


def test_a_deleted_card_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1, P1), refs=TWO_WAYS)
    wiring.board.delete(_delete(P1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), _stored_rows(wiring)) == (Shown(a_shown_detail(C1)), set())


def test_a_deleted_issue_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1), issues=((HOME.id, I1),), refs=((C1_ID, I1_ID, "explicit"), (I1_ID, C1_ID, "explicit")))
    wiring.board.delete(_delete(I1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), _stored_rows(wiring)) == (Shown(a_shown_detail(C1)), set())


def test_a_deleted_document_leaves_no_reference_to_it_and_none_of_its_own():
    wiring = wired(cards=_home(C1), documents=((HOME.id, a_doc()),), refs=((C1_ID, D1_ID, "explicit"), (D1_ID, C1_ID, "link")))
    wiring.board.delete(_delete(D1_ID))
    assert (wiring.board.show(ShowCard(HERE, C1_ID)), _stored_rows(wiring)) == (Shown(a_shown_detail(C1)), set())


def test_a_deleted_target_vanishes_from_a_refs_list_while_another_is_kept():
    wiring = wired(cards=_home(C1, P1, F1), refs=((C1_ID, P1_ID, "explicit"), (C1_ID, F1_ID, "explicit")))
    wiring.board.delete(_delete(P1_ID))
    assert wiring.board.show(ShowCard(HERE, C1_ID)) == Shown(a_shown_detail(C1, refs=(Reference(F1_ID, "card", "Far", "explicit"),)))


def test_a_deleted_card_leaves_no_link_to_it_brd_test_refs_py_95():
    board = controller(cards=((HOME.id, C1), (HOME.id, P1)))
    board.update(UpdateCard(HERE, C1_ID, None, f"see [[{P1_ID}]]", None, None, False))
    board.delete(DeleteCard(HERE, P1_ID, False))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == ()


def test_a_deleted_document_leaves_no_link_from_a_card_naming_its_stem_brd_test_documents_py_250():
    board = controller(cards=((HOME.id, C1),), documents=((HOME.id, a_doc()),))
    board.update(UpdateCard(HERE, C1_ID, None, "see [[notes]]", None, None, False))
    board.delete(DeleteCard(HERE, D1_ID, False))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == ()
