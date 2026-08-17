#!/usr/bin/env python3
from __future__ import annotations
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))


def run(cmd: list[str], *, root: Path = ROOT, env: dict | None = None) -> None:
    print('[run]', *cmd, flush=True)
    subprocess.run([sys.executable, *cmd], cwd=root, env=ENV if env is None else env, check=True)


def verify() -> None:
    import subprocess, sys as _sys
    r=subprocess.run([_sys.executable,'tests/test_tie_break.py'],capture_output=True,text=True,env={'PYTHONPATH':'src'})
    if r.returncode!=0:
        print('FAIL tie-break fatal test'); print(r.stdout[-400:]); print(r.stderr[-400:]); _sys.exit(1)
    print('PASS tie-break: common lexicographic destination under heterogeneous incumbents')
    r=subprocess.run([_sys.executable,'tests/test_endpoint_deadline.py'],capture_output=True,text=True,env={'PYTHONPATH':'src'})
    if r.returncode!=0:
        print('FAIL endpoint deadline fatal test'); print(r.stdout[-400:]); print(r.stderr[-400:]); _sys.exit(1)
    print('PASS endpoint: the horizon-coincident deadline atom is processed')
    r=subprocess.run([_sys.executable,'tests/test_critical_value.py'],capture_output=True,text=True,env={'PYTHONPATH':'src'})
    if r.returncode!=0:
        print('FAIL critical-value fatal test'); print(r.stdout[-400:]); print(r.stderr[-400:]); _sys.exit(1)
    print('PASS critical value: the support-minimum threshold equals the p-value rule at every atom')
    run(['tests/test_witness_routing.py'])
    run(['tests/test_replication.py'])


def witness(*, quick: bool = False) -> None:
    # Single source of truth: the config-driven L-start generator, which
    # writes the spec JSON, the CSV, and the paper's TeX table together.
    cmd = ['experiments/lstart_witness.py']
    if quick:
        cmd.append('--quick')
    run(cmd)
    print('WITNESS COMPLETE')


def quick() -> None:
    run(['experiments/solve_equal_wealth.py', '--quick'])
    run(['experiments/baseline_distribution.py', '--quick'])
    witness(quick=True)
    print('QUICK COMPLETE')


CMDS = None
def _cmds():
    global CMDS
    if CMDS is None:
        CMDS = []
        for c in ['baseline_truth5_equalwealth', 'legacy2_equalwealth',
                  'narrow5_equalwealth', 'wide5_equalwealth',
                  'near5_equalwealth', 'dense9_equalwealth']:
            CMDS.append(['experiments/solve_equal_wealth.py', '--config', f'configs/{c}.yaml'])
        CMDS.append(['experiments/baseline_distribution.py'])
        for tag in ['conv10', 'conv12', 'mod30', 'wide']:
            CMDS.append(['experiments/baseline_distribution.py', '--config', f'configs/tolfull_{tag}.yaml'])
        for tag in ['0p01', '0p005']:
            CMDS.append(['experiments/baseline_distribution.py', '--config', f'configs/gridrun_{tag}.yaml'])
        for one in ['make_baseline_by_date.py', 'make_active_thresholds.py',
                    'make_tolerance_sensitivity.py', 'make_age_grid.py',
                    'make_tolerance_deadlines.py', 'deadline_table_audit.py',
                    'menu_grid.py', 'menu_grid_pareto.py', 'allocation_grid.py']:
            CMDS.append([f'experiments/{one}'])
        CMDS.append(['experiments/q_validation.py', '--paths', '80'])
        for one in ['model_internal_regressions.py', 'make_qrep_states.py',
                    'q_representative_table.py', 'nonlinear_learner_check.py',
                    'realized_durations.py', 'seed_battery.py',
                    'simulated_put_regressions.py']:
            CMDS.append([f'experiments/{one}'])
        CMDS.append('WITNESS')
        for one in ['make_figure_fwdslope.py', 'make_figure_fwdfan.py',
                    'make_figure_inversion.py', 'make_stress_rows.py',
                    'make_ensemble_study.py', 'make_locked_destination.py',
                    'make_paper_outputs.py']:
            CMDS.append([f'experiments/{one}'])
        CMDS.append(['build_manifest.py'])
    return CMDS


def full(sl: slice | None = None) -> None:
    """Run every exhibit generator in dependency order.

    sl=None (the release path) runs the complete list, then the fatal battery.
    A slice (--slice A:B, for environments that cap process lifetimes) runs
    commands [A:B) of the same ordered list; the battery and FULL COMPLETE
    fire only when the slice reaches the end, so a chunked execution must
    still cover every index in order to earn the completion lines.
    """
    cmds = _cmds()
    lo = sl.start or 0 if sl else 0
    hi = (sl.stop if sl.stop is not None else len(cmds)) if sl else len(cmds)
    for c in cmds[lo:hi]:
        if c == 'WITNESS':
            witness(quick=False)
        else:
            run(c)
    if hi >= len(cmds):
        verify()
        print('FULL COMPLETE')


def clean_smoke() -> None:
    with tempfile.TemporaryDirectory(prefix='beliefrecords_quantv2_') as td:
        dst = Path(td) / 'package'
        shutil.copytree(
            ROOT, dst,
            ignore=shutil.ignore_patterns('cache', 'results', 'paper', '__pycache__', '*.pyc'),
        )
        for d in ['cache', 'results', 'paper/tables', 'paper/figures']:
            (dst / d).mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, PYTHONPATH=str(dst / 'src'))
        for cmd in [
            ['experiments/solve_equal_wealth.py', '--quick'],
            ['experiments/baseline_distribution.py', '--quick'],
            ['experiments/lstart_witness.py', '--quick'],
        ]:
            print('[clean-smoke]', *cmd, flush=True)
            subprocess.run([sys.executable, *cmd], cwd=dst, env=env, check=True)
    print('CLEAN SMOKE COMPLETE')


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'verify'
    sl = None
    if '--slice' in sys.argv:
        a, b = sys.argv[sys.argv.index('--slice') + 1].split(':')
        sl = slice(int(a) if a else 0, int(b) if b else None)
    modes = {
        'verify': verify,
        'witness': witness,
        'quick': quick,
        'full': full,
        'clean-smoke': clean_smoke,
    }
    if mode not in modes:
        raise SystemExit(f"unknown mode {mode!r}; choose one of {sorted(modes)}")
    modes[mode](sl) if mode == 'full' else modes[mode]()
