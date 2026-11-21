#!/usr/bin/env python3
"""ace-jax speed over time on the silicon accuracy-cost benchmark (FHI deck).

For every ace-jax commit that touched bench/accuracy_cost/results/**.jsonl, reads
all timing rows in that tree and keeps the fastest ace-jax row for linear ACE
o4d20 (the model at the QoI target) in float64 or with the kernel's opt-in
ffi_precision="mixed" (#159: product-basis DAG in float32, the rest float64; dtype stays
"float64"; timed on the CPU only), per device (A100 GPU, 128-core
CPU node). Faint lines track the fastest MACE c16L0 (Symmetrix, not Symmetrix-XL, float64), GRACE-2L
2l_c16 (float64 or grace-runtime mixed) and PACE f2971 (ML-PACE or pace/runtime)
rows the same way. Only Sulis rows count (host *.sulis.hpc; the memfrac-artefact rows
are excluded); any LAMMPS mode counts (plain, -tight, -cueq). The JSON keeps
µs/atom-step; the plot shows throughput in million atom-steps per day, so a
speed-up goes up. Steps of at least MIN_SPEEDUP are annotated with the PR number
and title.

    uv run --with matplotlib plot_acejax_speed_history.py --extract ~/gits/ace-jax   # refresh the JSON
    uv run --with matplotlib plot_acejax_speed_history.py                            # redraw from the JSON

Writes figures/acejax-speed-history.json and figures/acejax-speed-history.png.
--poster writes figures/acejax-speed-history-poster.pdf (A100 panel only, for the A0 poster).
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
# Speed-up labels sit in the empty space of each panel, (date, million atom-steps/day) of the
# label's top-left corner, with an arrow to the top of the step. The x range is only a few weeks,
# so placing them next to the steps crowds them: place them by hand.
LABEL_POS = {"#103:gpu": ("2026-10-14T03:00", 260e3), "#118:gpu": ("2026-10-19T12:00", 345e3),
             "#126:gpu": ("2026-10-26T12:00", 260e3), "#157:gpu": ("2026-11-02T00:00", 260e3),
             "#182:gpu": ("2026-11-10T00:00", 385e3),
             "#112:cpu": ("2026-10-22T00:00", 130e3), "#157:cpu": ("2026-10-31T12:00", 125e3),
             "#159:cpu": ("2026-10-31T12:00", 200e3),   # #157 and #159 landed two hours apart
             "#182:cpu": ("2026-11-10T12:00", 262e3)}
LABEL_WRAP = {"#112": 22, "#182": 22}
RETIME_Y = 100e3   # the GPU panel's note on the comparison codes' retiming, left of their riser
# A PR whose title covers both devices gets a title per panel.
LABEL_TEXT = {"#103:gpu": "DAG product basis", "#112:cpu": "C++ XLA FFI kernel", "#126:gpu": "CUDA kernel",
              "#157:gpu": "CUDA DAG pass without atomic adds", "#157:cpu": "C++ kernel in SIMD lanes",
              "#159:cpu": "opt-in mixed precision",
              "#182:gpu": "coupled product basis, analytic radial", "#182:cpu": "coupled product basis"}


def throughput(us: float) -> float:
    """µs per atom-step -> million atom-steps per day (so faster plots higher)."""
    return US_PER_DAY / us / 1e6

INK, MUTED, GRID = "#1f2328", "#57606a", "#e6e6e6"
EXTEND_DAYS = 3
POSTER_FIGSIZE = (6.4, 3.95)   # as fm_poster in plot_acejax_pareto.py: the two sit side by side
PANELS = {"gpu": "A100 GPU", "cpu": "CPU node, 128 cores"}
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
                          and r.get("size") == SIZE and r.get("dtype") == DTYPE
                          and r.get("ffi_precision") in (None, "mixed")),   # opt-in mixed kernel (#159) counts
    "MACE c16L0": lambda r: (r.get("family") == "mace" and r.get("code") in ("mace", "mace-symx3")   # Symmetrix, not Symmetrix-XL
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
                            prec = f" ffi_precision={r['ffi_precision']}" if r.get("ffi_precision") else ""
                            best[key] = (us, f"{f.rsplit('/', 1)[-1]} {r.get('code')} {r.get('dtype')}{prec}")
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
    fig, axes = plt.subplots(2, 1, figsize=(5.6, 5.0), dpi=300, sharex=True)

    def series(get):
        xs = [t for t, p in zip(dates, pts) if get(p) is not None]
        ys = [throughput(get(p)) for p in pts if get(p) is not None]
        return xs, ys

    for ax, (dev, title) in zip(axes, PANELS.items()):
        top = 0.0
        # faint comparison lines first, so ace-jax draws on top
        jumps = []
        for name, (label, col) in OTHERS.items():
            xs, ys = series(lambda p: p.get("others", {}).get(f"{name}:{dev}"))
            if xs:
                ax.step(xs + [end], ys + [ys[-1]], where="post", color=col, lw=1.5, alpha=0.55, zorder=2)
                top = max(top, *ys)
                jumps += [(ys[i] / ys[i - 1], xs[i]) for i in range(1, len(ys))]
        col = ACE_COLOUR
        xs, ys = series(lambda p: p.get(dev))
        top = max(top, *ys)
        ax.step(xs + [end], ys + [ys[-1]], where="post", color=col, lw=2.4, zorder=3)
        ax.plot(xs, ys, "o", color=col, ms=3.2, zorder=4)
        for i in range(1, len(ys)):
            if ys[i] / ys[i - 1] >= MIN_SPEEDUP:
                p = [q for q in pts if q.get(dev) is not None][i]
                pr, title_ = short_title(p["subject"])
                title_ = LABEL_TEXT.get(f"{pr}:{dev}", title_)
                text = f"{pr} {ys[i] / ys[i - 1]:.1f}×\n" + "\n".join(textwrap.wrap(title_, LABEL_WRAP.get(pr, 16)))
                tx, ty = LABEL_POS[f"{pr}:{dev}"]
                ax.annotate(text, xy=(xs[i], ys[i]), xytext=(datetime.fromisoformat(tx), ty), textcoords="data",
                            fontsize=7.2, color=col, va="top", ha="left", linespacing=1.05, zorder=5,
                            arrowprops=dict(arrowstyle="-", color=col, lw=0.7, alpha=0.6, shrinkA=2, shrinkB=2,
                                            relpos=(0.15, 0)))
        if jumps and dev == "gpu":   # the comparison codes all move in one retiming PR: label it once
            t = max(jumps)[1]
            pr, _ = short_title(pts[dates.index(t)]["subject"])
            ax.annotate(f"{pr} retiming: Symmetrix 0.3.0,\ngrace-runtime, pace/runtime", xy=(t, RETIME_Y),
                        xytext=(-5, 0), textcoords="offset points", ha="right", va="center", fontsize=7.0,
                        color=MUTED, linespacing=1.05)
        ax.set_ylim(0, top * 1.12)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v else "0"))
        ax.set_title(title, loc="left", fontsize=10, color=INK, fontweight="bold")
        ax.tick_params(labelsize=9, colors=MUTED)
        ax.grid(True, which="major", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(MUTED)
        ax.set_ylabel("million atom-steps / day", fontsize=8.5, color=INK)
    ax = axes[-1]
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    ax.set_xlim(dates[0].replace(hour=0, minute=0), end)
    ax.set_xlabel("2026 (date the timing landed in ace-jax)", fontsize=9, color=INK)
    handles = [Line2D([], [], color=ACE_COLOUR, lw=2.4, label=f"ace-jax, linear ACE {SIZE}")]
    handles += [Line2D([], [], color=c, lw=1.5, alpha=0.55, label=lab) for lab, c in OTHERS.values()]
    axes[1].legend(handles=handles, loc="upper left", frameon=False, fontsize=7, labelcolor=INK, ncol=2,
                   handlelength=1.8, columnspacing=1.0, borderaxespad=0.1)
    fig.patch.set_alpha(0)
    fig.tight_layout(h_pad=0.8)
    fig.savefig(OUT, dpi=300, transparent=True)
    print("wrote", OUT)


def plot_poster(d: dict, out: Path) -> None:
    """A0 poster: the A100 panel alone, vector, white background, type sized as in
    plot_acejax_pareto.py --poster (placed 182 mm wide beside that figure). Steps carry only their
    speed-up; MACE is the one comparison line that is labelled."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from datetime import timedelta

    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["font.family"] = ["Arial", "Helvetica", "DejaVu Sans"]
    fs = 1.95
    pts = d["points"]
    dates = [datetime.fromisoformat(p["date"]) for p in pts]
    end = dates[-1] + timedelta(days=EXTEND_DAYS)
    fig, ax = plt.subplots(figsize=POSTER_FIGSIZE)
    for name, (_, col) in OTHERS.items():
        xy = [(t, throughput(p["others"][f"{name}:gpu"])) for t, p in zip(dates, pts) if f"{name}:gpu" in p.get("others", {})]
        xs, ys = [t for t, _ in xy], [y for _, y in xy]
        ax.step(xs + [end], ys + [ys[-1]], where="post", color=col, lw=2.2, alpha=0.5, zorder=2)
        if name.startswith("MACE"):
            ax.text(datetime.fromisoformat("2026-11-11T00:00"), ys[-1] * 1.03, "MACE", ha="left", va="bottom",
                    fontsize=9 * fs, color=col)
    xs, ys = dates, [throughput(p["gpu"]) for p in pts]
    ax.step(xs + [end], ys + [ys[-1]], where="post", color=ACE_COLOUR, lw=4.5, zorder=3)
    for i in range(1, len(ys)):
        if ys[i] / ys[i - 1] >= MIN_SPEEDUP:
            tall = ys[i] - ys[i - 1] > 100e3   # a tall riser carries its label half-way up
            ax.text(xs[i] - timedelta(hours=10), (ys[i] + ys[i - 1]) / 2 if tall else ys[i - 1] + 12e3,
                    f"{ys[i] / ys[i - 1]:.1f}×", ha="right", va="center" if tall else "bottom", fontsize=9 * fs,
                    color=ACE_COLOUR, fontweight="bold")
    ax.text(datetime.fromisoformat("2026-10-27T00:00"), 150e3, "linear ACE\n(ace-jax)", ha="left", va="bottom",
            fontsize=9 * fs, color=ACE_COLOUR, linespacing=0.95)
    ax.set_ylim(0, 380e3)
    ax.set_yticks([0, 100e3, 200e3, 300e3])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v else "0"))
    ax.set_ylabel("million atom-steps\nper day, one GPU", fontsize=10.5 * fs, color=INK)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
    ax.set_xlim(dates[0].replace(hour=0, minute=0), end)
    ax.tick_params(labelsize=9 * fs, colors=MUTED)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    fig.tight_layout(pad=0.3)
    fig.savefig(out, facecolor="white")
    print("wrote", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--extract", type=Path, metavar="ACE_JAX_REPO", help="re-read the history from this checkout")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--poster", action="store_true", help="A100 panel as a vector figure for the A0 poster")
    args = ap.parse_args()
    if args.poster:
        plot_poster(json.loads(DATA.read_text()), HERE / "figures" / "acejax-speed-history-poster.pdf")
        return
    if args.extract:
        DATA.write_text(json.dumps(extract(args.extract.expanduser(), args.ref), indent=1) + "\n")
        print("wrote", DATA)
    plot(json.loads(DATA.read_text()))


if __name__ == "__main__":
    main()
