from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .state import PopulationState, advance_to, disaster_jump
from .testing import ExactPoissonRuleTable


def poisson_event_times(rate:float,horizon:float,rng:np.random.Generator)->np.ndarray:
    t=0.0; out=[]
    while True:
        t+=float(rng.exponential(1.0/rate))
        if t>horizon:break
        out.append(t)
    return np.asarray(out,float)


def run_physical_path(initial:PopulationState,rule:ExactPoissonRuleTable,horizon:float,
                      seed:int,observation_times:np.ndarray|None=None,
                      update_weights:bool=True)->list[PopulationState]:
    rng=np.random.default_rng(seed)
    events=poisson_event_times(initial.lambda_star,horizon,rng)
    obs=np.sort(np.asarray(observation_times if observation_times is not None else [horizon],float))
    if obs[-1]>horizon+1e-12:raise ValueError("observation after horizon")
    state=initial.clone(); snapshots=[]; ie=0
    for target in obs:
        while ie<len(events) and events[ie]<=target+1e-12:
            advance_to(state,float(events[ie]),rule,update_weights)
            disaster_jump(state,rule,update_weights); ie+=1
        advance_to(state,float(target),rule,update_weights)
        snapshots.append(state.clone())
    return snapshots


def simulate_logm_panel(initial:PopulationState,rule:ExactPoissonRuleTable,horizon:float,dt:float,
                        n_paths:int,seed:int)->tuple[np.ndarray,np.ndarray,np.ndarray]:
    """Public-history panel for the equal-wealth budget solve.

    Held-model paths and subjective densities do not depend on Pareto weights, so
    this panel can be reused throughout the nonlinear multiplier solve.
    """
    times=np.arange(0.0,horizon+0.5*dt,dt)
    logm=np.empty((n_paths,len(times),len(initial.eps)),dtype=np.float32)
    counts=np.empty((n_paths,len(times)),dtype=np.int16)
    for p in range(n_paths):
        s=initial.clone(); s.log_m=np.zeros(len(s.eps)); s.weight=s.type_mass.copy(); s.normalize()
        rng=np.random.default_rng(seed+1_000_003*p)
        events=poisson_event_times(s.lambda_star,horizon,rng); ie=0
        for k,target in enumerate(times):
            while ie<len(events) and events[ie]<=target+1e-12:
                advance_to(s,float(events[ie]),rule,update_weights=False)
                disaster_jump(s,rule,update_weights=False); ie+=1
            advance_to(s,float(target),rule,update_weights=False)
            logm[p,k]=s.log_m.astype(np.float32); counts[p,k]=s.public_count
    return times,logm,counts
