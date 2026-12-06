<p align="right">
<a href=""><img src="./v2a2_logo.png" width="10%"></a>
</p>

# StarV artifact — Quantitative Verification for Temporal Properties of Massive Linear Systems (ICFEM 2025)

**Artifact:** [StarV-ICFEM2025-artifact](https://github.com/Qing-kk/StarV-ICFEM2025-artifact)
**Paper:** Q. Liu, Y. Li, S. W. Choi, L. V. Nguyen, H.-D. Tran. *Quantitative Verification for Temporal
Properties of Massive Linear Systems.* ICFEM 2025, LNCS 16229, pp. 305–328.
[doi:10.1007/978-981-95-4213-0_17](https://doi.org/10.1007/978-981-95-4213-0_17)
(a copy is included: `Quantitative_Verification_for_Temporal_Properties_of_Massive_Linear_Systems.pdf`)
**Documentation:** online at <https://qing-kk.github.io/StarV-ICFEM2025-artifact/> (user guide + API reference, built with Sphinx from `docs/`;
see [Documentation](#documentation)) and the user manual `manual.pdf`
**Source code:** <https://github.com/V2A2/StarV> · **Archive:** <https://doi.org/10.5281/zenodo.24880844>

This artifact is a snapshot of the **StarV** verification tool together with the scripts, benchmark
models, Docker image and documentation needed to reproduce every table and figure of the ICFEM 2025 paper.
It provides *quantitative* (probabilistic) verification of *temporal* properties of discrete-time linear
systems with up to ~10,000 state variables, using

* **Probabilistic Star sets (ProbStars)** as the set representation of uncertain initial states,
* a **Krylov-subspace reachability engine** (Arnoldi / Lanczos iterations with initial- and output-space
  projection) that computes a *ProbStar signal*, i.e. the sequence of probabilistic reachable sets, and
* **ProbStar Temporal Logic (ProbStarTL)** to express specifications and compute lower/upper bounds on the
  probability that the system satisfies them.

* Operating system: Ubuntu 20.04/22.04/24.04 (tested); any Linux with Docker; macOS (Conda or Docker
  Desktop) and Windows (Docker Desktop or WSL 2), see [Installation](#installation)
* Python: 3.11 (tested; Python 3.13 and newer are not supported)
* Hardware used for the paper: Intel Core i7-10700 CPU, 32 GB RAM; 8 cores
* Dependencies: see `requirements.txt` (gurobipy, glpk, pycddlib, polytope, pypoman, tabulate,
  matplotlib, numpy, scipy, ipyparallel, torchvision, plotly, onnx, onnx2pytorch, onnxruntime,
  scikit-learn, pandas)

<p align="center">
<a href=""><img src="./overview.png" width="90%"></a>
</p>

## What is new in this artifact (relation to earlier StarV releases)

This artifact builds on **StarV**, the qualitative and quantitative verification tool for learning-enabled
systems presented at CAV 2025 (*StarV: A Qualitative and Quantitative Verification Tool for Learning-enabled
Systems*, Tran et al.). StarV provides the foundation this artifact relies on: the set representations
(Star, ProbStar, ImageStar, SparseStar), the reachability engines for deep neural networks and
neural-network control systems, and ProbStar temporal logic (ProbStarTL) with its quantitative
verification of closed-loop systems such as adaptive cruise control and emergency braking. On top of
that foundation, this artifact adds the components developed for the ICFEM 2025 paper, which extend
StarV from learning-enabled systems to linear systems with thousands of state variables:

| Component | Where | Purpose |
|---|---|---|
| Krylov-subspace simulation with projection | `StarV/verifier/krylov_func/simKrylov_with_projection.py` | `simReachKrylov`: ProbStar signal of an LTI system using initial/output-space projection, transposed dynamics and auto-tuned Krylov dimension (Algorithm 1 of the paper) |
| Arnoldi and Lanczos iterations | `StarV/verifier/krylov_func/arnoldi_lanzcos.py` | orthonormal Krylov bases with early termination and projection |
| A-posteriori error bound | `StarV/verifier/krylov_func/krylov_compute_error.py` | chooses the number of Krylov iterations for a target error |
| Probabilistic safety verification of linear systems | `StarV/verifier/krylov_func/LCS_verifier.py` | `quantiVerifier_LCS`: probability of reaching an unsafe set along the signal |
| ProbStarTL for linear systems | `StarV/spec/dProbStarTL.py` | abstract DNF, realisation to computable DNF on a ProbStar signal, exact / approximate satisfaction probability (Algorithm 2) |
| Large-scale benchmarks | `StarV/util/load.py`, `StarV/util/data/lodes/` | loaders for Motor (MCS), Building, PDE, ISS, Beam, MNA1, FOM, MNA5 and Heat3D |
| Reproduction scripts | `artifacts/ICFEM2025_Massive_LS_ProbStarTL/` | regenerate Table 1, Figure 1, Table 3 and Table 4 of the paper |
| Tutorials | `tutorials/probstar_temporal_logic/` | step-by-step ProbStarTL verification of a linear system and of a learning-enabled system |
| **General entry point (new)** | `verify_linear_system.py`, `StarV/verifier/krylov_func/linear_system_verifier.py`, `examples/linear_systems/` | verify **any** linear system (not only the paper's benchmarks) from a JSON file or from Python; specifications written as text, e.g. `EVENTUALLY[0,200] y1 >= 0.1 OR y2 >= 0.15` (see [Verifying your own system](#verifying-your-own-system)) |
| Tests | `tests/test_icfem2025_artifact.py`, `tests/test_linear_system_verifier.py` | smoke test of the whole pipeline (imports, package layout, harmonic example); tests of the general entry point |

StarV-ICFEM2025-artifact turns the reproduction package of the ICFEM 2025 paper into reusable software: it adds the
general entry point for verifying user-supplied systems, the Sphinx documentation in `docs/` and tests,
and fixes an installation failure on case-insensitive file systems.

## File structure

The Zenodo record consists of four files:

| File | Content |
|---|---|
| `StarV-ICFEM2025-artifact.zip` | the artifact: source code, benchmark models, scripts, tests, tutorials, documentation sources, user manual (unpacks to the `StarV` directory below) |
| `icfem_artifact_image.tar` | pre-built Docker image (see [Installation](#installation)) |
| `README.md` | this file |
| `Quantitative_Verification_for_Temporal_Properties_of_Massive_Linear_Systems.pdf` | the ICFEM 2025 paper |

The README and the paper are uploaded separately so that they can be read on Zenodo without
downloading the archive; both are also included in the archive. The Docker image is not
in the archive: download it and place it in the `StarV` directory if you want to use it.

The archive unpacks to:

```
StarV (root directory)
│    README.md                   (this file)
│    manual.pdf                  (user manual)
│    Quantitative_Verification_for_Temporal_Properties_of_Massive_Linear_Systems.pdf
│    requirements.txt, setup.py
│    toy_example.sh              (Phase I quick check: Table 1)
│    verify_linear_system.py     (verify your own linear system from a JSON file)
│    icfem_artifact_image.tar    (not in the archive: the Docker image downloaded from Zenodo goes here)
│    gurobi.lic                  (not in the archive: your Gurobi WLS licence, only for building the Docker image)
└───.devcontainer                (Dockerfile, build_docker.sh, launch_docker.sh)
└───StarV                        (the Python package)
│   └───set        Star, ProbStar, SparseStar, ImageStar ...
│   └───spec       dProbStarTL.py  (ProbStar temporal logic)
│   └───verifier   verifier.py, krylov_func/ (Krylov reachability for linear systems)
│   └───util       load.py (benchmark loaders), plot.py, data/lodes/*.mat (benchmark models)
│   └───layer, net, nncs, fun, plant   (neural-network and control-system verification)
└───artifacts
│   └───ICFEM2025_Massive_LS_ProbStarTL
│       │   ICFEM2025_Reproduce_All.sh       (everything below, ~35 min)
│       │   ICFEM2025_Harmonic_Tab1.py       (Table 1)
│       │   ICFEM2025_Harmonic_Fig1.py       (Figure 1)
│       │   ICFEM2025_Run_All_Benchmarks.py  (Tables 3 and 4)
│       └───results/                        (raw results, created when the scripts run)
└───examples/linear_systems      (JSON descriptions: harmonic_oscillator.json, mna5.json)
└───docs                         (Sphinx documentation sources)
└───tests                        (unit tests and the artifact smoke test)
└───tutorials                    (scripts matching the user manual)
```

## Installation

Network access is required during installation to download Python packages and to obtain a Gurobi
licence. Gurobi offers free academic licences at
<https://www.gurobi.com/academia/academic-program-and-licenses/>.

There are three ways to run the artifact:

| Option | Gurobi licence needed | When to use |
|---|---|---|
| A. Pre-built Docker image (`icfem_artifact_image.tar`) | Web License Service (WLS) licence | fastest; recommended for reviewers |
| B. Build the Docker image yourself | WLS licence | if the pre-built image cannot be loaded |
| C. Local Conda environment (Linux, macOS) | Named-User licence | development, or if Docker is not available |

### Option A: pre-built Docker image (recommended)

Place `icfem_artifact_image.tar` (downloaded from Zenodo) in the StarV root directory, then on a first
terminal:

```bash
docker load -i icfem_artifact_image.tar
docker run --rm -v ".:/work" -it starv-artifact:latest bash
```

The image contains Python 3.11 and Gurobi but **no Gurobi licence**. Request a Gurobi *Web License
Service (WLS)* licence (<https://portal.gurobi.com/iam/licenses/>) and copy it into the running container
from a second terminal:

```bash
docker ps                               # note the CONTAINER ID of starv-artifact:latest
docker cp {PATH_TO_YOUR}/gurobi.lic {CONTAINER_ID}:/opt/gurobi/gurobi.lic
```

Continue in the first terminal. The container mounts the StarV root directory at `/work` and installs
it as an editable package (`pip install -e .`) on start-up, so the code you see on the host is the code
that runs. This start-up step also downloads and installs the Python dependencies of `requirements.txt`,
so the container needs internet access when it starts (a few minutes).

### Option B: build the Docker image

Put your WLS licence file `gurobi.lic` in the StarV root directory, then

```bash
sh .devcontainer/build_docker.sh      # builds the image starv-artifact
sh .devcontainer/launch_docker.sh     # starts a container with the root directory mounted at /work
```

### Option C: local Conda environment

**Step 1 — Gurobi.** Download Gurobi 11 from <https://www.gurobi.com/downloads/> (or
`wget https://packages.gurobi.com/11.0/gurobi11.0.2_linux64.tar.gz`), extract it under `~/opt/`
and add to `~/.bashrc` (replace `{PATH_TO_YOUR_HOME}` with the absolute path of your home directory):

```bash
export GUROBI_HOME="{PATH_TO_YOUR_HOME}/opt/gurobi1102/linux64"
export GRB_LICENSE_FILE="{PATH_TO_YOUR_HOME}/gurobi.lic"
export PATH="${PATH}:${GUROBI_HOME}/bin"
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH}:${GUROBI_HOME}/lib"
```

Run `source ~/.bashrc`, obtain a Named-User licence from the Gurobi academic page and run the
`grbgetkey` command shown there; save the resulting `gurobi.lic` at `GRB_LICENSE_FILE`.

**Step 2 — system packages and Conda environment.**

```bash
sudo apt-get install python3-dev python3-pip libgmp-dev libglpk-dev libgmp3-dev
conda create -n starv python=3.11
conda activate starv
```

**Step 3 — install StarV** (from the StarV root directory; this installs everything in
`requirements.txt`):

```bash
pip3 install -e .
```

#### Option C on macOS (Intel and Apple Silicon)

These steps follow the macOS instructions of the StarV repository (<https://github.com/V2A2/StarV>,
section *Installation*), adapted to this snapshot. Unlike the current StarV `main` branch, which falls
back to SciPy's HiGHS solver when Gurobi is missing, this snapshot calls Gurobi by default, so a Gurobi
licence is still needed. We have tested the artifact on Linux only; please report any macOS problem
to the contact address below.

**Step 1 — Gurobi.** Download the macOS installer of Gurobi 11 (`gurobi11.0.2_macos_universal2.pkg`)
from <https://www.gurobi.com/downloads/> and run it. Request a Named-User academic licence and run the
`grbgetkey` command shown on the licence page; accept the default location (`~/gurobi.lic`), where
`gurobipy` finds it.

**Step 2 — system packages and Conda environment** (Homebrew from <https://brew.sh>):

```bash
brew install gmp glpk
# Apple Silicon: let the compiler find the Homebrew headers when pycddlib/glpk are built
export CFLAGS="-I$(brew --prefix)/include" LDFLAGS="-L$(brew --prefix)/lib"
conda create -n starv python=3.11
conda activate starv
```

**Step 3 — install StarV** from the StarV root directory, as on Linux:

```bash
pip3 install -e .
python3 tests/test_icfem2025_artifact.py   # checks imports, file names and the harmonic example
```

**Docker on macOS.** Options A and B also work with Docker Desktop. The image is built for
`linux/amd64`; on Apple Silicon add `--platform linux/amd64` to `docker run` (it then runs under
emulation and is slower). The first submitted version of the artifact failed to run when extracted on macOS because
two files differed only in capitalisation; this is fixed.

#### Windows

Use Docker Desktop (Options A or B), or install Ubuntu under WSL 2 (`wsl --install`) and follow the
Linux instructions of Option C inside it.

## Quick check (Artifact Evaluation Phase I, ~1 minute)

From the StarV root directory (inside the container, or after `conda activate starv`):

```bash
python3 tests/test_icfem2025_artifact.py   # imports, package layout, harmonic example phi_1
sh toy_example.sh                          # Table 1 of the paper (harmonic oscillator, phi_1 and phi_2)
```

The first command prints `All ICFEM 2025 artifact smoke tests passed.`; the second prints Table 1 in
LaTeX format and writes it to `artifacts/ICFEM2025_Massive_LS_ProbStarTL/Table_1_Harmonic_results.tex`.

## Reproducing the results of the paper (Artifact Evaluation Phase II)

The experiments of the paper were run on an Intel Core i7-10700 CPU with 31.1 GiB memory under
64-bit Ubuntu 20.04.6 LTS. All results are written to `artifacts/ICFEM2025_Massive_LS_ProbStarTL/`
(tables as `.tex`, figures as `.png`); the raw data are stored in
`artifacts/ICFEM2025_Massive_LS_ProbStarTL/results/`.

```bash
python3 ./artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Harmonic_Fig1.py        # Figure 1   (~3 s)
python3 ./artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Harmonic_Tab1.py        # Table 1    (~1-10 s)
python3 ./artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Run_All_Benchmarks.py   # Tables 3, 4 (~35 min)
# or everything at once:
sh ./artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Reproduce_All.sh
```

Reproduced numbers may differ slightly from the paper:

1. the probability of a ProbStar is computed with the Genz/Botev method, a numerical integration of a
   truncated multivariate Gaussian with a small estimated relative error, so probabilities can differ in
   the last digits between runs, hardware and library versions;
2. timings depend on the machine; the ordering of the timings across models and specifications is
   what the paper discusses.

## Verifying your own system

The reproduction scripts hard-code the benchmarks of the paper. To verify **your own** linear system
$\dot x = Ax + Bu$, $y = Cx$ with uncertain initial states and inputs, describe it in a JSON file and run

```bash
python3 verify_linear_system.py examples/linear_systems/harmonic_oscillator.json   # < 1 s
python3 verify_linear_system.py examples/linear_systems/mna5.json                  # ~25 s, 32 GB RAM
python3 verify_linear_system.py my_system.json -o results.json --plot reach.png
starv-verify my_system.json                                   # same, after `pip install -e .`
```

A configuration gives the model (`.mat`/`.npz` file or inline matrices), interval bounds of the initial
state and inputs, the outputs, the step size and number of steps, and the specifications as text:

```json
"outputs": {"y1": 0, "y2": 1},
"time_step": 0.1, "steps": 200,
"specifications": {"phi1": "EVENTUALLY[0,200] y1 >= 0.1 OR y2 >= 0.15",
                   "phi3": "EVENTUALLY[100,200] ( y1 <= 0.1 OR ( ALWAYS[100,200] y1 >= 0.1 ) )"}
```

The same is available from Python:

```python
from StarV.verifier.krylov_func.linear_system_verifier import verify_linear_system
res = verify_linear_system(A, {'phi1': 'ALWAYS[50,end] T10 >= 0.6'}, x0_lb, x0_ub, h=1.0, steps=100,
                           B=B, u_lb=[0.0], u_ub=[0.1], C=C, output_names=['T10', 'T30'], m=10)
```

The output is one row per specification with $N_{adnf}$, $N_{cdnf}$, $p_{\min}$, $p_{\max}$ and the
timings. The configuration format and the specification syntax are documented in `docs/verify_own_system.md`
(page *Verifying your own system* of the Sphinx documentation); a complete example on a 1,000-cell heat
rod is `tutorials/probstar_temporal_logic/tutorial_verify_your_own_system.py`.

## Documentation

* **Sphinx documentation**, online at <https://qing-kk.github.io/StarV-ICFEM2025-artifact/> (sources in `docs/`): installation, a quick-start
  tutorial, the architecture of the tool, a guide to reproducing the ICFEM 2025 results, and the
  **API reference** generated from the docstrings of every module. Nothing needs to be built: the
  site is ready to read online (to build it locally, `pip install -r docs/requirements.txt` and
  `make -C docs html`).
* **User manual** (`manual.pdf`): the supported set representations, layers, networks and the
  ProbStarTL verification workflow, with code examples that match the scripts in `tutorials/`.
* **Paper**: the algorithms are described in the ICFEM 2025 paper included in the root directory.

## Tests

The unit tests live in `tests/`. From the StarV root directory, for example:

```bash
python3 tests/test_icfem2025_artifact.py   # artifact smoke test (~10 s)
python3 tests/test_linear_system_verifier.py   # general entry point (~10 s)
python3 tests/test_set_probstar.py         # ProbStar set
python3 tests/test_spec_dProbStar.py       # ProbStarTL
python3 tests/test_layer_fullyConnectedLayer.py
```

Known issue: `tests/test_lode.py` and `tests/test_nncs.py` are stale tests of an earlier API and
fail; they do not concern the linear-system workflow.

## Tutorials

The scripts in `tutorials/` follow the chapters of `manual.pdf`. The ones most relevant to this artifact
are

```bash
python3 tutorials/reachable_sets/tutorial_probabilistic_star.py
python3 tutorials/probstar_temporal_logic/tutorial_ProbStarTL_linear_system.py   # harmonic oscillator
python3 tutorials/probstar_temporal_logic/tutorial_ProbStarTL_LES.py             # learning-enabled system
python3 tutorials/probstar_temporal_logic/tutorial_verify_your_own_system.py     # your own system (heat rod)
```

## Troubleshooting

* `ModuleNotFoundError: No module named 'StarV.layer.fullyConnectedLayer'` — this happened with
  the first submitted version of the artifact when the archive was extracted on a case-insensitive
  file system (Windows, macOS): two files differing only in capitalisation collapsed into one. The
  clash is removed; if you still see the error you are running old code. Re-extract the current
  archive and run
  `python3 tests/test_icfem2025_artifact.py`.
* `GurobiError: No Gurobi license found` — inside Docker, copy your WLS licence to
  `/opt/gurobi/gurobi.lic` (Option A); locally, check `GRB_LICENSE_FILE`.
* `AttributeError: module 'cdd' has no attribute 'matrix_from_array'` — pypoman 3.x is installed;
  StarV needs `pypoman==1.1.1` with `pycddlib<=2.1.8` (pinned in `requirements.txt`). Run
  `pip install pypoman==1.1.1`.
* `ImportError` for a module you did not touch — make sure the package is installed from *this*
  directory (`pip3 install -e .`) and that no other StarV checkout is on your `PYTHONPATH`.
* Running out of memory on `ICFEM2025_Run_All_Benchmarks.py` — the MNA5 (10,922-dimensional) and
  Heat3D (8,000-dimensional) models need about 32 GB of RAM.

## How to cite

```bibtex
@inproceedings{liu2025quantitative,
  title     = {Quantitative Verification for Temporal Properties of Massive Linear Systems},
  author    = {Liu, Qing and Li, Yuntao and Choi, Sung Woo and Nguyen, Luan Viet and Tran, Hoang-Dung},
  booktitle = {Formal Methods and Software Engineering (ICFEM 2025)},
  series    = {Lecture Notes in Computer Science},
  volume    = {16229},
  pages     = {305--328},
  publisher = {Springer},
  year      = {2025},
  doi       = {10.1007/978-981-95-4213-0_17}
}
@inproceedings{tran2025starv,
  title     = {{StarV}: A Qualitative and Quantitative Verification Tool for Learning-Enabled Systems},
  author    = {Tran, Hoang-Dung and Choi, Sung Woo and Li, Yuntao and Liu, Qing and Okamoto, Hideki and Hoxha, Bardh and Fainekos, Georgios},
  booktitle = {Computer Aided Verification (CAV 2025)},
  pages     = {376--394},
  publisher = {Springer},
  year      = {2025}
}
```

## License

BSD 3-Clause License, see `LICENSE`.

## Contact

Qing Liu (qliu1@ufl.edu), University of Florida.
