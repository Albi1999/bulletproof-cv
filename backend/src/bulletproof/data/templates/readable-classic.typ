// title: Readable Classic
// source: https://typst.app/universe/package/readable-classic
// license: MIT
#import "@local/bulletproof:1.0.0": *
#import "@preview/readable-classic:0.1.0": education, experience, resume

#show: marked
#show: resume.with(name: cv.name, contact: contacts, paper: cv.paper)
#set text(lang: cv.language)

#let points(e) = if e.bullets.len() > 0 { (list(..e.bullets),) } else { () }

#if cv.photo != none {
  place(top + right, photo(size: 2cm))
  v(0.5cm)
}

#for name in cv.sections [
  = #labels.at(name)
  #if name == "summary" [#cv.summary]
  #if name == "experience" {
    for e in cv.experience {
      let row = (company: e.organization, title: e.title, location: e.location, date: period(e))
      experience(..row, ..points(e))
    }
  }
  #if name == "education" {
    for e in cv.education {
      let row = (school: e.organization, degree: e.title, location: e.location, date: period(e))
      education(..row, ..points(e))
    }
  }
  #if name == "skills" [#skill-lines]
  #if name == "certifications" {
    for c in cv.certifications [#badge(c)#issued(c) #h(1fr) #c.date \ ]
  }
  #if name == "languages" [#language-line]
]
