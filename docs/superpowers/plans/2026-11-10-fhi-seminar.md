# FHI Berlin Seminar Variant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an `"fhi"` version of the deck (live deck plus committed handout) for the FHI Theory Department seminar on 26 Nov 2026. It has two new case-study sections (ace-jax, and the silicon UQ paper as an end-to-end agentic workflow), a second prompt dissection, and refreshed commit statistics. The four delivered decks must render unchanged.

**Architecture:** `fhi` lives in the research `else` branch of `agentic-coding-seminar-shared.typ` and falls through to research content, as `mpip` does. It differs only through gates:
- New fhi-only slides: `#if version == "fhi" [...]`.
- Research slides dropped for fhi: extend existing gates (`version != "mpip"` becomes `version not in ("mpip", "fhi")`) or add `#if version != "fhi"`.
- Where fhi needs a research slide earlier in the deck (heatmap, Commit Analysis, the per-repo chart), gate the research copy out for fhi and add an fhi copy at the new position. Shared slides are never reordered.

Two one-line shims call `#deck("fhi")` and `#deck("fhi", handout: true)`.

**Tech Stack:** Typst 0.14.2; Python via `uv run`; `gh` CLI; git.

**Spec:** `docs/superpowers/specs/2026-11-10-fhi-seminar-design.md`. It holds all slide content, the verified facts and numbers, and the "Settled during review" and "Answered by James" decisions. Read it in full before Task 3. Where this plan and the spec disagree, the spec wins.

## Global Constraints

- Title: "Effective Agentic Coding\nfor Scientific Computing".
- Subtitle: "Lessons from Machine-Learned Interatomic Potentials".
- Author line: "James Kermode · School of Engineering, University of Warwick".
- Date line: "26 November 2026 · Fritz Haber Institute, Theory Department seminar, Berlin".
- Disclaimer: `warwick-disclaimer`.
- No mograder slides of any kind; no live-demo section slide; no "Here's one I made earlier"; no ACEpotentials.jl LAMMPS, NeighbourLists GPU or Atomistica slides.
- Never say "every commit" of ace-jax. Use "agent co-authored throughout" or "all but a licence edit".
- Never name the CUDA kernel contributor. Any slide or caption that mentions the kernel or its timings must say "developed with an external contributor, also heavily Claude-assisted" or similar. This includes the Pareto figure, which times linear ACE with that kernel.
- Bold only headings and lead-in labels. No mid-sentence bold.
- Trim candidates carry a `// TRIM?` comment on the line above the slide. Nothing visible marks them on the slide.
- Figures used by delivered decks are never overwritten. New stats figures use the suffixes `-2026-11` and `-2y-2026-11`.
- Paper figures are copied into `figures/` with a `uq-` prefix. Typst cannot read outside the project root.
- Reuse the shared vocabulary only: `slide`, `phased-slide`, `phase`, `titleslide`, `sectionslide`, `twocol`, `bullet`, `note`, `warn-block`, `good-block`, `bad-block`, `codebox`, `code-bg`, and the palette.
- The research, Brookes, MPIP and CECAM decks and handouts render identically to their pre-change output (the Task 1 golden hashes).
- Numbers on slides come from the spec or are re-read from git or results files at build time. Never from memory.
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Delivered decks drift.** A gate edit such as `!= "mpip"` → `not in (...)` can typo-break research or MPIP output. Pinned by `golden.sh check` in every task.
2. **Slide overflow.** A fixed-size `slide` spills onto an extra page silently. Every task that adds slides updates `$SCRATCH/fhi-inventory.txt` (one line per logical slide) and checks that the handout page count equals its line count. Task 7 also does a visual check of every page.
3. **Provenance overclaims.** "every commit", a named kernel contributor, or a Pareto caption with no contributor note. Pinned by greps in Tasks 4 and 7.
4. **Stale numbers.** The fhi copies of the heatmap, Commit Analysis and per-repo slides must use the refreshed `-2026-11` data, not October or older figures. Pinned by a grep in Task 3: no fhi block references `heatmap.png`, `heatmap-2y-2026-10.png` or the hard-coded "1.2k".
5. **Headline count contradicts the abstract.** If the 12-month count is < 2,000 or the ≥10-commit repo count is not 26, stop and report (Task 2). Do not quietly choose a different phrasing.

---

### Task 1: Golden baseline, shims, title

**Files:**
- Create (scratch): `$SCRATCH/golden.sh`. `$SCRATCH` is the session scratchpad.
- Create: `agentic-coding-seminar-fhi.typ`, `agentic-coding-seminar-fhi-handout.typ`. Copy the MPIP shims and change the version string.
- Modify: `.gitignore` (add `agentic-coding-seminar-fhi.pdf`).
- Modify: `agentic-coding-seminar-shared.typ`, the title conditional (~line 462: add an `else if version == "fhi"` branch).
- Modify: `CLAUDE.md` and `GEMINI.md` (Build list; in Architecture, one sentence: `fhi` falls through to research like `mpip`, with its own gates).

**Interfaces:**
- Produces: `golden.sh record|check`, which covers the 8 existing shims. `$SCRATCH/fhi-inventory.txt`, one line per logical fhi slide in deck order, maintained by every later task.

- [ ] **Step 1:** Write `golden.sh`. `record` renders the 8 existing shims to PNG at `--ppi 30` and stores `shasum`s in `$SCRATCH/golden.sha`. `check` re-renders into a fresh directory and diffs against `golden.sha`, exiting non-zero on any difference.
- [ ] **Step 2:** Run `golden.sh record` on the unmodified tree. Expected: checksums for all 8 shims.
- [ ] **Step 3:** Create the shims and compile `agentic-coding-seminar-fhi.typ`. Expected: the research title ("30 April 2026"), which confirms that fhi falls through.
- [ ] **Step 4:** Add the fhi title branch (Global Constraints values).
- [ ] **Step 5:** Compile the fhi handout. Expected: page 1 shows the FHI title and date. Run `golden.sh check`. Expected: exit 0.
- [ ] **Step 6:** Commit the shims, the shared file, `.gitignore`, `CLAUDE.md` and `GEMINI.md`: "Add fhi deck variant skeleton".

### Task 2: Refresh commit statistics

**Files:**
- Create: `figures/heatmap-2026-11.png`, `figures/transition-2026-11.png`, `figures/heatmap-2y-2026-11.png`.
- Create (scratch): `$SCRATCH/fhi-stats.md`, the numbers that later tasks use.
- The root JSON sidecars are overwritten. They are neither committed nor ignored; leave them uncommitted.

**Interfaces:**
- Produces: `fhi-stats.md` with:
  - `commits_12mo`, the Claude co-authored commits with dates in the 12 months up to the run date;
  - `repos_12mo_ge10`, the repos with ≥10 of those;
  - `commits_all`, `repos_all` and the window start, over the script's `SINCE_DATE` window;
  - the category totals (for Commit Analysis);
  - the per-repo commits and kLOC for the top repos (for the per-repo chart).

- [ ] **Step 1:** Check auth with `gh auth status`. Expected: scopes include `repo` and `read:org`. If not, stop and ask James to run `! gh auth login -s repo,read:org`.
- [ ] **Step 2:** Run `uv run github_claude_stats.py --fig-suffix=-2026-11`, then the 2-year heatmap run with `--heatmap-years 2 --fig-suffix=-2y-2026-11`. Check the flag name with `--help` first. Expected: the three PNGs exist, and `git status` shows no change to any existing PNG.
- [ ] **Step 3:** Compute the `fhi-stats.md` values from `claude_commit_stats.json` with a short `uv run python -c` or a scratch script. Use per-commit dates for the 12-month window; do not edit `SINCE_DATE`.
- [ ] **Step 4: Gate.** If `commits_12mo` < 2000 or `repos_12mo_ge10` ≠ 26, stop and report the numbers to James before going on. Otherwise record the slide phrasing "<commits_12mo> Claude co-authored commits across <repos_12mo_ge10> repositories (≥10 commits each), Nov 2025 – Nov 2026".
- [ ] **Step 5:** Commit the three PNGs: "Refresh commit statistics figures for FHI (2026-11)".

### Task 3: Opening section and research-slide gating

**Files:**
- Modify: `agentic-coding-seminar-shared.typ`.

**Interfaces:**
- Consumes: `fhi-stats.md`; the `-2026-11` figures.
- Produces: the fhi opening, and the research case-study region gated for fhi.

- [ ] **Step 1: Gate out for fhi.**
  - The "Research codebases" sectionslide and the research heatmap, per-repo and Commit Analysis slides (~1137–1275), since they move to the opening.
  - The LAMMPS (~1276), GPU (~1310) and Atomistica (~1346) slides.
  - The mograder section (~1446–1538).
  - The "Demo – Claude Code live" sectionslide (~1687).
  - "Here's one I made earlier" (~1777).

  Where a gate is `version != "mpip"`, change it to `version not in ("mpip", "fhi")`. Do not gate "Three ways Agentic Coding accelerates research" (~1385); mark it `// TRIM?`.
- [ ] **Step 2:** Run `golden.sh check`. Expected: exit 0. Compile the fhi handout, and confirm with `pdftotext … | grep -c mograder` = 0.
- [ ] **Step 3: Add fhi-only slides immediately after the title, in this order.**
  1. Heatmap: title "Can you spot when I started using Claude?", `figures/heatmap-2y-2026-11.png`, caption from `fhi-stats.md` (CECAM slide 3 phase 1 layout).
  2. Commit Analysis: a copy of the research slide with the percentages and counts replaced from `fhi-stats.md` categories. Keep the four archetypes.
  3. The per-repo chart: a copy of the research "1.2k…" slide. Retitle it with the refreshed totals and replace the bars with the `fhi-stats.md` top repos. Mark it `// TRIM?`.
  4. The framing slide from spec row 4, one `note` plus one `warn-block`. Its core sentence is the abstract's: "physical tests, reference implementations and calibrated uncertainties are what make agent-assisted science trustworthy".

  Leave the research opener slides (spectrum, LLM chatbot, agentic loop, agentic vs vibe, objections, pedagogy slides) in their positions. Mark everything except spectrum and agentic loop `// TRIM?`.
- [ ] **Step 4:** Verify:
  - `grep -n 'heatmap.png\|heatmap-2y-2026-10\|1.2k' ` restricted to fhi blocks gives no hits.
  - The handout page count equals `wc -l fhi-inventory.txt`.
  - `golden.sh check` exits 0.
- [ ] **Step 5:** Commit: "fhi: opening with refreshed commit stats; gate dropped research slides".

### Task 4: Patterns — two prompt dissections

**Files:**
- Modify: `agentic-coding-seminar-shared.typ`, the demo region (~1690–1810).

- [ ] **Step 1:** For fhi, retitle the LJ slide "Prompt dissection – pair potential from scratch". Use a title expression, e.g. `title: if version == "fhi" {...} else {...}`, so other versions are untouched. Leave its content unchanged.
- [ ] **Step 2:** After it, add the fhi-only slide "Prompt dissection – a real research spec". It is a two-phase `phased-slide` in the LJ slide's format:
  - Reuse the same `c-spec`/`c-tdd`/`c-stage`/`c-hoard`/`c-tool` colours and the `mark` helper.
  - Left column: an 8–12 line excerpt from `~/gits/si-qoi-uq-paper/docs/dev/specs/2026-10-31-silicon-qoi-uq-propagation.md`, quoted verbatim, with omissions shown as "…". It must include the phrases the spec lists under "Prompt dissection B".
  - Right column: "Why the spec is shaped this way", one bullet per colour.
  - Footer: "Full spec: 241 lines, written for Claude Code."
- [ ] **Step 3:** Check that each quoted phrase is verbatim, e.g. `grep -F "stop and report rather than improvising" <spec file>` for every quoted fragment. Expected: all match.
- [ ] **Step 4:** Update the inventory. Verify that the page count equals the inventory and that `golden.sh check` exits 0. View the PNG of the new slide at `--ppi 60` and check for overflow.
- [ ] **Step 5:** Commit: "fhi: second prompt dissection from the UQ study spec".

### Task 5: ace-jax section

**Files:**
- Modify: `agentic-coding-seminar-shared.typ` (fhi-only block placed after the patterns and dissections, before "Anti-patterns").

- [ ] **Step 1: Re-verify the spec's ace-jax numbers** against `~/gits/ace-jax` `origin/main`. Run `git fetch` first, but do not pull or check out.
  - Count commits with `git log origin/main --oneline | wc -l`.
  - Count trailers with `git log origin/main --format=%B | grep -c 'Co-Authored-By: Claude'`.
  - Count workflows with `git ls-tree origin/main .github/workflows/ | wc -l`.

  Update the slide text if anything changed since 2026-11-10.
- [ ] **Step 2: Add the section.** A `sectionslide("ace-jax", subtitle: "Agent-built, human-validated")`, then the four slides in the spec's "ace-jax" order:
  - What it is and how it was built: reuse `figures/acejax-si-pareto-a100.png`. Its caption must carry the CUDA-kernel contributor note.
  - The validation ladder.
  - The context the agent gets.
  - Bug #57 and post-mortem #70, using `bad-block` → `good-block` with reveals.

  Add the optional performance slide marked `// TRIM?`, with the contributor note. The CECAM footer citations (GAP-18, ACEpotentials.jl, pacemaker, MACE) carry over to the first slide.
- [ ] **Step 3:** Provenance grep over the fhi blocks:
  - `grep -n -i 'every commit'` gives 0 hits.
  - Every line mentioning `CUDA` or the Pareto figure has the contributor wording nearby (check by eye).
- [ ] **Step 4:** Update the inventory. Verify the page count, `golden.sh check`, and view each new slide.
- [ ] **Step 5:** Commit: "fhi: ace-jax case study section".

### Task 6: UQ paper — end-to-end workflow section

**Files:**
- Create: `figures/uq-summary.png`, plus at most two more `figures/uq-*.png`, copied from `~/gits/si-qoi-uq-paper/bench/si_qoi_uq/figures/` or `figures/talk/`. The default is `talk/talk_summary_o4d20.png` or `fig10_summary.png`; view both and choose the more legible at slide size.
- Modify: `agentic-coding-seminar-shared.typ` (fhi-only block after ace-jax).

- [ ] **Step 1: Re-read the numbers.**
  - Coverage from `~/gits/si-qoi-uq-paper/results/coverage.csv`. Locate it with `find`; the path may be under `bench/si_qoi_uq/`.
  - Commit counts and dates from that repo's git log.
  - The AI-use statement verbatim from `bench/si_qoi_uq/artifact/paper.py` (~lines 1474–1497).

  Any mismatch with the spec gets reported, and the slide uses the files.
- [ ] **Step 2: Add the section.** A `sectionslide("An end-to-end agentic study", subtitle: "Calibrated UQ for linear ACE, from spec to preprint")`, then the spec's five slides:
  - The science, with the table and figure, citing arXiv:2611.08678.
  - The timeline, as a horizontal phase strip built from shared blocks with dates and commit hashes.
  - QA at every stage, as a two-column stage → check list.
  - What was caught: 3–4 items as `bad-block`/`good-block` pairs, with reveals.
  - The provenance and declaration slide, with the verbatim quote in a `note`.
- [ ] **Step 3:** Copy the chosen figures and commit them with the slides.
- [ ] **Step 4:** Update the inventory. Verify the page count, `golden.sh check`, and view each new slide.
- [ ] **Step 5:** Commit: "fhi: UQ paper end-to-end workflow section".

### Task 7: Anti-pattern examples, close, handout, final check

**Files:**
- Modify: `agentic-coding-seminar-shared.typ` (anti-patterns ~1813–1970; close ~1971–2289).
- Modify: `agentic-coding-seminar-fhi-handout.pdf` (create and commit).

- [ ] **Step 1: Anti-pattern swaps.** Inside the existing anti-pattern slides, add `#if version == "fhi"` alternatives only where the spec names an example:
  - Trusting output you can't verify: ace-jax #129 "compared a recompute with itself", or #57.
  - Unreviewed code: silent-skip → `ACEJAX_REQUIRE_FIXTURES`.

  Keep the research content elsewhere. "Anti-pattern 3 – Stateful notebooks" stays, marked `// TRIM?`.
- [ ] **Step 2: Close.** Copy the CECAM slides "Benchmark task: once fully specified, difficulty collapses" and "Where did we learn to do this?" into fhi-only blocks before the research Outlook. Gate the research Discussion slide out for fhi and add a copy of the CECAM Discussion slide (QR plus acknowledgements). Mark `// TRIM?` on Outlook, Back to Struggle-as-Pedagogy, the PhD-student advice, Responsible Use and Resources. Gate out for fhi the lecturer and student advice slides if they are not already Brookes-only.
- [ ] **Step 3: Full verification.**
  - Compile both fhi shims and all 8 others.
  - `golden.sh check` exits 0.
  - The handout page count equals `wc -l fhi-inventory.txt`.
  - Render the handout at `--ppi 60` and view every page for overflow or clipped text.
  - `pdftotext agentic-coding-seminar-fhi-handout.pdf - | grep -i -c -E 'mograder|every commit'` = 0.
- [ ] **Step 4: Timing estimate.** Write the inventory with `TRIM?` flags and a rough minute estimate per slide (~1.2 min per logical slide, 0.5 for section slides) into the hand-off message, not into the repo.
- [ ] **Step 5:** Commit the shared file and the handout PDF: "fhi: anti-pattern examples, close, handout".
