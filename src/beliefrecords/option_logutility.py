from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import math
import copy
import yaml
import numpy as np
from scipy.stats import norm, poisson

from .state import PopulationState, disaster_jump
from .testing import ExactPoissonRuleTable, exact_poisson_pvalue
from .marks import TruncatedParetoZ
from .prior import posterior_probabilities, select_mode


@dataclass(frozen=True)
class ReachableOptionCalibration:
    """Complete, externally configurable specification of the traded witness.

    The witness is a separate log-utility theorem/stress benchmark.  It is not
    the five-model CRRA baseline.  All times are measured from the common
    calendar origin, and menu/prior arrays are ordered (low, high).
    """

    lambda_lo: float = .01
    lambda_hi: float = .06
    lambda_star: float = .03
    delta: float = .03
    mu0: float = .025
    sigma: float = .02
    eps_lo: float = .083
    eps_hi: float = .091
    n_types: int = 8
    event_A: tuple[float, float] = (.1, .5)
    event_B: tuple[float, float] = (5.0, 5.5)
    cylinder_half_width_A: float = .01
    cylinder_half_width_B: float = .01
    early_distance: float = 4.0
    z_min: float = 1 / .9
    z_max: float = math.exp(8)
    gamma: float = 7.2
    production_paths: int = 10_000
    quick_paths: int = 2_000
    base_seed: int = 20_260_806
    seed_stride: int = 1_000_003
    strikes: tuple[float, float] = (.9, .8)
    maturities: tuple[float, float, float, float] = (1., 3., 5., 12.)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "ReachableOptionCalibration":
        p = Path(path)
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
        phys = data["physical"]
        econ = data["economy"]
        test = data["testing"]
        histories = data["histories"]
        comp = data["comparison"]
        opts = data["options"]
        sim = data["simulation"]
        menu = tuple(float(x) for x in econ["menu_intensities"])
        if len(menu) != 2 or not menu[0] < menu[1]:
            raise ValueError("traded witness requires an ordered binary menu")
        tol = test["tolerance_grid"]
        mats = tuple(float(x) for x in opts["european_maturities_years"])
        all_mats = tuple(sorted(set(mats + tuple(float(x["maturity_year"]) for x in opts["forward_start_contracts"]))))
        # The active implementation expects 1, 3, 5, and 12 year snapshots.
        if all_mats != (1.0, 3.0, 5.0, 12.0):
            raise ValueError(f"unexpected witness maturity grid: {all_mats}")
        if str(econ["utility"]).lower() != "log" or abs(float(econ["risk_aversion"]) - 1.0) > 1e-14:
            raise ValueError("traded witness requires log utility (alpha=1)")
        if test["criterion"] != "exact_two_sided_poisson_deviance_pvalue":
            raise ValueError("traded witness requires the exact two-sided p-value rule")
        if test["type_masses"] != "equal" or test["comparison_consumption_shares"] != "equal":
            raise ValueError("current witness code expects equal type and comparison share masses")
        z = phys["disaster_size"]
        return cls(
            lambda_lo=menu[0],
            lambda_hi=menu[1],
            lambda_star=float(phys["disaster_intensity"]),
            delta=float(econ["subjective_discount_rate"]),
            mu0=float(phys["log_consumption_drift"]),
            sigma=float(phys["diffusion_volatility"]),
            eps_lo=float(tol["start"]),
            eps_hi=float(tol["stop"]),
            n_types=int(tol["number_of_types"]),
            event_A=tuple(float(x) for x in histories["A"]["center_disaster_times"]),
            event_B=tuple(float(x) for x in histories["B"]["center_disaster_times"]),
            cylinder_half_width_A=float(histories["A"]["cylinder_half_width"]),
            cylinder_half_width_B=float(histories["B"]["cylinder_half_width"]),
            early_distance=float(comp["early_deadline_distance_years"]),
            z_min=float(z["z_min"]),
            z_max=float(z["z_max"]),
            gamma=float(z["gamma"]),
            production_paths=int(sim["production_paths"]),
            quick_paths=int(sim["quick_paths"]),
            base_seed=int(sim["base_seed"]),
            seed_stride=int(sim["path_seed_stride"]),
            strikes=tuple(float(x) for x in opts["spot_moneyness"]),
            maturities=(1., 3., 5., 12.),
        )

    @property
    def menu(self) -> np.ndarray:
        return np.array([self.lambda_lo, self.lambda_hi], dtype=float)

    @property
    def tolerances(self) -> np.ndarray:
        return np.linspace(self.eps_lo, self.eps_hi, self.n_types)

    @property
    def equal_masses(self) -> np.ndarray:
        return np.full(self.n_types, 1.0 / self.n_types)

    @property
    def marks(self) -> TruncatedParetoZ:
        return TruncatedParetoZ(self.z_min, self.z_max, self.gamma)


def black_put(forward: float, strike: float, logvol: float) -> float:
    if logvol <= 0:
        return max(strike - forward, 0.0)
    d1 = (math.log(forward / strike) + .5 * logvol**2) / logvol
    d2 = d1 - logvol
    return strike * norm.cdf(-d2) - forward * norm.cdf(-d1)


def _event_cylinder(center: tuple[float, float], half_width: float) -> tuple[tuple[float, float], tuple[float, float]]:
    return ((center[0] - half_width, center[0] + half_width),
            (center[1] - half_width, center[1] + half_width))


def _two_interval_cylinder_probability(lambda_star: float, t0: float,
                                       intervals: tuple[tuple[float, float], tuple[float, float]]) -> float:
    """Probability of exactly one event in each interval and zero elsewhere on [0,t0]."""
    w1 = intervals[0][1] - intervals[0][0]
    w2 = intervals[1][1] - intervals[1][0]
    if w1 <= 0 or w2 <= 0:
        raise ValueError("cylinder intervals must have positive width")
    return math.exp(-lambda_star * t0) * (lambda_star * w1) * (lambda_star * w2)


def build_reachable_pair(rule: ExactPoissonRuleTable, marks: TruncatedParetoZ,
                         n_types: int | None = None,
                         c: ReachableOptionCalibration | None = None):
    """Construct the center states and certify their positive-probability support cylinders.

    History A has disasters at the configured center times.  Both trigger rejection
    and self-readoption of H.  History B's first disaster passes; its second disaster
    rejects the two-count record and self-readopts H.  At the common comparison date
    both economies have the same public count, posterior, held model, type masses,
    and current consumption-share masses; only the last adoption date differs.
    """
    c = c or ReachableOptionCalibration()
    n_types = c.n_types if n_types is None else int(n_types)
    if n_types != c.n_types:
        raise ValueError("n_types must agree with the configured tolerance grid")
    menu = c.menu
    dstar = 7 / (math.e * c.lambda_hi)
    t0 = c.event_A[1] + dstar - c.early_distance
    tcross = dstar
    log_ratio = math.log(c.lambda_hi / c.lambda_lo)
    L0 = (c.lambda_hi - c.lambda_lo) * tcross - 2 * log_ratio
    odds = math.exp(L0)
    prior = np.array([1 / (1 + odds), odds / (1 + odds)])
    eps = c.tolerances
    mass = np.full(n_types, 1 / n_types)

    def state(adopt: float) -> PopulationState:
        deadline = np.full(n_types, adopt + dstar)
        return PopulationState(
            menu, prior, 1.0, c.lambda_star, eps, mass,
            np.full(n_types, c.lambda_hi), mass.copy(),
            np.full(n_types, adopt), np.zeros(n_types, dtype=int), deadline,
            t0, 2, None,
        )

    A = state(c.event_A[1])
    B = state(c.event_B[1])
    A.check(); B.check()

    # Center-point p-values and mode checks.
    A1 = exact_poisson_pvalue(1, c.lambda_hi * c.event_A[0])
    A2 = exact_poisson_pvalue(1, c.lambda_hi * (c.event_A[1] - c.event_A[0]))
    B1 = exact_poisson_pvalue(1, c.lambda_hi * c.event_B[0])
    B2 = exact_poisson_pvalue(2, c.lambda_hi * c.event_B[1])
    checks = {
        "A_first_rejects": A1 < c.eps_lo,
        "A_second_rejects_after_reset": A2 < c.eps_lo,
        "B_first_passes": B1 > c.eps_hi,
        "B_second_rejects": B2 < c.eps_lo,
        "mode_H_at_A_first": L0 + log_ratio - (c.lambda_hi - c.lambda_lo) * c.event_A[0] > 0,
        "mode_H_at_B_first": L0 + log_ratio - (c.lambda_hi - c.lambda_lo) * c.event_B[0] > 0,
        "mode_H_at_second_events": L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * max(c.event_A[1], c.event_B[1]) > 0,
        "mode_H_through_year3": L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * (t0 + 3) > 0,
        "mode_L_at_early_deadline": L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * (c.event_A[1] + dstar) < 0,
        "mode_L_at_late_deadline": L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * (c.event_B[1] + dstar) < 0,
    }

    # Strict inequalities over open cylinders around the center histories.
    cylA = _event_cylinder(c.event_A, c.cylinder_half_width_A)
    cylB = _event_cylinder(c.event_B, c.cylinder_half_width_B)
    gridA1 = np.linspace(*cylA[0], 101)
    gridA2age = np.linspace(cylA[1][0] - cylA[0][1], cylA[1][1] - cylA[0][0], 101)
    gridB1 = np.linspace(*cylB[0], 101)
    gridB2 = np.linspace(*cylB[1], 101)
    cylinder_checks = {
        "A_first_rejects_uniformly": max(exact_poisson_pvalue(1, c.lambda_hi * x) for x in gridA1) < c.eps_lo,
        "A_second_rejects_uniformly": max(exact_poisson_pvalue(1, c.lambda_hi * x) for x in gridA2age) < c.eps_lo,
        "B_first_passes_uniformly": min(exact_poisson_pvalue(1, c.lambda_hi * x) for x in gridB1) > c.eps_hi,
        "B_second_rejects_uniformly": max(exact_poisson_pvalue(2, c.lambda_hi * x) for x in gridB2) < c.eps_lo,
        "all_A_deadlines_after_year3": cylA[1][0] + dstar > t0 + 3,
        "all_A_deadlines_before_year5": cylA[1][1] + dstar < t0 + 5,
        "all_B_deadlines_after_year5": cylB[1][0] + dstar > t0 + 5,
        "mode_H_at_all_cylinder_events": min(
            L0 + log_ratio - (c.lambda_hi - c.lambda_lo) * cylA[0][1],
            L0 + log_ratio - (c.lambda_hi - c.lambda_lo) * cylB[0][1],
            L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * cylA[1][1],
            L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * cylB[1][1],
        ) > 0,
        "mode_L_at_all_A_deadlines": max(
            L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * (cylA[1][0] + dstar),
            L0 + 2 * log_ratio - (c.lambda_hi - c.lambda_lo) * (cylA[1][1] + dstar),
        ) < 0,
    }
    if not all(checks.values()) or not all(cylinder_checks.values()):
        raise AssertionError({"center_checks": checks, "cylinder_checks": cylinder_checks})

    mstar = 7 / math.e
    p_left = math.exp(-mstar) + float(poisson.sf(6, mstar))
    p_right = math.exp(-mstar) + float(poisson.sf(7, mstar))
    posterior_t0 = posterior_probabilities(menu, prior, t0, 2)
    mode_t0 = select_mode(menu, prior, t0, 2, c.lambda_hi)
    mode_early = select_mode(menu, prior, c.event_A[1] + dstar, 2, c.lambda_hi)
    mode_late = select_mode(menu, prior, c.event_B[1] + dstar, 2, c.lambda_hi)

    meta = {
        "witness_version": "2.1",
        "economic_scope": "fixed-population log-utility unlevered-consumption-tree theorem/stress witness",
        "menu_intensities_ordered_low_high": menu.tolist(),
        "physical_intensity": c.lambda_star,
        "utility": "log",
        "risk_aversion": 1.0,
        "subjective_discount_rate": c.delta,
        "log_consumption_drift": c.mu0,
        "diffusion_volatility": c.sigma,
        "disaster_size": {"family": "truncated_pareto_z", "z_min": c.z_min, "z_max": c.z_max, "gamma": c.gamma},
        "tolerances": eps.tolist(),
        "type_masses": mass.tolist(),
        "comparison_consumption_share_masses": mass.tolist(),
        "current_held_models_A": A.lam.tolist(),
        "current_held_models_B": B.lam.tolist(),
        "d_star": dstar,
        "lattice_jump": {"poisson_mean": mstar, "p_left": p_left, "p_right": p_right},
        "comparison_time_t0": t0,
        "public_disaster_count_at_t0": 2,
        "posterior_log_odds_initial_H_over_L": L0,
        "initial_prior_ordered_low_high": prior.tolist(),
        "posterior_at_t0_ordered_low_high": posterior_t0.tolist(),
        "posterior_mode_at_t0": float(mode_t0),
        "early_deadline_distance": dstar + c.event_A[1] - t0,
        "late_deadline_distance": dstar + c.event_B[1] - t0,
        "calm_destination_at_early_deadline": float(mode_early),
        "calm_destination_at_late_deadline": float(mode_late),
        "center_history_A_events": list(c.event_A),
        "center_history_B_events": list(c.event_B),
        "history_A_last_adoption_time": c.event_A[1],
        "history_B_last_adoption_time": c.event_B[1],
        "history_A_center_pvalues": [A1, A2],
        "history_B_center_pvalues": [B1, B2],
        "center_checks": checks,
        "support_cylinders": {
            "A": [list(cylA[0]), list(cylA[1])],
            "B": [list(cylB[0]), list(cylB[1])],
            "A_probability_exactly_one_in_each_and_none_else_before_t0": _two_interval_cylinder_probability(c.lambda_star, t0, cylA),
            "B_probability_exactly_one_in_each_and_none_else_before_t0": _two_interval_cylinder_probability(c.lambda_star, t0, cylB),
            "uniform_checks": cylinder_checks,
            "interpretation": "The table is evaluated at the center support points; the open cylinders establish positive-probability local reachability and preserve the stated rejection pattern and short-option equality conditions.",
        },
        "option_specification": {
            "spot_moneyness": list(c.strikes),
            "european_maturities_years": [1.0, 3.0, 5.0],
            "forward_start_contracts": [
                {"reset_year": 3.0, "maturity_year": 5.0, "moneyness_at_reset": c.strikes[0]},
                {"reset_year": 3.0, "maturity_year": 12.0, "moneyness_at_reset": c.strikes[0]},
            ],
        },
        "simulation": {
            "production_paths": c.production_paths,
            "quick_paths": c.quick_paths,
            "base_seed": c.base_seed,
            "path_seed_stride": c.seed_stride,
            "common_random_numbers": True,
            "all_disaster_counts_included_by_global_rate_thinning": True,
        },
        "why_reduced_repricing_fails": [
            "Risk-neutral disaster intensity is endogenous to the complete held-model state and changes after deadlines and disasters.",
            "The public posterior mode changes with calendar time and the cumulative public disaster count.",
            "Every accepted disaster runs the exact test and may trigger self-readoption or model switching.",
            "Current consumption shares evolve by complete-market selection between events.",
            "Discounting is path dependent through the endogenous short rate.",
            "The forward-start payoff is simulated on the full post-reset path, not fitted from a constant-intensity or hard-surrender mixture.",
        ],
    }
    return A, B, meta


def fear_intensity(s: PopulationState, marks: TruncatedParetoZ) -> float:
    # Under log utility and common mark beliefs, U = E[Z] times the current
    # consumption-share-weighted held intensity.
    return marks.physical_moment(1.0) * s.mean_lambda()


def short_rate(s: PopulationState, marks: TruncatedParetoZ,
               c: ReachableOptionCalibration | None = None) -> float:
    c = c or ReachableOptionCalibration()
    return c.delta + c.mu0 - c.sigma**2 + (1 - marks.physical_moment(1.0)) * s.mean_lambda()


def ubar(marks: TruncatedParetoZ, c: ReachableOptionCalibration | None = None) -> float:
    c = c or ReachableOptionCalibration()
    return marks.physical_moment(1.0) * c.lambda_hi


def advance_discount(s: PopulationState, target: float, rule: ExactPoissonRuleTable,
                     marks: TruncatedParetoZ,
                     c: ReachableOptionCalibration | None = None) -> float:
    c = c or ReachableOptionCalibration()
    val = 0.0
    while s.public_time < target - 1e-12:
        future = s.deadline[s.deadline > s.public_time + 1e-10]
        nd = float(future.min()) if future.size else math.inf
        stop = min(target, nd)
        dt = stop - s.public_time
        # While held rates are constant, alpha=1 selection is exact and the
        # short-rate integral has a closed form.
        normalizer = float(np.dot(s.weight, np.exp(-s.lam * dt)))
        int_mean = -math.log(normalizer)
        val += (c.delta + c.mu0 - c.sigma**2) * dt
        val += (1 - marks.physical_moment(1.0)) * int_mean
        s.weight *= np.exp(-s.lam * dt)
        s.weight /= normalizer
        s.public_time = stop
        # Post-revision convention: a deadline atom exactly at the horizon is processed.
        at_deadline = math.isfinite(nd) and nd <= target + 1e-12 and stop >= nd - 1e-12
        if at_deadline:
            from .state import process_deadline_hits
            process_deadline_hits(s, rule)
        if stop >= target - 1e-12:
            break
    return val


def paired_option_path(A: PopulationState, B: PopulationState, rule: ExactPoissonRuleTable,
                       marks: TruncatedParetoZ, seed: int,
                       c: ReachableOptionCalibration | None = None,
                       strikes: tuple[float, float] | None = None,
                       maturities: tuple[float, float, float, float] | None = None) -> tuple[np.ndarray, np.ndarray]:
    c = c or ReachableOptionCalibration()
    strikes = c.strikes if strikes is None else strikes
    maturities = c.maturities if maturities is None else maturities
    a = A.clone(); b = B.clone(); t0 = a.public_time
    rng = np.random.default_rng(seed)
    rate = ubar(marks, c)
    cand = t0 + float(rng.exponential(1 / rate))
    snapA: dict[float, tuple[float, float]] = {}
    snapB: dict[float, tuple[float, float]] = {}
    rA = rB = 0.0
    jA = jB = 0.0
    for h in maturities:
        target = t0 + h
        while cand <= target + 1e-12:
            rA += advance_discount(a, cand, rule, marks, c)
            rB += advance_discount(b, cand, rule, marks, c)
            u = float(rng.random())
            z = marks.sample_q(float(rng.random()), 1.0)
            if u <= fear_intensity(a, marks) / rate:
                jA += math.log(z)
                disaster_jump(a, rule, True)
            if u <= fear_intensity(b, marks) / rate:
                jB += math.log(z)
                disaster_jump(b, rule, True)
            cand = cand + float(rng.exponential(1 / rate))
        rA += advance_discount(a, target, rule, marks, c)
        rB += advance_discount(b, target, rule, marks, c)
        snapA[h] = (rA, jA)
        snapB[h] = (rB, jB)

    logdrift = c.mu0 - 1.5 * c.sigma**2

    def pay(snaps: dict[float, tuple[float, float]]) -> np.ndarray:
        vals: list[float] = []
        for T in (1., 3., 5.):
            rr, j = snaps[T]
            forward = math.exp(logdrift * T - j + .5 * c.sigma**2 * T)
            vals.extend(math.exp(-rr) * black_put(forward, k, c.sigma * math.sqrt(T)) for k in strikes)
        for T in (5., 12.):
            rT, jT = snaps[T]
            _, j3 = snaps[3.]
            p3 = math.exp(logdrift * 3 - j3 + .5 * c.sigma**2 * 3)
            ratio = math.exp(logdrift * (T - 3) - (jT - j3) + .5 * c.sigma**2 * (T - 3))
            vals.append(math.exp(-rT) * p3 * black_put(ratio, strikes[0], c.sigma * math.sqrt(T - 3)))
        return np.asarray(vals)

    return pay(snapA), pay(snapB)
