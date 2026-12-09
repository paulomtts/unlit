from unlit.modules.workflow.application.logic.bundled_workflows import CHECK_PHASES, TASK
from unlit.modules.workflow.application.logic.flow_rules import (
    ABSENT_NOTES,
    GATE_FALLBACKS,
    GATE_NEEDS,
    INPUT_FALLBACKS,
    INPUT_SOURCES,
    STEP_FALLBACKS,
    STEP_NEEDS,
    VERIFICATION_HOME,
)
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.registry_names import GATES
from unlit.modules.workflow.domain.declaration import WORK_STEPS

TABLE_NAMES = {table["name"] for table in (*TASK["phases"], *CHECK_PHASES)}
STEP_WORDS = {table["step"] for table in TASK["phases"] if "step" in table}


def test_every_need_is_a_work_step():
    assert STEP_NEEDS == {"validate_spec": "spec", "validate_plan": "plan"}
    assert all(WORK_STEPS.index(need) < WORK_STEPS.index(step) for step, need in STEP_NEEDS.items())


def test_every_name_in_the_rules_is_a_bundled_name():
    assert INPUT_SOURCES == {"explore": "explore", "spec_path": "spec", "plan_path": "plan", "plan_hash": "docs_commit",
                             "findings": "check"}
    assert INPUT_FALLBACKS == {"plan_path": ("spec_path",), "spec_path": ("card", "parent_story")}
    assert ABSENT_NOTES == {"explore": "no_explore", "spec_path": "no_spec", "plan_path": "no_plan",
                            "plan_hash": "no_plan_hash"}
    assert GATE_NEEDS == {"plan_hash": "docs_commit", "review": "docs_commit", "verification": "verify"}
    assert GATE_FALLBACKS == {"review": "review_commits"}
    assert VERIFICATION_HOME == "worktree"
    assert STEP_FALLBACKS == {"commit_documents": {"spec": "commit_plan", "plan": "commit_spec"}}
    fallbacks = {name for names in INPUT_FALLBACKS.values() for name in names}
    assert {*INPUT_SOURCES, *INPUT_FALLBACKS, *ABSENT_NOTES, *fallbacks} <= INPUT_NAMES
    assert {*INPUT_SOURCES.values(), *GATE_NEEDS.values(), VERIFICATION_HOME} <= TABLE_NAMES
    assert {*GATE_NEEDS, *GATE_FALLBACKS, *GATE_FALLBACKS.values()} <= set(GATES)
    assert set(GATE_FALLBACKS) <= set(GATE_NEEDS)
    assert set(ABSENT_NOTES) <= set(INPUT_SOURCES)
    assert set(STEP_FALLBACKS) <= STEP_WORDS
    assert all(set(words) <= set(WORK_STEPS) for words in STEP_FALLBACKS.values())
    assert {word for words in STEP_FALLBACKS.values() for word in words.values()} == {"commit_plan", "commit_spec"}
