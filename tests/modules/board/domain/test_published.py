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


def test_a_card_detail_is_the_card_its_children_its_owner_its_derived_status_its_blockers_and_its_comments():
    assert [field.name for field in fields(CardDetail)] == ["card", "children", "owner", "status", "blockers", "comments"]


def test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_and_its_comments():
    assert [field.name for field in fields(IssueDetail)] == ["issue", "owner", "blocks", "comments"]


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


def test_a_document_detail_is_the_document_its_state_its_content_its_owner_and_its_tags():
    assert [field.name for field in fields(DocumentDetail)] == ["document", "state", "content", "owner", "tags"]


def test_a_tag_count_is_a_tag_and_how_many_hold_it():
    assert [field.name for field in fields(TagCount)] == ["tag", "count"]
