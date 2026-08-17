from __future__ import annotations
import hashlib, json, math, pickle
from pathlib import Path
import numpy as np
from scipy.stats import poisson


def exact_poisson_pvalue(count:int, mean:float)->float:
    """ORDERED lattice p-value (the manuscript's primitive, Definition 1):
    counts ranked lexicographically by Gamma_m(k)=(D_m(k), d/dm D_m(k), -k);
    the tail is every count ranked at least as extreme as the observation.
    Off lattice ties this equals the inclusive deviance tail."""
    if mean<=0:
        return 1.0 if int(count)==0 else 0.0
    n=int(count); m=mean
    Dn = m if n==0 else n*math.log(n/m)-n+m
    dDn = 1.0 - n/m
    kmax=max(70,int(poisson.ppf(1-1e-14,m))+12,n+int(12*math.sqrt(max(n,1)))+30)
    k=np.arange(kmax+1,dtype=float)
    with np.errstate(divide="ignore",invalid="ignore"):
        D=np.where(k==0,m,k*np.log(k/m)-k+m)
    dD=1.0-k/m
    TOL=1e-12
    strict = D > Dn + TOL
    tie    = np.abs(D-Dn)<=TOL
    tie_in = tie & ((dD > dDn + TOL) | ((np.abs(dD-dDn)<=TOL) & (-k >= -n)))
    take = strict | tie_in
    val=float(poisson.pmf(k[take],m).sum())
    if take[-1]: val+=float(poisson.sf(kmax,m))
    return min(1.0,max(0.0,val))


def exact_poisson_pvalue_inclusive(count:int, mean:float)->float:
    """Inclusive deviance tail P(D>=D(obs)) -- the auxiliary object; differs
    from the ordered primitive only at the finitely many lattice ties."""
    if mean<=0:
        return 1.0 if int(count)==0 else 0.0
    n=int(count)
    obs=mean if n==0 else n*math.log(n/mean)-n+mean
    kmax=max(70,int(poisson.ppf(1-1e-14,mean))+12,n+int(12*math.sqrt(max(n,1)))+30)
    k=np.arange(kmax+1,dtype=float)
    with np.errstate(divide="ignore",invalid="ignore"):
        dev=np.where(k==0,mean,k*np.log(k/mean)-k+mean)
    take=dev>=obs-1e-12
    val=float(poisson.pmf(k[take],mean).sum())
    if take[-1]: val+=float(poisson.sf(kmax,mean))
    return min(1.0,max(0.0,val))


class ExactPoissonRuleTable:
    ALGORITHM_VERSION = "exact-deviance-v3-ordered-lattice"
    def __init__(self, menu:np.ndarray, eps_grid:np.ndarray, age_step:float=.02,
                 max_age:float=250.0,max_count:int=24,cache_dir:str|Path|None=None):
        self.menu=np.asarray(menu,float); self.eps=np.asarray(eps_grid,float)
        self.age_step=float(age_step); self.max_age=float(max_age); self.max_count=int(max_count)
        self.age=np.arange(self.age_step,self.max_age+.5*self.age_step,self.age_step)
        self.crossings:dict[tuple[int,int,int],np.ndarray]={}
        self.fallbacks=0
        payload=json.dumps({"algorithm_version":self.ALGORITHM_VERSION,"menu":self.menu.tolist(),"eps":self.eps.tolist(),"age_step":self.age_step,
                            "max_age":self.max_age,"max_count":self.max_count},sort_keys=True)
        self.key=hashlib.sha256(payload.encode()).hexdigest()[:16]
        path=None
        if cache_dir is not None:
            path=Path(cache_dir)/f"exact_rule_{self.key}.pkl"
            path.parent.mkdir(parents=True,exist_ok=True)
        if path is not None and path.exists():
            obj=pickle.loads(path.read_bytes())
            self.crossings=obj["crossings"]
        else:
            self._build()
            if path is not None:
                path.write_bytes(pickle.dumps({"crossings":self.crossings},protocol=pickle.HIGHEST_PROTOCOL))

    def _build(self)->None:
        for li,lam in enumerate(self.menu):
            means=lam*self.age
            kmax=int(max(80,means.max()+12*math.sqrt(means.max())+30))
            k=np.arange(kmax+1,dtype=float)
            with np.errstate(divide="ignore",invalid="ignore"):
                klogk=np.where(k==0,0.0,k*np.log(np.maximum(k,1.0)))
            dev=(klogk[None,:]-k[None,:]*np.log(means)[:,None]-k[None,:]+means[:,None])
            dev[:,0]=means
            pm=poisson.pmf(k[None,:],means[:,None]); rem=poisson.sf(kmax,means)
            for n in range(self.max_count+1):
                obs=dev[:,min(n,kmax)]
                TOL=1e-12
                strict=dev>obs[:,None]+TOL
                tie=np.abs(dev-obs[:,None])<=TOL
                # ordered lattice rule (Definition 1): among deviance ties the
                # right-age germ dD=1-k/m ranks smaller counts as more extreme,
                # so a tying k enters the tail iff k<=n.
                take=strict|(tie&(k[None,:]<=n))
                pval=np.where(take,pm,0.0).sum(1)+rem
                for ei,ep in enumerate(self.eps):
                    reject=pval<=ep+1e-15
                    starts=np.flatnonzero(np.diff(reject.astype(np.int8))==1)+1
                    if reject[0]: starts=np.r_[0,starts]
                    self.crossings[(li,n,ei)]=self.age[starts]

    def _li(self,lam:float)->int:
        j=int(np.argmin(np.abs(self.menu-float(lam))))
        if abs(self.menu[j]-lam)>1e-12: raise ValueError(f"lambda {lam} not in menu")
        return j
    def _ei(self,eps:float)->int:
        j=int(np.argmin(np.abs(self.eps-float(eps))))
        if abs(self.eps[j]-eps)>1e-10: raise ValueError(f"epsilon {eps} not on type grid")
        return j
    def deadline_age(self,lam:float,eps:float,count:int,current_age:float)->float:
        n=int(count)
        if n>self.max_count:
            # Rare fallback: scan directly on the same age grid.
            vals=np.array([exact_poisson_pvalue(n,lam*a) for a in self.age])
            starts=np.flatnonzero((vals<=eps+1e-15)&(self.age>=current_age-1e-10))
            if starts.size:return float(self.age[starts[0]])
            self.fallbacks+=1; return 1e12
        cr=self.crossings[(self._li(lam),n,self._ei(eps))]
        later=cr[cr>current_age+1e-10]
        if later.size:return float(later[0])
        self.fallbacks+=1; return 1e12
    def pvalue(self,count:int,lam:float,age:float)->float:
        return exact_poisson_pvalue(int(count),float(lam)*max(float(age),0.0))
