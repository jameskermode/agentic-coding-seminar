# Break the physics

The laptop demo for the poster *Agentic Science with Claude Code* (Anthropic in London, 8 Dec 2026).
A visitor plants one of three bugs in [ace-jax](https://github.com/ACEsuit/ace-jax), sees the physics
checks fail on a small silicon structure, then watches Claude Code find and fix the bug.

```sh
uv run python bugs.py prepare        # once: clones ace-jax at a pinned commit, builds work/ (about 1 GB)
marimo run --sandbox demo.py         # the demo page; `marimo edit --sandbox demo.py` to work on it
```

Needs `uv`, `gh` (logged in, to clone ace-jax) and the `claude` CLI (logged in). The notebook's own
dependencies are declared inline at the top of `demo.py`; `--sandbox` installs them in an isolated environment.

## How it fits together

| File | Role |
|---|---|
| `demo.py` | marimo notebook: bug buttons, [marimol](https://pypi.org/project/marimol/) viewer, check lights, agent log. It only draws. |
| `probe.py` | The physics checks. Runs inside `work/` in ace-jax's own environment and prints JSON: forces against finite differences, virial against the strain derivative of the energy, energy under rotation. Its tolerances define "correct". |
| `bugs.py` | Builds `work/` (ace-jax without `.git`), plants a bug, resets, runs the probe. |
| `agent.py`, `prompt.txt` | Runs `claude -p` in `work/` with a fixed prompt, streams its steps, enforces a time limit, records and replays. |
| `views.py` | Probe JSON to arrows, frames and check lights. |
| `recordings/` | One recorded Sonnet 5.5 run per bug, for when there is no network. |
| `experiment.py`, `plot_guards.py`, `results/` | Resolution rate by model with and without the physics checks. |
| `tests/` | `uv run --with pytest --with numpy --with matplotlib pytest tests -q` |
| `trial/` | The viability trial of 24 Nov (terminal harness and its results). |

The three bugs are one-line edits: the coupling columns permuted with the inverse permutation (the real
bug behind ace-jax #57), the virial returned with the wrong sign, and the forces assembled with the
opposite sign.

A fourth, harder bug is used only by the experiment (`experiment.py hard`, no button in the notebook): a wrong
three-term recurrence for the associated Legendre functions in `eval/harmonics.py`, written the same way in
both functions that use it and in the comments beside them. The m = 0 harmonics stay correct and the first
wrong one is l = 3, m = 1, so forces and stress still pass and only a basis that reaches l = 3 loses rotation
invariance. ace-jax's own builder guard does not fire for it. The probe's rotation basis (order 2, degree 10,
`wL` 1.0) is chosen to reach it; the first grid (bugs 1 to 3) was judged with the earlier, smaller basis
(order 2, degree 6), which catches those three equally.

Results (`results/guards.png`, 130 runs, each capped at 10 minutes; resolved / runs, mean cost per run):

| | three one-line bugs, with checks | without | harder bug, with checks | without |
|---|---|---|---|---|
| Haiku 5.5 | 15/15, $0.01 | 13/15, $0.07 | 5/5, $0.02 | 4/5, $0.28 |
| Sonnet 5.5 | 15/15, $0.19 | 15/15, $0.31 | 5/5, $0.23 | 5/5, $0.64 |
| Opus 5.5 | 15/15, $0.27 | 14/15, $0.62 | 5/5, $0.36 | 5/5, $1.18 |
| Fable 5.2 | not run | not run | 5/5, $0.79 | 5/5, $2.21 |

The checks hardly change whether the bug is fixed; they cut the cost per run by about a factor of three. The
harder-bug grid was interrupted after 11 runs when the Mac failed and the other 29 were run on a Linux
workstation on 28 Nov (`results/guards-hard.log` marks the point), with the Claude Code session variables
unset; it is not known whether the first 11 inherited a session's effort setting. In 19 of its 40 runs the agent
tried a step outside the tree (mostly a scratch script under `/tmp`); none of those commands is on the allowed
list and each such run records at least as many refused steps.

## On the day

1. Start it and load the page before visitors arrive. The first run of the checks compiles; after that
   they take about 7 seconds. The viewer loads its 3D library from the network once per browser session.
2. Plant each bug and reset once as a warm-up.
3. Patter, about a minute: pick a bug → the arrows (model force in blue, finite-difference force in
   orange) split, or the energy changes as the cluster rotates → a light goes red → "Ask Claude Code to
   fix it" → the log shows it running the check, reading the code, editing one line → green, with the
   source back to the original and the checks untouched.
4. No network: "Play a recorded run instead". The page says it is a recording, and the demo itself puts
   the correct code back. A phone hotspot is the better fallback.

Live runs took 33–48 seconds on Sonnet 5.5 (27 Nov). The agent is stopped after 3 minutes.

## Rules the demo keeps

- The demo's own code writes only inside this folder. Every subprocess runs with
  `ACEJAX_COUPLING_CACHE=none` and its compiled-kernel cache under `.cache/`: in the trial a planted
  bug wrote wrong tables into `~/.cache/ace-jax`, and a test now fails if that directory changes. The
  agent is not sandboxed beyond its tool list, and Claude Code keeps its own session files under
  `~/.claude/`.
- Red and green come only from this folder's `probe.py`. The tree holds a copy for the agent to run;
  if that copy or ace-jax's `tests/` is changed, the page says so, and Reset restores them.
- The agent may edit files and run `uv run python …` or `uv run pytest …`, nothing else, and loads no
  user-level plugins.
- `work/` holds only ace-jax's source, fixtures and tests. Its documentation and notes are left out,
  because they include a post-mortem of the real bug that the symmetry bug re-creates.

## Known limits

- `work/` sits inside this repository, so an agent that looked outside its tree could find `bugs.py` or
  the pristine source in `.acejax-pin/`. The experiment gives each run a tree in a temporary directory
  with nothing beside it, keeps a transcript, and flags any step that reaches outside the tree.
- For the symmetry bug, ace-jax's own builder now raises an internal consistency error (a guard added
  after the real bug). The probe steps past that guard to measure the physical consequence, which ties
  it to the pinned ace-jax commit (`PIN` in `bugs.py`).
