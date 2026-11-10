#!/usr/bin/env python3
"""Analyse Claude Code co-authored commits across GitHub repos.

Uses `gh` CLI for authentication (5000 req/hr, private repos accessible).
Run via:  uv run github_claude_stats.py

Produces:
    claude_commit_stats.json         per-repo counts + kLOC + categories
    all_commits_timeseries.json      weekly Claude-vs-other buckets
    contribution_calendar.json       daily GitHub contribution counts
    figures/heatmap.png              GitHub-style contribution heatmap
    figures/transition.png           weekly commits with Nov-2025 inflection

Pass --fig-suffix=-2026-10 (with "=", as the value starts with "-") to write figures/heatmap-2026-10.png etc. instead,
leaving the figures used by earlier decks untouched.

--aligned also writes heatmap-aligned/transition-aligned figures on one date
window and layout, for stacking on a slide. --from-cache redraws figures from
the JSON sidecars without calling GitHub (with --aligned, only the aligned pair).
"""

from __future__ import annotations

import argparse
import json
import re
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle

# ── Configuration ─────────────────────────────────────────────────────────────

OWNERS = [
    ("jameskermode", False),
    ("kermodegroup",  True),
    ("libAtoms",      True),
    ("ACEsuit",       True),
    ("HetSys",        True),
]

SINCE_DATE = datetime(2025, 3, 23, tzinfo=timezone.utc)
COMMITS_SINCE = SINCE_DATE.strftime("%Y-%m-%dT%H:%M:%SZ")

# Heatmap window: match GitHub's rolling 365-day view ending today.
HEATMAP_TO = datetime.now(timezone.utc).replace(hour=23, minute=59, second=59, microsecond=0)
HEATMAP_FROM = (HEATMAP_TO - timedelta(days=364)).replace(hour=0, minute=0, second=0)

TRANSITION_MARK = datetime(2025, 10, 1, tzinfo=timezone.utc)

HERE = Path(__file__).parent
CLONE_DIR = Path("/tmp/gitclones")
FIG_DIR = HERE / "figures"

ACCENT = "#005BA1"
ACCENT2 = "#003870"
GH_GREENS = ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]

plt.rcParams.update({
    "font.family": "Arial",
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# ── gh CLI helpers ────────────────────────────────────────────────────────────

def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def preflight_auth() -> None:
    if shutil.which("gh") is None:
        sys.exit("error: `gh` not found. Install it from https://cli.github.com/")
    r = run(["gh", "auth", "status"], check=False)
    if r.returncode != 0:
        sys.exit("error: not logged in. Run:  gh auth login -s repo,read:org")


def gh_token() -> str:
    return run(["gh", "auth", "token"]).stdout.strip()


def gh_api(path: str, *, tolerate_404: bool = False, retries: int = 3) -> list:
    """REST call with pagination; returns a flat list of items.

    Transient failures (non-404) are retried with backoff. 404s are logged
    and return [] when tolerate_404=True; otherwise they raise.
    """
    import time
    last_err = ""
    for attempt in range(retries):
        r = run(["gh", "api", path, "--paginate", "--slurp"], check=False)
        if r.returncode == 0:
            pages = json.loads(r.stdout) if r.stdout.strip() else []
            out = []
            for page in pages:
                if isinstance(page, list):
                    out.extend(page)
                elif isinstance(page, dict) and "items" in page:
                    out.extend(page["items"])
            return out
        last_err = r.stderr
        is_404 = "HTTP 404" in last_err or "status code 404" in last_err.lower()
        if is_404:
            if tolerate_404:
                print(f"    [404] {path} — skipping")
                return []
            raise RuntimeError(f"gh api 404: {path}\n{last_err}")
        # Transient: log and retry.
        print(f"    [attempt {attempt+1}/{retries}] gh api failed: {path}\n"
              f"      {last_err.strip()[:200]}")
        time.sleep(1 + attempt * 2)
    raise RuntimeError(f"gh api failed after {retries} attempts: {path}\n{last_err}")


def gh_graphql(query: str, **variables) -> dict:
    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd.extend(["-F", f"{k}={v}"])
    r = run(cmd)
    return json.loads(r.stdout)

# ── Data collection ───────────────────────────────────────────────────────────

def list_repos() -> list[tuple[str, str]]:
    """All repos across the configured owners, filtered by recent activity."""
    repos: list[tuple[str, str]] = []
    for owner, is_org in OWNERS:
        if is_org:
            items = gh_api(f"orgs/{owner}/repos?type=all&per_page=100&sort=updated")
        else:
            # /user/repos returns everything the auth'd user can see;
            # filter to the personal owner only.
            items = gh_api("user/repos?affiliation=owner&per_page=100&sort=updated")
            items = [r for r in items if r["owner"]["login"].lower() == owner.lower()]
        kept = []
        for r in items:
            updated = datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
            if updated > SINCE_DATE:
                kept.append((r["full_name"], bool(r.get("private"))))
        print(f"  {owner}: {len(kept)} repos updated since {SINCE_DATE.date()}")
        repos.extend([(f, _) for f, _ in kept])
    return repos


def get_commits_by_author(full_name: str) -> list[dict]:
    """All commits by jameskermode in the window — Claude and non-Claude alike."""
    path = (
        f"repos/{full_name}/commits"
        f"?author=jameskermode&since={COMMITS_SINCE}&per_page=100"
    )
    items = gh_api(path, tolerate_404=True)
    out = []
    for c in items:
        msg = c.get("commit", {}).get("message", "")
        out.append({
            "repo": full_name,
            "sha": c["sha"][:7],
            "date": c["commit"]["author"]["date"][:10],
            "message": msg.split("\n")[0][:120],
            "claude": ("claude" in msg.lower()
                       and "co-authored-by" in msg.lower()),
        })
    return out


def clone_bare(full_name: str, token: str) -> Path:
    name = full_name.replace("/", "_")
    path = CLONE_DIR / f"{name}.git"
    if not path.exists():
        print(f"  cloning {full_name}…")
        url = f"https://x-access-token:{token}@github.com/{full_name}.git"
        run(["git", "clone", "--bare", "--quiet", url, str(path)], check=False)
    return path


# Extensions that are typically simulation outputs, package locks, or other
# bulk data — not authored source. Exclude from kLOC so one big CASTEP run
# doesn't dwarf a hand-written codebase.
DATA_EXT = {
    # CASTEP / DFT outputs & inputs
    "usp", "castep", "bands", "fs", "dat", "out", "cell", "param",
    # Atomistic trajectories / structures
    "extxyz", "xyz", "traj", "poscar", "cif", "vasp",
    # Structured-data dumps (parity tables, committee samples, etc.)
    "json", "data", "bak",
    # Logs / locks / caches
    "log", "lock", "sum",
    # Embedded documents / images shown as text
    "svg", "pdb", "pdf",
}


def _is_data_file(path: str) -> bool:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return ext in DATA_EXT


def git_numstat(git_dir: Path, shas: list[str]) -> tuple[int, int]:
    total_add = total_del = 0
    for sha in shas:
        r = run(
            ["git", "--git-dir", str(git_dir), "show", "--numstat", "--format=", sha],
            check=False,
        )
        for line in r.stdout.strip().splitlines():
            parts = line.split("\t")
            if len(parts) == 3 and not _is_data_file(parts[2]):
                try:
                    total_add += int(parts[0])
                    total_del += int(parts[1])
                except ValueError:
                    pass  # binary files show '-'
    return total_add, total_del


def fetch_contribution_calendar(years: int = 1) -> dict[str, int]:
    """Daily contribution counts ending HEATMAP_TO. The API caps each query at
    one year, so longer windows are fetched one year at a time."""
    query = """query($from:DateTime!,$to:DateTime!){
      user(login:"jameskermode"){
        contributionsCollection(from:$from,to:$to){
          contributionCalendar{
            totalContributions
            weeks{ contributionDays{ date contributionCount } }
          }
        }
      }
    }"""
    days: dict[str, int] = {}
    for i in range(years):
        to = HEATMAP_TO - timedelta(days=365 * i)
        frm = (to - timedelta(days=364)).replace(hour=0, minute=0, second=0)
        data = gh_graphql(
            query,
            **{
                "from": frm.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": to.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        for week in cal["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    return days

# ── Categorisation ────────────────────────────────────────────────────────────

# Order matters: a conventional-commit prefix (feat:, fix:, perf:, ENH:, …)
# wins; otherwise the first category whose whole-word keywords match the
# commit subject. Whole-word matching stops "ci" matching "precision" and
# "ase" matching "release". Teaching and the two research categories were
# added in Nov 2026, when "Other" had grown to 29% of commits.
PREFIX = {
    "feat": "New features", "feature": "New features", "enh": "New features", "add": "New features",
    "fix": "Bug fixes", "bug": "Bug fixes", "hotfix": "Bug fixes", "revert": "Bug fixes",
    "perf": "Performance",
    "docs": "Documentation", "doc": "Documentation",
    "test": "Tests", "tests": "Tests", "tst": "Tests",
    "ci": "CI/CD & build", "build": "CI/CD & build", "bld": "CI/CD & build", "release": "CI/CD & build",
    "chore": "CI/CD & build", "maint": "CI/CD & build", "deps": "CI/CD & build",
    "refactor": "Refactor", "style": "Refactor",
    "spec": "Planning & specs", "plan": "Planning & specs", "design": "Planning & specs",
    "results": "Research runs & analysis", "data": "Research runs & analysis",
    "analysis": "Research runs & analysis", "bench": "Performance",
    "api": "API compat", "security": "Security",
}
KEYWORDS = {
    "CI/CD & build": r"ci|workflows?|build|wheels?|cibuildwheel|meson|cmake|deploy|pypi|release|bump|lockfile|uv\.lock|runners?|github actions|pin(s|ned)?|lock|unpin",
    "Bug fixes": r"fix(es|ed)?|bugs?|revert|workaround|patch|correct(s|ed)?|crash|regression",
    "Tests": r"tests?|testing|pytest|tolerances?|fixtures?|parity",
    "Documentation": r"docs?|document\w*|readme|tutorials?|comments?|mkdocs|citations?|how-?to|changelog",
    "Planning & specs": r"plans?|spec|specification|design|roadmap|milestones?|proposal|brainstorm|recon|spike|phase \d|triage|study",
    "Research runs & analysis": r"results?|record(s|ed)?|runs?|production|campaign|fits?|committees?|continuation|calibrat\w*|metrics?|qois?|relax\w*|dft|castep|vasp|neb|phonons?|s-curves?|sweeps?|datasets?|figures?|elf|magmom|k_window|vacancy|crack\w*|fracture|interstitials?|smoke|prod|ftol|branch(es)?|doublet|eos|equation of state|elastic|surface|defects?",
    "New features": r"add(s|ed)?|implement\w*|new|support\w*|enable\w*|initial|introduce\w*|extend\w*|opt-in|show\w*|give\w*|set|store\w*|port|pass\w*|allow\w*|let|make\w*|create\w*|dedupe|pre-fill|mark\w*|per-\w+|mvp|import|export\w*",
    "Refactor": r"refactor\w*|migrate\w*|cleanup|clean up|simplif\w*|remove\w*|rename\w*|replace\w*|drop\w*|trim\w*",
    "API compat": r"api|numpy|ase|compatib\w*|deprecat\w*|jax \d|python 3\.\d+",
    "Performance": r"optimi[sz]\w*|performance|benchmarks?|speed\w*|memory|faster|jit\w*|caching|cache",
    "Security": r"security|rlimit|bwrap|sandbox\w*|harden\w*",
    "Teaching": r"students?|grader|grading|formgrader|feedback|course|workshop|lecture|exam|moodle|hub|assignments?|instructor|tester|graded|room|e\d|l\d|gradebook|registration",
    "Demo / viz": r"demo|dashboard|visuali[sz]\w*|plots?|wasm|marimo|notebooks?",
}
KW = {k: re.compile(r"\b(" + v + r")\b") for k, v in KEYWORDS.items()}
PRE = re.compile(r"^\s*([a-z]+)(\([^)]*\))?!?:")

def categorise(message: str) -> str:
    msg = message.lower().splitlines()[0] if message else ""
    m = PRE.match(msg)
    if m and m.group(1) in PREFIX:
        return PREFIX[m.group(1)]
    for cat, rx in KW.items():
        if rx.search(msg):
            return cat
    return "Other"

# ── Figure rendering ──────────────────────────────────────────────────────────

def _short_repo(full_name: str) -> str:
    return full_name.split("/", 1)[1]


def render_heatmap(days: dict[str, int], path: Path, years: int = 1) -> None:
    """GitHub-style contribution heatmap: 53 weeks × 7 days per year. With
    years > 1, January labels carry the year and TRANSITION_MARK is drawn
    as an unlabelled dashed line."""
    dates = sorted(days)
    if not dates:
        return
    start = datetime.fromisoformat(dates[0])
    # Align start to the Sunday on or before the first date (GitHub starts weeks on Sunday).
    start -= timedelta(days=(start.weekday() + 1) % 7)
    end = datetime.fromisoformat(dates[-1])

    # Build a 7 × N matrix.
    n_weeks = ((end - start).days // 7) + 1
    grid = np.zeros((7, n_weeks), dtype=int)
    for iso, count in days.items():
        d = datetime.fromisoformat(iso)
        col = (d - start).days // 7
        row = (d.weekday() + 1) % 7  # 0=Sun, 6=Sat
        if 0 <= col < n_weeks:
            grid[row, col] = count

    # Bucket counts → 0..4 for the 5-colour palette.
    max_count = max(1, int(grid.max()))
    thresholds = [0, 1, max(2, max_count // 10), max(4, max_count // 4), max(8, max_count // 2)]
    bucketed = np.zeros_like(grid)
    for i in range(1, 5):
        bucketed[grid >= thresholds[i]] = i

    cmap = ListedColormap(GH_GREENS)
    fig, ax = plt.subplots(figsize=(10, 2.4), dpi=200)
    fig.patch.set_alpha(0)

    cell = 1.0
    gap = 0.12
    for (row, col), bucket in np.ndenumerate(bucketed):
        x = col * (cell + gap)
        y = (6 - row) * (cell + gap)
        ax.add_patch(Rectangle((x, y), cell, cell,
                                facecolor=cmap(bucket), edgecolor="none"))

    # Month labels: one tick at the first column of each month.
    month_ticks: list[tuple[float, str]] = []
    prev_month = None
    for col in range(n_weeks):
        d = start + timedelta(days=col * 7)
        if d.month != prev_month and (years == 1 or d.month in (1, 4, 7, 10)):
            fmt = "%b %Y" if years > 1 and d.month == 1 else "%b"
            month_ticks.append((col * (cell + gap), d.strftime(fmt)))
            prev_month = d.month
    for x, label in month_ticks:
        ax.text(x, 7 * (cell + gap) + 0.1, label,
                ha="left", va="bottom", fontsize=8, color="#444")

    # Day labels: Mon/Wed/Fri.
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = (6 - row) * (cell + gap) + cell / 2
        ax.text(-0.4, y, label, ha="right", va="center",
                fontsize=8, color="#444")

    if years > 1:
        mark = TRANSITION_MARK.replace(tzinfo=None)
        if start <= mark <= end:
            x = ((mark - start).days // 7) * (cell + gap) - gap / 2
            ax.plot([x, x], [-0.3, 7 * (cell + gap) + 0.9],
                    color="#0B4F8A", lw=1.2, ls="--")

    ax.set_xlim(-1.2, n_weeks * (cell + gap) + 0.2)
    ax.set_ylim(-0.3, 7 * (cell + gap) + 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    total = sum(days.values())
    period = "the last year" if years == 1 else f"the last {years} years"
    ax.text(0, -0.3, f"{total:,} contributions in {period}",
            ha="left", va="top", fontsize=8, color="#444", style="italic")

    fig.savefig(path, bbox_inches="tight", dpi=200, transparent=True)
    plt.close(fig)


def render_weekly_transition(timeseries: dict[str, dict[str, int]], path: Path) -> None:
    """Smoothed line plot: avg commits/week, Claude vs other, with Oct-2025 line."""
    weeks = sorted(timeseries)
    dates = [datetime.fromisoformat(w).replace(tzinfo=timezone.utc) for w in weeks]
    claude = np.array([timeseries[w]["claude"] for w in weeks], dtype=float)
    other = np.array([timeseries[w]["other"] for w in weeks], dtype=float)

    # 4-week centred rolling mean. Use the actual sample count at each
    # position so the edges aren't deflated by zero-padding (which would
    # make the line dive at the current date as an artifact).
    def rolling(x: np.ndarray, w: int = 4) -> np.ndarray:
        out = np.empty_like(x)
        half = w // 2
        n = len(x)
        for i in range(n):
            lo = max(0, i - half)
            hi = min(n, i + (w - half))
            out[i] = x[lo:hi].mean()
        return out

    claude_smooth = rolling(claude)
    other_smooth = rolling(other)

    fig, ax = plt.subplots(figsize=(14, 2.5), dpi=200)
    fig.patch.set_alpha(0)

    # Faint raw weekly points behind the smoothed lines.
    ax.scatter(dates, claude, s=14, color=ACCENT, alpha=0.25, zorder=2)
    ax.scatter(dates, other, s=14, color="#607D8B", alpha=0.25, zorder=2)

    # Smoothed lines (4-week rolling average).
    ax.plot(dates, claude_smooth, color=ACCENT, linewidth=2.4,
            label="Claude co-authored (4-wk avg)", zorder=3)
    ax.plot(dates, other_smooth, color="#607D8B", linewidth=2.4,
            label="other (4-wk avg)", zorder=3)

    # Vertical inflection marker.
    ax.axvline(TRANSITION_MARK, color=ACCENT2, linestyle="--", linewidth=1.4)
    ymax = max(claude_smooth.max(), other_smooth.max(), claude.max(), other.max())
    ax.text(TRANSITION_MARK + timedelta(days=4), ymax * 0.97,
            "Oct 2025: first sustained Claude usage",
            color=ACCENT2, fontsize=11, weight="bold", va="top")

    # Before/after means.
    cutoff = TRANSITION_MARK
    before_mask = np.array([d < cutoff for d in dates])
    after_mask = ~before_mask
    total = claude + other
    mean_before = total[before_mask].mean() if before_mask.any() else 0
    mean_after = total[after_mask].mean() if after_mask.any() else 0
    claude_share_before = (claude[before_mask].sum() /
                           max(1, total[before_mask].sum())) * 100
    claude_share_after = (claude[after_mask].sum() /
                          max(1, total[after_mask].sum())) * 100
    ax.text(
        0.02, 0.97,
        f"before Oct 2025:  {mean_before:.1f} commits/wk  "
        f"(Claude {claude_share_before:.0f}%)\n"
        f"after:            {mean_after:.1f} commits/wk  "
        f"(Claude {claude_share_after:.0f}%)",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=10, family="monospace",
        bbox=dict(facecolor="white", edgecolor="#CCC", boxstyle="round,pad=0.4"),
    )

    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_ylabel("commits / week")
    ax.set_xlabel("")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.78),
              frameon=False, fontsize=10)
    ax.grid(axis="y", alpha=0.3)

    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", dpi=200, transparent=True)
    plt.close(fig)

def _rolling_mean(x: np.ndarray, w: int = 4) -> np.ndarray:
    """Centred rolling mean using the actual sample count at each position."""
    out = np.empty_like(x)
    half = w // 2
    n = len(x)
    for i in range(n):
        lo = max(0, i - half)
        hi = min(n, i + (w - half))
        out[i] = x[lo:hi].mean()
    return out


# Shared layout for the aligned pair: same figure width and the same axes
# left/right fractions, saved without a tight bbox, so two images placed at
# the same width line up date for date.
ALIGNED_FIG_W = 14.0
ALIGNED_LEFT, ALIGNED_RIGHT = 0.065, 0.99


def render_aligned_pair(days: dict[str, int],
                        timeseries: dict[str, dict[str, int]],
                        heat_path: Path, trans_path: Path) -> None:
    """Heatmap and weekly Claude-vs-other plot over the heatmap's date window,
    with identical horizontal geometry so they stack date-aligned."""
    dates = sorted(days)
    if not dates:
        return
    start = datetime.fromisoformat(dates[0])
    start -= timedelta(days=(start.weekday() + 1) % 7)   # Sunday on/before
    end = datetime.fromisoformat(dates[-1])
    n_weeks = ((end - start).days // 7) + 1
    x0, x1 = mdates.date2num(start), mdates.date2num(start + timedelta(weeks=n_weeks))
    ax_w_in = ALIGNED_FIG_W * (ALIGNED_RIGHT - ALIGNED_LEFT)
    week_in = ax_w_in / n_weeks                          # inches per week column

    # ── Heatmap ──
    grid = np.zeros((7, n_weeks), dtype=int)
    for iso, count in days.items():
        d = datetime.fromisoformat(iso)
        col, row = (d - start).days // 7, (d.weekday() + 1) % 7
        if 0 <= col < n_weeks:
            grid[row, col] = count
    max_count = max(1, int(grid.max()))
    thresholds = [0, 1, max(2, max_count // 10), max(4, max_count // 4), max(8, max_count // 2)]
    bucketed = np.zeros_like(grid)
    for i in range(1, 5):
        bucketed[grid >= thresholds[i]] = i
    cmap = ListedColormap(GH_GREENS)

    ax_h_in = 7 * week_in                                 # square cells
    top_in, bottom_in = 0.32, 0.3
    fig_h = ax_h_in + top_in + bottom_in
    fig = plt.figure(figsize=(ALIGNED_FIG_W, fig_h), dpi=200)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([ALIGNED_LEFT, bottom_in / fig_h,
                       ALIGNED_RIGHT - ALIGNED_LEFT, ax_h_in / fig_h])
    gap = 0.12
    for (row, col), bucket in np.ndenumerate(bucketed):
        ax.add_patch(Rectangle((x0 + 7 * col, 6 - row + gap / 2), 7 * (1 - gap), 1 - gap,
                               facecolor=cmap(bucket), edgecolor="none"))
    prev = None
    for col in range(n_weeks):
        d = start + timedelta(days=col * 7)
        if d.month != prev and d.month in (1, 4, 7, 10):
            ax.text(x0 + 7 * col, 7.15, d.strftime("%b %Y" if d.month == 1 else "%b"),
                    ha="left", va="bottom", fontsize=10, color="#444", clip_on=False)
        prev = d.month
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ax.text(x0 - 3, 6 - row + 0.5, label, ha="right", va="center",
                fontsize=10, color="#444", clip_on=False)
    mark = TRANSITION_MARK.replace(tzinfo=None)
    # The mark sits on the week-column boundary before it, in both figures.
    xm = x0 + 7 * ((mark - start).days // 7) - 7 * gap / 2
    if start <= mark <= end:
        ax.plot([xm, xm], [-0.2, 7.9], color="#0B4F8A", lw=1.4, ls="--", clip_on=False)
    ax.text(x0, -0.25, f"{sum(days.values()):,} contributions, "
            f"{start:%b %Y} – {end:%b %Y}", ha="left", va="top",
            fontsize=10, color="#444", style="italic", clip_on=False)
    ax.set_xlim(x0, x1)
    ax.set_ylim(0, 7)
    ax.axis("off")
    fig.savefig(heat_path, dpi=200, transparent=True)
    plt.close(fig)

    # ── Weekly transition plot, same x window ──
    weeks = sorted(timeseries)
    wdates = [datetime.fromisoformat(w) for w in weeks]
    claude = np.array([timeseries[w]["claude"] for w in weeks], dtype=float)
    other = np.array([timeseries[w]["other"] for w in weeks], dtype=float)
    cs, os_ = _rolling_mean(claude), _rolling_mean(other)
    keep = np.array([start - timedelta(weeks=2) <= d <= end + timedelta(weeks=1) for d in wdates])
    wd = [d for d, k in zip(wdates, keep) if k]

    fig_h = 2.9
    fig = plt.figure(figsize=(ALIGNED_FIG_W, fig_h), dpi=200)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([ALIGNED_LEFT, 0.42 / fig_h,
                       ALIGNED_RIGHT - ALIGNED_LEFT, (fig_h - 0.52) / fig_h])
    ax.scatter(wd, claude[keep], s=14, color=ACCENT, alpha=0.25, zorder=2)
    ax.scatter(wd, other[keep], s=14, color="#607D8B", alpha=0.25, zorder=2)
    ax.plot(wd, cs[keep], color=ACCENT, lw=2.4, label="Claude co-authored (4-wk avg)", zorder=3)
    ax.plot(wd, os_[keep], color="#607D8B", lw=2.4, label="other (4-wk avg)", zorder=3)
    ax.axvline(xm, color=ACCENT2, ls="--", lw=1.4)

    before = np.array([d < mark for d in wdates])
    total = claude + other
    def share(m):
        return claude[m].sum() / max(1, total[m].sum()) * 100
    ax.text(0.01, 0.95,
            f"before Oct 2025:  {total[before].mean() if before.any() else 0:.1f} commits/wk  "
            f"(Claude {share(before):.0f}%)\n"
            f"after:            {total[~before].mean() if (~before).any() else 0:.1f} commits/wk  "
            f"(Claude {share(~before):.0f}%)",
            transform=ax.transAxes, ha="left", va="top", fontsize=10, family="monospace",
            bbox=dict(facecolor="white", edgecolor="#CCC", boxstyle="round,pad=0.4"))
    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.62), frameon=False, fontsize=10)
    ax.set_xlim(x0, x1)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", labelsize=10)
    ax.set_ylabel("commits / week")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.savefig(trans_path, dpi=200, transparent=True)
    plt.close(fig)

def render_figures(args, calendar: dict[str, int],
                   weekly: dict[str, dict[str, int]], standard: bool = True) -> None:
    print("\nRendering figures…")
    if standard:
        heatmap_png = FIG_DIR / f"heatmap{args.fig_suffix}.png"
        transition_png = FIG_DIR / f"transition{args.fig_suffix}.png"
        render_heatmap(calendar, heatmap_png, args.heatmap_years)
        render_weekly_transition(weekly, transition_png)
        print(f"  wrote {heatmap_png}")
        print(f"  wrote {transition_png}")
    if args.aligned:
        h = FIG_DIR / f"heatmap-aligned{args.fig_suffix}.png"
        t = FIG_DIR / f"transition-aligned{args.fig_suffix}.png"
        render_aligned_pair(calendar, weekly, h, t)
        print(f"  wrote {h}")
        print(f"  wrote {t}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--fig-suffix", default="",
        help="suffix for the figure filenames, e.g. -2026-10 → heatmap-2026-10.png",
    )
    parser.add_argument(
        "--heatmap-years", type=int, default=1,
        help="years of contributions in the heatmap (default 1, as on GitHub)",
    )
    parser.add_argument(
        "--aligned", action="store_true",
        help="also write heatmap-aligned/transition-aligned figures: same date "
             "window (the heatmap's) and same horizontal layout, to stack on a slide",
    )
    parser.add_argument(
        "--from-cache", action="store_true",
        help="redraw figures from the JSON sidecars of a previous run; no GitHub calls",
    )
    args = parser.parse_args()

    if args.from_cache:
        calendar = json.loads((HERE / "contribution_calendar.json").read_text())["days"]
        weekly = json.loads((HERE / "all_commits_timeseries.json").read_text())["weekly"]
        # With --aligned, redraw only the aligned pair, so the cached run's
        # standard figures (possibly committed) are not overwritten.
        render_figures(args, calendar, weekly, standard=not args.aligned)
        return

    preflight_auth()
    CLONE_DIR.mkdir(exist_ok=True)
    FIG_DIR.mkdir(exist_ok=True)
    token = gh_token()

    print("Fetching repo lists…")
    repos_with_priv = []
    for owner, is_org in OWNERS:
        if is_org:
            items = gh_api(f"orgs/{owner}/repos?type=all&per_page=100&sort=updated")
        else:
            items = gh_api("user/repos?affiliation=owner&per_page=100&sort=updated")
            items = [r for r in items if r["owner"]["login"].lower() == owner.lower()]
        kept = []
        for r in items:
            updated = datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
            if updated > SINCE_DATE:
                kept.append((r["full_name"], bool(r.get("private"))))
        print(f"  {owner}: {len(kept)} repos updated since {SINCE_DATE.date()}")
        repos_with_priv.extend(kept)
    print(f"Total repos to scan: {len(repos_with_priv)}\n")

    print("Scanning commits…")
    all_commits: list[dict] = []
    for full_name, _is_priv in repos_with_priv:
        commits = get_commits_by_author(full_name)
        if commits:
            n_claude = sum(1 for c in commits if c["claude"])
            n_other = len(commits) - n_claude
            print(f"  {full_name}: {n_claude} Claude + {n_other} other")
            all_commits.extend(commits)

    claude_commits = [c for c in all_commits if c["claude"]]
    print(f"\nTotal: {len(claude_commits)} Claude + "
          f"{len(all_commits) - len(claude_commits)} other commits")

    print("\nCloning repos and computing line stats…")
    by_repo = defaultdict(list)
    for c in claude_commits:
        by_repo[c["repo"]].append(c["sha"])

    repo_stats: dict[str, dict] = {}
    for repo in sorted(by_repo, key=lambda r: -len(by_repo[r])):
        git_dir = clone_bare(repo, token)
        adds, dels = git_numstat(git_dir, by_repo[repo])
        repo_stats[repo] = {
            "commits": len(by_repo[repo]),
            "additions": adds,
            "deletions": dels,
            "kloc": adds / 1000,
        }

    cat_totals: dict[str, int] = defaultdict(int)
    for c in claude_commits:
        cat_totals[categorise(c["message"])] += 1

    # ── Weekly timeseries (Claude vs other) ──
    def week_start(iso: str) -> str:
        d = datetime.fromisoformat(iso)
        d -= timedelta(days=d.weekday())  # Monday
        return d.strftime("%Y-%m-%d")

    timeseries: dict[str, dict[str, int]] = defaultdict(lambda: {"claude": 0, "other": 0})
    for c in all_commits:
        wk = week_start(c["date"])
        timeseries[wk]["claude" if c["claude"] else "other"] += 1

    first = week_start(SINCE_DATE.strftime("%Y-%m-%d"))
    last = week_start(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    d = datetime.fromisoformat(first)
    end = datetime.fromisoformat(last)
    while d <= end:
        k = d.strftime("%Y-%m-%d")
        timeseries.setdefault(k, {"claude": 0, "other": 0})
        d += timedelta(days=7)

    # ── Contribution calendar ──
    print("\nFetching contribution calendar…")
    calendar = fetch_contribution_calendar(args.heatmap_years)
    print(f"  {len(calendar)} days · {sum(calendar.values())} total contributions")

    # ── Print summary tables ──
    print("\n" + "=" * 70)
    print("CLAUDE CO-AUTHORED COMMITS BY REPOSITORY")
    print("=" * 70)
    print(f"{'Repo':<45} {'Commits':>8} {'kLOC+':>7} {'kLOC-':>7}")
    print("-" * 70)
    for repo, s in sorted(repo_stats.items(), key=lambda x: -x[1]["commits"]):
        print(f"{repo:<45} {s['commits']:>8} {s['kloc']:>7.1f} "
              f"{s['deletions']/1000:>7.1f}")
    print(f"\n{'TOTAL':<45} {len(claude_commits):>8} "
          f"{sum(s['additions'] for s in repo_stats.values())/1000:>7.1f}")

    print("\n" + "=" * 70)
    print("BY CONTRIBUTION TYPE")
    print("=" * 70)
    for cat, n in sorted(cat_totals.items(), key=lambda x: -x[1]):
        print(f"  {cat:<25} {n:>4}  " + "█" * min(n, 60))

    # ── Save JSONs ──
    (HERE / "claude_commit_stats.json").write_text(json.dumps({
        "generated": datetime.now().isoformat(),
        "since": COMMITS_SINCE,
        "total_commits": len(claude_commits),
        "repos": repo_stats,
        "categories": dict(cat_totals),
        "commits": claude_commits,
    }, indent=2))

    (HERE / "all_commits_timeseries.json").write_text(json.dumps({
        "generated": datetime.now().isoformat(),
        "since": COMMITS_SINCE,
        "weekly": {k: timeseries[k] for k in sorted(timeseries)},
    }, indent=2))

    (HERE / "contribution_calendar.json").write_text(json.dumps({
        "generated": datetime.now().isoformat(),
        "from": min(calendar) if calendar else HEATMAP_FROM.strftime("%Y-%m-%d"),
        "to": HEATMAP_TO.strftime("%Y-%m-%d"),
        "days": calendar,
    }, indent=2))

    render_figures(args, calendar, {k: timeseries[k] for k in sorted(timeseries)})

if __name__ == "__main__":
    main()
