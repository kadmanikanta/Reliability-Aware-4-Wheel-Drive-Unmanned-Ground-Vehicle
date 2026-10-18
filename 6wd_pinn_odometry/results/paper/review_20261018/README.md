# Review checkpoint: Abstract and Sections I–III

This revision follows the requested pause after Section III. The target for the
completed paper remains six IEEE conference pages. This review PDF has three
pages, including its temporary bibliography placement. Sections IV–VI and final
six-page pagination await review; no completed six-page claim is made.

- [Review PDF](Sections_I_III_Review.pdf)
- [Editable LaTeX](sections_I_III.tex)
- [BibTeX references](references.bib)
- [Numerical and PDF verification](logs/verification.json)
- [Claim audit and corrections](CLAIM_AUDIT.md)

Author names, affiliations, and email addresses remain placeholders. The
existing full draft and supplied Word document have been preserved.

## Verified build commands

Run in Ubuntu-24.04, from the repository root:

~~~bash
cd 6wd_pinn_odometry/results/paper/review_20261018
../.tools/tectonic --outdir build --keep-logs --keep-intermediates sections_I_III.tex
../.venv/bin/python verify_review.py
~~~

The existing project Tectonic binary and Python environment were reused.
The first command builds the IEEEtran PDF; the second checks stored predictions,
metric tables, split metadata, abstract length, references, and PDF properties.
The verifier copies the successful PDF to Sections_I_III_Review.pdf.
Compiler output is in logs/build.txt; two underfull paragraph warnings remain,
with no overfull boxes, missing glyphs, or unresolved references. All three
rendered pages were visually inspected.

The source ZIP contains the LaTeX, bibliography, and this note. It can be imported
into a LaTeX editor; select sections_I_III.tex as the main document. The local
Tectonic build was tested. The ZIP is not a public dataset release.
