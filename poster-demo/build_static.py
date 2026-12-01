"""Build the recorded, serverless page (static/demo_static.py) for GitHub Pages.

    uv run python build_static.py            # record the checks, collect static/public/, export to static/site/
    uv run python build_static.py --no-probe # keep the recorded checks already in static/public/

Records probe.py on the pinned tree with nothing planted and with each demo bug, so the four states shown on the
page come from one tree on one machine.  Leaves work/ reset.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys

import bugs

ROOT = pathlib.Path(__file__).resolve().parent
STATIC = ROOT / "static"
PUBLIC = STATIC / "public"


def record_probes() -> None:
    bugs.prepare()
    try:
        for n in (0, *bugs.DEMO_BUGS):
            bugs.reset()
            if n:
                bugs.plant(n)
            res = bugs.run_probe()
            failing = sorted(k for k, c in res["checks"].items() if not c["ok"])
            if res.get("seconds") is None or bool(failing) != bool(n):
                raise RuntimeError(f"probe for state {n} is not usable: failing {failing}")
            (PUBLIC / f"probe_{n}.json").write_text(json.dumps(res))
            print(f"probe_{n}.json: failing {failing or 'nothing'}")
    finally:
        bugs.reset()


def collect() -> None:
    (PUBLIC / "bugs.json").write_text(json.dumps({n: {"title": b.title, "law": b.law} for n, b in bugs.DEMO_BUGS.items()}))
    shutil.copy(ROOT / "views.py", PUBLIC / "views.py.txt")
    shutil.copy(ROOT / "results" / "guards.png", PUBLIC / "guards.png")
    for n in bugs.DEMO_BUGS:
        shutil.copy(ROOT / "recordings" / f"bug{n}.jsonl", PUBLIC / f"bug{n}.jsonl")


def export(out: pathlib.Path) -> None:
    shutil.rmtree(out, ignore_errors=True)               # this script's own output: start clean
    subprocess.run(["uvx", "marimo@0.26.0", "export", "html-wasm", str(STATIC / "demo_static.py"), "-o", str(out),
                    "--mode", "run", "--no-show-code", "-f"], check=True)
    sys.path.insert(0, str(STATIC))
    import postprocess
    postprocess.finish(out)                              # no bulk preloads, retry on a failed load, ?debug=1 overlay


if __name__ == "__main__":
    PUBLIC.mkdir(parents=True, exist_ok=True)
    if "--no-probe" not in sys.argv:
        record_probes()
    collect()
    export(STATIC / "site")
    print(STATIC / "site" / "index.html")
