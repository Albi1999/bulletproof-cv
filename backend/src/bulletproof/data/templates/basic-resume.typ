// title: Basic Resume
// source: https://typst.app/universe/package/basic-resume
// license: Unlicense
#import "@local/bulletproof:1.0.0": *
#import "@preview/basic-resume:0.2.10": edu, resume, work

#show: marked
#show: resume.with(
  author: cv.name,
  location: contacts.join("  |  "),
  accent-color: "#26428b",
  paper: cv.paper,
  lang: cv.language,
)

#if cv.photo != none {
  place(top + right, photo(size: 2cm))
  v(0.7cm)
}

#for name in cv.sections [
  == #labels.at(name)
  #if name == "summary" [#cv.summary]
  #if name == "experience" {
    for e in cv.experience {
      work(title: e.title, company: e.organization, location: e.location, dates: period(e))
      if e.bullets.len() > 0 { list(..e.bullets) }
    }
  }
  #if name == "education" {
    for e in cv.education {
      edu(institution: e.organization, degree: e.title, location: e.location, dates: period(e))
      if e.bullets.len() > 0 { list(..e.bullets) }
    }
  }
  #if name == "skills" [#skill-lines]
  #if name == "certifications" {
    for c in cv.certifications [#badge(c)#issued(c) #h(1fr) #c.date \ ]
  }
  #if name == "languages" [#language-line]
]
