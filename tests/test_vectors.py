"""The golden vectors shared with the JavaScript port still describe what the Python engine does."""
import subprocess
import sys

from conftest import CLEAN_ENV, REPO, read_json


def test_python_engine_reproduces_the_golden_vectors():
    proc = subprocess.run([sys.executable, str(REPO / "scripts" / "gen_vectors.py"), "--check"], cwd=REPO, env=CLEAN_ENV,
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_vectors_cover_both_dictionaries_and_languages():
    cases = read_json(REPO / "tests" / "vectors" / "cohorts.json")["cases"]
    assert {(c["catalog"], c["locale"]) for c in cases} == {(d, l) for d in ("full", "starter") for l in ("en", "ko")}
    assert {1, 3, 8} <= {c["count"] for c in cases}
    assert any(int(c["seed"]) > 2 ** 53 for c in cases)
    assert read_json(REPO / "tests" / "vectors" / "history.json")["cases"]
