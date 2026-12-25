from pathlib import Path
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_documents,
    card_short_id,
    card_text_digest,
    card_text_of,
    has_validated_plan,
    is_current,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)

CARD_UUID = "a32af745-0322-4a49-9dd9-44630af9632d"


def test_the_marker_is_the_exact_literal_validate_writes():
    assert VALIDATED_MARKER == "<!-- task-pipeline: validated -->"


def test_a_plan_matches_when_the_short_id_is_its_final_segment():
    assert matches_card("task-write-rows-a32af745.md", "a32af745") is True
    assert matches_card("task-a32af745.md", "a32af745") is True


def test_one_cards_plan_never_answers_for_another():
    assert matches_card("task-deadbeefa32af745.md", "a32af745") is False
    assert matches_card("deadbeefa32af745.md", "a32af745") is False
    assert matches_card("task-rows-a32af746.md", "a32af745") is False
    assert matches_card("task-rows-a32af745-old.md", "a32af745") is False


def test_only_md_files_match():
    assert matches_card("task-rows-a32af745.txt", "a32af745") is False
    assert matches_card("task-rows-a32af745", "a32af745") is False
    assert matches_card("task-rows-a32af745tmp", "a32af745") is False


def test_a_missing_or_non_string_filename_matches_nothing():
    assert matches_card(None, "a32af745") is False
    assert matches_card("", "a32af745") is False


def test_the_newest_matching_plan_wins():
    names = ["2026-01-task-rows-a32af745.md", "2026-08-task-rows-a32af745.md", "task-other-deadbeef.md"]

    assert pick_plan(names, "a32af745") == "2026-08-task-rows-a32af745.md"


def test_card_documents_keeps_the_cards_plans_and_specs_in_listing_order():
    listing = "\n".join([
        "docs/superpowers/specs/old-5a1ed0c5.md",
        "docs/superpowers/plans/other-0badc0de.md",
        "docs/superpowers/plans/deep/x-5a1ed0c5.md",
        "",
        "notes/x-5a1ed0c5.md",
        "docs/superpowers/plans/new-5a1ed0c5.md",
    ])
    assert card_documents(listing, "5a1ed0c5") == (
        "docs/superpowers/specs/old-5a1ed0c5.md", "docs/superpowers/plans/new-5a1ed0c5.md")


def test_pick_plan_is_none_when_nothing_matches():
    assert pick_plan(["task-other-deadbeef.md"], "a32af745") is None
    assert pick_plan([], "a32af745") is None
    assert pick_plan(None, "a32af745") is None


def test_an_already_short_lowercase_id_passes_straight_through():
    assert card_short_id("a32af745") == "a32af745"


def test_a_full_uuid_resolves_through_short_id():
    assert card_short_id(CARD_UUID) == "a32af745"
    assert card_short_id(CARD_UUID.replace("-", "")) == "a32af745"
    assert card_short_id(CARD_UUID.upper()) == "a32af745"


def test_a_card_mapping_or_object_resolves_via_its_id_field():
    class Card:
        id = CARD_UUID

    assert card_short_id({"id": CARD_UUID}) == "a32af745"
    assert card_short_id(Card()) == "a32af745"


@pytest.mark.parametrize("card, message", [
    pytest.param("A32AF745", "not a card id: 'A32AF745'", id="an uppercase short id is refused"),
    pytest.param("42", "not a card id: '42'", id="a short digit string is refused"),
    pytest.param("zzzzzzzz", "not a card id: 'zzzzzzzz'", id="eight non-hex letters are refused"),
    pytest.param("", "not a card id: ''", id="an empty string is refused"),
    pytest.param("not-a-uuid", "not a card id: 'not-a-uuid'", id="a dashed word is refused"),
    pytest.param(None, "not a card id: None", id="none is refused"),
    pytest.param(42, "not a card id: None", id="an int has no id field and is refused as None"),
    pytest.param("a32af745\n", "not a card id: 'a32af745\\n'", id="a short id with a trailing newline is refused"),
    pytest.param({"title": "no id here"}, "not a card id: None", id="a mapping without an id is refused as None"),
])
def test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing(card, message):
    with pytest.raises(ValueError, match="not a card id") as raised:
        card_short_id(card)
    assert str(raised.value) == message


def test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins():
    assert plans_directory(None, "/abs/repo") == "/abs/repo/.claude/plans"
    assert plans_directory("/p", "/abs/repo") == "/p"
    assert plans_directory(Path("/p"), None) == "/p"


def test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run():
    with pytest.raises(ValueError, match="plans_dir") as raised:
        plans_directory(None, None)
    assert str(raised.value) == "plan_check.find_validated_plan needs plans_dir or repo_dir, got neither"


def test_the_gate_is_closed_for_anything_that_is_not_a_result_dict():
    assert has_validated_plan(None) is False
    assert has_validated_plan({}) is False
    assert has_validated_plan("found") is False
    assert has_validated_plan(object()) is False


@pytest.mark.parametrize("plan_path, worktree, path", [
    pytest.param("/abs/x.md", "/wt", Path("/abs/x.md"), id="an absolute path ignores the worktree"),
    pytest.param("/abs/x.md", None, Path("/abs/x.md"), id="an absolute path needs no worktree"),
    pytest.param("docs/x.md", "/wt", Path("/wt/docs/x.md"), id="a relative path is rooted at the worktree"),
    pytest.param("  docs/x.md  ", "/wt", Path("/wt/docs/x.md"), id="a plan path is stripped before it is rooted"),
    pytest.param("docs/x.md", "  /wt  ", Path("/wt/docs/x.md"), id="the worktree is stripped before it roots"),
    pytest.param(Path("docs/x.md"), Path("/wt"), Path("/wt/docs/x.md"), id="paths are read as their text"),
])
def test_the_plan_path_is_absolute_as_given_or_rooted_at_the_worktree(plan_path, worktree, path):
    assert resolved_plan_path(plan_path, worktree) == path


@pytest.mark.parametrize("text, suffix", [
    pytest.param("", f"{VALIDATED_MARKER}\n", id="an empty plan gains only the marker line"),
    pytest.param("# plan\n", f"{VALIDATED_MARKER}\n", id="a plan ending with a newline gains the marker line"),
    pytest.param("# plan", f"\n{VALIDATED_MARKER}\n", id="a plan with no trailing newline gains one before the marker"),
    pytest.param(f"quotes `{VALIDATED_MARKER}` in prose\n", "", id="a plan whose prose holds the marker gains nothing"),
])
def test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line(text, suffix):
    assert marker_suffix(text) == suffix


@pytest.mark.parametrize("card_details, digest", [
    pytest.param({"title": "Fix the parser", "description": "Rows keep order."}, "493748e0", id="a mapping is read by its keys"),
    pytest.param(
        SimpleNamespace(title="Fix the parser", description="Rows keep order."), "493748e0", id="an object is read by its attributes"
    ),
    pytest.param({"title": "Fix the parser", "description": None}, "778b90d1", id="a none description reads as empty"),
    pytest.param({"title": "Fix the parser", "description": ""}, "778b90d1", id="an empty description"),
    pytest.param({"title": "Fix the parser"}, "778b90d1", id="a missing description reads as empty"),
    pytest.param(
        SimpleNamespace(title="Fix the parser", description=None), "778b90d1", id="a none description attribute reads as empty"
    ),
    pytest.param({"title": "Fix the parser", "description": "Rows keep order!"}, "ca4f8554", id="a changed description changes it"),
    pytest.param({"title": "Fix the parser ", "description": "Rows keep order."}, "55ea166d", id="a trailing title space changes it"),
    pytest.param({"title": "Fix the parse", "description": "rRows keep order."}, "f316a22e", id="moving a letter across changes it"),
    pytest.param({"title": "a", "description": "b\nc"}, "214df3f6", id="a newline in the description"),
    pytest.param({"title": "a\nb", "description": "c"}, "896144d1", id="the same newline moved into the title differs"),
    pytest.param(None, "6e340b9c", id="none card details read as empty text"),
    pytest.param({}, "6e340b9c", id="a mapping with no keys reads as empty text"),
    pytest.param(object(), "6e340b9c", id="an object without the attributes reads as empty text"),
])
def test_card_text_digest(card_details, digest):
    assert card_text_digest(card_details) == digest


def test_a_mapping_and_an_object_give_the_same_digest():
    as_mapping = {"title": "Fix the parser", "description": "Rows keep order."}
    as_object = SimpleNamespace(title="Fix the parser", description="Rows keep order.")

    assert card_text_digest(as_mapping) == card_text_digest(as_object) == "493748e0"


@pytest.mark.parametrize("text, digest", [
    pytest.param("# plan\nno line here\n", None, id="no line gives none"),
    pytest.param("# plan\n<!-- task-pipeline: card-text 493748e0 -->\n", "493748e0", id="one line gives its hex"),
    pytest.param(
        "<!-- task-pipeline: card-text ca4f8554 -->\n# plan\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        id="two lines give the last one",
    ),
    pytest.param("# plan\n  \t<!-- task-pipeline: card-text 493748e0 -->  \n", "493748e0", id="surrounding whitespace is stripped"),
    pytest.param("# plan\r\n<!-- task-pipeline: card-text 493748e0 -->\r\nend\r\n", "493748e0", id="crlf line ends read as lf"),
    pytest.param("<!-- task-pipeline: card-text 493748e0 -->", "493748e0", id="a line with no trailing newline"),
    pytest.param(
        "the plan writes `<!-- task-pipeline: card-text 493748e0 -->` when signed\n", None, id="the marker quoted in prose is not a line"
    ),
    pytest.param("<!-- task-pipeline: card-text 493748E0 -->\n", None, id="uppercase hex is not a line"),
    pytest.param("<!-- task-pipeline: card-text 493748e -->\n", None, id="seven digits are not a line"),
    pytest.param("<!-- task-pipeline: card-text 493748e01 -->\n", None, id="nine digits are not a line"),
    pytest.param("<!-- task-pipeline: card-text 4937zze0 -->\n", None, id="non hex digits are not a line"),
    pytest.param("", None, id="empty text gives none"),
])
def test_card_text_of(text, digest):
    assert card_text_of(text) == digest


@pytest.mark.parametrize("text, digest, current", [
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        True,
        id="validated_same_digest",
    ),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n", "493748e0", True, id="validated_no_digest"),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n",
        "493748e0",
        False,
        id="validated_other_digest",
    ),
    pytest.param("# plan\n<!-- task-pipeline: card-text 493748e0 -->\n", "493748e0", False, id="not_validated"),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n"
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        True,
        id="validated_last_digest_wins",
    ),
    pytest.param("", "493748e0", False, id="an empty plan is not current"),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n", "", True, id="any digest string never raises"),
])
def test_is_current(text, digest, current):
    assert is_current(text, digest) is current


@pytest.mark.parametrize("text, digest, suffix", [
    pytest.param(
        "",
        "493748e0",
        "<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="an empty plan gains the marker and the card-text line",
    ),
    pytest.param(
        "# plan\n",
        "493748e0",
        "<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan ending with a newline gains both lines",
    ),
    pytest.param(
        "# plan",
        "493748e0",
        "\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan with no trailing newline gains one before both lines",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n",
        "493748e0",
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a marked plan with no card-text line gains only the card-text line",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        "",
        id="a plan marked with this digest gains nothing",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n",
        "493748e0",
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan marked with another digest gains the new line",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->",
        "493748e0",
        "\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a marked plan with no trailing newline gains one before the card-text line",
    ),
])
def test_the_suffix_with_a_digest_adds_the_card_text_line_once(text, digest, suffix):
    assert marker_suffix(text, digest) == suffix


@pytest.mark.parametrize("text", [
    pytest.param("", id="empty"),
    pytest.param("# plan", id="no trailing newline"),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n", id="another digest"),
])
def test_the_suffix_with_a_digest_is_applied_once(text):
    signed = text + marker_suffix(text, "493748e0")

    assert marker_suffix(signed, "493748e0") == ""
    assert card_text_of(signed) == "493748e0"
    assert VALIDATED_MARKER in signed


@pytest.mark.parametrize("digest", [
    pytest.param("ABCDEF12", id="uppercase"),
    pytest.param("1234567", id="seven digits"),
    pytest.param("123456789", id="nine digits"),
    pytest.param("zzzzzzzz", id="non hex"),
    pytest.param("", id="empty"),
])
def test_a_digest_that_is_not_eight_lowercase_hex_is_refused(digest):
    with pytest.raises(ValueError, match="plan_check.marker_suffix needs an 8-hex digest") as raised:
        marker_suffix("# plan\n<!-- task-pipeline: validated -->\n", digest)
    assert str(raised.value).startswith("plan_check.marker_suffix needs an 8-hex digest")
    assert repr(digest) in str(raised.value)
