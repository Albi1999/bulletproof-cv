#let cv = json(bytes(sys.inputs.cv))

#set document(title: cv.name + " - CV", author: cv.name)
#set page(
  paper: cv.paper,
  margin: (x: 1.5cm, y: 1.3cm),
  header: if cv.draft { align(right, text(8pt, fill: rgb("#b42318"))[DRAFT - not approved]) },
)
#set text(font: "New Computer Modern", size: 10pt, lang: "en", hyphenate: false, ligatures: false)
#set par(leading: 0.52em, spacing: 0.6em)
#set list(indent: 0.6em, body-indent: 0.5em, spacing: 0.55em)
#show heading: it => block(above: 0.95em, below: 0.6em, width: 100%)[
  #text(11.5pt, weight: "bold", it.body)
  #v(-0.75em)
  #line(length: 100%, stroke: 0.5pt)
]

#align(center)[
  #text(20pt, weight: "bold", cv.name)
  #v(-0.4em)
  #cv.contacts.map(c => if c.url != none { link(c.url, c.label) } else { c.label }).join("  |  ")
]

#let period(e) = (e.start, e.end).filter(x => x != "").join(" - ")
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

#let sections = (
  experience: () => if cv.experience.len() > 0 [
    = Experience
    #for e in cv.experience { entry(e) }
  ],
  education: () => if cv.education.len() > 0 [
    = Education
    #for e in cv.education { entry(e) }
  ],
  skills: () => if cv.skills.len() > 0 [
    = Skills
    #for s in cv.skills [
      #if s.label != "" [*#s.label*: ]#s.text \
    ]
  ],
  certifications: () => if cv.certifications.len() > 0 [
    = Certifications
    #for c in cv.certifications {
      grid(columns: (1fr, auto), (c.name, c.issuer).filter(x => x != "").join(", "), c.date)
    }
  ],
  languages: () => if cv.languages.len() > 0 [
    = Languages
    #cv.languages.join("  |  ")
  ],
)

#if cv.summary != "" [
  = Summary
  #cv.summary
]
#for name in cv.sections { (sections.at(name))() }
