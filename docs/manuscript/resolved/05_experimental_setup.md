# Experimental Setup

## Configuration

The mission is configured declaratively in `docs/manuscript/config.yaml` and read
by `src/for_your_eyes_only/manuscript_variables.py`. The canonical escrow uses
threshold 2 of 3 shares; the
key is further erasure-coded as 4 data symbols
into 6 fragments. The underwater profile targets
a wreck depth of 42 m with a 600-s
bottom exposure under a calm horizontal current, decompressed through
14 tissue-sized stops; routing spans the Ionian island graph
to the wreck site (route corfu -> paxi -> lefkada -> ithaca -> wreck_site); and the acoustic uplink runs at
3500 m.

## Software environment

* Python version: 3.15.2
* Mission package: for_your_eyes_only (ATAC), version
  2026.12.30
* Title: For Your Eyes Only: ATAC — Special-Agent Mission Software
* Keywords (9): key escrow and recovery, Shamir secret sharing, erasure coding, underwater retrieval planning, decompression modelling, island routing, fire-control targeting, underwater acoustic link budget, deterministic mission software
* Source date (deterministic build stamp, not the time of rendering):
  2026-08-04T00:00:00+00:00

All computations are deterministic: fixed seeds, no untracked random draws, no
wall-clock dependence in persisted artifacts. The stamp above is the declared
`paper.date` (or `SOURCE_DATE_EPOCH` when set), so re-rendering this section
tomorrow produces the same bytes; it deliberately does not report when the
render happened, because that value cannot be both honest and reproducible.
