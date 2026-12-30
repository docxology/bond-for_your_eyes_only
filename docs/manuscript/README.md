# Manuscript (`docs/manuscript/` in the for_your_eyes_only package root)

This directory holds the ATAC mission manuscript. Numbered prose sections
(`NN_*.md`) may contain `{{TOKEN}}` placeholders resolved by
`src/for_your_eyes_only/manuscript_variables.py` at render time.

## Files

| File | Role |
|---|---|
| `config.yaml` | Paper metadata + mission parameters (source of variables) |
| `NN_*.md` | Numbered prose sections (00 abstract … 07 scope, 99 references) |
| `references.bib` | BibTeX bibliography |
| `preamble.md` | LaTeX preamble injections |

## Sections

| File | Section |
| --- | --- |
| `00_abstract.md` | Abstract |
| `01_introduction.md` | Introduction |
| `02_methodology.md` | Methodology |
| `03_results.md` | Results |
| `04_conclusion.md` | Conclusion |
| `05_experimental_setup.md` | Experimental setup |
| `06_reproducibility.md` | Reproducibility |
| `07_scope_and_related_work.md` | Scope and related work |
| `99_references.md` | References |

## Token protocol

* Numeric/result values **must** use `{{TOKEN}}` syntax, never hardcoded prose.
* The full token set is the return value of `generate_variables()`; the live
  cross-reference test `tests/test_manuscript_variables.py` fails if a prose
  token is undefined.
* Sidecar files that legitimately illustrate `{{TOKEN}}` syntax
  (this guide, SYNTAX.md, AGENTS.md) are excluded from the strict
  cross-reference scan.

## Figure protocol

Figures are referenced via Pandoc-crossref `[@fig:label]` / `{#fig:label}`
(see §3). Generators live in `src/for_your_eyes_only/figures.py` and render
deterministically to `output/figures/`.

| Label | PNG filename | Generator |
|---|---|---|
| `{#fig:island_graph}` | `island_graph.png` | `render_island_graph` |
| `{#fig:dive_profile}` | `dive_profile.png` | `render_dive_profile` |
| `{#fig:targeting_geometry}` | `targeting_geometry.png` | `render_targeting_geometry` |
| `{#fig:acoustic_link}` | `acoustic_link.png` | `render_acoustic_link` |

## Render

Prerequisites: Python 3.11+ with `uv`; Pandoc 3.x and XeLaTeX for the PDF.

```bash
uv run python scripts/z_generate_manuscript_variables.py
# writes output/data/manuscript_variables.json, output/manuscript/, output/figures/
```

Build the PDF from `output/manuscript/` with Pandoc. The resolved sections
reference their images as `../figures/<name>.png`, so no `--resource-path` is
needed. `pandoc-crossref` resolves the `[@fig:...]` references; the empty
`figPrefix` keeps the prose's own "Figure" label from rendering twice.

```bash
cd output/manuscript
pandoc --pdf-engine=xelatex \
  --filter pandoc-crossref \
  --metadata figPrefix= \
  --include-in-header=../../docs/manuscript/preamble.md \
  00_abstract.md 01_introduction.md 02_methodology.md 03_results.md \
  04_conclusion.md 05_experimental_setup.md 06_reproducibility.md \
  07_scope_and_related_work.md 99_references.md \
  -o ../atac.pdf
```

To resolve in-text citations as well, add `--citeproc
--bibliography=../../docs/manuscript/references.bib`; Pandoc then appends its
own bibliography after the hand-written `99_references.md` section.

## Resolved compliance copies

The `resolved/` directory holds the token-hydrated copies of every numbered section
(regenerated from `docs/manuscript/[0-9]*.md` by `for_your_eyes_only.manuscript_variables.resolve_manuscript_tree`, run via `uv run python scripts/z_generate_manuscript_variables.py --refresh-resolved`). The docxology
public-repository standard check reads the `files:` entries in `config.yaml`, which
point at these resolved, placeholder-free copies; the root `NN_*.md` files remain
the authoritative `{{TOKEN}}` templates.

The normal build leaves those tracked copies alone. Figure paths in the
source and compliance copies refer to the generated `output/figures/`
directory. Run the strict build before opening either copy locally.
