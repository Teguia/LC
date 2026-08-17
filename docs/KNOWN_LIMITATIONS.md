# Known limitations and scope

1. **The menu is literature anchored, not estimated.** The values discipline support and interpretation; no dataset identifies investors' literal candidate set.
2. **The main state-distribution exercise is calm conditional.** It measures the primitive record channel cleanly but is not an ordinary index-option price.
3. **The record reset is an intervention.** It is deliberately off support and should not be called a second equilibrium history.
4. **Q-forward results are selected-state validation.** The package does not claim that the eight selected states form a population distribution.
5. **Equal-wealth budgets are solved by Monte Carlo on a finite horizon.** The baseline runs to 120 years; the final ten years contribute about 0.11 percent of the largest budget. The independent validation discrepancy is reported rather than hidden.
6. **Menu-specific wealth solves use cheaper panels.** The equal-Pareto menu grid is included as a low-noise independent robustness check and produces nearly identical menu patterns.
7. **No stationary distribution is claimed.** States are sampled at fixed dates along finite physical histories.
8. **The traded benchmark is log utility and binary.** It is a transparent theorem/stress application, not the realistic-menu CRRA magnitude.
9. **No full-CRRA European-option fiber is claimed.** The former count-layer result is withdrawn and is not included in this package.
10. **Far-future deadline crossings are table-censored.** The exact rule table extends to age 250. Calls with no remaining tabulated crossing are coded as effectively infinite. `deadline_table_audit.json` verifies that every such atom is currently accepted, remains inside the table count cap, and has no crossing inside the longest reported 12-year forward window.
11. **The empirical spanning problem remains.** Model-internal cross-fitting observes the complete simulated held-belief state; an empirical option panel may not.
