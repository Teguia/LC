"""Fatal test: Definition 1's ORDERED lattice rule, on the actual Poisson
deviance. The rejection region at a scalar threshold is {D > r} ∪ B_r with
B_r a subset of the tied level determined by the lexicographic order
Gamma_m(k) = (D_m(k), dD/dm = 1-k/m, -k); it equals the closed set {D >= r}
away from lattice ties and differs from it exactly at straddling ties —
verified explicitly at the load-bearing 0/7 tie m* = 7/e."""
import numpy as np, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from beliefrecords.testing import exact_poisson_pvalue, exact_poisson_pvalue_inclusive, ExactPoissonRuleTable

def _dev(k, m):
    return m if k == 0 else k*math.log(k/m) - k + m

def test_ordered_rule_on_true_deviance():
    mism = 0
    for m in [1.2, 0.06*20, 0.03*33, 7/math.e, 2.9]:
        ns = np.arange(0, max(40, int(m*6)+15))
        pmf = np.array([math.exp(-m)*m**int(n)/math.factorial(int(n)) for n in ns])
        D = np.array([_dev(int(n), m) for n in ns])
        p = np.array([exact_poisson_pvalue(int(n), m) for n in ns])
        for eps in np.linspace(0.005, 0.5, 200):
            rej = p <= eps + 1e-15
            if not rej.any():
                continue
            r = D[rej].min()
            # ordered region {D > r} ∪ B_r, B_r = tied counts that are IN the tail
            region = (D > r + 1e-12) | ((np.abs(D-r) <= 1e-12) & rej)
            if not np.array_equal(rej, region): mism += 1
    assert mism == 0, f"{mism} mismatches against {{D>r}} ∪ B_r"

def test_tie_differs_from_unconditional_closed_set():
    m = 7/math.e
    p0, p7 = exact_poisson_pvalue(0, m), exact_poisson_pvalue(7, m)
    assert abs(p0 - 0.0811877640) < 1e-9
    assert abs(p7 - 0.0925331243) < 1e-9
    assert abs(exact_poisson_pvalue_inclusive(0, m) - 0.0925331243) < 1e-9
    eps = 0.09
    assert p0 <= eps and p7 > eps            # 0 rejects, 7 does not
    # unconditional closed set {D >= r} would include BOTH tying counts:
    assert abs(_dev(0, m) - _dev(7, m)) < 1e-12

def test_table_matches_direct_at_exact_tie():
    lam, eps = 0.06, 0.09
    tbl = ExactPoissonRuleTable(np.array([lam]), np.array([eps]),
                                age_step=0.5, max_age=120.0, cache_dir=None)
    tie_age = (7/math.e)/lam
    tbl.age = np.unique(np.r_[tbl.age, tie_age]); tbl.crossings = {}
    tbl._build()
    first = tbl.crossings[(0, 0, 0)][0]
    assert abs(first - tie_age) < 1e-9, f"table zero-count crossing {first} != tie {tie_age}"
    assert exact_poisson_pvalue(0, lam*first) <= eps
    assert exact_poisson_pvalue(0, lam*(first - 1e-6)) > eps
    # count 7 must NOT cross at the tie age
    c7 = tbl.crossings.get((0, 7, 0), np.array([]))
    assert not (len(c7) and abs(c7[0]-tie_age) < 1e-9), "count 7 wrongly rejects at the tie"

if __name__ == "__main__":
    test_ordered_rule_on_true_deviance(); test_tie_differs_from_unconditional_closed_set(); test_table_matches_direct_at_exact_tie()
    print("PASS critical-value ordered-lattice battery")
