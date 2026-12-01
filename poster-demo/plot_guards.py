"""Draw results/guards.png from results/guards.jsonl:  uv run --with matplotlib python plot_guards.py"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
NAMES = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5",
         "claude-fable-5-2": "Fable 5.2"}
ARMS = ("guarded", "runnable", "unguarded")
C = {"guarded": "#00589b", "runnable": "#e67e00", "unguarded": "#a8a8a8"}
LABEL = {"guarded": "with the physics checks", "runnable": "symptom only, told how to run code",
         "unguarded": "symptom only, not told (mostly read the code)"}
FAIL = "#b00020"
EASY, HARD, REAL = (1, 2, 3), (4,), (5,)
NOTE = ("Bar height is the mean cost of a run (log scale); red text counts the runs that did not fix the bug. Runs are capped at "
        "10 minutes (20 for the real bug). With checks: the agent is given the failing physics probe and ace-jax's test suite. "
        "Symptom only: neither, just what a user would report. The agent may run only `uv run python` and `uv run pytest`; "
        "when the symptom prompt did not say so (grey), it never tried that form in 67 of 85 runs and worked by reading alone (Fable was not run that way on the one-line bugs). "
        "The real bug is ace-jax as it stood before the fix, nothing planted: every arm keeps its test suite, which passes, "
        "and a run counts only if the tests added by the real fix, never shown to the agent, also pass.")


def load(path) -> list[dict]:
    """Rows that are results.  A run that failed for an infrastructure reason (anything but a timeout) is not one."""
    rows = [json.loads(l) for l in pathlib.Path(path).read_text().splitlines() if l.strip()]
    return [r for r in rows if r.get("error") in (None, "timed out")]


def table(rows, bug_ids=None) -> dict:
    """{model: {arm: (resolved, runs, mean cost per run or None)}} over the given bugs, models in the order of NAMES."""
    rows = [r for r in rows if bug_ids is None or r.get("bug") in bug_ids]
    out = {}
    for m in [m for m in NAMES if any(r["model"] == m for r in rows)]:
        out[m] = {}
        for arm in [a for a in ARMS if a != "runnable" or any(r["arm"] == a for r in rows)]:
            sel = [r for r in rows if r["model"] == m and r["arm"] == arm]
            cost = [r["cost_usd"] for r in sel if r.get("cost_usd") is not None]
            out[m][arm] = (sum(bool(r.get("resolved")) for r in sel), len(sel),
                           round(sum(cost) / len(cost), 4) if cost else None)
    return out


def money(cost) -> str:
    return "<$0.01" if cost < 0.01 else f"${cost:.2f}"


def fail_label(k, n) -> str:
    """Empty when every run fixed the bug."""
    return "" if k == n else f"{n - k} of {n}\nfailed"


def panels(rows) -> list[tuple[str, dict]]:
    """One panel per task that has results: the three one-line bugs together, then the harder bug."""
    out = [("Three one-line bugs", table(rows, EASY)), ("A harder bug: a wrong recurrence,\nrepeated in its own comments", table(rows, HARD)),
           ("The real bug (#57): nothing planted,\nevery test green", table(rows, REAL))]
    return [(title, t) for title, t in out if t]


def plot(panels_, out) -> pathlib.Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    widths = [max(len(t), 2) for _, t in panels_]
    import textwrap
    fw = max(1.5 * sum(widths) + 1.6, 7.6)
    fig, axes = plt.subplots(1, len(panels_), figsize=(fw, 5.0), dpi=150, sharey=True,
                             width_ratios=widths, squeeze=False)
    for ax, (title, t) in zip(axes[0], panels_):
        arms = [a for a in ARMS if any(t[m].get(a, (0, 0, None))[1] for m in t)]
        w = 0.84 / len(arms)
        for j, arm in enumerate(arms):
            for i, m in enumerate(t):
                k, n, cost = t[m].get(arm, (0, 0, None))
                if not n or cost is None:
                    continue
                x = i + (j - (len(arms) - 1) / 2) * w
                ax.bar(x, cost, w * 0.92, color=C[arm], label=LABEL[arm])
                ax.annotate(money(cost), (x, cost), (0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)
                if fail_label(k, n):
                    ax.annotate(fail_label(k, n), (x, cost), (0, 12), textcoords="offset points", ha="center", va="bottom",
                                fontsize=7.5, color=FAIL, fontweight="bold", linespacing=1.05)
        ax.set_yscale("log")
        ax.set_ylim(0.004, 40)
        ax.set_yticks([0.01, 0.1, 1, 10], ["$0.01", "$0.10", "$1", "$10"])
        ax.set_xticks(range(len(t)), [NAMES[m] for m in t], fontsize=11)
        ax.set_xlim(-0.6, len(t) - 0.4)
        ax.set_title(title, fontsize=11, pad=4)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0][0].set_ylabel("mean cost per run")
    hl = {}
    for ax in axes[0]:
        for h_, l_ in zip(*ax.get_legend_handles_labels()):
            hl.setdefault(l_, h_)
    l = [LABEL[a] for a in ARMS if LABEL[a] in hl]
    h = [hl[x] for x in l]
    fig.legend(h, l, frameon=False, loc="upper center", ncols=3)
    fig.text(0.5, 0.008, textwrap.fill(NOTE, int(fw * 17)), ha="center", va="bottom", fontsize=7.5, color="#555555")
    fig.tight_layout(rect=(0, 0.16, 1, 0.94))
    out = pathlib.Path(out)
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "guards.jsonl"
    ps = panels(load(src))
    for title, t in ps:
        print(title.replace("\n", " "))
        for m, arms in t.items():
            print(f"  {NAMES[m]:11s} " + "  ".join(f"{a}: {k}/{n}" + (f" ${c:.2f}/run" if c is not None else "") for a, (k, n, c) in arms.items()))
    print(plot(ps, src.with_suffix(".png")))
