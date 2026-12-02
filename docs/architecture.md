# Architecture

The verification pipeline has three stages, mapped onto the StarV package as follows.

```text
   user script / reproduction script
   ───────────────────────────────────────────────────────────────────────────
   (1) MODEL              (2) REACHABILITY ENGINE               (3) PROBSTARTL VERIFIER
   A, B, C  ─┐            StarV.verifier.krylov_func            StarV.spec.dProbStarTL
   R0 ProbStar├─▶ simReachKrylov ──▶ ProbStar signal R ──▶ Formula.getDynamicFormula()  (ADNF)
   O, I      ─┘     │  arnoldi / lanczos                  DynamicFormula.realization(R) (CDNF)
                    │  compute_posteriori_error           DynamicFormula.evaluate(R) ──▶ p_min, p_max
                    └  simKrylov (e^{Ht} in the subspace)        │ ProbStar.estimateProbability (Genz/Botev)
   StarV.util.load (benchmarks)                           StarV.util.plot (figures), tabulate (tables)
```

## Modules

| Stage | Module | Main entry points |
|---|---|---|
| Set representations | `StarV.set.star` | `Star` (polyhedral star set, affine map, intersection, LP-based bounds) |
| | `StarV.set.probstar` | `ProbStar` (star set with truncated-Gaussian predicate variables), `estimateProbability`, `affineMap`, `addMultipleConstraints...` |
| Models | `StarV.util.load` | `load_building_model`, `load_iss_model`, `load_beam_model`, `load_pde_model`, `load_MNA1_model`, `load_MNA5_model`, `load_mcs_model`, `load_fom_model`, `load_heat_model` (`.mat` files in `StarV/util/data/lodes/`), `load_harmonic_oscillator_model` |
| | `StarV.plant.lode`, `StarV.plant.dlode` | continuous / discrete LTI plant objects |
| Reachability | `StarV.verifier.krylov_func.simKrylov_with_projection` | `simReachKrylov` (Algorithm 1), `sim_autotune`, `sim_with_error`, `simKrylov`, `combine_mats` |
| | `StarV.verifier.krylov_func.arnoldi_lanzcos` | `arnoldi`, `lanczos` (orthonormal Krylov bases with projection and early termination) |
| | `StarV.verifier.krylov_func.krylov_compute_error` | `compute_posteriori_error` (a-posteriori bound used to pick the Krylov dimension) |
| | `StarV.verifier.krylov_func.LCS_verifier` | `quantiVerifier_LCS` (probability of reaching an unsafe set along a signal) |
| Specification & verification | `StarV.spec.dProbStarTL` | `AtomicPredicate`, `Formula`, `_ALWAYS_`, `_EVENTUALLY_`, `_AND_`, `_OR_`, `_NOT_`, `DynamicFormula` (ADNF → CDNF realisation, `evaluate`), `CDNF` (exact and approximate satisfaction probability) |
| Output | `StarV.util.plot` | `plot_probstar_signal_contour`, `plot_probstar_signal`, `plot_probstar` |
| Scripts | `artifacts/ICFEM2025_Massive_LS_ProbStarTL/` | `ICFEM2025_Harmonic_Tab1.py`, `ICFEM2025_Harmonic_Fig1.py`, `ICFEM2025_Run_All_Benchmarks.py`, `ICFEM2025_Reproduce_All.sh` |
| Tests | `tests/` | `test_icfem2025_artifact.py` (smoke test), `test_set_probstar.py`, `test_spec_dProbStar.py`, … |

The remaining packages (`StarV.layer`, `StarV.net`, `StarV.nncs`, `StarV.fun`) implement the
neural-network and neural-network-control-system verification of StarV and are not needed for the
linear-system workflow, although `StarV.verifier.verifier` (which provides `checkSafetyProbStar`)
imports them.

## Data flow in `simReachKrylov`

1. Choose the simulation vectors: the columns of the initial space $I = R_0.V$ (projection
   matrix $O$), or, when $O$ has fewer rows than $I$ has columns, the columns of $O^T$ with the
   transposed dynamics $A^T$ (projection matrix $I^T$).
2. For every vector $v$, build the Krylov basis $V_k, H_k$ with `arnoldi` (general $A$) or
   `lanczos` (symmetric $A$). `sim_autotune` increases $k$ until the a-posteriori error bound of
   `compute_posteriori_error` is below `target_error`.
3. `simKrylov` propagates $e^{H_k h}$ for $N$ steps and projects back, producing the row
   $O e^{A t_i} v$ for every step $i$.
4. The rows for all simulation vectors at step $i$ form the basis matrix $V_i$ of the reachable
   ProbStar $R_i = \langle c, V_i, \mathcal N, P, l, u\rangle$, which inherits centre, distribution,
   predicate and bounds from $R_0$. Its probability is estimated with `ProbStar.estimateProbability`.

## Data flow in the ProbStarTL verifier

1. `Formula.getDynamicFormula()` expands the temporal operators over their time intervals into an
   abstract DNF (ADNF) of time-stamped atomic predicates; its length is $N_{adnf}$.
2. `DynamicFormula.realization(R)` intersects every time-stamped predicate with the reachable set
   $R_t$ of the signal and drops infeasible conjunctions, giving the computable DNF (CDNF) of
   length $N_{cdnf}$.
3. `DynamicFormula.evaluate(R)` computes the satisfaction probability: exactly by
   inclusion–exclusion if $N_{cdnf} \le 10$ (`CDNF.getExactSATProbability`), otherwise the
   optimistic bounds $p_{\min} = \max_i P[\psi_i]$, $p_{\max} = \max(p_{\min}, P[R_0])$
   (`CDNF.getApproxSATProbability`).
