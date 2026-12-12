"""Shared test helpers. Offline and deterministic; standard library + pytest only."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PACKAGE = REPO / "random_persona"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

CLEAN_ENV = {"PYTHONPATH": str(REPO), "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONIOENCODING": "utf-8", "LANG": "C"}


def run_cli(*args, cwd=None, env=None, stdin=None):
    """python -m random_persona ... in a clean environment (no RANDOM_PERSONA_* settings leak in)."""
    return subprocess.run([sys.executable, "-m", "random_persona", *map(str, args)], cwd=cwd, env={**CLEAN_ENV, **(env or {})},
                          input=stdin, capture_output=True, text=True, encoding="utf-8")


@pytest.fixture(autouse=True)
def no_persona_env(monkeypatch):
    for name in list(os.environ):
        if name.startswith("RANDOM_PERSONA"):
            monkeypatch.delenv(name)


@pytest.fixture()
def starter_copy(tmp_path) -> Path:
    """An editable copy of the starter dictionary."""
    dst = tmp_path / "catalog"
    shutil.copytree(PACKAGE / "starter_catalog", dst)
    return dst


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
