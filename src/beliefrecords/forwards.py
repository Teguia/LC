from __future__ import annotations
import math
import numpy as np
from .state import PopulationState, advance_to, disaster_jump
from .testing import ExactPoissonRuleTable
from .marks import TruncatedParetoZ


def fear_intensity(state:PopulationState,marks:TruncatedParetoZ)->float:
    return state.lambda_star*marks.physical_moment(state.alpha)*state.kappa()


def q_intensity_bound(state:PopulationState,marks:TruncatedParetoZ)->float:
    # A power mean never exceeds the largest menu intensity.
    return marks.physical_moment(state.alpha)*float(np.max(state.menu))


def calm_curve(state:PopulationState,rule:ExactPoissonRuleTable,horizons:np.ndarray)->np.ndarray:
    s=state.clone(); t0=s.public_time; out=[]
    for h in np.asarray(horizons,float):
        advance_to(s,t0+float(h),rule,update_weights=True)
        out.append(s.kappa())
    return np.asarray(out)


def q_forward_path(initial:PopulationState,rule:ExactPoissonRuleTable,marks:TruncatedParetoZ,
                   horizons:np.ndarray,seed:int)->np.ndarray:
    h=np.asarray(horizons,float); state=initial.clone(); t0=state.public_time
    rng=np.random.default_rng(seed); ubar=q_intensity_bound(state,marks)
    candidate=state.public_time+float(rng.exponential(1.0/ubar)); out=[]
    for x in h:
        target=t0+float(x)
        while candidate<=target+1e-12:
            advance_to(state,candidate,rule,update_weights=True)
            if float(rng.random())<=fear_intensity(state,marks)/ubar:
                disaster_jump(state,rule,update_weights=True)
            candidate=state.public_time+float(rng.exponential(1.0/ubar))
        advance_to(state,target,rule,update_weights=True)
        out.append(fear_intensity(state,marks))
    return np.asarray(out)


def paired_q_forwards(a:PopulationState,b:PopulationState,rule:ExactPoissonRuleTable,
                      marks:TruncatedParetoZ,horizons:np.ndarray,n_paths:int,seed:int)->dict:
    """Common-random-number Q estimates for a state pair.

    A common dominating candidate process and common uniforms are used. Candidate
    events can be accepted in one state and rejected in the other after the states
    diverge; this is a valid coupling and sharply reduces variance near the origin.
    """
    hs=np.asarray(horizons,float); na=len(hs)
    va=np.empty((n_paths,na)); vb=np.empty((n_paths,na))
    ubar=max(q_intensity_bound(a,marks),q_intensity_bound(b,marks))
    for p in range(n_paths):
        sa=a.clone(); sb=b.clone(); t0=a.public_time
        if abs(sb.public_time-t0)>1e-10:raise ValueError("pair dates differ")
        rng=np.random.default_rng(seed+1_000_003*p)
        cand=t0+float(rng.exponential(1.0/ubar))
        for k,h in enumerate(hs):
            target=t0+float(h)
            while cand<=target+1e-12:
                advance_to(sa,cand,rule,True); advance_to(sb,cand,rule,True)
                u=float(rng.random())
                if u<=fear_intensity(sa,marks)/ubar: disaster_jump(sa,rule,True)
                if u<=fear_intensity(sb,marks)/ubar: disaster_jump(sb,rule,True)
                cand=cand+float(rng.exponential(1.0/ubar))
            advance_to(sa,target,rule,True); advance_to(sb,target,rule,True)
            va[p,k]=fear_intensity(sa,marks); vb[p,k]=fear_intensity(sb,marks)
    diff=va-vb
    mean_a=va.mean(0); mean_b=vb.mean(0); mean_d=diff.mean(0)
    se_d=diff.std(0,ddof=1)/math.sqrt(n_paths)
    return {"mean_a":mean_a,"mean_b":mean_b,"mean_diff":mean_d,"se_diff":se_d,
            "raw_a":va,"raw_b":vb}
