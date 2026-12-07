import os
import sys

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings, forget_verify_json
from unlit.modules.harness.contract import ArgvVisible, ReexecNeutral


def main() -> None:
    settings = Settings.from_env(os.environ)
    forget_verify_json(os.environ)
    app = build_app(settings)
    try:
        answer = app.harness.reexec_neutral(ReexecNeutral(tuple(sys.argv), os.environ))
        if isinstance(answer, ArgvVisible):
            app.argv_warnings = (answer.warning,)
        app.cli(obj=app)
    finally:
        try:
            app.store.close()
        finally:
            app.run_store.close()
