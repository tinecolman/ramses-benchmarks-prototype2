# Figures

All figures are made from one set of **benchmark results**: the runs of one benchmark setup, on
one cluster, for one version of RAMSES. They are stored in one folder, named

```
benchmark_<branch>_<commit date>_<commit>_<cluster>_<setup>
```

as written by [`launch_benchmark_suite.sh`](../result_data_layout.md). The
scripts take the path of that folder as their first argument, wherever it is: on the cluster, in
your copy of the archive, or in a downloaded Zenodo record.

The scripts are in `openmp/` and run from any folder. They write their figures to the current
folder, or to the folder given with `-o`.

| Figure | Script | What it shows | When to use it |
|---|---|---|---|
| [Inspect runs](inspect_runs.md) | `openmp/inspect_runs.py` | The execution time of every repeat, which repeats are kept and which are rejected as outliers, and how many repeats are left per point. | First figure to look at after a campaign: to check the data and find the runs to redo. |
| [Speedup](speedup.md) | `openmp/speedup.py` | Speedup of the hybrid MPI×OMP configurations with respect to MPI-only on the same number of nodes: the best one, all, or one; several timers. Also compares several benchmark results folders (e.g. clusters). | How much OpenMP brings, and with how many threads; whether a code change or another cluster changed that gain. |
| [Version speedup](version_speedup.md) | `openmp/version_speedup.py` | Speedup of one or more code versions with respect to a reference version, on the same number of nodes: MPI-only and best configuration, or all. | Whether a code change made the code faster, and how much of the gain comes from the code itself and how much from OpenMP. |
| [Version evolution](version_evolution.md) | `openmp/version_evolution.py` | Execution time and speedup over several code versions, one line per number of nodes: MPI-only and best configuration. | How the performance evolved from one version to the next. |
| [Speedup heatmap](speedup_heatmap.md) | `openmp/speedup_heatmap.py` | The same speedups as a grid, configuration × number of nodes, with the best configurations marked. | Choosing a configuration that is good at all scales. |
| [Strong scaling](strong_scaling.md) | `openmp/strong_scaling.py` | Speedup of a fixed problem with the number of nodes, compared with ideal scaling, with the parallel efficiency. Also compares several benchmark results folders (commits, clusters). | Up to how many nodes a resolution can be run efficiently; whether a code change made it faster or scale better. |
| [Weak scaling](weak_scaling.md) | `openmp/weak_scaling.py` | Efficiency when resolution and number of nodes grow together (2× resolution on 8× nodes), from 1 node. Also compares several benchmark results folders (commits, clusters). | Whether larger problems can be run on more nodes in the same time; whether a code change made it scale better. |
| [Combined scaling](scaling_combo.md) | `openmp/scaling_combo.py` | Performance 1/t of all resolutions, with all strong and weak scaling series, in one plot. | Overview of the scaling of a setup on a cluster, and of the runs made. |
| [Time per module](timer_breakdown.md) | `openmp/timer_breakdown.py` | Share of the total time spent in every module of the code, vs number of nodes, for MPI-only or the best hybrid configuration. | Which parts of the code dominate, at small and large scale. |
| [Speedup per module](module_speedup.md) | `openmp/module_speedup.py` | Speedup heatmap of every module on its own, configuration × number of nodes. | Which modules gain from OpenMP and which lose. |
| [Gain decomposition](gain_decomposition.md) | `openmp/gain_decomposition.py` | Time saved by every module in the fastest hybrid configuration, adding up to the net gain. | Explaining the speedup of the best configuration. |
| [Memory](memory.md) | `openmp/memory.py` | Memory per node and reduction with respect to MPI-only; grids and particles in use. | Whether a problem fits in memory, and how much OpenMP saves. |

## All figures of the benchmark results at once

```bash
python openmp/all_figures.py <results folder> [<results folder> ...] -o figures
```

makes the default set for every benchmark results folder given, in `figures/<results folder name>/`: inspect runs (all
resolutions), speedup `best`, heatmap, strong scaling `best` and weak scaling `best`. For benchmark
results without OpenMP runs, it makes inspect runs, strong scaling `best` (which then shows
MPI-only) and the `mpi` version of weak scaling. The
logs are read once per benchmark results folder. The other versions (`--configs all`, combined scaling) are made by
running the scripts directly.

## Options shared by all figures

| Option | Meaning |
|---|---|
| `<results folder>` | The benchmark results folder (first argument). |
| `-r` | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. Default: 1024, or the largest resolution of the benchmark results if they have no 1024; all resolutions for [inspect runs](inspect_runs.md). |
| `-o` | Folder for the figures (created if needed). Default: the current folder. |
| `-t` | Timer to analyse instead of the total time, e.g. `-t 'poisson - phi multigrid'` (the name as written in the timer table at the end of the RAMSES log), a module such as `'particles - book keeping'`, or a sum of timers `'label=timer a+timer b'`. Speedup, strong and weak scaling take several timers. See [working with timers](timers.md). |

## How the times are computed

All figures use the same rules, set in `gather/timings.py`:
- **Finished runs only:** a log without a `TOTAL` line (a crashed or unfinished run) is skipped.
- **Outliers:** a repeat more than 15% slower than the fastest repeat of the same configuration
  is rejected. A warning is printed when fewer than 2 repeats are left.
- **Value of a point:** the mean of the repeats that are kept.
- **Full nodes only:** only the configurations that use all cores of the node are compared.
