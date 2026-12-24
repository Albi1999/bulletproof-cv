// The contract between the app and a template. See docs/templates.md.

#let cv = json(bytes(sys.inputs.cv))

// Section titles in the language of the CV, by section name.
#let labels = cv.labels

// Contacts as links, ready to join.
#let contacts = cv.contacts.map(c => if c.url != none { link(c.url, c.label) } else { c.label })

// "2020 - 2022", or the one date there is.
#let period(e) = (e.start, e.end).filter(x => x != "").join(" - ")

#let skill-lines = cv.skills.map(s => [#if s.label != "" [*#s.label*: ]#s.text]).join(linebreak())
#let language-line = cv.languages.join("  |  ")
#let issued(c) = (c.name, c.issuer).filter(x => x != "").join(", ")

// Apply first, with `#show: marked`. Marks drafts, and keeps the text readable by parsers.
#let marked(body) = {
  set document(title: cv.name + " - CV", author: cv.name)
  set page(foreground: if cv.draft {
    place(top + right, dx: -1.2cm, dy: 0.5cm, text(8pt, fill: rgb("#b42318"), labels.draft))
  })
  set text(hyphenate: false, ligatures: false)
  body
}
