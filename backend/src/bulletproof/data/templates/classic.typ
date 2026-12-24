// title: Classic
// source: https://github.com/Albi1999/bulletproof-cv
// license: MIT
#import "@local/bulletproof:1.0.0": *

#show: marked
#set page(paper: cv.paper, margin: (x: 1.5cm, y: 1.3cm))
#set text(font: "New Computer Modern", size: 10pt, lang: cv.language)
#set par(leading: 0.52em, spacing: 0.6em)
#set list(indent: 0.6em, body-indent: 0.5em, spacing: 0.55em)
#show heading: it => block(above: 0.95em, below: 0.6em, width: 100%)[
  #text(11.5pt, weight: "bold", it.body)
  #v(-0.75em)
  #line(length: 100%, stroke: 0.5pt)
]

#let header = align(center)[
  #text(20pt, weight: "bold", cv.name)
  #v(-0.4em)
  #contacts.join("  |  ")
]
#if cv.photo == none { header } else {
  // The empty first column keeps the name in the middle of the page.
  grid(columns: (2.3cm, 1fr, 2.3cm), align: horizon, [], header, photo())
}

#let entry(e) = block(above: 0.8em, below: 0.6em, breakable: false)[
  #grid(
    columns: (1fr, auto),
    align: (left, right),
    row-gutter: 0.45em,
    strong(e.title), period(e),
    emph(e.organization), emph(e.location),
  )
  #if e.bullets.len() > 0 { v(0.1em); list(..e.bullets) }
]

#for name in cv.sections [
  = #labels.at(name)
  #if name == "summary" [#cv.summary]
  #if name in ("experience", "education") { for e in cv.at(name) { entry(e) } }
  #if name == "skills" [#skill-lines]
  #if name == "certifications" {
    for c in cv.certifications { grid(columns: (1fr, auto), align: horizon, badge(c) + issued(c), c.date) }
  }
  #if name == "languages" [#language-line]
]
