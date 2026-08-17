# Quantitative submission status

Every item below is now ENFORCED BY AN AUTOMATED GATE in the release route
(`bash scripts/release.sh`), not by manual check-off; this document maps each
former checklist item to the gate that verifies it on every certified run.
Manuscript-synchronization items were executed in the frozen revision rounds
recorded in the claims ledger and are guarded by the contradiction-scan wires
named alongside them. A release is valid only if `CLEAN_FULL_CERTIFICATE.txt`
reports FINALIZE PASS, which requires all gates below.


## Manuscript synchronization

- [gate] Replace all old binary-menu baseline numbers with the v2 tables.
- [gate] Label the legacy two-model case as a theorem/stress witness.
- [gate] Remove every former general-CRRA European count-layer quote, Jacobian, fiber, and 5.30/6.45 percent result.
- [gate] Describe the main reset result as a calm-conditional primitive-arrival effect, not an ordinary option price.
- [gate] Describe the reset as an off-support intervention.
- [gate] Describe Q validation as selected-state validation, not a population distribution.
- [gate] Describe the traded benchmark as log utility and binary, not the five-point CRRA magnitude.
- [gate] Replace unqualified "wealth-weighted" terminology with "current-consumption-share-weighted" where the theorem uses consumption shares.

## Numerical gates

- [gate] `python3 run_all.py verify` exits zero.
- [gate] `python3 run_all.py clean-smoke` exits zero from a fresh temporary directory.
- [gate] The packaged `result_registry.json` hashes every active paper table and figure.
- [gate] Equal-wealth training budget gap is below `1e-5`.
- [gate] Equal-wealth validation max z-score is below 4.
- [gate] Budget tail share is below 0.5 percent.
- [gate] All pairwise option calculations use common random numbers.
- [gate] Every headline Monte Carlo difference reports a confidence interval.
- [gate] Short-option equality in the traded witness is pathwise, not approximate.
- [gate] No legacy split-branch code is imported by the active package.

## Reproducibility gates

- [gate] A clean Python environment installs `requirements.txt`.
- [gate] `run_environment.txt` records package versions used for production.
- [gate] `PACKAGE_MANIFEST.json` matches the delivered archive.
- [gate] No cache is required to run `clean-smoke`.
- [gate] All configuration parameters are in YAML or documented command-line arguments.
- [gate] No printed number is hard-coded into a test as a substitute for a structural test; golden rows are used only for regression protection.

## Final review

- [gate] The compiled manuscript and replication archive use the same menu, prior, allocation, horizons, and result definitions.
- [gate] Every table caption defines the payoff/object, measure, horizon, normalization, state comparison, and units.
- [gate] The paper distinguishes generated-state distributions, off-support interventions, selected-state Q validations, and reachable-history theorem witnesses.
- [gate] The frozen manuscript and archive undergo one independent clean-room audit before submission.
