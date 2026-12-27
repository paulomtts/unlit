import math
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    is_plan_hash,
    plan_hash_gate,
    plan_hash_gate_adapter,
    plan_hash_mismatch,
    review_blockers_gate,
    review_commits_gate,
    review_gate,
    stale_branch_gate,
    step_ok_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.domain.results import ExploreResult, ReviewResult, Verification

REAL_SUMMARY = (
    "graph_canvas.js renderEdges (lines 228-253) needs a transparent hit-path emitted "
    "before the visible path, per issue #1296; graph_shell.css needs the matching "
    "cursor rule."
)
REAL_VERIFICATION = {"fullSuite": ["uv run pytest tests/unit -q", "uv run ruff check ."]}

SHORT = "exploration summary is implausibly short/placeholder for real findings on a subtask: "
NOT_AN_ARRAY = {"detail": "exploration did not return an array for verification.fullSuite"}
IMPLAUSIBLE = "exploration's verification.fullSuite contains an implausible command: "

NO_SUITE_HEAD = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask "
    "— Ship would run zero commands and still report success. "
)
NO_SUITE_TAIL = (
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed unverified on purpose."
)
NO_SUITE_FROM_EXPLORATION = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD + "Exploration found none in CLAUDE.md, the CI workflows, or the manifest." + NO_SUITE_TAIL,
}
NO_SUITE_FROM_CALLER = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD
    + "The caller passed an empty verification.fullSuite; the orchestrator discovers these from origin/<baseBranch>, "
    "so check that the base branch actually documents its test commands."
    + NO_SUITE_TAIL,
}


@pytest.mark.parametrize("suite_cmds, allow, caller_provided, verdict", [
    pytest.param(["npm test"], None, False, None, id="a discovered suite proceeds"),
    pytest.param([], None, False, NO_SUITE_FROM_EXPLORATION, id="an empty suite from exploration is a hard stop"),
    pytest.param([], None, True, NO_SUITE_FROM_CALLER, id="an empty suite from the caller names the caller"),
    pytest.param([], True, False, None, id="the opt-out exactly true lets an empty suite through"),
    pytest.param([], "true", False, NO_SUITE_FROM_EXPLORATION, id="the text true does not open the gate"),
    pytest.param([], 1, False, NO_SUITE_FROM_EXPLORATION, id="one does not open the gate"),
    pytest.param([], {}, False, NO_SUITE_FROM_EXPLORATION, id="an empty dict does not open the gate"),
    pytest.param([], "yes", False, NO_SUITE_FROM_EXPLORATION, id="the text yes does not open the gate"),
    pytest.param(["uv run pytest"], False, True, None, id="a suite proceeds though the opt-out is false and the caller provided"),
    pytest.param(["uv run pytest"], None, None, None, id="a suite proceeds though the other two are none"),
])
def test_verification_gate(suite_cmds, allow, caller_provided, verdict):
    assert verification_gate(suite_cmds, allow, caller_provided) == verdict


def test_a_suite_with_no_length_is_a_type_error():
    with pytest.raises(TypeError):
        verification_gate(None, True, False)


@pytest.mark.parametrize("explore, provided, verdict", [
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, None, None,
                 id="a real summary and a plausible suite pass"),
    pytest.param({"summary": "test", "verification": {"fullSuite": ["a"]}}, None, {"detail": SHORT + '"test"'},
                 id="the placeholder output is caught as a short summary"),
    pytest.param({"summary": "todo", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="todo is caught"),
    pytest.param({"summary": "TBD", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"TBD"'},
                 id="TBD is caught"),
    pytest.param({"summary": "n/a", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"n/a"'},
                 id="n/a is caught"),
    pytest.param({"summary": "None", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"None"'},
                 id="the word None is caught"),
    pytest.param({"summary": "placeholder", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"placeholder"'},
                 id="placeholder is caught"),
    pytest.param({"summary": "x" * 60, "verification": REAL_VERIFICATION}, None, None,
                 id="a summary of sixty characters passes"),
    pytest.param({"summary": "x" * 59, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"' + "x" * 59 + '"'},
                 id="a summary of fifty-nine characters is short"),
    pytest.param({"summary": "  todo  ", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="a padded word is stripped before it is quoted"),
    pytest.param({"summary": " " * 100, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '""'},
                 id="a long blank summary is short once stripped"),
    pytest.param(None, None, {"detail": SHORT + '""'}, id="no explore result is a short summary"),
    pytest.param({}, None, {"detail": SHORT + '""'}, id="an empty explore result is a short summary"),
    pytest.param({"summary": None}, None, {"detail": SHORT + '""'}, id="a none summary is a short summary"),
    pytest.param({"summary": 7}, None, {"detail": SHORT + '"7"'}, id="a number summary is rendered as text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {}}, None, NOT_AN_ARRAY,
                 id="a verification without a suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY}, None, NOT_AN_ARRAY, id="no verification at all is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": 3}}, None, NOT_AN_ARRAY,
                 id="a number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": None}}, None, NOT_AN_ARRAY,
                 id="a none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a snake case string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a snake case dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": 3}}, None, NOT_AN_ARRAY,
                 id="a snake case number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": None}}, None, NOT_AN_ARRAY,
                 id="a snake case none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["make test", "make lint"]}},
                 {"fullSuite": ["make test", "make lint"]}, None,
                 id="the caller's suite returned unchanged passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["make test", "make lint"]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected ["make test","make lint"], got ["a"])'},
                 id="any change to the caller's suite is caught"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["a"]}, None,
                 id="an implausible suite that matches the caller's exactly passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, {"note": "none found"}, None,
                 id="a caller mapping without a suite expects an empty list"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {"note": "none found"},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [], got ["uv run pytest tests/unit -q","uv run ruff check ."])'},
                 id="a caller mapping without a suite refuses a returned suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": [True]}}, {"fullSuite": [1]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [1], got [true])'},
                 id="true and one differ as json text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", 3]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",3]'}, id="a number entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", None]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",null]'}, id="a none entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ["uv run pytest"]]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",["uv run pytest"]]'}, id="a list entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", "  x  "]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest","  x  "]'}, id="a padded single letter entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ""]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",""]'}, id="an empty entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, None, None,
                 id="an empty suite is not an implausible command"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {}, None,
                 id="an empty caller mapping takes the plausibility branch and passes a real suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {}, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="an empty caller mapping takes the plausibility branch and refuses a single letter"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest", "uv run ruff check ."]}}, None, None,
                 id="a snake case suite passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a snake case single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest"], "fullSuite": ["a"]}}, None, None,
                 id="the snake case suite wins when both spellings are present"),
])
def test_exploration_output_gate(explore, provided, verdict):
    assert exploration_output_gate(explore, provided) == verdict


def test_an_entry_json_cannot_encode_still_gets_a_verdict():
    verdict = exploration_output_gate({"summary": REAL_SUMMARY, "verification": {"fullSuite": [object()]}}, None)
    assert list(verdict) == ["detail"]
    assert verdict["detail"].startswith(IMPLAUSIBLE)


@pytest.mark.parametrize("word", [
    pytest.param("test", id="test is refused"),
    pytest.param("todo", id="todo is refused"),
    pytest.param("tbd", id="tbd is refused"),
    pytest.param("n/a", id="n/a is refused"),
    pytest.param("na", id="na is refused"),
    pytest.param("none", id="none is refused"),
    pytest.param("placeholder", id="placeholder is refused"),
    pytest.param("unknown", id="unknown is refused"),
])
def test_a_placeholder_word_is_refused_in_any_case_and_padding(word):
    assert exploration_output_gate({"summary": word, "verification": REAL_VERIFICATION}, None) == {"detail": SHORT + f'"{word}"'}
    assert exploration_output_gate({"summary": word.upper(), "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word.upper()}"'
    }
    assert exploration_output_gate({"summary": f"  {word}  ", "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word}"'
    }


def test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor():
    assert PLACEHOLDER_SUMMARIES == frozenset({"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"})
    assert max(map(len, PLACEHOLDER_SUMMARIES)) < MIN_SUMMARY_LENGTH == 60


@pytest.mark.parametrize("value, count", [
    pytest.param(3, 3, id="three is three"),
    pytest.param(0, 0, id="zero is zero"),
    pytest.param(-2, -2, id="a negative number is itself"),
    pytest.param(1.5, 1.5, id="a fraction is itself"),
    pytest.param("3", 3, id="the text three is three"),
    pytest.param(" 3 ", 3, id="padded text is stripped"),
    pytest.param("3.0", 3, id="a decimal text is parsed"),
    pytest.param("+3", 3, id="a signed text is parsed"),
    pytest.param("\t3\n", 3, id="tabs and newlines are stripped"),
    pytest.param("1e3", 1000, id="an exponent is parsed"),
    pytest.param(math.inf, math.inf, id="infinity is itself"),
    pytest.param(".5", 0.5, id="a leading point is parsed"),
])
def test_count_of(value, count):
    assert count_of(value) == count


@pytest.mark.parametrize("value", [
    pytest.param(None, id="none is not a count"),
    pytest.param("", id="empty text is not a count"),
    pytest.param("   ", id="blank text is not a count"),
    pytest.param("three", id="a word is not a count"),
    pytest.param([], id="a list is not a count"),
    pytest.param({}, id="a dict is not a count"),
    pytest.param(object(), id="an object is not a count"),
    pytest.param(b"3", id="bytes are not a count"),
    pytest.param(3j, id="a complex number is not a count"),
    pytest.param(True, id="true is not a count"),
    pytest.param(False, id="false is not a count"),
    pytest.param("1_0", id="an underscore number is not a count"),
    pytest.param("٣", id="an arabic-indic digit is not a count"),
    pytest.param("inf", id="the text inf is not a count"),
    pytest.param("Infinity", id="the text Infinity is not a count"),
    pytest.param("nan", id="the text nan is not a count"),
    pytest.param("0x10", id="a hex number is not a count"),
    pytest.param("1,0", id="a comma number is not a count"),
])
def test_an_unusable_count_is_nan_never_zero(value):
    assert math.isnan(count_of(value))


BRANCH = "task-42"
BASE = "main"
NO_COMMITS = {"blocked": "implement", "detail": "branch task-42 has no commits on top of main — implementation produced nothing to ship."}


def clean(**overrides: object) -> dict[str, object]:
    return {"porcelain": "", "commitCount": 3, "taggedCount": 3, **overrides}


def untagged(tagged: int, commits: int) -> dict[str, str]:
    return {
        "blocked": "implement",
        "detail": f"only {tagged} of {commits} commits on task-42 carry their Plan-Hash trailer, so a future run would read this "
        "branch as stale and hard-reset it. Nothing was pushed. Do NOT re-run this subtask until the trailers are added "
        "(interactively, by a human) or the work is otherwise preserved.",
    }


def unusable(text: str) -> dict[str, str]:
    return {"warn": f"review did not report usable commit/trailer counts ({text}) — Plan-Hash gate skipped"}


def dirty(text: str) -> dict[str, str]:
    return {
        "blocked": "tests",
        "detail": "worktree still dirty after review, so this subtask's commit would not contain this work (nothing was pushed):\n" + text,
    }


def drift(recorded: str, reported: str) -> str:
    return (
        f"review reported plan_hash {reported}, but docs_commit recorded {recorded}; the recorded value is authoritative and the "
        "report is ignored (the plan file may have changed after its trailers were written)."
    )


@pytest.mark.parametrize("review, verdict", [
    pytest.param(clean(), None, id="a clean tree with tagged commits proceeds"),
    pytest.param(clean(porcelain=" M src/a.js"), dirty("M src/a.js"), id="a dirty tree stops with its evidence"),
    pytest.param(clean(porcelain="\n"), None, id="a lone newline is a clean tree"),
    pytest.param(clean(porcelain="   "), None, id="spaces are a clean tree"),
    pytest.param(clean(porcelain="\t\n "), None, id="mixed whitespace is a clean tree"),
    pytest.param(clean(porcelain=""), None, id="empty porcelain is a clean tree"),
    pytest.param({"porcelain": "?? new.js", "commitCount": 0, "taggedCount": 0}, dirty("?? new.js"),
                 id="the dirty tree is judged before the counts"),
    pytest.param(clean(porcelain=0), None, id="a zero porcelain is a clean tree"),
    pytest.param(clean(porcelain=False), None, id="a false porcelain is a clean tree"),
    pytest.param(clean(porcelain=None), None, id="a none porcelain is a clean tree"),
    pytest.param(clean(porcelain=5), dirty("5"), id="a number porcelain is dirt rendered as text"),
    pytest.param(clean(porcelain=["?? a"]), dirty('["?? a"]'), id="a list porcelain is dirt rendered as json"),
    pytest.param(clean(commitCount=0, taggedCount=0), NO_COMMITS, id="zero commits stop at implement"),
    pytest.param(clean(commitCount=3, taggedCount=2), untagged(2, 3), id="an untagged commit stops at implement"),
    pytest.param(clean(commitCount=3, taggedCount=4), None, id="more trailers than commits proceeds"),
    pytest.param(clean(commitCount=None), unusable("null/3"), id="a none commit count warns"),
    pytest.param(clean(commitCount=""), unusable("/3"), id="an empty commit count warns"),
    pytest.param(clean(commitCount="three"), unusable("three/3"), id="a word commit count warns"),
    pytest.param(clean(commitCount=1.5), unusable("1.5/3"), id="a fractional commit count warns"),
    pytest.param(clean(taggedCount=None), unusable("3/null"), id="a none tagged count warns"),
    pytest.param(clean(taggedCount=math.nan), unusable("3/NaN"), id="a nan tagged count warns"),
    pytest.param(clean(taggedCount=True), unusable("3/true"), id="a true tagged count warns"),
    pytest.param(clean(commitCount=True), unusable("true/3"), id="a true commit count warns"),
    pytest.param(clean(commitCount="1_0"), unusable("1_0/3"), id="an underscore commit count warns"),
    pytest.param(clean(taggedCount=[]), unusable("3/[]"), id="a list tagged count warns"),
    pytest.param({"commitCount": None, "taggedCount": True}, unusable("null/true"), id="the warning names both raw values js style"),
    pytest.param(None, unusable("null/null"), id="no review warns"),
    pytest.param({}, unusable("null/null"), id="an empty review warns"),
    pytest.param({"porcelain": ""}, unusable("null/null"), id="a review with neither spelling warns"),
    pytest.param("x", unusable("null/null"), id="a text review warns"),
    pytest.param(["x"], unusable("null/null"), id="a list review warns"),
    pytest.param(7, unusable("null/null"), id="a number review warns"),
    pytest.param(clean(commitCount="3", taggedCount="3"), None, id="numeric text counts proceed"),
    pytest.param(clean(commitCount="3", taggedCount="2"), untagged(2, 3), id="numeric text counts render without a float tail"),
    pytest.param(clean(commitCount="0", taggedCount="0"), NO_COMMITS, id="a zero from numeric text stops at implement"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 3}, None, id="snake case counts proceed"),
    pytest.param({"porcelain": "", "commit_count": 0, "tagged_count": 0}, NO_COMMITS, id="snake case zero commits stop at implement"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 2}, untagged(2, 3), id="snake case untagged commits stop"),
    pytest.param(clean(commitCount=3.0, taggedCount=2), untagged(2, 3), id="a whole float count is usable and renders without a tail"),
    pytest.param(clean(commitCount=-0.0, taggedCount=0), NO_COMMITS, id="negative zero is zero commits"),
    pytest.param(clean(commitCount=math.inf), unusable("inf/3"), id="an infinite count warns as inf"),
    pytest.param(clean(commitCount=False), unusable("false/3"), id="a false commit count warns as false"),
    pytest.param({"porcelain": "", "commit_count": 3, "commitCount": 0, "tagged_count": 3}, None,
                 id="the snake case count wins when both spellings are present"),
])
def test_review_gate(review, verdict):
    assert review_gate(review, BRANCH, BASE) == verdict


@pytest.mark.parametrize("value, answer", [
    pytest.param("a1b2c3d4", True, id="mixed hex is a plan hash"),
    pytest.param("00000000", True, id="zeros are a plan hash"),
    pytest.param("ffffffff", True, id="fs are a plan hash"),
    pytest.param("01234567", True, id="digits are a plan hash"),
    pytest.param("A1B2C3D4", False, id="upper case is not a plan hash"),
    pytest.param("a1b2c3d", False, id="seven characters are not a plan hash"),
    pytest.param("a1b2c3d4e", False, id="nine characters are not a plan hash"),
    pytest.param("a1b2c3g4", False, id="a non hex letter is not a plan hash"),
    pytest.param("", False, id="empty text is not a plan hash"),
    pytest.param("  a1b2c3d4", False, id="leading spaces are not a plan hash"),
    pytest.param("a1b2c3d4 ", False, id="a trailing space is not a plan hash"),
    pytest.param(None, False, id="none is not a plan hash"),
    pytest.param(12345678, False, id="a number is not a plan hash"),
    pytest.param(b"a1b2c3d4", False, id="bytes are not a plan hash"),
    pytest.param(["a1b2c3d4"], False, id="a list is not a plan hash"),
    pytest.param("a1b2c3d4\n", False, id="a trailing newline is not a plan hash"),
])
def test_is_plan_hash(value, answer):
    assert is_plan_hash(value) is answer


@pytest.mark.parametrize("recorded, reported, warning", [
    pytest.param("a1b2c3d4", "a1b2c3d4", None, id="matching hashes report no drift"),
    pytest.param("a1b2c3d4", "ffffffff", drift("a1b2c3d4", "ffffffff"), id="a differing reported hash is a warning text"),
    pytest.param(None, "a1b2c3d4", None, id="no recorded hash claims no drift"),
    pytest.param("a1b2c3d4", None, None, id="no reported hash claims no drift"),
    pytest.param("a1b2c3d4", "", None, id="an empty reported hash claims no drift"),
    pytest.param("not-a-hash", "a1b2c3d4", None, id="a malformed recorded hash claims no drift"),
    pytest.param("a1b2c3d4", "A1B2C3D4", None, id="an upper case reported hash claims no drift"),
    pytest.param(None, None, None, id="two missing hashes claim no drift"),
    pytest.param(12345678, "a1b2c3d4", None, id="a number recorded hash claims no drift"),
])
def test_plan_hash_mismatch(recorded, reported, warning):
    assert plan_hash_mismatch(recorded, reported) == warning


@pytest.mark.parametrize("recorded, reported, verdict", [
    pytest.param("a1b2c3d4", "a1b2c3d4", None, id="matching hashes pass"),
    pytest.param(None, "a1b2c3d4", None, id="a missing recorded hash passes"),
    pytest.param("a1b2c3d4", "ffffffff", {"warn": drift("a1b2c3d4", "ffffffff")}, id="a drift is a warning never a block"),
])
def test_plan_hash_gate(recorded, reported, verdict):
    assert plan_hash_gate(recorded, reported) == verdict


@pytest.mark.parametrize("docs_commit, review, verdict", [
    pytest.param({"plan_hash": "aaaaaaaa", "backfilled": 0}, {"plan_hash": "aaaaaaaa"}, None, id="the review agrees with the record"),
    pytest.param({"plan_hash": "aaaaaaaa", "backfilled": 0}, {"plan_hash": "bbbbbbbb"}, {"warn": drift("aaaaaaaa", "bbbbbbbb")},
                 id="the review differs from the record"),
    pytest.param(None, None, None, id="two missing results pass"),
    pytest.param({"plan_hash": "a1b2c3d4"}, {"plan_hash": "ffffffff", "porcelain": ""}, {"warn": drift("a1b2c3d4", "ffffffff")},
                 id="a differing review hash warns and never blocks"),
    pytest.param(None, {"plan_hash": "a1b2c3d4"}, None, id="a none docs commit passes"),
    pytest.param({}, {"plan_hash": "a1b2c3d4"}, None, id="an empty docs commit passes"),
    pytest.param("docs_commit", {"plan_hash": "a1b2c3d4"}, None, id="a text docs commit passes"),
    pytest.param(7, {"plan_hash": "a1b2c3d4"}, None, id="a number docs commit passes"),
    pytest.param([{"plan_hash": "a1b2c3d4"}], {"plan_hash": "a1b2c3d4"}, None, id="a list docs commit passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, None, None, id="a none review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, {}, None, id="an empty review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, "docs_commit", None, id="a text review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, 7, None, id="a number review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, [{"plan_hash": "a1b2c3d4"}], None, id="a list review passes"),
    pytest.param({"plan_hash": "c6864f95"}, {"porcelain": "", "commitCount": 5, "taggedCount": 5, "plan_hash": "dfcfe3a2"},
                 {"warn": drift("c6864f95", "dfcfe3a2")}, id="a live file hash reported by the review warns"),
])
def test_plan_hash_gate_adapter(docs_commit, review, verdict):
    assert plan_hash_gate_adapter(docs_commit, review) == verdict


def test_the_plan_hash_adapter_passes_with_no_arguments():
    assert plan_hash_gate_adapter() is None


def test_the_plan_hash_adapter_is_named_by_its_module_and_qualname():
    assert plan_hash_gate_adapter.__module__ == "unlit.modules.workflow.application.logic.gates"
    assert plan_hash_gate_adapter.__qualname__ == "plan_hash_gate_adapter"


def test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed():
    review = {"porcelain": "", "commitCount": 5, "taggedCount": 5, "unresolved_blockers": [], "plan_hash": "c6864f95"}
    assert review_blockers_gate(review) is None
    assert review_gate(review, "a4", "main") is None
    assert plan_hash_gate_adapter({"plan_hash": "c6864f95"}, review) is None
    assert review_gate({"porcelain": "", "commitCount": 5, "taggedCount": 5, "plan_hash": "dfcfe3a2"}, "a4", "main") is None


@pytest.mark.parametrize("result, verdict", [
    pytest.param(None, None, id="no result passes"),
    pytest.param({}, None, id="a result without a preserved ref passes"),
    pytest.param({"preserved_ref": ""}, None, id="an empty preserved ref passes"),
    pytest.param({"preserved_ref": None}, None, id="a none preserved ref passes"),
    pytest.param("refs/x", None, id="a result that is not a mapping passes"),
    pytest.param({"preserved_ref": "refs/preserved/task-42"},
                 {"warn": "branch held only commits of an older plan; preserved at refs/preserved/task-42 and recreated from the base"},
                 id="a preserved ref is named in a warning"),
])
def test_stale_branch_gate(result, verdict):
    assert stale_branch_gate(result) == verdict


CLEAN_REVIEW = {
    "findings": [],
    "unresolved_blockers": [],
    "fix_summary": "nothing to fix",
    "porcelain": "",
    "commit_count": 2,
    "tagged_count": 2,
    "plan_hash": "a1b2c3d4",
}
CRITIC_SUMMARY = (
    "the spec pins the blocked value and the two detail fallbacks, and both "
    "validation phases share this gate."
)


def implement(blocked: object, blocked_reason: object = None) -> dict[str, object]:
    return {
        "blocked": blocked,
        "blocked_reason": blocked_reason,
        "resumed": False,
        "plan_hash": "a1b2c3d4",
        "report": "stopped before writing any code; see blocked_reason",
    }


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"passed": True, "verified": [], "detail": ""}, None, id="a green suite passes"),
    pytest.param({"passed": False, "verified": [], "detail": "verification failed: uv run pytest — 1 failed"},
                 {"blocked": "verification", "detail": "verification failed: uv run pytest — 1 failed"},
                 id="a red suite blocks with its detail"),
    pytest.param({"passed": "yes", "verified": [], "detail": ""},
                 {"blocked": "verification",
                  "detail": "the verification suite did not pass and reported no detail "
                            '(result: {"passed":"yes","verified":[],"detail":""})'},
                 id="a truthy stand-in for passed blocks with the result as json"),
    pytest.param(None,
                 {"blocked": "verification",
                  "detail": "no verification result to judge: the verify step returned null instead of a result mapping, "
                            "so nothing established that this subtask's tests are green."},
                 id="no result blocks"),
    pytest.param({"passed": False, "detail": "  red  "}, {"blocked": "verification", "detail": "red"}, id="the detail is stripped"),
    pytest.param(["x"],
                 {"blocked": "verification",
                  "detail": 'no verification result to judge: the verify step returned ["x"] instead of a result mapping, '
                            "so nothing established that this subtask's tests are green."},
                 id="a list result blocks rendered as json"),
])
def test_verification_passed_gate(result, verdict):
    assert verification_passed_gate(result) == verdict


NO_REASON = {"blocked": "implement", "detail": "the coder reported blocked: true but gave no reason"}


def not_an_implement_result(text: str) -> dict[str, str]:
    return {
        "blocked": "implement",
        "detail": f"no implement result to judge: the implement phase returned {text} instead of a result mapping, "
        "so nothing established that the coder finished its work.",
    }


@pytest.mark.parametrize("result, verdict", [
    pytest.param(implement(False), None, id="a coder that was not blocked passes"),
    pytest.param(implement(True, "the baseline suite was already red: 3 failed"),
                 {"blocked": "implement", "detail": "the baseline suite was already red: 3 failed"},
                 id="a blocked coder stops with its reason"),
    pytest.param(implement(True, "  plan hash unavailable \n"), {"blocked": "implement", "detail": "plan hash unavailable"},
                 id="the reason is stripped"),
    pytest.param(implement(True, None), NO_REASON, id="a none reason still blocks"),
    pytest.param(implement(True, ""), NO_REASON, id="an empty reason still blocks"),
    pytest.param(implement(True, "   "), NO_REASON, id="a blank reason still blocks"),
    pytest.param(implement(True, "\n\t "), NO_REASON, id="a whitespace reason still blocks"),
    pytest.param({"blocked": True}, NO_REASON, id="an absent reason still blocks"),
    pytest.param(implement("true", "ignored"), None, id="the text true is not blocked"),
    pytest.param(implement(1, "ignored"), None, id="one is not blocked"),
    pytest.param(implement("yes", "ignored"), None, id="the text yes is not blocked"),
    pytest.param(implement(["x"], "ignored"), None, id="a list is not blocked"),
    pytest.param(implement(False, "was blocked earlier"), None, id="a reason without blocked is ignored"),
    pytest.param(None, not_an_implement_result("null"), id="no result blocks"),
    pytest.param("blocked", not_an_implement_result("blocked"), id="a text result blocks"),
    pytest.param(["blocked"], not_an_implement_result('["blocked"]'), id="a list result blocks"),
    pytest.param(7, not_an_implement_result("7"), id="a number result blocks"),
    pytest.param(True, not_an_implement_result("true"), id="a true result blocks"),
])
def test_implement_blocked_gate(result, verdict):
    assert implement_blocked_gate(result) == verdict


NO_VALIDATOR = {"blocked": "validation", "detail": "the validator returned nothing"}
UNRESOLVABLE = {"blocked": "validation", "detail": "spec has unresolvable blockers"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"blockers": False, "reason": None, "summary": CRITIC_SUMMARY}, None, id="no blockers lets the run continue"),
    pytest.param({"blockers": True, "reason": "the spec contradicts section 4 of the design", "summary": CRITIC_SUMMARY},
                 {"blocked": "validation", "detail": "the spec contradicts section 4 of the design"},
                 id="blockers stop with the critic's reason"),
    pytest.param({"blockers": True, "reason": None}, UNRESOLVABLE, id="a none reason falls back"),
    pytest.param({"blockers": True, "reason": ""}, UNRESOLVABLE, id="an empty reason falls back"),
    pytest.param({"blockers": True, "reason": "   "}, UNRESOLVABLE, id="a blank reason falls back"),
    pytest.param({"blockers": True, "reason": "\n\t "}, UNRESOLVABLE, id="a whitespace reason falls back"),
    pytest.param({"blockers": True, "reason": False}, UNRESOLVABLE, id="a false reason falls back"),
    pytest.param({"blockers": True, "reason": 0}, UNRESOLVABLE, id="a zero reason falls back"),
    pytest.param({"blockers": True}, UNRESOLVABLE, id="an absent reason falls back"),
    pytest.param(None, NO_VALIDATOR, id="a dead validator blocks"),
    pytest.param("blockers", NO_VALIDATOR, id="a text result is a dead validator"),
    pytest.param(["blockers"], NO_VALIDATOR, id="a list result is a dead validator"),
    pytest.param(7, NO_VALIDATOR, id="a number result is a dead validator"),
    pytest.param(0, NO_VALIDATOR, id="a zero result is a dead validator"),
    pytest.param(True, NO_VALIDATOR, id="a true result is a dead validator"),
    pytest.param(object(), NO_VALIDATOR, id="an object result is a dead validator"),
    pytest.param({"blockers": 1, "reason": None}, UNRESOLVABLE, id="one as blockers blocks"),
    pytest.param({"blockers": "yes", "reason": None}, UNRESOLVABLE, id="the text yes as blockers blocks"),
    pytest.param({"blockers": ["one"], "reason": None}, UNRESOLVABLE, id="a list as blockers blocks"),
    pytest.param({"blockers": {"a": 1}, "reason": None}, UNRESOLVABLE, id="a dict as blockers blocks"),
    pytest.param({"blockers": 0.5, "reason": None}, UNRESOLVABLE, id="a fraction as blockers blocks"),
    pytest.param({"blockers": -1, "reason": None}, UNRESOLVABLE, id="a negative as blockers blocks"),
    pytest.param({"blockers": False, "reason": "ignored"}, None, id="false blockers pass"),
    pytest.param({"blockers": 0, "reason": "ignored"}, None, id="zero blockers pass"),
    pytest.param({"blockers": "", "reason": "ignored"}, None, id="empty text blockers pass"),
    pytest.param({"blockers": None, "reason": "ignored"}, None, id="none blockers pass"),
    pytest.param({"blockers": [], "reason": "ignored"}, None, id="an empty list of blockers passes"),
    pytest.param({"blockers": {}, "reason": "ignored"}, None, id="an empty dict of blockers passes"),
    pytest.param({"summary": CRITIC_SUMMARY}, None, id="a missing blockers key passes"),
    pytest.param({"blockers": True, "reason": {"missing": ["step 4"]}}, {"blocked": "validation", "detail": '{"missing":["step 4"]}'},
                 id="a dict reason is rendered as json"),
    pytest.param({"blockers": True, "reason": True}, {"blocked": "validation", "detail": "true"}, id="a true reason is rendered as json"),
])
def test_critic_blockers_gate(result, verdict):
    assert critic_blockers_gate(result) == verdict


NO_REVIEW = {"blocked": "review", "detail": "the review stage returned nothing"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"unresolved_blockers": []}, None, id="no unresolved blockers passes"),
    pytest.param({"unresolved_blockers": ["tests assert the mock", "no error path"]},
                 {"blocked": "review", "detail": "review left 2 unresolved blocker(s): tests assert the mock; no error path"},
                 id="unresolved blockers block and are named"),
    pytest.param(None, NO_REVIEW, id="a dead reviewer blocks"),
    pytest.param(["x"], NO_REVIEW, id="a list result is a dead reviewer"),
    pytest.param("x", NO_REVIEW, id="a text result is a dead reviewer"),
    pytest.param(7, NO_REVIEW, id="a number result is a dead reviewer"),
    pytest.param(True, NO_REVIEW, id="a true result is a dead reviewer"),
    pytest.param({}, None, id="a review without the key passes"),
    pytest.param({"unresolved_blockers": None}, None, id="a none list passes"),
    pytest.param({"findings": ["x"]}, None, id="findings never gate"),
    pytest.param({"unresolved_blockers": ["x"]}, {"blocked": "review", "detail": "review left 1 unresolved blocker(s): x"},
                 id="a single blocker is counted and named"),
    pytest.param({"unresolved_blockers": [1, {"a": 1}, True, None]},
                 {"blocked": "review", "detail": 'review left 4 unresolved blocker(s): 1; {"a":1}; true; null'},
                 id="non-string blockers are rendered as json, like the critic's reason"),
])
def test_review_blockers_gate(result, verdict):
    assert review_blockers_gate(result) == verdict


@pytest.mark.parametrize("malformed, rendered", [
    pytest.param(5, "5", id="a number is one blocker"),
    pytest.param(True, "true", id="true is one blocker"),
    pytest.param(2.5, "2.5", id="a float is one blocker"),
])
def test_an_unresolved_blockers_value_with_no_iteration_is_judged_as_one_blocker(malformed, rendered):
    assert review_blockers_gate({"unresolved_blockers": malformed}) == {
        "blocked": "review", "detail": f"review left 1 unresolved blocker(s): {rendered}"}


@pytest.mark.parametrize("dumped, verdict", [
    pytest.param(ReviewResult(**CLEAN_REVIEW).model_dump(by_alias=True), None, id="a clean review dumped by alias passes"),
    pytest.param(ReviewResult(**CLEAN_REVIEW).model_dump(), None, id="a clean review dumped plain passes"),
    pytest.param(ReviewResult(**{**CLEAN_REVIEW, "commit_count": 0}).model_dump(by_alias=True),
                 {"blocked": "implement",
                  "detail": "branch m2/task-x has no commits on top of master — implementation produced nothing to ship."},
                 id="a dumped review with no commits stops at implement"),
])
def test_a_dumped_review_result_is_judged_by_the_review_gate(dumped, verdict):
    assert review_gate(dumped, "m2/task-x", "master") == verdict


@pytest.mark.parametrize("dumped, verdict", [
    pytest.param(ExploreResult(refused=False, reason=None, summary=REAL_SUMMARY,
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(by_alias=True),
                 None, id="a real explore result dumped by alias passes"),
    pytest.param(ExploreResult(refused=True, reason="refused to explore", summary="",
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(by_alias=True),
                 {"detail": SHORT + '""'}, id="an empty summary the model allowed is stopped by the gate"),
    pytest.param(ExploreResult(refused=False, reason=None, summary=REAL_SUMMARY,
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(),
                 None, id="a real explore result dumped plain passes"),
])
def test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate(dumped, verdict):
    assert exploration_output_gate(dumped, None) == verdict


NO_FEEDBACK = {"blocked": "step", "detail": "the step answered ok: false and gave no feedback"}
NOTHING = {"blocked": "step", "detail": "the step returned nothing"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"ok": True, "feedback": "consider a smaller diff"}, None, id="ok with advice passes"),
    pytest.param({"ok": True, "feedback": ""}, None, id="ok with no advice passes"),
    pytest.param({"ok": True}, None, id="ok with feedback missing passes"),
    pytest.param(MappingProxyType({"ok": True, "feedback": ""}), None, id="a read-only mapping passes"),
    pytest.param({"ok": False, "feedback": "  add a test for the empty list\n"},
                 {"blocked": "step", "detail": "add a test for the empty list"}, id="not ok gives the stripped feedback"),
    pytest.param({"feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok missing"),
    pytest.param({"ok": 1, "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is 1"),
    pytest.param({"ok": "true", "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is the string true"),
    pytest.param({"ok": None, "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is None"),
    pytest.param({"ok": False, "feedback": 0}, {"blocked": "step", "detail": "0"}, id="feedback a falsy non-string"),
    pytest.param({"ok": False}, NO_FEEDBACK, id="feedback missing"),
    pytest.param({"ok": False, "feedback": None}, NO_FEEDBACK, id="feedback None"),
    pytest.param({"ok": False, "feedback": ""}, NO_FEEDBACK, id="feedback empty"),
    pytest.param({"ok": False, "feedback": " \n\t"}, NO_FEEDBACK, id="feedback whitespace only"),
    pytest.param(None, NOTHING, id="None"),
    pytest.param([{"ok": True}], NOTHING, id="a list"),
    pytest.param("ok", NOTHING, id="a string"),
])
def test_step_ok_gate(result, verdict):
    assert step_ok_gate(result) == verdict


def unusable_count(text: str) -> dict[str, str]:
    return {"warn": f"review did not report a usable commit count ({text})"}


@pytest.mark.parametrize("review, verdict", [
    pytest.param({"porcelain": " M src/a.js", "commit_count": 3}, dirty("M src/a.js"), id="a dirty tree stops with its evidence"),
    pytest.param({"porcelain": "?? new.js", "commit_count": 0}, dirty("?? new.js"), id="the dirty tree is judged before the count"),
    pytest.param({"porcelain": "?? new.js"}, dirty("?? new.js"), id="the dirty tree is judged with no count at all"),
    pytest.param({"porcelain": "", "commit_count": None}, unusable_count("null"), id="a none count warns"),
    pytest.param({"porcelain": ""}, unusable_count("null"), id="a missing count warns"),
    pytest.param({"porcelain": "", "commit_count": "x"}, unusable_count("x"), id="a word count warns"),
    pytest.param({"porcelain": "", "commit_count": 2.5}, unusable_count("2.5"), id="a fractional count warns"),
    pytest.param({"porcelain": "", "commit_count": True}, unusable_count("true"), id="a true count warns"),
    pytest.param({"porcelain": "", "commit_count": math.nan}, unusable_count("NaN"), id="a nan count warns"),
    pytest.param({"porcelain": "", "commit_count": 0}, NO_COMMITS, id="zero commits stop at implement"),
    pytest.param({"porcelain": "", "commit_count": "0"}, NO_COMMITS, id="a zero from numeric text stops at implement"),
    pytest.param({"porcelain": "", "commit_count": 0.0}, NO_COMMITS, id="a whole float zero stops at implement"),
    pytest.param({"porcelain": "", "commitCount": 0}, NO_COMMITS, id="the camel case count is read too"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 0}, None, id="untagged commits pass"),
    pytest.param({"porcelain": "", "commit_count": 3}, None, id="no tagged count passes"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": "x"}, None, id="an unusable tagged count passes"),
    pytest.param({"porcelain": "", "commit_count": "3"}, None, id="numeric text passes"),
    pytest.param({"porcelain": "", "commit_count": 3, "commitCount": 0}, None, id="the snake case count wins"),
    pytest.param(None, unusable_count("null"), id="no review warns"),
    pytest.param("x", unusable_count("null"), id="a text review warns"),
    pytest.param(["x"], unusable_count("null"), id="a list review warns"),
    pytest.param(MappingProxyType({"porcelain": "", "commit_count": 1}), None, id="a read-only mapping is read"),
])
def test_review_commits_gate(review, verdict):
    assert review_commits_gate(review, BRANCH, BASE) == verdict


@pytest.mark.parametrize("review", [
    pytest.param({"porcelain": " M src/a.js", "commit_count": 3, "tagged_count": 3}, id="a dirty tree"),
    pytest.param({"porcelain": "?? new.js", "commit_count": 0, "tagged_count": 0}, id="a dirty tree with no commits"),
    pytest.param({"porcelain": "", "commit_count": 0, "tagged_count": 0}, id="no commits"),
    pytest.param({"porcelain": "", "commitCount": "0", "taggedCount": "0"}, id="no commits as camel case text"),
])
def test_review_commits_and_review_agree_on_a_dirty_tree_and_on_no_commits(review):
    verdict = review_gate(review, BRANCH, BASE)

    assert review_commits_gate(review, BRANCH, BASE) == verdict
    assert verdict is not None and "blocked" in verdict


NOTE = {"description": "Output: note notes/e1.md"}
NOTE_WARN = {"warn": "note card: no commit, note at notes/e1.md"}
NOTE_MISSING = {"blocked": "implement", "detail": "the card declares a note at notes/e1.md, but it is missing or empty"}
NOTE_TRACKED = {
    "blocked": "implement",
    "detail": "the card declares a note at notes/e1.md, but git tracks it: a note must be the card's own output",
}
NO_COMMIT_REVIEW = {"porcelain": "", "commit_count": 0, "tagged_count": 0}
OMITTED = object()


def note_of(size: object, tracked: object = False) -> dict[str, object]:
    return {"path": "notes/e1.md", "size": size, "tracked": tracked}


def both(verdict: dict[str, str] | None) -> dict[str, dict[str, str] | None]:
    return {"review_gate": verdict, "review_commits_gate": verdict}


@pytest.mark.parametrize("gate", [
    pytest.param(review_gate, id="review_gate"),
    pytest.param(review_commits_gate, id="review_commits_gate"),
])
@pytest.mark.parametrize("review, card_details, note_file, verdicts", [
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(120), both(NOTE_WARN), id="note_present_no_commit_clean"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(120, True), both(NOTE_TRACKED), id="a_note_git_tracks_blocks"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(120, None), both(NOTE_MISSING), id="a_note_git_could_not_tell_blocks"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, {"path": "notes/e1.md", "size": 120}, both(NOTE_MISSING),
                 id="a_note_file_with_no_tracked_blocks"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(None), both(NOTE_MISSING), id="note_declared_but_missing"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(0), both(NOTE_MISSING), id="note_declared_but_empty"),
    pytest.param({"porcelain": "?? notes/e1.md", "commit_count": 0, "tagged_count": 0}, NOTE, note_of(120),
                 both(dirty("?? notes/e1.md")), id="note_dirty_tree"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 2}, NOTE, note_of(120),
                 {"review_gate": untagged(2, 3), "review_commits_gate": None}, id="note_with_untagged_commits"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 3}, NOTE, note_of(120), both(None),
                 id="note_with_tagged_commits_proceeds"),
    pytest.param(NO_COMMIT_REVIEW, {"description": "no note here"}, note_of(120), both(NO_COMMITS), id="plain_card_no_commit"),
    pytest.param(NO_COMMIT_REVIEW, None, note_of(120), both(NO_COMMITS), id="no_card_details_no_commit"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, OMITTED, both(NOTE_MISSING), id="note_file_omitted"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(True), both(NOTE_MISSING), id="a_true_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of("120"), both(NOTE_MISSING), id="a_text_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(math.nan), both(NOTE_MISSING), id="a_nan_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(math.inf), both(NOTE_MISSING), id="an_infinite_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(-5), both(NOTE_MISSING), id="a_negative_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, {"path": "notes/e1.md"}, both(NOTE_MISSING), id="a_note_file_with_no_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, 120, both(NOTE_MISSING), id="a_note_file_that_is_not_a_mapping"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(0.5), both(NOTE_WARN), id="a_fractional_size_is_present"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(10**400), both(NOTE_WARN), id="a_huge_int_size_is_present"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, {"path": "elsewhere.md", "size": 120, "tracked": False}, both(NOTE_WARN),
                 id="the_texts_name_the_declared_path"),
    pytest.param({"porcelain": "", "commit_count": None, "tagged_count": 0}, NOTE, note_of(120),
                 {"review_gate": unusable("null/0"), "review_commits_gate": unusable_count("null")},
                 id="unusable_count_with_a_note_still_warns"),
])
def test_the_note_rule_in_both_review_gates(gate, review, card_details, note_file, verdicts):
    extra = {} if note_file is OMITTED else {"note_file": note_file}

    assert gate(review, BRANCH, BASE, card_details=card_details, **extra) == verdicts[gate.__name__]
