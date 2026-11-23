// ============================================================
// Agentic Science with Claude Code: From Software to Paper in Materials Modelling
// A0 portrait poster · Anthropic in London: AI and Science · 8 December 2026
// James Kermode · University of Warwick
//
// Standalone: does not use deck() from agentic-coding-seminar-shared.typ, but
// keeps its palette. Build and check with ./check_poster.sh (one page, exact A0,
// fonts embedded, image resolution, minimum type sizes).
// Design: docs/superpowers/specs/2026-11-18-anthropic-london-poster-design.md
//
// Numbers, read 2026-11-18:
//   commits: github_claude_stats.py run of 2026-11-10 (2,598 in 12 months, 28 repos with >= 10)
//   ace-jax origin/main 00cb411: 169 commits, 164 with a Claude trailer, first commit 2026-09-19;
//     src/ 24.7k and tests/ 30.8k lines of Python; foundation models from PR 165
//     (figures/acejax-si-pareto-a100-2026-12.json)
//   validation ladder, bug #57, UQ paper, TBS table: as on the FHI slides in the shared deck
// ============================================================

// Every type size on the sheet is one of these. Floors (check_poster.sh): body 28 pt, anything 20 pt.
#let title-size = 50pt
#let headline-size = 78pt
#let sub-size = 37pt
#let heading-size = 36pt
#let number-size = 54pt
#let large-size = 32pt
#let body-size = 28pt
#let label-size = 24pt
#let caption-size = 20pt

#let accent  = rgb("#005BA1")
#let accent2 = rgb("#003870")
#let light   = rgb("#EEF4FB")
#let warn    = rgb("#FFF3E0")
#let green   = rgb("#E8F5E9")
#let red-bg  = rgb("#FDECEA")
#let ink     = rgb("#1f2328")
#let muted   = rgb("#57606a")
// the three checks, the same colour wherever they appear
#let c-phys = rgb("#005BA1")
#let c-ref  = rgb("#12806A")
#let c-uq   = rgb("#A85F00")

// The printer wants a 40 mm margin on all sides. The sheet below is laid out on its original
// 805 mm wide canvas (rows sum to 1172 mm) and scaled as a whole to the 761 mm printable width,
// so every length and type size on it prints at print-scale (0.945) of its nominal value.
#let margin = 40mm
#let canvas-w = 805mm
#let print-scale = (841mm - 2 * margin) / canvas-w
#set page(width: 841mm, height: 1189mm, margin: margin)
#set text(font: "Arial", size: body-size, fill: ink)
#set par(leading: 0.5em, spacing: 0.75em)
#set block(spacing: 0pt)

#let gap = 6mm

// ── helpers ──────────────────────────────────────────────────
#let heading(body, fill: accent) = text(size: heading-size, weight: "bold", fill: fill, body)
#let cap(body) = text(size: caption-size, fill: muted, body)

#let panel(height: auto, fill: light, body) = block(
  width: 100%, height: height, fill: fill, radius: 5mm, inset: 8mm, body,
)

#let evidence(n, number, title, height: auto, body) = panel(height: height)[
  #grid(
    columns: (1fr, auto), align: (left + horizon, right + horizon),
    [#text(size: label-size, weight: "bold", fill: muted)[EVIDENCE #n] \ #heading(title)],
    box(fill: accent, radius: 4mm, inset: (x: 7mm, y: 4mm), text(size: number-size, weight: "bold", fill: white, number)),
  )
  #v(4mm)
  #body
]

#let callout(kind, body) = block(
  width: 100%, radius: 3mm, inset: (x: 6mm, y: 4.5mm),
  fill: (good: green, bad: red-bg, warn: warn, note: white).at(kind), body,
)

// figures sit on white: several of the deck's PNGs are transparent
#let fig(path, width: 100%, height: auto) = block(
  fill: white, radius: 3mm, inset: 3mm, width: width,
  image(path, width: 100%, height: height),
)

#let bullet(body, col: accent) = grid(
  columns: (1.1em, 1fr), text(fill: col, weight: "bold", "▸"), body,
)

#let chip(col, body) = box(fill: col, radius: 2mm, inset: (x: 3.5mm, y: 2mm), text(size: label-size, weight: "bold", fill: white, body))

// ── the closed-loop diagram (coordinates in mm on a 484 x 182 canvas) ──
#let loop-diagram() = {
  let lw = 1.8mm
  let col = accent2
  let node(x, y, w, h, fill, stroke, body) = place(dx: x * 1mm, dy: y * 1mm, block(
    width: w * 1mm, height: h * 1mm, fill: fill, radius: 4mm, inset: 4mm,
    stroke: if stroke == none { none } else { 1.2mm + stroke }, align(center + horizon, body),
  ))
  let seg(x1, y1, x2, y2, c: col) = place(dx: x1 * 1mm, dy: y1 * 1mm, line(
    start: (0mm, 0mm), end: ((x2 - x1) * 1mm, (y2 - y1) * 1mm), stroke: (paint: c, thickness: lw, cap: "round"),
  ))
  let head-r(x, y, c: col) = place(dx: (x - 7) * 1mm, dy: (y - 4.5) * 1mm, polygon(fill: c, (0mm, 0mm), (7mm, 4.5mm), (0mm, 9mm)))
  let head-d(x, y, c: col) = place(dx: (x - 4.5) * 1mm, dy: (y - 7) * 1mm, polygon(fill: c, (0mm, 0mm), (9mm, 0mm), (4.5mm, 7mm)))
  let head-u(x, y, c: col) = place(dx: (x - 4.5) * 1mm, dy: y * 1mm, polygon(fill: c, (0mm, 7mm), (9mm, 7mm), (4.5mm, 0mm)))
  let lab(x, y, w, body, a: center) = place(dx: x * 1mm, dy: y * 1mm, box(width: w * 1mm, align(a, text(size: label-size, fill: col, weight: "bold", body))))
  let gate(y, c, title, desc) = place(dx: 266mm, dy: y * 1mm, block(
    width: 156mm, height: 40mm, fill: white, radius: 4mm, stroke: (left: 5mm + c, rest: 0.6mm + c), inset: (left: 9mm, rest: 4mm),
    align(horizon)[#text(size: heading-size, weight: "bold", fill: c, title) \ #text(size: caption-size, desc)],
  ))
  let amber = rgb("#B23B00")

  box(width: 484mm, height: 187mm, {
    // scientist chooses the checks: over the top, into the gates
    seg(46, 59, 46, 13); seg(46, 13, 344, 13); seg(344, 13, 344, 20); head-d(344, 26)
    lab(60, 0, 280)[chooses which checks define “correct”]
    node(0, 59, 96, 66, white, accent2)[#heading(fill: accent2)[Scientist] \ #text(size: label-size)[asks the question]]
    seg(96, 92, 122, 92); head-r(130, 92)
    lab(92, 77, 40)[spec]
    node(130, 59, 104, 66, accent2, none)[#heading(fill: white)[AI agent] \ #text(size: label-size, fill: white)[writes and runs the code]]
    seg(234, 92, 258, 92); head-r(266, 92)
    gate(26, c-phys, [Physical tests], [Symmetries, conservation laws, finite differences])
    gate(72, c-ref, [Reference codes], [Independent implementations, at tolerances a human chose])
    gate(118, c-uq, [Calibrated error bars], [Cover the truth at the stated rate, also far from the training data])
    seg(422, 92, 432, 92); head-r(440, 92)
    node(440, 59, 44, 66, green, rgb("#2E7D32"))[#text(size: label-size, weight: "bold", fill: rgb("#1B5E20"))[Result, with evidence to review]]
    // a failed check goes back to the agent
    seg(344, 158, 344, 170, c: amber); seg(344, 170, 182, 170, c: amber); seg(182, 170, 182, 133, c: amber); head-u(182, 125, c: amber)
    place(dx: 190mm, dy: 173mm, box[
      #text(size: label-size, weight: "bold", fill: amber)[a check fails: fix and retry in]
      #h(2mm)
      #box(fill: amber, radius: 3mm, inset: (x: 4mm, y: 2.5mm), baseline: 2.5mm, text(size: body-size, weight: "bold", fill: white)[seconds to minutes])
    ])
    place(dx: 0mm, dy: 136mm, box(width: 168mm, cap[The reference here is quantum mechanics (DFT) and physical law. Agreement with experiment is a separate, slower loop.]))
  })
}

// ═════════════════════════ the sheet ═════════════════════════
#let sheet = [

// ── title band ───────────────────────────────────────────────
#block(height: 62mm, width: 100%, grid(
  columns: (1fr, auto, auto), column-gutter: 10mm, align: horizon,
  [
    #text(size: title-size, weight: "bold", fill: accent2)[Agentic Science with Claude Code: \ From Software to Paper in Materials Modelling]
    #v(5mm)
    #text(size: body-size)[*James Kermode* · Warwick Centre for Predictive Modelling, School of Engineering, University of Warwick]
    #h(1fr)
    #text(size: label-size, fill: muted)[Anthropic in London: AI and Science · 8 December 2026]
  ],
  image("figures/warwick-wordmark.svg", height: 30mm),
  image("figures/warwick-crest.svg", height: 46mm),
))
#v(gap)

// ── headline ─────────────────────────────────────────────────
#block(height: 114mm, width: 100%, fill: accent2, radius: 5mm, inset: (x: 12mm, y: 8mm), align(horizon)[
  #set par(leading: 0.32em)
  #text(size: headline-size, weight: "bold", fill: white)[In atomistic materials modelling, an AI agent can close \ the loop on its science in software.]
  #v(4mm)
  #text(size: sub-size, fill: rgb("#CFE3F5"))[AI advanced fastest in mathematics, where a machine can check every proof. Our models are fast surrogates for quantum mechanics, so here too every result can be checked by machine, in minutes: by physical laws, reference codes and calibrated error bars.]
])
#v(gap)

// ── why model materials ──────────────────────────────────────
#let app(path, label) = stack(spacing: 2.5mm,
  block(width: 60mm, height: 43mm, radius: 3mm, clip: true, image(path, width: 100%, height: 100%, fit: "cover")),
  box(width: 60mm, height: 15mm, align(center, text(size: caption-size, weight: "bold", label))),
)
#panel(height: 90mm)[
  #grid(
    columns: (1fr, auto), column-gutter: 10mm,
    [
      #heading[Why model materials?]
      #v(5mm)
      Atomistic simulation lets us discover and design materials in silico and, my focus, understand and prevent how they fail: fracture, friction, plasticity, hydrogen embrittlement. Machine-learned force fields, trained on quantum-mechanical (DFT) reference data, now make million-atom simulations of these processes accurate and affordable.
    ],
    [
      #grid(columns: 6, column-gutter: 5mm,
        app("figures/poster-app-fracture.pdf", [Fracture]),
        app("figures/poster-app-friction.jpg", [Friction and wear]),
        app("figures/poster-app-turbine.jpg", [Plasticity in turbine blades]),
        app("figures/poster-app-hydrogen.png", [Hydrogen embrittlement]),
        app("figures/poster-app-fusion.jpeg", [Fusion reactor walls]),
        app("figures/poster-app-rocks.jpg", [Rock fragmentation]),
      )
      #v(1mm)
      #align(right, cap[Images: R. Carpick, L. Pastewka, C. Marlière, A. Weck, B. Lawn, A. Piglione])
    ],
  )
]
#v(gap)

// ── the loop + scale ─────────────────────────────────────────
#grid(
  columns: (500mm, 1fr), column-gutter: gap,
  panel(height: 224mm)[
    #heading[The closed loop: every check runs on a computer]
    #v(5mm)
    #loop-diagram()
  ],
  panel(height: 224mm)[
    #heading[A year of daily use]
    #v(4mm)
    #fig("figures/heatmap-aligned-2026-11.png")
    #v(2mm)
    #cap[My GitHub contributions, Nov 2024 – Nov 2026. Claude Code from Oct 2025.]
    #v(5mm)
    #text(size: number-size, weight: "bold", fill: accent)[2,598] #h(2mm) Claude co-authored commits in 12 months\; 28 repositories with ten or more each
    #v(3mm)
    #callout("note")[
      #text(weight: "bold", fill: muted)[Mathematics] \
      A proof checker closes the loop, with no experiment needed.
    ]
    #v(4mm)
    #callout("good")[
      #text(weight: "bold", fill: rgb("#1B5E20"))[This loop] \
      Closed the same way, by physical law and a quantum-mechanical reference, and one step from engineering use.
    ]
    #v(4mm)
    #callout("note")[
      #text(weight: "bold", fill: muted)[Self-driving labs] \
      Harder: only experiment can confirm a new material.
    ]
  ],
)
#v(gap)

// ── evidence 1 and 2 ─────────────────────────────────────────
#grid(
  columns: (1fr, 1fr), column-gutter: gap,
  evidence(1, [8 weeks], [ace-jax: ACE potentials ported to JAX], height: 310mm)[
    *MLIPs* (machine-learned interatomic potentials) predict forces on atoms: *bespoke* ones are fitted from scratch for one material, *foundation* models pre-trained broadly, then fine-tuned. *ace-jax* ports a bespoke MLIP to JAX and adds calibrated error bars\; 164 of 169 commits are co-authored with Claude.
    #v(4mm)
    #grid(
      columns: (1fr, 1fr), column-gutter: 6mm,
      [
        #fig("figures/acejax-si-pareto-poster.pdf")
        #v(1.5mm)
        #cap[Grey: other bespoke models. Arrows: fine-tuned foundation models reach or beat ace-jax, at 7–25× the cost.]
      ],
      [
        #fig("figures/acejax-speed-history-poster.pdf")
        #v(1.5mm)
        #cap[Up is faster: 23× in under six weeks. Faint: other codes, retimed on 10 Nov with their newer runtimes.]
      ],
    )
    #v(4mm)
    #grid(
      columns: (auto, 1fr), column-gutter: 5mm, row-gutter: 3mm, align: horizon,
      chip(c-phys)[Physics], [Forces match finite differences\; energy invariant to rotation],
      chip(c-ref)[Reference], [Matches ACEpotentials.jl#super[1] and ML-PACE#super[2] to 5×10#super[−14] eV/atom],
      chip(c-uq)[Error bars], [90% intervals cover 88–94% of forces, even on unseen defects],
    )
    #v(4mm)
    #callout("bad")[
      *Every test green, wrong physics.* A bug broke rotational symmetry yet passed five layers of tests\; a poor fit exposed it. Choosing which questions the tests ask is the human's job.
    ]
  ],
  evidence(2, [6 days], [Research question to preprint], height: 310mm)[
    How well can we trust a force field's error bars? From written spec, through code, experiments and analysis, to a preprint with released code and data.
    #v(3mm)
    #let stage(date, label, fill: white) = block(fill: fill, radius: 3mm, inset: (x: 2mm, y: 3mm), width: 100%, height: 23mm, align(center + horizon)[
      #text(size: caption-size, fill: accent, weight: "bold", date) \ #text(size: caption-size, weight: "bold", label)
    ])
    #grid(columns: (1fr,) * 6, column-gutter: 2mm,
      stage([31 Oct], [Spec]), stage([31 Oct], [Software]), stage([→ 2 Nov], [Experiments]),
      stage([→ 3 Nov], [Analysis]), stage([→ 5 Nov], [Manuscript]), stage([5 Nov], [Release], fill: green),
    )
    #v(3mm)
    #align(center, fig("figures/uq-model-compare-disc-poster.pdf", width: 375mm))
    #v(1.5mm)
    #cap[Predicted 95% intervals against the DFT answer for 20 silicon properties. Covered: 17 and 15 of 20 for the two model sizes\; 20 and 18 with a defect correction measured from training data.]
    #v(3mm)
    #callout("bad")[
      *What the checks caught:* a data leak from the test set\; an unequal comparison (on one shared rule coverage fell from 0.95 to 0.79, and the paper says so)\; a stale figure\; one model's numbers printed for both. The agent makes such errors fast\; they were caught because the checks were designed in advance.
    ]
  ],
)
#v(gap)

// ── evidence 3: Terminal-Bench-Science ───────────────────────
#evidence(3, [≈1 hour, \$7–13], [Terminal-Bench-Science: once fully specified, difficulty collapses], height: 126mm)[
  #grid(
    columns: (1fr, 380mm, 96mm), column-gutter: 7mm,
    [
      My contributed task, `si-fracture-fbc`: find the load at which an atomic-scale crack in silicon advances, building the method from scratch. Expert estimate: 16–24 hours.
      #v(7mm)
      #callout("warn")[A benchmark task is this loop with the checks written down in advance. The human work is choosing the question and validating the result.]
    ],
    [
      #set text(size: label-size)
      #table(
        columns: (auto, 1fr, 1.25fr), stroke: 0.4mm + rgb("#9aa7b4"), inset: (x: 3mm, y: 2.6mm), fill: (_, y) => if y == 0 { rgb("#D6E6F5") } else { white },
        table.header([*Version*], [*Change*], [*Result*]),
        [v0.1 (Aug)], [original task], [previous model generation: no valid pass],
        [Repaired], [bug fixed in my reference], [GPT-6 Astra: pass, 21 min, \$6],
        [Hardened], [mixed-mode loading], [Astra: pass, 65 min],
        [Hardened again], [reconstructed crack branch], [Opus 5.5 and Astra: pass, ≈1 h, \$7–13],
        [3D follow-up], [crack-front kinks at 600 K (≈40 h expert task)], [Opus 5.5: pass, ≈1.5 h, key physics unprompted],
      )
      #v(2mm)
      #cap[Whole-benchmark scores: Opus 5 29% → Opus 5.5 59%\; GPT-5.6 Sol 22% → GPT-6 Astra 65%.]
    ],
    [
      #fig("figures/si-crack-sw-upper-fold.png")
      #v(1.5mm)
      #cap[The crack tip just before it advances.]
    ],
  )
]
#v(gap)

// ── training (A4 landscape), demo, footer ────────────────────
#let qr(path, label) = stack(spacing: 2mm,
  block(fill: white, inset: 1mm, image(path, width: 60mm)),
  box(width: 62mm, align(center, text(size: caption-size, weight: "bold", label))),
)
#grid(
  columns: (297mm, 1fr, 232mm), column-gutter: gap,
  // A4-sized: 297 x 210 mm
  panel(height: 210mm, fill: warn)[
    #heading(fill: rgb("#8A4B00"))[Training the next generation]
    #v(4mm)
    #set text(size: large-size)
    The loop still needs two things from a person: asking the right question, and deciding what counts as correct.
    #v(7mm)
    We learned both through struggle: years of debugging, deriving and being wrong. New researchers need that friction chosen deliberately.
    #v(9mm)
    #grid(
      columns: (1fr, auto), column-gutter: 6mm, align: horizon,
      [
        *HetSys doctoral centre AI policy:*
        #v(5mm)
        #bullet(col: rgb("#8A4B00"))[The author is responsible for all content]
        #v(4mm)
        #bullet(col: rgb("#8A4B00"))[AI is not an author]
        #v(4mm)
        #bullet(col: rgb("#8A4B00"))[Substantive use is declared]
        #v(6mm)
        #text(size: body-size)[Plus: foundations by hand in years 1–2, and mini-vivas on submitted code.]
      ],
      stack(spacing: 2mm,
        block(fill: white, inset: 1mm, image("figures/qr-hetsys-policy.png", width: 60mm)),
        text(size: caption-size, weight: "bold")[HetSys AI policy],
      ),
    )
  ],
  panel(height: 210mm, fill: accent2)[
    #set text(fill: white)
    #text(size: label-size, weight: "bold", fill: rgb("#CFE3F5"))[TRY IT ON THE LAPTOP] \
    #heading(fill: white)[Break the physics]
    #v(5mm)
    #set text(size: sub-size)
    #let step(n, body) = grid(columns: (15mm, 1fr), column-gutter: 4mm,
      box(width: 15mm, height: 15mm, fill: white, radius: 7.5mm, align(center + horizon, text(size: heading-size, weight: "bold", fill: accent2, n))),
      align(horizon, body),
    )
    #v(1fr)
    #step([1])[Pick a bug to plant in ace-jax: a scrambled symmetry coupling, a flipped stress sign or a wrong force.]
    #v(1fr)
    #step([2])[Watch the physics checks catch it in seconds.]
    #v(1fr)
    #step([3])[Watch Claude Code find the cause and fix it, without touching the tests.]
    #v(1.4fr)
    #text(size: body-size, fill: rgb("#CFE3F5"))[About 90 seconds. The loop from the top of this poster, live.]
  ],
  block(height: 210mm, width: 100%)[
    #grid(columns: 3, column-gutter: 1fr,
      qr("figures/qr-acejax.png", [ace-jax code]),
      qr("figures/qr-arxiv.png", [Calibrated UQ preprint]),
      qr("figures/qr-repo.png", [Slides and this poster]),
    )
    #v(4mm)
    #set par(leading: 0.42em)
    #cap[*Provenance.* The software for these studies was written and run with Claude Code. I specified the analyses, checked the code, results and text, and take responsibility for them. This poster was built the same way, from the repository above.]
    #v(3mm)
    #cap[*Thanks* to the ace-jax contributors and my group. HetSys is funded by EPSRC (EP/S022848/1, EP/Y035429/1). Computing: Sulis (EPSRC EP/T022108/1). Claude usage supported by an Anthropic AI for Science grant.]
    #v(3mm)
    #cap[#super[1]Witt et al., J. Chem. Phys. (2023). #super[2]Lysogorskiy et al., npj Comput. Mater. (2021). Preprint: J. R. Kermode, arXiv:2611.08678 (2026)\; Zenodo 10.5281/zenodo.23986930. Benchmark: terminal-bench-science.ai. Data: GAP-18, Bartók et al., Phys. Rev. X (2018).]
    #v(1fr)
    #image("figures/ukri-epsrc-logo.png", width: 80mm)
  ],
)
]

#v(0.5mm)   // glyph overshoot at the top of the title stays inside the margin
#scale(print-scale * 100%, reflow: true, block(width: canvas-w, sheet))
