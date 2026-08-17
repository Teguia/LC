# Configuration files

Every production experiment reads a YAML configuration. The shared physical law, exact test, tolerance distribution, numerical seed, and horizon grid are explicit in each file.

| File | Purpose |
|---|---|
| `baseline_truth5_equalwealth.yaml` | Primary literature-anchored five-model baseline |
| `legacy2_equalwealth.yaml` | Coarse two-model theorem/stress menu |
| `narrow5_equalwealth.yaml` | Narrow historical-frequency menu |
| `wide5_equalwealth.yaml` | Wider crisis-state menu |
| `near5_equalwealth.yaml` | Truth closely approximated but not exactly available |
| `dense9_equalwealth.yaml` | Nested nine-model menu enrichment |
| `stress_binary_equalpareto.yaml` | Legacy binary equal-Pareto stress normalization |

The prior for every menu is produced by the same Gamma-discretization and mean-preserving exponential-tilt algorithm. No menu receives separately hand-tuned prior weights.

| `traded_reachable_witness.yaml` | Complete binary log-utility traded-witness economy, histories, payoffs, and simulation seeds |

The traded-witness file is independent of the five-model CRRA baseline configurations. It is the single source of truth for the witness table and is consumed directly by `experiments/traded_benchmark.py`.
