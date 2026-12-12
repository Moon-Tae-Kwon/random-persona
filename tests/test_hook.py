import io
import json
import os
import subprocess

import pytest

from conftest import CLEAN_ENV, REPO, run_cli

from random_persona import hook


@pytest.fixture(autouse=True)
def own_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(hook.tempfile, "gettempdir", lambda: str(tmp_path))


def context(response):
    assert set(response) == {"hookSpecificOutput"}
    assert response["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    return response["hookSpecificOutput"]["additionalContext"]


def test_session_start_injects_one_brief_lens_by_default():
    text = context(hook.session_start({"session_id": "s1", "source": "startup"}, {}))
    assert text.startswith("# Random persona lens  (seed ") and text.count("## Persona") == 1
    assert "/persona" in text and "RANDOM_PERSONA=off" in text


def test_a_session_keeps_its_persona_until_cleared():
    first = context(hook.session_start({"session_id": "s1", "source": "startup"}, {}))
    assert context(hook.session_start({"session_id": "s1", "source": "resume"}, {})) == first
    assert context(hook.session_start({"session_id": "s1", "source": "compact"}, {})) == first
    assert context(hook.session_start({"session_id": "s2", "source": "startup"}, {})) != first
    assert context(hook.session_start({"session_id": "s1", "source": "clear"}, {})) != first


def test_settings_come_from_the_environment():
    assert hook.session_start({}, {"RANDOM_PERSONA": "off"}) is None
    assert hook.session_start({}, {"RANDOM_PERSONA": "0"}) is None
    env = {"RANDOM_PERSONA_COUNT": "3", "RANDOM_PERSONA_LOCALE": "ko", "RANDOM_PERSONA_SEED": "7", "RANDOM_PERSONA_CATALOG": "starter"}
    text = context(hook.session_start({}, env))
    assert text.count("## 페르소나 ") == 3 and "(seed 7 · 사전 버전 0.1.0)" in text
    assert context(hook.session_start({"session_id": "other"}, env)) == text
    full = context(hook.session_start({}, {"RANDOM_PERSONA_SEED": "7", "RANDOM_PERSONA_DETAIL": "full"}))
    brief = context(hook.session_start({}, {"RANDOM_PERSONA_SEED": "7"}))
    assert len(full) > len(brief)


def test_unsafe_session_ids_are_not_used_as_file_names(tmp_path):
    hook.session_start({"session_id": "../../evil", "source": "startup"}, {})
    assert not any(tmp_path.rglob("*.seed"))


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]", '{"session_id": 5}'])
def test_the_hook_never_fails_a_session(stdin):
    out = io.StringIO()
    assert hook.session_start_main(io.StringIO(stdin), out) == 0
    if out.getvalue():
        json.loads(out.getvalue())


def test_a_broken_setting_stays_silent_and_exits_zero(tmp_path):
    proc = run_cli("hook", "session-start", cwd=tmp_path, stdin="{}", env={"RANDOM_PERSONA_CATALOG": str(tmp_path / "nope"), "TMPDIR": str(tmp_path)})
    assert proc.returncode == 0 and proc.stdout == "" and "random-persona hook:" in proc.stderr


def test_plugin_launcher_runs_the_hook_from_anywhere(tmp_path):
    env = {**CLEAN_ENV, "TMPDIR": str(tmp_path)}
    env.pop("PYTHONPATH")
    proc = subprocess.run([str(REPO / "bin" / "random-persona"), "hook", "session-start"], input='{"session_id": "x", "source": "startup"}',
                          cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    assert "Random persona lens" in context(json.loads(proc.stdout))
    assert os.access(REPO / "bin" / "random-persona", os.X_OK)
