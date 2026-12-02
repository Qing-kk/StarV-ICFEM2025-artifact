"""
Smoke test for the ICFEM 2025 artifact
"Quantitative Verification for Temporal Properties of Massive Linear Systems".

It runs in about ten seconds and checks three things that must hold for the
reproduction scripts in ``artifacts/ICFEM2025_Massive_LS_ProbStarTL`` to work:

1. every module imported by the reproduction scripts can be imported
   (this is what failed in the first submitted version on case-insensitive file systems);
2. the ``StarV`` package tree contains no two paths that differ only by
   capitalisation (such a clash is lost when the archive is extracted on
   Windows/macOS and breaks the import above);
3. the harmonic-oscillator example of the paper (Table 1, specification
   phi_1 = eventually_[0,4](x >= 4)) is verified with the expected CDNF
   length and a satisfaction probability close to the published value.

Run it from the StarV root directory:

    python3 tests/test_icfem2025_artifact.py
"""

import math
import os
import sys
import time

# make the test run against this checkout even when another StarV is installed
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np


def test_imports():
    print('[1/3] importing all modules used by the reproduction scripts ...', end=' ')
    import StarV.set.star                                            # noqa: F401
    import StarV.set.probstar                                        # noqa: F401
    import StarV.spec.dProbStarTL                                    # noqa: F401
    import StarV.util.plot                                           # noqa: F401
    import StarV.util.load                                           # noqa: F401
    import StarV.verifier.verifier                                   # noqa: F401
    import StarV.verifier.krylov_func.arnoldi_lanzcos                # noqa: F401
    import StarV.verifier.krylov_func.krylov_compute_error           # noqa: F401
    import StarV.verifier.krylov_func.simKrylov_with_projection      # noqa: F401
    import StarV.verifier.krylov_func.LCS_verifier                   # noqa: F401
    import StarV.verifier.krylov_func.linear_system_verifier         # noqa: F401
    from StarV.layer.FullyConnectedLayer import FullyConnectedLayer, fullyConnectedLayer
    L = fullyConnectedLayer.rand(2, 3)
    assert isinstance(L, FullyConnectedLayer)
    print('OK')


def test_no_case_insensitive_clash():
    print('[2/3] checking the package for case-insensitive file-name clashes ...', end=' ')
    import StarV
    pkg_root = os.path.dirname(os.path.abspath(StarV.__file__))
    seen = {}
    clashes = []
    for dirpath, dirnames, filenames in os.walk(pkg_root):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for name in dirnames + filenames:
            path = os.path.join(dirpath, name)
            key = path.lower()
            if key in seen:
                clashes.append((seen[key], path))
            seen[key] = path
    assert not clashes, 'case-insensitive name clashes found: {}'.format(clashes)
    print('OK')


def test_harmonic_example():
    print('[3/3] verifying phi_1 of the harmonic oscillator example (Table 1) ...')
    from StarV.set.star import Star
    from StarV.set.probstar import ProbStar
    from StarV.verifier.krylov_func.simKrylov_with_projection import simReachKrylov
    from StarV.spec.dProbStarTL import _EVENTUALLY_, AtomicPredicate, Formula

    # timed harmonic oscillator, Example 1 of the paper
    A = np.array([[0, 1, 1, 0], [-1, 0, 1, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    lb = np.array([-6.0, 0.0, 0.5, 0.5])
    ub = np.array([-5.0, 1.0, 0.5, 0.5])
    X0 = Star(lb, ub)
    mu = 0.5 * (X0.pred_lb + X0.pred_ub)
    sig = np.maximum((X0.pred_ub - mu) / 3.0, 1e-10)
    R0 = ProbStar(X0.V, X0.C, X0.d, mu, np.diag(np.square(sig)), X0.pred_lb, X0.pred_ub)

    h = math.pi / 4
    N = int(math.pi / h)
    output_space = np.array([[1, 0, 0, 0], [0, 1, 0, 0]])
    t0 = time.time()
    R, _ = simReachKrylov(A, R0, h, N, 2, 51, 1e-9, target_error=1e-6,
                          initial_space=R0.V, output_space=output_space,
                          use_arnoldi=True, use_init_space=False)
    assert len(R) == N + 1, 'expected a ProbStar signal with {} sets, got {}'.format(N + 1, len(R))

    # phi_1 = eventually_[0,4](x >= 4), encoded as the atomic predicate -x <= -4
    phi1 = Formula([_EVENTUALLY_(0, N), AtomicPredicate(np.array([-1.0, 0.0]), np.array([-4]))])
    dnf = phi1.getDynamicFormula()
    _, p_max, p_min, n_cdnf = dnf.evaluate(R)
    print('      N_adnf = {}, N_cdnf = {}, p_min = {:.6f}, p_max = {:.6f}, time = {:.2f}s'
          .format(dnf.length, n_cdnf, p_min, p_max, time.time() - t0))
    assert dnf.length == 5, 'expected N_adnf = 5'
    assert n_cdnf == 2, 'expected N_cdnf = 2'
    # published value: 0.993713; the probability is estimated numerically (Genz/Botev),
    # so allow a small tolerance
    assert abs(p_min - 0.9937) < 5e-3 and abs(p_max - 0.9937) < 5e-3, \
        'probability deviates from the published value 0.993713'
    print('      OK')


if __name__ == '__main__':
    test_imports()
    test_no_case_insensitive_clash()
    test_harmonic_example()
    print('\nAll ICFEM 2025 artifact smoke tests passed.')
    sys.exit(0)
