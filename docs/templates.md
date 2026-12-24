# Templates and languages

## Included templates

| Template | Based on | License |
|---|---|---|
| Classic | Written for this project | MIT |
| Basic Resume | [basic-resume](https://typst.app/universe/package/basic-resume) | Unlicense |
| Moderner CV | [moderner-cv](https://typst.app/universe/package/moderner-cv) | MIT |
| Readable Classic | [readable-classic](https://typst.app/universe/package/readable-classic) | MIT |

The public packages are copied, with their licenses, into `backend/src/bulletproof/data/packages`,
so they work offline. Moderner CV also needs
[fontawesome](https://typst.app/universe/package/fontawesome) (MIT).

## Add a public template

[Typst Universe](https://typst.app/universe/search/?category=cv) has about a hundred CV templates.
Each one expects its data in its own way, so it needs a small file that connects it to the app. Your
model writes that file:

```bash
bulletproof template add vantage-cv      # a name, name:1.2.3 or a Typst Universe link
bulletproof template list
```

The **Templates** page of the web interface does the same. The result is saved in the `templates/`
folder of your workspace, where you can edit it. LaTeX and Word templates are not supported.

Some templates want fonts that are not included. They still work, with a fallback font.

## Write your own

A template is one Typst file. This is a complete one:

```typst
// title: Plain
#import "@local/bulletproof:1.0.0": *

#show: marked
#set page(paper: cv.paper)
#set text(lang: cv.language)

= #cv.name
#contacts.join(" | ")

#for name in cv.sections [
  == #labels.at(name)
  #if name == "summary" [#cv.summary]
  #if name in ("experience", "education") {
    for e in cv.at(name) [
      *#e.title*, #e.organization #e.location #h(1fr) #period(e)
      #list(..e.bullets)
    ]
  }
  #if name == "skills" [#skill-lines]
  #if name == "certifications" { for c in cv.certifications [#issued(c) #c.date \ ] }
  #if name == "languages" [#language-line]
]
```

`cv` holds the data, `labels` the section titles in the language of the CV, and `marked` adds the
draft mark. Add the file with `bulletproof template add plain.typ` or upload it.

`photo()` and `badge(c)` print the person's photo and the badge of a certification, or nothing. If a
template leaves them out, the app warns whoever wants them in their CV.

## Photo and badges

Upload them in **Profile**, or run `bulletproof picture me.jpg` and
`bulletproof picture badge.png --badge "Name of the certification"`. PNG, JPEG and WebP work.

- New CVs start without the photo, because in some countries it is discouraged. Turn it on in each
  base CV or application, or set `show_photo: true`. Badges are on; `show_badges: false` hides them.
- The app saves a small copy without metadata, such as the place where a photo was taken.
- Pictures are never sent to a model. They are also not checked: a parser cannot read a badge, so
  write the certification in the profile as well.

## What a template cannot do

A template decides the look, not the content. The app fills it with a sample CV before accepting
it, and checks every real CV again:

- Every text of the CV must be readable in the PDF.
- The PDF must have no word that is not in the CV, so a template cannot add a claim.
- A draft must carry the draft mark.
- Templates cannot read your files. They run in Typst, which has no access to the network; Typst
  itself downloads the public package the first time.

## CVs in Italian

English is the default and the language of the archive. Every base CV and application has its own
language, which can also be Italian:

1. In **Facts**, choose *Translate into Italian*, or run `bulletproof translate it`.
2. Confirm each translation, there or with `bulletproof review`. If a number or a technology
   differs from the original, the app points it out.
3. In **Profile**, write how titles, places and languages read in Italian.
4. Choose *Italiano* when you create the base CV or the application, or pass `--language it`.

Only confirmed translations can be used. If you change a fact, its translation is removed.
To add a language, see `languages.py` in the backend.
