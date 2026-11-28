"""Draw results/guards.png from results/guards.jsonl:  uv run --with matplotlib python plot_guards.py"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
NAMES = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5",
         "claude-fable-5-2": "Fable 5.2"}
C = {"guarded": "#00589b", "unguarded": "#e67e00"}
LABEL = {"guarded": "with the physics checks", "unguarded": "symptom only, no checks"}
EASY, HARD, REAL = (1, 2, 3), (4,), (5,)
NOTE = ("Repeated runs, each capped at 10 minutes (20 for the real bug); the cost is the mean per run. With checks: the agent is "
        "given the failing physics probe and ace-jax's test suite. Without: neither, only the symptom a user would report, and in 67 of "
        "those 85 runs it never found the one permitted way to run code, so it worked by reading alone. ace-jax's own builder guard still fires for the symmetry bug (one of the three) in both arms. "
        "The real bug is ace-jax as it stood before the fix, nothing planted: both arms keep its test suite, which passes, and "
        "a run counts only if the tests added by the real fix, never shown to the agent, also pass.")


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
        for arm in ("guarded", "unguarded"):
            sel = [r for r in rows if r["model"] == m and r["arm"] == arm]
            cost = [r["cost_usd"] for r in sel if r.get("cost_usd") is not None]
            out[m][arm] = (sum(bool(r.get("resolved")) for r in sel), len(sel),
                           round(sum(cost) / len(cost), 4) if cost else None)
    return out


def bar_label(k, n, cost) -> str:
    if cost is None:
        return f"{k} of {n}"
    return f"{k} of {n}\n" + ("<$0.01" if cost < 0.01 else f"${cost:.2f}") + "/run"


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
    w = 0.4
    for ax, (title, t) in zip(axes[0], panels_):
        for j, arm in enumerate(("guarded", "unguarded")):
            for i, m in enumerate(t):
                k, n, cost = t[m][arm]
                if not n:
                    continue
                x = i + (j - 0.5) * w
                h = 100 * k / n
                ax.bar(x, h, w * 0.94, color=C[arm], label=LABEL[arm] if i == 0 else None)
                ax.text(x, h + 2, bar_label(k, n, cost), ha="center", va="bottom", fontsize=8, linespacing=1.15)
        ax.set_xticks(range(len(t)), [NAMES[m] for m in t], fontsize=11)
        ax.set_xlim(-0.6, len(t) - 0.4)
        ax.set_ylim(0, 128)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_title(title, fontsize=11, pad=4)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0][0].set_ylabel("runs resolved (%)")
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper center", ncols=2)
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
