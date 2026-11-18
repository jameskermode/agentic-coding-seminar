// The poster's closed-loop diagram on its own, as a vector figure for the decks:
//   typst compile poster-loop-figure.typ figures/closed-loop.pdf
// Edit the diagram in agentic-science-poster.typ (loop-diagram), then recompile this.
#import "agentic-science-poster.typ": loop-diagram, body-size, ink
#set page(width: auto, height: auto, margin: 4mm, fill: white)
#set text(font: "Arial", size: body-size, fill: ink)
#set par(leading: 0.5em, spacing: 0.75em)
#set block(spacing: 0pt)
#loop-diagram()
