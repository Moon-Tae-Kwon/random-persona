import json

from conftest import read_json, run_cli, write_json

import random_persona as rp


def test_sample_json_is_reproducible_and_valid(tmp_path):
    a, b = run_cli("sample", "--seed", "42", "--json", cwd=tmp_path), run_cli("sample", "--seed", "42", "--json", cwd=tmp_path)
    assert a.returncode == 0 and a.stdout == b.stdout
    cohort = json.loads(a.stdout)
    assert cohort["seed"] == 42 and len(cohort["personas"]) == 1
    assert cohort == {**rp.draw(rp.load_catalog(), 42, 1, "en"), "relaxations": cohort["relaxations"]}


def test_sample_without_seed_differs_and_prints_the_seed(tmp_path):
    a, b = run_cli("sample", cwd=tmp_path), run_cli("sample", cwd=tmp_path)
    assert a.returncode == b.returncode == 0 and a.stdout != b.stdout
    seed = a.stdout.split("seed ")[-1].split(" ")[0]
    assert run_cli("sample", "--seed", seed, cwd=tmp_path).stdout == a.stdout


def test_count_locale_and_named_dictionaries(tmp_path):
    out = run_cli("sample", "-n", "3", "--seed", "1", "--locale", "ko", "--catalog", "starter", cwd=tmp_path)
    assert out.returncode == 0 and out.stdout.count("가상 페르소나 ") == 3 and "사전 버전 0.1.0" in out.stdout
    assert run_cli("sample", "--seed", "1", "--catalog-dir", rp.catalog.STARTER_CATALOG_DIR, cwd=tmp_path).returncode == 0
    env = run_cli("sample", "--seed", "1", "--locale", "ko", "-n", "3", cwd=tmp_path, env={"RANDOM_PERSONA_CATALOG": "starter"})
    assert env.stdout == out.stdout


def test_locale_default_follows_the_environment(tmp_path):
    assert "Fictional persona 1/1" in run_cli("sample", "--seed", "1", cwd=tmp_path).stdout
    assert "가상 페르소나 1/1" in run_cli("sample", "--seed", "1", cwd=tmp_path, env={"LANG": "ko_KR.UTF-8"}).stdout
    assert "가상 페르소나 1/1" in run_cli("sample", "--seed", "1", cwd=tmp_path, env={"RANDOM_PERSONA_LOCALE": "ko"}).stdout


def test_lens_and_prompt_match_the_library(tmp_path):
    catalog = rp.load_catalog()
    lens = run_cli("lens", "--seed", "3", "-n", "2", "--detail", "full", cwd=tmp_path)
    assert lens.stdout.rstrip("\n") == rp.render_lens(rp.draw(catalog, 3, 2, "en"), catalog, "en", "full")
    assert run_cli("panel", "--seed", "5", cwd=tmp_path).returncode == 2          # removed in 0.3.0
    prompt = run_cli("prompt", "--seed", "8", cwd=tmp_path)
    assert prompt.stdout.rstrip("\n") == rp.render_agent_prompt(rp.draw(catalog, 8, 1, "en")["personas"][0], catalog, "en")
    assert prompt.stderr.strip().startswith("seed 8 · dictionary ")


def test_lens_chance_draws_only_some_of_the_time(tmp_path):
    always = run_cli("lens", "--chance", "always", "--seed", "3", cwd=tmp_path)
    assert always.returncode == 0 and always.stdout == run_cli("lens", "--seed", "3", cwd=tmp_path).stdout
    never = run_cli("lens", "--chance", "never", cwd=tmp_path)
    assert never.returncode == 0 and never.stdout == "" and "no persona this time" in never.stderr
    bad = run_cli("lens", "--chance", "sometimes", cwd=tmp_path)
    assert bad.returncode == 2 and bad.stdout == "" and "not understood" in bad.stderr
    drawn = sum(bool(run_cli("lens", "--chance", "1/2", "--catalog", "starter", cwd=tmp_path).stdout) for _ in range(40))
    assert 5 <= drawn <= 35


def test_validate_reports_problems_and_exit_codes(tmp_path, starter_copy):
    assert run_cli("validate", cwd=tmp_path).stdout.strip() == "OK: dictionary is valid"
    assert run_cli("validate", "--catalog", "starter", cwd=tmp_path).returncode == 0
    data = read_json(starter_copy / "manifest.json")
    del data["dictionary_version"]
    write_json(starter_copy / "manifest.json", data)
    bad = run_cli("validate", "--catalog", starter_copy, cwd=tmp_path)
    assert bad.returncode == 1 and "manifest.json" in bad.stdout and "FAIL: " in bad.stdout
    refused = run_cli("sample", "--catalog", starter_copy, cwd=tmp_path)
    assert refused.returncode == 2 and refused.stdout == "" and "run 'validate'" in refused.stderr
    missing = run_cli("sample", "--catalog", tmp_path / "nope", cwd=tmp_path)
    assert missing.returncode == 2 and "dictionary directory not found" in missing.stderr


def test_coverage_counts_without_writing(tmp_path):
    out = run_cli("coverage", "--catalog", "starter", "--runs", "30", "--json", cwd=tmp_path)
    assert out.returncode == 0 and json.loads(out.stdout)["constraint_violations"] == 0
    assert list(tmp_path.iterdir()) == []


def test_version(tmp_path):
    assert run_cli("--version", cwd=tmp_path).stdout.strip() == f"random-persona {rp.__version__}"


def test_the_library_example_runs(tmp_path):
    import subprocess
    import sys
    from conftest import CLEAN_ENV, REPO
    proc = subprocess.run([sys.executable, str(REPO / "examples" / "library.py")], cwd=tmp_path, env=CLEAN_ENV, capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    assert "# Random persona  (seed 2026" in proc.stdout and "Persona view:" in proc.stdout
