// title: Moderner CV
// source: https://typst.app/universe/package/moderner-cv
// license: MIT
#import "@local/bulletproof:1.0.0": *
#import "@preview/moderner-cv:0.2.2": cv-entry, cv-line, cv-list-item, moderner-cv

#show: marked
#show: moderner-cv.with(
  name: cv.name,
  subtitle: [],
  // No icon fonts: parsers read them as stray characters.
  social: (:),
  lang: cv.language,
  paper: cv.paper,
  show-footer: false,
  image: photo(),
  image-frame-stroke: none,
)
#set text(size: 10pt)

#cv-line([], contacts.join("  |  "))
#for name in cv.sections [
  = #labels.at(name)
  #if name == "summary" { cv-line([], cv.summary) }
  #if name in ("experience", "education") {
    for e in cv.at(name) {
      cv-entry(
        date: period(e),
        title: e.title,
        employer: e.organization,
        location: if e.location != "" { e.location },
      )
      for b in e.bullets { cv-list-item(b) }
    }
  }
  #if name == "skills" { for s in cv.skills { cv-line(s.label, s.text) } }
  #if name == "certifications" { for c in cv.certifications { cv-line(c.date, badge(c) + issued(c)) } }
  #if name == "languages" { cv-line([], language-line) }
]
