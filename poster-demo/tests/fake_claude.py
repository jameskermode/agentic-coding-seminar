#!/usr/bin/env python3
"""Stand-in for the `claude` CLI in tests.  FAKE_CLAUDE_MODE: ok | hang | garbage | fix | noop.
Prints stream-json events like the real CLI; `fix` also reverts the planted edit named by FAKE_CLAUDE_FIX
(JSON: file, new, old) in the current directory; every mode can log os.listdir('.') to FAKE_CLAUDE_LS."""
import json, os, sys, time

mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
if os.environ.get("FAKE_CLAUDE_LS"):
    open(os.environ["FAKE_CLAUDE_LS"], "w").write(json.dumps(sorted(os.listdir("."))))
if os.environ.get("FAKE_CLAUDE_ARGV"):
    open(os.environ["FAKE_CLAUDE_ARGV"], "w").write(json.dumps(sys.argv[1:]))


def emit(o):
    sys.stdout.write(json.dumps(o) + "\n"); sys.stdout.flush(); time.sleep(0.02)


if os.environ.get("FAKE_CLAUDE_PID"):
    open(os.environ["FAKE_CLAUDE_PID"], "w").write(str(os.getpid()))
if mode == "talk_then_hang":
    emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "Thinking."}]}})
    time.sleep(600)
if mode == "stderr_flood":
    sys.stderr.write("x" * 300000); sys.stderr.flush()
if mode == "hang":
    emit({"type": "system", "subtype": "init"})
    time.sleep(600)
if mode == "garbage":
    sys.stdout.write("not json at all\n{broken\n"); sys.stdout.flush()
if mode == "fix":
    spec = json.loads(os.environ["FAKE_CLAUDE_FIX"])
    s = open(spec["file"]).read()
    open(spec["file"], "w").write(s.replace(spec["new"], spec["old"]))
emit({"type": "system", "subtype": "init", "model": "fake"})
emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "Let me run the failing check."}]}})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "uv run python probe.py"}}]}})
emit({"type": "user", "message": {"content": [{"type": "tool_result", "content": "..."}]}})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": os.path.join(os.getcwd(), "src/ace_jax/eval/edge_model.py")}}]}})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(os.getcwd(), "src/ace_jax/eval/edge_model.py"), "old_string": "a", "new_string": "b"}}]}})
emit({"type": "result", "subtype": "success", "is_error": False, "num_turns": 4, "total_cost_usd": 0.0123, "result": "The sign was flipped. I restored it."})
