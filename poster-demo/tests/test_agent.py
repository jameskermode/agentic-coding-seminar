import json
import pathlib
import time

import agent

FAKE = str(pathlib.Path(__file__).parent / "fake_claude.py")


def test_command_matches_contract():
    c = agent.command("PROMPT", "claude-haiku-5-5")
    assert c[:3] == ["claude", "-p", "PROMPT"]
    for flag, val in [("--output-format", "stream-json"), ("--permission-mode", "acceptEdits"),
                      ("--setting-sources", "project"), ("--model", "claude-haiku-5-5")]:
        assert c[c.index(flag) + 1] == val
    assert "--verbose" in c
    i = c.index("--allowedTools")
    assert c[i + 1:i + 7] == ["Bash(uv run python:*)", "Bash(uv run pytest:*)", "Read", "Edit", "Grep", "Glob"]


def test_stream_lines_arrive_in_order(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "ok")
    seen = []
    r = agent.run_agent("p", "m", tmp_path, seen.append, exe=FAKE)
    assert r.error is None
    assert seen == r.lines
    assert [l.split()[0] for l in seen[:4]] == ["Let", "Run", "Read", "Edit"]
    assert "src/ace_jax/eval/edge_model.py" in seen[2] and str(tmp_path) not in seen[2]
    ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {
        "command": f"uv run python {tmp_path.parent}/probe.py"}}]}}
    assert agent.summarise(ev, tmp_path) == ["Run uv run python probe.py"]


def test_result_fields_parsed(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "ok")
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, exe=FAKE)
    assert r.turns == 4 and abs(r.cost_usd - 0.0123) < 1e-9
    assert r.final_text.startswith("The sign was flipped") and r.seconds > 0


def test_timeout_kills_and_reports(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "hang")
    t = time.time()
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, timeout=1, exe=FAKE)
    assert r.error == "timed out" and time.time() - t < 10


def test_missing_cli_reports_error(tmp_path):
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, exe="/nonexistent/claude")
    assert r.error and "not found" in r.error


def test_garbage_lines_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "garbage")
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, exe=FAKE)
    assert r.error is None and r.turns == 4


def test_record_then_replay_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "ok")
    rec = tmp_path / "rec.jsonl"
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, exe=FAKE, record_to=rec)
    assert all("t" in json.loads(l) and "event" in json.loads(l) for l in rec.read_text().splitlines())
    assert str(tmp_path) not in rec.read_text() and "tool_use" not in rec.read_text()      # slim: no raw events
    seen = []
    r2 = agent.replay(rec, seen.append, speed=100)
    assert seen == r.lines and r2.final_text == r.final_text and r2.error is None


def test_prompt_has_one_placeholder():
    assert agent.PROMPT.count("{probe_cmd}") == 1
    assert "tolerance" in agent.PROMPT and "tests/" in agent.PROMPT


def _alive(pid):
    import os
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def test_child_killed_when_callback_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "talk_then_hang")
    monkeypatch.setenv("FAKE_CLAUDE_PID", str(tmp_path / "pid"))

    def boom(line):
        raise RuntimeError("display failed")

    r = agent.run_agent("p", "m", tmp_path, boom, timeout=30, exe=FAKE)
    assert r.error and "display failed" in r.error
    time.sleep(0.3)
    assert not _alive(int((tmp_path / "pid").read_text()))


def test_stderr_flood_does_not_block(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "stderr_flood")
    t = time.time()
    r = agent.run_agent("p", "m", tmp_path, lambda l: None, timeout=20, exe=FAKE)
    assert r.error is None and r.turns == 4 and time.time() - t < 10


def test_recording_scrubs_paths_in_text(tmp_path):
    ev = {"type": "assistant", "message": {"content": [{"type": "text", "text": f"I edited {tmp_path}/src/a.py"}]}}
    assert agent.summarise(ev, tmp_path) == ["I edited src/a.py"]
    row = agent._slim({"type": "result", "result": f"Fixed {tmp_path}/src/a.py", "num_turns": 1}, 0.0, tmp_path)
    assert str(tmp_path) not in json.dumps(row)


def test_env_keeps_caches_inside_the_demo():
    import bugs
    assert bugs.ENV["ACEJAX_COUPLING_CACHE"] == "none"
    assert str(bugs.ROOT) in bugs.ENV["ACEJAX_FFI_CACHE"]


def test_recording_keeps_the_count_of_refused_steps():
    ev = {"type": "result", "num_turns": 3, "result": "done", "permission_denials": [{"tool_name": "Bash"}, {"tool_name": "Write"}]}
    assert agent._slim(ev, 1.0, None)["event"]["denied"] == 2
    assert agent._slim({"type": "result", "result": "done"}, 1.0, None)["event"]["denied"] == 0
