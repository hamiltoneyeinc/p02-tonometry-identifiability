// Clean publication-grade Typst template for clinical & formal-methods preprint.
// Enforces receipt-bound values via R(data, key): missing key aborts compilation.

#let R(data, key) = {
  if key not in data {
    panic("Missing receipt-backed result key in results.json: " + key)
  }
  str(data.at(key))
}

#let opto_paper(
  title: "",
  subtitle: none,
  authors: (),
  affiliations: (),
  date: "",
  abstract: [],
  keywords: (),
  epistemic_note: none,
  body,
) = {
  set document(title: title, author: authors)
  set page(
    paper: "us-letter",
    margin: (x: 0.84in, y: 0.76in),
    numbering: "1",
    number-align: center,
    header: context {
      if counter(page).get().first() > 1 {
        set text(size: 8.3pt, fill: luma(100))
        grid(
          columns: (1fr, auto),
          align(left)[Goldmann Applanation Identifiability & Corneal FEM Ambiguity],
          align(right)[Preprint (not yet peer reviewed) — C. Hamilton, O.D.],
        )
        line(length: 100%, stroke: 0.4pt + luma(180))
      }
    },
  )
  set text(font: "New Computer Modern", size: 9.8pt, lang: "en")
  set par(justify: true, leading: 0.56em)
  set heading(numbering: "1.1")
  show heading.where(level: 1): it => {
    v(0.7em)
    set text(size: 11.8pt, weight: "bold", fill: rgb("#16324f"))
    block(sticky: true, it)
    v(0.18em)
  }
  show heading.where(level: 2): it => {
    v(0.48em)
    set text(size: 10.4pt, weight: "bold", fill: rgb("#24496e"))
    block(sticky: true, it)
    v(0.12em)
  }
  show table: set text(size: 8.5pt)
  show table.cell: set par(justify: false, leading: 0.48em)

  // Title block
  align(left)[
    #text(size: 15.8pt, weight: "bold", fill: rgb("#10253a"))[#title]
    #if subtitle != none [
      #v(0.22em)
      #text(size: 10.4pt, style: "italic", fill: luma(65))[#subtitle]
    ]
    #v(0.5em)
    #text(size: 10.2pt, weight: "semibold")[#authors.join(", ")] \
    #text(size: 8.9pt, fill: luma(75))[#affiliations.join(" · ")] \
    #text(size: 8.8pt, fill: luma(90))[#date — Preprint (not yet peer reviewed)]
  ]
  v(0.5em)
  line(length: 100%, stroke: 0.9pt + rgb("#16324f"))
  v(0.45em)

  // Abstract box
  block(
    fill: rgb("#f5f7fa"),
    stroke: (left: 2.5pt + rgb("#16324f")),
    inset: (x: 10pt, y: 8pt),
    width: 100%,
  )[
    #text(weight: "bold", size: 9.3pt, fill: rgb("#16324f"))[Abstract] \
    #set text(size: 9.4pt)
    #abstract
    #if keywords.len() > 0 [
      #v(0.32em)
      #text(weight: "bold", size: 8.6pt)[Keywords:] #text(size: 8.6pt)[#keywords.join("; ")]
    ]
  ]

  if epistemic_note != none [
    #v(0.4em)
    #block(
      fill: rgb("#fffaf0"),
      stroke: 0.6pt + rgb("#c47f17"),
      inset: (x: 10pt, y: 6.5pt),
      width: 100%,
    )[
      #set text(size: 8.6pt)
      #text(weight: "bold", fill: rgb("#8a5300"))[Clinical & Verification Scope Boundary: ]
      #epistemic_note
    ]
  ]

  v(0.5em)
  body
}
