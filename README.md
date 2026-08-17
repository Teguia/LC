# Belief Records - Quantitative Package v2.1 (full code bundle)

This package implements the revised quantitative strategy for **Belief Records and the Price of Disaster Fear**. It replaces the old coarse-menu baseline and invalid general-CRRA European-option fiber with four separately labeled exercises:

1. a literature-anchored, truth-containing five-model baseline;
2. naturally generated state distributions and a record-reset intervention;
3. menu and allocation robustness;
4. an exact reachable log-utility traded-option witness.

The package uses the paper's exact two-sided Poisson deviance test throughout. The legacy split-branch approximation is not imported.

## Baseline

- Physical disaster intensity: 3 percent per year.
- Candidate intensities: 0.5, 1.7, 3.0, 5.0, and 8.0 percent.
- Common public prior: Gamma(shape 4, mean 3 percent), discretized onto the menu and exponentially tilted to preserve the mean exactly.
- Discrete prior weights: 0.05855881, 0.31300061, 0.39626920, 0.20251970, 0.02965169.
- Preferences: CRRA with alpha = 3.5.
- Population: fixed.
- Initial allocation: equal initial ownership of the aggregate Lucas tree, implemented by solving for tolerance-specific Negishi multipliers.
- Main horizons: 1, 3, and 5 years; 12 years is a long-horizon stress/FLEX horizon.

## Commands

Install:

```bash
python3 -m pip install -r requirements.txt
```

Verify file integrity and packaged results:

```bash
python3 verify_manifest.py
python3 run_all.py verify
```

Fast clean smoke run:

```bash
python3 run_all.py clean-smoke
```

Reproduce only the traded witness table and export its complete economy/history specification:

```bash
python3 run_all.py witness
```

Rebuild all active results:

```bash
python3 run_all.py full
```

The full production run uses cached exact-test tables and budget panels when their parameter hashes match. It is a several-hour audit on an ordinary workstation; a genuinely cold run can be longer. The traded witness itself is isolated by `python3 run_all.py witness` and takes about 30--40 seconds for the packaged 10,000-path run in the reference environment. `clean-smoke` deliberately ignores all packaged caches.

## Traded witness: no omitted calibration inputs

There is exactly one witness pipeline. The authoritative files are:

```text
configs/traded_reachable_witness.yaml   # the single configuration (L-start histories)
experiments/lstart_witness.py           # the single generator: spec JSON + CSV + the paper's TeX table
src/beliefrecords/option_logutility.py  # the pricing engine it drives
results/traded_witness_spec.json        # generated: the complete economy/history specification
results/traded_benchmark.csv            # generated: the certified table values
paper/tables/traded_benchmark.tex       # generated: the tabular the manuscript \input's
```

The obsolete inherited-incumbent pipeline (export_traded_witness_spec.py,
traded_benchmark.py, the old state JSONs, and its spec document) has been
deleted; `tests/test_witness_routing.py` fails the battery if any of it
reappears or if `run_all.py witness` routes anywhere but the generator above.

They state or generate every input that was missing from earlier documentation:

- menu intensities: 1 and 6 percent;
- physical intensity: 3 percent;
- eight tolerances, equally spaced from 0.083 through 0.091;
- equal type masses and equal current consumption-share masses, each 1/8;
- common date-zero prior and comparison-date posterior;
- history A disaster times 0.10 and 0.50 (both rejected, self-re-adopting the fearful mode);
- history B disaster times 2.00 and 5.50 (first rejected, second held on a one-count record);
- comparison date 39.4192681367 and public count two;
- remaining surrender distances four and nine years;
- calm surrender destination: the 1 percent model in both states;
- fixed-strike and forward-start payoff definitions; and
- production seeds, path count, disaster-size law, and numerical algorithm.

The reported table is evaluated at the center points of two open public-history cylinders.
`results/traded_witness_spec.json` also reports the cylinder intervals, their strictly positive probabilities, and the inequalities preserving the rejection pattern.

A constant-intensity fit or a deterministic two-cohort hard-surrender mixture is **not** the pricing model behind the table.  The active operator evolves the full held-model state under the risk-neutral measure, including complete-market selection, posterior-mode changes, exact testing after every accepted disaster, scheduled and disaster-triggered resets, path-dependent discounting, and all disaster counts.  See `docs/TRADED_WITNESS_SPEC.md` for the exact payoff and code path.

## Active results

| Output | Meaning |
|---|---|
| `results/baseline_states_baseline_truth5_equalwealth.csv` | 480 naturally generated states from 160 physical histories |
| `results/baseline_summary_baseline_truth5_equalwealth.csv` | Typical-state record-reset effects |
| `results/menu_grid_summary.csv` | Menu robustness under menu-specific equal-wealth allocations |
| `results/menu_grid_pareto_summary.csv` | Same menu exercise under equal Pareto weights |
| `results/allocation_grid.csv` | Equal wealth, equal Pareto, and tolerance-tilted allocation comparison |
| `results/q_validation.csv` | Selected-state risk-neutral forward validation |
| `results/model_internal_regressions.csv` | Group-cross-fitted state versus record predictive content |
| `results/traded_benchmark.csv` | Reachable log-utility European-option witness |
| `results/traded_witness_spec.json` | Complete machine-readable witness economy, histories, payoffs, and seeds |
| `results/traded_witness_state_A.json`, `state_B.json` | Exact comparison-date state arrays used by the witness |
| `paper/tables/*.tex` | Paper-ready LaTeX tables |
| `paper/figures/*.pdf` | Paper-ready figures |
| `results/deadline_table_audit.json` | Certification that far-future table fallbacks cannot enter any reported forward window |
| `results/result_registry.json` | Definitions and SHA-256 hashes for active outputs |

## Estimands

The primary general-CRRA quantitative object is the calm-conditional primitive belief multiplier. For a naturally generated state `X` and its record-reset counterpart `R(X)`, the reported effect is

```text
100 * log[kappa_X(h) / kappa_R(X)(h)].
```

The reset leaves held models, current consumption-share masses, tolerances, and the public posterior unchanged, and maps each record and age to an empty, age-zero record. It is an off-support intervention used to measure the content of records in typical generated states.

The selected-state risk-neutral validation reports

```text
100 * log[E_Q U_X(t+h) / E_Q U_R(X)(t+h)].
```

The traded benchmark is separate. It uses log utility, a fixed population, and the unlevered consumption tree. Two states generated by distinct common-history support points have identical European option prices through three years path by path; their five-year and forward-start options differ once maturity spans the earlier surrender date.

## Important scope

- The five-point menu is literature anchored, not estimated.
- The baseline typical-state exercise concerns the primitive disaster-arrival component, not raw index-option prices.
- The general-CRRA record-reset comparison is an intervention, not a pair of equilibrium histories.
- The risk-neutral results are a selected-state validation, not an estimated population distribution.
- The traded result is a binary-menu log-utility theorem/stress benchmark, not the magnitude in the five-point CRRA baseline.
- This package does not revive the withdrawn general-CRRA European-option count-layer result.

See `docs/Quantitative_Design_and_Results_Report.pdf`, `docs/METHODOLOGY.md`, `docs/RESULTS_AND_INTERPRETATION.md`, `docs/MANUSCRIPT_INTEGRATION.tex`, and `docs/KNOWN_LIMITATIONS.md`.
