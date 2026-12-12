"""What must never be in this repository: secrets, machine-specific paths and addresses, third-party imports."""
import ast
import re
import subprocess
import sys

from conftest import PACKAGE, REPO

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", "build", "dist", ".venv"}
PATTERNS = {
    "cloud access key": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "token": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{24,})\b"),
    "credential assignment": re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\b\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']"),
    "home or temp path": re.compile(r"(/home/|/Users/|/root/|C:\\Users\\)[A-Za-z0-9._-]+"),
    "ip address": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "cloud host name": re.compile(r"(?i)\b[a-z0-9.-]+\.(amazonaws\.com|internal|corp|local)\b"),
    "12-digit account number": re.compile(r"(?<![0-9A-Fa-f.])\d{12}(?![0-9A-Fa-f.])"),
    "email address": re.compile(r"\b[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}
ALLOWED_IMPORT_ROOTS = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else None
FORBIDDEN_MODULES = {"socket", "urllib", "http", "ftplib", "smtplib", "ssl", "subprocess", "requests", "asyncio", "multiprocessing"}


def repo_files():
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=REPO, capture_output=True, text=True)
    if listed.returncode == 0 and listed.stdout.strip():
        files = [REPO / line for line in listed.stdout.splitlines()]
    else:   # not a git checkout (sdist, plugin cache)
        files = [p for p in REPO.rglob("*") if not SKIP_DIRS & set(p.relative_to(REPO).parts)]
    return [p for p in files if p.is_file() and not SKIP_DIRS & set(p.relative_to(REPO).parts)]


def scan(files):
    hits = []
    for path in files:
        if path.suffix in {".png", ".jpg", ".ico"}:
            continue
        own = path.name == "test_hygiene.py"
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for kind, pattern in PATTERNS.items():
                if pattern.search(line) and not own:
                    hits.append(f"{path.relative_to(REPO)}:{number}: {kind}")
    return hits


def test_no_secrets_paths_or_addresses_anywhere():
    files = repo_files()
    assert len(files) > 80
    assert scan(files) == []


def test_the_scanner_does_catch_things(tmp_path):
    samples = {
        "cloud access key": "key = AKIA" + "ABCDEFGHIJKLMNOP",
        "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
        "token": "ghp_" + "a" * 36,
        "credential assignment": "pass" + "word = 'hunter2hunter2'",
        "home or temp path": "/ho" + "me/someone/project",
        "ip address": "10.0." + "12.7",
        "cloud host name": "db.cluster.ap-northeast-2.rds." + "amazonaws.com",
        "12-digit account number": "account " + "1234" * 3,
        "email address": "someone" + "@example.org",
    }
    assert set(samples) == set(PATTERNS)
    for kind, text in samples.items():
        assert PATTERNS[kind].search(text), kind


def test_python_package_imports_only_the_standard_library_and_no_network():
    bad = []
    for path in PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                modules = [node.module or ""]
            else:
                continue
            for module in modules:
                root = module.split(".")[0]
                if root in FORBIDDEN_MODULES:
                    bad.append(f"{path.name}: network/process module {module}")
                elif ALLOWED_IMPORT_ROOTS is not None and root not in ALLOWED_IMPORT_ROOTS and root != "random_persona":
                    bad.append(f"{path.name}: third-party import {module}")
    assert bad == []
    assert re.search(r"^dependencies = \[\]$", (REPO / "pyproject.toml").read_text(encoding="utf-8"), re.M)


def test_no_real_person_fields_in_bundled_data():
    import random_persona as rp
    for name in ("full", "starter"):
        catalog = rp.load_catalog(name)
        forbidden = set(catalog.blocklist.get("forbidden_fields", []))
        assert forbidden
        for option in catalog.options:
            assert not forbidden & set(option), option["option_id"]
