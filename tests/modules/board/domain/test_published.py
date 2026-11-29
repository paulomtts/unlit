from dataclasses import fields

from unlit.modules.board.domain.published import (
    BlockedCard,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Comment,
    Document,
    DocumentDetail,
    Issue,
    IssueDetail,
    Owner,
    Reference,
    Rendered,
    TagCount,
)


def test_a_card_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Card)]
    assert names == ["id", "title", "description", "status", "parent_id", "created_at", "updated_at"]


def test_an_owner_is_a_project_id_and_name():
    assert [field.name for field in fields(Owner)] == ["id", "name"]


def test_a_blocker_entry_names_its_fields_in_this_order():
    assert [field.name for field in fields(Blocker)] == ["id", "kind", "project", "title", "status", "released"]


def test_a_card_tree_is_the_card_its_derived_status_its_blockers_and_its_child_trees():
    assert [field.name for field in fields(CardTree)] == ["card", "status", "blockers", "children"]


def test_an_issue_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Issue)]
    assert names == ["id", "title", "body", "status", "close_reason", "created_at", "updated_at"]


def test_a_blocked_card_is_an_id_and_a_title():
    assert [field.name for field in fields(BlockedCard)] == ["id", "title"]


def test_a_card_detail_is_the_card_its_children_owner_status_blockers_comments_and_references():
    names = [field.name for field in fields(CardDetail)]
    assert names == ["card", "children", "owner", "status", "blockers", "comments", "refs", "referenced_by", "rendered"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_its_comments_and_references():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments", "refs", "referenced_by", "rendered"]


def test_a_comment_opens_its_object_with_its_fields_in_this_order():
    assert [field.name for field in fields(Comment)] == ["id", "entity_id", "author", "body", "created_at"]


def test_a_detail_built_without_comments_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    owner = Owner("p", "n")
    assert (CardDetail(card, (), owner, "todo", ()).comments, IssueDetail(issue, owner, ()).comments) == ((), ())


def test_a_document_opens_its_summary_with_its_fields_in_this_order():
    names = [field.name for field in fields(Document)]
    assert names == ["id", "title", "source_path", "stem", "content_hash", "created_at", "updated_at"]


def test_a_document_detail_is_the_document_its_state_content_owner_tags_and_references():
    names = [field.name for field in fields(DocumentDetail)]
    assert names == ["document", "state", "content", "owner", "tags", "refs", "referenced_by", "rendered"]


def test_a_tag_count_is_a_tag_and_how_many_hold_it():
    assert [field.name for field in fields(TagCount)] == ["tag", "count"]


def test_a_reference_names_its_fields_in_this_order():
    assert [field.name for field in fields(Reference)] == ["id", "kind", "title", "origin"]


def test_a_detail_built_without_references_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [(detail.refs, detail.referenced_by) for detail in details] == [((), ())] * 3


def test_a_rendered_record_is_the_own_text_and_each_comment_body():
    assert [field.name for field in fields(Rendered)] == ["body", "comments"]


def test_a_detail_built_without_rendered_texts_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [detail.rendered for detail in details] == [None] * 3
