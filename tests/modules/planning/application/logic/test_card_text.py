from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.card_text import card_text


def test_a_subtask_s_text_stands_alone():
    given = proposal(milestone(), story("s"),
                     subtask("a1", "s", files=("unlit/a.py", "tests/test_a.py"), spec_refs=("V2", "V3")))

    assert card_text(given, given.card("a1")) == (
        "The subtask a1.\n"
        "\n"
        "Kind: behavior\n"
        "Files:\n"
        "unlit/a.py\n"
        "tests/test_a.py\n"
        "Est-Lines: 100\n"
        "Spec: docs/spec.md (V2, V3)\n"
        "\n"
        "Plan-Key: x/a1"
    )


def test_a_story_s_text_is_its_description_and_the_trailer():
    given = proposal(milestone(), story("s"), subtask("a1", "s"))

    assert card_text(given, given.card("s")) == "The story s.\n\nPlan-Key: x/s"
    assert card_text(given, given.card("m")) == "The milestone m.\n\nPlan-Key: x/m"


def test_a_subtask_without_spec_refs_or_fields_is_still_written():
    given = proposal(milestone(), story("s"), subtask("a1", "s", description="Do it.\n\n"),
                     subtask("a2", "s", description="", files=(), kind=None, est_lines=None))

    assert card_text(given, given.card("a1")) == (
        "Do it.\n\nKind: behavior\nFiles:\nunlit/a1.py\nEst-Lines: 100\nSpec: docs/spec.md\n\nPlan-Key: x/a1"
    )
    assert card_text(given, given.card("a2")) == "Kind: None\nFiles:\nEst-Lines: None\nSpec: docs/spec.md\n\nPlan-Key: x/a2"
