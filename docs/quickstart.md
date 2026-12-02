# Quick start: the timed harmonic oscillator

This walk-through reproduces Example 1, Figure 1 and Table 1 of the paper step by step with the
low-level API. To verify your own linear system without writing this code, use the general
entry point described in [Verifying your own system](verify_own_system.md). The complete script is
`artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Harmonic_Tab1.py`; a longer tutorial is
`tutorials/probstar_temporal_logic/tutorial_ProbStarTL_linear_system.py`.

## 1. The system

The timed harmonic oscillator $\dot x = y,\ \dot y = -x$ with two constant inputs $u_1, u_2$ is
written as the four-dimensional autonomous system $\dot{\mathbf x} = A \mathbf x$ with
$\mathbf x = (x, y, u_1, u_2)^T$:

```python
import math
import numpy as np

A = np.array([[0, 1, 1, 0],
              [-1, 0, 1, 0],
              [0, 0, 0, 0],
              [0, 0, 0, 0]])
h = math.pi / 4            # step size
N = int(math.pi / h)       # number of steps (time bound T = pi)
```

## 2. The uncertain initial set as a ProbStar

The initial states are $x_0 \in [-6,-5]$, $y_0 \in [0,1]$ and $u_1 = u_2 = 0.5$. A `Star` over
these intervals is turned into a `ProbStar` by giving its predicate variables a truncated Gaussian
distribution with mean at the centre and standard deviation $\sigma = (ub - \mu)/a$, $a = 3$:

```python
from StarV.set.star import Star
from StarV.set.probstar import ProbStar

lb = np.array([-6.0, 0.0, 0.5, 0.5])
ub = np.array([-5.0, 1.0, 0.5, 0.5])
X0 = Star(lb, ub)

mu  = 0.5 * (X0.pred_lb + X0.pred_ub)
sig = np.maximum((X0.pred_ub - mu) / 3.0, 1e-10)
R0  = ProbStar(X0.V, X0.C, X0.d, mu, np.diag(sig ** 2), X0.pred_lb, X0.pred_ub)
```

## 3. Probabilistic reachability: the ProbStar signal

`simReachKrylov` implements Algorithm 1 of the paper. The output space `O` selects the state
variables the specification talks about ($x$ and $y$ here); the initial space is the basis matrix of
`R0`. With `use_init_space=False` the transposed dynamics are simulated once per row of `O`.

```python
from StarV.verifier.krylov_func.simKrylov_with_projection import simReachKrylov

O = np.array([[1, 0, 0, 0],
              [0, 1, 0, 0]])
R, krylov_time = simReachKrylov(A, R0, h, N,
                                m=2,             # initial Krylov dimension
                                samples=51, tolerance=1e-9, target_error=1e-6,
                                initial_space=R0.V, output_space=O,
                                use_arnoldi=True, use_init_space=False)
# R = [R_0, R_1, ..., R_N]: a list of ProbStar sets, one per time step
```

`R` can be plotted with `StarV.util.plot.plot_probstar_signal_contour(R)` (Figure 1a of the paper).

## 4. Temporal specifications in ProbStarTL

An atomic predicate `AtomicPredicate(A, b)` denotes the half-space $A x \le b$ on the *output*
variables. Formulas are written as a token list in prefix form:

```python
from StarV.spec.dProbStarTL import (AtomicPredicate, Formula, _ALWAYS_, _EVENTUALLY_,
                                    _AND_, _OR_, _LeftBracket_, _RightBracket_)

x_ge_4 = AtomicPredicate(np.array([-1.0, 0.0]), np.array([-4]))   # -x <= -4  <=>  x >= 4
x_le_4 = AtomicPredicate(np.array([ 1.0, 0.0]), np.array([ 4]))   #  x <= 4
OR, lb, rb = _OR_(), _LeftBracket_(), _RightBracket_()

# phi_1 = eventually_[0,4] (x >= 4)
phi1 = Formula([_EVENTUALLY_(0, N), x_ge_4])
# phi_2 = always_[1,2] ( x <= 4  or  eventually_[2,3] (x >= 4) )
phi2 = Formula([_ALWAYS_(1, 2), lb, x_le_4, OR, lb, _EVENTUALLY_(2, 3), x_ge_4, rb, rb])
```

## 5. Quantitative verification

`Formula.getDynamicFormula()` builds the *abstract* DNF of the specification (independent of the
signal); `DynamicFormula.evaluate(R)` realises it on the ProbStar signal into the *computable* DNF
and returns the probability bounds (Algorithm 2 of the paper):

```python
for name, phi in [('phi_1', phi1), ('phi_2', phi2)]:
    adnf = phi.getDynamicFormula()
    _, p_max, p_min, n_cdnf = adnf.evaluate(R)
    print(f'{name}: N_adnf={adnf.length} N_cdnf={n_cdnf} p_min={p_min:.6f} p_max={p_max:.6f}')
```

Expected output (Table 1 of the paper; the last digits vary slightly between machines because the
probability of a ProbStar is estimated numerically):

```
phi_1: N_adnf=5 N_cdnf=2 p_min=0.993713 p_max=0.993713
phi_2: N_adnf=9 N_cdnf=6 p_min=0.995154 p_max=0.995154
```

Both CDNFs have fewer than 11 disjuncts, so the probabilities are exact ($p_{\min} = p_{\max}$):
the oscillator reaches $x \ge 4$ within the time bound with probability 0.9937.

## 6. Larger systems

The nine benchmarks of the paper are loaded with `StarV.util.load.load_building_model()`,
`load_iss_model()`, `load_beam_model()`, `load_pde_model()`, `load_MNA1_model()`,
`load_MNA5_model()`, `load_mcs_model()`, `load_fom_model()` and `load_heat_model()`. Each returns a
plant with matrices `A`, `B`, `C`; `combine_mats(A, B)` folds the inputs into the state exactly as in
step 1. See `artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Run_All_Benchmarks.py` for the full
workflow on all benchmarks, including the Lanczos iteration (`use_arnoldi=False`) for the symmetric
Heat3D model.
