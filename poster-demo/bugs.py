"""The demo's throwaway ace-jax tree: prepare it, plant one of three bugs, reset it.

Everything stays under poster-demo/.  The tree has no .git, so an agent cannot find a planted bug
with `git diff`; the pristine copy it is compared against lives beside it in .acejax-pin/.
"""
from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
CLONE = ROOT / ".acejax-src"          # git clone (never handed to the agent)
PIN_TREE = ROOT / ".acejax-pin"       # pristine export of PIN, the reference for reset() and diff()
WORK = ROOT / "work"                  # the tree the probe and the agent run in
PIN = "5ad7c0b"

# Never touch ~/.cache/ace-jax: a planted bug would write wrong coupling tables into it.
ENV = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | {"ACEJAX_COUPLING_CACHE": "none"}

_IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")


@dataclasses.dataclass(frozen=True)
class Bug:
    key: str
    title: str
    file: str
    old: str
    new: str
    law: str


BUGS = {
    1: Bug("symmetry", "Scrambled symmetry coupling", "src/ace_jax/basis/coupling.py",
           "    A2B = np.asarray(cpl.A2B)[:, perm]\n",
           "    A2B = np.asarray(cpl.A2B)[:, np.argsort(perm)]\n",
           "Energy must not change when the atoms are rotated"),
    2: Bug("stress", "Flipped stress sign", "src/ace_jax/eval/edge_model.py",
           ".at[receivers].add(-g_r))\n        return E, F, -g_eps\n",
           ".at[receivers].add(-g_r))\n        return E, F, g_eps\n",
           "Stress is minus the derivative of the energy with strain"),
    3: Bug("force", "Wrong force", "src/ace_jax/eval/edge_model.py",
           "             .at[senders].add(g_r).at[receivers].add(-g_r))\n        return E, F, -g_eps",
           "             .at[senders].add(-g_r).at[receivers].add(g_r))\n        return E, F, -g_eps",
           "Force is minus the derivative of the energy with position"),
}


def _run(cmd, cwd, **kw):
    return subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, **kw)


def prepare(work: pathlib.Path = WORK) -> pathlib.Path:
    """Clone ace-jax (once), export PIN without .git, and build `work` with its own environment.  Idempotent."""
    if not CLONE.exists():
        r = _run(["gh", "repo", "clone", "ACEsuit/ace-jax", str(CLONE), "--", "-q"], ROOT)
        if r.returncode:
            raise RuntimeError(f"could not clone ace-jax: {r.stderr.strip()}")
    if not PIN_TREE.exists():
        tmp = PIN_TREE.with_name(PIN_TREE.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        r = subprocess.run(f"git -C '{CLONE}' archive {PIN} | tar -x -C '{tmp}'", shell=True, capture_output=True, text=True)
        if r.returncode or not (tmp / "src").exists():
            raise RuntimeError(f"could not export ace-jax {PIN}: {r.stderr.strip()}")
        tmp.rename(PIN_TREE)
    if not work.exists():
        shutil.copytree(PIN_TREE, work, ignore=_IGNORE)
    if not (work / ".venv").exists():
        r = _run(["uv", "sync", "-q"], work)
        if r.returncode:
            raise RuntimeError(f"uv sync failed in {work}: {r.stderr.strip()[-400:]}")
    return work


def reset(work: pathlib.Path = WORK) -> None:
    """Put src/ and tests/ back exactly as pinned, whatever was done to them."""
    for d in ("src", "tests"):
        shutil.rmtree(work / d, ignore_errors=True)
        shutil.copytree(PIN_TREE / d, work / d, ignore=_IGNORE)


def plant(n: int, work: pathlib.Path = WORK) -> None:
    """Reset, then apply bug n and nothing else."""
    bug = BUGS[n]
    reset(work)
    f = work / bug.file
    s = f.read_text()
    if s.count(bug.old) != 1:
        raise ValueError(f"bug {n}: anchor found {s.count(bug.old)} times in {bug.file}")
    f.write_text(s.replace(bug.old, bug.new))


def planted(work: pathlib.Path = WORK) -> int | None:
    for n, bug in BUGS.items():
        s = (work / bug.file).read_text() if (work / bug.file).exists() else ""
        if bug.new in s and bug.old not in s:
            return n
    return None


def diff(work: pathlib.Path = WORK) -> str:
    """Unified diff of src/ against the pinned source; empty when clean."""
    r = subprocess.run(["diff", "-ru", "-x", "__pycache__", "src", str(work / "src")], cwd=PIN_TREE,
                       capture_output=True, text=True)
    return r.stdout.replace(str(work) + "/", "")


PROBE = ROOT / "probe.py"


def run_probe(work: pathlib.Path = WORK, probe: pathlib.Path = PROBE, timeout: float = 300) -> dict:
    """Run the physics probe on `work` in its own environment and return its JSON.  Never raises: if the
    probe cannot run or prints nothing usable, every check comes back red with the reason."""
    try:
        r = _run(["uv", "run", "-q", "python", str(probe)], work, timeout=timeout)
        lines = [l for l in r.stdout.splitlines() if l.strip()]
        res = json.loads(lines[-1])
        if not isinstance(res, dict) or "checks" not in res:
            raise ValueError("no checks in probe output")
        return res
    except Exception as e:
        why = f"probe did not run: {type(e).__name__}: {str(e)[:160]}"
        return {"checks": {k: {"ok": False, "value": None, "tol": None, "unit": "", "message": why}
                           for k in ("forces", "stress", "rotation")}, "seconds": None}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "prepare"
    if cmd == "prepare":
        print(prepare())
    elif cmd == "reset":
        reset()
    elif cmd == "probe":
        print(json.dumps(run_probe()["checks"], indent=1))
    elif cmd == "plant":
        plant(int(sys.argv[2]))
    else:
        sys.exit("usage: bugs.py prepare | reset | plant N")
