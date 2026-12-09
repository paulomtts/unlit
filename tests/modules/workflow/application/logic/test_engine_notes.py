import pytest

from unlit.modules.workflow.application.logic.engine_notes import NOTES, NOTES_HEADING, NOTES_LEAD, engine_notes
from unlit.modules.workflow.application.logic.flow_rules import ABSENT_NOTES
from unlit.modules.workflow.domain.errors import EngineError

HEAD = ("## Engine notes\n\nThe engine that runs you adds these. Where they differ from the instructions above, these "
        "win.\n\n")
ONE_SHOT = ("You run headless and one-shot: the process exits the moment your turn ends. Run every command to completion "
            "in the foreground, however long it takes; if a command outlasts your shell tool's default timeout, raise the "
            "timeout rather than backgrounding it. Never background a command and end your turn to wait for a "
            "notification: none ever comes, the process dies without writing the result file, and the step is lost.")
NO_PLAN = ("This flow has no plan, so this brief has no `## plan_path` section: work from the sections it has. A "
           "`## plan_hash` section this brief has is the hash of the spec; use it as you would a plan's.")
NO_SPEC = ("This flow has no spec, so this brief has no `## spec_path` section: work from the card and the sections this "
           "brief has.")
EVERY = ("one_shot, no_commit, writes_spec, writes_plan, trailer, answer_explore, answer_spec, answer_plan, answer_critic, "
         "answer_implement, review_facts_tagged, review_facts, fix_rules, no_explore, no_spec, no_plan, no_plan_hash")
COMPOSED = {"one_shot", "no_commit", "writes_spec", "writes_plan", "trailer", "answer_explore", "answer_spec",
            "answer_plan", "answer_critic", "answer_implement", "review_facts_tagged", "review_facts", "fix_rules"}
STATUS = "`git status --porcelain`"
COUNT = "`git rev-list --count <base>..HEAD`"
TAGGED = '`PLAN_HASH=<hash>; git log <base>..HEAD --format=%B | grep -c "^Plan-Hash: $PLAN_HASH"`'
BASE = "the value of this brief's `## base_branch` section"


def outcome(notes):
    try:
        return engine_notes(notes)
    except EngineError as error:
        return ("raised", error.reason, error.phase)


@pytest.mark.parametrize("notes, then", [
    pytest.param((), None, id="no note is no section"),
    pytest.param(("one_shot",), HEAD + "- " + ONE_SHOT, id="one note is the heading, the lead and one bullet"),
    pytest.param(("no_plan", "no_spec"), HEAD + "- " + NO_PLAN + "\n- " + NO_SPEC, id="the notes in the order given"),
    pytest.param(("one_shot", "nonsense"), ("raised", "names no engine note: 'nonsense'; the notes are: " + EVERY, None),
                 id="an unknown name raises naming it and every note"),
])
def test_engine_notes(notes, then):
    assert outcome(notes) == then


def test_the_heading_and_the_lead_are_fixed():
    assert (NOTES_HEADING, NOTES_LEAD) == (
        "## Engine notes", "The engine that runs you adds these. Where they differ from the instructions above, these win.")


def test_every_note_compose_flow_can_set_has_a_text():
    assert set(NOTES) == set(ABSENT_NOTES.values()) | COMPOSED
    assert [name for name, text in NOTES.items() if not text.strip() or "\n" in text] == []


def test_the_notes_quote_the_bundles_where_they_must():
    tagged, plain = NOTES["review_facts_tagged"], NOTES["review_facts"]
    assert [command in tagged for command in (STATUS, COUNT, TAGGED)] == [True, True, True]
    assert [command in plain for command in (STATUS, COUNT, TAGGED)] == [True, True, False]
    assert (BASE in tagged, BASE in plain) == (True, True)
    assert "the value of its `## plan_hash` section" in tagged
