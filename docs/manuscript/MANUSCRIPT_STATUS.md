# Manuscript Status

- **Project:** bond-for_your_eyes_only
- **Manuscript title:** For Your Eyes Only: ATAC — Special-Agent Mission Software
- **Location:** `docs/manuscript/` (canonical source). `output/manuscript/` holds token-resolved copies produced by `scripts/z_generate_manuscript_variables.py`; it is generated, never edited by hand.
- **Type:** Maintained film-package manuscript (9 section files: `00_abstract.md` … `07_scope_and_related_work.md`, `99_references.md`), plus `config.yaml`, `preamble.md`, `references.bib` and the `AGENTS.md` / `SYNTAX.md` sidecars.
- **Status file purpose:** Tracks publication-readiness of the content in this directory. The numbered sections are the maintained source; every metric in them is a `{{TOKEN}}` hydrated from `config.yaml` and `src/for_your_eyes_only/manuscript_variables.py`, so no result is hand-authored.
- **Current revision:** the current checkout's `HEAD` (`git rev-parse HEAD`); this file intentionally does not pin a SHA so it cannot drift.
- **Publication decision / evidence boundary:** `config.yaml` names the `PROJECT BOND Mission Software Series` as the journal and `2026` as the year, and its header marks the file a working copy with no DOI/deposit fields. No DOI is claimed here beyond what the config records.
