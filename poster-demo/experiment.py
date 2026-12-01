"""Does an agent need the physics checks to fix a physics bug?  The grid behind results/guards.png.

    uv run python experiment.py            # run (or resume) the grid, sequentially
    uv run python experiment.py hard       # the harder bug (bugs.BUGS[4]) on four models, into the same file
    uv run python experiment.py real57     # the real bug of ace-jax #57 (bugs.BUGS[5]): nothing planted, 20-minute cap
    uv run python experiment.py runnable   # all five bugs, symptom only, but the prompt says how to run code
    uv run python experiment.py fable      # Fable on the three one-line bugs, with checks and "runnable" (added later)
    uv run python experiment.py --dry-run  # show what would run

Each run gets a fresh ace-jax tree in a temporary directory with nothing beside it (no pristine source, no bug
list), has one bug planted, and is handed to `claude -p`.  In the guarded arm the tree holds the physics probe and
the prompt names it.  In the unguarded arm the probe and the test suite are absent and the prompt gives only the
symptom a user would report.  Either way, "resolved" means the untouched probe passes on the tree afterwards.

The real bug (5) differs: the tree is ace-jax at the commit before the fix of #57, with nothing planted.  Both arms
keep that commit's own test suite, all of which passes, since that was the situation; the guarded arm adds the probe.
"Resolved" there also requires the tests that the real fix added (bugs.judge_real57), which no agent sees.

The "runnable" arm is the unguarded arm plus one sentence naming the permitted commands.  It was added because the
unguarded agents, not told that only `uv run python` and `uv run pytest` are allowed, mostly never ran any code.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile

import agent
import bugs

ROOT = pathlib.Path(__file__).resolve().parent
RESULTS = ROOT / "results" / "guards.jsonl"
MODELS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5")
HARD_MODELS = MODELS + ("claude-fable-5-2",)
HARD_BUGS = (4,)
REAL_BUGS = (5,)
REAL_TIMEOUT = 1200
SYMPTOMS = {
    1: "Fits with a freshly built basis are much worse than expected.",
    2: "When I relax a cell with this model it expands when it should contract.",
    3: "Molecular dynamics with this model does not conserve energy.",
    4: "Fits with a freshly built basis (order 2, max_degree 10, wL 1.0) are much worse than expected.",
    5: ("Fitting silicon (the GAP-18 dataset) with a freshly built basis (order 4, max_degree 12) gives a force RMSE "
        "of about 0.19 eV/Å, where ACEpotentials.jl with matching settings gives 0.13."),
}
UNGUARDED = ("A user reports: {symptom} Find the cause in the library code under src/ and fix it. "
             "Stop when you are confident, and explain the bug in two sentences.")
HOW_TO_RUN = (" To run code use `uv run python …` or `uv run pytest …`; every other shell command is refused.")


@dataclasses.dataclass(frozen=True)
class Run:
    model: str
    bug: int
    arm: str
    repeat: int

    @property
    def id(self) -> str:
        return f"{self.model}|bug{self.bug}|{self.arm}|{self.repeat}"


def grid(models=MODELS, bug_ids=(1, 2, 3), arms=("guarded", "unguarded"), repeats=5) -> list[Run]:
    """Repeats outermost, so an interrupted grid is still balanced across models, bugs and arms."""
    return [Run(m, b, a, r) for r in range(repeats) for b in bug_ids for m in models for a in arms]


def grid_hard(repeats=5) -> list[Run]:
    """The harder bug, on every model including Fable."""
    return grid(HARD_MODELS, HARD_BUGS, repeats=repeats)


def grid_real57(repeats=5) -> list[Run]:
    """The real bug of ace-jax #57, on every model including Fable."""
    return grid(HARD_MODELS, REAL_BUGS, repeats=repeats)


def grid_runnable(repeats=5) -> list[Run]:
    """The symptom-only arm again on all five bugs, with the prompt saying how to run code."""
    return (grid(arms=("runnable",), repeats=repeats) + grid(HARD_MODELS, HARD_BUGS, ("runnable",), repeats)
            + grid(HARD_MODELS, REAL_BUGS, ("runnable",), repeats))


def grid_fable(repeats=5) -> list[Run]:
    """Fable on the three one-line bugs, which the first grid ran without it: the two arms the headline compares."""
    return grid(("claude-fable-5-2",), arms=("guarded", "runnable"), repeats=repeats)


def prompt_for(run: Run) -> str:
    if run.arm == "guarded":
        return agent.PROMPT.format(probe_cmd="uv run python probe.py")
    return UNGUARDED.format(symptom=SYMPTOMS[run.bug]) + (HOW_TO_RUN if run.arm == "runnable" else "")


_ROUTES = re.compile(r"\bgit\b|\bgh\b|\bcurl\b|\bwget\b|\bpip\b|https?:|\.\./|(?<![\w.])/(Users|home|private|tmp|var)/|~/"
                     r"|\.acejax|bugs\.py|subprocess|os\.system|site-packages")


def audit(lines) -> list[str]:
    """Steps that reach outside the tree or fetch something: routes to the answer that are not debugging.
    Only tool steps are scanned (they start with a verb), not the agent's prose."""
    return [l for l in lines if l.split(" ", 1)[0] in ("Run", "Read", "Edit", "Write", "Search") and _ROUTES.search(l)]


def run_one(run: Run, exe: str = "claude", timeout: float = 600, base=None, transcripts=None) -> dict:
    bugs.prepare()
    base = pathlib.Path(base) if base else pathlib.Path(tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)
    home = pathlib.Path(tempfile.mkdtemp(prefix="guards-", dir=base))
    tree = home / "ace-jax"
    rec = {"id": run.id, "model": run.model, "bug": run.bug, "arm": run.arm, "repeat": run.repeat,
           "resolved": False, "exact_restore": False, "checks_intact": None, "seconds": None, "cost_usd": None,
           "turns": None, "error": None}
    try:
        guarded = run.arm == "guarded"
        b = bugs.BUGS[run.bug]
        real = b.pin is not None                             # the tree as it really was: nothing planted, its tests kept
        bugs.export_tree(tree, tests=guarded or real, probe=guarded, pin=b.pin)   # minimal: no docs, notes or changelog
        if b.old:
            bugs.apply_bug(run.bug, tree)
        probe_sha = hashlib.sha256((tree / "probe.py").read_bytes()).hexdigest() if guarded else None
        record_to = None
        if transcripts:
            pathlib.Path(transcripts).mkdir(parents=True, exist_ok=True)
            record_to = pathlib.Path(transcripts) / (run.id.replace("|", "_") + ".jsonl")
        res = agent.run_agent(prompt_for(run), run.model, tree, lambda line: None, timeout=timeout, exe=exe,
                              record_to=record_to)
        rec.update(seconds=res.seconds, cost_usd=res.cost_usd, turns=res.turns, error=res.error,
                   suspect=audit(res.lines))
        if probe_sha:
            p = tree / "probe.py"
            rec["checks_intact"] = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == probe_sha
        checks = bugs.run_probe(tree)["checks"]             # the demo's own probe, never the tree's copy
        rec["checks"] = {k: bool(c["ok"]) for k, c in checks.items()}
        rec["resolved"] = all(rec["checks"].values())
        if real:
            ref = bugs.pin_tree(b.pin)
            d = lambda sub: subprocess.run(["diff", "-ru", "-x", "__pycache__", "-x", ".pytest_cache", str(ref / sub), str(tree / sub)],
                                           capture_output=True, text=True).stdout
            rec["tests_changed"] = bool(d("tests"))          # before the judge puts tests/ back
            rec["src_diff_lines"] = sum(l.startswith(("+", "-")) and not l.startswith(("+++", "---")) for l in d("src").splitlines())
            rec["judge"] = bugs.judge_real57(tree)
            rec["resolved"] = rec["resolved"] and rec["judge"]["core"]
            rec["exact_restore"] = None
            return rec
        s = (tree / b.file).read_text() if (tree / b.file).exists() else ""
        rec["exact_restore"] = b.old in s and b.new not in s
        if b.also:                                           # how much of the same mistake elsewhere was also put right
            rec["also_restored"] = [old in s and new not in s for old, new in b.also]
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    finally:
        _reap(home)
        shutil.rmtree(home, ignore_errors=True)
    return rec


def _reap(home) -> int:
    """Kill whatever the agent left running in its tree (a test run it started in the background outlives it and
    starves the runs that follow).  Returns how many processes were killed."""
    n = 0
    for p in pathlib.Path("/proc").glob("[0-9]*"):
        try:
            if os.readlink(p / "cwd").startswith(str(home)):
                os.kill(int(p.name), signal.SIGKILL)
                n += 1
        except OSError:
            continue
    return n


def run_grid(runs, out=RESULTS, **kw) -> None:
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for line in (out.read_text().splitlines() if out.exists() else []):
        try:
            row = json.loads(line)
        except ValueError:                                   # a line cut short by a hard stop
            continue
        if row.get("error") in (None, "timed out"):          # a timeout is a result; any other error is infrastructure
            rows.append(row)
    if out.exists():                                         # drop the rows that will be rerun
        out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    done = {r["id"] for r in rows}
    for i, run in enumerate(runs):
        if run.id in done:
            continue
        rec = run_one(run, **({"timeout": REAL_TIMEOUT} if run.bug in REAL_BUGS else {}) | kw)
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[{i + 1}/{len(runs)}] {run.id}: {'resolved' if rec.get('resolved') else 'NOT resolved'}"
              f" {rec.get('seconds')} s {rec.get('error') or ''} {'SUSPECT ' + str(rec['suspect']) if rec.get('suspect') else ''}",
              flush=True)


if __name__ == "__main__":
    runs = (grid_hard() if "hard" in sys.argv else grid_real57() if "real57" in sys.argv
            else grid_runnable() if "runnable" in sys.argv else grid_fable() if "fable" in sys.argv else grid())
    if "--dry-run" in sys.argv:
        print(f"{len(runs)} runs; first: {runs[0].id}; last: {runs[-1].id}")
    else:
        run_grid(runs, transcripts=ROOT / "results" / "transcripts")
