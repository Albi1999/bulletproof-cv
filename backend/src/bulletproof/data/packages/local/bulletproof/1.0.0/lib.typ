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

// The person's photo, or nothing. Crops to a circle; use `radius: 0pt` for a square.
#let photo(size: 2.3cm, radius: 50%) = if cv.photo != none {
  box(
    width: size, height: size, radius: radius, clip: true,
    image(bytes(cv.photo), width: size, height: size, fit: "cover", alt: cv.name),
  )
}

// The badge of a certification, or nothing. Put it before the name.
#let badge(c, height: 0.85cm) = if c.badge != none {
  box(height: height, baseline: 35%, image(bytes(c.badge), height: height, alt: c.name))
  h(0.6em)
}

// Apply first, with `#show: marked`. Marks drafts, and keeps the text readable by parsers.
#let marked(body) = {
  set document(title: cv.name + " - CV", author: cv.name)
  set page(foreground: if cv.draft {
    place(top + right, dx: -1.2cm, dy: 0.5cm, text(8pt, fill: rgb("#b42318"), labels.draft))
  })
  set text(hyphenate: false, ligatures: false)
  body
}
