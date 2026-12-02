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
Tests of the general linear-system verifier
(StarV/verifier/krylov_func/linear_system_verifier.py, StarV-ICFEM2025-artifact).

Run from the StarV root directory:

    python3 tests/test_linear_system_verifier.py
"""

import json
import math
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, ROOT)

import numpy as np

from StarV.spec.dProbStarTL import AtomicPredicate, _ALWAYS_, _EVENTUALLY_, _LeftBracket_, _OR_
from StarV.verifier.krylov_func.linear_system_verifier import (load_config, main, parse_spec,
                                                               run_config, verify_linear_system)


class Test(object):
    def __init__(self):
        self.n_fails = 0
        self.n_tests = 0

    def check(self, name, fn):
        self.n_tests += 1
        try:
            fn()
            print('  [OK]   {}'.format(name))
        except Exception as e:          # noqa: BLE001 - report every failure
            self.n_fails += 1
            print('  [FAIL] {}: {}: {}'.format(name, type(e).__name__, e))


def t_parse_atomic():
    F = parse_spec('EVENTUALLY[0,4] x >= 4', ['x', 'y'])
    assert isinstance(F.formula[0], _EVENTUALLY_)
    assert (F.formula[0].start_time, F.formula[0].end_time) == (0, 4)
    P = F.formula[1]
    assert isinstance(P, AtomicPredicate)
    assert np.allclose(P.A, [-1, 0]) and np.allclose(P.b, [-4])          # -x <= -4


def t_parse_linear_expression():
    P = parse_spec('ALWAYS[0,end] 2*y1 - y2 + 0.5 <= y2 + 1e-1', ['y1', 'y2'], steps=10).formula[1]
    assert np.allclose(P.A, [2, -2]) and np.allclose(P.b, [-0.4])
    F = parse_spec('ALWAYS[0,end] y1 <= 1', ['y1'], steps=10)
    assert F.formula[0].end_time == 10


def t_parse_nested():
    F = parse_spec('ALWAYS[1,2] ( x <= 4 OR ( EVENTUALLY[2,3] x >= 4 ) )', ['x', 'y'])
    kinds = [type(t) for t in F.formula]
    assert kinds[:4] == [_ALWAYS_, _LeftBracket_, AtomicPredicate, _OR_], kinds
    assert len(F.formula) == 9


def t_parse_errors():
    for bad in ['EVENTUALLY[0,4] z >= 4', 'EVENTUALLY[4,1] x >= 4', 'EVENTUALLY[0,4] x = 4',
                'EVENTUALLY[0,9] x >= 4', 'EVENTUALLY(0,4) x >= 4']:
        try:
            parse_spec(bad, ['x', 'y'], steps=4)
        except ValueError:
            continue
        raise AssertionError('no error for {!r}'.format(bad))


def t_harmonic_api():
    # Example 1 of the ICFEM 2025 paper with the inputs given through B
    res = verify_linear_system(np.array([[0., 1.], [-1., 0.]]),
                               {'phi1': 'EVENTUALLY[0,4] x >= 4',
                                'phi2': 'ALWAYS[1,2] ( x <= 4 OR ( EVENTUALLY[2,3] x >= 4 ) )'},
                               x0_lb=[-6, 0], x0_ub=[-5, 1], h=math.pi / 4, steps=4,
                               B=np.eye(2), u_lb=[0.5, 0.5], u_ub=[0.5, 0.5],
                               C=np.eye(2), output_names=['x', 'y'], m=2,
                               method='arnoldi', projection='output')
    r1, r2 = res['results']
    assert len(res['signal']) == 5
    assert (r1['N_adnf'], r1['N_cdnf'], r2['N_adnf'], r2['N_cdnf']) == (5, 2, 9, 6)
    # published values 0.993713 and 0.995154 (Table 1); estimated numerically
    assert abs(r1['p_min'] - 0.9937) < 5e-3 and r1['exact']
    assert abs(r2['p_min'] - 0.9952) < 5e-3 and r2['exact']


def t_projection_modes_agree():
    # projecting on the output space (transposed dynamics) and on the initial
    # space must give the same reachable sets
    rng = np.random.default_rng(0)
    n = 30
    A = -np.eye(n) + 0.1 * rng.standard_normal((n, n))
    C = np.zeros((2, n))
    C[0, 0] = C[1, 5] = 1.0
    lb, ub = np.zeros(n), np.zeros(n)
    lb[:3], ub[:3] = 0.5, 1.0
    kw = dict(x0_lb=lb, x0_ub=ub, h=0.1, steps=10, C=C, m=4, method='arnoldi')
    Ro = verify_linear_system(A, 'EVENTUALLY[0,end] y1 >= 0.6', projection='output', **kw)
    Ri = verify_linear_system(A, 'EVENTUALLY[0,end] y1 >= 0.6', projection='initial', **kw)
    for So, Si in zip(Ro['signal'], Ri['signal']):
        assert np.allclose(So.V, Si.V, atol=1e-5)
    assert abs(Ro['results'][0]['p_min'] - Ri['results'][0]['p_min']) < 5e-3


def t_auto_lanczos_for_symmetric():
    n = 20
    A = -2 * np.eye(n) + np.eye(n, k=1) + np.eye(n, k=-1)
    lb, ub = np.zeros(n), np.zeros(n)
    lb[0], ub[0] = 0.9, 1.1
    res = verify_linear_system(A, 'ALWAYS[0,end] y1 <= 2', lb, ub, h=0.1, steps=5,
                               C=np.eye(n)[:1], m=4)
    assert res['settings']['method'] == 'lanczos'
    assert res['results'][0]['p_min'] > 0.9


def t_config_file_and_cli():
    cfg = os.path.join(ROOT, 'examples', 'linear_systems', 'harmonic_oscillator.json')
    kw = load_config(cfg)
    assert kw['A'].shape == (2, 2) and kw['B'].shape == (2, 2) and kw['steps'] == 4
    res = run_config(cfg)
    assert [r['N_cdnf'] for r in res['results']] == [2, 6]
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'res.json')
        assert main([cfg, '-o', out]) == 0
        with open(out) as f:
            data = json.load(f)
        assert data['results'][0]['name'] == 'phi1'


def t_config_ranges_and_npz():
    with tempfile.TemporaryDirectory() as d:
        n = 50
        A = -np.eye(n) + np.eye(n, k=1)
        np.savez(os.path.join(d, 'model.npz'), A=A, B=np.eye(n)[:, :2])
        cfg = {'model': {'file': 'model.npz'},
               'initial_state': {'default': [0, 0], 'ranges': [{'index': '0:5', 'interval': [0.1, 0.2]}]},
               'inputs': {'ranges': [{'index': 1, 'interval': [0.0, 0.1]}]},
               'outputs': {'a': 0, 'b': {'1': 1.0, '2': -1.0}},
               'time_step': 0.1, 'horizon': 1.0,
               'specifications': ['EVENTUALLY[0,end] a >= 0.15']}
        path = os.path.join(d, 'sys.json')
        with open(path, 'w') as f:
            json.dump(cfg, f)
        kw = load_config(path)
        assert kw['steps'] == 10 and kw['x0_lb'][4] == 0.1 and kw['x0_ub'][5] == 0.0
        assert kw['u_ub'][1] == 0.1 and np.allclose(kw['C'][1, :3], [0, 1, -1])
        res = run_config(path)
        assert res['settings']['dimension'] == n + 2
        assert 0.0 <= res['results'][0]['p_min'] <= res['results'][0]['p_max'] <= 1.0


if __name__ == '__main__':
    print('Testing the general linear-system verifier:')
    T = Test()
    T.check('parse an atomic predicate', t_parse_atomic)
    T.check('parse a linear expression and "end"', t_parse_linear_expression)
    T.check('parse a nested formula', t_parse_nested)
    T.check('reject malformed specifications', t_parse_errors)
    T.check('harmonic oscillator through the Python API', t_harmonic_api)
    T.check('output and initial projection agree', t_projection_modes_agree)
    T.check('Lanczos chosen for symmetric dynamics', t_auto_lanczos_for_symmetric)
    T.check('JSON configuration and command line', t_config_file_and_cli)
    T.check('JSON ranges, coefficients and .npz model', t_config_ranges_and_npz)
    print('Testing linear-system verifier: fails: {}, successfull: {}, total tests: {}'
          .format(T.n_fails, T.n_tests - T.n_fails, T.n_tests))
    sys.exit(1 if T.n_fails else 0)
