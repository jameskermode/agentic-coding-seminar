# "Break the physics" demo notebook: design

Date: 27 Nov 2026. For the laptop beside the poster at Anthropic in London (8 Dec 2026).
Supersedes the terminal launcher sketched in `2026-11-18-anthropic-london-poster-design.md`
("Demo design"); the bug menu, the no-`.git` working tree and the fixed prompt carry over.

## Intent

A poster visitor picks one of three bugs, sees physics visibly go wrong on a small silicon
structure, sees the checks go red, then watches Claude Code find and fix the bug and the
checks go green. It should read as physics on screen, not as a terminal. The poster panel
promises: three named bugs, caught "in seconds", fixed "without touching the tests".

Non-goals: a general ace-jax tutorial; a model comparison (a model picker is included, but
the demo is not a benchmark); anything that needs the visitor to type.

Anti-goals: the demo must never write outside its own working tree (the trial poisoned
`~/.cache/ace-jax/coupling`); it must never touch `~/gits/ace-jax`.

## Evidence it rests on

Trial of 24 Nov (`poster-demo/trial/`): all three bugs caught in about 1 s warm; 19 of 19
agent runs fixed the bug with tests untouched, in 17-57 s, on Fable, Opus, Sonnet and Haiku.

## Approaches considered

1. **Notebook imports ace-jax and evaluates in its own kernel.** Simplest wiring, but the
   kernel would hold stale modules after the agent edits the source, JAX state would leak
   between runs, and ace-jax plus JAX would have to be in the notebook's sandbox.
2. **Notebook as a thin front end; physics in a subprocess (chosen).** The notebook's
   sandbox holds only marimo, marimol, ASE and numpy. A small probe script runs in the
   working tree's own environment, always on the code as it is on disk, and prints JSON.
3. **Terminal launcher only** (the original sketch). No picture of the physics.

James chose a marimo notebook with marimol viewers showing force arrows (27 Nov), with
inline script dependencies and `--sandbox`.

## Design

Files, all under `poster-demo/`:

- `demo.py`: the marimo notebook. PEP 723 inline dependencies (marimo, marimol[ase], ase,
  numpy). Run with `marimo run --sandbox demo.py` for visitors, `marimo edit --sandbox` to
  develop.
- `probe.py`: run as a subprocess inside the working tree's environment. Prints one JSON
  object: model forces and central-finite-difference forces on a rattled 8-atom Si cell;
  model stress and finite-difference stress (strain derivative of the energy); energy of a
  built-basis model on a cluster at several rotations. Tolerances are fixed in this file.
- `bugs.py`: the three planted edits (from the trial harness), `plant(n)`, `reset()`, and
  `prepare()`, which exports a pinned ace-jax commit without `.git` into
  `poster-demo/work/` (git-ignored) and warms it up.
- `prompt.txt`: the fixed agent prompt. It names the failing probe command, asks for a fix
  in `src/`, forbids editing `probe.py`, tests or tolerances.
- `recordings/`: one recorded agent stream per bug, for replay when offline.
- `README.md`: set-up, warm-up, patter, fallbacks.

Page, top to bottom:

1. Three bug buttons (scrambled symmetry coupling, flipped stress sign, wrong force) and Reset.
2. Left: marimol viewer of the Si cell with two arrows per atom: model force and
   finite-difference force. Clean, they overlap; broken, they split. For the symmetry bug
   the viewer shows the rotated cluster frames and an energy-against-rotation trace beside
   it (flat when correct). For the stress bug, a 3×3 comparison of model and
   finite-difference stress beside the viewer; arrows do not show a stress error.
   Right: three check lights with their numbers: forces against finite differences, stress
   against finite differences, rotation invariance.
3. "Ask Claude Code to fix it" button, a model picker (default Sonnet 5.5), a running
   timer, and a live log of the agent's steps from `claude -p --output-format stream-json`.
4. When the agent stops: the probe reruns, the lights update, and the page shows the diff
   between the working tree and the pinned source, plus a line confirming `probe.py` and
   `tests/` are unchanged.

Rules the build must keep:

- Every subprocess runs with `ACEJAX_COUPLING_CACHE=none` and inside `poster-demo/work/`.
- The agent runs with edits allowed, Bash limited to `uv run`, and project-only settings
  (no user plugins), as in the trial.
- The probe's verdict is the only source of red and green; the notebook never judges.
- If the agent fails, times out (3 minutes) or there is no network, the page says so and
  offers the recording.

## Addition at approval (27 Nov): resolution rate with and without physics guards

James approved the design and asked for one more panel: a plot of how often Haiku, Sonnet
and Opus resolve the bugs with and without the physics checks. His expectation, to be
tested and not assumed: only the more expensive models debug without physics help.

- `experiment.py` runs the grid: 3 bugs × 3 models (Haiku 5.5, Sonnet 5.5, Opus 5.5) × 2
  arms × 5 repeats = 90 runs, each capped at 5 minutes, sequential, resumable (one JSON
  line per run in `results/guards.jsonl`; a run already recorded is skipped).
- **Guarded arm:** as the demo. The prompt names the failing probe command and the agent
  may run it.
- **Unguarded arm:** `probe.py` and `tests/` are removed from the agent's tree, and the
  prompt gives only the symptom a user would report, without naming a law or a file
  (wrong force: "MD with this model does not conserve energy"; stress: "the cell expands
  when it should relax"; symmetry: "fits with a freshly built basis are much worse than
  expected"). The agent may still write and run its own checks.
- **Resolved** means the same thing in both arms: after the agent stops, the hidden clean
  probe is green on its tree. Also recorded: wall time, cost, turns, whether the planted
  line was restored exactly.
- `plot_guards.py` draws `results/guards.png`: resolution rate by model, two bars each
  (with and without guards), run counts on the bars. The notebook shows it at the bottom.
- The plot reports what happened. If cheap models also succeed unguarded (these are
  one-token bugs with helpful docstrings), the panel says so; harder bugs would be a
  follow-up, not a quiet change to this grid.

## Addition of 27 Nov, after the first grid: cost, and a harder task

The first grid showed little difference in success rate (with checks 45 of 45; without, Haiku 13 of 15,
Sonnet 15 of 15, Opus 14 of 15) and a clear one in cost. James asked for the cost on the plot and for a
harder task run on all models including Fable 5.2.

- The plot labels each bar with its count and mean cost per run, and has one panel per task.
- Bug 4 (`bugs.BUGS[4]`, experiment only): a wrong Legendre recurrence in `eval/harmonics.py`, consistent
  across both functions and their comments. Only rotation invariance fails, only for l >= 3, and ace-jax's
  builder guard is silent. The probe's rotation basis was raised to order 2, degree 10, `wL` 1.0 to reach it.
- `experiment.py hard`: bug 4 x (Haiku, Sonnet, Opus, Fable) x 2 arms x 5 repeats = 40 runs, same cap and
  same definition of resolved. The unguarded prompt names the basis shape the user fitted with, since the
  default shape does not show the problem.

## Known limits

- marimol loads three.js from esm.sh in the browser, so the viewer needs a network
  connection at least once per browser session. The agent needs one anyway. The README
  tells the presenter to load the page before visitors arrive.
- The probe pays Python and JAX start-up on every run: a few seconds, to be measured.
- The stress and symmetry bugs do not show as force arrows; they get their own small
  panels as above.

## Left to the builder

Exact structure, rattle and arrow scale; colours within the deck palette; layout details;
how the log is summarised (tool names and one line each, not raw JSON).
