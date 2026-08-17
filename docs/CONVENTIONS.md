# LC Convention Registry (CP-1 Rule 1)
### The single source of truth. An edit touching any row updates this file FIRST, then sweeps every listed site, then adds newly found sites.

| Convention | Authoritative form | Sites |
|---|---|---|
| Tie-break | Fixed lexicographic selector, independent of the incumbent; mode = ⪯-least maximizer. Package task: align config + fatal tie test. | Definition 1 (main §3.1); reachability proofs (thm:reachstrong, Prop 4); witness spec relay note |
| State symbols | S_t (held-model cross-section); ρ_t (public posterior); Y_t=(S_t,ρ_t) complete current reduced state; Ψ_t (record-resolved cross-section); X_t=(Ψ_t,ρ_t) complete state. ρ_t is σ(Ψ_t)-measurable through recorded event times. | eq:decomp + prop:decomp (statement, proof, items); Thm 1(iv) clause; rem:fwdsignature; §4.6 residuals H^Y/H^X; B.29 valuation split; fig:fwdslope caption |
| g-notation | g_{t−}(x) in every compensator/derivation display; g^x_t final post-relocation; g̃^{e,x}_t reweight-only; unadorned g_t only between events. | eq:gtilt; eq:rncompstep + factor line; eq:fqstep; distinct-prices remark; eq:xijump; eq:Xijump4; Y_t(x) def; convention sentence (§3.4) |
| Trigger rule | Operative: 1{ε̄_{φ,τ}(R⊕x) ≤ ε} in every display; the deviance-quantile event is a single allowed gloss naming the shorthand. | Definition 1 gloss; trigger-propensity display; hazard discussion |
| Allocations | Structural results: arbitrary fixed admissible ζ. §2 + binary illustrations: equal Pareto. §5.1 baseline: equal-initial-tree-wealth Negishi. Each exercise names its normalization. | Assumption (iv); prop:kernel remark; §5 head; sec:mainbaseline; IA sec:quantv2 |
| Environments | §5.1 baseline: fixed population, generated finite-horizon states (transience is the object). Stress/theorem exhibits: turnover-augmented. Every exhibit names its generator. | §5 opening; sec:mainbaseline; sec:numbers reframe; fig captions |
| Quantitative provenance | Every number: generated table (\input) or generated macro (generated_values.tex) or ledger-derived. No hand transcription. Underscore/percent sanitizer is label-safe. | sec:mainbaseline; IA sec:quantv2; tab:tradedwitness; Robustness head; duration paragraph |
| Authoritative package | QuantV2 v2.1 bundle ONLY. Legacy archive = provenance, never submitted beside it. Withdrawn: general-CRRA fiber, split-branch stability, put-level legacy exhibits. | availability/replication statements; STATUS relay |
| Prop 8 architecture | 8 = identity half PROVED (hold-bound p>0.395) + separation MEASURED with CIs, spot-normalized fixed-moneyness. Coupled variant (IA) = strict separation PROVED for the nearby pair, normalized. Witness = stress benchmark, never typical magnitude. | prop:logcollision; tab:tradedwitness caption; rem:couplingpair; IA sec:couplingpair; intro clause; O4 sentence |
| Wedge normalizations | Primitive rows: (Fresh−Aged)/Aged on F⁰(12). Traded matched-spot: (Fresh−Aged)/Fresh. Figure 1 right panel: % of Fresh. Denominators always named. | Robustness rows; traded tables; fig:fwdslope caption |
| Forward-object language | "Primitive risk-neutral point-forward disaster intensity" = structural input; an option price additionally integrates discounting, survival, mark law, valuation jump. Never "the option prices the forward intensity." | eq:fwdfear parenthetical; rem:Qforward; §4.6; abstract |

## Sign conventions (authoritative)

ONE baseline direction for every record-reset effect object, everywhere:
actual-minus-reset. Delta = 100*log(F_actual/F_reset) for log objects, or
100*(F_actual-F_reset)/F_reset for relative objects, denominator named at
every use. Negative = the surviving aged record LOWERS forward fear relative
to resetting record and age; the fresh reset makes the incumbent more durable.
This governs: the baseline/menu/by-date/allocation tables, the Q-forward
effects, the ensemble and locked-destination wedges, and both figure axes
(fwdslope, fwdfan).

ONE separately NAMED exception, never called a record effect: the stress
table's *Fresh premium relative to Aged*, (Fresh-Aged)/Aged on F0(12), Aged
the denominator, computed by make_stress_rows.py and labeled with its formula
at every use. No other reversed or legacy direction exists in the active tree.
