import os

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings, forget_verify_json


def main() -> None:
    settings = Settings.from_env(os.environ)
    forget_verify_json(os.environ)
    app = build_app(settings)
    try:
        app.cli(obj=app)
    finally:
        try:
            app.store.close()
        finally:
            app.run_store.close()
