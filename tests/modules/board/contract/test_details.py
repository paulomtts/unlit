from dataclasses import fields

from unlit.modules.board.contract import CardDetail, IssueDetail
from unlit.modules.board.domain.published import Card, Document, DocumentDetail, Issue, Owner


def test_a_card_detail_is_the_card_its_children_owner_status_blockers_comments_and_references():
    names = [field.name for field in fields(CardDetail)]
    assert names == ["card", "children", "owner", "status", "blockers", "comments", "refs", "referenced_by", "rendered"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_its_comments_and_references():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments", "refs", "referenced_by", "rendered"]


def test_a_detail_built_without_comments_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    owner = Owner("p", "n")
    assert (CardDetail(card, (), owner, "todo", ()).comments, IssueDetail(issue, owner, ()).comments) == ((), ())


def test_a_detail_built_without_references_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [(detail.refs, detail.referenced_by) for detail in details] == [((), ())] * 3


def test_a_detail_built_without_rendered_texts_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [detail.rendered for detail in details] == [None] * 3
