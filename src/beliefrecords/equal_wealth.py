from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib, json
import numpy as np
from scipy.optimize import least_squares
from .marks import TruncatedParetoZ

@dataclass
class WealthSolution:
    eta: np.ndarray
    multipliers: np.ndarray
    initial_consumption_share_mass: np.ndarray
    budgets_train: np.ndarray
    budgets_validation: np.ndarray
    max_relative_gap_train: float
    max_relative_gap_validation: float
    tail_share_train: float
    solver_success: bool
    solver_message: str
    nfev: int
    max_validation_zscore: float
    def to_json(self)->dict:
        d=asdict(self)
        for k,v in list(d.items()):
            if isinstance(v,np.ndarray):d[k]=v.tolist()
        return d


def _trap_weights(times:np.ndarray)->np.ndarray:
    if len(times)<2:return np.ones_like(times)
    d=np.diff(times)
    if np.max(np.abs(d-d[0]))>1e-10:raise ValueError("budget time grid must be uniform")
    w=np.full(len(times),d[0]); w[0]*=.5; w[-1]*=.5; return w

class BudgetPanel:
    def __init__(self,times:np.ndarray,logm:np.ndarray,counts:np.ndarray,type_mass:np.ndarray,
                 alpha:float,delta:float,mu0:float,sigma:float,marks:TruncatedParetoZ):
        self.times=np.asarray(times,float); self.logm=np.asarray(logm,np.float32)
        self.counts=np.asarray(counts,int); self.pi=np.asarray(type_mass,float)
        self.alpha=float(alpha); self.delta=float(delta)
        c0=(1-alpha)*mu0-.5*alpha*(1-alpha)*sigma**2
        ez=marks.physical_moment(alpha-1.0)
        tw=_trap_weights(self.times)
        # Integrates out Brownian shocks and common disaster sizes exactly.
        self.discount=(tw[None,:]*np.exp((-delta+c0)*self.times)[None,:]
                       *ez**self.counts).astype(np.float64)
        self.b=np.exp(self.logm.astype(np.float64)/alpha)
    def path_budgets(self,eta:np.ndarray)->np.ndarray:
        eta=np.asarray(eta,float); q=np.exp(-eta/self.alpha)
        a=self.b*q[None,None,:]
        xi=np.einsum('pti,i->pt',a,self.pi,optimize=True)
        common=self.discount*xi**(self.alpha-1.0)
        return np.einsum('pt,pti->pi',common,a,optimize=True)
    def budgets(self,eta:np.ndarray,tail_years:float=10.0)->tuple[np.ndarray,float]:
        eta=np.asarray(eta,float); q=np.exp(-eta/self.alpha)
        a=self.b*q[None,None,:]
        xi=np.einsum('pti,i->pt',a,self.pi,optimize=True)
        common=self.discount*xi**(self.alpha-1.0)
        P=np.einsum('pt,pti->pi',common,a,optimize=True); B=P.mean(0)
        tail=self.times>=self.times[-1]-tail_years-1e-12
        Bt=np.einsum('pt,pti->i',common[:,tail],a[:,tail,:],optimize=True)/self.b.shape[0]
        tail_share=float(np.max(Bt/np.maximum(B,1e-300)))
        return B,tail_share


def solve_equal_wealth(train:BudgetPanel,validation:BudgetPanel,tol:float=1e-7,max_nfev:int=120)->WealthSolution:
    j=len(train.pi)
    def residual(eta:np.ndarray)->np.ndarray:
        B,_=train.budgets(eta)
        lb=np.log(B)
        centered=lb-np.dot(train.pi,lb)
        # One redundant budget equation is replaced by the multiplier-scale normalization.
        return np.r_[centered[:-1],np.dot(train.pi,eta)]
    sol=least_squares(residual,np.zeros(j),xtol=tol,ftol=tol,gtol=tol,max_nfev=max_nfev,
                      method='trf',x_scale='jac',verbose=0)
    eta=sol.x-np.dot(train.pi,sol.x)
    bt,tail=train.budgets(eta); bv,_=validation.budgets(eta)
    def gap(B): return float(np.max(np.abs(B/B.mean()-1.0)))
    pv=validation.path_budgets(eta); centered=pv-pv.mean(axis=1,keepdims=True)
    mean_c=centered.mean(0); se_c=centered.std(0,ddof=1)/np.sqrt(len(centered))
    maxz=float(np.max(np.abs(mean_c)/np.maximum(se_c,1e-300)))
    q=np.exp(-eta/train.alpha); init=train.pi*q; init/=init.sum()
    return WealthSolution(eta,np.exp(eta),init,bt,bv,gap(bt),gap(bv),tail,
                          bool(sol.success),str(sol.message),int(sol.nfev),maxz)


def save_solution(path:str|Path,solution:WealthSolution,metadata:dict)->None:
    out={"metadata":metadata,"solution":solution.to_json()}
    Path(path).write_text(json.dumps(out,indent=2),encoding='utf-8')
