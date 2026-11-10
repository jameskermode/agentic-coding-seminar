# FHI Berlin departmental seminar variant — design

## Intent

A 45-minute departmental seminar (plus 15 min Q&A) for the Fritz Haber
Institute Theory Department (Karsten Reuter), Berlin, **Thursday 26 November
2026, 14:00–15:00**. Host: Hendrik Heenen, who heard the CECAM talk.

Karsten asked for agentic coding to be the **main theme**, with James's MLIP
science used as worked examples rather than as a separate talk. The announced
title and abstract (sent 6 Nov, accepted) are:

> **Effective Agentic Coding for Scientific Computing: Lessons from
> Machine-Learned Interatomic Potentials**
>
> Agentic coding tools such as Claude Code, Cursor and Codex are now part of
> the daily workflow of research groups willing to use them seriously. Used
> well, they can migrate legacy build systems, write numerically validated
> simulation code and maintain CI across multi-language stacks. Used badly,
> they produce plausible nonsense at scale. This talk distils 12 months of
> hands-on experience, including more than 2,000 Claude co-authored commits
> across 26 repositories, into practical patterns and anti-patterns: how to
> structure tasks, what context agents need, and how to verify their output
> when correctness matters.
>
> I will illustrate these lessons with case studies from my group's work on
> machine learning interatomic potentials (MLIPs) for materials failure. The
> central example is ace-jax, a new open-source JAX implementation of ACE
> potentials in which every commit was co-authored with an AI agent. Building
> on this, I will present an end-to-end agentic research workflow applied to
> calibrated uncertainty quantification for ACE potentials. It runs from
> software development through numerical experiments and analysis to
> manuscript preparation, with quality assurance at every stage. Throughout,
> the emphasis is on validation: physical tests, reference implementations and
> calibrated uncertainties are what make agent-assisted science trustworthy. I
> will close with implications for training the next generation of
> computational materials scientists.

**Audience:** PhD students, postdocs and senior researchers in an MLIP /
electronic-structure theory department. They know ACE, DFT reference data and
UQ vocabulary, so case studies can be technically honest without tutorials.
Some heard CECAM; reused CECAM material should go deeper, not be repeated
verbatim.

**The thread that distinguishes this variant:** validation. Physical tests,
reference implementations and calibrated uncertainties are what make
agent-assisted science trustworthy. Training implications are the close, not
the thesis (contrast CECAM, where training was the thesis).

## Goals

- A new deck version `"fhi"` (live deck + handout) built from the research
  deck, with two new case-study sections (ace-jax; the silicon UQ paper as an
  end-to-end agentic workflow) and a second prompt dissection.
- Every factual claim in the abstract either backed by a slide with evidence
  or quietly corrected on the slide (see "Facts to fix").
- Refreshed commit statistics as of November 2026.

## Non-goals

- No mograder (neither the case study nor the demo).
- No live demo run, and no "Here's one I made earlier" reflection slide
  (James: "probably the demo" goes; the prompt dissection stays).
- No ACEpotentials.jl LAMMPS / NeighbourLists GPU port / Atomistica tour.
- No changes to the content of the delivered decks (research, brookes, mpip,
  cecam). Their handout PDFs must not change.
- Not a science talk: the UQ method gets one slide of physics, not a section.

## Anti-goals

- Overclaiming provenance. "Every commit was co-authored" is literally false
  (145/150); an FHI listener could check `git log`.
- Contradicting the announced abstract with a different headline number on
  the commit slide without comment.
- Silent timing creep. The research deck (~38 logical slides) ran ~60 min
  against 45. James has chosen to keep more than fits and trim after a dry
  run; the builder should mark trim candidates rather than cut on their own.

## Constraints

- Edit only `agentic-coding-seminar-shared.typ` plus two new one-line shims
  (`agentic-coding-seminar-fhi.typ`, `agentic-coding-seminar-fhi-handout.typ`)
  following the existing pattern. Add both to the Build list in `CLAUDE.md`
  and `GEMINI.md`.
- `fhi` lives in the research `else` branch (not a separate branch like
  cecam): it falls through to research content and differs via
  `version == "fhi"` / `version != "fhi"` gates, as mpip does. Gating new
  fhi-only slides and suppressing dropped research slides must leave the
  research, brookes and mpip PDFs byte-for-byte unaffected in content.
  Where the fhi order differs from research order (heatmap first), gate a
  copy rather than reorder shared slides.
- Reuse existing helpers (`slide`, `phased-slide`, `twocol`, `bullet`,
  `note`, `good-block`, `bad-block`, `warn-block`, `codebox`) and palette.
- Style rule (memory): bold only headings/lead-in labels, no mid-sentence
  bold.
- Regenerate commit figures with a dated suffix
  (`uv run github_claude_stats.py --fig-suffix=-2026-11`) so the October
  figures used by CECAM do not change.
- Verify by compiling all five versions' affected decks and visually checking
  every fhi page for overflow; commit the fhi handout PDF (and no other
  handout should change).

## Running order

Times are rough; total intentionally exceeds 45 min (James will trim after a
dry run). "Trim candidate" marks are the builder's suggestions for him.

| # | Section | Slides | Source |
|---|---|---|---|
| 1 | Title | Title: announced title + subtitle "Lessons from Machine-Learned Interatomic Potentials"; "26 November 2026 · Fritz Haber Institute, Theory Department seminar, Berlin"; Warwick disclaimer | new fhi branch of title conditional |
| 2 | Opening | "Can you spot when I started using Claude?" heatmap, as at CECAM (2-year heatmap) with refreshed `-2026-11` figure and caption count | CECAM slide 3 phase 1 style |
| 3 | | Commit Analysis (activity types; four repo archetypes), numbers refreshed from the new `claude_commit_stats.json` categories | research slide, gated to include fhi |
| 4 | | Framing: validation is what separates plausible from correct; agent-assisted science is trustworthy only with physical tests, reference implementations, calibrated uncertainties. One slide | new |
| 5 | Background | Tool spectrum; agentic loop (James: keep both). Other research opener slides (LLM chatbot, agentic vs vibe, objections) are trim candidates | research |
| 6 | Patterns | Section slide; Patterns 1–4 | research |
| 7 | | Prompt dissection A: LJ pair potential (unchanged, 2 phases) | research |
| 8 | | Prompt dissection B: UQ study spec (new, same visual format) | new; see below |
| 9 | ace-jax | 4 slides | new; see below |
| 10 | UQ workflow | 5 slides | new; see below |
| 11 | Anti-patterns | Section slide; Anti-patterns 1–4, with MLIP examples swapped in where they fit (see below) | research + fhi edits |
| 12 | Close | Benchmark task ("once fully specified, difficulty collapses"); "Where did we learn to do this?"; training implications (research outlook / struggle-as-pedagogy / PhD advice, James: keep for now); summary; discussion with QR + acknowledgements | research + CECAM slides |

Builder's call: whether training-close slides are reused from CECAM (which
already compress the argument into 2–3 slides) or from the longer research
sequence; CECAM's versions are preferred for length. Choosing between "Where
did we learn", HetSys policy and research "Outlook"/"Advice for PhD students"
slides is left to James at trim time; include them and mark.

## New slide content

### Prompt dissection B — the UQ study spec

Source: `~/gits/si-qoi-uq-paper/docs/dev/specs/2026-10-31-silicon-qoi-uq-propagation.md`
(241 lines, header "For Claude Code, working in the ace-jax repository").
Same two-phase format as the LJ slide: phase 1 raw excerpt, phase 2 same
excerpt with coloured underlines and a "Why the spec is shaped this way"
column using the same pattern colours. Phrases to mark:

- "calibrated only on held-out energies, forces and virials (never on the
  QoIs themselves)" — pre-commitment against tuning on the target.
- "Do NOT try to combine per-atom force ellipsoids into QoIs" — the human
  supplies the method choice (hoard / spec first).
- "Reconnaissance (do first; report findings before heavy compute)" and "If
  anything differs materially from this spec … stop and report rather than
  improvising" — a recon gate.
- Named unit tests: linearity to machine precision; finite differences in θ;
  stress convention matches the fitted virial rows (red/green TDD with
  physical tests).
- "Run in float64", "Fix and record all seeds" — tooling & reproducibility.

Point to make: a toy prompt is a paragraph; a research spec is ~240 lines of
the scientist's judgement. The excerpt must be a short selection (≈8–12
lines); do not try to fit the whole spec.

### ace-jax (4 slides)

Facts verified from `origin/main` of `github.com/ACEsuit/ace-jax` on
2026-11-10 (150 commits, 19 Sep – 9 Nov 2026):

1. **What it is and how it was built.** JAX implementation of ACE, CPU/GPU,
   `pip install ace-jax`. 145/150 commits carry a Claude co-author trailer;
   the five without are the initial commit (which still says "Generated with
   Claude Code"), a LICENSE web edit, and three squash merges with empty
   bodies (#112, #116, #121). Phrase as "every line of code" or "all but a
   licence edit"; not "every commit". The first commits sync an earlier
   `acegp` repo, so avoid "built in 7 weeks". Sizes: ~24.6k lines `src/`,
   ~29.5k lines tests (157 files), ~24.2k `bench/`. Stack: Python/JAX, Julia
   compiled AOT with `juliac --trim` into wheels (coupling), C++ XLA FFI
   kernel, CUDA kernel. Reuse the CECAM Pareto figure
   (`figures/acejax-si-pareto-a100.png`).
2. **The validation ladder.** Reference implementations: ACEpotentials.jl
   (`julia/` regenerates bit-exact fixtures, "never hand-edit"), ML-PACE C++
   and python-ace (`pace_ref/`), unpatched-upstream oracle for the compiled
   coupling. Tolerances mostly 1e-12–1e-14; ML-PACE parity max errors
   4.8e-14 / 4.1e-10. Physical tests: finite-difference gradients; rotation
   and permutation invariance of built bases; rotation equivariance of the UQ
   output; virial sign convention; vmapped MD with no COM drift (<1e-10);
   FFI kernel VJP vs JAX. Calibrated UQ: force coverage at nominal 0.90 is
   0.898 in distribution, 0.903 crack, 0.885 crack tip, 0.937/0.941 edge/screw
   dislocations (`docs/dev/ard-validation.md`). CI: 9 workflows — test
   shards over Python 3.11–3.14, lint, docs (each marimo tutorial runs),
   julia-parity, prior-parity, pace-parity (builds ML-PACE with cmake),
   coupling wheels on 4 platforms, PyPI publish. Honest caveat: GPU tests run
   by hand on lestrade, not in CI.
3. **Context the agent gets.** `CLAUDE.md` (167 lines: module map, which
   tests skip and the env vars that turn skips into failures, float64
   policy, a GPL licence guard "add no code derived from ML-PACE's GPL C++ to
   `src/`"); `skills/ace-jax/SKILL.md` (634-line usage skill kept in step
   with the API); `docs/dev/` with 14 dated specs, 16 plans and results
   reports (spec → plan → results). Spikes archived at a tag rather than
   kept on main.
4. **Bug #57 and post-mortem #70**, deeper than CECAM:
   `docs/dev/postmortem-pr57-coupling-columns.md`. Every Python-built basis
   paired columns with the wrong product (229/230 columns permuted), so B
   functions were not rotation invariant. Found from a fit (GAP-18 Si force
   RMSE floor 0.19 vs 0.13 eV/Å for ACEpotentials), not by any test. Five
   test layers each missed it (Julia parity tested the evaluator, not the
   builder; comparisons up to permutation; the one end-to-end test used a
   safe ordering; primed cache; no reference-free invariance test). Fix:
   built-basis parity against Julia (≤2e-14) and invariance tests; missing
   fixtures now fail rather than skip. Message: every test was green; the gap
   was which question the tests asked.

Optional fifth beat if room (trim candidate): performance — C++ FFI kernel
10–18× in JAX-MD; CUDA kernel (#126) 2.9–8.0× over same-node XLA in float64,
2.0–3.2× over patched ML-PACE. Credit the kernel vaguely (see "Answered by James during review").

### UQ paper as an end-to-end agentic workflow (5 slides)

Source: `~/gits/si-qoi-uq-paper` (local), arXiv:2611.08678, Zenodo
10.5281/zenodo.23986930 (v1.0.0, 5 Nov 2026). Title: *Jackknife-conformal
uncertainty for linear ACE potentials: calibrated forces and silicon
properties compared with Bayesian and POPS baselines* (Kermode, target JCP).

1. **The science on one slide.** CR3 (delete-one-configuration) jackknife
   covariance on the BLR posterior, scaled once by a conformal quantile;
   propagated to 20 silicon QoIs (libAtoms silicon-testing-framework) by
   implicit-differentiation delta rows and 200-member committees. GAP-18 Si,
   models o3d12 (p = 223) and o4d20 (p = 5476). 95 % coverage
   (`results/coverage.csv`):

   | model | CR3 × λ_F | B1 Bayes × q̂ | B2 POPS | B3 CR3, λ=1 |
   |---|---|---|---|---|
   | o3d12 | 17/20 | 15/20 | 15/20 | 8/20 |
   | o4d20 | 15/20 | 12/20 | 17/20 | 5/20 |

   With the defect discrepancy term: 20/20 and 18/20. Use an existing paper
   figure from `bench/si_qoi_uq/figures/` or `talk/` (builder picks; the
   four-method summary figure is the likely fit) rather than a new plot.
2. **Timeline.** 196 commits, 194 with Claude trailers. First 17 are
   squash-merged ace-jax history (19 Sep – 27 Oct); the study proper is 179
   commits 31 Oct – 8 Nov (62 on 2 Nov). Phases: spec + recon (`f1ca7de`,
   31 Oct) → software with FD-checked delta rows (`5d81164`, tests
   `344fdae`) → experiments (fits, committees, POPS sweep; ARD → BLR switch
   `c10cfb9`) → analysis (defect bias, OOD held-out cracks and screw
   dislocations) → ~60 writing commits → LaTeX, reference check, arXiv
   package → Zenodo `9043ad0`. The study drove three upstream ace-jax fixes
   (#136, #137, #141). A timeline graphic is appropriate here; numbers and
   dates should be read from git, not this doc, at build time.
3. **QA at every stage.** Spec with recon gate; `RECON.md` research log (364
   lines: dated author decisions, negative results, selection-risk notes,
   e.g. estimator "NOT chosen on that basis (that would tune on the DFT
   QoIs)"); physical tests (linearity 1e-9, FD in θ, virial rows = fit's
   design rows, implicit-diff vs central differences); reference
   implementations (POPSRegression package; BLR/CR3 parity 2.3e-6; QR mean to
   1.7e-6); calibration diagnostics (coverage with Beta credible intervals,
   RMS z, CRPS, Bayes factors, delta vs committee, OOD sets); reproducibility
   (`uv.lock`, `run_metadata.json` with git hash/dirty flag/seeds, report
   generated by `run.py --all`, manuscript generated from `results/` by
   `paper.py`, references verified against publisher records, a "what was
   fixed in advance" pre-registration paragraph).
4. **What was caught.** Pick 3–4 for a good-block/bad-block slide: `766bd96`
   discrepancy term silently used test-split defect cells though the text
   said training-only (fixed, numbers changed 1.597 → 1.577 eV); `0876e73`
   unequal comparison rule in Fig. 7 (coverage fell 0.95 → 0.79 on a shared
   rule; shortfall "reported as found (no retuning)"); `3b1127b` dict-key bug
   made both models print the same range; `63fa148` apparent Mondrian
   advantage was a weighting artefact; `30480dd` stale figure drawn before
   its inputs were rerun; POPS default committees failed and were reported
   as failed. Point: the agent makes these errors at scale; the QA catches
   them because the scientist designed what to check.
5. **Provenance and declaration.** Quote the AI-use statement from
   `bench/si_qoi_uq/artifact/paper.py` (lines ~1474–1479): Claude Code (Opus
   5.5) wrote and ran the analysis software and drafted text; did not
   generate or alter data; author checked code, results and text; session
   transcripts available. Plus acknowledgement of Anthropic AI for Science
   credits. Link back to the "audit trail" recommendation.

### Anti-pattern examples from these repos

Swap in, fhi-only, where they fit the existing four anti-patterns:

- Trusting output you can't verify → bug #57 (all green, wrong physics) or
  ace-jax #129: tests that "compared a recompute with itself … A forced wrong
  reuse now fails all three; before, it passed."
- Unreviewed code on collaborators → silent-skip tests turned into failures
  (`ACEJAX_REQUIRE_FIXTURES`) so CI can't pass by skipping.
- Over-engineering → builder's call whether an example exists; otherwise keep
  research content.

## Facts to fix

| Abstract claim | Evidence | Slide wording |
|---|---|---|
| "every commit was co-authored" | 145/150 (see above) | "every line of code" or "all but a licence edit" |
| "more than 2,000 commits across 26 repositories" | CECAM figure says 2,332 across 52 (Oct 2025–Oct 2026) | Re-run stats; reconcile 26 vs 52 (likely a threshold or owner-set difference) and state one consistent count; check with James if they differ |
| "migrate legacy build systems" | QUIP/f90wrap Meson work in Commit Analysis | covered by the Commit Analysis slide |
| "numerically validated simulation code", "CI across multi-language stacks" | ace-jax validation ladder and CI | ace-jax slide 2 |
| "calibrated uncertainties" | ard-validation coverage; paper coverage table | ace-jax slide 2, UQ slide 1 |

## Settled during review (designer's calls, check these)

- **Trim-candidate marks:** Typst comments (`// TRIM?`) plus a list in the
  hand-off message. No visible on-slide marker, so nothing leaks into the
  committed handout.
- **Headline count:** match the abstract's framing. Count Claude co-authored
  commits in the 12 months before the run (computed from per-commit dates in
  `claude_commit_stats.json`, not by changing `SINCE_DATE`), and quote repos
  with ≥10 such commits (in the October data, exactly 26 of 52 repos meet
  this, which explains the abstract's "26"). If the refreshed numbers
  contradict "more than 2,000 across 26", report to James before putting
  them on a slide.
- **2-year heatmap:** `--heatmap-years 2 --fig-suffix=-2y-2026-11`, matching
  CECAM's naming.
- **Paper figures:** copy the chosen PNGs from
  `~/gits/si-qoi-uq-paper/bench/si_qoi_uq/figures/` into `figures/`
  (Typst cannot read outside the project root).
- **CECAM close slides** ("Benchmark task…", "Where did we learn…",
  Discussion) are copied into the research `else` branch behind an fhi gate.
- **LJ slide** gets a non-"demo" title for fhi; the "Demo – Claude Code live"
  section slide is gated out for fhi.

## Answered by James during review

- **Unlisted research slides** (Pedagogical Tensions; Which friction is
  worth keeping?; Speedup grows with expertise; wider landscape; Three ways
  agentic coding accelerates research; the per-repo "1.2k commits" chart;
  Anti-pattern 3 stateful notebooks; Responsible Use guidance; Resources):
  keep all for fhi for now, marked `// TRIM?`. The per-repo chart needs an
  fhi copy with refreshed numbers from the new stats run. Section slides for
  dropped sections ("Further examples", "Research codebases", "Demo – Claude
  Code live") are gated out.
- **CUDA kernel credit (ace-jax #126):** the external contributor cannot be
  named. Use vague wording (e.g. "CUDA kernel developed with an external
  contributor, also heavily Claude-assisted") on any slide that mentions the
  kernel or its timings, including the Pareto figure caption, and soften the
  provenance line accordingly ("agent co-authored throughout", not "every
  line by Claude and me"). No name in the acknowledgements.

## Left to the builder

- Exact slide layouts, reveal phasing, figure choice within the named sources.
- Whether the framing slide (row 4) quotes anything; no Kresse rebuttal is
  required for this audience.
- Which training-close slides to include initially (mark all as trim
  candidates for James).
- The fhi Discussion/closing question (default: CECAM's "Who will train the
  researchers of the future…", with QR and acknowledgements).
