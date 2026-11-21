#!/usr/bin/env python3
"""Slide-sized cut of ace-jax's silicon accuracy-cost figure (A100 cost) for the
CECAM deck: four ladders, larger text. Linear ACE is timed with ace-jax's CUDA
kernel (ace-jax PR 126, released in 0.5.0), not the XLA program.

Reads figures/acejax-si-pareto-a100.json (the points extracted from ace-jax's
bench/si_qoi/plot_cost.py; see its "source" field) and writes
figures/acejax-si-pareto-a100.png (panel B: QoI error, the CECAM figure) or,
with --two-panel, figures/acejax-si-pareto-a100-2panel.png (force RMSE and QoI
error side by side, each panel about square, adding NEP and GRACE-1L/-2L).
--stacked draws the same two panels one above the other (a tall figure for a
full-height slide column). --data reads another points file; the outputs are
then named after its stem (<stem>.png, <stem>-2panel.png, <stem>-stacked.png).
figures/acejax-si-pareto-a100-2026-11.json holds the timings after ace-jax
PR 152 (GRACE in grace-runtime, MACE in Symmetrix 0.3.0) for the FHI deck.
figures/acejax-si-pareto-a100-2026-12.json adds the foundation models of ace-jax
PR 165 (MACE-MH-1, GRACE-OMAT; zero-shot and fine-tuned; see its "source_fm").
--fm draws them on the stacked canvas (<stem>-fm.png, CPU over A100, FHI deck);
--poster draws the A100 panel alone as a vector figure with type sized for the
A0 poster (figures/acejax-si-pareto-poster.pdf).

    uv run --with matplotlib plot_acejax_pareto.py [--two-panel | --stacked | --uq-front | --fm | --poster] [--data FILE]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "figures" / "acejax-si-pareto-a100.json"
OUT = HERE / "figures" / "acejax-si-pareto-a100.png"
OUT_2PANEL = HERE / "figures" / "acejax-si-pareto-a100-2panel.png"

INK, MUTED, GRID = "#1f2328", "#57606a", "#e6e6e6"
# ace-jax's own family styles (plot_cost.py FAM), so the cut matches the docs figure
STYLE = {  # family: (legend label, colour, marker, linestyle, filled)
    "ace_ffi": ("linear ACE (ace-jax)",      "#2a78d6", "o", "-",  True),   # CUDA kernel timings
    "pace":    ("PACE (pacemaker)",          "#eda100", "^", "-",  True),
    "mace_L0": ("MACE L=0 (Symmetrix)",      "#4a3aa7", "D", "--", False),
    "mace_L1": ("MACE L=1 (Symmetrix)",      "#4a3aa7", "D", "-",  True),
}
# the two-panel figure adds these (plot_cost.py's colours and markers too)
STYLE_EXTRA = {
    "nep":      ("NEP (GPUMD)",               "#c13ec9", "X", "-",  True),
    "grace":    ("GRACE-1L (gracemaker)",     "#a0522d", "h", "-",  True),
    "grace_2l": ("GRACE-2L (gracemaker)",     "#a0522d", "8", "-.", True),
}
STYLE_ALL = STYLE | STYLE_EXTRA
X_TICKS = [0.05, 0.1, 0.2, 0.5, 1, 2, 5]
X_TICKS_WIDE = [0.1, 0.3, 1, 3, 10, 30]     # half-decades: GRACE-2L reaches ~54 µs
X_TICKS_STACKED = [0.03, 0.1, 0.3, 1, 3]    # after PR 152 everything sits in 0.04-3.4 µs
X_TICKS_CPU = [0.1, 1, 10, 100]             # CPU node: up to the GAP refit at ~500 µs

# --stacked and --uq-front share one canvas and these axes positions (figure fractions), so on
# consecutive slides at the same size the second figure's panels sit exactly over the first's.
STACKED_FIGSIZE = (4.6, 6.4)
STACKED_AX_POS = [(0.1691, 0.6266, 0.7983, 0.3179), (0.1691, 0.2268, 0.7983, 0.3179)]

# --uq-front: which families have calibrated UQ (convex fits with closed-form leverage: linear ACE,
# and the GAP refit, a sparse GP); every other family is drawn grey.
UQ_STYLE = {
    "ace_ffi": ("linear ACE (ace-jax)", "#2a78d6", "o", "-", True),
    "gap":     ("GAP refit (sparse GP)", "#16a085", "s", "-", True),
}
NO_UQ_FAMILIES = ["pace", "mace_L0", "mace_L1", "nep", "grace", "grace_2l"]
GREY = "#c3c8cf"


def draw(ax, d, key, ref, ref_label, y_ticks, ylabel, styles=STYLE, x_ticks=X_TICKS):
    """One panel: each family's ladder of `key` against A100 cost, with a dashed reference line."""
    for fam, (label, col, mk, ls, filled) in styles.items():
        pts = d["series"][fam]["points"]
        ax.plot([p["cost_us"] for p in pts], [p[key] for p in pts], ls=ls, lw=2, color=col,
                marker=mk, ms=8 if mk == "*" else 6, mfc=col if filled else "white", mec=col,
                mew=1.5, label=label, zorder=3)

    ax.axhline(ref, color=MUTED, lw=1.2, ls="--", zorder=2)
    ax.text(0.99, ref, ref_label, transform=ax.get_yaxis_transform(),
            ha="right", va="bottom", fontsize=10, color=MUTED)

    ax.set_xscale("log")
    ax.set_yscale("log")
    for axis, ticks in ((ax.xaxis, x_ticks), (ax.yaxis, y_ticks)):
        axis.set_major_locator(mticker.FixedLocator(ticks))
        axis.set_major_formatter(mticker.FormatStrFormatter("%g"))
        axis.set_minor_formatter(mticker.NullFormatter())
    ax.set_xlabel("A100 GPU cost (µs / atom / MD step)", fontsize=10.5, color=INK)
    ax.set_ylabel(ylabel, fontsize=10.5, color=INK)
    ax.tick_params(labelsize=10, colors=MUTED)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)


def draw_qoi(ax, d, **kw):
    draw(ax, d, "qoi", d["target_qoi"], "target", [0.3, 0.5, 1, 2, 3], "QoI error vs DFT", **kw)


def draw_force(ax, d, **kw):
    draw(ax, d, "rmse_F", d["gap18_rmse_F"], "GAP-18", [0.06, 0.08, 0.1, 0.15, 0.2, 0.25],
         "test force RMSE (eV/Å)", **kw)


def legend(ax):
    ax.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=INK, handlelength=2.2, borderaxespad=0.2)


def pareto(points):
    """Points not dominated in (cost, qoi), cheapest first."""
    front, best = [], float("inf")
    for c, q in sorted(points):
        if q < best:
            front.append((c, q))
            best = q
    return front


def draw_front(ax, front, **kw):
    xmax = ax.get_xlim()[1]
    xs = [c for c, _ in front] + [xmax]
    ys = [q for _, q in front] + [front[-1][1]]
    ax.step(xs, ys, where="post", **kw)


def cheapest_at(front, target):
    return min(c for c, q in front if q <= target)


def uq_panel(ax, series, target, x_ticks, gap_arrow, price_side, price_label_at=None):
    """One QoI panel: non-UQ families grey, UQ-capable in colour, both Pareto fronts, the price of UQ."""
    grey = {f: ("", GREY, STYLE_ALL[f][2], "-", STYLE_ALL[f][4]) for f in NO_UQ_FAMILIES}
    uq = {f: UQ_STYLE[f] for f in UQ_STYLE if f in series}
    d = {"series": series, "target_qoi": target}
    draw(ax, d, "qoi", target, "target", [0.3, 0.5, 1, 2, 3], "QoI error vs DFT", styles=grey | uq,
         x_ticks=x_ticks)
    for line in ax.lines:   # grey lines thinner, behind
        if line.get_color() == GREY:
            line.set_linewidth(1.3)
            line.set_zorder(1.5)
            line.set_markersize(4.5)
    lim = ax.get_xlim()
    pts = lambda fams: [(p["cost_us"], p["qoi"]) for f in fams for p in series[f]["points"]]
    all_front = pareto(pts(NO_UQ_FAMILIES + list(uq)))
    uq_front_ = pareto(pts(list(uq)))
    draw_front(ax, uq_front_, color=UQ_STYLE["ace_ffi"][1], lw=6, alpha=0.18, zorder=2,
               solid_capstyle="butt")
    draw_front(ax, all_front, color=INK, lw=1.1, ls=(0, (4, 2)), zorder=4)
    ax.set_xlim(lim)
    # price of calibrated UQ at the target: cheapest model there, against cheapest UQ-capable model
    x0, x1 = cheapest_at(all_front, target), cheapest_at(uq_front_, target)
    ax.annotate("", xy=(x1, target), xytext=(x0, target), zorder=6,
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3, shrinkA=0, shrinkB=0))
    label = f"UQ costs {x1 / x0:.1f}×"
    if x1 <= x0 * 1.001:   # the UQ-capable model is the cheapest of all at the target (since ace-jax PR 182):
        # show its margin over the cheapest model without calibrated UQ instead
        x0 = min(p["cost_us"] for f in NO_UQ_FAMILIES if f in series for p in series[f]["points"] if p["qoi"] <= target)
        ax.annotate("", xy=(x1, target), xytext=(x0, target), zorder=6,
                    arrowprops=dict(arrowstyle="->", color=INK, lw=1.3, shrinkA=0, shrinkB=0))
        label = f"{x0 / x1:.1f}× cheaper than\nthe best without UQ"
        x0, x1 = x1, x0   # label placement below wants x0 < x1
    box = dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.9)
    if price_label_at:   # a short arrow: label in free space, with a leader to the arrow's middle
        ax.annotate(label, xy=((x0 * x1) ** 0.5, target), xytext=price_label_at, ha="right", va="center",
                    fontsize=9, color=INK, zorder=6, bbox=box, linespacing=1.0,
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=0, shrinkB=3))
    else:
        tx, ha = (x1 * 1.15, "left") if price_side == "right" else (x0 / 1.15, "right")
        ax.text(tx, target, label, ha=ha, va="center", fontsize=9, color=INK, zorder=6, bbox=box, linespacing=1.0)
    if gap_arrow:   # GAP at matched QoI error, against linear ACE o4d20
        ace = min((p for p in series["ace_ffi"]["points"] if p["qoi"] <= target), key=lambda p: p["cost_us"])
        gap = min(series["gap"]["points"], key=lambda p: abs(p["qoi"] - ace["qoi"]))
        ratio = gap["cost_us"] / ace["cost_us"]
        y = (target * max(ace["qoi"], gap["qoi"])) ** 0.5   # in the gap between the fronts and the target
        ax.annotate("", xy=(ace["cost_us"] * 1.3, y), xytext=(gap["cost_us"] / 1.3, y),
                    zorder=6, arrowprops=dict(arrowstyle="->", color=UQ_STYLE["gap"][1], lw=1.3))
        ax.text((gap["cost_us"] * ace["cost_us"]) ** 0.5, y * 0.985, f"{ratio:.0f}× cheaper than GAP",
                ha="center", va="top", fontsize=9, color=UQ_STYLE["gap"][1], zorder=6)


def uq_front(d: dict, out: Path) -> None:
    fig, (ax_c, ax_g) = plt.subplots(2, 1, figsize=STACKED_FIGSIZE, dpi=250)
    target = d["target_qoi"]
    # labels in the empty upper right of each panel, with a leader to the arrow at the target
    uq_panel(ax_c, d["series_cpu"], target, X_TICKS_CPU, gap_arrow=True, price_side="right", price_label_at=(120, 0.82))
    uq_panel(ax_g, d["series"], target, X_TICKS_STACKED, gap_arrow=False, price_side="right", price_label_at=(4.0, 1.4))
    ax_c.set_xlabel("")
    ax_c.set_title("QoI error against CPU-node cost", loc="left", fontsize=11.5, color=INK, fontweight="bold")
    ax_g.set_title("QoI error against A100 cost", loc="left", fontsize=11.5, color=INK, fontweight="bold")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=c, marker=m, lw=2, ms=6, label=lab) for lab, c, m, _, _ in UQ_STYLE.values()]
    handles += [Line2D([], [], color=GREY, marker="D", lw=1.3, ms=4.5, label="MACE, GRACE, NEP, PACE"),
                Line2D([], [], color=UQ_STYLE["ace_ffi"][1], lw=6, alpha=0.18, label="best with calibrated UQ"),
                Line2D([], [], color=INK, lw=1.1, ls=(0, (4, 2)), label="best of all models")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=8.0, labelcolor=INK,
               handlelength=2.0, columnspacing=0.8)
    fig.patch.set_alpha(0)
    for ax, pos in zip((ax_c, ax_g), STACKED_AX_POS):
        ax.set_position(pos)
    fig.savefig(out, dpi=200, transparent=True)
    return fig


# --fm / --poster: foundation models, zero-shot -> fine-tuned, against the bespoke models.
FM_STYLE = {"mace_fm": ("#4a3aa7", "*", 13), "grace_fm": ("#a0522d", "s", 7.5)}
FM_BESPOKE = ["pace", "mace_L0", "mace_L1", "nep", "grace", "grace_2l"]
X_TICKS_FM = [0.03, 0.1, 0.3, 1, 3, 10]
# label anchor per (panel, model): (x factor, y factor on the zero-shot point, ha)
FM_LABEL = {
    ("gpu", "MACE-MH-1"): (1.3, 0.8, "left"), ("gpu", "GRACE-2L-OMAT"): (0.82, 1.38, "left"),
    ("gpu", "GRACE-1L-OMAT"): (0.8, 1.0, "right"),
    ("cpu", "MACE-MH-1"): (1.25, 1.0, "left"), ("cpu", "GRACE-2L-OMAT"): (0.86, 1.0, "right"),
    ("cpu", "GRACE-1L-OMAT"): (0.86, 1.0, "right"),
}


def fm_panel(ax, series, target, x_ticks, which, fs=1.0, xlabel=None, xmax=None, y_ticks=(0.2, 0.3, 0.5, 1, 2, 3)):
    """QoI error against cost: linear ACE in colour, other bespoke models grey, each foundation
    model as an arrow from its zero-shot point (hollow) to its fine-tuned one (filled, seed range)."""
    grey = {f: ("", GREY, STYLE_ALL[f][2], "-", STYLE_ALL[f][4]) for f in FM_BESPOKE}
    col = {f: UQ_STYLE[f] for f in UQ_STYLE if f in series}
    draw(ax, {"series": series, "target_qoi": target}, "qoi", target, "target",
         list(y_ticks), "QoI error vs DFT", styles=grey | col, x_ticks=x_ticks)
    for line in ax.lines:
        if line.get_color() == GREY:
            line.set_linewidth(1.3 * fs)
            line.set_zorder(1.5)
            line.set_markersize(4.5 * fs)
        elif line.get_marker() not in (None, "None", ""):
            line.set_linewidth(2 * fs)
            line.set_markersize(6 * fs)
    for fam, (c, mk, ms) in FM_STYLE.items():
        pts = [p for p in series[fam]["points"] if p.get("precision") != "mixed-extra"]
        for model in dict.fromkeys(p["model"] for p in pts):
            z = next(p for p in pts if p["model"] == model and p["stage"] == "zero-shot")
            f = next(p for p in pts if p["model"] == model and p["stage"] == "fine-tuned")
            ax.annotate("", xy=(f["cost_us"], f["qoi_max"] * 1.06), xytext=(z["cost_us"], z["qoi"] / 1.08),
                        zorder=5, arrowprops=dict(arrowstyle="-|>", color=c, lw=1.6 * fs, mutation_scale=11 * fs))
            ax.plot([z["cost_us"]], [z["qoi"]], marker=mk, ms=ms * fs, mfc="white", mec=c, mew=1.6 * fs, ls="", zorder=6)
            ax.plot([f["cost_us"]] * 2, [f["qoi_min"], f["qoi_max"]], color=c, lw=1.6 * fs, zorder=6,
                    solid_capstyle="butt")
            ax.plot([f["cost_us"]], [f["qoi"]], marker=mk, ms=ms * fs, mfc=c, mec=c, ls="", zorder=7)
            kx, ky, ha = FM_LABEL[(which, model)]
            ax.text(z["cost_us"] * kx, z["qoi"] * ky, model, ha=ha, va="center", fontsize=9 * fs, color=c,
                    zorder=7, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    if xmax:
        ax.set_xlim(right=xmax)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10.5 * fs, color=INK)
    ax.set_ylabel("QoI error vs DFT", fontsize=10.5 * fs, color=INK)
    ax.tick_params(labelsize=10 * fs)
    for t in ax.texts:
        if t.get_text() == "target":
            t.set_fontsize(10 * fs)


def fm_legend_handles(series, fs=1.0):
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=c, marker=m, lw=2 * fs, ms=6 * fs, label=lab)
         for f, (lab, c, m, _, _) in UQ_STYLE.items() if f in series]
    h += [Line2D([], [], color=GREY, marker="D", lw=1.3 * fs, ms=4.5 * fs, label="MACE, GRACE, NEP, PACE from scratch"),
          Line2D([], [], color=MUTED, marker="s", mfc="white", ls="", ms=7 * fs, mew=1.6 * fs, label="foundation model, zero-shot"),
          Line2D([], [], color=MUTED, marker="s", ls="", ms=7 * fs, label="fine-tuned (3 seeds)")]
    return h


def fm_stacked(d: dict, out: Path) -> None:
    """FHI slide: CPU panel over A100 panel, on the --stacked canvas."""
    fig, (ax_c, ax_g) = plt.subplots(2, 1, figsize=STACKED_FIGSIZE, dpi=250)
    fm_panel(ax_c, d["series_cpu"], d["target_qoi"], X_TICKS_CPU, "cpu")
    fm_panel(ax_g, d["series"], d["target_qoi"], X_TICKS_FM, "gpu", xmax=40)
    ax_c.set_xlabel("")
    ax_c.set_title("QoI error against CPU-node cost", loc="left", fontsize=11.5, color=INK, fontweight="bold")
    ax_g.set_title("QoI error against A100 cost", loc="left", fontsize=11.5, color=INK, fontweight="bold")
    fig.legend(handles=fm_legend_handles(d["series_cpu"]), loc="lower center", ncol=2, frameon=False,
               fontsize=7.4, labelcolor=INK, handlelength=1.6, columnspacing=0.6)
    fig.patch.set_alpha(0)
    for ax, pos in zip((ax_c, ax_g), STACKED_AX_POS):
        ax.set_position(pos)
    fig.savefig(out, dpi=200, transparent=True)


def fm_poster(d: dict, out: Path) -> None:
    """A0 poster: the A100 panel alone, vector, white background, direct labels and no legend (the
    poster's caption explains the marks). Placed 184 mm wide, so 1 pt here prints as 1.13 pt: the
    smallest type (9 pt x fs) prints at 20 pt."""
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["font.family"] = ["Arial", "Helvetica", "DejaVu Sans"]
    fs = 1.95
    fig, ax = plt.subplots(figsize=(6.4, 3.95))   # POSTER_FIGSIZE in plot_acejax_speed_history.py
    fm_panel(ax, d["series"], d["target_qoi"], [0.1, 1, 10], "gpu", fs=fs, xmax=60,
             xlabel="cost on one GPU (µs per atom per step)", y_ticks=[0.3, 1, 3])
    ax.set_ylabel("error on 21\nsilicon properties", fontsize=10.5 * fs, color=INK)
    ax.set_xlim(left=0.028)
    ax.text(0.033, 0.27, "linear ACE\n(ace-jax)", ha="left", va="center",
            fontsize=9 * fs, color=UQ_STYLE["ace_ffi"][1], linespacing=0.95)
    fig.tight_layout(pad=0.3)
    fig.savefig(out, facecolor="white")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--two-panel", action="store_true", help="force RMSE and QoI panels side by side")
    ap.add_argument("--stacked", action="store_true", help="force RMSE and QoI panels one above the other")
    ap.add_argument("--uq-front", action="store_true",
                    help="QoI error on CPU (with GAP) over A100, UQ-capable models in colour, both Pareto fronts")
    ap.add_argument("--fm", action="store_true",
                    help="foundation models zero-shot -> fine-tuned, CPU over A100, stacked canvas (needs the 2026-12 data)")
    ap.add_argument("--poster", action="store_true",
                    help="foundation-model A100 panel as a vector figure for the A0 poster (needs the 2026-12 data)")
    ap.add_argument("--data", type=Path, default=DATA, help="points file (default: %(default)s)")
    args = ap.parse_args()
    d = json.loads(args.data.read_text())
    stem = args.data.with_suffix("")

    if args.fm:
        out = Path(f"{stem}-fm.png")
        fm_stacked(d, out)
        print("wrote", out)
        return

    if args.poster:
        out = HERE / "figures" / "acejax-si-pareto-poster.pdf"
        fm_poster(d, out)
        print("wrote", out)
        return

    if args.uq_front:
        out = Path(f"{stem}-uq-front.png")
        uq_front(d, out)
        print("wrote", out)
        return

    if args.stacked:
        fig, (ax_f, ax_q) = plt.subplots(2, 1, figsize=STACKED_FIGSIZE, dpi=250, sharex=True)
        styles = STYLE | STYLE_EXTRA
        kw = {"styles": styles, "x_ticks": X_TICKS_STACKED}
        draw_force(ax_f, d, **kw)
        draw_qoi(ax_q, d, **kw)
        ax_f.set_xlabel("")
        ax_f.tick_params(labelbottom=True)
        for ax, title in ((ax_f, "Force error"), (ax_q, "Property (QoI) error")):
            ax.set_title(title, loc="left", fontsize=11.5, color=INK, fontweight="bold")
        handles, labels = ax_f.get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=8.6,
                   labelcolor=INK, handlelength=2.0, columnspacing=0.8)
        fig.patch.set_alpha(0)
        for ax, pos in zip((ax_f, ax_q), STACKED_AX_POS):
            ax.set_position(pos)
        out = Path(f"{stem}-stacked.png")
        fig.savefig(out, dpi=200, transparent=True)
        print("wrote", out)
        return

    if args.two_panel:
        fig, (ax_f, ax_q) = plt.subplots(1, 2, figsize=(9.0, 4.4), dpi=200)
        kw = {"styles": STYLE | STYLE_EXTRA, "x_ticks": X_TICKS_WIDE}
        draw_force(ax_f, d, **kw)
        draw_qoi(ax_q, d, **kw)
        legend(ax_f)
        for ax, title in ((ax_f, "Force error"), (ax_q, "Property (QoI) error")):
            ax.set_title(title, loc="left", fontsize=11.5, color=INK, fontweight="bold")
        out = OUT_2PANEL if args.data == DATA else Path(f"{stem}-2panel.png")
    else:
        fig, ax = plt.subplots(figsize=(5.4, 2.5), dpi=200)
        draw_qoi(ax, d)
        legend(ax)
        out = OUT if args.data == DATA else Path(f"{stem}.png")
    fig.patch.set_alpha(0)

    fig.tight_layout()
    fig.savefig(out, dpi=200, transparent=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
