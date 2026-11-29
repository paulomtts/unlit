import pytest

from unlit.modules.board.application.logic.links import LinkToken, entity_target, parse_links, render_links, stem_of

C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"


@pytest.mark.parametrize("text, links", [
    pytest.param("see [[notes]]", [("notes", None)], id="a stem (brd test_links.py:13)"),
    pytest.param("[[notes#Intro]]", [("notes", None)], id="a heading is dropped (brd test_links.py:14)"),
    pytest.param("[[notes|the notes]]", [("notes", "the notes")], id="an alias (brd test_links.py:15)"),
    pytest.param("[[notes#Intro|the notes]]", [("notes", "the notes")], id="a heading and an alias (brd test_links.py:16)"),
    pytest.param("[[docs/notes.md]]", [("docs/notes.md", None)], id="a path is kept as the target (brd test_links.py:17)"),
    pytest.param("[[ Design Notes ]]", [("Design Notes", None)], id="the target is stripped (brd test_links.py:18)"),
    pytest.param("[[a]] and [[b]] on one line", [("a", None), ("b", None)], id="two links in order (brd test_links.py:19)"),
    pytest.param("[[a [[b]]", [("b", None)], id="no bracket inside, shortest match (brd test_links.py:20)"),
    pytest.param("[[]] [[#only-heading]] [[|alias]]", [], id="an empty target is no link (brd test_links.py:21)"),
    pytest.param("no links here", [], id="plain text (brd test_links.py:22)"),
    pytest.param("", [], id="an empty text (brd test_links.py:23)"),
    pytest.param(None, [], id="no text (brd test_links.py:24)"),
    pytest.param("`[[in inline code]]` but [[out]]", [("out", None)], id="inline code is skipped (brd test_links.py:25)"),
    pytest.param("```\n[[fenced]]\n```\n[[after]]", [("after", None)], id="a backtick fence is skipped (brd test_links.py:26)"),
    pytest.param("~~~\n[[tilde]]\n~~~\n[[after]]", [("after", None)], id="a tilde fence is skipped (brd test_links.py:27)"),
    pytest.param("```\n[[unclosed fence]]", [], id="an unclosed fence runs to the end (brd test_links.py:28)"),
    pytest.param("````\n```\n[[still fenced]]\n````\n[[after]]", [("after", None)],
                 id="a shorter run does not close a longer fence (brd test_links.py:29)"),
    pytest.param("[[a`]]`", [("a`", None)], id="a link starting before an inline span is kept"),
    pytest.param("```python\n[[in]]\n``` trailing\n[[out]]", [("out", None)], id="text after the opening and the closing marker"),
    pytest.param("   ```\n[[in]]\n```\n[[out]]", [("out", None)], id="a fence indented by three spaces"),
    pytest.param("    ```\n[[x]]", [("x", None)], id="four spaces open no fence"),
    pytest.param("~~~\n[[in]]\n```\n[[still]]", [], id="a backtick run does not close a tilde fence"),
    pytest.param("```\n`[[in]]`\n```", [], id="no inline span is looked for inside a fence"),
    pytest.param("[[a]]\r\n```\r\n[[in]]\r\n```\r\n[[b]]", [("a", None), ("b", None)], id="crlf line ends"),
])
def test_parse_links(text, links):
    assert [(token.target, token.alias) for token in parse_links(text)] == links


@pytest.mark.parametrize("text, tokens", [
    pytest.param("x [[notes]] y", (LinkToken("notes", None, 2, 11),), id="the whole link is covered (brd test_links.py:36)"),
    pytest.param("[[a]] [[b|B]]", (LinkToken("a", None, 0, 5), LinkToken("b", "B", 6, 13)), id="each link its own span"),
    pytest.param("[[a| ]]", (LinkToken("a", None, 0, 7),), id="an alias of spaces is no alias"),
])
def test_a_link_knows_where_it_starts_and_ends(text, tokens):
    assert parse_links(text) == tokens


@pytest.mark.parametrize("target, entity_id", [
    pytest.param(C1_ID, C1_ID, id="a canonical uuid (brd test_refs.py:17)"),
    pytest.param(C1_ID.upper(), C1_ID, id="an upper-case uuid (brd test_refs.py:20)"),
    pytest.param(C1_ID.replace("-", ""), C1_ID, id="a uuid without dashes"),
    pytest.param("{" + C1_ID + "}", C1_ID, id="a braced uuid"),
    pytest.param("urn:uuid:" + C1_ID, C1_ID, id="a urn uuid"),
    pytest.param("not-a-uuid", None, id="anything else names a stem"),
])
def test_entity_target(target, entity_id):
    assert entity_target(target) == entity_id


@pytest.mark.parametrize("target, stem", [
    pytest.param("design notes", "design notes", id="a stem as it is (brd test_refs.py:24)"),
    pytest.param("Design Notes.md", "Design Notes", id="a .md suffix removed (brd test_refs.py:26)"),
    pytest.param("docs/design notes.MD", "design notes", id="the part after the last slash, an upper-case suffix (brd test_refs.py:28)"),
    pytest.param("a/b/c", "c", id="only the last part"),
    pytest.param("notes .md", "notes", id="stripped after the suffix is removed"),
    pytest.param("notes.markdown", "notes.markdown", id="another suffix is kept"),
])
def test_stem_of(target, stem):
    assert stem_of(target) == stem


@pytest.mark.parametrize("text, titles, rendered", [
    pytest.param("[[a]], [[a|custom]], [[ghost]], [[ghost|named]], `[[a]]`", {"a": "Alpha"},
                 "[[Alpha]], [[custom]], [[ghost]] (unresolved), [[named]] (unresolved), `[[a]]`",
                 id="title, alias, unresolved marked, code untouched (brd test_links.py:41)"),
    pytest.param(None, {}, "", id="no text (brd test_links.py:52)"),
    pytest.param("", {"a": "A"}, "", id="an empty text"),
    pytest.param("```\n[[a]]\n```\n[[a]]", {"a": "A"}, "```\n[[a]]\n```\n[[A]]", id="a link in a fence untouched"),
    pytest.param("one [[a#Intro]] two [[ b ]] three", {"a": "A", "b": "B"}, "one [[A]] two [[B]] three",
                 id="the text between links kept, a heading and spaces dropped from the target"),
    pytest.param("[[a|]]", {}, "[[a]] (unresolved)", id="an empty alias is none, the target named"),
])
def test_render_links(text, titles, rendered):
    assert render_links(text, titles) == rendered
