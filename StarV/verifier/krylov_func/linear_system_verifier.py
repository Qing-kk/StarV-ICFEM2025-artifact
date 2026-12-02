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
General entry point for quantitative verification of linear systems.

Qing Liu, 12/2026 (StarV-ICFEM2025-artifact)

The ICFEM 2025 reproduction scripts hard-code every benchmark.  This module
lets users verify *their own* discrete-time linear time-invariant system
against ProbStarTL specifications, either from Python
(:func:`verify_linear_system`) or from a JSON configuration file on the
command line::

    python verify_linear_system.py examples/linear_systems/harmonic_oscillator.json

Pipeline (Algorithms 1 and 2 of the ICFEM 2025 paper):

1. the inputs ``u`` (held constant over each step) are folded into the state,
   ``x' = [A B; 0 0] [x; u]``, and the uncertain initial state / inputs given
   by interval bounds become a ProbStar whose predicate variables are Gaussian
   with mean at the interval centre and standard deviation
   ``(ub - lb) / (2 * sigma_factor)``, truncated to the interval;
2. the ProbStar signal ``R = (R_0, ..., R_steps)`` projected on the output
   space ``y = C x`` is computed with :func:`simReachKrylov` (Arnoldi or
   Lanczos, error-controlled Krylov dimension);
3. each specification is expanded into its abstract DNF, realised on ``R``
   (computable DNF) and its satisfaction probability bounds are computed.

Specification syntax (see :func:`parse_spec`)::

    EVENTUALLY[0,200] y1 >= 0.1 OR y2 >= 0.15
    ALWAYS[1,2] ( x <= 4 OR ( EVENTUALLY[2,3] x >= 4 ) )

Time bounds are step indices (``end`` = last step).  Atomic predicates are
linear inequalities over the output names, e.g. ``2*y1 - y2 <= 0.5``.  The
tokens are mapped one-to-one to the operators of :mod:`StarV.spec.dProbStarTL`
(``_EVENTUALLY_``, ``_ALWAYS_``, ``_AND_``, ``_OR_``, brackets,
``AtomicPredicate``), so formulas have exactly the semantics of that module.
"""

import argparse
import contextlib
import io
import json
import os
import re
import sys
import time

import numpy as np

from StarV.set.star import Star
from StarV.set.probstar import ProbStar
from StarV.spec.dProbStarTL import (AtomicPredicate, Formula, _ALWAYS_, _AND_,
                                    _EVENTUALLY_, _LeftBracket_, _OR_,
                                    _RightBracket_)
from StarV.verifier.krylov_func.simKrylov_with_projection import (
    combine_mats, is_symmetric, simReachKrylov)

__all__ = ['parse_spec', 'make_initial_probstar', 'verify_linear_system',
           'load_config', 'run_config', 'main']


# ---------------------------------------------------------------------------
# specification parser
# ---------------------------------------------------------------------------

_TEMPORAL_RE = re.compile(r'(EVENTUALLY|ALWAYS)\s*\[\s*(\w+)\s*,\s*(\w+)\s*\]', re.IGNORECASE)
_SPLIT_RE = re.compile(r'((?:EVENTUALLY|ALWAYS)\s*\[[^\]]*\]|\bAND\b|\bOR\b|&&|\|\||\(|\))', re.IGNORECASE)
_CMP_RE = re.compile(r'(<=|>=|<|>)')
_TERM_RE = re.compile(r'^\s*(?:(?P<c1>[0-9.eE+-]+)\s*\*?\s*)?(?P<name>[A-Za-z_]\w*)\s*(?:\*\s*(?P<c2>[0-9.eE+-]+))?\s*$')


def _parse_bound(tok, steps, spec):
    if tok.lower() in ('end', 'n', 't'):
        if steps is None:
            raise ValueError("'{}' used in '{}' but the number of steps is unknown".format(tok, spec))
        return int(steps)
    try:
        return int(tok)
    except ValueError:
        raise ValueError("invalid time bound '{}' in '{}': use a step index or 'end'".format(tok, spec))


def _linear_side(expr, names, spec):
    """Return (coefficient vector, constant) of a linear expression."""
    coef = np.zeros(len(names))
    const = 0.0
    expr = expr.replace(' ', '')
    if expr == '':
        raise ValueError("empty side of an inequality in '{}'".format(spec))
    # split into signed terms, keeping exponents such as 1e-3 intact
    terms = re.findall(r'[+-]?(?:[^+-]|(?<=[eE])[+-])+', expr)
    for term in terms:
        sign = -1.0 if term.startswith('-') else 1.0
        body = term.lstrip('+-')
        try:
            const += sign * float(body)
            continue
        except ValueError:
            pass
        m = _TERM_RE.match(body)
        if m is None or m.group('name') not in names:
            raise ValueError("cannot parse term '{}' in '{}'; outputs are {}".format(term, spec, list(names)))
        c = 1.0
        if m.group('c1'):
            c *= float(m.group('c1'))
        if m.group('c2'):
            c *= float(m.group('c2'))
        coef[names.index(m.group('name'))] += sign * c
    return coef, const


def _atomic(text, names, spec):
    parts = _CMP_RE.split(text)
    if len(parts) != 3:
        raise ValueError("'{}' in '{}' is not a linear inequality (use <=, >=, < or >)".format(text.strip(), spec))
    lhs, op, rhs = parts
    cl, kl = _linear_side(lhs, names, spec)
    cr, kr = _linear_side(rhs, names, spec)
    a, b = cl - cr, kr - kl            # a . y  op  b
    if op in ('>=', '>'):
        a, b = -a, -b                  # StarV predicates are  a . y <= b
    if not np.any(a):
        raise ValueError("'{}' in '{}' does not mention any output".format(text.strip(), spec))
    return AtomicPredicate(a.astype(float) + 0.0, np.array([float(b) + 0.0]))   # + 0.0 drops -0.0


def parse_spec(spec, output_names, steps=None):
    """Parse a ProbStarTL formula given as text into a :class:`Formula`.

    Args:
        spec: e.g. ``'ALWAYS[0,end] y1 <= 0.1 AND y2 <= 0.2'``.
        output_names: names of the outputs, in the order of the rows of the
            output matrix; atomic predicates are linear in these names.
        steps: number of time steps (needed only when ``end`` is used).

    Returns:
        :class:`StarV.spec.dProbStarTL.Formula`
    """
    names = list(output_names)
    tokens = []
    for piece in _SPLIT_RE.split(spec):
        if piece is None or piece.strip() == '':
            continue
        p = piece.strip()
        up = p.upper()
        t = _TEMPORAL_RE.fullmatch(p)
        if t:
            op, a, b = t.group(1).upper(), _parse_bound(t.group(2), steps, spec), _parse_bound(t.group(3), steps, spec)
            if b <= a:
                raise ValueError("empty interval [{},{}] in '{}'".format(a, b, spec))
            if steps is not None and b > steps:
                raise ValueError("interval [{},{}] in '{}' exceeds the {} computed steps".format(a, b, spec, steps))
            tokens.append(_EVENTUALLY_(a, b) if op == 'EVENTUALLY' else _ALWAYS_(a, b))
        elif up in ('AND', '&&'):
            tokens.append(_AND_())
        elif up in ('OR', '||'):
            tokens.append(_OR_())
        elif p == '(':
            tokens.append(_LeftBracket_())
        elif p == ')':
            tokens.append(_RightBracket_())
        elif up.startswith(('EVENTUALLY', 'ALWAYS')):
            raise ValueError("malformed temporal operator '{}' in '{}'; use e.g. EVENTUALLY[0,10]".format(p, spec))
        else:
            tokens.append(_atomic(p, names, spec))
    if not tokens:
        raise ValueError('empty specification')
    return Formula(tokens)


# ---------------------------------------------------------------------------
# model construction
# ---------------------------------------------------------------------------

def make_initial_probstar(lb, ub, sigma_factor=3.0):
    """ProbStar of a box ``[lb, ub]`` with truncated Gaussian predicate variables.

    The mean is the centre of each interval and the standard deviation
    ``(ub - lb) / (2 * sigma_factor)`` (i.e. the interval is +/- sigma_factor
    standard deviations), as in the ICFEM 2025 experiments.
    """
    lb = np.asarray(lb, dtype=float).ravel()
    ub = np.asarray(ub, dtype=float).ravel()
    X0 = Star(lb, ub)
    mu = 0.5 * (X0.pred_lb + X0.pred_ub)
    sig = np.maximum((mu - X0.pred_lb) / sigma_factor, 1e-10)
    return ProbStar(X0.V, X0.C, X0.d, mu, np.diag(np.square(sig)), X0.pred_lb, X0.pred_ub)


def _dense(M):
    if M is None:
        return None
    if hasattr(M, 'toarray'):
        M = M.toarray()
    return np.atleast_2d(np.asarray(M, dtype=float))


def verify_linear_system(A, specs, x0_lb, x0_ub, h, steps, B=None, u_lb=None, u_ub=None,
                         C=None, output_names=None, m=4, target_error=1e-6, samples=51,
                         tolerance=1e-9, method='auto', projection='auto', sigma_factor=3.0,
                         verbose=False):
    """Quantitative verification of ``x' = A x + B u``, ``y = C x``.

    Args:
        A: (n, n) state matrix (numpy array or scipy sparse matrix).
        specs: a specification or a list / dict of specifications; each is a
            string (see :func:`parse_spec`) or a :class:`Formula`.
        x0_lb, x0_ub: (n,) bounds of the uncertain initial state.
        h: time step; steps: number of steps (horizon ``T = h * steps``).
        B: optional (n, k) input matrix; the inputs are constant over each
            step and uncertain within ``[u_lb, u_ub]``.
        C: (p, n) output matrix; the specifications refer to ``y = C x``.
            Defaults to the identity (all states), which is only practical for
            small systems.
        output_names: names of the outputs (default ``y1 .. yp``).
        m: initial Krylov dimension; target_error: bound on the Krylov
            approximation error; samples / tolerance: parameters of the
            a-posteriori error estimate and of the iteration.
        method: ``'arnoldi'``, ``'lanczos'`` (symmetric dynamics) or ``'auto'``.
        projection: ``'output'`` (simulate the rows of ``C`` with the
            transposed dynamics), ``'initial'`` (simulate the columns of the
            initial set) or ``'auto'`` (the smaller of the two).
        sigma_factor: number of standard deviations from the interval centre to
            its bounds.
        verbose: print the progress messages of the reachability engine.

    Returns:
        dict with ``'signal'`` (list of ProbStar, projected on the outputs),
        ``'reach_time'`` and ``'results'`` (one dict per specification with
        ``name, spec, N_adnf, N_cdnf, p_min, p_max, exact, t_r, t_c, t_v``).
    """
    A = _dense(A)
    n = A.shape[0]
    assert A.shape == (n, n), 'error: A must be square'
    x0_lb = np.asarray(x0_lb, dtype=float).ravel()
    x0_ub = np.asarray(x0_ub, dtype=float).ravel()
    assert x0_lb.shape == (n,) and x0_ub.shape == (n,), 'error: x0 bounds must have {} entries'.format(n)

    B = _dense(B)
    if B is not None and B.size > 0:
        assert B.shape[0] == n, 'error: B must have {} rows'.format(n)
        k = B.shape[1]
        u_lb = np.zeros(k) if u_lb is None else np.asarray(u_lb, dtype=float).ravel()
        u_ub = u_lb.copy() if u_ub is None else np.asarray(u_ub, dtype=float).ravel()
        assert u_lb.shape == (k,) and u_ub.shape == (k,), 'error: input bounds must have {} entries'.format(k)
        M = combine_mats(A, B)
        lb, ub = np.concatenate([x0_lb, u_lb]), np.concatenate([x0_ub, u_ub])
    else:
        k = 0
        M, lb, ub = A, x0_lb, x0_ub

    C = np.eye(n) if C is None else _dense(C)
    assert C.shape[1] == n, 'error: C must have {} columns'.format(n)
    p = C.shape[0]
    O = np.hstack([C, np.zeros((p, k))]) if k else C
    names = list(output_names) if output_names is not None else ['y{}'.format(i + 1) for i in range(p)]
    assert len(names) == p, 'error: {} output names for {} outputs'.format(len(names), p)

    R0 = make_initial_probstar(lb, ub, sigma_factor)
    I = R0.V

    method = method.lower()
    if method == 'auto':
        method = 'lanczos' if is_symmetric(M) else 'arnoldi'
    if method not in ('arnoldi', 'lanczos'):
        raise ValueError("method must be 'arnoldi', 'lanczos' or 'auto'")
    projection = projection.lower()
    if projection == 'auto':
        projection = 'output' if p <= I.shape[1] else 'initial'
    if projection not in ('output', 'initial'):
        raise ValueError("projection must be 'output', 'initial' or 'auto'")

    if isinstance(specs, (str, Formula)):
        specs = {'phi1': specs}
    elif isinstance(specs, (list, tuple)):
        specs = {'phi{}'.format(i + 1): s for i, s in enumerate(specs)}
    formulas = {}
    for name, s in specs.items():
        formulas[name] = (s, parse_spec(s, names, steps) if isinstance(s, str) else s)

    sink = None if verbose else io.StringIO()
    t0 = time.time()
    with (contextlib.nullcontext() if verbose else contextlib.redirect_stdout(sink)):
        R, _ = simReachKrylov(M, R0, h, int(steps), m, samples, tolerance, target_error=target_error,
                              initial_space=I, output_space=O,
                              use_arnoldi=(method == 'arnoldi'),
                              use_init_space=(projection == 'initial'))
    t_r = time.time() - t0

    results = []
    for name, (text, F) in formulas.items():
        t1 = time.time()
        with (contextlib.nullcontext() if verbose else contextlib.redirect_stdout(sink)):
            adnf = F.getDynamicFormula()
            _, p_max, p_min, n_cdnf = adnf.evaluate(R)
        t_c = time.time() - t1
        results.append({'name': name, 'spec': text if isinstance(text, str) else str(text),
                        'N_adnf': int(adnf.length), 'N_cdnf': int(n_cdnf),
                        'p_min': float(p_min), 'p_max': float(p_max),
                        'exact': bool(np.isclose(p_min, p_max)),
                        't_r': t_r, 't_c': t_c, 't_v': t_r + t_c})

    return {'signal': R, 'reach_time': t_r, 'results': results,
            'settings': {'dimension': M.shape[0], 'outputs': names, 'method': method,
                         'projection': projection, 'h': h, 'steps': int(steps)}}


# ---------------------------------------------------------------------------
# JSON configuration and command line
# ---------------------------------------------------------------------------

def _indices(spec, size):
    if isinstance(spec, int):
        return [spec]
    if isinstance(spec, list):
        return [int(i) for i in spec]
    if isinstance(spec, str) and ':' in spec:
        a, b = spec.split(':', 1)
        return list(range(int(a) if a else 0, int(b) if b else size))
    return [int(spec)]


def _bounds(cfg, size, what):
    """Bounds from {"default": [lb, ub], "ranges": [{"index": ..., "interval": [lb, ub]}]}
    or from explicit {"lb": [...], "ub": [...]}."""
    if cfg is None:
        z = np.zeros(size)
        return z, z.copy()
    if 'lb' in cfg:
        lb = np.asarray(cfg['lb'], dtype=float)
        ub = np.asarray(cfg.get('ub', cfg['lb']), dtype=float)
        if lb.shape != (size,) or ub.shape != (size,):
            raise ValueError('{}: lb/ub must have {} entries'.format(what, size))
        return lb, ub
    d = cfg.get('default', [0.0, 0.0])
    lb, ub = np.full(size, float(d[0])), np.full(size, float(d[1]))
    for r in cfg.get('ranges', []):
        idx = _indices(r['index'], size)
        lo, hi = r['interval']
        if min(idx) < 0 or max(idx) >= size:
            raise ValueError('{}: index {} out of range 0..{}'.format(what, r['index'], size - 1))
        lb[idx], ub[idx] = float(lo), float(hi)
    return lb, ub


def _resolve(path, base):
    if os.path.isabs(path) or os.path.exists(path):
        return path
    cand = os.path.join(base, path)
    if os.path.exists(cand):
        return cand
    # paths relative to the root of the StarV checkout
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
    cand2 = os.path.join(root, path)
    return cand2 if os.path.exists(cand2) else cand


def _load_matrices(model, base):
    if 'file' not in model:
        return {key: model[key] for key in ('A', 'B', 'C') if key in model}
    path = _resolve(model['file'], base)
    keys = {key: model.get(key, key) for key in ('A', 'B', 'C')}
    if path.endswith('.mat'):
        from scipy.io import loadmat
        data = loadmat(path)
    elif path.endswith('.npz'):
        data = dict(np.load(path))
    else:
        raise ValueError('model file must be .mat or .npz: {}'.format(path))
    out = {}
    for key, var in keys.items():
        if var in data:
            out[key] = data[var]
        elif key == 'A' or key in model:
            raise ValueError("variable '{}' not found in {}".format(var, path))
    return out


def load_config(path):
    """Read a JSON configuration and return the keyword arguments of
    :func:`verify_linear_system` (plus ``'name'``)."""
    with open(path) as f:
        cfg = json.load(f)
    base = os.path.dirname(os.path.abspath(path))
    mats = _load_matrices(cfg['model'], base)
    A = _dense(mats['A'])
    n = A.shape[0]
    B = _dense(mats.get('B'))
    k = 0 if B is None else B.shape[1]

    x0_lb, x0_ub = _bounds(cfg.get('initial_state'), n, 'initial_state')
    u_lb, u_ub = _bounds(cfg.get('inputs'), k, 'inputs') if k else (None, None)

    out = cfg.get('outputs')
    if out is None or out == 'model':
        C = _dense(mats['C']) if 'C' in mats else None
        names = None
    else:
        names, rows = [], []
        for nm, d in out.items():
            row = np.zeros(n)
            if isinstance(d, int):
                row[d] = 1.0
            elif isinstance(d, dict):
                for i, c in d.items():
                    row[int(i)] = float(c)
            else:
                row[:] = np.asarray(d, dtype=float)
            names.append(nm)
            rows.append(row)
        C = np.vstack(rows)

    h = float(cfg['time_step'])
    steps = int(cfg['steps']) if 'steps' in cfg else int(round(float(cfg['horizon']) / h))
    kr = cfg.get('krylov', {})
    return {'name': cfg.get('name', os.path.splitext(os.path.basename(path))[0]),
            'A': A, 'B': B, 'C': C, 'output_names': names,
            'x0_lb': x0_lb, 'x0_ub': x0_ub, 'u_lb': u_lb, 'u_ub': u_ub,
            'h': h, 'steps': steps, 'specs': cfg['specifications'],
            'm': int(kr.get('m', 4)), 'target_error': float(kr.get('target_error', 1e-6)),
            'samples': int(kr.get('samples', 51)), 'tolerance': float(kr.get('tolerance', 1e-9)),
            'method': kr.get('method', 'auto'), 'projection': kr.get('projection', 'auto'),
            'sigma_factor': float(cfg.get('sigma_factor', 3.0))}


def run_config(path, verbose=False):
    """Verify the system described by a JSON configuration file."""
    kwargs = load_config(path)
    name = kwargs.pop('name')
    res = verify_linear_system(verbose=verbose, **kwargs)
    res['name'] = name
    return res


def _print_results(res):
    from tabulate import tabulate
    s = res['settings']
    print('Model: {}  (dimension {}, outputs {}, {} steps of {}, {} / {} space)'.format(
        res.get('name', ''), s['dimension'], ', '.join(s['outputs']), s['steps'], s['h'],
        s['method'], s['projection']))
    rows = [[r['name'], r['spec'], r['N_adnf'], r['N_cdnf'], '{:.6f}'.format(r['p_min']),
             '{:.6f}'.format(r['p_max']), 'exact' if r['exact'] else 'bounds',
             '{:.3f}'.format(r['t_r']), '{:.3f}'.format(r['t_c']), '{:.3f}'.format(r['t_v'])]
            for r in res['results']]
    print(tabulate(rows, headers=['name', 'specification', 'N_adnf', 'N_cdnf', 'p_min', 'p_max',
                                  '', 't_r (s)', 't_c (s)', 't_v (s)']))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Quantitative verification of a linear system against ProbStarTL '
                    'specifications (StarV, ICFEM 2025 artifact).')
    ap.add_argument('config', help='JSON configuration file (see examples/linear_systems/)')
    ap.add_argument('-o', '--output', help='write the results to this JSON file')
    ap.add_argument('--plot', help='save a plot of the reachable sets of the first two outputs to this PNG file')
    ap.add_argument('-v', '--verbose', action='store_true', help='show the progress of the reachability engine')
    args = ap.parse_args(argv)

    res = run_config(args.config, verbose=args.verbose)
    _print_results(res)

    if args.output:
        with open(args.output, 'w') as f:
            json.dump({'name': res['name'], 'settings': res['settings'], 'results': res['results']}, f, indent=2)
        print('results written to {}'.format(args.output))
    if args.plot:
        import matplotlib
        matplotlib.use('Agg')
        from matplotlib import pyplot as plt
        from StarV.util.plot import plot_probstar
        R = res['signal']
        if R[0].dim < 2:
            print('--plot needs at least two outputs; skipped')
        else:
            P2 = np.zeros((2, R[0].dim))
            P2[0, 0] = P2[1, 1] = 1.0
            names = res['settings']['outputs']
            plot_probstar(R, dir_mat=P2, dir_vec=np.zeros(2), show_prob=False,
                          label=(names[0], names[1]), show=False)
            plt.savefig(args.plot, dpi=150, bbox_inches='tight')
            print('plot written to {}'.format(args.plot))
    return 0


if __name__ == '__main__':
    sys.exit(main())
