# TODO — for_your_eyes_only (ATAC)

PROJECT BOND film package for **For Your Eyes Only (1981)**, mission codename
**ATAC**: threshold key escrow, erasure-coded key survival, Haldane dive
planning, Ionian insertion routing, fire-control intercept, and an underwater
acoustic link budget, all behind a frozen `bond_api.MissionProvider`. Scope is
exactly this directory.

**Verified state:** every gate in the Verification section below is green at
`HEAD`. The Round-2 remediation merged as PR #20 (`93892ae`) closed the earlier
audit findings #16–#19. Run the gate commands for today's test count and
coverage — they are the durable claim. Completed work is not tracked here;
`git log` is the record.

---

## Open work

What remains open is the fleet-side integration work (E2, E3) plus one recorded
design question. The former Round-1/audit items (C1, C2, V1, D1, E1, V2) were
fixed by the Round-2 remediation merged as PR #20 (`93892ae`); `git log` is the
record of what each became.

**E2 — persist provenance through `bond-utilities` (now unblocked).**
`MissionProvider.execute()` (`src/for_your_eyes_only/mission.py:359`,
`Provenance(...)` at `:434-439`) returns package version, seed, input hash and
`wall_time_s=0.0` **in memory only** — nothing is written. The dependency has
since shipped: `bond-utilities/src/bond_utilities/mission_io.py:153` now
exposes `record_provenance_outcome(mission_id, seed, version, input_payload,
outcome, path, fmt=..., codename=..., started_at=..., now=...)`, and it takes a
`now` clock override, so binding it need not reintroduce wall-clock into a
persisted artifact. Note `started_at` defaults to `datetime.now(timezone.utc)`
— pass `now` or `started_at` explicitly or the determinism gate
(`tests/test_scripts_smoke.py:90`, `:111`) will catch it.
*Done when:* `execute()` (or a thin script over it) writes a record and a test
reads it back off disk.
*Demonstrate:* a test asserting the persisted record's
`provenance.input_hash` equals the in-memory `Provenance.input_hash` for the
same run, plus `uv run pytest tests/test_scripts_smoke.py -v` still byte-clean.

**E3 — confirm ATAC through the coordinator's reconcile step.** Discovery is
verified here only against a direct
`bond_api.load_provider("for_your_eyes_only")`
(`bond-api/src/bond_api/discovery.py:82`). The coordinator carries the slug as
a hand-written ROSTER row
(`bond-coordinator/src/bond_coordinator/registry.py:208`), and the live merge
path is `reconcile.override_codenames` (`reconcile.py:78`) and
`reconcile.harvest_gadgets` (`reconcile.py:109`), which consume each film's
`MissionBrief.codename` (`mission.py:287`, `ATAC_MISSION`) and module-level
`GADGETS`. Neither has been exercised against this package. Nothing in *this*
directory blocks it; the check belongs to whoever runs the fleet.
*Done when:* a reconcile run reports ATAC's own codename and gadget names as
harvested from this package, overriding the coordinator's provisional row.
*Demonstrate:* from the bond root, a reconcile report listing
`for_your_eyes_only` with codename `ATAC` and this package's `GADGETS` keys —
run the coordinator's gate, not a hand-written assertion in this package.

*Open design question, recorded rather than folded in* (orchestrator ruling,
2026-11-04): the install lines now say `uv sync --extra dev`, and that is the
whole remedy for the dev-tool install. Whether the dev extra should instead be
part of the default dependency set — so that a bare `uv sync` can run the gate at
all — is a separate change with its own trade-off (install weight for every
consumer), and it is not a blocker.

---

## Known limitations (not bugs)

- **`risk_weight` never changes the chosen route on the shipped Ionian
  graph.** The audit found the old risk-sensitivity test asserted
  `high.total_cost >= low.distance_nm` and an `isinstance` check — neither
  could fail. The claim was corrected rather than the graph: the
  least-distance and least-risk corridors coincide for every node pair on the
  real geography, so `risk_weight` always changes a route's **cost** and never
  its **choice**. That invariance is now pinned by
  `tests/test_island_routing.py::test_ionian_graph_route_is_risk_invariant`,
  and the mechanism is exercised on an explicit two-option graph in
  `test_risk_weight_changes_the_chosen_path`. The scope note lives in the
  `island_routing.py` module docstring and in `README.md`'s module table. Do
  not "fix" this by perturbing edge weights until the choice flips — that would
  be authoring geography to satisfy a test.

- **Decompression staging is tissue-driven but classroom-grade.** `plan_descent`
  sizes each stop with `decompression_ascent_stages` against proportional
  M-value ceilings — not a field-validated Bühlmann M-line — and the schedule
  does not consult `no_decompression_limit`. `docs/manuscript/02_methodology.md`, the
  module docstring (`underwater_retrieval.py:28-32`), and `plan_descent`'s
  docstring all state that boundary rather than implying a certified model.

- **`Provenance.wall_time_s` is the literal `0.0`.** It is not a measurement
  and is not meant to be one: any real timing value would make `output/`
  non-reproducible and break
  `tests/test_scripts_smoke.py::test_regenerating_the_artifact_tree_is_byte_identical`.
  Determinism is the priority; the field exists to satisfy the frozen
  `bond_api` shape.

- **The six domain modules deliberately import no `bond_api`.** `mission.py` is
  the only adapter, and `canonical_mission()` is the single scenario driver
  behind both the mission outcome and the manuscript tokens. This is an
  architectural rule, not an omission — the domain modules must stay importable
  standalone.

- **`docs/manuscript/config.yaml`'s `mission:` block is a mirror, not an input.** It
  is pinned to the `mission.py` constants by `tests/test_config_consistency.py`;
  changing a constant requires changing the block. Adding a value nothing reads
  is a defect, not a feature.

- **No test count or coverage figure is quoted in `README.md`.** Deliberate:
  the gate command is the durable claim and prints today's measurement. The
  figures at the top of this file carry a commit SHA precisely because they go
  stale.

---

## Verification

Run from this directory. All must be green before any commit.

```bash
uv sync --extra dev                              # dev tools; bond-api is vendored

uv run pytest tests/ --cov=src --cov-fail-under=90
# zero failures, zero skips, coverage at or above the 90% floor (line+branch)

uv run ruff check src/ scripts/ tests/          # "All checks passed!"
uv run ruff format --check src/ scripts/ tests/ # no files would be reformatted
uv run mypy src/ scripts/                       # no issues

uv run python scripts/00_preflight.py           # 8 [PASS] lines, exit 0
uv run python scripts/z_generate_manuscript_variables.py  # regenerates output/, exit 0

rg -n "MagicMock|unittest\.mock|mocker\.patch" tests/   # expected: no matches (no-mock policy)
rg -n "template[_]code_project" . --glob '!uv.lock' --glob '!.git/**'
                                                 # expected: lineage prose only
git status                                       # expected: clean after committing
```

If `uv` reports `Failed to initialize cache at ~/.cache/uv`, that is a sandbox
restriction, not a package failure — re-run the same command unsandboxed.

A gate you did not run is not a gate that passed. Report the coverage
percentage and test count you actually observed, plus the commit SHA.

---

## History

- The Round-2 remediation (merged as PR #20, `93892ae`) closed the earlier
  audit findings #16–#19 and the items previously listed as open here: the
  `closed_loop` property was removed, the custody chain became real and
  mission-bound, `finite_dive_time` became a derivable preflight verdict, the
  ambient-noise docstring was made honest with the Wenz citation, ascent staging
  became tissue-driven, and the lint/format gates were brought to green.
- `docs/AGENTS.md` carries the durable rules; `git log` is the full record.
