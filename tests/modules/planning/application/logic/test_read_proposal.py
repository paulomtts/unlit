import json

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.read_proposal import read_proposal
from unlit.modules.planning.domain.errors import ProposalMalformed
from unlit.modules.planning.domain.published import ProposalProblem

_VALID = proposal(milestone(), story("b", blocked_by=("a",)), subtask("t", "a"), story("a"), requirements=("V1", "V2"))


def _with(keys: tuple[str | int, ...], value: object) -> str:
    document = json.loads(text(_VALID))
    holder = document
    for key in keys[:-1]:
        holder = holder[key]
    holder[keys[-1]] = value
    return json.dumps(document)


def test_a_whole_file_reads_into_the_types():
    long_key = "k" + "-" * 38 + "9"
    given = proposal(
        milestone("m"), story("a"), story("b", blocked_by=("a",)),
        subtask(long_key, "a", files=("unlit/one.py", "tests/test_one.py"), spec_refs=("3.1", "V2"), est_lines=0,
                kind="docs", title="Café ✓ — leia-me"),
        subtask("t", "b"),
        requirements=("V1", "V2"), slug="m10-plan",
    )

    assert len(long_key) == 40
    assert read_proposal(text(given)) == given
    assert read_proposal('{"slug": "x", "spec": "", "requirements": [], "cards": []}') == proposal(spec="")


@pytest.mark.parametrize("given, message", [
    pytest.param("", "not JSON: Expecting value: line 1 column 1 (char 0)", id="empty"),
    pytest.param("{", "not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)",
                 id="cut-short"),
    pytest.param('{"a": 1,}', "not JSON: Illegal trailing comma before end of object: line 1 column 8 (char 7)",
                 id="trailing-comma"),
    pytest.param('{"slug": NaN}', "not JSON: NaN is not a JSON value", id="nan"),
    pytest.param('{"slug": [-Infinity]}', "not JSON: -Infinity is not a JSON value", id="minus-infinity"),
    pytest.param("[" * 100000, "not JSON: nested too deeply", id="nested-too-deeply"),
    pytest.param("﻿{}", "not JSON: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)",
                 id="byte-order-mark"),
    pytest.param("1" * 4301, "not JSON: Exceeds the limit (4300 digits) for integer string conversion: value has 4301 "
                 "digits; use sys.set_int_max_str_digits() to increase the limit", id="too-many-digits"),
])
def test_text_that_is_not_json_is_one_problem_at_the_root(given, message):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(given)

    assert raised.value.problems == (ProposalProblem("$", message),)


@pytest.mark.parametrize("given", [
    pytest.param("[]", id="list"),
    pytest.param("3", id="number"),
    pytest.param("null", id="null"),
    pytest.param('"x"', id="string"),
    pytest.param("true", id="boolean"),
])
def test_a_document_that_is_no_object_is_refused(given):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(given)

    assert raised.value.problems == (ProposalProblem("$", "must be an object"),)


def test_every_problem_is_reported_with_its_path():
    document = json.loads(text(_VALID))
    document["extra"] = 1
    document["cards"][1]["kind"] = "chore"
    document["cards"][2]["est_lines"] = True
    del document["cards"][0]["title"]

    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(json.dumps(document))

    assert len(raised.value.problems) == 4
    assert set(raised.value.problems) == {
        ProposalProblem("extra", "unknown key"),
        ProposalProblem("cards[1].kind", "must be one of behavior, docs, config, refactor"),
        ProposalProblem("cards[2].est_lines", "must be an integer"),
        ProposalProblem("cards[0].title", "missing"),
    }


@pytest.mark.parametrize("keys, value, path", [
    pytest.param(("slug",), "Rules", "slug", id="slug-with-a-capital"),
    pytest.param(("cards", 1, "key"), "1a", "cards[1].key", id="key-starting-with-a-digit"),
    pytest.param(("cards", 2, "key"), "a" * 41, "cards[2].key", id="key-of-41-characters"),
    pytest.param(("cards", 3, "key"), "a\n", "cards[3].key", id="key-with-a-trailing-newline"),
])
def test_a_key_or_slug_of_the_wrong_form_is_reported(keys, value, path):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(_with(keys, value))

    assert raised.value.problems == (ProposalProblem(path, "must match [a-z][a-z0-9-]{0,39}"),)


@pytest.mark.parametrize("keys, value, path, message", [
    pytest.param(("slug",), 3, "slug", "must be a string", id="slug-a-number"),
    pytest.param(("spec",), 3, "spec", "must be a string", id="spec-a-number"),
    pytest.param(("requirements",), "V1", "requirements", "must be a list", id="requirements-a-string"),
    pytest.param(("requirements", 1), 2, "requirements[1]", "must be a string", id="requirement-a-number"),
    pytest.param(("cards",), {}, "cards", "must be a list", id="cards-an-object"),
    pytest.param(("cards", 1), "x", "cards[1]", "must be an object", id="card-a-string"),
    pytest.param(("cards", 0, "parent"), 3, "cards[0].parent", "must be a string or null", id="parent-a-number"),
    pytest.param(("cards", 1, "blocked_by", 0), 1, "cards[1].blocked_by[0]", "must be a string",
                 id="blocker-a-number"),
    pytest.param(("cards", 0, "description"), None, "cards[0].description", "must be a string",
                 id="description-null"),
    pytest.param(("cards", 2, "files", 0), 1, "cards[2].files[0]", "must be a string", id="file-a-number"),
    pytest.param(("cards", 2, "spec_refs"), "3.1", "cards[2].spec_refs", "must be a list", id="spec-refs-a-string"),
    pytest.param(("cards", 2, "files"), "a.py", "cards[2].files", "must be a list", id="files-a-string"),
    pytest.param(("cards", 2, "est_lines"), 1.5, "cards[2].est_lines", "must be an integer", id="est-lines-a-float"),
    pytest.param(("cards", 2, "est_lines"), -1, "cards[2].est_lines", "must not be negative",
                 id="est-lines-negative"),
    pytest.param(("cards", 2, "kind"), None, "cards[2].kind", "must be a string", id="kind-null"),
    pytest.param(("cards", 1, "title"), "  ", "cards[1].title", "must not be blank", id="title-blank"),
    pytest.param(("cards", 1, "extra"), "x", "cards[1].extra", "unknown key", id="card-unknown-key"),
])
def test_a_field_of_the_wrong_type_is_reported(keys, value, path, message):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(_with(keys, value))

    assert raised.value.problems == (ProposalProblem(path, message),)


@pytest.mark.parametrize("given, path", [
    pytest.param(text(_VALID).replace('"slug": "x"', '"slug": "BAD!", "slug": "x"'), "slug", id="slug-twice"),
    pytest.param(text(_VALID).replace('"key": "t"', '"key": "t", "key": "t"'), "cards[2].key", id="card-key-twice"),
])
def test_a_key_given_twice_in_one_object_is_reported(given, path):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(given)

    assert raised.value.problems == (ProposalProblem(path, "key given twice"),)


def test_the_subtask_fields_are_optional():
    given = json.dumps({"slug": "x", "spec": "docs/spec.md", "requirements": [], "cards": [
        {"key": "m", "title": "M", "description": "", "parent": None, "blocked_by": []},
        {"key": "s", "title": "S", "description": "", "parent": "m", "blocked_by": []},
        {"key": "t", "title": "T", "description": "", "parent": "s", "blocked_by": ["s"]},
    ]})

    read = read_proposal(given)

    assert {(each.files, each.est_lines, each.kind, each.spec_refs) for each in read.cards} == {((), None, None, ())}
    assert read.cards[2].blocked_by == ("s",)
