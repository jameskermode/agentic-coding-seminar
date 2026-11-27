# "Break the physics" demo notebook: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A marimo notebook on the poster laptop where a visitor plants one of three bugs in ace-jax, sees the physics checks fail on screen, and watches Claude Code fix it; plus a measured plot of resolution rate by model with and without those checks.

**Architecture:** The notebook (`poster-demo/demo.py`) is a thin front end with inline script dependencies, run under `marimo --sandbox`. All physics runs in a subprocess (`probe.py`) inside a throwaway ace-jax tree with its own environment; the agent runs as `claude -p` in that tree. Pure-Python helpers (`bugs.py`, `agent.py`, `views.py`) hold everything testable, so the notebook cells only wire widgets to them.

**Tech Stack:** Python 3.11+, uv, marimo ≥ 0.23.16, marimol 0.3.3 (`view_ase`, `vectors`), ASE, numpy, matplotlib, pytest; ace-jax pinned at 5ad7c0b; Claude Code CLI (`claude -p --output-format stream-json`).

**Spec:** `docs/superpowers/specs/2026-11-27-break-the-physics-notebook-design.md`

## Global Constraints

- Everything lives in `poster-demo/`. The ace-jax tree is `poster-demo/work/` (git-ignored), exported from a clone at commit `5ad7c0b` **without `.git`**. Never read from or write to `~/gits/ace-jax`.
- Every subprocess gets `ACEJAX_COUPLING_CACHE=none` and `cwd` inside `poster-demo/work/`. A test asserts no file under `~/.cache/ace-jax` changes mtime during the suite.
- The agent command is exactly: `claude -p <prompt> --output-format stream-json --verbose --permission-mode acceptEdits --setting-sources project --allowedTools "Bash(uv run:*)" Read Edit Grep Glob --model <id>`. Model ids: `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-2`.
- Red and green come only from `probe.py`'s JSON; no other code compares numbers to tolerances.
- Notebook dependencies are a PEP 723 block at the top of `demo.py`; no `requirements.txt`, no project environment for the notebook.
- Slide and poster rules carry over to on-screen text: no named individual contributors, no Anthropic or Claude logo, bold only for labels.
- Commits end with `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`. Work on a branch `poster-demo`.
- Tests: `uv run --with pytest --with numpy --with ase pytest poster-demo/tests -q`. Tests that need the ace-jax tree are marked `slow` and call `bugs.prepare()` once per session.

## Review Focus

- The agent edits `probe.py` or a tolerance to get green → the page must show red "checks were modified" (Task 4 test `test_tampered_probe_is_reported`).
- A bug is planted twice, or planted on a tree the agent left half-edited → `plant` must reset first and never stack edits (Task 1 test `test_plant_is_idempotent_and_exclusive`).
- `claude` is missing, unauthenticated or offline → `run_agent` returns a result with `error` set within the timeout; the page offers the recording (Task 3 test `test_missing_cli_reports_error`).
- The probe crashes on broken code (the symmetry bug raises an internal assertion before any number exists) → probe still prints valid JSON with that check red and the exception's first line as its message (Task 2 test `test_probe_survives_exception`).
- The experiment is interrupted and restarted → no run is repeated or lost (Task 5 test `test_grid_resumes`).

---

### Task 1: Working tree and bug planting

**Files:**
- Create: `poster-demo/bugs.py`, `poster-demo/tests/test_bugs.py`, `poster-demo/tests/conftest.py`
- Modify: `.gitignore` (add `poster-demo/work*/`, `poster-demo/.acejax-src/`)

**Interfaces:**
- Produces:
  - `PIN = "5ad7c0b"`, `WORK: pathlib.Path` (`poster-demo/work`), `ENV: dict` (os.environ plus `ACEJAX_COUPLING_CACHE=none`)
  - `BUGS: dict[int, Bug]` with `Bug(key, title, file, old, new, law)`; keys 1 symmetry, 2 stress, 3 force; `old`/`new` strings copied from `poster-demo/trial/trial.py`
  - `prepare(work: Path = WORK) -> Path`: clone ACEsuit/ace-jax at `PIN` into `poster-demo/.acejax-src/` if absent (via `gh repo clone`), export `git archive` into `work`, run `uv sync` there; idempotent
  - `reset(work=WORK) -> None`: restore every file under `src/` and `tests/` from the pinned source
  - `plant(n: int, work=WORK) -> None`: `reset`, then apply exactly one edit; raises `ValueError` if the anchor is not found exactly once
  - `planted(work=WORK) -> int | None`; `diff(work=WORK) -> str` (unified diff of `src/` against the pin, empty when clean)

- [ ] **Step 1: Write failing tests** in `test_bugs.py`: `test_plant_changes_one_line` (diff has exactly one `-` and one `+` line per bug), `test_plant_is_idempotent_and_exclusive` (`plant(1); plant(1); plant(3)` leaves only bug 3's edit), `test_reset_restores_agent_edits` (append junk to a src file, `reset`, `diff() == ""`), `test_work_has_no_git` (`not (WORK/".git").exists()`), `test_env_disables_cache` (`ENV["ACEJAX_COUPLING_CACHE"] == "none"`). `conftest.py`: session fixture `tree` calling `prepare()`; autouse session fixture recording mtimes under `~/.cache/ace-jax` and asserting them unchanged at teardown.
- [ ] **Step 2: Run** `uv run --with pytest pytest poster-demo/tests/test_bugs.py -q`. Expected: FAIL, `ModuleNotFoundError: bugs`.
- [ ] **Step 3: Implement `bugs.py`.**
- [ ] **Step 4: Run again.** Expected: 5 passed.
- [ ] **Step 5: Commit** `poster-demo: working tree and bug planting`.

### Task 2: The physics probe

**Files:**
- Create: `poster-demo/probe.py`, `poster-demo/tests/test_probe.py`

**Interfaces:**
- Consumes: `bugs.prepare/plant/reset`, `bugs.WORK`, `bugs.ENV`.
- Produces: `probe.py`, run as `uv run python <abs path>/probe.py` with `cwd=WORK`, prints one JSON object on its last stdout line:
  ```
  {"structure": {"symbols": [...], "positions": [[x,y,z],...], "cell": [[...]*3], "pbc": [true,true,true]},
   "checks": {"forces":   {"ok": bool, "value": float, "tol": 1e-6, "unit": "eV/Å", "message": str},
              "stress":   {"ok": bool, "value": float, "tol": 1e-6, "unit": "eV",   "message": str},
              "rotation": {"ok": bool, "value": float, "tol": 1e-10, "unit": "relative", "message": str}},
   "forces_model": [[..]*N], "forces_fd": [[..]*N],
   "virial_model": [[..]*3], "virial_fd": [[..]*3],
   "rotation": {"angles_deg": [...], "energy": [...], "frames": [[[x,y,z],...], ...]},
   "seconds": float}
  ```
  Each check is computed inside its own `try`; on an exception `ok=false`, `value=null`, `message` = first line of the exception, and the arrays for that check are `null`.
- Also produces `bugs.run_probe(work=WORK) -> dict` (subprocess call, parses the last line; on non-zero exit or unparsable output returns all three checks red with the stderr tail as message).

Physics, fixed here: forces and virial on the 8-atom cubic diamond Si cell (a = 5.43 Å) rattled by 0.1 Å with seed 2, using `tests/fixtures/si_ace_model.npz` through `ace_jax.eval.load` and `model.energy_forces_virial` on a `sparse_graph`, as `tests/test_efv.py` does. `forces_fd`: central differences of the energy, step 1e-4 Å. `virial_fd`: minus the central difference of the energy under a symmetric strain of ±1e-5 applied to positions and cell. `rotation`: `build_basis(BasisSpec(order=2, max_degree=6, elements=("Si",), rcut=5.0))`, site descriptors of the 12-atom cluster of `tests/test_basis_invariance.py::_cluster`, contracted with a fixed random weight vector (seed 0) to an energy, at 12 rotations about a fixed axis; `value` is the largest relative change. All in float64.

- [ ] **Step 1: Write failing tests** (`slow`): `test_clean_tree_all_green`; `test_force_bug_reds_forces_only` (`plant(3)`: `forces.ok` false, `stress.ok` and `rotation.ok` true, and `max|forces_model - forces_fd| > 0.1`); `test_stress_bug_reds_stress_only` (`plant(2)`; and `virial_model ≈ -virial_fd`); `test_symmetry_bug_reds_rotation` (`plant(1)`: `rotation.ok` false; forces and stress still true); `test_probe_survives_exception` (replace a src file with `raise RuntimeError("boom")` at import: three reds, valid JSON, message contains "boom"); `test_probe_is_fast` (second run `seconds < 30`).
- [ ] **Step 2: Run** `... pytest poster-demo/tests/test_probe.py -q`. Expected: FAIL, `probe.py` missing.
- [ ] **Step 3: Implement `probe.py` and `bugs.run_probe`.** If the order-2 degree-6 basis does not expose bug 1 (the trial found o3d8 does not), use the smallest of the `test_basis_invariance.py` cases that does and record which in a comment.
- [ ] **Step 4: Run again.** Expected: 6 passed. Note the warm `seconds` in the commit message.
- [ ] **Step 5: Commit** `poster-demo: physics probe (forces, stress, rotation)`.

### Task 3: Running the agent

**Files:**
- Create: `poster-demo/agent.py`, `poster-demo/prompt.txt`, `poster-demo/tests/test_agent.py`, `poster-demo/tests/fake_claude.py`

**Interfaces:**
- Produces:
  - `MODELS = {"Haiku 5.5": "claude-haiku-5-5", "Sonnet 5.5": "claude-sonnet-5-5", "Opus 5.5": "claude-opus-5-5", "Fable 5.2": "claude-fable-5-2"}`
  - `command(prompt: str, model: str) -> list[str]` (the Global Constraints command)
  - `summarise(event: dict) -> str | None`: one display line per stream-json event (`Read src/…`, `Run uv run python …`, `Edit src/…`, assistant text trimmed to 200 characters; `None` for events not worth showing)
  - `run_agent(prompt, model, work, on_line: Callable[[str], None], timeout: float = 180, exe: str = "claude") -> AgentResult` with fields `seconds, cost_usd, turns, final_text, error: str | None, lines: list[str]`; kills the process group on timeout and sets `error="timed out"`
  - `replay(path: Path, on_line, speed: float = 1.0) -> AgentResult`: plays a recorded `.jsonl` stream with its original gaps
  - `prompt.txt` with one placeholder `{probe_cmd}`: "A physics check in this repository is failing: run `{probe_cmd}` and read its JSON. Find the cause in the library code under src/ and fix it there. Do not edit the probe, anything under tests/, or any tolerance. Rerun the check to confirm it passes, then stop and explain the bug in two sentences."

- [ ] **Step 1: Write failing tests** using `fake_claude.py` (a script that prints a canned stream-json sequence with small sleeps; modes `ok`, `hang`, `garbage` chosen by an env var): `test_command_matches_contract`, `test_stream_lines_arrive_in_order`, `test_result_fields_parsed`, `test_timeout_kills_and_reports` (`hang`, `timeout=1`), `test_missing_cli_reports_error` (`exe="/nonexistent"` → `error` set, no exception), `test_garbage_lines_are_skipped`, `test_replay_reproduces_lines`.
- [ ] **Step 2: Run.** Expected: FAIL, `agent` missing.
- [ ] **Step 3: Implement `agent.py`** with `subprocess.Popen(..., start_new_session=True)`, reading stdout line by line; the first real run in Task 6 confirms the event shapes `summarise` assumes.
- [ ] **Step 4: Run.** Expected: 7 passed.
- [ ] **Step 5: Commit** `poster-demo: agent runner with streaming, timeout and replay`.

### Task 4: View helpers and the notebook

**Files:**
- Create: `poster-demo/views.py`, `poster-demo/demo.py`, `poster-demo/tests/test_views.py`, `poster-demo/tests/test_notebook.py`

**Interfaces:**
- Consumes: probe JSON (Task 2), `bugs.*`, `agent.*`.
- Produces in `views.py` (no marimo import, so plain pytest can test it):
  - `atoms_with_arrows(probe: dict, scale: float = 1.5) -> tuple[ase.Atoms, list[dict]]`: marimol vector dicts, two per atom, `{"origin": i, "direction": [dx,dy,dz], "length": |F|*scale, "color": "#00589b"}` for the model and `"#e67e00"` for finite differences; empty list if the forces arrays are null
  - `rotation_frames(probe) -> list[ase.Atoms]`
  - `lights(probe) -> list[dict]` (`name, ok, text` such as "0.0000003 eV/Å (limit 1e-6)" or the failure message)
  - `integrity(work) -> dict` (`probe_unchanged: bool, tests_unchanged: bool`), comparing `probe.py` and `tests/` against the pin by hash
- `demo.py`: PEP 723 header (`marimo>=0.23.16`, `marimol[ase]==0.3.3`, `ase`, `numpy`, `matplotlib`), `app = marimo.App(width="full")`. Cells: imports and `sys.path` insert of its own folder; state (`mo.state`) for probe result, agent lines and agent result; bug buttons and Reset (`mo.ui.button` with `on_click` calling `plant`/`reset` then `run_probe`); viewer cell (`marimol.view_ase` with `extra_data` supplying `vectors`; rotation frames when bug 1 is planted); stress table cell; lights cell; model dropdown and "Ask Claude Code to fix it" button whose handler runs `run_agent` in a thread and appends to state; log cell; after-run cell showing `bugs.diff()`, `integrity()` and the rerun lights; "Play recording" button shown when the result has `error`; bottom cell showing `results/guards.png` if present. Colours from the deck palette (`#00589b`, `#003a70`, `#e67e00`, greens and reds as on the poster).

- [ ] **Step 1: Write failing tests.** `test_views.py`: `test_two_arrows_per_atom`, `test_arrows_overlap_when_clean` (direction and length equal within 1e-6 on a clean probe fixture saved as JSON under `tests/data/`), `test_no_arrows_when_forces_null`, `test_lights_show_message_on_exception`, `test_tampered_probe_is_reported` (edit `work/…/probe.py` copy → `probe_unchanged` false). `test_notebook.py`: `test_notebook_has_inline_deps` (file starts with `# /// script`), `test_notebook_checks` (`uvx marimo check poster-demo/demo.py` exits 0), `test_notebook_exports` (slow: `uvx marimo export html --sandbox poster-demo/demo.py -o <tmp>` exits 0 and the HTML contains no `marimo-error`).
- [ ] **Step 2: Run.** Expected: FAIL, `views` missing.
- [ ] **Step 3: Implement `views.py`, then `demo.py`.**
- [ ] **Step 4: Run.** Expected: 8 passed.
- [ ] **Step 5: Look at it.** `marimo run --sandbox poster-demo/demo.py`; plant each bug and Reset; screenshot each state into the session scratchpad and view them: arrows overlap when clean, split for bug 3; stress table differs in sign for bug 2; trace is not flat for bug 1; nothing overflows at 1440×900.
- [ ] **Step 6: Commit** `poster-demo: notebook front end`.

### Task 5: Resolution rate with and without physics guards

**Files:**
- Create: `poster-demo/experiment.py`, `poster-demo/plot_guards.py`, `poster-demo/tests/test_experiment.py`

**Interfaces:**
- Consumes: `bugs.prepare/plant/run_probe`, `agent.run_agent/command`.
- Produces:
  - `SYMPTOMS = {1: "Fits with a freshly built basis are much worse than expected.", 2: "When I relax a cell with this model it expands when it should contract.", 3: "Molecular dynamics with this model does not conserve energy."}`
  - `grid(models=("claude-haiku-5-5","claude-sonnet-5-5","claude-opus-5-5"), bugs=(1,2,3), arms=("guarded","unguarded"), repeats=5) -> list[Run]`
  - `run_one(run: Run, exe="claude", timeout=300) -> dict`: fresh tree `poster-demo/work-exp/<id>/` (copy of the prepared tree including `.venv`), `plant`; unguarded arm deletes `tests/` and does not copy `probe.py`, prompt is "A user reports: {symptom} Find the cause in the library code under src/ and fix it. Stop when you are confident, and explain the bug in two sentences."; guarded arm copies `probe.py` in and uses `prompt.txt`. Afterwards runs the clean probe from outside the tree. Record: `id, bug, model, arm, repeat, resolved, exact_restore, seconds, cost_usd, turns, error`. Deletes the tree.
  - `main()`: runs the grid sequentially, appending to `poster-demo/results/guards.jsonl`, skipping ids already present; `--dry-run` prints the plan and count
  - `plot_guards.py`: reads the jsonl, writes `poster-demo/results/guards.png` and prints the table; grouped bars by model, guarded and unguarded, `n` resolved of `N` above each bar, y axis 0–100%

- [ ] **Step 1: Write failing tests** with `fake_claude.py` (new modes: `fix` applies the reverse edit, `noop` does nothing): `test_grid_has_90_runs`, `test_guarded_fix_counts_resolved`, `test_noop_counts_unresolved`, `test_unguarded_tree_has_no_probe_or_tests` (the fake records `os.listdir`), `test_grid_resumes` (run 3, restart, 3 records and no repeats), `test_plot_counts_match_jsonl`.
- [ ] **Step 2: Run.** Expected: FAIL, `experiment` missing.
- [ ] **Step 3: Implement both files.**
- [ ] **Step 4: Run.** Expected: 6 passed.
- [ ] **Step 5: Commit** `poster-demo: guards experiment harness and plot`.
- [ ] **Step 6: Run the real grid** in the background: `uv run python poster-demo/experiment.py`. 90 runs; from the trial, roughly $15–35 of model usage and one to two hours. Then `plot_guards.py`, view the PNG, commit `results/guards.jsonl` and `guards.png` with the table in the message. Report the result as measured, whichever way it falls.

### Task 6: Recordings, README and repo pointers

**Files:**
- Create: `poster-demo/README.md`, `poster-demo/recordings/bug{1,2,3}.jsonl`
- Modify: `CLAUDE.md`, `GEMINI.md`, `README.md` (poster-demo lines), remove `poster-demo/trial/` only if James agrees (ask; default keep)

- [ ] **Step 1:** Run the notebook end to end once per bug with Sonnet 5.5, saving each raw stream as the recording (`run_agent` gains `record_to: Path | None`; add `test_record_then_replay_roundtrip` to `test_agent.py`, watch it fail, implement, pass). Confirm `summarise` output reads well on the real streams; fix and add a regression test from a real event if not.
- [ ] **Step 2:** Turn Wi-Fi-dependent path off (`exe="/nonexistent"`) and confirm the page offers and plays the recording.
- [ ] **Step 3:** Write `README.md`: one-time set-up (`gh auth`, `claude` login, `uv`), `python bugs.py prepare`, warm-up (load the page, plant and reset once), the 60-second patter, fallbacks (hotspot, recording), and the rule that nothing outside `poster-demo/` is touched.
- [ ] **Step 4:** Update `CLAUDE.md`, `GEMINI.md` and the top-level `README.md` to describe the built demo in place of "planned".
- [ ] **Step 5:** Full suite: `uv run --with pytest --with numpy --with ase pytest poster-demo/tests -q`. Expected: all passed, and the cache-untouched fixture passes.
- [ ] **Step 6: Commit** `poster-demo: recordings, README, repo pointers`.
