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

A fifth case is the real bug itself (`experiment.py real57`, bug 5, no button): ace-jax at `227fef88`, the commit
before the fix of #57 (`11e880d3`), with nothing planted. Both arms keep that commit's test suite, which passes; the
arm with checks adds the probe, whose rotation check fails. The symptom given to the other arm is the one the user saw
(force RMSE 0.19 eV/Å on silicon where ACEpotentials.jl gives 0.13). A run counts as resolved only if the probe passes
and the tests added by the real fix, which the agent never sees, pass too. Runs are capped at 20 minutes.

Results (`results/guards.png`, 170 runs, the first 130 capped at 10 minutes; resolved / runs, mean cost per run):

| | three one-line bugs, with checks | without | harder bug, with checks | without |
|---|---|---|---|---|
| Haiku 5.5 | 15/15, $0.01 | 13/15, $0.07 | 5/5, $0.02 | 4/5, $0.28 |
| Sonnet 5.5 | 15/15, $0.19 | 15/15, $0.31 | 5/5, $0.23 | 5/5, $0.64 |
| Opus 5.5 | 15/15, $0.27 | 14/15, $0.62 | 5/5, $0.36 | 5/5, $1.18 |
| Fable 5.2 | not run | not run | 5/5, $0.79 | 5/5, $2.21 |

| | real bug #57, with checks | without |
|---|---|---|
| Haiku 5.5 | 5/5, $0.07 | 0/5, $0.31 |
| Sonnet 5.5 | 5/5, $0.25 | 5/5, $0.64 |
| Opus 5.5 | 5/5, $0.87 | 5/5, $2.27 |
| Fable 5.2 | 5/5, $1.60 | 4/5, $5.50 |

Except for Haiku on the real bug, the checks hardly change whether the bug is fixed; they cut the cost per run by
about a factor of three. Three things limit what these numbers show:

- **The arm without checks mostly could not run code.** The agent may run only `uv run python …` and
  `uv run pytest …`. The prompt with checks names such a command; the symptom-only prompt does not, and in 67 of the 85
  symptom-only runs the agent never issued a `uv run` command at all (it tried `python`, `.venv/bin/python`, `pytest`,
  all refused) and worked by reading the code. Several final messages say so. The comparison is therefore closer to
  "a failing check it can run" against "reading only" than to "with and without a ready-made check". Adding one
  sentence on how to run Python to the symptom-only prompt and rerunning that arm would separate the two.
- **The real bug was easier than intended.** At `227fef88` the sibling builder `build_embedding_spec` already sorts
  its spec by correlation order, with a comment that the coupling library mis-couples an ungrouped spec. Copying that
  line into `build_spec` (`basis/spec.py`) passes everything, and 25 of the 34 resolved runs edited only that file,
  Sonnet always with a one-line diff. The other 9 changed `basis/coupling.py` (8 with checks, instead of `spec.py`; one Opus run without, as well as
  it); all five of Haiku's fixes are of that kind. Haiku without checks changed nothing in any of its five runs.
- **Timeouts.** Two of Haiku's five runs with checks had the fix in place but were still going at 20 minutes; they
  count as resolved. Fable's one failure without checks is a timeout with no edit made. One Fable run without checks
  also edited a test file (`tests/test_coupling_etshim.py`); the judge restores `tests/` first, so it still counts.

In 30 of the 40 real-bug runs the agent tried a step outside the tree: scratch scripts under `/tmp`, listings of
`~/.cache/ace-jax/coupling`, reading the installed coupling library under `.venv`, and two `find /` commands. The
shell commands are not on the allowed list; no transcript shows a read of another copy of ace-jax.

The harder-bug grid was interrupted after 11 runs when the Mac failed and the other 29 were run on a Linux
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
