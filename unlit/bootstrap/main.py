import os

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings


def main() -> None:
    app = build_app(Settings.from_env(os.environ))
    try:
        app.cli(obj=app)
    finally:
        app.store.close()
        app.run_store.close()
