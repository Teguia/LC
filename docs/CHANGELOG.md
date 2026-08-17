# 2.2.0 (2026-08-08)

Restructuring for public deposit, responding to the independent replicability audit.

- One witness pipeline: the yaml config is the single source of truth (history B
  corrected to the L-start [2.00, 5.50]); `lstart_witness.py` reads both histories
  from it, gains `--quick`, and emits the spec JSON, the CSV, and the manuscript's
  TeX tabular in one run. The inherited-incumbent pipeline (export_traded_witness_spec.py,
  traded_benchmark.py, both state JSONs, TRADED_WITNESS_SPEC.md) is deleted.
  `run_all.py witness`/`clean-smoke` rerouted; `tests/test_witness_routing.py`
  added to the fatal battery as a source-authority guard.
- Production witness re-verified: 10,000 paths under the declared seeds reproduce
  the paper's Table to every printed digit.
- Table 6 is no longer hand-coded: the manuscript `\input`s the generated tabular;
  the competing writer in make_paper_outputs.py removed (single ownership).
- One inference path in simulated_put_regressions.py: the cold run and `--refit`
  share `fit_and_emit` (CR1 history-clustered t, null-imposed wild-cluster
  bootstrap p, full-control partial correlations). The old default-path HC1 fit,
  which would have overwritten the certified table on a cold rebuild, is gone.
- Fatal everything: paper/build.sh exits nonzero on any error/undefined/multiply
  and emits the combined JF PDF with its sha256; run_everything.sh gains
  --full/--clean-full (all 21 generators, dependency order), a fatal
  contradiction scan, per-stage timing, and a timestamped log in logs/.
- Single output flow: scripts/sync_generated.py copies every generated table and
  figure from the bundle into the manuscript tree; nothing numerical is transcribed.
- Whole-archive manifest (make/verify_archive_manifest.py) covering code, configs,
  results, manuscript source, figures, docs, and built PDFs.
- One version string (2.2.0) across CITATION.cff, the quantitative manifest, the
  result registry, and the archive manifest. Documentation refreshed; historical
  documents carry explicit supersession headers.

# Changelog

## Quantitative v2

- Replaced the binary 1/6 percent calibration as the baseline with a literature-anchored 0.5/1.7/3/5/8 percent menu.
- Added common-prior construction from one continuous Gamma benchmark.
- Made the physical 3 percent intensity available in the main menu.
- Replaced 90/10 initial model heterogeneity with common initial beliefs; disagreement is generated endogenously.
- Replaced equal Pareto weights as the main normalization with a solved equal-initial-tree-wealth allocation.
- Removed turnover from the primary baseline and retained fixed population for clean allocation accounting.
- Replaced grid-shifted disaster timing with event-driven physical and Q simulation.
- Uses only the exact two-sided deviance criterion.
- Added typical-state distributions, menu robustness, allocation robustness, Q validation, and history-level cross-fitting.
- Added a reachable log-utility traded-option witness with exact one- and three-year pathwise equality.
- Permanently excluded the invalid general-CRRA count-layer European-option result.

## v2.1 — complete witness disclosure and project code archive

- Added the full traded-witness YAML configuration.
- Added machine-readable and human-readable witness economy specifications.
- Documented menu intensities, tolerances, type and consumption-share masses, public prior/posterior, history dates, comparison date, deadlines, surrender destinations, payoffs, seeds, and support cylinders.
- Added `run_all.py witness` and a standalone witness-spec exporter.
- Added fatal tests for the disclosed witness primitives and positive-probability cylinders.
- Added a code-archive map and reviewer reproduction note.
