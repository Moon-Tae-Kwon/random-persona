"""Examples and numbers quoted in the READMEs are real."""
import re

from conftest import REPO, run_cli

import random_persona as rp


def console_block(text, command):
    match = re.search(r"```console\n\$ " + re.escape(command) + r"\n(.*?)\n```", text, re.S)
    assert match, command
    return match.group(1)


def test_english_readme_lens_example_is_the_real_output(tmp_path):
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    shown = console_block(readme, "random-persona lens --seed 42")
    real = run_cli("lens", "--seed", "42", cwd=tmp_path).stdout
    assert real.startswith(shown + "\n")
    assert real[len(shown):].strip() == rp.prompt_rules.DISCLAIMER_EN   # the README stops just before the disclaimer line


def test_korean_readme_lens_example_is_the_real_output(tmp_path):
    readme = (REPO / "README.ko.md").read_text(encoding="utf-8")
    shown = console_block(readme, "random-persona lens --seed 42 --locale ko")
    assert shown.endswith("\n...")
    assert run_cli("lens", "--seed", "42", "--locale", "ko", cwd=tmp_path).stdout.startswith(shown[:-3])


def test_dictionary_numbers_in_the_docs_are_current():
    catalog, starter = rp.load_catalog("full"), rp.load_catalog("starter")
    dims, options = len(catalog.dimensions), f"{len(catalog.options):,}"
    for name in ("README.md", "README.ko.md", "DATA-SOURCES.md"):
        text = (REPO / name).read_text(encoding="utf-8")
        assert options in text, name
        assert re.search(rf"(?<!\d){dims}(?!\d)", text), name
    sources = (REPO / "DATA-SOURCES.md").read_text(encoding="utf-8")
    authored = sum(o["provenance"] == "authored" for o in catalog.options)
    assert f"{authored:,} of the {options}" in sources and f"{len(catalog.options) - authored} options" in sources
    assert f"{len(starter.dimensions)} dimensions, {len(starter.options)} options" in sources
    by_group = {}
    for dim in catalog.dimensions:
        by_group[dim["group_id"]] = by_group.get(dim["group_id"], 0) + 1
    table = re.findall(r"^\| [A-Z][^|]+ \| (\d+) \|", (REPO / "README.md").read_text(encoding="utf-8"), re.M)
    assert sorted(map(int, table)) == sorted(by_group.values())


def test_every_cli_command_in_the_readme_table_exists():
    from random_persona.cli import build_parser
    commands = set(re.findall(r"^\| `random-persona (\w+)", (REPO / "README.md").read_text(encoding="utf-8"), re.M))
    choices = set(build_parser()._subparsers._group_actions[0].choices)
    assert commands and commands <= choices and choices - commands == {"hook"}


def test_every_documented_setting_is_read_by_the_code():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    documented = set(re.findall(r"^\| `(RANDOM_PERSONA\w*)` \|", readme, re.M))
    source = "".join(p.read_text(encoding="utf-8") for p in (REPO / "random_persona").glob("*.py"))
    used = set(re.findall(r'"(RANDOM_PERSONA\w*)"', source))
    assert documented == used, documented ^ used
