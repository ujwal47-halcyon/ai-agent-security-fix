"""Load the assistant as it was before the fix: build v0.3, the first commit of this repository.

The files are read out of Git's history into a temporary folder and imported
under another name, so they never touch the files you see in the project.
If Git or the history is not there, this returns None and the arena simply
shows the fixed assistant on its own.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE = "assistant_v03"
FILES = ("__init__.py", "agent.py", "tools.py", "crm.py", "model.py")
REPO = Path(__file__).resolve().parent.parent


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True, cwd=REPO).stdout


def load_before_the_fix() -> str | None:
    """The importable name of the v0.3 assistant, or None if it cannot be loaded."""
    if PACKAGE in sys.modules:
        return PACKAGE
    try:
        first_commit = _git("rev-list", "--max-parents=0", "HEAD").decode().split()[-1]
        folder = Path(tempfile.mkdtemp(prefix="arena_v03_")) / PACKAGE
        folder.mkdir()
        for name in FILES:
            (folder / name).write_bytes(_git("show", f"{first_commit}:assistant/{name}"))
        sys.path.insert(0, str(folder.parent))
        package = importlib.import_module(PACKAGE)
        if package.__version__ != "0.3":
            raise ImportError("the first commit is not build v0.3")
        return PACKAGE
    except (OSError, IndexError, subprocess.CalledProcessError, ImportError):
        for name in [n for n in sys.modules if n == PACKAGE or n.startswith(PACKAGE + ".")]:
            del sys.modules[name]
        return None
