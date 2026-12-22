"""The resources use case over the real program, its host files in the sandbox."""
from pathlib import Path

from tests.fakes.edges import DATA, SANDBOX, fake_edges, wired_app
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings
from unlit.modules.resources.application.controller import ResourcesController


def wired(*, governed: bool = False) -> App:
    """The app `wired_app(governed=governed)` builds over new edge fakes."""
    return wired_app(governed=governed)


def controller(*, governed: bool = False) -> ResourcesController:
    """The resources controller of `wired(governed=governed)`."""
    return wired(governed=governed).resources


def governed_controller_in(temp_dir: Path) -> ResourcesController:
    """The resources controller of the governed program over new edge fakes, with the folders of `wired_app()` and
    the temp folder `temp_dir`."""
    settings = Settings(
        data_dir=DATA / "unlit",
        author="alice",
        resources=True,
        config_dir=SANDBOX / "config",
        host_root=SANDBOX / "host",
        temp_dir=temp_dir,
    )
    return build_app(settings, fake_edges().edges()).resources
