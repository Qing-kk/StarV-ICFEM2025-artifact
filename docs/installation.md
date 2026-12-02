# Installation

Network access is required during installation (Python packages, Gurobi licence).
Gurobi offers free academic licences at
<https://www.gurobi.com/academia/academic-program-and-licenses/>.

| Option | Gurobi licence | When to use |
|---|---|---|
| A. Pre-built Docker image | Web License Service (WLS) | fastest; recommended for reviewers |
| B. Build the Docker image | WLS | if the pre-built image cannot be loaded |
| C. Local Conda environment (Linux, macOS) | Named-User | development, or no Docker available |

## Option A: pre-built Docker image

Download `icfem_artifact_image.tar` from the Zenodo record and place it in the StarV root
directory. On a first terminal:

```bash
docker load -i icfem_artifact_image.tar
docker run --rm -v ".:/work" -it starv-artifact:latest bash
```

The image contains every Python dependency but no Gurobi licence. Request a WLS licence at
<https://portal.gurobi.com/iam/licenses/> and copy it into the running container from a second
terminal:

```bash
docker ps                                   # CONTAINER ID of starv-artifact:latest
docker cp /path/to/gurobi.lic CONTAINER_ID:/opt/gurobi/gurobi.lic
```

The container mounts the root directory at `/work` and runs `pip install -e .` on start-up, so the
code on the host is the code that runs inside the container.

## Option B: build the Docker image

Put your WLS `gurobi.lic` in the StarV root directory and run

```bash
sh .devcontainer/build_docker.sh
sh .devcontainer/launch_docker.sh
```

## Option C: local Conda environment

### Linux

1. **Gurobi.** Download Gurobi 11 (<https://www.gurobi.com/downloads/>), extract it under
   `~/opt/` and export, in `~/.bashrc`,

   ```bash
   export GUROBI_HOME="$HOME/opt/gurobi1102/linux64"
   export GRB_LICENSE_FILE="$HOME/gurobi.lic"
   export PATH="${PATH}:${GUROBI_HOME}/bin"
   export LD_LIBRARY_PATH="${LD_LIBRARY_PATH}:${GUROBI_HOME}/lib"
   ```

   then obtain a Named-User licence and run the `grbgetkey` command shown on the licence page.
2. **System packages and environment.**

   ```bash
   sudo apt-get install python3-dev python3-pip libgmp-dev libglpk-dev libgmp3-dev
   conda create -n starv python=3.11
   conda activate starv
   ```
3. **Install StarV** from the root directory (installs `requirements.txt`):

   ```bash
   pip3 install -e .
   ```

### macOS (Intel and Apple Silicon)

Adapted from the macOS instructions of the [StarV repository](https://github.com/V2A2/StarV).
Unlike the current StarV `main` branch, which falls back to SciPy's HiGHS solver when Gurobi is
missing, this snapshot calls Gurobi by default, so a Gurobi licence is still needed. The artifact has
been tested on Linux only.

1. **Gurobi.** Install `gurobi11.0.2_macos_universal2.pkg` from <https://www.gurobi.com/downloads/>,
   request a Named-User academic licence and run the `grbgetkey` command shown on the licence page;
   keep the default location `~/gurobi.lic`.
2. **System packages and environment** (with [Homebrew](https://brew.sh)):

   ```bash
   brew install gmp glpk
   # Apple Silicon: let the compiler find the Homebrew headers
   export CFLAGS="-I$(brew --prefix)/include" LDFLAGS="-L$(brew --prefix)/lib"
   conda create -n starv python=3.11
   conda activate starv
   ```
3. **Install StarV** from the root directory: `pip3 install -e .`, then run
   `python3 tests/test_icfem2025_artifact.py`.

Docker Desktop also runs Options A and B on macOS; on Apple Silicon add `--platform linux/amd64` to
`docker run` (the `linux/amd64` image then runs under emulation, more slowly).

### Windows

Use Docker Desktop (Options A or B), or install Ubuntu under WSL 2 (`wsl --install`) and follow the
Linux steps of Option C inside it.

## Checking the installation

```bash
python3 tests/test_icfem2025_artifact.py
```

prints `All ICFEM 2025 artifact smoke tests passed.` in about ten seconds. The test imports every
module used by the reproduction scripts, checks that the package contains no two files whose names
differ only by capitalisation (the cause of the installation failure of the first submitted version of the artifact on
case-insensitive file systems), and re-verifies specification $\varphi_1$ of the harmonic
oscillator example.

## Building this documentation

From the StarV root directory, with Python 3.11 or 3.12 (for example the `starv` Conda environment above):

```bash
pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build/html
```

Python 3.13 and newer do not work: NumPy 1.26 and SciPy 1.13, which the artifact pins, have no
pre-built packages for them, and newer SciPy versions removed `scipy.integrate.simps`, which StarV uses.
