from __future__ import annotations
import math
import numpy as np
from scipy.optimize import brentq
from scipy.stats import gamma as gamma_dist


def voronoi_boundaries(menu: np.ndarray) -> np.ndarray:
    menu = np.asarray(menu,float)
    return np.r_[0.0, 0.5*(menu[:-1]+menu[1:]), np.inf]


def gamma_discrete_prior(menu: np.ndarray, shape: float, target_mean: float,
                         preserve_mean: bool=True) -> tuple[np.ndarray, dict]:
    menu=np.asarray(menu,float)
    rate=shape/target_mean
    scale=1.0/rate
    bounds=voronoi_boundaries(menu)
    cdf=gamma_dist.cdf(bounds, a=shape, scale=scale)
    raw=np.diff(cdf)
    raw=np.maximum(raw,1e-300); raw/=raw.sum()
    eta=0.0
    if preserve_mean:
        minm,maxm=float(menu.min()),float(menu.max())
        if not (minm-1e-15 <= target_mean <= maxm+1e-15):
            raise ValueError("target mean outside menu hull")
        def tilted_mean(x:float)->float:
            z=np.log(raw)+x*menu
            z-=z.max(); p=np.exp(z); p/=p.sum()
            return float(p@menu)
        if abs(tilted_mean(0)-target_mean)>1e-14:
            eta=brentq(lambda x: tilted_mean(x)-target_mean,-1e6,1e6)
    z=np.log(raw)+eta*menu
    z-=z.max(); p=np.exp(z); p/=p.sum()
    meta={"shape":shape,"rate":rate,"target_mean":target_mean,
          "raw_weights":raw.tolist(),"tilt_eta":eta,
          "mean":float(p@menu),"boundaries":bounds.tolist()}
    return p,meta


def log_posterior(menu: np.ndarray, prior: np.ndarray, time: float, count: int) -> np.ndarray:
    menu=np.asarray(menu,float); prior=np.asarray(prior,float)
    return np.log(prior)+int(count)*np.log(menu)-menu*float(time)


def posterior_probabilities(menu: np.ndarray, prior: np.ndarray, time:float, count:int)->np.ndarray:
    z=log_posterior(menu,prior,time,count); z-=z.max(); p=np.exp(z); return p/p.sum()


def select_mode(menu: np.ndarray, prior: np.ndarray, time: float, count: int,
                incumbent: float | None=None, tol: float=1e-12) -> float:
    """Fixed lexicographic tie-break, independent of the incumbent: the mode is
    the smallest-intensity posterior maximizer (menu assumed sorted ascending;
    if not, the minimum menu value among maximizers is returned). The incumbent
    argument is retained for signature compatibility and is ignored, matching
    the paper's Definition 1 and the common-destination arguments."""
    menu=np.asarray(menu,float)
    lp=log_posterior(menu,prior,time,count)
    mx=float(lp.max()); idx=np.flatnonzero(lp>=mx-tol)
    return float(menu[idx].min())
