"""Run Claude Code on the demo tree and stream what it does, one readable line per step."""
from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import signal
import subprocess
import tempfile
import threading
import time
from typing import Callable

ROOT = pathlib.Path(__file__).resolve().parent
PROMPT = (ROOT / "prompt.txt").read_text().strip()
MODELS = {"Haiku 5.5": "claude-haiku-5-5", "Sonnet 5.5": "claude-sonnet-5-5",
          "Opus 5.5": "claude-opus-5-5", "Fable 5.2": "claude-fable-5-2"}


@dataclasses.dataclass
class AgentResult:
    seconds: float = 0.0
    cost_usd: float | None = None
    turns: int | None = None
    final_text: str = ""
    error: str | None = None
    lines: list = dataclasses.field(default_factory=list)


def command(prompt: str, model: str, exe: str = "claude") -> list[str]:
    return [exe, "-p", prompt, "--output-format", "stream-json", "--verbose",
            "--permission-mode", "acceptEdits", "--setting-sources", "project",
            "--allowedTools", "Bash(uv run python:*)", "Bash(uv run pytest:*)", "Read", "Edit", "Grep", "Glob",
            "--model", model]


def _short(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n - 1] + "…"


def summarise(event: dict, work=None) -> list[str]:
    """Display lines for one stream-json event: what the agent said, read, ran or edited."""
    if not isinstance(event, dict) or event.get("type") != "assistant":
        return []
    def rel(p):                                  # paths as a visitor should read them: inside the tree, or the demo folder
        p = str(p)
        return p.replace(str(work) + "/", "").replace(str(pathlib.Path(work).parent) + "/", "") if work else p
    out = []
    for item in (event.get("message") or {}).get("content") or []:
        if item.get("type") == "text" and item.get("text", "").strip():
            out.append(_short(rel(item["text"]), 200))
        elif item.get("type") == "tool_use":
            name, inp = item.get("name", "tool"), item.get("input") or {}
            if name == "Bash":
                out.append("Run " + _short(rel(inp.get("command", "")), 120))
            elif name in ("Read", "Edit", "Write"):
                out.append(f"{name} " + rel(inp.get("file_path", "")))
            elif name in ("Grep", "Glob"):
                out.append("Search " + _short(inp.get("pattern", ""), 80))
            else:
                out.append(name)
    return out


def _slim(event, t, work) -> dict:
    """What a recording keeps of one event: the display lines (paths already relative) and, for the final
    event, the result fields.  Raw events are dropped: they carry local paths and session details."""
    keep = {"type": event.get("type")} if isinstance(event, dict) else {}
    if keep.get("type") == "result":
        keep |= {k: event.get(k) for k in ("num_turns", "total_cost_usd", "result", "is_error")}
        keep["denied"] = len(event.get("permission_denials") or [])     # steps the permission rules refused
        if work and isinstance(keep.get("result"), str):
            keep["result"] = keep["result"].replace(str(work) + "/", "").replace(str(pathlib.Path(work).parent) + "/", "")
    return {"t": t, "lines": summarise(event, work), "event": keep}


def _absorb(event, res: AgentResult, on_line, work, lines=None):
    for line in (summarise(event, work) if lines is None else lines):
        res.lines.append(line)
        on_line(line)
    if isinstance(event, dict) and event.get("type") == "result":
        res.turns, res.cost_usd = event.get("num_turns"), event.get("total_cost_usd")
        res.final_text = event.get("result") or ""
        if event.get("is_error"):
            res.error = _short(res.final_text or "the agent reported an error", 200)


def run_agent(prompt: str, model: str, work, on_line: Callable[[str], None], timeout: float = 180,
              exe: str = "claude", record_to=None, env=None) -> AgentResult:
    """Run the agent in `work`.  Never raises: a missing CLI, a timeout or a failed run comes back in `.error`."""
    res, t0 = AgentResult(), time.time()
    env = dict(os.environ if env is None else env) | {"ACEJAX_COUPLING_CACHE": "none",
                                                       "ACEJAX_FFI_CACHE": str(ROOT / ".cache" / "ffi")}
    env.pop("VIRTUAL_ENV", None)
    errf = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")   # a file, not a pipe: cannot fill up
    try:
        proc = subprocess.Popen(command(prompt, model, exe), cwd=str(work), env=env, stdout=subprocess.PIPE,
                                stderr=errf, text=True, encoding="utf-8", errors="replace", start_new_session=True)
    except (FileNotFoundError, PermissionError):
        errf.close()
        res.error = f"Claude Code CLI not found ({exe})"
        return res
    timed_out = threading.Event()

    def kill():
        timed_out.set()
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    timer = threading.Timer(timeout, kill)
    timer.start()
    rec = open(record_to, "w", buffering=1) if record_to else None      # line-buffered: survives a hard stop
    got_result, failure = False, None
    try:
        for raw in proc.stdout:
            try:
                event = json.loads(raw)
            except ValueError:
                continue
            if rec:
                rec.write(json.dumps(_slim(event, round(time.time() - t0, 3), work)) + "\n")
            got_result |= isinstance(event, dict) and event.get("type") == "result"
            _absorb(event, res, on_line, work)
        proc.wait()
    except Exception as e:                                    # a failing display callback must not leave the agent running
        failure = f"{type(e).__name__}: {e}"
    finally:
        timer.cancel()
        if proc.poll() is None:                               # also on Ctrl-C: the child has its own session
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        if rec:
            rec.close()
        errf.seek(0)
        stderr = errf.read()
        errf.close()
    res.seconds = round(time.time() - t0, 1)
    if timed_out.is_set():
        res.error = "timed out"
    elif failure:
        res.error = _short(failure, 200)
    elif not got_result:
        res.error = _short(stderr or f"the agent stopped without a result (exit {proc.returncode})", 200)
    return res


def replay(path, on_line: Callable[[str], None], speed: float = 1.0, work=None) -> AgentResult:
    """Play a stream recorded by run_agent(record_to=...) with its original pauses."""
    res, last = AgentResult(), 0.0
    for raw in pathlib.Path(path).read_text().splitlines():
        row = json.loads(raw)
        time.sleep(max(0.0, (row["t"] - last) / speed))
        last = row["t"]
        _absorb(row["event"], res, on_line, work, row.get("lines"))
    res.seconds = round(last, 1)
    return res
