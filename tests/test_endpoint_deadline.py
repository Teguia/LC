"""Fatal test: a deadline atom landing exactly at the pricing horizon is
processed (post-revision, right-continuous date-state convention)."""
import numpy as np, yaml, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from beliefrecords.factory import initial_state_from_weights
from beliefrecords.state import advance_to

def test_deadline_atom_at_horizon_is_processed():
    c=yaml.safe_load(open(ROOT/'configs/baseline_truth5_equalwealth.yaml'))
    import numpy as _np
    from beliefrecords.config import tolerance_grid
    eps,mass=tolerance_grid(c)
    w=_np.asarray(mass,float)/float(_np.sum(mass))
    s,rule,marks,meta=initial_state_from_weights(c,w,ROOT/'cache')
    j=0
    s.deadline[j]=s.public_time+1.0
    lam0=float(s.lam[j]); adopt0=float(s.adopt[j])
    advance_to(s, s.public_time+1.0, rule)
    moved=(float(s.adopt[j])!=adopt0) or (float(s.lam[j])!=lam0) or (float(s.deadline[j])>s.public_time+1e-9)
    assert moved, "the horizon-coincident deadline atom was skipped"

if __name__=='__main__':
    test_deadline_atom_at_horizon_is_processed()
    print("ENDPOINT TEST PASS: the horizon-coincident deadline atom is processed")
