"""A stand-in checker, run as `<python> check.py` with its working folder set to the worktree it checks.

It prints exactly one findings document on one line and exits: with no file `checked-ok` in its working folder, one
finding whose message is `the marker checked-ok is missing` and exit 1; with that file, no finding and exit 0. It
writes nothing to disk. Standard library only.
"""

import json
import sys
from pathlib import Path


def main() -> int:
    """Print the findings document for the working folder and answer the exit code: 1 with a finding, 0 without."""
    if Path("checked-ok").exists():
        sys.stdout.write(json.dumps({"findings": []}) + "\n")
        return 0
    finding = {"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}
    sys.stdout.write(json.dumps({"findings": [finding]}) + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
