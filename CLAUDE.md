# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Slides and handouts for four seminars, "Effective Agentic Coding for
Scientific Computing," by James Kermode (University of Warwick). It is a Typst
document project plus one Python figure-generation script — not an application.

## Build

Decks are written in [Typst](https://typst.app/) (tested on `typst 0.14.2`).

```sh
typst compile agentic-coding-seminar-research.typ          # research live deck
typst compile agentic-coding-seminar-research-handout.typ  # research handout
typst compile agentic-coding-seminar-brookes.typ           # Brookes live deck
typst compile agentic-coding-seminar-brookes-handout.typ   # Brookes handout
typst compile agentic-coding-seminar-mpip.typ              # MPIP live deck
typst compile agentic-coding-seminar-mpip-handout.typ      # MPIP handout
typst compile agentic-coding-seminar-cecam.typ             # CECAM live deck
typst compile agentic-coding-seminar-cecam-handout.typ     # CECAM handout
typst compile agentic-coding-seminar-fhi.typ               # FHI Berlin live deck
typst compile agentic-coding-seminar-fhi-handout.typ       # FHI Berlin handout
./check_poster.sh                                          # Anthropic in London A0 poster (compiles and checks it)
```

The handout PDFs are committed to the repo; the live-deck PDFs are
`.gitignore`d and regenerated locally. After a content change, recompile and
commit the affected handout PDF(s).

There is no test suite or linter. To verify a change, compile every affected
version and check the rendered pages for overflow (text spilling onto an extra
page or running off the 16:9 slide); compilation can succeed even when a slide
overflows.

Regenerate the chart figures in `figures/`:

```sh
uv run github_claude_stats.py   # needs `gh auth login -s repo,read:org`
```

## Architecture

All ten `.typ` shims are one-liners that `#import` `deck` from
`agentic-coding-seminar-shared.typ` and call `#deck(version, handout: ...)`.
**`agentic-coding-seminar-shared.typ` is the single source of truth** — make
content and layout edits there, not in the shims.

`#deck(version, handout)` (defined at the top of the shared file) takes:

- `version` — `"research"`, `"brookes"`, `"mpip"`, `"fhi"`, or `"cecam"`. The decks share most
  content; audiences diverge at roughly a dozen `#if version == "brookes"`
  blocks (title, the Brookes-only thesis slide, the case-study ordering,
  anti-pattern examples, outlook, guides, responsible-use, closing question).
  Every such block's `else` branch *is* the research content, so a non-Brookes
  version inherits the research deck by falling through. `mpip` is exactly
  this: it reuses the research deck, overriding only the title, responsible-use
  and discussion slides via `else if version == "mpip"`, and is trimmed for
  time — four research slides (heatmap, Commit Analysis, Atomistica, the
  mograder case study) are gated `#if version != "mpip"` so MPIP skips them.
  Conversely, one slide ("Here's one I made earlier...") is gated
  `#if version != "brookes"`. Some overrides are inline inside a shared slide
  (e.g. a single `#if version == "mpip"` bullet in responsible-use), so a slide
  outside any top-level conditional can still differ between versions. When
  editing a slide, check which conditional (if any) it sits in, and recompile
  every version it affects.
- `fhi` (FHI Berlin, 26 Nov 2026) also falls through to the research deck.
  It adds fhi-only blocks (`#if version == "fhi"`: refreshed commit stats
  up front, a second prompt dissection, ace-jax and UQ-workflow case studies,
  CECAM-style close) and drops research slides with `version != "fhi"` or
  `version not in ("mpip", "fhi")` gates. Slides marked `// TRIM?` are
  candidates to cut after a dry run. Slides cut for the 45-minute slot are wrapped
  in `#if not cut-fhi [` and marked `// CUT (fhi trim)`; `#let fhi-trimmed = false` at the
  top of the shared file restores them all. The two objections slides reappear as backup
  slides after Resources. Design and plan: `docs/superpowers/`.
- `cecam` is different: a separate 10-minute talk that shares no slides. It
  branches right after the helpers (`#if version == "cecam" [...] else [...]`)
  and the other four decks' slides all sit, unindented, in that `else`.
  Edits inside the cecam branch cannot affect the other decks; edits outside it
  cannot affect cecam. Design and plan: `docs/superpowers/`.
- `handout` — when `true`, every `phased-slide` collapses to its final phase,
  turning the build-up deck into a one-page-per-slide shareable PDF.

### Poster

`agentic-science-poster.typ` is an A0 portrait poster (Anthropic in London: AI and
Science, 8 Dec 2026). It is standalone: it does not import `deck()` and shares only
the palette, so edits to it cannot affect the decks. Every type size is one of the
named `*-size` constants at its top. `./check_poster.sh [preview.png]` compiles it to
`agentic-science-poster.pdf` (committed) and fails if the result is not exactly one A0
page, a font is not embedded, a raster image is under 150 dpi at placed size (100 dpi
for the `figures/poster-app-*` photographs), or a type size falls below 20 pt (28 pt
body). Overflow inside a panel still has to be checked by eye on the preview. The printer wants a 40 mm margin and CMYK:
the sheet is laid out on an 805 mm canvas and scaled as a whole to the 761 mm printable width
(`print-scale`, so type prints 5.5% smaller than its constant), and the check script also writes
`agentic-science-poster-cmyk.pdf` with Ghostscript, the file to send, and fails if the margin is
under 40 mm or any RGB colour is left in it (`poster_colour_scan.py`). `poster-loop-figure.typ` imports the poster's `loop-diagram` and compiles it alone to
`figures/closed-loop.pdf` (`typst compile poster-loop-figure.typ figures/closed-loop.pdf`),
which the FHI deck shows just before its Summary slide; recompile it if the diagram changes. The laptop
demo ("Break the physics") is in `poster-demo/`: a marimo notebook (`marimo run --sandbox poster-demo/demo.py`) that
plants a bug in a throwaway ace-jax tree, shows the physics checks failing and runs Claude Code to fix it. It is separate
from the decks and the poster; its README has the layout, the rules (nothing written outside the folder) and the tests
(`uv run --with pytest --with numpy --with matplotlib pytest poster-demo/tests -q`). Design and plan:
`docs/superpowers/`.

### Progressive reveals

`phased-slide(title:, phases:, body)` emits `phases` copies of a slide, passing
the current phase `k` (1..phases) to the `body` lambda. Inside the body, wrap
each block in `phase(k, step, content)`: the block appears on phase `step` and
stays visible after. Hidden blocks are kept with `hide()` so layout does not
reflow between phases. In `handout` mode only the final phase is emitted.

### Styling helpers

The shared file defines its own slide vocabulary near the top — `slide`,
`titleslide`, `sectionslide`, `bullet`, `note`, `warn-block`, `good-block`,
`bad-block`, `codebox`, `twocol`, plus an `accent`/`light`/`warn` colour
palette. Reuse these rather than inlining raw Typst styling, and keep new
slides consistent with the existing ones.

### Figures

`github_claude_stats.py` analyses Claude co-authored commits across the GitHub
orgs listed in its `OWNERS` config. It writes only `figures/heatmap.png` and
`figures/transition.png` (or dated copies with `--fig-suffix=-YYYY-MM`, which
keeps the figures used by already-delivered decks unchanged), plus three JSON sidecars at the **repo root**
(`claude_commit_stats.json`, `all_commits_timeseries.json`,
`contribution_calendar.json`). Those JSON files are neither committed nor
gitignored. `figures/mograder_commits.png` and `figures/repo_qr.png` are not
produced by the script; the QR code came from the `qrcode` library's `qr` CLI.
The poster's `figures/qr-*.png` were made with the same library; `warwick-*.svg` come from
the university's academic poster template, `poster-app-*` from the MMM12 Jeju talk (credits
on the poster), and `uq-model-compare-disc-poster.pdf` is `fig8_model_compare_disc.pdf` from
`si-qoi-uq-paper`.
`plot_acejax_pareto.py` (`uv run --with matplotlib plot_acejax_pareto.py`) redraws
the CECAM ace-jax figure from `figures/acejax-si-pareto-a100.json` (`--two-panel` writes
`acejax-si-pareto-a100-2panel.png`, force RMSE and QoI side by side with NEP and GRACE added,
for another talk), whose
`source` field records how the points were extracted from ace-jax. The FHI deck
uses newer timings (ace-jax PR 152: GRACE in grace-runtime, MACE in Symmetrix 0.3.0;
PR 157: ace-jax's faster C++ and CUDA kernels). ace-jax on the CPU in opt-in mixed precision
(PR 159/163; GRACE is mixed too), on the A100 float64; MACE in Symmetrix (float64), not Symmetrix-XL
from `figures/acejax-si-pareto-a100-2026-11.json`, drawn tall with
`--stacked --data figures/acejax-si-pareto-a100-2026-11.json`
(writes `acejax-si-pareto-a100-2026-11-stacked.png`). `--uq-front` on the same data file writes
`acejax-si-pareto-a100-2026-11-uq-front.png` (QoI error on the CPU, with GAP, over the
A100; families without calibrated UQ in grey; both Pareto fronts). It shares `--stacked`'s
canvas and fixed axes positions, so on consecutive slides at the same image height the two
figures overlay exactly; keep `STACKED_FIGSIZE`/`STACKED_AX_POS` in step if either changes.
The FHI deck no longer shows the `--uq-front` figure (slide dropped 21 Nov 2026; its GAP comparison
moved to the performance slide), so the overlay constraint above matters only if it returns.
On 21 Nov 2026 the linear ACE (`ace_ffi`) timings in both dated files, and the speed history, were
updated to ace-jax PR 182 (coupled product basis, analytic radial on the GPU; main d95930a); linear
ACE is now the cheapest model at the QoI target, so `--uq-front` annotates its margin over the
best model without UQ. The numbers quoted on the FHI slides and the poster come from these files.
`figures/acejax-si-pareto-a100-2026-12.json` is the November file plus the foundation
models of ace-jax PR 165 (MACE-MH-1, GRACE-OMAT, zero-shot and fine-tuned; its
`source_fm` field). On it, `--fm` writes `acejax-si-pareto-a100-2026-12-fm.png` (stacked
canvas, CPU over A100; the FHI foundation-model slide) and `--poster` writes the vector
`acejax-si-pareto-poster.pdf` (A100 panel, type sized for the poster).
`plot_acejax_speed_history.py` draws the FHI ace-jax performance-over-time figure
(`figures/acejax-speed-history.png`) from `figures/acejax-speed-history.json`;
`--extract ~/gits/ace-jax` re-reads that JSON from ace-jax's git history of
`bench/accuracy_cost/results/**.jsonl`. `--poster` writes the vector
`acejax-speed-history-poster.pdf` (A100 panel only), which sits beside the Pareto figure on the
poster; the two share a figure size (`POSTER_FIGSIZE`).
The shared deck consumes the PNGs via `image("figures/...")`. The script
authenticates through the `gh` CLI.

## Conventions

- Commits with substantive AI contribution carry a `Co-Authored-By: Claude`
  trailer — this is itself the audit trail recommended in the deck.
- `GEMINI.md` covers the same project for Gemini CLI; keep the two roughly in
  sync when project facts change.
