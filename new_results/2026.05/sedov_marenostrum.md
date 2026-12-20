[Results](../README.md) › 2026.05 › sedov on MareNostrum 5

# Benchmark: sedov on MareNostrum 5

* Benchmark description: [sedov](../../setups/sedov/description.md)
* Cluster info: [MareNostrum 5](../../HPCclusters/marenostrum/cluster_description.md)
* Code version: release 2026.05 (commit `7050a55b`, branch dev, 2026-05-20)
* Data: Zenodo (link to come)

**Contents**
1. [Execution time](#1-execution-time)
2. [Strong scaling](#2-strong-scaling)
3. [Weak scaling](#3-weak-scaling)
4. [Memory](#4-memory)
5. [About these numbers](#5-about-these-numbers)

## 1. Execution time

Execution time as a function of the number of nodes, for the best configuraton. Ideal scaling is shown in light grey as a reference.

<details open>
<summary><b>1024³</b></summary>

<img src="images/time_mpi_sedov_1024_marenostrum_7050a55b.png" width="420" alt="Execution time, sedov 1024">

| nodes | time [s] |
|---:|---:|
| 1 | 102.38 |
| 2 | 53.81 |
| 4 | 27.35 |
| 8 | 13.96 |
| 16 | 7.26 |
| 32 | 3.89 |
| 64 | 2.06 |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/time_mpi_sedov_512_marenostrum_7050a55b.png" width="420" alt="Execution time, sedov 512">

| nodes | time [s] |
|---:|---:|
| 1 | 14.10 |
| 2 | 6.53 |
| 4 | 3.42 |
| 8 | 1.72 |
| 16 | 0.87 |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/time_mpi_sedov_256_marenostrum_7050a55b.png" width="420" alt="Execution time, sedov 256">

| nodes | time [s] |
|---:|---:|
| 1 | 1.75 |
| 2 | 0.89 |

</details>

## 2. Strong scaling

Top: speedup of a fixed problem size with the number of nodes, relative to the time on the smallest number of nodes. The light line shows ideal scaling for reference. Bottom: corresponding parallel efficiency, the speedup divided by the number of nodes.

<details open>
<summary><b>1024³</b></summary>

<img src="images/strong_mpi_sedov_1024_marenostrum_7050a55b.png" width="420" alt="Strong scaling, sedov 1024">

| nodes | efficiency |
|---:|---:|
| 1 | 100% |
| 2 | 95% |
| 4 | 94% |
| 8 | 92% |
| 16 | 88% |
| 32 | 82% |
| 64 | 77% |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/strong_mpi_sedov_512_marenostrum_7050a55b.png" width="420" alt="Strong scaling, sedov 512">

| nodes | efficiency |
|---:|---:|
| 1 | 100% |
| 2 | 108% |
| 4 | 103% |
| 8 | 102% |
| 16 | 101% |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/strong_mpi_sedov_256_marenostrum_7050a55b.png" width="420" alt="Strong scaling, sedov 256">

| nodes | efficiency |
|---:|---:|
| 1 | 100% |
| 2 | 98% |

</details>

## 3. Weak scaling

Efficiency when the amount of work per node stays constant when increasing the number of nodes. 100% is ideal.

<img src="images/weak_mpi_sedov_marenostrum_7050a55b.png" width="420" alt="Weak scaling, sedov">

| nodes (resolution) | efficiency |
|---:|---:|
| 1 (256³) | 100% |
| 8 (512³) | 102% |
| 64 (1024³) | 85% |

## 4. Memory

Memory per node used by the simulation as a function of the number of nodes; the dotted line is the ideal decrease from 1 node.

<details open>
<summary><b>1024³</b></summary>

<img src="images/memory_sedov_1024_marenostrum_7050a55b.png" width="380" alt="Memory per node, sedov 1024">

Memory per node [GB]:

| nodes | MPI-only |
|---|---|
| 1 | 290.6 |
| 2 | 189.1 |
| 4 | 114.6 |
| 8 | 75.4 |
| 16 | 50.9 |
| 32 | 40.4 |
| 64 | 46.0 |

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/memory_sedov_512_marenostrum_7050a55b.png" width="380" alt="Memory per node, sedov 512">

Memory per node [GB]:

| nodes | MPI-only |
|---|---|
| 1 | 83.1 |
| 2 | 58.3 |
| 4 | 36.6 |
| 8 | 29.8 |
| 16 | 25.7 |

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/memory_sedov_256_marenostrum_7050a55b.png" width="380" alt="Memory per node, sedov 256">

Memory per node [GB]:

| nodes | MPI-only |
|---|---|
| 1 | 35.2 |
| 2 | 31.9 |

</details>

## 5. About these numbers

- Every point is the mean of the repeats of a run. A repeat more than 15% slower than the fastest repeat is left out as an outlier.
- All runs use all 112 cores of the node.
- The repeats of every run of 2026.05 are shown below, one block per resolution. One panel per MPI×OMP configuration. Top: the time of every repeat; dots are kept, crosses rejected as outliers; the line is the mean of the kept repeats, the value used on this page; the numbers at the top give the kept and total repeats per number of nodes, in red when fewer than 2 are kept. Bottom: the difference of every repeat with the mean, with ±5% as dotted lines and the rejection threshold as a red dashed line. See [Inspect runs](../../doc/analysis/inspect_runs.md).
- The figures are made by the scripts of `analysis/` from the benchmark results folders `benchmark_dev_2026-05-20_7050a55b_marenostrum_sedov`; see [Analysing benchmark results](../../doc/analysis/README.md).

<details>
<summary><b>1024³</b></summary>

<img src="images/inspect_runs_sedov_1024_marenostrum_7050a55b.png" width="640" alt="Repeats of every run, sedov 1024">

</details>

<details>
<summary><b>512³</b></summary>

<img src="images/inspect_runs_sedov_512_marenostrum_7050a55b.png" width="640" alt="Repeats of every run, sedov 512">

</details>

<details>
<summary><b>256³</b></summary>

<img src="images/inspect_runs_sedov_256_marenostrum_7050a55b.png" width="640" alt="Repeats of every run, sedov 256">

</details>

