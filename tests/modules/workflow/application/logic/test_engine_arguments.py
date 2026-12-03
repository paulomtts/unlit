import pytest

from unlit.modules.workflow.application.logic.engine_arguments import with_engine_value


def declaring(log_dir=None, card=None):
    raise AssertionError("with_engine_value must never call the step")


def undeclaring(card=None):
    raise AssertionError("with_engine_value must never call the step")


@pytest.mark.parametrize("fn, kwargs, value, then", [
    pytest.param(undeclaring, {"card": "c"}, "/a", {"card": "c"}, id="an undeclared name leaves the kwargs as they are"),
    pytest.param(undeclaring, {"card": "c", "log_dir": "/t"}, "/a", {"card": "c", "log_dir": "/t"},
                 id="an undeclared name leaves even its own key in place"),
    pytest.param(declaring, {"card": "c", "log_dir": "/t"}, "/a", {"card": "c", "log_dir": "/a"},
                 id="a declared name with a value replaces the key"),
    pytest.param(declaring, {"card": "c", "log_dir": "/t"}, None, {"card": "c"},
                 id="a declared name with no value drops the key"),
    pytest.param(declaring, {"card": "c"}, "/a", {"card": "c", "log_dir": "/a"},
                 id="a declared name absent from the kwargs is added"),
    pytest.param(declaring, {"card": "c"}, None, {"card": "c"}, id="a declared name absent and no value adds nothing"),
])
def test_with_engine_value(fn, kwargs, value, then):
    given = dict(kwargs)
    result = with_engine_value(fn, given, "log_dir", value)
    assert (result, given, result is given) == (then, kwargs, False)
