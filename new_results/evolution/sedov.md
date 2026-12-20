[Results](../README.md) › Evolution › sedov

# sedov across code versions

How the performance of the [sedov](../../setups/sedov/description.md) setup (resolution 1024³) changed from one code version to the next, on every cluster with more than one version benchmarked.

**Contents**
1. [MareNostrum 5](#1-marenostrum-5)
2. [MeluXina](#2-meluxina)
3. [LUMI](#3-lumi)
4. [About these numbers](#4-about-these-numbers)

## 1. MareNostrum 5

Top: time of a run for every number of nodes, MPI-only (dashed) and the fastest MPI×OMP configuration (solid). Bottom: speedup with respect to the first version.

<img src="images/evolution_best_sedov_1024_marenostrum_00717e77-7308417b-456b33e2-7050a55b-f5b7b39b.png" width="640" alt="Time and speedup of sedov 1024 on MareNostrum 5 over code versions">

Speedup with respect to dev2023-10 (`00717e77`), MPI-only unless a configuration is given:

| nodes | dev2024-10 | dev2025-10 | 2026.05 | SPACE-v1.0 MPI-only | SPACE-v1.0 best |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.01 | 1.11 | 1.26 | 1.30 | 1.36 (16×7) |
| 2 | 0.95 | 1.11 | 1.22 | 1.24 | 1.33 (16×7) |
| 4 | 1.06 | 1.21 | 1.34 | 1.33 | 1.47 (16×7) |
| 8 | 0.93 | 1.10 | 1.21 | 1.22 | 1.36 (16×7) |
| 16 | 0.94 | 1.07 | 1.16 | 1.20 | 1.31 (16×7) |
| 32 | 1.01 | 1.08 | 1.19 | 1.22 | 1.45 (16×7) |

## 2. MeluXina

<img src="images/evolution_best_sedov_1024_meluxina_7308417b-2d87442e-456b33e2-7050a55b-e9846974.png" width="640" alt="Time and speedup of sedov 1024 on MeluXina over code versions">

Speedup with respect to dev2024-10 (`7308417b`), MPI-only unless a configuration is given:

| nodes | 2025.05 | dev2025-10 | 2026.05 | SPACE-v1.0 MPI-only | SPACE-v1.0 best |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.01 | 1.14 | 1.25 | 1.26 | 1.26 |
| 2 | 1.00 | 1.13 | 1.24 | 1.25 | 1.25 |
| 4 | 1.00 | 1.13 | 1.24 | 1.25 | 1.25 |
| 8 | 1.00 | 1.13 | 1.24 | 1.26 | 1.26 |
| 16 | 1.01 | 1.12 | 1.23 | 1.26 | 1.26 (64×2) |
| 32 | 0.99 | 1.12 | 1.22 | 1.24 | 1.24 |
| 64 | 0.99 | 1.08 | 1.12 | 1.13 | 1.16 (8×16) |

SPACE-v1.0 on MeluXina is commit `e9846974` (2026-05-20), not `f5b7b39b`.

## 3. LUMI

<img src="images/evolution_best_sedov_1024_lumi_7308417b-f5b7b39b.png" width="640" alt="Time and speedup of sedov 1024 on LUMI over code versions">

Speedup of SPACE-v1.0 with respect to dev2024-10 (`7308417b`):

| nodes | MPI-only | best |
|---:|---:|---:|
| 1 | 1.14 | 1.17 (8×16) |
| 2 | 1.18 | 1.18 |
| 4 | 1.17 | 1.18 (16×8) |
| 8 | 1.16 | 1.19 (16×8) |
| 16 | 1.15 | 1.20 (8×16) |
| 32 | 1.12 | 1.24 (16×8) |
| 64 | 1.20 | 1.30 (16×8) |
| 128 | 1.07 | 1.38 (8×16) |

## 4. About these numbers

- Every point is the mean of the repeats of a run, without the outliers (more than 15% slower than the fastest repeat). All runs use all cores of the node.
- Only the releases and the version in development are shown, benchmarked with the default toolchain of the cluster.
- The figures are made by [`version_evolution.py`](../../doc/analysis/version_evolution.md) and the tables by [`version_speedup.py`](../../doc/analysis/version_speedup.md).
