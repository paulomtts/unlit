import pytest

from tests.modules.runs.builders import a_run
from unlit.modules.runs.application.logic.harness_override import with_harness_override
from unlit.modules.runs.domain.models import Run, RunConfig


def a_timed_run() -> Run:
    return a_run(config=RunConfig(harness_timeout=900.0, harness_timeouts={"implement": 3600.0}))


def test_no_override_keeps_the_run_itself():
    run = a_timed_run()
    assert with_harness_override(run, None) is run


@pytest.mark.parametrize("override, expected", [
    pytest.param((600.0, {}), (600.0, {}), id="default-only-clears-the-map"),
    pytest.param((None, {"plan": 120.0}), (None, {"plan": 120.0}), id="map-only-clears-the-default"),
    pytest.param((60.0, {"review": 90.0}), (60.0, {"review": 90.0}), id="both"),
])
def test_an_override_replaces_both_recorded_timeouts_wholesale(override, expected):
    run = a_timed_run()
    replaced = with_harness_override(run, override)
    assert (replaced.config.harness_timeout, replaced.config.harness_timeouts) == expected
    assert replaced.config.max_concurrent_stories == run.config.max_concurrent_stories
    assert (replaced.id, replaced.status) == (run.id, run.status)
    assert (run.config.harness_timeout, run.config.harness_timeouts) == (900.0, {"implement": 3600.0})


def test_the_override_map_is_copied():
    per_phase = {"plan": 120.0}
    replaced = with_harness_override(a_timed_run(), (None, per_phase))
    per_phase["plan"] = 1.0
    assert replaced.config.harness_timeouts == {"plan": 120.0}
