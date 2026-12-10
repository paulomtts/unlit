"""Every test of `workflow`'s integration tier starts in an empty sandbox, and the locks `wired(busy=...)` held are let
go when it ends."""
from collections.abc import Iterator

import pytest

from tests.fakes.edges import fresh_sandbox
from tests.modules.workflow.application.wired import released


@pytest.fixture(autouse=True)
def _empty_sandbox() -> Iterator[None]:
    fresh_sandbox()
    yield
    released()
