"""Forward-transport demographic turnover for the binary stress block.

Semantics (the (J1) share-replacement rule, forward-intervention reading):
starting from a given date-t* state, the calm transport runs the existing
fixed-population machinery (selection + exact-criterion deadline crossings)
on du-steps; after each step, incumbent consumption shares are diluted by
e^{-Omega*du} and the displaced mass (1-e^{-Omega*du}) enters as newborns
with blank records adopted at the current date, held models split by the
newborn composition (fearful share p_new at lambda_hi, the rest at
lambda_lo), tolerances drawn from the maintained tolerance grid.

Verification gates: (i) conservation -- weights sum to one after every
step; (ii) the Omega->0 limit reproduces the fixed-population calm_curve;
(iii) the wedge is monotone decreasing in Omega at the declared state.
"""
from __future__ import annotations
import math
import numpy as np
from .state import PopulationState, advance_to
from .testing import ExactPoissonRuleTable


def _append_newborns(state: PopulationState, rule: ExactPoissonRuleTable,
                     mass: float, p_new: float,
                     eps_grid: np.ndarray, eps_mass: np.ndarray) -> None:
    lam_hi = float(np.max(state.menu)); lam_lo = float(np.min(state.menu))
    t = float(state.public_time)
    lams, ws = [], []
    for lam, share in ((lam_hi, p_new), (lam_lo, 1.0 - p_new)):
        if share <= 0.0:
            continue
        for e, m in zip(eps_grid, eps_mass):
            lams.append((lam, float(e))); ws.append(mass * share * float(m))
    n = len(ws)
    lam_arr = np.array([x[0] for x in lams]); eps_arr = np.array([x[1] for x in lams])
    dl = np.array([t + rule.deadline_age(float(l), float(e), 0, 0.0)
                   for l, e in zip(lam_arr, eps_arr)])
    state.lam = np.concatenate([state.lam, lam_arr])
    state.eps = np.concatenate([state.eps, eps_arr])
    state.weight = np.concatenate([state.weight, np.array(ws)])
    state.adopt = np.concatenate([state.adopt, np.full(n, t)])
    state.count = np.concatenate([state.count, np.zeros(n, dtype=state.count.dtype)])
    state.deadline = np.concatenate([state.deadline, dl])
    state.type_mass = np.concatenate([state.type_mass, np.array(ws)])
    state.type_mass = state.type_mass / state.type_mass.sum()
    if state.log_m is not None:
        state.log_m = np.concatenate([state.log_m, np.zeros(n)])


def calm_curve_turnover(state: PopulationState, rule: ExactPoissonRuleTable,
                        horizons: np.ndarray, omega: float, p_new: float,
                        eps_grid: np.ndarray, eps_mass: np.ndarray,
                        du: float = 0.5) -> np.ndarray:
    s = state.clone(); t0 = float(s.public_time)
    hs = np.asarray(horizons, float); hmax = float(hs.max())
    grid = np.arange(du, hmax + 1e-9, du)
    out = {0.0: s.kappa()}
    for g in grid:
        advance_to(s, t0 + float(g), rule, update_weights=True)
        if omega > 0.0:
            f = math.exp(-omega * du)
            s.weight = s.weight * f
            _append_newborns(s, rule, 1.0 - f, p_new, eps_grid, eps_mass)
            s.weight = s.weight / s.weight.sum()
        s.check()
        out[float(round(g, 10))] = s.kappa()
    return np.array([out[float(round(h, 10))] for h in hs])


def _append_mode_newborns(state: PopulationState, rule: ExactPoissonRuleTable,
                          mass: float, eps_grid: np.ndarray, eps_mass: np.ndarray) -> None:
    """Newborns adopt the current public posterior mode with blank records."""
    mode = float(state.destination(None)) if False else float(
        state.mode() if hasattr(state, 'mode') else state.menu[0])
    # the engine's mode accessor:
    from .prior import select_mode
    mode = float(select_mode(state.menu, state.prior, state.public_time,
                             state.public_count, None))
    t = float(state.public_time)
    n = len(eps_grid)
    dl = np.array([t + rule.deadline_age(mode, float(e), 0, 0.0) for e in eps_grid])
    state.lam = np.concatenate([state.lam, np.full(n, mode)])
    state.eps = np.concatenate([state.eps, np.asarray(eps_grid, float)])
    w = mass * np.asarray(eps_mass, float)
    state.weight = np.concatenate([state.weight, w])
    state.adopt = np.concatenate([state.adopt, np.full(n, t)])
    state.count = np.concatenate([state.count, np.zeros(n, dtype=state.count.dtype)])
    state.deadline = np.concatenate([state.deadline, dl])
    state.type_mass = np.concatenate([state.type_mass, w])
    state.type_mass = state.type_mass / state.type_mass.sum()
    if state.log_m is not None:
        state.log_m = np.concatenate([state.log_m, np.zeros(n)])


def run_path_turnover(initial: PopulationState, rule: ExactPoissonRuleTable,
                      horizon: float, seed: int, omega: float,
                      eps_grid: np.ndarray, eps_mass: np.ndarray,
                      du_path: float = 2.0):
    """A physical-rate disaster path with demographic turnover stepped at
    du_path; newborns adopt the current public mode with blank records.
    Returns (terminal state, disaster times)."""
    from .simulate import poisson_event_times
    rng = np.random.default_rng(seed)
    events = list(poisson_event_times(initial.lambda_star, horizon, rng))
    s = initial.clone(); t = 0.0; ev = 0
    from .state import disaster_jump
    while t < horizon - 1e-9:
        step_end = min(t + du_path, horizon)
        while ev < len(events) and events[ev] <= step_end + 1e-12:
            advance_to(s, float(events[ev]), rule, update_weights=True)
            disaster_jump(s, rule, update_weights=True)
            ev += 1
        advance_to(s, step_end, rule, update_weights=True)
        if omega > 0.0:
            f = math.exp(-omega * (step_end - t))
            s.weight = s.weight * f
            _append_mode_newborns(s, rule, 1.0 - f, eps_grid, eps_mass)
            s.weight = s.weight / s.weight.sum()
        s.check()
        t = step_end
    return s, np.array(events)
