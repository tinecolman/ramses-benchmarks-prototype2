[Results](../README.md) › SPACE-v1.0 › sedov on MareNostrum 5

# Benchmark: sedov on MareNostrum 5

* Benchmark description: [sedov](../../setups/sedov/description.md)
* Cluster info: [MareNostrum 5](../../HPCclusters/marenostrum/cluster_description.md)
* Code version: SPACE-v1.0 (commit `f5b7b39b`, branch openmp, 2026-10-14)
* Data: Zenodo (link to come)

**Contents**
1. [Execution time and speedup](#1-execution-time-and-speedup)
2. [Strong scaling](#2-strong-scaling)
3. [Weak scaling](#3-weak-scaling)
4. [OpenMP configuration](#4-openmp-configuration)
5. [Memory](#5-memory)
6. [About these numbers](#6-about-these-numbers)

## 1. Execution time and speedup

Left: time of a run of sedov as a function of the number of nodes, for the latest release 2026.05 (blue, MPI-only) and SPACE-v1.0 (green, the fastest MPI×OpenMP configuration on every number of nodes). The marker of every point shows its configuration (MPI processes per node × OpenMP threads per process; a cross is MPI-only). The light line is ideal scaling from 1 node. Right: speedup of SPACE-v1.0 with respect to 2026.05 on the same number of nodes (time of 2026.05 / time of SPACE-v1.0); above 1, SPACE-v1.0 is faster.

<details open>
<summary><b>1024³</b></summary>

<img src="images/time_compare_best_nompi_sedov_1024_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Execution time, sedov 1024">
<img src="images/version_speedup_best_nompi_sedov_1024_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Speedup of SPACE-v1.0 w.r.t. 2026.05, sedov 1024">

| nodes | 2026.05 [s] | SPACE-v1.0 [s] (MPI×OMP) | speedup |
|---:|---:|---:|---:|
| 1 | 102.38 | 95.25 (16×7) | ×1.07 |
| 2 | 53.81 | 49.38 (16×7) | ×1.09 |
| 4 | 27.35 | 24.82 (16×7) | ×1.10 |
| 8 | 13.96 | 12.41 (16×7) | ×1.12 |
| 16 | 7.26 | 6.46 (16×7) | ×1.12 |
| 32 | 3.89 | 3.20 (16×7) | ×1.22 |
| 64 | 2.06 | 1.65 (8×14) | ×1.25 |
| 128 | - | 0.87 (16×7) | - |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/time_compare_best_nompi_sedov_512_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Execution time, sedov 512">
<img src="images/version_speedup_best_nompi_sedov_512_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Speedup of SPACE-v1.0 w.r.t. 2026.05, sedov 512">

| nodes | 2026.05 [s] | SPACE-v1.0 [s] (MPI×OMP) | speedup |
|---:|---:|---:|---:|
| 1 | 14.10 | 11.56 (16×7) | ×1.22 |
| 2 | 6.53 | 6.00 (16×7) | ×1.09 |
| 4 | 3.42 | 3.02 (16×7) | ×1.13 |
| 8 | 1.72 | 1.56 (16×7) | ×1.10 |
| 16 | 0.87 | 0.82 (16×7) | ×1.06 |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/time_compare_best_nompi_sedov_256_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Execution time, sedov 256">
<img src="images/version_speedup_best_nompi_sedov_256_marenostrum_7050a55b-f5b7b39b.png" width="380" alt="Speedup of SPACE-v1.0 w.r.t. 2026.05, sedov 256">

| nodes | 2026.05 [s] | SPACE-v1.0 [s] (MPI×OMP) | speedup |
|---:|---:|---:|---:|
| 1 | 1.75 | 1.47 (16×7) | ×1.20 |
| 2 | 0.89 | 0.75 (16×7) | ×1.20 |
| 4 | - | 0.39 (16×7) | - |

</details>

## 2. Strong scaling

Top: speedup of a fixed problem with the number of nodes, relative to its own time on the smallest number of nodes, for 2026.05 (blue) and SPACE-v1.0 (green); markers as above. The light line is ideal scaling. Bottom: parallel efficiency, the speedup divided by the number of nodes.

<details open>
<summary><b>1024³</b></summary>

<img src="images/strong_compare_best_nompi_sedov_1024_marenostrum_7050a55b-f5b7b39b.png" width="420" alt="Strong scaling, sedov 1024">

| nodes | efficiency 2026.05 | efficiency SPACE-v1.0 (MPI×OMP) |
|---:|---:|---:|
| 1 | 100% | 100% (16×7) |
| 2 | 95% | 96% (16×7) |
| 4 | 94% | 96% (16×7) |
| 8 | 92% | 96% (16×7) |
| 16 | 88% | 92% (16×7) |
| 32 | 82% | 93% (16×7) |
| 64 | 77% | 90% (8×14) |
| 128 | - | 86% (16×7) |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/strong_compare_best_nompi_sedov_512_marenostrum_7050a55b-f5b7b39b.png" width="420" alt="Strong scaling, sedov 512">

| nodes | efficiency 2026.05 | efficiency SPACE-v1.0 (MPI×OMP) |
|---:|---:|---:|
| 1 | 100% | 100% (16×7) |
| 2 | 108% | 96% (16×7) |
| 4 | 103% | 96% (16×7) |
| 8 | 102% | 93% (16×7) |
| 16 | 101% | 88% (16×7) |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/strong_compare_best_nompi_sedov_256_marenostrum_7050a55b-f5b7b39b.png" width="420" alt="Strong scaling, sedov 256">

| nodes | efficiency 2026.05 | efficiency SPACE-v1.0 (MPI×OMP) |
|---:|---:|---:|
| 1 | 100% | 100% (16×7) |
| 2 | 98% | 98% (16×7) |
| 4 | - | 94% (16×7) |

</details>

## 3. Weak scaling

Efficiency when the resolution doubles and the number of nodes grows 8× (the work per node stays the same): time on 1 node at 256³ divided by the time of the larger runs. 100% is ideal. 2026.05 in blue, SPACE-v1.0 in green.

<img src="images/weak_compare_best_nompi_sedov_marenostrum_7050a55b-f5b7b39b.png" width="420" alt="Weak scaling, sedov">

| nodes (resolution) | 2026.05 | SPACE-v1.0 (MPI×OMP) |
|---:|---:|---:|
| 1 (256³) | 100% | 100% (16×7) |
| 8 (512³) | 102% | 94% (16×7) |
| 64 (1024³) | 85% | 89% (8×14) |

## 4. OpenMP configuration

Speedup of every hybrid configuration of SPACE-v1.0 with respect to MPI-only on the same number of nodes. Columns: numbers of nodes. Rows: MPI processes per node × OpenMP threads per process, all using the 112 cores of the node. Color: the speedup t(MPI-only) / t(hybrid); teal is faster than MPI-only, orange slower, white within 2%. Stars: in every column, the large star is the fastest hybrid configuration, the medium and small stars are the configurations within 2% and 5% of it; several stars in a column mean the choice between them matters little. A row of stars across all columns is a configuration that is a good choice on any number of nodes. Hatched cells: configurations without valid runs.

<details open>
<summary><b>1024³</b></summary>

<img src="images/openmp_configs_sedov_1024_marenostrum_f5b7b39b.png" width="560" alt="Speedup of all MPI×OMP configurations, sedov 1024">

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/openmp_configs_sedov_512_marenostrum_f5b7b39b.png" width="560" alt="Speedup of all MPI×OMP configurations, sedov 512">

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/openmp_configs_sedov_256_marenostrum_f5b7b39b.png" width="560" alt="Speedup of all MPI×OMP configurations, sedov 256">

</details>

## 5. Memory

Left: memory per node used by the simulation of SPACE-v1.0, for MPI-only (black, open markers) and every hybrid configuration (dark to light with the number of threads), as a function of the number of nodes; the dotted line is the ideal decrease of the MPI-only memory from 1 node. Right: reduction of the memory with respect to MPI-only on the same number of nodes; ×2 means half the memory. With fewer MPI processes, fewer ghost cells are needed at the borders of the MPI domains.

<details open>
<summary><b>1024³</b></summary>

<img src="images/memory_sedov_1024_marenostrum_f5b7b39b.png" width="380" alt="Memory per node, sedov 1024">
<img src="images/memory_reduction_sedov_1024_marenostrum_f5b7b39b.png" width="380" alt="Memory reduction w.r.t. MPI-only, sedov 1024">

Memory per node [GB]:

| nodes | MPI-only | 112×1 | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 7×16 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 290.0 | 292.7 | 226.4 | 203.8 | 195.5 | 195.0 | 192.4 | 192.5 | 191.2 | 190.5 |
| 2 | 187.6 | 188.6 | 129.8 | 107.4 | 100.0 | 100.1 | 97.4 | 97.3 | 96.1 | 95.6 |
| 4 | 115.1 | 115.0 | 80.8 | 59.6 | 51.5 | 52.2 | 49.6 | 49.6 | 48.6 | 48.1 |
| 8 | 76.7 | 76.8 | 48.9 | 35.7 | 28.6 | 28.1 | 25.6 | 25.6 | 24.7 | 24.3 |
| 16 | 52.1 | 52.8 | 31.4 | 20.8 | 16.6 | 16.5 | 13.9 | 13.7 | 12.8 | 12.3 |
| 32 | 40.9 | 41.4 | 21.8 | 13.5 | 9.3 | 9.4 | 8.2 | 7.9 | 6.8 | 6.4 |
| 64 | 47.4 | - | 18.0 | 9.6 | 6.5 | 6.1 | 4.4 | 4.5 | 4.1 | 3.4 |
| 128 | 57.9 | - | 23.3 | 7.8 | 4.6 | 4.3 | 3.1 | 2.9 | 2.2 | 2.0 |

Reduction with respect to MPI-only:

| nodes | 112×1 | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 7×16 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ×0.99 | ×1.28 | ×1.42 | ×1.48 | ×1.49 | ×1.51 | ×1.51 | ×1.52 | ×1.52 |
| 2 | ×0.99 | ×1.45 | ×1.75 | ×1.88 | ×1.87 | ×1.93 | ×1.93 | ×1.95 | ×1.96 |
| 4 | ×1.00 | ×1.43 | ×1.93 | ×2.24 | ×2.21 | ×2.32 | ×2.32 | ×2.37 | ×2.39 |
| 8 | ×1.00 | ×1.57 | ×2.15 | ×2.68 | ×2.73 | ×3.00 | ×2.99 | ×3.11 | ×3.16 |
| 16 | ×0.99 | ×1.66 | ×2.51 | ×3.13 | ×3.16 | ×3.75 | ×3.80 | ×4.08 | ×4.22 |
| 32 | ×0.99 | ×1.87 | ×3.03 | ×4.38 | ×4.35 | ×5.00 | ×5.16 | ×6.00 | ×6.40 |
| 64 | - | ×2.63 | ×4.96 | ×7.28 | ×7.82 | ×10.67 | ×10.60 | ×11.71 | ×13.85 |
| 128 | - | ×2.49 | ×7.43 | ×12.64 | ×13.54 | ×18.64 | ×20.14 | ×26.83 | ×28.88 |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/memory_sedov_512_marenostrum_f5b7b39b.png" width="380" alt="Memory per node, sedov 512">
<img src="images/memory_reduction_sedov_512_marenostrum_f5b7b39b.png" width="380" alt="Memory reduction w.r.t. MPI-only, sedov 512">

Memory per node [GB]:

| nodes | MPI-only | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|---|
| 1 | 84.3 | 54.1 | 37.9 | 30.6 | 30.4 | 27.7 | 26.8 | 26.3 |
| 2 | 59.7 | 35.0 | 23.0 | 17.1 | 17.3 | 14.8 | 13.8 | 13.4 |
| 4 | 37.5 | 24.9 | 15.0 | 10.4 | 10.4 | 8.3 | 7.3 | 6.9 |
| 8 | 30.7 | 15.5 | 11.4 | 7.5 | 6.8 | 5.0 | 4.1 | 3.7 |
| 16 | 26.1 | 13.1 | 6.8 | 5.4 | 5.3 | 3.6 | 2.4 | 2.0 |

Reduction with respect to MPI-only:

| nodes | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|
| 1 | ×1.56 | ×2.23 | ×2.76 | ×2.77 | ×3.04 | ×3.15 | ×3.20 |
| 2 | ×1.71 | ×2.60 | ×3.48 | ×3.45 | ×4.02 | ×4.31 | ×4.45 |
| 4 | ×1.51 | ×2.51 | ×3.61 | ×3.60 | ×4.53 | ×5.14 | ×5.42 |
| 8 | ×1.98 | ×2.68 | ×4.10 | ×4.51 | ×6.15 | ×7.52 | ×8.38 |
| 16 | ×1.99 | ×3.83 | ×4.80 | ×4.96 | ×7.22 | ×10.84 | ×12.99 |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/memory_sedov_256_marenostrum_f5b7b39b.png" width="380" alt="Memory per node, sedov 256">
<img src="images/memory_reduction_sedov_256_marenostrum_f5b7b39b.png" width="380" alt="Memory reduction w.r.t. MPI-only, sedov 256">

Memory per node [GB]:

| nodes | MPI-only | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|---|
| 1 | 36.2 | 17.9 | 10.7 | 7.1 | 6.9 | 5.3 | 4.2 | 3.8 |
| 2 | 32.1 | 14.9 | 7.9 | 4.9 | 4.7 | 3.3 | 2.5 | 2.1 |
| 4 | 21.1 | 13.5 | 6.9 | 3.9 | 3.6 | 2.4 | 1.7 | 1.3 |

Reduction with respect to MPI-only:

| nodes | 56×2 | 28×4 | 16×7 | 14×8 | 8×14 | 4×28 | 2×56 |
|---|---|---|---|---|---|---|---|
| 1 | ×2.02 | ×3.40 | ×5.12 | ×5.28 | ×6.81 | ×8.62 | ×9.41 |
| 2 | ×2.15 | ×4.07 | ×6.59 | ×6.81 | ×9.59 | ×12.62 | ×15.21 |
| 4 | ×1.56 | ×3.08 | ×5.35 | ×5.79 | ×8.94 | ×12.72 | ×16.38 |

</details>

## 6. About these numbers

- Every point is the mean of the repeats of a run. A repeat more than 15% slower than the fastest repeat is left out as an outlier.
- All runs use all 112 cores of the node. For SPACE-v1.0, the fastest MPI×OMP configuration is taken on every number of nodes, MPI-only included; 2026.05 has MPI-only runs only.
- The repeats of every run of SPACE-v1.0 are shown below, one block per resolution. One panel per MPI×OMP configuration. Top: the time of every repeat; dots are kept, crosses rejected as outliers; the line is the mean of the kept repeats, the value used on this page; the numbers at the top give the kept and total repeats per number of nodes, in red when fewer than 2 are kept. Bottom: the difference of every repeat with the mean, with ±5% as dotted lines and the rejection threshold as a red dashed line. See [Inspect runs](../../doc/analysis/inspect_runs.md).
- The figures are made by the scripts of `analysis/` from the benchmark results folders `benchmark_dev_2026-05-20_7050a55b_marenostrum_sedov`, `benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov`; see [Analysing benchmark results](../../doc/analysis/README.md).

<details>
<summary><b>1024³</b></summary>

<img src="images/inspect_runs_sedov_1024_marenostrum_f5b7b39b.png" width="640" alt="Repeats of every run, sedov 1024">

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/inspect_runs_sedov_512_marenostrum_f5b7b39b.png" width="640" alt="Repeats of every run, sedov 512">

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/inspect_runs_sedov_256_marenostrum_f5b7b39b.png" width="640" alt="Repeats of every run, sedov 256">

</details>

