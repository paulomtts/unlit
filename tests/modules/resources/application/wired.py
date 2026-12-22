"""The resources use case over the real program, its host files in the sandbox."""
from tests.fakes.edges import wired_app
from unlit.bootstrap.app import App
from unlit.modules.resources.application.controller import ResourcesController


def wired(*, governed: bool = False) -> App:
    """The app `wired_app(governed=governed)` builds over new edge fakes."""
    return wired_app(governed=governed)


def controller(*, governed: bool = False) -> ResourcesController:
    """The resources controller of `wired(governed=governed)`."""
    return wired(governed=governed).resources
