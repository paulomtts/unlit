"""Use case: show a card, whichever project owns it."""
import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.board.application.helpers import controller, wired
from tests.modules.board.builders import (
    AWAY,
    AWAY_ROOT,
    C1_ID,
    C2_ID,
    D1_ID,
    D2_ID,
    DA_ID,
    F1_ID,
    GHOST,
    GONE,
    HOME,
    I1_ID,
    I2_ID,
    IA_ID,
    K1_ID,
    K2_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    NOTES,
    NOW,
    ROOT,
    a_card,
    a_comment,
    a_detail,
    a_displayed_detail,
    a_doc,
    a_doc_detail,
    a_shown_detail,
    a_viewed_detail,
    an_issue_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    BlockedCard,
    Blocker,
    Displayed,
    Escaped,
    Missing,
    Outside,
    Reference,
    Rendered,
    ShowCard,
    Shown,
    Viewed,
)

HERE = Path("/r/home")
C1 = a_card(id=C1_ID, title="Card")
K1 = a_card(id=K1_ID, title="Older child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")
K2 = a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-03-01T00:00:00+00:00")
F1 = a_card(id=F1_ID, title="Far")
C2 = a_card(id=C2_ID, title="Second")
BY_C1 = Reference(C1_ID, "card", "Card", "explicit")
TRIPLE = ((C1_ID, C2_ID, "explicit"), (C1_ID, GHOST, "explicit"), (C1_ID, GHOST, "link"))
FAMILY = ((HOME.id, C1), (HOME.id, K2), (HOME.id, K1))
TIED = ((HOME.id, C1), (HOME.id, a_card(id=K2_ID, title="Newer child", parent_id=C1_ID, created_at="2026-02-01T00:00:00+00:00")),
        (HOME.id, K1))
ISSUES = ((AWAY.id, I1_ID, "issue", "Open one", "open"), (HOME.id, I2_ID, "issue", "Closed one", "closed"))
I1_HOME = an_issue_value(id=I1_ID, title="Mine", body="b")
IA = an_issue_value(id=IA_ID, title="Theirs")
EARLY = a_comment(id=M1_ID, body="early")
LATE = a_comment(id=M2_ID, body="late", created_at=LATER)
ON_F1 = a_comment(id=MA_ID, entity_id=F1_ID, body="there")
ON_I1 = a_comment(id=M1_ID, entity_id=I1_ID, body="q")
ON_IA = a_comment(id=MA_ID, entity_id=IA_ID, body="far q")
STAMP = NOW.isoformat()
CHANGED = b"# New\n"
CHANGED_HASH = hashlib.sha256(CHANGED).hexdigest()
NOTES_PATH = ROOT / "docs" / "notes.md"
D1_HOME = ((HOME.id, a_doc()),)
ESCAPING = ((HOME.id, a_doc(source_path="../outside.md")),)
REVISED = a_doc(content_hash=CHANGED_HASH, updated_at=STAMP)
TOKENIZER = a_card(id=C2_ID, title="Tokenizer spike")
PARSER = a_card(id=C1_ID, title="Parser", description=f"after [[{C2_ID}]] and [[ghost]]")
THE_SPIKE = a_comment(id=M1_ID, body=f"see [[{C2_ID}|the spike]]")
LINKING = f"# Notes\nsee [[{C1_ID}]]\n".encode()
LINKING_DOC = a_doc(content_hash=hashlib.sha256(LINKING).hexdigest())
TWO_NOTES = ((HOME.id, a_doc(D1_ID, title="Home notes")), (AWAY.id, a_doc(DA_ID, title="Away notes")))
READING = an_issue_value(id=I1_ID, title="Q", body="read [[notes]]")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID), Shown(a_shown_detail(C1, (), HOME)),
                 id="a card of this project is shown with its owner (brd test_cli.py:416)"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, C1_ID), Shown(a_shown_detail(C1, (K1_ID, K2_ID), HOME)),
                 id="its children are listed oldest first (brd test_cli.py:430)"),
    pytest.param({"cards": TIED}, ShowCard(HERE, C1_ID), Shown(a_shown_detail(C1, (K1_ID, K2_ID), HOME)),
                 id="children sharing a created_at are listed by id"),
    pytest.param({"cards": FAMILY}, ShowCard(HERE, K1_ID), Shown(a_shown_detail(K1, (), HOME)),
                 id="a child names its parent and has no children"),
    pytest.param({"cards": ((AWAY.id, F1),)}, ShowCard(HERE, F1_ID), Shown(a_shown_detail(F1, (), AWAY)),
                 id="a card of another project is shown with that owner (brd test_cli.py:1198)"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="in_progress")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(replace(C1, status="in_progress"), (), HOME)), id="a stored status is shown as it is"),
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(C1, status="blocked", blockers=(GONE,))),
                 id="a blocker that is not found blocks (brd test_cli.py:1128)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "edges": ((F1_ID, C1_ID),)}, ShowCard(HERE, F1_ID),
                 Shown(a_shown_detail(F1, (), AWAY, "blocked", (Blocker(C1_ID, "card", HOME, "Card", "todo", False),))),
                 id="a card of another project shows its own blockers (brd test_cli.py:963)"),
    pytest.param({"cards": FAMILY, "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, K1_ID), Shown(a_shown_detail(K1, status="blocked")),
                 id="a child of a blocked parent reads blocked"),
    pytest.param({"cards": ((HOME.id, C1),), "edges": ((C1_ID, I2_ID), (C1_ID, I1_ID)), "others": ISSUES}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(C1, status="blocked", blockers=(Blocker(I1_ID, "issue", AWAY, "Open one", "open", False),
                                                                 Blocker(I2_ID, "issue", HOME, "Closed one", "closed", True)))),
                 id="an open and a closed issue, ascending by id"),
    pytest.param({"cards": ((HOME.id, replace(C1, status="done")),), "edges": ((C1_ID, GHOST),)}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(replace(C1, status="done"), blockers=(GONE,))), id="a done card reads done whatever blocks it"),
    pytest.param({"issues": ((HOME.id, I1_HOME),)}, ShowCard(HERE, I1_ID), Viewed(a_viewed_detail(I1_HOME)),
                 id="an issue of this project is viewed with its owner"),
    pytest.param({"issues": ((AWAY.id, IA),)}, ShowCard(HERE, IA_ID), Viewed(a_viewed_detail(IA, AWAY)),
                 id="another project's issue, show is global (brd test_project_scope.py:572)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "issues": ((HOME.id, I1_HOME),), "edges": ((F1_ID, I1_ID), (C1_ID, I1_ID))},
                 ShowCard(HERE, I1_ID), Viewed(a_viewed_detail(I1_HOME, blocks=(BlockedCard(C1_ID, "Card"), BlockedCard(F1_ID, "Far")))),
                 id="an issue with the cards it blocks, ascending by id"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}}, ShowCard(HERE, D1_ID),
                 Displayed(a_displayed_detail(a_doc())), id="a document of this project, synced (brd test_cli.py:1224)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES}, "backups": {DA_ID: NOTES}},
                 ShowCard(HERE, DA_ID), Displayed(a_displayed_detail(a_doc(DA_ID), owner=AWAY)),
                 id="another project's document, synced against its own root (brd test_project_scope.py:699)"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: CHANGED}, "backups": {D1_ID: NOTES}}, ShowCard(HERE, D1_ID),
                 Displayed(a_displayed_detail(REVISED, "updated", "# New\n")), id="a changed source shows updated, its new hash and time"),
    pytest.param({"documents": D1_HOME}, ShowCard(HERE, D1_ID), Displayed(a_displayed_detail(a_doc(), "lost", None)),
                 id="a lost document has no content"),
    pytest.param({"documents": ESCAPING}, ShowCard(HERE, D1_ID), Escaped("../outside.md", "/r/home"),
                 id="a document whose stored path escapes the root"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ESCAPING}, ShowCard(HERE, C1_ID), Escaped("../outside.md", "/r/home"),
                 id="a card whose project holds an escaping document (brd views.py:86)"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "documents": ESCAPING}, ShowCard(HERE, I1_ID), Escaped("../outside.md", "/r/home"),
                 id="an issue whose project holds an escaping document"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((AWAY.id, a_doc(DA_ID, "../outside.md")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(C1)), id="another project's escaping document does not stop this project's card"),
    pytest.param({"cards": ((AWAY.id, F1),), "documents": ESCAPING}, ShowCard(HERE, F1_ID), Shown(a_shown_detail(F1, (), AWAY)),
                 id="a card of another project syncs its owner, not the current project"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "current": None}, ShowCard(Path("/elsewhere"), I1_ID), Outside("/elsewhere"),
                 id="outside every project even a known issue is refused"),
    pytest.param({}, ShowCard(HERE, "nope"), Missing("nope"), id="an unknown id is missing (brd test_cli.py:452)"),
    pytest.param({"cards": ((HOME.id, C1),)}, ShowCard(HERE, C1_ID[:8]), Missing(C1_ID[:8]),
                 id="an id is matched exactly, never by prefix"),
    pytest.param({"cards": ((HOME.id, C1),), "current": None}, ShowCard(Path("/elsewhere"), C1_ID), Outside("/elsewhere"),
                 id="outside every project even a known card is refused (brd test_cli.py:395)"),
    pytest.param({"cards": ((HOME.id, C1),), "comments": (LATE, EARLY)}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(C1, comments=(EARLY, LATE))), id="a card's comments, oldest first"),
    pytest.param({"cards": ((AWAY.id, F1),), "comments": (ON_F1,)}, ShowCard(HERE, F1_ID),
                 Shown(a_shown_detail(F1, (), AWAY, comments=(ON_F1,))),
                 id="another project's card shows its comments (brd test_project_scope.py:937)"),
    pytest.param({"issues": ((HOME.id, I1_HOME),), "comments": (ON_I1,)}, ShowCard(HERE, I1_ID),
                 Viewed(a_viewed_detail(I1_HOME, comments=(ON_I1,))), id="an issue's comments"),
    pytest.param({"issues": ((AWAY.id, IA),), "comments": (ON_IA,)}, ShowCard(HERE, IA_ID),
                 Viewed(a_viewed_detail(IA, AWAY, comments=(ON_IA,))), id="another project's issue shows its comments"),
    pytest.param({"documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES}, "tags": ((D1_ID, "x"),)},
                 ShowCard(HERE, D1_ID), Displayed(a_displayed_detail(a_doc(), tags=("x",))), id="a document with its tags"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES}, "backups": {DA_ID: NOTES},
                  "tags": ((DA_ID, "t"),)}, ShowCard(HERE, DA_ID), Displayed(a_displayed_detail(a_doc(DA_ID), owner=AWAY, tags=("t",))),
                 id="another project's document shows its tags, show is global (brd test_project_scope.py:916)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": TRIPLE}, ShowCard(HERE, C1_ID),
                 Shown(a_shown_detail(C1, refs=(Reference(GHOST, None, None, "explicit"), Reference(C2_ID, "card", "Second", "explicit"),
                                          Reference(GHOST, None, None, "link")))),
                 id="a card's refs, explicit before link, then by id, an id held twice listed twice (brd test_refs.py:148)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": TRIPLE}, ShowCard(HERE, C2_ID),
                 Shown(a_shown_detail(C2, referenced_by=(BY_C1,))),
                 id="a card's referenced_by (brd test_cli_social.py:55)"),
    pytest.param({"cards": ((HOME.id, C1),), "issues": ((HOME.id, I1_HOME),), "refs": ((I1_ID, C1_ID, "explicit"), (C1_ID, I1_ID, "link"))},
                 ShowCard(HERE, I1_ID),
                 Viewed(a_viewed_detail(I1_HOME, refs=(BY_C1,), referenced_by=(Reference(C1_ID, "card", "Card", "link"),))),
                 id="an issue's references both ways"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": D1_HOME, "sources": {NOTES_PATH: NOTES}, "backups": {D1_ID: NOTES},
                  "refs": ((D1_ID, C1_ID, "explicit"), (C1_ID, D1_ID, "explicit"))}, ShowCard(HERE, D1_ID),
                 Displayed(a_displayed_detail(a_doc(), refs=(BY_C1,), referenced_by=(BY_C1,))), id="a document's references both ways"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((AWAY.id, a_doc(DA_ID)),), "sources": {AWAY_ROOT / "docs" / "notes.md": NOTES},
                  "backups": {DA_ID: NOTES}, "refs": ((C1_ID, DA_ID, "explicit"),)}, ShowCard(HERE, DA_ID),
                 Displayed(a_displayed_detail(a_doc(DA_ID), owner=AWAY, referenced_by=(BY_C1,))),
                 id="another project's document lists this project's source, show is global (brd test_cli.py:1248)"),
    pytest.param({"cards": ((AWAY.id, F1), (HOME.id, C1)), "refs": ((F1_ID, C1_ID, "explicit"),)}, ShowCard(HERE, F1_ID),
                 Shown(a_shown_detail(F1, (), AWAY, refs=(BY_C1,))), id="another project's card shows its own refs"),
    pytest.param({"cards": ((HOME.id, PARSER), (HOME.id, TOKENIZER)), "comments": (THE_SPIKE,), "refs": ((C1_ID, C2_ID, "link"),)},
                 ShowCard(HERE, C1_ID),
                 Shown(a_detail(PARSER, comments=(THE_SPIKE,), refs=(Reference(C2_ID, "card", "Tokenizer spike", "link"),),
                                rendered=Rendered("after [[Tokenizer spike]] and [[ghost]] (unresolved)", ("see [[the spike]]",)))),
                 id="a card's description and comments rendered, a link to nothing marked (brd test_pretty.py:4)"),
    pytest.param({"issues": ((HOME.id, READING),), "documents": ((HOME.id, a_doc(title="Design")),)}, ShowCard(HERE, I1_ID),
                 Viewed(an_issue_detail(READING, rendered=Rendered("read [[Design]]", ()))),
                 id="an issue's body rendered by the document's title (brd test_pretty.py:23)"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((HOME.id, LINKING_DOC),), "sources": {NOTES_PATH: LINKING},
                  "backups": {D1_ID: LINKING}, "refs": ((D1_ID, C1_ID, "link"),)}, ShowCard(HERE, D1_ID),
                 Displayed(a_doc_detail(LINKING_DOC, content=f"# Notes\nsee [[{C1_ID}]]\n",
                                        refs=(Reference(C1_ID, "card", "Card", "link"),),
                                        rendered=Rendered("# Notes\nsee [[Card]]\n", ()))),
                 id="a document's content rendered"),
    pytest.param({"cards": ((AWAY.id, replace(F1, description="[[notes]]")),), "documents": TWO_NOTES}, ShowCard(HERE, F1_ID),
                 Shown(a_detail(replace(F1, description="[[notes]]"), (), AWAY, rendered=Rendered("[[Away notes]]", ()))),
                 id="a stem rendered against the card's owner, not the current project (brd test_project_scope.py:850)"),
    pytest.param({"cards": ((HOME.id, replace(C1, description=f"[[{C1_ID}]]")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, description=f"[[{C1_ID}]]"), rendered=Rendered("[[Card]]", ()))),
                 id="a link to itself rendered by its title"),
    pytest.param({"cards": ((HOME.id, replace(C1, description=f"[[{GHOST}]]")),), "refs": ((C1_ID, GHOST, "link"),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, description=f"[[{GHOST}]]"), refs=(Reference(GHOST, None, None, "link"),),
                                rendered=Rendered(f"[[{GHOST}]] (unresolved)", ()))),
                 id="a target whose project was forgotten reads unresolved"),
])
def test_show_card(given, when, then):
    assert controller(**given).show(when) == then


def test_showing_a_card_syncs_its_projects_documents_and_no_others():
    wiring = wired(cards=((HOME.id, C1),), documents=((HOME.id, a_doc()), (AWAY.id, a_doc(DA_ID))),
                   sources={NOTES_PATH: CHANGED, AWAY_ROOT / "docs" / "notes.md": CHANGED}, backups={D1_ID: NOTES, DA_ID: NOTES})
    shown = wiring.board.show(ShowCard(HERE, C1_ID))
    assert (shown, wiring.backups.stored, wiring.documents.in_project(HOME.id), wiring.documents.in_project(AWAY.id)) == (
        Shown(a_shown_detail(C1)), {D1_ID: CHANGED, DA_ID: NOTES}, (REVISED,), (a_doc(DA_ID),))


def test_showing_a_card_sees_a_link_from_a_document_edited_on_disk_brd_test_cli_docs_py_72():
    board = controller(cards=((HOME.id, C1),), documents=D1_HOME, sources={NOTES_PATH: f"see [[{C1_ID}]]".encode()},
                       backups={D1_ID: NOTES})
    assert board.show(ShowCard(HERE, C1_ID)).detail.referenced_by == (Reference(D1_ID, "document", "notes", "link"),)


def test_showing_a_document_sees_a_link_from_one_synced_after_it():
    board = controller(documents=((HOME.id, a_doc(D1_ID, "docs/a.md")), (HOME.id, a_doc(D2_ID, "docs/b.md"))),
                       sources={ROOT / "docs" / "a.md": NOTES, ROOT / "docs" / "b.md": b"see [[a]]"},
                       backups={D1_ID: NOTES, D2_ID: NOTES})
    assert board.show(ShowCard(HERE, D1_ID)).detail.referenced_by == (Reference(D2_ID, "document", "b", "link"),)
