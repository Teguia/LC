from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class TruncatedParetoZ:
    z_min: float
    z_max: float
    gamma: float
    def _int(self,power:float)->float:
        q=power+1.0
        if abs(q)<1e-14:
            return math.log(self.z_max/self.z_min)
        return (self.z_max**q-self.z_min**q)/q
    @property
    def normalizer(self)->float:
        return 1.0/self._int(-self.gamma-1.0)
    def physical_moment(self,power:float)->float:
        return self.normalizer*self._int(power-self.gamma-1.0)
    def q_moment(self,power:float,alpha:float)->float:
        return self.physical_moment(power+alpha)/self.physical_moment(alpha)
    def sample_q(self,u:float,alpha:float)->float:
        u=min(max(float(u),0.0),1.0-np.finfo(float).eps)
        q=alpha-self.gamma
        if abs(q)<1e-14:
            return self.z_min*(self.z_max/self.z_min)**u
        a=self.z_min**q; b=self.z_max**q
        return (a+u*(b-a))**(1.0/q)


def marks_from_config(c:dict)->TruncatedParetoZ:
    s=c["physical"]["disaster_size"]
    if s["family"]!="truncated_pareto_z":
        raise ValueError("only truncated_pareto_z is implemented")
    return TruncatedParetoZ(float(s["z_min"]),float(s["z_max"]),float(s["gamma"]))
