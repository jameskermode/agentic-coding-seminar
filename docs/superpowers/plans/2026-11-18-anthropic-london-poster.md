# Anthropic in London Poster Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A one-page A0 portrait PDF poster, `agentic-science-poster.pdf`, ready for James to email to the print agency by Friday 27 November 2026, with a reviewable draft by Monday 23 November.

**Architecture:** One standalone Typst file with its own small panel helpers and the deck's palette; it does not go through `deck()` and does not touch `agentic-coding-seminar-shared.typ`. Figures are existing files in `figures/`, plus one redrawn Pareto figure from a new dated data file, a loop diagram drawn in Typst, and logos and QR codes added to `figures/`. A shell check script is the test suite.

**Tech Stack:** Typst 0.14.2, Arial; Python via `uv run --with matplotlib`; poppler tools (`pdfinfo`, `pdffonts`, `pdfimages`, `pdftoppm`); the `qr` CLI from the `qrcode` library.

**Spec:** `docs/superpowers/specs/2026-11-18-anthropic-london-poster-design.md`. Read it first: the panel content, numbers and their sources are there and are not repeated here.

**Out of scope:** the laptop demo (`poster-demo/`). It gets its own plan after the artwork is sent.

## Global Constraints

- Page is exactly 841 × 1189 mm, portrait, one page, fonts embedded.
- Font Arial. Headline about 100 pt; body copy no smaller than 28 pt; captions and credits no smaller than 20 pt. If copy does not fit, cut copy.
- Palette: `accent #005BA1`, `accent2 #003870`, `light #EEF4FB`, `warn #FFF3E0`, `green #E8F5E9`, `red-bg #FDECEA`. Warwick marks keep the university's own colours.
- Raster images at 150 dpi or better at placed size; plots vector.
- Bold only for headings and lead-in labels, never mid-sentence.
- Training box is 210 × 297 mm, in the bottom row.
- No Anthropic or Claude logo. Acknowledgements say "ace-jax contributors"; no individual contributor is named. No email address or photo.
- Do not modify `agentic-coding-seminar-shared.typ`, any shim, any existing file in `figures/`, or anything under `~/gits/ace-jax` (read it with `git -C ~/gits/ace-jax show origin/main:<path>` only; no pull, no checkout).
- Every number on the poster is re-read from its source at build time and logged in the numbers table (Task 7).
- Work on a branch, `poster-anthropic-london`. Commits carry the `Co-Authored-By: Claude` trailer. Nothing is emailed by the builder; James sends the reply to Bailey and the artwork.

## Review Focus

1. **Overflow that compiles cleanly.** A panel whose copy is too long pushes content past its box or onto a second page. Expected: one page, every panel's text inside its box. Pinned by the page-count check (Task 3) and the rendered-image inspection in every content task.
2. **Fonts inside vector figures.** matplotlib PDF/SVG text can be dropped or substituted when Typst embeds it. Expected: figure labels render in the final PDF exactly as in the standalone figure. Pinned in Task 2, step 6.
3. **Transparent PNGs on tinted panels.** The deck's figures are transparent and were designed for a white slide. Expected: every figure sits on white (a white backing block inside tinted panels). Pinned in Task 5, step 5.
4. **QR codes that do not scan in print.** Too small, too low contrast, or placed on a tint. Expected: each code is at least 60 mm wide, black on white, and decodes from the rendered image to the intended URL. Pinned in Task 6, step 5.
5. **Stale or mismatched numbers.** The abstract, the FHI deck and ace-jax `origin/main` disagree on counts (2,000 vs 2,598 commits; 150 vs 160+ commits; new foundation-model rows). Expected: one current value per number, each with a source line. Pinned in Task 7, step 2.

---

## File map

| File | Responsibility |
|---|---|
| `agentic-science-poster.typ` (create) | The poster: page set-up, helpers, all panels |
| `agentic-science-poster.pdf` (create, committed) | The artwork |
| `check_poster.sh` (create) | Compile and assert page count, size, fonts, image dpi, minimum type size |
| `plot_acejax_pareto.py` (modify) | New `--poster` mode only; existing modes unchanged |
| `figures/acejax-si-pareto-a100-2026-12.json` (create) | Pareto points including `mace_fm`, `grace_fm` |
| `figures/acejax-si-pareto-poster.pdf` (create) | Vector Pareto figure for the poster |
| `figures/warwick-wordmark.svg`, `figures/warwick-crest.svg` (create) | From the Warwick poster template |
| `figures/qr-acejax.png`, `figures/qr-arxiv.png`, `figures/qr-hetsys-policy.png` (create) | New QR codes; `figures/repo_qr.png` is reused |
| `.gitignore`, `CLAUDE.md`, `GEMINI.md`, `README.md` (modify) | Housekeeping and project facts |

---

### Task 1: Branch, housekeeping and static assets

**Files:**
- Modify: `.gitignore`
- Create: `figures/warwick-wordmark.svg`, `figures/warwick-crest.svg`, `figures/qr-acejax.png`, `figures/qr-arxiv.png`, `figures/qr-hetsys-policy.png`

**Interfaces:**
- Produces: the five asset paths above, used by Tasks 3 and 6.

- [ ] **Step 1:** `git switch -c poster-anthropic-london`. Add `.superpowers/` to `.gitignore`.
- [ ] **Step 2:** Unzip `~/Downloads/Academic Poster Templates/Academic Poster Template (Portrait)_6.pptx` into the scratchpad (not the repo). Render each `ppt/media/image*.svg` to PNG and look at them; `image2.svg` (viewBox 829.9 × 382.1) is a wordmark, `image3`–`image10` are about 63 kB each and need identifying. Copy the wordmark and the crest to the two `figures/warwick-*.svg` paths. If the template has no separate crest, keep the wordmark only and say so in the hand-over.
- [ ] **Step 3:** Confirm Typst renders both SVGs: a three-line scratch `.typ` that places each at 200 mm wide, compiled and viewed.
- [ ] **Step 4:** Make the QR codes with `qr`, error correction high, black on white:
  - `qr-acejax.png` → `https://github.com/ACEsuit/ace-jax`
  - `qr-arxiv.png` → `https://arxiv.org/abs/2611.08678`
  - `qr-hetsys-policy.png` → `https://warwick.ac.uk/fac/sci/hetsys/studentinformationhub/aipolicy/`
- [ ] **Step 5:** Decode each new PNG and `figures/repo_qr.png` (`uv run --with opencv-python-headless python -c …` using `cv2.QRCodeDetector`) and confirm the URL. Expected: four URLs, the three above plus the repo's.
- [ ] **Step 6:** Commit: `poster: Warwick marks, QR codes, ignore .superpowers`.

### Task 2: Pareto figure with foundation models

**Files:**
- Create: `figures/acejax-si-pareto-a100-2026-12.json`, `figures/acejax-si-pareto-poster.pdf`
- Modify: `plot_acejax_pareto.py`

**Interfaces:**
- Produces: `uv run --with matplotlib plot_acejax_pareto.py --poster --data figures/acejax-si-pareto-a100-2026-12.json` writes `figures/acejax-si-pareto-poster.pdf`. Task 5 places that file.

- [ ] **Step 1: Read how the November file was made.** Its `source` and `source_cpu` fields describe the extraction from ace-jax's `docs/user/assets/benchmarks/si_accuracy_cost.json`. Read the new upstream file with `git -C ~/gits/ace-jax show origin/main:docs/user/assets/benchmarks/si_accuracy_cost.json`, and the section "Foundation models: zero-shot and fine-tuned" of `origin/main:docs/dev/accuracy-cost-results.md` for the caveats and seed handling. Record the `origin/main` hash used.
- [ ] **Step 2: Write the failing check.** A scratch assertion script (kept in the scratchpad) that loads the new JSON and asserts: the keys of the November file are all present; `series` has `mace_fm` and `grace_fm`; each of those has, per model, a zero-shot and a fine-tuned point with `cost_us` and `qoi`, and the fine-tuned point carries the seed min and max; fine-tuned MACE-MH-1 has `qoi` within 0.27–0.32 and `cost_us` within 5.9–6.2; fine-tuned GRACE-2L-OMAT-large has `qoi` within 0.21–0.25. Run it: FAIL, file missing.
- [ ] **Step 3: Write the data file.** Same schema as the November file, re-extracted in full from `origin/main` (not the November file with rows appended), plus the two families. The `source` field states the ace-jax hash, the PR (165), and the two caveats: 6 Å cutoff, timings on shared nodes. Leave the `polymlp` family out. Run the check: PASS.
- [ ] **Step 4: Add `--poster` to `plot_acejax_pareto.py`.** QoI error against cost on the A100, calibrated-UQ models in colour, other bespoke families grey, both fronts and the QoI target line as in `--uq-front`. Foundation models as markers with an arrow from zero-shot down to fine-tuned and a min–max bar on the fine-tuned point, direct-labelled ("MACE-MH-1", "GRACE-2L-OMAT", "GRACE-1L-OMAT", "fine-tuned"). Whether to add the CPU panel is the builder's call by legibility. Type sized so that at the placed width (about 380 mm) the smallest label is at least 20 pt. `pdf.fonttype = 42`, white background, output PDF. No existing mode's code path changes.
- [ ] **Step 5: Run it and look.** View the PDF. Expected reading in five seconds: fine-tuning moves the foundation models down to the bespoke models' accuracy, and they sit to the right (slower). If the arrows or labels collide, fix the figure, not the caption.
- [ ] **Step 6: Font check through Typst.** Scratch `.typ` placing the PDF at 380 mm wide; compile, render at 100 dpi, compare with the standalone figure. If any text is missing or substituted, switch the output to SVG with `svg.fonttype = "path"` (file name `acejax-si-pareto-poster.svg`) and update the Interfaces line above.
- [ ] **Step 7: Nothing else moved.** `git status --short figures/` shows only the two new files. Re-run `uv run --with matplotlib plot_acejax_pareto.py --uq-front --data figures/acejax-si-pareto-a100-2026-11.json` and confirm `git status` still shows the FHI PNG unmodified; if the PNG bytes change from matplotlib metadata alone, `git checkout` it and note it.
- [ ] **Step 8:** Commit: `poster: Pareto figure with fine-tuned foundation models (ace-jax PR 165)`.

### Task 3: Poster skeleton and the check script

**Files:**
- Create: `agentic-science-poster.typ`, `check_poster.sh`

**Interfaces:**
- Produces, in `agentic-science-poster.typ`:
  - size constants `title-size`, `headline-size`, `heading-size`, `big-number-size`, `body-size` (28pt or more), `caption-size` (20pt or more). Every `text(size: …)` in the file uses one of these names; no numeric point sizes elsewhere.
  - `panel(title: none, fill: light, body)`: rounded box with an accent heading.
  - `evidence(number, label, title, body)`: a `panel` with a big-number badge ("8 weeks", "6 days", "≈1 hour, \$7–13") and a small "Evidence N" label.
  - `callout(kind, body)` with `kind` one of `"good"`, `"bad"`, `"warn"`, `"note"`, using the deck's block colours.
  - `fig(path, width: 100%, caption: none)`: image on a white backing block with a caption in `caption-size`.
  - `bullet(body)`: as in the deck.
- Produces: `./check_poster.sh` exits 0 only if all of its checks pass.

- [ ] **Step 1: Write `check_poster.sh` (the failing test).** It compiles the poster, then asserts:
  - `pdfinfo`: `Pages: 1` and page size 2383.9 × 3370.4 pt within ±1 pt;
  - `pdffonts`: every row has `emb` = yes;
  - `pdfimages -list`: every raster row has x-ppi and y-ppi of 150 or more (print the offenders);
  - `grep -nE 'size: *[0-9.]+pt' agentic-science-poster.typ` matches only the constant definitions, and each constant is at or above its floor (28 pt body, 20 pt caption);
  - `grep -n '\*' ` is not automated: bold use is checked by eye in Task 7.
  
  Then it writes `poster-preview.png` (`pdftoppm -r 40 -png`) into the scratchpad for inspection. Run: FAIL, no `.typ` yet.
- [ ] **Step 2: Write the skeleton.** `#set page(width: 841mm, height: 1189mm, margin: 20mm)`, Arial, the palette, the size constants and helpers, and the layout from the spec as a vertical stack of grids with placeholder panels carrying only their titles: title band (wordmark and crest right, EPSRC logo), headline band, loop + scale row, Evidence 1 + 2 row, Evidence 3 band, bottom row. The training cell is a `block(width: 210mm, height: 297mm)`. The bottom row is therefore 297 mm tall, about 25 % of the sheet, not the 18 % of the mock-up: take the difference from the Evidence 1 + 2 row and the loop row, keeping the loop row the visually largest single element above the fold.
- [ ] **Step 3:** Run `./check_poster.sh`: PASS. Open the preview; confirm the block order matches the spec's diagram and measure the training box in the PDF (`pdftoppm` at a known dpi, or a temporary 210 × 297 mm outline) to confirm its size.
- [ ] **Step 4:** Commit: `poster: A0 skeleton, helpers and check script`.

### Task 4: Title, headline, loop diagram and scale panel

**Files:**
- Modify: `agentic-science-poster.typ`

**Interfaces:**
- Consumes: helpers and constants from Task 3; `figures/warwick-*.svg`, `figures/ukri-epsrc-logo.png`, `figures/heatmap-aligned-2026-11.png`.
- Produces: `loop-diagram()`, a Typst function returning the diagram content, defined in the same file.

- [ ] **Step 1: Title band.** Registered title verbatim; "James Kermode · Warwick Centre for Predictive Modelling, School of Engineering, University of Warwick"; "Anthropic in London: AI and Science · 8 December 2026"; marks at right.
- [ ] **Step 2: Headline.** The spec's proposed sentence, in `headline-size`, on `accent2`. Keep it to three lines at most; if it runs to four, shorten the sentence, not the type.
- [ ] **Step 3: `loop-diagram()`.** Native Typst (`box`, `rect`, `line`/`curve`, `place`), no packages. Left: the scientist, with two labelled arrows into the loop ("asks the question", "chooses which checks define 'correct'"). Centre: "agent writes and runs code". Right: three gate boxes with the spec's wording for physical tests, reference implementations and calibrated uncertainties. A pass arrow out to "result", and one return arrow from the gates to the agent labelled "seconds to minutes". Under it, in `caption-size`, the caveat line from the spec (reference is DFT and physical law; experiment is a separate, slower loop). Gate labels in `heading-size` so the three gates read from 3 m.
- [ ] **Step 4: Scale panel.** The heatmap through `fig`, the commit line from the spec, and the two-row qualitative contrast (self-driving lab loop; this loop). No numbers in the contrast other than "seconds to minutes".
- [ ] **Step 5:** `./check_poster.sh`: PASS. View the preview at full sheet and a 100 dpi crop of the loop row. Check: the loop is the largest element in the top half; arrows meet their boxes; nothing overflows its panel.
- [ ] **Step 6:** Commit: `poster: title, headline, closed-loop diagram, scale panel`.

### Task 5: Evidence panels 1 and 2

**Files:**
- Modify: `agentic-science-poster.typ`

**Interfaces:**
- Consumes: `evidence`, `callout`, `fig`, `bullet`; `figures/acejax-si-pareto-poster.pdf` (or `.svg`, per Task 2 step 6); `figures/uq-model-compare-disc.png`.

- [ ] **Step 1: Re-read the numbers.** ace-jax on `origin/main`: total commits, commits with a Claude trailer, first commit date, source and test line counts (same method as the deck comment at the ace-jax slide in the shared file; if the method is not recorded there, count `src/` and `tests/` `.py` lines and say so). Foundation-model figures from Task 2's data file. Paper numbers stay as in the spec (the paper is fixed).
- [ ] **Step 2: Evidence 1 · ace-jax**, per the spec: the one-sentence description, the co-authorship and test-volume line, the Pareto figure with its plain caption and the foundation-model sentence (fine-tuned foundation models reach comparable accuracy and remain several times slower than bespoke models; state the ratio from the data, for example fine-tuned MACE-MH-1 against linear ACE o4d20 on the A100), the three-row validation ladder keyed to the three gates (reuse the gate colours or icons from `loop-diagram()` so the eye links them), and the bug #57 `callout("bad", …)` with its closing line. Figure footnote in `caption-size` with the two caveats (6 Å cutoff, shared-node timings) and the references the deck slide carries.
- [ ] **Step 3: Evidence 2 · question to preprint**, per the spec: the six-stage timeline as a row of six small blocks (dates and labels from the deck's "Six days from spec to preprint" slide; body text of each stage cut to a few words), the coverage figure with its plain caption, "What the checks caught" as four short `callout("bad", …)` lines, the `callout("good", …)` line, the citation.
- [ ] **Step 4:** If `uq-model-compare-disc.png` fails the 150 dpi check at the width it needs, look for the source in `~/gits/si-qoi-uq-paper` (`bench/si_qoi_uq/figures/`) and re-export it as vector or at higher dpi into `figures/uq-model-compare-disc-poster.<ext>`; if the repo or script is not on this machine, place the PNG at the largest width that passes and report it.
- [ ] **Step 5:** `./check_poster.sh`: PASS. View 100 dpi crops of both panels: every figure on white, no transparent figure showing a tint through it, no text below `caption-size`, no overflow.
- [ ] **Step 6:** Commit: `poster: evidence panels for ace-jax and the six-day UQ paper`.

### Task 6: Evidence 3, training box, demo pointer and footer

**Files:**
- Modify: `agentic-science-poster.typ`

**Interfaces:**
- Consumes: helpers; `figures/si-crack-sw-upper-fold.png`; the four QR PNGs; optionally a crop from the Jeju PDF.

- [ ] **Step 1: Evidence 3 · Terminal-Bench-Science**, per the spec: the plain one-sentence task description, the five-row table from the deck slide (all rows, including the other labs' models), the crack-tip image with a one-line caption, the TBS headline scores line, the `callout("warn", …)` text verbatim from the slide, and the linking line to the loop. Table text at `body-size`; shorten cell wording before shrinking type.
- [ ] **Step 2:** The crack-tip PNG is 1080 px wide, so it passes 150 dpi only up to 183 mm. Place it at or under that. If the panel wants a larger materials picture for non-specialists, crop one from the Jeju PDF (`pdftoppm -r 300 -f N -l N` on the slide, then crop; the fracture and multiscale slides are the candidates) into `figures/poster-<name>.png` and credit it in the caption.
- [ ] **Step 3: Training box** (210 × 297 mm, `warn` fill), per the spec's four points, heading "Training the next generation", with `qr-hetsys-policy.png` and its label. This box has the least room: write it last-pass tight, four short paragraphs at most.
- [ ] **Step 4: Demo pointer.** "Break the physics" as the heading; three numbered steps in `heading-size`; the three definite bugs in general terms (a scrambled symmetry coupling, a flipped stress sign, a wrong force); a cue that it is on the laptop beside the poster.
- [ ] **Step 5: Footer column.** Three QR codes (`qr-acejax`, `qr-arxiv`, `repo_qr`), each at least 60 mm wide on white with a short label; the shortened provenance sentence and the "this poster was built with Claude Code from this repository" line; acknowledgements ("ace-jax contributors", the group, UQ review co-authors if their figure is used); funding and Sulis line (EPSRC EP/T022108/1); references in `caption-size`. Then crop each QR code out of a 150 dpi render of the PDF and decode it as in Task 1 step 5: four correct URLs.
- [ ] **Step 6:** `./check_poster.sh`: PASS. View the full preview and 100 dpi crops of the bottom third.
- [ ] **Step 7:** Commit: `poster: TBS evidence, training box, demo pointer, footer`.

### Task 7: Whole-sheet pass, project docs and hand-over

**Files:**
- Modify: `agentic-science-poster.typ`, `CLAUDE.md`, `GEMINI.md`, `README.md`
- Create: `agentic-science-poster.pdf` (committed)

- [ ] **Step 1: Read the whole sheet as a visitor.** Render at 60 dpi and view it whole (the three-metre view): can the headline and the three gate labels be read, and does the eye go claim → loop → evidence? Then read every word at 150 dpi crops: spelling (British), bold only on headings and lead-in labels, no jargon left unexplained in the headline, loop and big-number lines (ACE, DFT, QoI, MLIP each either avoided or glossed once), consistent units.
- [ ] **Step 2: Numbers table.** For every number on the poster, a row: value, where it appears, source (file and line, repo and command, or paper), date read. Put it in the hand-over message, not in the repo. Any number that could not be re-read is marked as carried over from the deck.
- [ ] **Step 3: Regression.** `typst compile agentic-coding-seminar-fhi-handout.typ` and `…-cecam-handout.typ` still compile; `git status --short` shows no modified pre-existing figure and no modified handout PDF (if a handout PDF's bytes changed from recompiling alone, restore it).
- [ ] **Step 4: Project docs.** `CLAUDE.md` and `GEMINI.md`: add the poster's build line, one paragraph under Architecture (standalone file, not a `deck()` version; `check_poster.sh`; the committed PDF), and under Figures the `--poster` mode with its data file and the provenance of the Warwick marks and QR codes. `README.md`: one line listing the poster.
- [ ] **Step 5:** `./check_poster.sh`: PASS. Commit the PDF and docs: `poster: Anthropic in London A0 poster`.
- [ ] **Step 6: Hand over to James** with: the PDF path; the full-sheet preview; the numbers table; the list of calls from the spec's last section with what was done about each; anything that fell short (an image under 150 dpi, a missing crest, copy that was cut); and three reminders: proof it on A3 or A4 paper, the reply-all to Bailey was due 19 November, and the artwork goes to the two Amplify addresses by 27 November. Also ask whether the agency wants bleed or CMYK, since the brief says only "high-res PDF"; the file is RGB with no bleed.
- [ ] **Step 7: Revisions.** Apply James's edits, re-run `./check_poster.sh` after each round, recommit the PDF.

---

## Amendments (18 Nov, from James at approval)

These override the tasks above where they conflict.

**A. Framing strip for a broad audience (new, built in Task 4).** Between the headline and the loop row, a strip that says what multiscale materials modelling is for: discovering or designing materials in silico, or (James's focus) understanding and mitigating failure processes: fracture, friction, plasticity, hydrogen embrittlement. Images come from the hidden slide "Target Applications: Chemomechanical Processes" in `MMM Jeju Nov 2026.key` (its media are `Data/*-91xx.*` in the Keynote zip), copied to `figures/poster-app-*.{jpg,png}`, with the slide's credit line: "Image credits: R. Carpick, L. Pastewka, C. Marlière, A. Weck, B. Lawn, A. Piglione". Most are small (240–640 px), so the strip uses thumbnails and the 150 dpi floor is relaxed to 100 dpi for these photographs only; the shortfall is reported at hand-over.

**B. Training box is A4 landscape (297 × 210 mm).** With the framing strip added, a portrait A4 box makes the bottom row a quarter of the sheet and the evidence panels no longer fit at 28 pt. James asked for "A4-sized"; landscape keeps the size.

**C. Foundation-model figure in the FHI deck (new Task 2b).** `plot_acejax_pareto.py --fm --data figures/acejax-si-pareto-a100-2026-12.json` writes `figures/acejax-si-pareto-a100-2026-12-fm.png` on the stacked canvas (CPU panel over A100). A new fhi-only slide after "Pareto-optimal among MLIPs with calibrated UQ" in `agentic-coding-seminar-shared.typ` shows it. This lifts the "do not modify the shared file" constraint for that one `#if version == "fhi"` insertion. Recompile the FHI live deck and handout, check the new slide for overflow, commit the handout PDF; the other four decks must be unaffected. Update the FHI line in `CLAUDE.md`/`GEMINI.md`.

**D. Data file.** The bespoke-model series on ace-jax `origin/main` 00cb411 are identical to the November file's, so the December file is the November file plus the foundation-model families, with a check that every carried-over point still equals upstream.
