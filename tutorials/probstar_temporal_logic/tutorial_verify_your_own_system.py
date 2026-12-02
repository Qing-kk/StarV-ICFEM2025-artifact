#########################################################################
##   This file is part of the StarV Tool                               ##
##                                                                     ##
##   Copyright (c) 2025, V2A2                                          ##
##                                                                     ##
##     See CONTRIBUTORS for all author contacts and affiliations.      ##
##     Main Developers:                                                ##
##          Hoang Dung Tran (dtran30@unl.edu), UNL                     ##
##          Sung Woo Choi (schoi9@unl.edu), UNL                        ##
##          Yuntao Li (yli120@unl.edu), UNL                            ##
##          Qing Liu (qliu15@unl.edu), UNL                             ##
##                                                                     ##
##     This program is licensed under the BSD 3-Clause License,        ##
##        contained in the LICENCE file in this directory.             ##
##                                                                     ##
#########################################################################
"""
Tutorial: verifying your own linear system
Qing Liu, 12/2026

This tutorial shows how to verify a linear system that is *not* one of the
ICFEM 2025 benchmarks with the general entry point
``StarV.verifier.krylov_func.linear_system_verifier``.

System: a metal rod discretised into n = 1000 cells (heat equation with an
insulated right end).  The first 20 cells are initially heated to a
temperature in [0.9, 1.1]; a heater at the left end supplies an uncertain
constant power u in [0, 0.1].  We observe the temperatures T10 and T30 of
cells 10 and 30 and ask, over 100 steps of h = 1:

  phi1 = ALWAYS[50,100] T10 >= 0.6
         "cell 10 stays warm during the second half of the horizon"
  phi2 = EVENTUALLY[95,100] T30 >= 0.145 AND T10 <= 0.62
         "at the end, the heat has spread: cell 30 is warm while cell 10 cooled"

Run from the StarV root directory:

    python3 tutorials/probstar_temporal_logic/tutorial_verify_your_own_system.py

The same system can be described in a JSON file and verified on the command
line with ``python3 verify_linear_system.py <file>.json`` (see
examples/linear_systems/ and the documentation page "Verifying your own system").
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))

import numpy as np

from StarV.verifier.krylov_func.linear_system_verifier import parse_spec, verify_linear_system


def build_heat_rod(n=1000, diffusion=0.5):
    """x' = A x + B u for a rod of n cells with a heater at cell 0."""
    A = diffusion * (np.diag(-2.0 * np.ones(n)) + np.diag(np.ones(n - 1), 1) + np.diag(np.ones(n - 1), -1))
    A[-1, -1] = -diffusion            # insulated right end
    B = np.zeros((n, 1))
    B[0, 0] = 1.0                     # heater at the left end
    return A, B


def tutorial_parse_spec():
    print('\n=== 1. Specifications are written as text and parsed into ProbStarTL formulas ===')
    F = parse_spec('EVENTUALLY[95,end] T30 >= 0.145 AND T10 <= 0.62', ['T10', 'T30'], steps=100)
    print(F)
    # each atomic predicate is stored as  a . y <= b  over the outputs y = (T10, T30)
    for tok in F.formula:
        if tok.type == 'AtomicPredicate':
            print('   predicate: {} . (T10, T30) <= {}'.format(tok.A, tok.b[0]))


def tutorial_verify():
    print('\n=== 2. Verify the heat rod ===')
    n = 1000
    A, B = build_heat_rod(n)

    # uncertain initial state: cells 0..19 in [0.9, 1.1], the other cells at 0
    x0_lb = np.zeros(n)
    x0_ub = np.zeros(n)
    x0_lb[:20], x0_ub[:20] = 0.9, 1.1

    # outputs y = C x: temperatures of cells 10 and 30
    C = np.zeros((2, n))
    C[0, 10] = 1.0
    C[1, 30] = 1.0

    specs = {
        'phi1': 'ALWAYS[50,end] T10 >= 0.6',
        'phi2': 'EVENTUALLY[95,end] T30 >= 0.145 AND T10 <= 0.62',
    }

    res = verify_linear_system(A, specs, x0_lb, x0_ub, h=1.0, steps=100,
                               B=B, u_lb=[0.0], u_ub=[0.1],
                               C=C, output_names=['T10', 'T30'],
                               m=10, target_error=1e-6)

    s = res['settings']
    print('dimension {} (n states + 1 input), Krylov method: {}, projection: {} space'
          .format(s['dimension'], s['method'], s['projection']))
    print('reachability time: {:.2f} s for {} ProbStars'.format(res['reach_time'], len(res['signal'])))
    for r in res['results']:
        kind = 'exact' if r['exact'] else 'bounds'
        print('{}: {:<50s} N_adnf = {:4d}  N_cdnf = {:3d}  p in [{:.4f}, {:.4f}] ({})  t_v = {:.2f} s'
              .format(r['name'], r['spec'], r['N_adnf'], r['N_cdnf'], r['p_min'], r['p_max'], kind, r['t_v']))

    # the ProbStar signal can be inspected directly, e.g. the range of the outputs at the last step
    lb, ub = res['signal'][-1].getRanges()
    print('output ranges at step 100: T10 in [{:.3f}, {:.3f}], T30 in [{:.3f}, {:.3f}]'
          .format(lb[0], ub[0], lb[1], ub[1]))
    return res


if __name__ == '__main__':
    print('=================================================================')
    print('Tutorial: verifying your own linear system')
    print('=================================================================')
    tutorial_parse_spec()
    tutorial_verify()
    print('\n=================================================================')
    print('Tutorial completed')
    print('=================================================================')
