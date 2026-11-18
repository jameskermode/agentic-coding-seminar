# Anthropic in London poster and laptop demo — design

## Intent

An A0 portrait poster and a laptop demo for the Science Poster session at
**Anthropic in London: AI and Science**, Old Sessions House, Clerkenwell,
**Tuesday 8 December 2026**. Posters are live 10:45–12:30 on the ground floor,
ten stations, each with a plinth or high table for a laptop and Wi-Fi.

Registered title and abstract:

> **Agentic Science with Claude Code: From Software to Paper in Materials
> Modelling**
>
> Over the past year, Claude Code has become central to how my group does
> computational materials science, with more than 2,000 Claude co-authored
> commits across 26 repositories. I will demo ace-jax, a new open-source JAX
> implementation of machine learning interatomic potentials written from
> scratch in eight weeks, in which every commit was co-authored with Claude.
> It matches the accuracy of established codes and sits close to the Pareto
> front for cost versus accuracy. I will also show an end-to-end agentic
> workflow that took a research question on calibrated uncertainty
> quantification from code through experiments and analysis to a manuscript
> in preparation. The focus is on what makes this trustworthy: validation
> against physical tests and reference implementations, with quality
> assurance at every stage. I will also cover what it means for training the
> next generation of computational scientists.

**Audience:** Anthropic staff and AI-for-science people. Mostly not materials
modellers. They know agents, benchmarks (Terminal-Bench is familiar to the AI
labs) and self-driving labs; they do not know ACE, DFT or lattice trapping.

**What James wants a visitor to leave thinking** (his words): materials
modelling is an exciting area for AI-for-science investment, because of the
scope for closed-loop verification and validation without the need for
self-driving labs.

So the poster is a pitch, not a summary of the talk. ace-jax, the six-day UQ
paper and the Terminal-Bench-Science task are evidence for the claim, not the
subject.

## Goals

- A passer-by reads the claim from three metres and understands it without
  knowing any materials science.
- Someone who stops for two minutes sees three independent pieces of evidence
  that the loop works on real research today.
- The demo lets a visitor watch the loop close, in about 90 seconds.
- The human role is stated plainly: the agent can write every check; choosing
  which checks define "correct" is the scientist's job.
- Training the next generation keeps one A4-sized box (210 × 297 mm at print
  size) towards the end of the poster. James asked for this explicitly.

## Non-goals

- No change to any existing deck, shim or handout.
- No new benchmark runs. Figures are re-rendered for print from results that
  already exist. The Pareto figure is redrawn with the foundation-model rows
  merged into ace-jax on 17 Nov 2026 (PR 165), which is new to this repo but
  not a new calculation.
- Not a handout of the FHI talk: patterns, anti-patterns, tool spectrum and
  objections are left out.

## Anti-goals

- A wall of text. If the body copy needs a font below the minimum in
  Constraints to fit, cut copy.
- Overclaiming. "No human needed" is not the message, and the loop closes
  against DFT and physical law, not against experiment. One line says so.
- Looking like an advert for a product. The evidence is the group's research.

## Constraints

- **Artwork:** A0 portrait, 841 × 1189 mm, high-resolution PDF, one page,
  fonts embedded. Emailed to emilyl@weareamplify.com and
  somerset@weareamplify.com by **Friday 27 November 2026**. The agency prints
  and installs it on 7 December.
- The FHI talk is on 26 November, so a reviewable draft is wanted by about
  **Monday 23 November**.
- **Reply-all to Bailey by Thursday 19 November:** presenter James Kermode;
  title as registered above; artwork will be sent for printing (no existing
  poster). James sends this himself.
- Typst 0.14.2, Arial, the deck's palette (`accent #005BA1`, `accent2
  #003870`, `light #EEF4FB`, `warn #FFF3E0`, `green #E8F5E9`, `red-bg
  #FDECEA`).
- Legibility: headline readable at 3 m (cap height about 25 mm or more, so
  roughly 100 pt); body copy no smaller than 28 pt; captions and credits no
  smaller than 20 pt.
- Raster images at 150 dpi or better at printed size; plots as vector where
  the generating script is in this repo.
- Repo convention (memory): bold only for headings and lead-in labels, never
  mid-sentence.
- The demo must survive bad Wi-Fi.

## Approaches

Three layouts were mocked up to scale
(`.superpowers/brainstorm/84579-1794992110/content/poster-layout.html`).

- **A · The loop as hero.** Claim as headline, a large closed-loop diagram at
  the top, then ace-jax, the six-day paper and TBS as three pieces of evidence,
  then training, demo pointer and QR codes. Needs one new figure.
- **B · Three case studies.** Classic three-column academic poster, one column
  per project, argument at the bottom. Least new work, but a passer-by sees
  three projects before the claim.
- **C · Billboard.** One sentence over the top third and three headline
  numbers. Most eye-catching, least evidence on the sheet.

**James picked A.** The pitch is the loop, and A is the only layout in which
the loop is the largest thing on the sheet. C's headline numbers are borrowed
into A's evidence panels (my call).

For the demo, three options were considered: "Break the physics" (visitor
plants a bug, the checks catch it, Claude Code fixes it), a live build from a
spec (5–10 minutes, visitors arrive mid-run), and a results notebook (shows
the output, not the loop). **James picked "Break the physics".**

## Poster design

A new standalone file, `agentic-science-poster.typ`, compiled to
`agentic-science-poster.pdf` (committed, like the handouts). It does not go
through `deck()`: the slide helpers are defined inside that function and are
slide-shaped. The poster defines its own small helpers (panel, heading,
caption, callout) with the same palette, so it looks like the same family (my
call).

Layout, top to bottom, percentages of sheet height:

```
┌──────────────────────────────────────────────────────────────┐
│ Title · James Kermode · Warwick · logos                  ~9% │
├──────────────────────────────────────────────────────────────┤
│ HEADLINE CLAIM (one sentence, ~100 pt)                   ~6% │
├───────────────────────────────────────┬──────────────────────┤
│ The closed loop (large diagram)       │ Scale: heatmap,      │
│ spec → agent → three checks → pass    │ commit counts.       │
│ or back round. Human picks checks.    │ Contrast with a      │
│                                  ~21% │ wet-lab loop.        │
├───────────────────────────┬───────────┴──────────────────────┤
│ Evidence 1 · ace-jax      │ Evidence 2 · question to         │
│ "8 weeks"                 │ preprint, "6 days"               │
│ Pareto figure, validation │ timeline strip, coverage figure, │
│ ladder, bug #57      ~26% │ what the checks caught           │
├───────────────────────────┴──────────────────────────────────┤
│ Evidence 3 · Terminal-Bench-Science, "≈1 hour, $7–13"   ~13% │
│ task table · crack-tip image · difficulty collapses          │
├──────────────┬───────────────────────────┬───────────────────┤
│ Training     │ Try the demo: Break the   │ QR codes ·        │
│ (A4 box)     │ physics              ~18% │ provenance ·      │
│ 210 × 297 mm │                           │ funders           │
└──────────────┴───────────────────────────┴───────────────────┘
```

The builder may adjust the proportions to make the copy fit at the minimum
sizes; the order, the relative prominence of the loop, and the A4 training box
are fixed.

### Panel content

Numbers below are the deck's, as of the dates given in
`agentic-coding-seminar-shared.typ`. Re-read each from its source when
building, and use the current value.

**Headline.** A sentence in plain words carrying the claim, for example: "In
materials modelling, the whole check on correctness runs in software: an agent
can iterate against physics in minutes, with no robot lab in the loop."
Wording is my proposal; James to edit.

**The closed loop.** One new diagram, drawn natively in Typst or as a
hand-written SVG (no new package dependency). Nodes: scientist's question and
spec → agent writes and runs code → three gates → result, with a return arrow
from any failed gate to the agent, labelled with the loop time (seconds to
minutes). The three gates are the deck's three pillars, in the deck's words:

- Physical tests: invariances, conservation laws, finite differences; checks
  that need no reference code.
- Reference implementations: independent codes, run in CI, at tolerances
  chosen by a human.
- Calibrated uncertainties: error bars that cover the truth at the stated
  rate, including out of distribution.

The scientist sits outside the loop, with two labelled roles: asks the
question, and chooses which checks define "correct". A one-line caveat under
the diagram: the reference here is DFT and physical law; agreement with
experiment is a separate, slower loop (my call, to keep the pitch honest for
an audience that will ask).

**Scale.** The contribution heatmap (`heatmap-aligned-2026-11`), "2,598 Claude
co-authored commits in 12 months, 28 repositories with 10 or more each" (stats
run 10 Nov 2026; the abstract's "more than 2,000 … 26 repositories" is the
older figure). A two-row contrast: self-driving lab loop (robots, consumables,
hours to days per iteration) against this loop (a laptop or one GPU node,
seconds to minutes). Keep the contrast qualitative; no invented numbers.

**Evidence 1 · ace-jax.** Big number "8 weeks" (first commit 19 Sep 2026).
Content from the FHI slides "what it is and how it was built", "Pareto-optimal
among MLIPs with calibrated UQ", "the validation ladder" and "every test
green, wrong physics (#57)":

- One sentence on what it is, pitched for non-specialists: a from-scratch,
  open-source code for machine-learned force fields, with built-in calibrated
  error bars. `pip install ace-jax`.
- Agent co-authored throughout (145 of 150 commits at the time of the FHI
  slide; the repo is at 160 now, recount); more test code than library code
  (24.6k source lines, 29.5k test lines).
- A re-rendered Pareto figure (see Figures for print) that adds the two
  foundation-model families, each drawn as an arrow from zero-shot to
  fine-tuned. The message James wants from it: fine-tuning brings foundation
  models down to accuracy comparable with the bespoke models, but they stay
  slower. At the time of writing, on the A100: fine-tuned MACE-MH-1 QoI error
  0.29 at 6.07 µs/atom-step (float64) and GRACE-2L-OMAT-large 0.23 at 5.60
  (mixed), against linear ACE o4d20 at 0.75 and MACE c16L0 at 0.65 at the
  QoI target of 0.5. Caption for a non-specialist: lower left is better;
  colour marks models with calibrated error bars; arrows show fine-tuning.
- Validation ladder as three short rows matching the three gates: parity with
  independent codes to 5×10⁻¹⁴ eV/atom; forces against finite differences and
  rotation/permutation invariance; force coverage 0.898 at nominal 0.90 in
  distribution, 0.885–0.94 on cracks and dislocations never seen in training.
- Bug #57 as a red callout: every test green, wrong physics; found from a fit,
  not by a test; fix added reference-free invariance tests. Closing line: the
  tests were right about the questions they asked; choosing the questions is
  the human work.

**Evidence 2 · research question to preprint.** Big number "6 days". Content
from the FHI slides "Six days from spec to preprint", "The science",
"Quality assurance at every stage" and "What the checks caught":

- The six-stage timeline strip (31 Oct spec → 5 Nov release), restyled.
- `uq-model-compare-disc` figure with a one-line plain caption: error bars on
  20 silicon properties cover the DFT answer at the stated rate.
- "What the checks caught": data leak, unequal comparison, silent overwrite,
  stale figure, each in a few words; then the green line: caught because the
  checks were designed in advance.
- Citation: J. R. Kermode, arXiv:2611.08678 (2026); Zenodo
  10.5281/zenodo.23986930. The poster says "preprint", not the abstract's
  "manuscript in preparation".

**Evidence 3 · Terminal-Bench-Science.** Big number "≈1 hour, \$7–13" against
"16–24 h expert estimate". Content from the slide "Benchmark task: once fully
specified, difficulty collapses": one sentence on the `si-fracture-fbc` task
for non-specialists (find the load at which an atomic-scale crack in silicon
advances, implementing the method from scratch), the version/change/result
table, the crack-tip image, the TBS headline scores, and the callout "Once a
task is fully specified, the difficulty collapses. The human work is choosing
the scientific question and validating results." A linking line ties it to the
loop: a benchmark task is the same loop with the checks written down in
advance.

The slide's table names other labs' models (GPT-6 Astra) alongside Opus 5.5.
It is kept as on the slide, because it is the factual record (my call; James
to confirm, given the venue).

**Training (A4 box, 210 × 297 mm, warn colour).** From "Where did we learn to
do this?", the HetSys policy slide and "Assessing understanding, not typing of
code":

- The two skills the loop still needs from a person: asking the question, and
  deciding what counts as correct.
- They were learned through struggle; without it they will not be automatic.
  Decide deliberately which friction is educational.
- What Warwick's HetSys CDT does: build foundations by hand in PhD years 1–2;
  declare substantive use; assess understanding by random mini-vivas on
  submitted code.
- Link/QR to the HetSys AI policy.

**Try the demo.** Title "Break the physics", three steps in large type (pick a
bug, watch the checks catch it, watch Claude Code find and fix it), and the
bug menu (see Demo). An arrow or "on the laptop" cue.

**Footer column.** QR codes with short labels: ace-jax
(github.com/ACEsuit/ace-jax), the preprint (arXiv:2611.08678), this repo
(slides and poster source; `figures/repo_qr.png` exists). New codes made with
the `qr` CLI as before. The provenance sentence, shortened from the paper's
declaration, and one line that the poster itself was built with Claude Code
from this repo. Funding line and EPSRC logo (`figures/ukri-epsrc-logo.png`);
Sulis acknowledgement (EPSRC EP/T022108/1). References in caption size.

### Figures for print

- **Pareto figure, redrawn for the poster.** A new mode of
  `plot_acejax_pareto.py` (for example `--poster`) with vector output (PDF or
  SVG); the existing PNGs are about 75 dpi at poster size. It reads a new
  dated data file, `figures/acejax-si-pareto-a100-2026-12.json`, extracted
  the same way as the November one (its `source` field records how) from
  ace-jax `origin/main` at 00cb411 or later,
  `docs/user/assets/benchmarks/si_accuracy_cost.json`, which now carries the
  `mace_fm` and `grace_fm` families. Read ace-jax with `git show
  origin/main:…`; the local checkout is one commit behind and is not to be
  pulled or modified. The figure keeps the `--uq-front` idea (calibrated-UQ
  models in colour, the rest grey, the front drawn) and adds the foundation
  models as zero-shot → fine-tuned arrows with the seed min–max bar, as
  ace-jax's own `plot_cost.FM_ARROWS` does. One panel or two (A100 and CPU)
  is the builder's choice by what reads at the panel size; type sized for
  A0. The figure's footnote keeps ace-jax's two caveats for these rows: 6 Å
  cutoff not 5 Å, and timings on shared nodes. The polynomial-MLP family
  added in PR 155 is left out to keep the figure readable (my call). The
  November data file and every PNG used by the FHI deck stay byte-identical.
- `github_claude_stats.py`: the aligned heatmap is 2800 px wide, enough for a
  panel up to about 470 mm at 150 dpi. Re-render larger only if the panel is
  wider. Re-running the stats needs `gh` auth and changes the numbers; do it
  only if James asks.
- `uq-model-compare-disc.png` (2072 px) and `si-crack-sw-upper-fold.png`
  (1080 px) come from other repos. Check effective dpi at their placed size.
  If below 150 dpi, re-export from the source (`si-qoi-uq-paper`; the TBS
  task's reference solution) if it is on this machine, otherwise place them
  smaller and tell James.
- **Warwick wordmark and crest:** extract the SVGs from
  `~/Downloads/Academic Poster Templates/Academic Poster Template
  (Portrait)_6.pptx` (`ppt/media/image*.svg`; `image2.svg` is a wordmark, the
  larger ones need looking at) into `figures/`. Use the university's own
  colours for the marks; the rest of the poster keeps the deck palette.
- **Jeju talk slides** (`~/Library/CloudStorage/OneDrive-UniversityofWarwick/
  Documents/Presentations/MMM Jeju Nov 2026.pdf`, 33 slides, 10 Nov 2026) are
  a further source of figures and plain-language science framing, for example
  the multiscale and fracture pictures. Use them where a picture explains
  the materials context to a non-specialist faster than text; crop from the
  PDF as was done for `mlip-uq-sources.png`.

## Demo design: "Break the physics"

**What the visitor sees.** A laptop with a large-font terminal. A menu of
three or four bugs. They pick one. The bug is planted in ace-jax, a short
targeted test run goes red within seconds and names the physical law that
broke. Then Claude Code is started on the broken tree with a fixed short
prompt, diagnoses and fixes it, and the tests go green. About 90 seconds end
to end; the presenter narrates.

**Bug menu.** Each bug is caught by a different rung of the validation ladder,
so the menu maps onto the poster's three gates:

1. Permuted coupling columns in the basis builder (the real bug #57) → caught
   by rotation invariance on a built basis and by built-basis parity.
2. Flipped virial sign → caught by the stress finite-difference test.
3. A wrong force term (for example a dropped factor) → caught by forces
   against finite differences.
4. Optional, if it runs fast enough: an under-scaled uncertainty → caught by
   the coverage test. This is the only one that shows the third gate, so it is
   worth an attempt.

The builder chooses the exact edits and the matching test subset by reading
ace-jax's tests (`tests/test_basis_invariance.py`,
`tests/test_built_basis_parity.py`, `tests/test_efv.py` and neighbours), and
may substitute a bug if one of these cannot be made fast or reliable.

**How it is built.**

- Lives in `poster-demo/` in this repo: bug patches, a `demo` launcher script
  with `break N`, `fix`, `reset` and `replay N` subcommands, the fixed agent
  prompt, and a README with the set-up and the patter.
- Runs against a throwaway copy of ace-jax at a pinned commit, exported
  without `.git`, so the agent cannot find the bug with `git diff` or undo it
  with `git checkout`. It has to reason from the failing physics. `reset`
  re-exports the clean tree.
- The prompt tells the agent a check is failing, asks for diagnosis and a fix
  in the library, and forbids editing tests or tolerances. Permissions for the
  test commands are pre-allowed in the demo directory so nothing prompts.
- Never touches `~/gits/ace-jax` itself.

**Requirements.**

- Each bug's red test run completes in 30 seconds or less on the laptop's
  CPU, with caches warm (JAX compile time is the risk; pre-warm at start-up).
- The agent's fix lands within about two minutes in at least four of five
  rehearsal runs per bug. A bug that does not meet this is dropped from the
  menu.
- Offline fallback: a recorded terminal session per bug (asciinema or
  similar), played by `replay N`, with the red test run still live since it
  needs no network. A phone hotspot is the first fallback before the
  recording.
- Works with the laptop lid at plinth height: font size and colours readable
  from a metre.

## Additions at approval (18 Nov)

- **Framing strip.** The poster frames multiscale materials modelling for a
  broad audience: a way to discover or design materials in silico, or (James's
  focus) to understand and mitigate failure processes, from fracture and
  friction to plasticity and hydrogen embrittlement. It uses the images, with
  credits, from hidden slide 2 of the Jeju Keynote file. It sits between the
  headline and the loop.
- **FHI deck.** The foundation-model figure also goes into the FHI slides.
- **Training box** is A4 landscape, to make room for the framing strip (my
  call).

## Order of work and dates

1. Poster to a reviewable draft (by about 23 Nov), then revisions, then the
   final PDF to the agency by 27 Nov. James sends the email.
2. Demo, after the poster is sent (28 Nov – 4 Dec), with a full rehearsal
   including the offline path before 8 Dec.

The two are separate plans. The only coupling is the bug menu named on the
poster's demo panel: the poster names the three bugs that are certain (1–3)
in general terms, so the demo can still drop or swap one.

## Verification

- `typst compile agentic-science-poster.typ` gives exactly one page of
  841 × 1189 mm (check with `pdfinfo`), fonts embedded (`pdffonts`).
- Render the PDF to PNG and look at it: no overflow, no clipped text, the A4
  box measures 210 × 297 mm.
- Effective resolution of every raster image at placed size is 150 dpi or
  more, or the shortfall is reported.
- Every number on the poster traced to its source (deck comment, repo count,
  paper) and listed in the hand-over.
- James proofs it printed on A3 or A4 before it goes to the agency.
- Existing decks still compile, and the FHI deck's figures are unchanged
  (`git status` shows no modified PNGs).
- Demo: the rehearsal table (bug × run → red time, fix time, outcome) is in
  `poster-demo/README.md`.

## Also to update

- `CLAUDE.md`, `GEMINI.md`, `README.md`: the poster file, its build line, the
  demo directory.
- `.gitignore`: `.superpowers/`.

## Left to the builder

- Exact copy, within the content listed, at the minimum sizes. Cut before
  shrinking.
- Proportions and gutters; the look of the loop diagram.
- Vector or high-dpi route for each figure.
- The exact bug edits, test subsets and launcher implementation.

## Calls I made, for James to check

- Standalone poster file, not a `deck()` version.
- Headline wording.
- The DFT-not-experiment caveat under the loop.
- Keeping the TBS table's other-lab model names at an Anthropic event.
- Using the 10 Nov commit numbers (2,598 / 28) and not re-running the stats.
- No Anthropic or Claude logo on the poster; the product is named in text
  only.
- Demo lives in this repo and runs on a `.git`-less copy of ace-jax.
- Bug 4 (calibration) is optional.
- James is the sole named author. The acknowledgements line says "ace-jax
  contributors" (James: the CUDA-kernel contributor cannot be named), plus
  the group and the UQ review co-authors where their figure or framing is
  used.
- Contact is name, affiliation and the QR codes; no email address or photo
  unless James wants them.
- The demo runs on James's own Mac laptop, on the CPU, with ace-jax pinned to
  the current `main` at build time.
