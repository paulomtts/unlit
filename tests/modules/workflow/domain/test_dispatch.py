import math
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT, Dispatch, HarnessAssignment, Verdict

RESULT = Path("/data/unlit/runs/r1/bf8e415b/explore.1/result.json")
BASE = {
    "harness": "claude",
    "model": "sonnet",
    "role": "explorer",
    "cwd": Path("/w/task-bf8e415b"),
    "prompt_path": Path("/data/unlit/runs/r1/bf8e415b/explore.1/prompt.txt"),
    "result_path": RESULT,
}


class SummaryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    ok: bool = True


@pytest.mark.parametrize("text, then", [
    pytest.param('{"summary": "explored the tree", "ok": true}',
                 Verdict("ok", result={"summary": "explored the tree", "ok": True}),
                 id="valid json the model accepts is ok with its json dump"),
    pytest.param("I could not produce JSON, sorry.",
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
                 id="text that is not json is schema_invalid"),
])
def test_of_result_text(text, then):
    assert Verdict.of_result_text(RESULT, text, SummaryResult) == then


def test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text():
    with pytest.raises(ValidationError) as refused:
        SummaryResult.model_validate({"ok": True})

    verdict = Verdict.of_result_text(RESULT, '{"ok": true}', SummaryResult)

    assert verdict == Verdict("schema_invalid", detail=str(refused.value))
    assert "summary" in verdict.detail


@pytest.mark.parametrize("fields", [
    pytest.param({**BASE, "harness": ""}, id="an empty harness"),
    pytest.param({**BASE, "model": ""}, id="an empty model"),
    pytest.param({**BASE, "role": ""}, id="an empty role"),
    pytest.param({**BASE, "timeout": 0}, id="a timeout of 0"),
    pytest.param({**BASE, "timeout": -1.0}, id="a negative timeout"),
    pytest.param({**BASE, "timeout": math.inf}, id="a timeout of inf"),
    pytest.param({**BASE, "timeout": math.nan}, id="a timeout of nan"),
    pytest.param({**BASE, "launcher": "direct"}, id="an unknown key"),
])
def test_the_dispatch_record_refuses(fields):
    with pytest.raises(ValidationError):
        Dispatch(**fields)


def test_the_dispatch_record_defaults_its_timeout():
    assert Dispatch(**BASE).timeout == DEFAULT_TIMEOUT == 1800.0


def test_the_dispatch_record_cannot_be_changed():
    record = Dispatch(**BASE)

    with pytest.raises(ValidationError):
        record.timeout = 90.0


@pytest.mark.parametrize("fields", [
    pytest.param({"harness": "", "model": "sonnet"}, id="an empty harness"),
    pytest.param({"harness": "claude", "model": ""}, id="an empty model"),
    pytest.param({"harness": "claude", "model": "sonnet", "role": "explorer"}, id="an unknown key"),
])
def test_a_harness_assignment_refuses_an_empty_name(fields):
    with pytest.raises(ValidationError):
        HarnessAssignment(**fields)
