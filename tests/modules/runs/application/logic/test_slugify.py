import pytest

from unlit.modules.runs.application.logic.slugify import slugify


def test_slugify_lowercases_and_collapses_punctuation_to_single_dashes():
    assert slugify("40.1 feat: write rows") == "40-1-feat-write-rows"


def test_slugify_trims_surrounding_whitespace_and_inner_runs():
    assert slugify("  Hello,   World!  ") == "hello-world"


def test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash():
    assert slugify("abcdefghij klmnopqrst uvwxyz", 24) == "abcdefghij-klmnopqrst"


def test_slugify_keeps_a_slug_exactly_max_long_whole():
    assert slugify("abcdefghij klmnopqrst", 21) == "abcdefghij-klmnopqrst"


def test_slugify_defaults_to_a_max_of_twenty_four():
    assert slugify("abcdefghij klmnopqrst uvwxyz") == "abcdefghij-klmnopqrst"


def test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to():
    assert slugify("a" * 30, 24) == "a" * 24


def test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug():
    result = slugify("Café ☕ résumé")
    assert result == "caf-r-sum"
    assert result.isascii()


def test_slugify_treats_none_as_the_empty_string_not_the_word_none():
    assert slugify(None) == ""


@pytest.mark.parametrize("title, limit", [
    pytest.param("40.1 feat: write rows", 4, id="a numbered title cut to four stays within four and ends in no dash"),
    pytest.param("40.1 feat: write rows", 8, id="a numbered title cut to eight stays within eight and ends in no dash"),
    pytest.param("40.1 feat: write rows", 24, id="a numbered title under twenty-four stays within it and ends in no dash"),
    pytest.param("a" * 30, 4, id="one long word cut to four stays within four and ends in no dash"),
    pytest.param("a" * 30, 8, id="one long word cut to eight stays within eight and ends in no dash"),
    pytest.param("a" * 30, 24, id="one long word cut to twenty-four stays within it and ends in no dash"),
    pytest.param("one two three four five six", 4, id="six words cut to four stay within four and end in no dash"),
    pytest.param("one two three four five six", 8, id="six words cut to eight stay within eight and end in no dash"),
    pytest.param("one two three four five six", 24, id="six words cut to twenty-four stay within it and end in no dash"),
])
def test_slugify_never_exceeds_max_and_never_ends_in_a_dash(title, limit):
    result = slugify(title, limit)
    assert len(result) <= limit
    assert not result.endswith("-")
