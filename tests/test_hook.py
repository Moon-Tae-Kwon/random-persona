import io
import json
import os
import re
import subprocess

import pytest

from conftest import CLEAN_ENV, REPO, read_json, run_cli

from random_persona import frequency, hook

APPEARS_ONE_THIRD = [True, False, True, False, False, False, True, False, False, True, False, False]
SEED_OF_S1 = 8280335801296909837


ALWAYS = {"RANDOM_PERSONA_FREQUENCY": "always"}


def context(response):
    assert set(response) == {"hookSpecificOutput"}
    assert response["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    return response["hookSpecificOutput"]["additionalContext"]


def test_session_start_injects_one_brief_persona():
    text = context(hook.session_start({"session_id": "s1", "source": "startup"}, ALWAYS))
    assert text.startswith("# Random persona  (seed ") and text.count("## Persona") == 1
    assert "/persona" in text and "RANDOM_PERSONA=off" in text and "RANDOM_PERSONA_FREQUENCY" in text


def test_a_session_keeps_its_persona():
    first = context(hook.session_start({"session_id": "s1", "source": "startup"}, ALWAYS))
    assert context(hook.session_start({"session_id": "s1", "source": "resume"}, ALWAYS)) == first
    assert context(hook.session_start({"session_id": "s1", "source": "compact"}, ALWAYS)) == first
    assert context(hook.session_start({"session_id": "s2", "source": "startup"}, ALWAYS)) != first
    assert context(hook.session_start({"source": "startup"}, ALWAYS)) != context(hook.session_start({"source": "startup"}, ALWAYS))


def test_by_default_a_persona_appears_only_sometimes():
    """Default frequency 1/3: over many sessions roughly a third get a persona, and a session's answer never changes."""
    sessions = [f"session-{i}" for i in range(3000)]
    got = [hook.session_start({"session_id": s}, {"RANDOM_PERSONA_CATALOG": "starter"}) is not None for s in sessions]
    assert 0.29 < sum(got) / len(got) < 0.38
    again = [hook.session_start({"session_id": s, "source": "resume"}, {"RANDOM_PERSONA_CATALOG": "starter"}) is not None for s in sessions[:300]]
    assert again == got[:300]


FREQUENCY = read_json(REPO / "tests" / "vectors" / "frequency.json")


def test_frequency_forms_are_the_shared_table():
    """tests/vectors/frequency.json is read by js/test/library.test.mjs too: both accept and reject the same texts."""
    assert len(FREQUENCY["accepted"]) >= 25 and len(FREQUENCY["rejected"]) >= 25
    for text, expected in FREQUENCY["accepted"]:
        assert frequency.parse_frequency(text) == pytest.approx(expected), text
    for text in FREQUENCY["rejected"]:
        with pytest.raises(ValueError):
            frequency.parse_frequency(text)
    assert not any(text.strip() == "daily" for text, _ in FREQUENCY["accepted"])      # daily belongs to the hook, below


def test_frequency_setting_is_followed():
    sessions = [{"session_id": f"s{i}"} for i in range(400)]
    starter = {"RANDOM_PERSONA_CATALOG": "starter"}
    assert all(hook.session_start(p, {**starter, "RANDOM_PERSONA_FREQUENCY": "always"}) for p in sessions)
    assert not any(hook.session_start(p, {**starter, "RANDOM_PERSONA_FREQUENCY": "never"}) for p in sessions)
    assert not any(hook.session_start(p, {**starter, "RANDOM_PERSONA_FREQUENCY": "manual"}) for p in sessions)
    share = sum(hook.session_start(p, {**starter, "RANDOM_PERSONA_FREQUENCY": "10%"}) is not None for p in sessions) / 400
    assert 0.04 < share < 0.17
    assert hook.session_start({"session_id": "s1"}, {"RANDOM_PERSONA": "off", "RANDOM_PERSONA_FREQUENCY": "always"}) is None


def test_python_and_javascript_agree_on_which_sessions_get_a_persona():
    """Fixed values, also asserted in js/test/library.test.mjs."""
    assert [frequency.appears(1 / 3, f"s{i}") for i in range(12)] == APPEARS_ONE_THIRD
    assert frequency.session_seed("s1") == SEED_OF_S1 and 0 <= frequency.session_seed("x" * 500) < 2 ** 63


def test_settings_come_from_the_environment():
    assert hook.session_start({}, {"RANDOM_PERSONA": "off"}) is None
    assert hook.session_start({}, {"RANDOM_PERSONA": "0"}) is None
    env = {**ALWAYS, "RANDOM_PERSONA_COUNT": "3", "RANDOM_PERSONA_LOCALE": "ko", "RANDOM_PERSONA_SEED": "7", "RANDOM_PERSONA_CATALOG": "starter"}
    text = context(hook.session_start({}, env))
    assert text.count("## 페르소나 ") == 3 and "(seed 7 · 사전 버전 0.1.0)" in text
    assert context(hook.session_start({"session_id": "other"}, env)) == text
    full = context(hook.session_start({}, {**ALWAYS, "RANDOM_PERSONA_SEED": "7", "RANDOM_PERSONA_DETAIL": "full"}))
    brief = context(hook.session_start({}, {**ALWAYS, "RANDOM_PERSONA_SEED": "7"}))
    assert len(full) > len(brief)


def test_the_hook_writes_no_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    for session_id in ("s1", "../../evil", "a" * 300):
        assert hook.session_start({"session_id": session_id, "source": "startup"}, {**ALWAYS, "TMPDIR": str(tmp_path)})
    assert list(tmp_path.iterdir()) == []
    source = (REPO / "random_persona" / "hook.py").read_text(encoding="utf-8") + (REPO / "random_persona" / "frequency.py").read_text(encoding="utf-8")
    assert not re.search(r"\bopen\(|write_text|mkdir|tempfile", source)


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]", '{"session_id": 5}'])
def test_the_hook_never_fails_a_session(stdin, monkeypatch):
    monkeypatch.setenv("RANDOM_PERSONA_FREQUENCY", "always")
    out = io.StringIO()
    assert hook.session_start_main(io.StringIO(stdin), out) == 0
    if out.getvalue():
        json.loads(out.getvalue())


def test_a_broken_setting_stays_silent_and_exits_zero(tmp_path):
    proc = run_cli("hook", "session-start", cwd=tmp_path, stdin="{}", env={"RANDOM_PERSONA_CATALOG": str(tmp_path / "nope"), "RANDOM_PERSONA_FREQUENCY": "always"})
    assert proc.returncode == 0 and proc.stdout == "" and "random-persona hook:" in proc.stderr
    bad = run_cli("hook", "session-start", cwd=tmp_path, stdin="{}", env={"RANDOM_PERSONA_FREQUENCY": "whenever"})
    assert bad.returncode == 0 and bad.stdout == "" and "random-persona hook:" in bad.stderr


def test_plugin_launcher_runs_the_hook_from_anywhere(tmp_path):
    env = {**CLEAN_ENV, "RANDOM_PERSONA_FREQUENCY": "always"}
    env.pop("PYTHONPATH")
    proc = subprocess.run([str(REPO / "bin" / "random-persona"), "hook", "session-start"], input='{"session_id": "x", "source": "startup"}',
                          cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    assert "# Random persona  (seed " in context(json.loads(proc.stdout))
    assert os.access(REPO / "bin" / "random-persona", os.X_OK)
