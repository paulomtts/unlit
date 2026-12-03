"""Unit: the environment a verification command's child is given."""

import pytest

from unlit.modules.workflow.domain.child_environment import CARD_ID_ENV, RUN_ID_ENV, ChildEnvironment

CLEAN = {"PATH": "/usr/bin", "UNLIT_TEST_SENTINEL": "kept"}
STALE = {**CLEAN, "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"}
BOTH = {"UNLIT_RUN_ID": "r-1", "UNLIT_CARD_ID": "c-1"}


@pytest.mark.parametrize("parent, overlay, child", [
    pytest.param(CLEAN, BOTH, {**CLEAN, **BOTH}, id="both ids are overlaid and every other key is kept"),
    pytest.param(STALE, BOTH, {**CLEAN, **BOTH}, id="the overlay replaces stale inherited ids"),
    pytest.param(STALE, None, CLEAN, id="no overlay never leaks an inherited id"),
    pytest.param(STALE, {"UNLIT_CARD_ID": "c-1"}, {**CLEAN, "UNLIT_CARD_ID": "c-1"},
                 id="one overlaid id still drops the other inherited one"),
    pytest.param({}, None, {}, id="an empty parent and no overlay give an empty child"),
    pytest.param({}, BOTH, BOTH, id="an empty parent gives only the overlay"),
    pytest.param(CLEAN, {"EXTRA": "x"}, {**CLEAN, "EXTRA": "x"}, id="an overlay key other than the ids is applied"),
    pytest.param(CLEAN, {}, CLEAN, id="an empty overlay changes nothing"),
])
def test_child_environment(parent, overlay, child):
    assert ChildEnvironment(parent).with_overlay(overlay) == child


def test_child_environment_leaves_its_inputs_alone():
    parent = dict(STALE)
    overlay = {"UNLIT_CARD_ID": "c-1"}
    environment = ChildEnvironment(parent)
    child = environment.with_overlay(overlay)
    assert (parent, overlay, child is parent) == (
        {"PATH": "/usr/bin", "UNLIT_TEST_SENTINEL": "kept", "UNLIT_RUN_ID": "stale", "UNLIT_CARD_ID": "stale"},
        {"UNLIT_CARD_ID": "c-1"},
        False,
    )
    child["PATH"] = "changed"
    parent["PATH"] = "changed too"
    bare = environment.with_overlay(None)
    assert overlay == {"UNLIT_CARD_ID": "c-1"}
    assert bare == CLEAN


def test_the_id_variables_speak_as_unlit():
    assert (RUN_ID_ENV, CARD_ID_ENV) == ("UNLIT_RUN_ID", "UNLIT_CARD_ID")
