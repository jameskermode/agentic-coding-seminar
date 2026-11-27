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


def load(path) -> list[dict]:
    return [json.loads(l) for l in pathlib.Path(path).read_text().splitlines() if l.strip()]


def table(rows) -> dict:
    """{model: {arm: (resolved, runs)}}, models in the order of NAMES."""
    out = {}
    for m in [m for m in NAMES if any(r["model"] == m for r in rows)]:
        out[m] = {}
        for arm in ("guarded", "unguarded"):
            sel = [r for r in rows if r["model"] == m and r["arm"] == arm]
            out[m][arm] = (sum(bool(r.get("resolved")) for r in sel), len(sel))
    return out


def plot(t: dict, out) -> pathlib.Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=150)
    w = 0.36
    for j, arm in enumerate(("guarded", "unguarded")):
        for i, m in enumerate(t):
            k, n = t[m][arm]
            x = i + (j - 0.5) * w
            h = 100 * k / n if n else 0
            ax.bar(x, h, w * 0.94, color=C[arm], label=LABEL[arm] if i == 0 else None)
            ax.text(x, h + 2, f"{k} of {n}", ha="center", va="bottom", fontsize=10)
    ax.set_xticks(range(len(t)), [NAMES[m] for m in t], fontsize=12)
    ax.set_ylim(0, 118)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("bugs resolved (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", ncols=2, bbox_to_anchor=(0.5, 1.14))
    fig.tight_layout()
    out = pathlib.Path(out)
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "guards.jsonl"
    t = table(load(src))
    for m, arms in t.items():
        print(f"{NAMES[m]:11s} " + "  ".join(f"{a}: {k}/{n}" for a, (k, n) in arms.items()))
    print(plot(t, src.with_suffix(".png")))
