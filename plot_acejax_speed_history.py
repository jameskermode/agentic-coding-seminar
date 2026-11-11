#!/usr/bin/env python3
"""ace-jax speed over time on the silicon accuracy-cost benchmark (FHI deck).

For every ace-jax commit that touched bench/accuracy_cost/results/**.jsonl, reads
all timing rows in that tree and keeps the fastest ace-jax row for linear ACE
o4d20 (the model at the QoI target) in float64, per device (A100 GPU, 128-core
CPU node). Faint lines track the fastest MACE c16L0 (Symmetrix, float64), GRACE-2L
2l_c16 (float64 or grace-runtime mixed) and PACE f2971 (ML-PACE or pace/runtime)
rows the same way. Only Sulis rows count (host *.sulis.hpc; the memfrac-artefact rows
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
EXTEND_DAYS = 3
LINESTYLE = {"gpu": "-", "cpu": "--"}
ACE_COLOUR = "#2a78d6"
OTHERS = {   # SERIES name -> (legend label, colour); colours as in plot_acejax_pareto.py
    "MACE c16L0": ("MACE c16L0 (Symmetrix)", "#4a3aa7"),
    "GRACE-2L 2l_c16": ("GRACE-2L 2l_c16", "#a0522d"),
    "PACE f2971": ("PACE f2971", "#d49000"),
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


# Series tracked over time: name -> row filter. "ace-jax" is the headline line; the others are
# drawn faint for comparison, each family's model at or nearest the QoI target, fastest code.
SERIES = {
    "ace-jax": lambda r: (str(r.get("code", "")).startswith("acejax") and r.get("family") == "ace"
                          and r.get("size") == SIZE and r.get("dtype") == DTYPE),
    "MACE c16L0": lambda r: (r.get("family") == "mace" and r.get("code") in ("mace", "mace-xl", "mace-symx3")
                             and r.get("size") == "c16L0" and r.get("dtype") == "float64"),
    "GRACE-2L 2l_c16": lambda r: (r.get("family") == "grace_2l" and str(r.get("size", "")).startswith("2l_c16")),
    "PACE f2971": lambda r: (r.get("family") == "pace" and r.get("code") in ("mlpace", "pace-rt")
                             and r.get("size") == "f2971" and r.get("dtype") == "float64"),
}


def extract(repo: Path, ref: str) -> dict:
    log = git(repo, "log", ref, "--reverse", "--format=%h|%ad|%s", "--date=iso-strict", "--",
              f"{RESULTS}/*.jsonl", f"{RESULTS}/**/*.jsonl")
    points = []
    for line in log.splitlines():
        sha, date, subject = line.split("|", 2)
        files = [f for f in git(repo, "ls-tree", "-r", "--name-only", sha, RESULTS).splitlines()
                 if f.endswith(".jsonl") and "memfrac-artefact" not in f]
        best: dict[str, tuple[float, str]] = {}   # "<series>:<device>" -> (µs/atom-step, file)
        for f in files:
            for raw in git(repo, "show", f"{sha}:{f}").splitlines():
                try:
                    r = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if not (str(r.get("mode", "")).startswith("lammps") and r.get("status") == "ok"
                        and "sulis" in str(r.get("host", "")) and r.get("step_s")):
                    continue
                for name, keep in SERIES.items():
                    if keep(r):
                        key = f"{name}:{r['device']}"
                        us = r["step_s"] * 1e6 / r["n_atoms"]
                        if key not in best or us < best[key][0]:
                            best[key] = (us, f"{f.rsplit('/', 1)[-1]} {r.get('code')} {r.get('dtype')}")
        ace = {k.split(":")[1]: v for k, v in best.items() if k.startswith("ace-jax:")}
        points.append({"commit": sha, "date": date, "subject": subject,
                       **{dev: round(v[0], 4) for dev, v in ace.items()},
                       "others": {k: round(v[0], 4) for k, v in best.items() if not k.startswith("ace-jax:")},
                       "rows": {k: v[1] for k, v in best.items()}})
    head = git(repo, "rev-parse", "--short", ref).strip()
    return {"source": f"ACEsuit/ace-jax {ref} ({head}): fastest Sulis row per series and device "
                      f"(ace-jax: linear ACE {SIZE} {DTYPE}; others: see SERIES in plot_acejax_speed_history.py), "
                      f"µs/atom-step = step_s * 1e6 / n_atoms, at each commit touching {RESULTS}/**.jsonl",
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
    from datetime import timedelta
    from matplotlib.lines import Line2D

    pts = d["points"]
    dates = [datetime.fromisoformat(p["date"]) for p in pts]
    end = dates[-1] + timedelta(days=EXTEND_DAYS)   # carry the last level on, so the final jumps show
    fig, ax = plt.subplots(figsize=(5.6, 3.95), dpi=300)

    def series(get):
        xs = [t for t, p in zip(dates, pts) if get(p) is not None]
        ys = [throughput(get(p)) for p in pts if get(p) is not None]
        return xs, ys

    # faint comparison lines first, so ace-jax draws on top
    for name, (label, col) in OTHERS.items():
        for dev, ls in LINESTYLE.items():
            xs, ys = series(lambda p: p.get("others", {}).get(f"{name}:{dev}"))
            if xs:
                ax.step(xs + [end], ys + [ys[-1]], where="post", color=col, lw=1.4, ls=ls, alpha=0.55, zorder=2)

    # label the comparison lines' biggest jump (all of them move in one retiming PR)
    jumps = []
    for name in OTHERS:
        for dev in LINESTYLE:
            xs, ys = series(lambda p: p.get("others", {}).get(f"{name}:{dev}"))
            jumps += [(ys[i] / ys[i - 1], i, xs[i]) for i in range(1, len(ys))]
    if jumps:
        _, _, t = max(jumps)
        p = pts[dates.index(t)]
        pr, _ = short_title(p["subject"])
        ax.annotate(f"{pr} retiming:\nSymmetrix 0.3.0,\ngrace-runtime,\npace/runtime", xy=(t, 1.7e5), xytext=(-5, 0),
                    textcoords="offset points", ha="right", va="center", fontsize=7.0, color=MUTED, linespacing=1.05)

    col = ACE_COLOUR
    for dev, ls in LINESTYLE.items():
        xs, ys = series(lambda p: p.get(dev))
        ax.step(xs + [end], ys + [ys[-1]], where="post", color=col, lw=2.4, ls=ls, zorder=3)
        ax.plot(xs, ys, "o", color=col, ms=3.2, zorder=4)
        for i in range(1, len(ys)):
            if ys[i] / ys[i - 1] >= MIN_SPEEDUP:
                p = [q for q in pts if q.get(dev) is not None][i]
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
    ax.set_ylim(800, 400_000)
    ax.set_yticks([1e3, 3e3, 1e4, 3e4, 1e5, 3e5])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    ax.set_xlim(dates[0].replace(hour=0, minute=0), end)
    ax.set_ylabel("million atom-steps / day", fontsize=9.5, color=INK)
    ax.set_xlabel("2026 (date the timing landed in ace-jax)", fontsize=9, color=INK)
    ax.tick_params(labelsize=9.5, colors=MUTED)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    handles = [Line2D([], [], color=ACE_COLOUR, lw=2.4, label=f"ace-jax, linear ACE {SIZE}")]
    handles += [Line2D([], [], color=c, lw=1.4, alpha=0.55, label=lab) for lab, c in OTHERS.values()]
    handles += [Line2D([], [], color=MUTED, lw=1.4, ls=LINESTYLE["gpu"], label="A100 GPU"),
                Line2D([], [], color=MUTED, lw=1.4, ls=LINESTYLE["cpu"], label="CPU node, 128 cores")]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=6.6, labelcolor=INK, ncol=2,
              handlelength=2.2, columnspacing=1.0)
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
