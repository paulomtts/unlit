"""A stand-in checker, run as `<python> check.py [name ...]` with its working folder set to the worktree it checks.

It prints exactly one findings document on one line and exits. It reports one finding, whose message is
`the marker checked-ok is missing`, and exits 1 while the file `checked-ok` is missing from its working folder and
every file the arguments name exists there; with no arguments that is whenever `checked-ok` is missing. Otherwise it
reports no finding and exits 0. It writes nothing to disk. Standard library only.
"""

import json
import sys
from pathlib import Path


def main(names: list[str]) -> int:
    """Print the findings document for the working folder and the file `names`, and answer the exit code: 1 with a
    finding, 0 without."""
    if Path("checked-ok").exists() or not all(Path(name).exists() for name in names):
        sys.stdout.write(json.dumps({"findings": []}) + "\n")
        return 0
    finding = {"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}
    sys.stdout.write(json.dumps({"findings": [finding]}) + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
