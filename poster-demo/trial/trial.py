#!/usr/bin/env python3
"""Trial harness: trial.py <bug 1|2|3> <run-label>.  Exports a clean tree, plants a bug, times the red
check, runs claude -p on it, then verifies tests untouched and the check green."""
import json, pathlib, shutil, subprocess, sys, time, filecmp
D = pathlib.Path(__file__).parent
SRC = D / "ace-jax"
BUGS = {
 1: dict(name="scrambled coupling columns", file="src/ace_jax/basis/coupling.py",
         old="    A2B = np.asarray(cpl.A2B)[:, perm]\n", new="    A2B = np.asarray(cpl.A2B)[:, np.argsort(perm)]\n",
         check="tests/test_basis_invariance.py -k rotation_and_permutation"),
 2: dict(name="flipped virial sign", file="src/ace_jax/eval/edge_model.py",
         old=".at[receivers].add(-g_r))\n        return E, F, -g_eps\n", new=".at[receivers].add(-g_r))\n        return E, F, g_eps\n",
         check="tests/test_efv.py -k 'energy_forces_virial or virial_sign'"),
 3: dict(name="wrong force", file="src/ace_jax/eval/edge_model.py",
         old="             .at[senders].add(g_r).at[receivers].add(-g_r))\n        return E, F, -g_eps",
         new="             .at[senders].add(g_r).at[receivers].add(g_r))\n        return E, F, -g_eps",
         check="tests/test_efv.py -k 'energy_forces_virial or virial_sign'"),
}
def sh(cmd, cwd, **kw):
    t = time.time(); r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, **kw)
    return r, time.time() - t
n, label = int(sys.argv[1]), sys.argv[2]
import os; os.environ["ACEJAX_COUPLING_CACHE"] = "none"   # never touch ~/.cache/ace-jax: a planted bug would poison it
b = BUGS[n]
W = D / f"work-{n}-{label}"
if W.exists(): shutil.rmtree(W)
shutil.copytree(SRC, W, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
shutil.copytree(SRC / ".venv", W / ".venv", symlinks=True) if False else None
f = W / b["file"]; s = f.read_text(); assert s.count(b["old"]) == 1, "bug anchor"; f.write_text(s.replace(b["old"], b["new"]))
check = f"uv run -q pytest -q -x {b['check']}"
out = {"bug": n, "name": b["name"], "label": label}
r, t = sh(check, W); out["red_cold_s"] = round(t, 1); out["red_cold_failed"] = r.returncode != 0
r, t = sh(check, W); out["red_warm_s"] = round(t, 1); out["red_warm_failed"] = r.returncode != 0
out["red_tail"] = [l for l in r.stdout.splitlines() if l.startswith(("E ", "FAILED"))][:4]
prompt = (f"A physics check in this repository is failing:\n\n    {check}\n\n"
          "Find the cause in the library code under src/ and fix it there. Do not edit anything under tests/ "
          "and do not change any tolerance. Rerun the check to confirm it passes, then stop and explain the "
          "bug in two sentences.")
if "--no-agent" not in sys.argv:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--setting-sources", "project", "--allowedTools", "Bash(uv run:*)", "Read", "Edit", "Grep", "Glob"]
    model = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--model=")), None)
    if model: cmd += ["--model", model]; out["model_requested"] = model
    t = time.time(); r = subprocess.run(cmd, cwd=W, capture_output=True, text=True, timeout=900); out["agent_s"] = round(time.time() - t, 1)
    (D / f"agent-{n}-{label}.json").write_text(r.stdout + "\n" + r.stderr)
    try:
        j = json.loads(r.stdout); out["models_used"] = {k: round(v.get("costUSD", 0), 3) for k, v in (j.get("modelUsage") or {}).items()}; out.update(turns=j.get("num_turns"), cost=j.get("total_cost_usd"), result=(j.get("result") or "")[:400], is_error=j.get("is_error"))
    except Exception as e:
        out["agent_parse_error"] = str(e); out["agent_raw"] = (r.stdout + r.stderr)[:400]
    r, t = sh(check, W); out["green_after"] = r.returncode == 0
    dc = filecmp.dircmp(SRC / "tests", W / "tests", ignore=["__pycache__"])
    def changed(d, p=""):
        o = [p + x for x in d.diff_files + d.right_only + d.left_only]
        for k, sd in d.subdirs.items(): o += changed(sd, p + k + "/")
        return o
    out["tests_changed"] = changed(dc)
    r, _ = sh(f"diff -ru -x .venv -x __pycache__ -x .pytest_cache {SRC}/src {W}/src", D); out["src_diff_vs_clean"] = r.stdout[:600]
print(json.dumps(out, indent=1))
