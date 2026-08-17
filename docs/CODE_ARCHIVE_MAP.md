# Full code archive map

The archive contains the complete executable tree requested for independent reproduction.

## Top-level commands

```bash
python3 verify_manifest.py
python3 run_all.py verify
python3 run_all.py witness
python3 run_all.py clean-smoke
python3 run_all.py full
```

## Witness dependency tree

```text
run_all.py witness
  ├── experiments/export_traded_witness_spec.py
  │     ├── configs/traded_reachable_witness.yaml
  │     ├── src/beliefrecords/option_logutility.py
  │     ├── src/beliefrecords/testing.py
  │     ├── src/beliefrecords/prior.py
  │     └── src/beliefrecords/state.py
  └── experiments/traded_benchmark.py
        ├── configs/traded_reachable_witness.yaml
        ├── src/beliefrecords/option_logutility.py
        ├── src/beliefrecords/state.py
        ├── src/beliefrecords/testing.py
        ├── src/beliefrecords/marks.py
        └── results/traded_benchmark.{csv,json}
```

## Baseline quantitative tree

```text
run_all.py full
  ├── experiments/solve_equal_wealth.py
  ├── experiments/baseline_distribution.py
  ├── experiments/deadline_table_audit.py
  ├── experiments/menu_grid.py
  ├── experiments/menu_grid_pareto.py
  ├── experiments/allocation_grid.py
  ├── experiments/q_validation.py
  ├── experiments/model_internal_regressions.py
  ├── run_all.py witness
  ├── experiments/make_paper_outputs.py
  └── tests/test_replication.py
```

No source file required by these commands is external to the archive.
