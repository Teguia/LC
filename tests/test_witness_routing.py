#!/usr/bin/env python3
"""Command-routing and source-authority guard: exactly one witness pipeline.

Fails if (a) any obsolete witness file reappears, (b) run_all's witness
command routes anywhere but the L-start generator, or (c) the shipped spec
does not carry the L-start histories.
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
obsolete = ['experiments/export_traded_witness_spec.py', 'experiments/traded_benchmark.py',
            'results/traded_witness_state_A.json', 'results/traded_witness_state_B.json',
            'docs/TRADED_WITNESS_SPEC.md']
bad = [p for p in obsolete if (ROOT/p).exists()]
assert not bad, f"obsolete witness pipeline present: {bad}"
src = (ROOT/'run_all.py').read_text()
assert 'lstart_witness.py' in src and 'traded_benchmark.py' not in src, "witness routing broken"
spec = json.loads((ROOT/'results/traded_witness_spec.json').read_text())
assert spec['event_B_center_times'] == [2.0, 5.5], spec['event_B_center_times']
assert 'lstart' in spec.get('witness_version',''), spec.get('witness_version')
cfg = (ROOT/'configs/traded_reachable_witness.yaml').read_text()
assert 'center_disaster_times: [2.00, 5.50]' in cfg, "config history B not L-start"
print('PASS witness routing: one pipeline, L-start authoritative')
