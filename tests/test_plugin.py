"""The Claude Code plugin files: present, consistent with the package, and pointing at things that exist."""
import json
import re

from conftest import PACKAGE, REPO, read_json

import random_persona as rp


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert match, f"{path} has no frontmatter"
    return dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line), text[match.end():]


def test_one_version_everywhere():
    plugin = read_json(REPO / ".claude-plugin" / "plugin.json")
    market = read_json(REPO / ".claude-plugin" / "marketplace.json")
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    versions = {rp.__version__, plugin["version"], market["plugins"][0]["version"], re.search(r'^version = "(.+)"$', pyproject, re.M).group(1)}
    if (REPO / "package.json").exists():
        versions.add(read_json(REPO / "package.json")["version"])
    assert len(versions) == 1, versions
    assert plugin["name"] == market["plugins"][0]["name"] == "random-persona" and market["plugins"][0]["source"] == "./"


def test_hook_and_mcp_server_point_at_the_launcher():
    hooks = read_json(REPO / "hooks" / "hooks.json")["hooks"]["SessionStart"]
    assert hooks[0]["matcher"] == "startup|resume|clear|compact"
    assert hooks[0]["hooks"][0]["command"] == '"${CLAUDE_PLUGIN_ROOT}/bin/random-persona" hook session-start'
    server = read_json(REPO / ".claude-plugin" / "plugin.json")["mcpServers"]["random-persona"]
    assert server == {"command": "${CLAUDE_PLUGIN_ROOT}/bin/random-persona", "args": ["mcp"]}
    assert (REPO / "bin" / "random-persona").is_file()


def test_command_and_skill_have_frontmatter_and_name_real_tools():
    from random_persona.mcp_server import TOOLS
    tools = {t["name"] for t in TOOLS}
    meta, body = frontmatter(REPO / "commands" / "persona.md")
    assert meta["description"].strip() and "$ARGUMENTS" in body and "draw_persona" in body
    assert sorted(p.name for p in (REPO / "commands").iterdir()) == ["persona.md"] and not (REPO / "agents").exists()
    meta, body = frontmatter(REPO / "skills" / "random-persona" / "SKILL.md")
    assert meta["name"].strip() == "random-persona" and meta["description"].strip()
    assert set(re.findall(r"`(draw_persona|persona_panel|list_dimensions)`", body)) == tools == {"draw_persona", "list_dimensions"}


def test_nothing_shipped_still_talks_about_a_panel():
    shipped = [REPO / "commands" / "persona.md", REPO / "skills" / "random-persona" / "SKILL.md", REPO / "hooks" / "hooks.json",
               REPO / ".claude-plugin" / "plugin.json", REPO / ".claude-plugin" / "marketplace.json", REPO / "README.md",
               REPO / "README.ko.md", *PACKAGE.glob("*.py"), *(REPO / "js" / "src").glob("*.mjs")]
    for path in shipped:
        text = path.read_text(encoding="utf-8").lower()
        assert "panel" not in text and "패널" not in text, path.name


def test_numbers_quoted_in_plugin_texts_match_the_dictionary():
    catalog = rp.load_catalog("full")
    skill = (REPO / "skills" / "random-persona" / "SKILL.md").read_text(encoding="utf-8")
    assert f"{len(catalog.dimensions)} dimensions" in skill and len(catalog.options) > 5000


def test_package_data_patterns_cover_every_data_file():
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"\[tool\.setuptools\.package-data\]\nrandom_persona = \[(.*?)\]\n", pyproject, re.S).group(1)
    patterns = re.findall(r'"([^"]+)"', block)
    covered = {p for pattern in patterns for p in PACKAGE.glob(pattern)}
    data = {p for p in PACKAGE.rglob("*") if p.is_file() and p.suffix != ".py" and "__pycache__" not in p.parts}
    assert data and data == covered, sorted(str(p) for p in data ^ covered)[:5]
    json.loads((PACKAGE / "catalog" / "manifest.json").read_text(encoding="utf-8"))
