from __future__ import annotations
from dataclasses import dataclass
import copy, math
import numpy as np
from .prior import select_mode, posterior_probabilities
from .testing import ExactPoissonRuleTable

@dataclass
class PopulationState:
    menu: np.ndarray
    prior: np.ndarray
    alpha: float
    lambda_star: float
    eps: np.ndarray
    type_mass: np.ndarray
    lam: np.ndarray
    weight: np.ndarray
    adopt: np.ndarray
    count: np.ndarray
    deadline: np.ndarray
    public_time: float=0.0
    public_count: int=0
    log_m: np.ndarray|None=None

    def clone(self)->"PopulationState": return copy.deepcopy(self)
    def check(self)->None:
        n=len(self.eps)
        for x in [self.type_mass,self.lam,self.weight,self.adopt,self.count,self.deadline]:
            if len(x)!=n: raise AssertionError("state-array length mismatch")
        if self.log_m is not None and len(self.log_m)!=n: raise AssertionError("log-M length mismatch")
        if np.min(self.weight)<-1e-13: raise AssertionError("negative consumption-share mass")
        if abs(float(self.weight.sum())-1)>1e-10: raise AssertionError("consumption-share masses do not sum to one")
        if abs(float(self.type_mass.sum())-1)>1e-12: raise AssertionError("type masses do not sum to one")
        if np.any(self.deadline<self.adopt-1e-9): raise AssertionError("deadline before adoption")
        if not np.all(np.isin(np.round(self.lam,12),np.round(self.menu,12))): raise AssertionError("model outside menu")
    def normalize(self)->None:
        self.weight=np.maximum(self.weight,0); self.weight/=self.weight.sum()
    def held_shares(self)->np.ndarray:
        return np.array([self.weight[np.isclose(self.lam,x,atol=1e-13,rtol=0)].sum() for x in self.menu])
    def mean_lambda(self)->float: return float(self.weight@self.lam)
    def posterior(self)->np.ndarray:
        return posterior_probabilities(self.menu,self.prior,self.public_time,self.public_count)
    def destination(self,incumbent:float)->float:
        return select_mode(self.menu,self.prior,self.public_time,self.public_count,incumbent)
    def kappa(self)->float:
        g=float(np.sum(self.weight*(self.lam/self.lambda_star)**(1.0/self.alpha)))
        return g**self.alpha
    def record_features(self,horizons=(1.,3.,5.,12.))->dict[str,float]:
        left=np.maximum(self.deadline-self.public_time,0.0)
        out={}
        lo=0.0
        for h in horizons:
            out[f"deadline_mass_{lo:g}_{h:g}"]=float(self.weight[(left>lo-1e-12)&(left<=h+1e-12)].sum())
            lo=float(h)
        out["mean_deadline_distance"]=float(self.weight@np.minimum(left,1000.0))
        out["min_deadline_distance"]=float(left.min())
        out["mean_record_age"]=float(self.weight@(self.public_time-self.adopt))
        return out


def initialize_state(menu:np.ndarray,prior:np.ndarray,alpha:float,lstar:float,
                     eps:np.ndarray,type_mass:np.ndarray,initial_weights:np.ndarray,
                     rule:ExactPoissonRuleTable,initial_model:float|None=None,
                     include_log_m:bool=False)->PopulationState:
    if initial_model is None:
        initial_model=select_mode(menu,prior,0.0,0,None)
    n=len(eps); lam=np.full(n,float(initial_model))
    deadline=np.array([rule.deadline_age(float(initial_model),float(e),0,0.0) for e in eps])
    s=PopulationState(np.asarray(menu,float),np.asarray(prior,float),float(alpha),float(lstar),
                      np.asarray(eps,float),np.asarray(type_mass,float),lam,
                      np.asarray(initial_weights,float).copy(),np.zeros(n),np.zeros(n,dtype=int),deadline,
                      0.0,0,np.zeros(n) if include_log_m else None)
    s.normalize(); s.check(); return s


def _advance_continuous(state:PopulationState,dt:float,update_weights:bool=True)->None:
    if dt<0:raise ValueError("negative time increment")
    if dt==0:return
    if state.log_m is not None:
        state.log_m += -(state.lam-state.lambda_star)*dt
    if update_weights:
        state.weight *= np.exp(-state.lam*dt/state.alpha)
        state.normalize()
    state.public_time += dt


def process_deadline_hits(state:PopulationState,rule:ExactPoissonRuleTable)->int:
    hit=state.deadline<=state.public_time+1e-9
    if not hit.any(): return 0
    idx=np.flatnonzero(hit)
    for j in idx:
        old=float(state.lam[j])
        dest=state.destination(old)
        state.lam[j]=dest; state.adopt[j]=state.public_time; state.count[j]=0
        state.deadline[j]=state.public_time+rule.deadline_age(dest,float(state.eps[j]),0,0.0)
    state.check(); return int(hit.sum())


def advance_to(state:PopulationState,target:float,rule:ExactPoissonRuleTable,
               update_weights:bool=True)->None:
    target=float(target)
    if target<state.public_time-1e-10:raise ValueError("cannot run state backward")
    while state.public_time<target-1e-11:
        future=state.deadline[state.deadline>state.public_time+1e-10]
        nd=float(future.min()) if future.size else math.inf
        stop=min(target,nd)
        _advance_continuous(state,stop-state.public_time,update_weights)
        # Process a deadline atom landing exactly at the pricing horizon:
        # the date-state convention is post-revision (right-continuous).
        at_deadline = math.isfinite(nd) and nd <= target + 1e-11 and stop >= nd - 1e-11
        if at_deadline:
            process_deadline_hits(state, rule)
        if stop >= target - 1e-11:
            break
    state.check()


def disaster_jump(state:PopulationState,rule:ExactPoissonRuleTable,update_weights:bool=True)->np.ndarray:
    # The pre-jump held model prices this event.
    pre_lam=state.lam.copy()
    if state.log_m is not None:
        state.log_m += np.log(pre_lam/state.lambda_star)
    if update_weights:
        state.weight *= (pre_lam/state.lambda_star)**(1.0/state.alpha)
        state.normalize()
    state.public_count += 1
    age=np.maximum(state.public_time-state.adopt,1e-12)
    new_count=state.count+1
    reject=np.array([rule.pvalue(int(n),float(lam),float(a))<=float(ep)+1e-14
                     for n,lam,a,ep in zip(new_count,pre_lam,age,state.eps)],dtype=bool)
    for j in range(len(state.eps)):
        if reject[j]:
            dest=state.destination(float(pre_lam[j]))
            state.lam[j]=dest; state.adopt[j]=state.public_time; state.count[j]=0
        else:
            state.count[j]=new_count[j]
        current_age=max(state.public_time-state.adopt[j],0.0)
        state.deadline[j]=state.adopt[j]+rule.deadline_age(float(state.lam[j]),float(state.eps[j]),
                                                           int(state.count[j]),current_age)
    state.check(); return reject


def reset_records(state:PopulationState,rule:ExactPoissonRuleTable)->PopulationState:
    out=state.clone(); out.adopt[:]=out.public_time; out.count[:]=0
    out.deadline=np.array([out.public_time+rule.deadline_age(float(l),float(e),0,0.0)
                           for l,e in zip(out.lam,out.eps)])
    out.check(); return out
