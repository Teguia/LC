#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,math,sys
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from beliefrecords.config import load_yaml,tolerance_grid
from beliefrecords.factory import build_components
from beliefrecords.prior import gamma_discrete_prior
from beliefrecords.testing import exact_poisson_pvalue
from beliefrecords.marks import TruncatedParetoZ

FAIL=[]
def check(name,condition,detail=''):
    ok=bool(condition);print(('PASS' if ok else 'FAIL'),name,detail)
    if not ok:FAIL.append((name,detail))

def main():
    c=load_yaml(ROOT/'configs/baseline_truth5_equalwealth.yaml')
    menu=np.asarray(c['menu']['intensities'],float)
    prior,meta=gamma_discrete_prior(menu,4.0,.03,True)
    expected=np.array([0.05855881116186364,0.3130006104635191,0.39626919681295303,0.2025196954336961,0.02965168612796827])
    check('literature anchored prior weights',np.max(np.abs(prior-expected))<2e-12,str(prior))
    check('prior mean exactly 3 percent',abs(prior@menu-.03)<1e-14)
    eps,mass=tolerance_grid(c);check('tolerance masses sum to one',abs(mass.sum()-1)<1e-14)
    m=7/math.e
    p_ord=exact_poisson_pvalue(0,m)
    p_ord_expected=math.exp(-m)+float(__import__('scipy').stats.poisson.sf(7,m))
    check('ordered lattice p value at the 0/7 tie (theorem primitive)',abs(p_ord-p_ord_expected)<1e-12,f'{p_ord} {p_ord_expected}')
    from beliefrecords.testing import exact_poisson_pvalue_inclusive
    p_inc=exact_poisson_pvalue_inclusive(0,m)
    p_inc_expected=math.exp(-m)+float(__import__('scipy').stats.poisson.sf(6,m))
    check('inclusive auxiliary at the tie',abs(p_inc-p_inc_expected)<1e-12,f'{p_inc} {p_inc_expected}')
    eps=0.09
    check('ordered tie rule: zero count rejects at eps=.09',exact_poisson_pvalue(0,m)<=eps)
    check('ordered tie rule: count 7 does not reject at eps=.09',exact_poisson_pvalue(7,m)>eps)
    ok=all(abs(exact_poisson_pvalue(nn,2.0)-exact_poisson_pvalue_inclusive(nn,2.0))<1e-13 for nn in range(12))
    check('ordered equals inclusive off lattice ties',ok)
    # extreme-count domain (public contract: kmax must cover the observation)
    for (nn,mm,exp) in [(100,1.0,3.98128081895693695e-159),(100,20.0,3.48887866968964399e-37)]:
        v=exact_poisson_pvalue(nn,mm)
        check(f'extreme-count p-value positive and exact ({nn},{mm})', v>0 and abs(v-exp)/exp<1e-9, f'{v}')
    # sign contract: stored effect == 100*log(actual/reset), actual-minus-reset
    import pandas as _pd, numpy as _np
    _b=_pd.read_csv(ROOT/'results'/'baseline_summary_baseline_truth5_equalwealth.csv')
    _r=_b.iloc[0]
    _rec=100.0*_np.log(_r['calm_actual_12']/_r['calm_reset_12']) if 'calm_actual_12' in _b.columns else None
    if _rec is not None:
        check('sign contract: stored = 100*log(actual/reset)', abs(_rec-_r['calm_reset_effect_logpct_12'])<1e-9, f'{_rec} vs {_r["calm_reset_effect_logpct_12"]}')
    _defs=(ROOT/'results'/'result_definitions.json').read_text() if (ROOT/'results'/'result_definitions.json').exists() else open(ROOT/'experiments'/'make_paper_outputs.py').read()
    check('sign contract: registry states actual-over-reset', 'kappa_actual_no-disaster' in _defs and 'kappa_record-reset' in _defs)
    # sign contract v2: plotted data, axis label, and caption directions
    import json as _json
    _fs=open(ROOT/'experiments'/'make_figure_fwdslope.py').read()
    check('fwdslope axis label is actual-minus-reset', 'F^{Aged}-F^{Fresh}' in _fs and 'F^{Fresh}-F^{Aged}' not in _fs)
    _fd=_json.load(open(ROOT/'results'/'fig_fwdslope_data.json'))
    check('fwdslope plotted wedge negative in displayed state', _fd['wedge_12y']<0, str(_fd['wedge_12y']))
    _ff=open(ROOT/'experiments'/'make_figure_fwdfan.py').read()
    check('fwdfan computes actual-minus-reset', 'ca[-1]-cr[-1]' in _ff and 'cr[-1]-ca[-1]' not in _ff)
    _rt=open(ROOT/'experiments'/'_refined_tables.py').read()
    check('no reversed caption anywhere in refined tables', 'raises fear' not in _rt)
    _sr=open(ROOT/'experiments'/'make_stress_rows.py').read()
    check('stress rows: the named Fresh-premium object, formula stated', 'Fresh premium relative to Aged' in _sr and '(Fresh-Aged)/Aged' in _sr)


    marks=TruncatedParetoZ(1/0.9,math.exp(8),7.2)
    qmean=marks.q_moment(-1,1.0)
    check('Q mark law tilts by positive alpha',qmean<marks.physical_moment(-1),f'{qmean}')

    ew=json.loads((ROOT/'results/equal_wealth_baseline_truth5_equalwealth.json').read_text())['solution']
    check('equal wealth solver converged',ew['solver_success'])
    check('equal wealth training budgets',ew['max_relative_gap_train']<1e-5,str(ew['max_relative_gap_train']))
    check('equal wealth validation z score',ew['max_validation_zscore']<4.0,str(ew['max_validation_zscore']))
    check('budget truncation tail small',ew['tail_share_train']<.005,str(ew['tail_share_train']))


    da=json.loads((ROOT/'results/deadline_table_audit.json').read_text())
    check('far-future deadline table does not affect reported windows',da['n_violations_inside_forward_window']==0,str(da))
    check('observed record count inside exact table cap',da['maximum_observed_record_count']<=da['table_max_count'],str(da['maximum_observed_record_count']))

    b=pd.read_csv(ROOT/'results/baseline_summary_baseline_truth5_equalwealth.csv')
    x=b[(b.object=='calm_reset_effect_logpct')&(b.horizon==12)].iloc[0]
    check('baseline 12y mean absolute effect',abs(x.mean_abs-3.4988685959839176)<1e-8,str(x.mean_abs))
    states=pd.read_csv(ROOT/'results/baseline_states_baseline_truth5_equalwealth.csv')
    active=(states.calm_reset_effect_logpct_12.abs()>1e-8).mean()
    check('baseline active state share',abs(active-0.47708333333333336)<1e-12,str(active))
    active1=(states.calm_reset_effect_logpct_1.abs()>1e-8).mean()
    check('baseline 1y active share (post endpoint fix)',abs(active1-0.03333333333333333)<1e-12,str(active1))
    m1=states.calm_reset_effect_logpct_1.abs().mean()
    check('baseline 1y mean absolute effect (post endpoint fix)',abs(m1-0.0835406268786494)<1e-8,str(m1))

    mg=pd.read_csv(ROOT/'results/menu_grid_summary.csv');m12=mg[mg.horizon==12].set_index('menu_name')
    check('coarse menu stress exceeds baseline',m12.loc['legacy2_equalwealth','mean_abs']>m12.loc['baseline_truth5_equalwealth','mean_abs'])
    check('dense menu lowers mean absolute effect',m12.loc['dense9_equalwealth','mean_abs']<m12.loc['baseline_truth5_equalwealth','mean_abs'])

    ag=pd.read_csv(ROOT/'results/allocation_grid.csv');a12=ag[ag.horizon==12].set_index('allocation')
    check('equal wealth and equal Pareto robustness',abs(a12.loc['equal_initial_tree_wealth','mean_abs']-a12.loc['equal_pareto_weights','mean_abs'])<.02)

    rg=pd.read_csv(ROOT/'results/model_internal_regressions.csv').set_index('target')
    check('records add little to level',rg.loc['log_level_12','incremental_r2']<.01)
    check('records add to 1-3 slope',rg.loc['log_slope_1_3','incremental_r2']>.10)
    check('records add to 3-5 slope',rg.loc['log_slope_3_5','incremental_r2']>.10)

    spec=json.loads((ROOT/'results/traded_witness_spec.json').read_text())
    check('witness binary menu documented',spec['menu_intensities_ordered_low_high']==[0.01,0.06],str(spec['menu_intensities_ordered_low_high']))
    check('witness tolerance grid documented',len(spec['tolerances'])==8 and abs(spec['tolerances'][0]-.083)<1e-14 and abs(spec['tolerances'][-1]-.091)<1e-14,str(spec['tolerances']))
    check('witness comparison shares documented',np.max(np.abs(np.asarray(spec['comparison_consumption_share_masses'])-.125))<1e-14,str(spec['comparison_consumption_share_masses']))
    check('witness histories documented',spec['center_history_A_events']==[.1,.5] and spec['center_history_B_events']==[2.0,5.5],str((spec['center_history_A_events'],spec['center_history_B_events'])))
    check('witness surrender destinations documented',spec['calm_destination_at_early_deadline']==.01 and spec['calm_destination_at_late_deadline']==.01,str((spec['calm_destination_at_early_deadline'],spec['calm_destination_at_late_deadline'])))
    check('witness positive probability cylinders',spec['support_cylinders']['A_probability_exactly_one_in_each_and_none_else_before_t0']>0 and spec['support_cylinders']['B_probability_exactly_one_in_each_and_none_else_before_t0']>0)

    tr=pd.read_csv(ROOT/'results/traded_benchmark.csv').set_index('claim')
    check('1y and 3y options pathwise equal',np.max(np.abs(tr.loc[['put_1y_k90','put_1y_k80','put_3y_k90','put_3y_k80'],'max_pathwise_abs_difference']))<1e-12)
    check('5y put separation: CI excludes zero',tr.loc['put_5y_k90','ci95_lo_bp']>0)
    check('3-12 forward separation: CI excludes zero',tr.loc['fwd_3_12_k90','ci95_lo_bp']>0)

    reg=json.loads((ROOT/'results/result_registry.json').read_text())
    check('result definitions present','calm_reset_effect_logpct_h' in reg['definitions'])
    for rel,h in reg['files'].items():
        pth=ROOT/rel
        if not pth.exists():FAIL.append(('registry file exists',rel));continue
        got=hashlib.sha256(pth.read_bytes()).hexdigest()
        if got!=h:FAIL.append(('registry hash',rel))
    check('result registry hashes',not any(x[0].startswith('registry') for x in FAIL))
    if FAIL:
        print(json.dumps(FAIL,indent=2));raise SystemExit(1)
    print(f'ALL TESTS PASS ({30} groups)')
if __name__=='__main__':main()
