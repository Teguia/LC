from __future__ import annotations
from pathlib import Path
import json, numpy as np
from .config import tolerance_grid
from .prior import gamma_discrete_prior, select_mode
from .marks import marks_from_config
from .testing import ExactPoissonRuleTable
from .state import initialize_state, PopulationState


def build_components(c:dict,cache_dir:str|Path):
    menu=np.asarray(c['menu']['intensities'],float)
    ps=c['public_prior']
    prior,pmeta=gamma_discrete_prior(menu,float(ps['shape']),float(ps['target_mean']),
                                      bool(ps.get('preserve_mean',True)))
    eps,mass=tolerance_grid(c)
    ts=c['testing']
    rule=ExactPoissonRuleTable(menu,eps,float(ts['age_step']),float(ts['max_age']),
                               int(ts['max_count']),cache_dir)
    marks=marks_from_config(c)
    alpha=float(c['preferences']['risk_aversion']); lstar=float(c['physical']['intensity'])
    initial_model=select_mode(menu,prior,0.0,0,None)
    meta={'menu':menu.tolist(),'prior':prior.tolist(),'prior_meta':pmeta,
          'eps':eps.tolist(),'type_mass':mass.tolist(),'initial_model':initial_model,
          'rule_key':rule.key}
    return menu,prior,eps,mass,rule,marks,meta


def initial_state_from_weights(c:dict,weights:np.ndarray,cache_dir:str|Path,
                               include_log_m:bool=False):
    menu,prior,eps,mass,rule,marks,meta=build_components(c,cache_dir)
    state=initialize_state(menu,prior,float(c['preferences']['risk_aversion']),
                           float(c['physical']['intensity']),eps,mass,weights,rule,
                           meta['initial_model'],include_log_m)
    return state,rule,marks,meta
