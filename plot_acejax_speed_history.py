#!/usr/bin/env python3
"""ace-jax speed over time on the silicon accuracy-cost benchmark (FHI deck).

For every ace-jax commit that touched bench/accuracy_cost/results/**.jsonl, reads
all timing rows in that tree and keeps the fastest ace-jax row for linear ACE
o4d20 (the model at the QoI target) in float64, per device (A100 GPU, 128-core
CPU node). Only Sulis rows count (host *.sulis.hpc; the memfrac-artefact rows
are excluded); any LAMMPS mode counts (plain, -tight, -cueq). The JSON keeps
µs/atom-step; the plot shows throughput in million atom-steps per day, so a
speed-up goes up. Steps of at least MIN_SPEEDUP are annotated with the PR number
and title.

    uv run --with matplotlib plot_acejax_speed_history.py --extract ~/gits/ace-jax   # refresh the JSON
    uv run --with matplotlib plot_acejax_speed_history.py                            # redraw from the JSON

Writes figures/acejax-speed-history.json and figures/acejax-speed-history.png.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import textwrap
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "figures" / "acejax-speed-history.json"
OUT = HERE / "figures" / "acejax-speed-history.png"
RESULTS = "bench/accuracy_cost/results"
SIZE, DTYPE = "o4d20", "float64"
MIN_SPEEDUP = 1.25
US_PER_DAY = 86400e6
# Where each GPU label sits (the CPU label goes beside its rise). The x range is only a few
# weeks, so labels right of a rise run into the next one: place them by hand.
GPU_LABEL = {"#103": "below-right", "#118": "above-left"}   # default "above-right"


def throughput(us: float) -> float:
    """µs per atom-step -> million atom-steps per day (so faster plots higher)."""
    return US_PER_DAY / us / 1e6

INK, MUTED, GRID = "#1f2328", "#57606a", "#e6e6e6"
DEVICES = {"gpu": ("A100 GPU", "#2a78d6"), "cpu": ("CPU node, 128 cores", "#e8710a")}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def extract(repo: Path, ref: str) -> dict:
    log = git(repo, "log", ref, "--reverse", "--format=%h|%ad|%s", "--date=iso-strict", "--",
              f"{RESULTS}/*.jsonl", f"{RESULTS}/**/*.jsonl")
    points = []
    for line in log.splitlines():
        sha, date, subject = line.split("|", 2)
        files = [f for f in git(repo, "ls-tree", "-r", "--name-only", sha, RESULTS).splitlines()
                 if f.endswith(".jsonl") and "memfrac-artefact" not in f]
        best: dict[str, tuple[float, str]] = {}
        for f in files:
            for raw in git(repo, "show", f"{sha}:{f}").splitlines():
                try:
                    r = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if not (str(r.get("mode", "")).startswith("lammps") and r.get("status") == "ok"
                        and str(r.get("code", "")).startswith("acejax") and r.get("family") == "ace"
                        and r.get("size") == SIZE and r.get("dtype") == DTYPE
                        and "sulis" in str(r.get("host", ""))):
                    continue
                us = r["step_s"] * 1e6 / r["n_atoms"]
                dev = r["device"]
                if dev not in best or us < best[dev][0]:
                    best[dev] = (us, f.rsplit("/", 1)[-1])
        points.append({"commit": sha, "date": date, "subject": subject,
                       **{dev: round(v[0], 4) for dev, v in best.items()},
                       "rows": {dev: v[1] for dev, v in best.items()}})
    head = git(repo, "rev-parse", "--short", ref).strip()
    return {"source": f"ACEsuit/ace-jax {ref} ({head}): fastest Sulis ace-jax row, linear ACE {SIZE} "
                      f"{DTYPE}, µs/atom-step = step_s * 1e6 / n_atoms, at each commit touching {RESULTS}/**.jsonl",
            "points": points}


def short_title(subject: str) -> tuple[str, str]:
    m = re.search(r"\(#(\d+)\)\s*$", subject)
    pr = f"#{m.group(1)}" if m else ""
    title = re.sub(r"\s*\(#\d+\)\s*$", "", subject)
    title = re.split(r";\s|,\s+and\s|\s\(", title)[0]   # drop trailing clauses and parentheticals
    return pr, title


def plot(d: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    pts = d["points"]
    dates = [datetime.fromisoformat(p["date"]) for p in pts]
    fig, ax = plt.subplots(figsize=(5.6, 3.95), dpi=300)
    for dev, (label, col) in DEVICES.items():
        xs = [t for t, p in zip(dates, pts) if dev in p]
        ys = [throughput(p[dev]) for p in pts if dev in p]
        ax.step(xs, ys, where="post", color=col, lw=2.2, label=label, zorder=3)
        ax.plot(xs, ys, "o", color=col, ms=3.5, zorder=4)
        for i in range(1, len(ys)):
            if ys[i] / ys[i - 1] >= MIN_SPEEDUP:
                p = [q for q in pts if dev in q][i]
                pr, title = short_title(p["subject"])
                text = f"{pr} {ys[i] / ys[i - 1]:.1f}×\n" + "\n".join(textwrap.wrap(title, 14))
                ha = "left"
                where = "beside" if dev == "cpu" else GPU_LABEL.get(pr, "above-right")
                if where == "beside":             # half way up the rise
                    xy, off, va = (xs[i], (ys[i - 1] * ys[i]) ** 0.5), (6, 0), "center"
                elif where == "below-right":      # under the new level
                    xy, off, va = (xs[i], ys[i]), (5, -5), "top"
                elif where == "above-left":       # over the old level, left of the rise
                    xy, off, va, ha = (xs[i], ys[i - 1]), (-5, 5), "bottom", "right"
                else:                             # over the new level
                    xy, off, va = (xs[i], ys[i]), (6, 5), "bottom"
                ax.annotate(text, xy=xy, xytext=off, textcoords="offset points", fontsize=7.2, color=col,
                            va=va, ha=ha, linespacing=1.05, zorder=5)
    ax.set_yscale("log")
    ax.set_ylim(800, 200_000)
    ax.set_yticks([1e3, 3e3, 1e4, 3e4, 1e5])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    ax.set_xlim(dates[0].replace(hour=0, minute=0), dates[-1].replace(hour=23, minute=59))
    ax.set_ylabel(f"linear ACE {SIZE}: million atom-steps / day", fontsize=9.5, color=INK)
    ax.set_xlabel("2026 (date the timing landed in ace-jax)", fontsize=9, color=INK)
    ax.tick_params(labelsize=9.5, colors=MUTED)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5, labelcolor=INK)
    fig.patch.set_alpha(0)
    fig.tight_layout()
    fig.savefig(OUT, dpi=300, transparent=True)
    print("wrote", OUT)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--extract", type=Path, metavar="ACE_JAX_REPO", help="re-read the history from this checkout")
    ap.add_argument("--ref", default="origin/main")
    args = ap.parse_args()
    if args.extract:
        DATA.write_text(json.dumps(extract(args.extract.expanduser(), args.ref), indent=1) + "\n")
        print("wrote", DATA)
    plot(json.loads(DATA.read_text()))


if __name__ == "__main__":
    main()
