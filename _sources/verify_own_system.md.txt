# Verifying your own system

The reproduction scripts in `artifacts/ICFEM2025_Massive_LS_ProbStarTL` hard-code the
benchmarks of the paper. The artifact also has a **general entry point**,
`StarV.verifier.krylov_func.linear_system_verifier`, for verifying any discrete-time linear
system against ProbStarTL specifications, without writing reachability code:

- on the **command line**, from a JSON description of the system:

  ```bash
  python3 verify_linear_system.py examples/linear_systems/harmonic_oscillator.json
  python3 verify_linear_system.py my_system.json -o results.json --plot reach.png
  # after `pip install -e .` the same command is also available as
  starv-verify my_system.json
  ```

- from **Python**, with `verify_linear_system(...)`.

Both run the pipeline of the paper (see [Architecture](architecture.md)): inputs folded into the
state, ProbStar of the uncertain initial set, Krylov reachability projected on the outputs, and
ADNF → CDNF → probability for each specification.

## The system

$$
\dot x = A x + B u, \qquad y = C x, \qquad x(0) \in [\underline{x}_0, \overline{x}_0],\quad
u \in [\underline{u}, \overline{u}]
$$

- $A$ ($n \times n$) is required; $B$ ($n \times k$) is optional. Inputs are constant over each
  step (they are folded into the state, giving a system of dimension $n + k$).
- Every uncertain initial state and input is a truncated Gaussian with mean at the centre of its
  interval and standard deviation (interval width)/(2·`sigma_factor`), `sigma_factor = 3` by
  default, exactly as in the experiments of the paper. Fixed values use `lb = ub`.
- $C$ ($p \times n$) selects the **outputs** the specifications talk about. Keep $p$ small: the
  reachability cost grows with the number of outputs (one Krylov simulation per output with the
  default `projection = "output"`), not with $n$.

## Specifications

Specifications are text, parsed by `parse_spec` and mapped one-to-one to the operators of
`StarV.spec.dProbStarTL`:

| text | meaning |
|---|---|
| `EVENTUALLY[a,b] φ` | φ holds at some step in $[a, b]$ |
| `ALWAYS[a,b] φ` | φ holds at every step in $[a, b]$ |
| `φ AND ψ`, `φ OR ψ` (also `&&`, `\|\|`) | conjunction, disjunction |
| `( ... )` | grouping / nesting |
| `2*y1 - y2 <= 0.5`, `x >= 4`, `y1 < y2 + 1` | linear atomic predicate over the output names |

Time bounds are **step indices** ($t = k h$); `end` stands for the last step. Negation is written
by flipping the inequality. Examples from the paper:

```text
EVENTUALLY[0,4] x >= 4
ALWAYS[1,2] ( x <= 4 OR ( EVENTUALLY[2,3] x >= 4 ) )
EVENTUALLY[0,200] y1 >= 0.1 OR y2 >= 0.15
EVENTUALLY[100,200] ( y1 <= 0.1 OR ( ALWAYS[100,200] y1 >= 0.1 ) )
```

A temporal operator applies to everything on its right up to the closing bracket of its group,
following the ProbStarTL semantics of `dProbStarTL.Formula`.

## JSON configuration

```json
{
  "name": "MNA5 circuit",
  "model": {"file": "StarV/util/data/lodes/MNA_5.mat", "A": "A", "B": "B"},
  "initial_state": {
    "default": [0, 0],
    "ranges": [{"index": "0:10", "interval": [0.0002, 0.00025]}]
  },
  "inputs": {
    "ranges": [{"index": "0:5", "interval": [0.1, 0.1]},
               {"index": "5:9", "interval": [0.2, 0.2]}]
  },
  "outputs": {"y1": 0, "y2": 1},
  "time_step": 0.1,
  "steps": 200,
  "specifications": {
    "phi1": "EVENTUALLY[0,200] y1 >= 0.1 OR y2 >= 0.15",
    "phi2": "ALWAYS[0,200] y1 <= 0.1"
  },
  "krylov": {"m": 10, "target_error": 1e-6, "method": "auto", "projection": "auto"}
}
```

| key | content |
|---|---|
| `model` | `{"file": ".mat" or ".npz", "A": var, "B": var, "C": var}` (variable names in the file; sparse matrices are accepted), or the matrices inline: `{"A": [[...]], "B": [[...]]}`. Relative paths are resolved from the JSON file, then from the StarV root. |
| `initial_state`, `inputs` | `{"lb": [...], "ub": [...]}`, or `{"default": [lb, ub], "ranges": [{"index": i \| "a:b" \| [i, j], "interval": [lb, ub]}]}` for large systems |
| `outputs` | `{"name": state_index}` or `{"name": {"i": coeff, ...}}` (a row of $C$); `"model"` uses the `C` of the model file |
| `time_step`, `steps` / `horizon` | step size $h$ and number of steps (or horizon $T = h \cdot$ steps) |
| `specifications` | list or `{"name": "formula"}` |
| `krylov` | `m` (initial Krylov dimension), `target_error`, `samples`, `tolerance`, `method` (`arnoldi`, `lanczos`, `auto` = Lanczos for symmetric dynamics), `projection` (`output`, `initial`, `auto`) |
| `sigma_factor` | standard deviations between interval centre and bounds (default 3) |

The command prints one row per specification with $N_{adnf}$, $N_{cdnf}$, $p_{\min}$,
$p_{\max}$ (equal, *exact*, when the CDNF has at most ten disjuncts; otherwise optimistic
*bounds*) and the reachability / checking / total times. `-o` writes the same as JSON;
`--plot` draws the reachable sets of the first two outputs.

Two ready-made configurations are in `examples/linear_systems/`: `harmonic_oscillator.json`
(Example 1 of the paper, under a second) and `mna5.json` (the 10,922-dimensional MNA5 benchmark,
about 25 s and 32 GB of RAM); both give the same results as the reproduction scripts.

## Python API

```python
import numpy as np
from StarV.verifier.krylov_func.linear_system_verifier import verify_linear_system

n = 1000                                   # heat rod with a heater at cell 0
A = 0.5 * (np.diag(-2.0 * np.ones(n)) + np.diag(np.ones(n - 1), 1) + np.diag(np.ones(n - 1), -1))
A[-1, -1] = -0.5
B = np.zeros((n, 1)); B[0, 0] = 1.0
x0_lb, x0_ub = np.zeros(n), np.zeros(n); x0_lb[:20], x0_ub[:20] = 0.9, 1.1
C = np.zeros((2, n)); C[0, 10] = C[1, 30] = 1.0

res = verify_linear_system(A, {'phi1': 'ALWAYS[50,end] T10 >= 0.6'}, x0_lb, x0_ub,
                           h=1.0, steps=100, B=B, u_lb=[0.0], u_ub=[0.1],
                           C=C, output_names=['T10', 'T30'], m=10)
print(res['results'][0])      # N_adnf, N_cdnf, p_min, p_max, exact, t_r, t_c, t_v
R = res['signal']             # the ProbStar signal R_0 .. R_100 on (T10, T30)
```

The complete example is `tutorials/probstar_temporal_logic/tutorial_verify_your_own_system.py`;
the tests are in `tests/test_linear_system_verifier.py`. See the API reference of
{py:mod}`StarV.verifier.krylov_func.linear_system_verifier` for all parameters.

## Limitations

The entry point inherits the scope of the method: discrete-time LTI systems, inputs constant over
each step, bounded horizons, and linear atomic predicates; the `UNTIL` operator and negation of
compound formulas are not supported. The exact probability is computed for CDNFs with at most ten
disjuncts; long *always*/*eventually* windows over disjunctions can produce large CDNFs and long
checking times.
