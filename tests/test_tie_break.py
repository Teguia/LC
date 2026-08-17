"""Fatal test: at an exact posterior tie, heterogeneous incumbents must map to
the COMMON lexicographic destination (the smallest-intensity maximizer)."""
import numpy as np
from beliefrecords.prior import select_mode, log_posterior

def test_heterogeneous_incumbents_common_destination():
    menu = np.array([0.017, 0.030])
    # engineer an exact two-point tie: prior chosen so log-posteriors match at (t, n)
    t, n = 10.0, 0
    lp0 = -menu * t  # zero-count log-likelihoods up to constants
    prior = np.exp(-(lp0 - lp0.max()))
    prior = prior / prior.sum()
    lp = log_posterior(menu, prior, t, n)
    assert abs(lp[0] - lp[1]) < 1e-12, "the constructed tie must be exact"
    d_low  = select_mode(menu, prior, t, n, incumbent=0.017)
    d_high = select_mode(menu, prior, t, n, incumbent=0.030)
    d_none = select_mode(menu, prior, t, n, incumbent=None)
    assert d_low == d_high == d_none == 0.017, (d_low, d_high, d_none)

if __name__ == '__main__':
    test_heterogeneous_incumbents_common_destination()
    print("TIE TEST PASS: common lexicographic destination under heterogeneous incumbents")
