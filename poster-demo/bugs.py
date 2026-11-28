"""The demo's throwaway ace-jax tree: prepare it, plant a bug (three for the demo, a harder one for the experiment), reset it.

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
PIN_REAL57 = "227fef88"               # ace-jax main just before the fix of #57: the real bug, nothing planted
FIX_REAL57 = "11e880d3"               # the fix; its new tests are the judge for bug 5 and are never shown to an agent
JUDGE = ROOT / ".acejax-judge"

# Never touch ~/.cache/ace-jax: a planted bug would write wrong coupling tables into it.
# The compiled-kernel cache is kept inside this folder for the same reason.
ENV = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | {
    "ACEJAX_COUPLING_CACHE": "none", "ACEJAX_FFI_CACHE": str(ROOT / ".cache" / "ffi")}
PROBE = ROOT / "probe.py"

# What a tree handed to an agent contains.  ace-jax's docs, changelog, notes and its own agent instructions are
# left out: they include a post-mortem of the real bug that bug 1 re-creates.
KEEP = ("src", "fixtures", "pyproject.toml", "uv.lock", "hatch_build.py", "LICENSE")

_IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")


@dataclasses.dataclass(frozen=True)
class Bug:
    key: str
    title: str
    file: str
    old: str
    new: str
    law: str
    also: tuple = ()        # further (old, new) edits in the same file that belong to the same mistake
    demo: bool = True       # has a button in the notebook
    pin: str | None = None  # export the tree from this commit, not PIN (with empty old/new: nothing is planted)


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
    # The harder one, for the experiment only.  A wrong three-term recurrence for the associated Legendre functions,
    # written the same way in both places it appears and in the comments beside them, as an author who believed it
    # would have.  m = 0 is unaffected (the Legendre polynomials are right); the first wrong harmonic is l = 3, m = 1.
    4: Bug("harmonics", "Wrong spherical-harmonic recurrence", "src/ace_jax/eval/harmonics.py",
           "                            - (l + m - 1) * Rbar[(l - 2, m)]) / (l - m)\n",
           "                            - (l - m - 1) * Rbar[(l - 2, m)]) / (l - m)\n",
           "Energy must not change when the atoms are rotated",
           also=(("#   Rbar_l^m     = [(2l-1) u Rbar_{l-1}^m - (l+m-1) Rbar_{l-2}^m] / (l-m)",
                  "#   Rbar_l^m     = [(2l-1) u Rbar_{l-1}^m - (l-m-1) Rbar_{l-2}^m] / (l-m)"),
                 ("S_l^m = [(2l-1) z S_{l-1}^m - (l+m-1) r^2 S_{l-2}^m] / (l-m).",
                  "S_l^m = [(2l-1) z S_{l-1}^m - (l-m-1) r^2 S_{l-2}^m] / (l-m)."),
                 ("- (l + m - 1) * r2 * S[(l - 2, m)]) / (l - m)", "- (l - m - 1) * r2 * S[(l - 2, m)]) / (l - m)")),
           demo=False),
    # The real bug behind ace-jax #57, as it stood: the tree is ace-jax at the commit before the fix.  Nothing is
    # planted and there is no wrong line to restore: the coupling library returns its columns in one order, the AA
    # products are evaluated in another, and nothing aligned them.  Every test of that tree passes.
    5: Bug("real57", "The real bug behind ace-jax #57", "src/ace_jax/basis/coupling.py", "", "",
           "Energy must not change when the atoms are rotated", demo=False, pin=PIN_REAL57),
}
DEMO_BUGS = {n: b for n, b in BUGS.items() if b.demo}


def _run(cmd, cwd, **kw):
    return subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, **kw)


def prepare(work: pathlib.Path = WORK) -> pathlib.Path:
    """Clone ace-jax (once), export PIN without .git, and build `work` with its own environment.  Idempotent."""
    if not CLONE.exists():
        r = _run(["gh", "repo", "clone", "ACEsuit/ace-jax", str(CLONE), "--", "-q"], ROOT)
        if r.returncode:
            raise RuntimeError(f"could not clone ace-jax: {r.stderr.strip()}")
    pin_tree(PIN)
    if not work.exists():
        export_tree(work)
    return work


def pin_tree(pin: str | None = None) -> pathlib.Path:
    """The pristine export of a commit (PIN by default), made on first use.  Needs the clone."""
    pin = pin or PIN
    dest = PIN_TREE if pin == PIN else ROOT / f".acejax-pin-{pin}"
    if not dest.exists():
        tmp = dest.with_name(dest.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        r = subprocess.run(f"git -C '{CLONE}' archive {pin} | tar -x -C '{tmp}'", shell=True, capture_output=True, text=True)
        if r.returncode or not (tmp / "src").exists():
            raise RuntimeError(f"could not export ace-jax {pin}: {r.stderr.strip()}")
        tmp.rename(dest)
    return dest


def export_tree(dest: pathlib.Path, tests: bool = True, probe: bool = True, pin: str | None = None) -> pathlib.Path:
    """A fresh, minimal ace-jax tree at `dest` with its own environment (needs prepare() to have run once)."""
    ref = pin_tree(pin)
    dest.mkdir(parents=True)
    for name in KEEP + (("tests",) if tests else ()):
        src = ref / name
        if not src.exists():                                 # an older commit lacks hatch_build.py
            continue
        (shutil.copytree(src, dest / name, ignore=_IGNORE) if src.is_dir() else shutil.copy(src, dest / name))
    (dest / "README.md").write_text("# ace-jax\n\nFit and evaluate ACE interatomic potentials in Python/JAX.\n")
    if probe:
        shutil.copy(PROBE, dest / "probe.py")
    r = _run(["uv", "sync", "-q"], dest)
    if r.returncode:
        raise RuntimeError(f"uv sync failed in {dest}: {r.stderr.strip()[-400:]}")
    return dest


def reset(work: pathlib.Path = WORK) -> None:
    """Put src/, tests/ and the tree's copy of the probe back exactly as they should be, whatever was done to them."""
    for d in ("src", "tests"):
        shutil.rmtree(work / d, ignore_errors=True)
        shutil.copytree(PIN_TREE / d, work / d, ignore=_IGNORE)
    shutil.copy(PROBE, work / "probe.py")


def plant(n: int, work: pathlib.Path = WORK) -> None:
    """Reset, then apply bug n and nothing else."""
    reset(work)
    apply_bug(n, work)


def apply_bug(n: int, work: pathlib.Path) -> None:
    """The edit alone, on a tree known to be clean (plant() is the safe entry point for the demo tree)."""
    bug = BUGS[n]
    f = work / bug.file
    s = f.read_text()
    for old, new in ((bug.old, bug.new),) + tuple(bug.also):
        if s.count(old) != 1:
            raise ValueError(f"bug {n}: anchor found {s.count(old)} times in {bug.file}")
        s = s.replace(old, new)
    f.write_text(s)


def judge_real57(tree: pathlib.Path) -> dict:
    """The verdict on a tree that started at PIN_REAL57: do the tests that the real fix added pass on it?
    The tree's tests/ is first put back to the pinned state, so nothing an agent did there counts.  `core` is rotation
    and permutation invariance of four built bases, the same after an npz round trip, and per-column parity with the
    basis exported from ACEpotentials (so invariant but wrong values do not pass).  `gamma` (the smoothness prior
    names the channels each column evaluates) is reported but is not part of "resolved".  The fix's two remaining
    tests name its own new function and are not used."""
    ref = pin_tree(PIN_REAL57)
    JUDGE.mkdir(exist_ok=True)
    src = JUDGE / "test_basis_invariance.py"
    if not src.exists():
        r = subprocess.run(["git", "-C", str(CLONE), "show", f"{FIX_REAL57}:tests/test_basis_invariance.py"],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"could not read the judge tests: {r.stderr.strip()}")
        src.write_text(r.stdout)
    shutil.rmtree(tree / "tests", ignore_errors=True)
    shutil.copytree(ref / "tests", tree / "tests", ignore=_IGNORE)
    shutil.copy(src, tree / "tests" / "test_basis_invariance.py")
    out = {}
    for key, sel in (("core", "rotation_and_permutation or npz_roundtrip or descriptors_match"), ("gamma", "gamma_matches")):
        r = _run(["uv", "run", "-q", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_basis_invariance.py", "-k", sel],
                 tree, timeout=600)
        out[key] = r.returncode == 0 and " passed" in r.stdout and " failed" not in r.stdout
    return out


def planted(work: pathlib.Path = WORK) -> int | None:
    for n, bug in BUGS.items():
        if not bug.old:                                      # nothing is planted for the real bug
            continue
        s = (work / bug.file).read_text() if (work / bug.file).exists() else ""
        if bug.new in s and bug.old not in s:
            return n
    return None


def diff(work: pathlib.Path = WORK) -> str:
    """Unified diff of src/ against the pinned source; empty when clean."""
    r = subprocess.run(["diff", "-ru", "-x", "__pycache__", "src", str(work / "src")], cwd=PIN_TREE,
                       capture_output=True, text=True)
    return r.stdout.replace(str(work) + "/", "")


def run_probe(work: pathlib.Path = WORK, probe: pathlib.Path = PROBE, timeout: float = 300) -> dict:
    """Run the physics probe on `work` in its own environment and return its JSON.  Never raises: if the
    probe cannot run or prints nothing usable, every check comes back red with the reason.  The judge is always
    this folder's probe.py; the copy inside the tree is only for the agent to run."""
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
