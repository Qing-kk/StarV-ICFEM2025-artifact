# Overview

## What the software does

Given

* a discrete-time linear time-invariant (LTI) system $\dot x = A x + B u$ with piecewise-constant
  inputs (the inputs are folded into the state so that only a matrix $A$ remains),
* a **ProbStar** set $R_0$ of uncertain initial states, i.e. a star set whose predicate variables
  follow a truncated multivariate Gaussian distribution, and
* a **ProbStarTL** specification $\varphi$ built from linear atomic predicates and the temporal
  operators *always* $\square_{[a,b]}$ and *eventually* $\lozenge_{[a,b]}$,

the tool computes the *ProbStar signal* $R = (R_0, R_1, \dots, R_{T/h})$ (the sequence of
probabilistic reachable sets at every time step) and returns bounds $p_{\min} \le
P[(x,0) \models \varphi \mid x(0) \in R_0] \le p_{\max}$ on the probability that the system
satisfies $\varphi$. When the specification's *computable disjunctive normal form* (CDNF) has at
most ten disjuncts the probability is computed exactly ($p_{\min} = p_{\max}$); otherwise an
optimistic estimate is returned.

## Why it matters

Most reachability tools for linear systems are *qualitative*: they answer whether the reachable
set intersects an unsafe region. Real systems are subject to stochastic disturbances and uncertain
initial conditions, and engineers need to know *how likely* a temporal property is to hold. The
artifact makes such quantitative verification practical for *massive* systems (the paper evaluates
nine benchmarks with up to 10,922 state variables) by

1. never forming the matrix exponential $e^{At}$ explicitly: each column of the initial space
   (or of the transposed output space) is simulated in a small Krylov subspace built with the
   Arnoldi or Lanczos iteration, with an a-posteriori error bound selecting the subspace dimension;
2. projecting onto an **output space** $O$ and an **initial space** $I$ so that only the
   $o \times i$ matrix $O e^{At} I$ that the specification needs is ever stored;
3. representing every reachable set as a ProbStar whose probability is computed with the
   Genz/Botev algorithm for truncated Gaussians, and reducing a ProbStarTL formula to a disjunctive
   normal form of ProbStars whose probability follows from the inclusion–exclusion principle.

## Relation to earlier StarV releases

This artifact builds on **StarV**, the qualitative and quantitative verification tool for learning-enabled
systems presented at CAV 2025 (*StarV: A Qualitative and Quantitative Verification Tool for Learning-enabled
Systems*, Tran et al.). StarV provides the foundation this artifact relies on: the set representations
(Star, ProbStar, ImageStar, SparseStar), the reachability engines for deep neural networks and
neural-network control systems, and ProbStar temporal logic (ProbStarTL) with its quantitative
verification of closed-loop systems such as adaptive cruise control and emergency braking. On top of
that foundation, this artifact adds the components developed for the ICFEM 2025 paper, which extend
StarV from learning-enabled systems to linear systems with thousands of state variables: the
linear-system reachability engine (`StarV.verifier.krylov_func`), the benchmark loaders for
large-scale linear systems, the ProbStarTL verification workflow for linear systems and the
experiments of the ICFEM 2025 paper, together with their tests and documentation; see
{doc}`architecture` for the module map.

The artifact evaluated with the ICFEM 2025 paper was a reproduction package: scripts that
regenerate the paper's tables and figures. StarV-ICFEM2025-artifact turns it into reusable software: a general
entry point that verifies user-supplied systems from a JSON file or from Python
({doc}`verify_own_system`), the Sphinx user guide and API reference, tests, portable packaging,
and a fix for installation on case-insensitive file systems.

## Scope and limitations

* Systems: discrete-time LTI systems with bounded time horizon and piecewise-constant inputs.
  Nonlinear dynamics are out of scope (the neural-network control-system support of StarV is
  separate).
* Specifications: finite-horizon ProbStarTL with *always*, *eventually*, conjunction, disjunction
  and negation of atomic predicates. *Until* is not supported directly (it can be rewritten with
  a finite number of *always*/*eventually* operators).
* Exact probabilities are computed only when the CDNF has fewer than 11 disjuncts
  ($O(2^n)$ inclusion–exclusion); larger CDNFs are handled by an $O(n)$ optimistic estimate.
* Memory is the practical limit on the system dimension; the 10,922-dimensional MNA5 model needs
  about 32 GB of RAM.
* Gurobi (free for academics) is required by the LP routines of the star-set library.
