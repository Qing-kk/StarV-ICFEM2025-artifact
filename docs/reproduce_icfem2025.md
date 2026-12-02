# Reproducing the ICFEM 2025 results

All commands are run from the StarV root directory, inside the Docker container or in the
`starv` Conda environment. Outputs are written next to the scripts in
`artifacts/ICFEM2025_Massive_LS_ProbStarTL/`; raw data go to its `results/` sub-directory.

| Result in the paper | Command | Output | Time |
|---|---|---|---|
| Figure 1 (ProbStar signal of the harmonic oscillator, and the sets that violate $x \ge 4$) | `python3 artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Harmonic_Fig1.py` | `Figure_1a.png`, `Figure_1b.png` | ~3 s |
| Table 1 (verification of the harmonic oscillator against $\varphi_1$, $\varphi_2$) | `python3 artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Harmonic_Tab1.py` (or `sh toy_example.sh`) | `Table_1_Harmonic_results.tex` | ~1–10 s |
| Table 3 (nine benchmarks × three specifications, compared with Hylaa) and Table 4 (ADNF/CDNF lengths) | `python3 artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Run_All_Benchmarks.py` | `Table_3_vs_Hylaa.tex`, `Table_4.tex`, `results/*.pkl` | ~35 min, 32 GB RAM |
| everything | `sh artifacts/ICFEM2025_Massive_LS_ProbStarTL/ICFEM2025_Reproduce_All.sh` | all of the above | ~35 min |

The specifications of Table 2 are hard-coded in `ICFEM2025_Run_All_Benchmarks.py`, one function
per benchmark (`run_mcs_model`, `run_building_model`, …), using the same token syntax as in the
{doc}`quickstart`.

## Expected deviations

* **Probabilities.** The probability of a ProbStar is the integral of a truncated multivariate
  Gaussian, estimated with the Genz/Botev method (`scipy.stats`). The estimator has a small
  relative error, so the last two or three digits can differ between runs, machines and library
  versions (e.g. 0.993713 in the paper versus 0.993181 on another machine for $\varphi_1$ of
  the harmonic oscillator). Specifications with $p = 0$ (infeasible CDNF) are exact.
* **Timings** depend on the hardware; the paper's conclusions concern the *ordering* of the
  reachability times across models and of the checking times across specifications of the same
  model, which is stable.
* **Hylaa column** of Table 3: the Hylaa timings are taken from the paper and are not
  recomputed by the script.
