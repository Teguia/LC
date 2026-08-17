# Response to the traded-witness reproducibility concern

The concern was valid for the previously surfaced project folder: the table and selected documentation were visible, but the full `run_all.py` source tree and a consolidated witness specification were not available in the project materials. The table was therefore underdetermined from the visible files.

Version 2.1 corrects the packaging and documentation failure in two ways.

1. The complete executable archive is included, including `run_all.py`, `experiments/`, `src/`, `tests/`, all YAML configurations, and the result registry.
2. `configs/traded_reachable_witness.yaml`, `docs/TRADED_WITNESS_SPEC.md`, and `results/traded_witness_spec.json` state every primitive, tolerance, mass, public history, adoption date, surrender destination, payoff, seed, and numerical convention used by the witness.

The independent constant-intensity and deterministic two-cohort repricings described in the concern are not equivalent to the shipped model. The witness operator includes endogenous risk-neutral intensity, complete-market selection, time- and count-dependent posterior destinations, exact disaster-trigger tests, scheduled resets, path-dependent discounting, and the full forward-start state path. The complete specification and source allow those differences to be checked rather than inferred.

Reproduction commands:

```bash
python3 run_all.py witness
python3 run_all.py clean-smoke
python3 run_all.py full
```
