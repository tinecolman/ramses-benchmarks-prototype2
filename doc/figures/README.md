[Documentation](../README.md) › Analysing benchmark results

# Analysing benchmark results

This package provide a series of python scripts to analyse and visualise the results of benchmark campaigns. Each script takes one or more benchmark results folders, as written by the benchmark launcher `launch_benchmark_suite.sh` (see [data layout](../benchmarking/result_data_layout.md)).

Each script can be used directly from the command line:

```bash
# analyse one benchmark folder
python openmp/anyscript.py <results folder> [options]
# compare multiple result folders
python openmp/anyscript.py <results folder 1> <results folder 2> [...] [options]
```

They can also be called from a python script: 

```python
import anyscript
# results_dirs is one folder or a list of folders
anyscript.plot(results_dirs, configs='best', outdir='.', timer='total',
               other_option1=..., other_option2=...)
```


For each figure, there are also functions to help assemble your own multi-panel figures. For more info, see the [guide for making multi-panel figures](multiplots.md).

By default, the analysis done in a script is based on the total execution time. To study individual timers, see the [guide for working with timers](timers.md)


The list below groups figures by typical purpose. Each figure page provides more details and concrete examples.

## 1. Inspecting benchmark campaigns
For users running the benchmarks on their cluster, with their setup. Use the inspect script to verify the quality of the data and to check which runs need relaunching. Use the timers breakdown script to identify which ramses modules are being benchmarked.

| Figure | Script | What it shows |
|---|---|---|
| [Inspect runs](inspect_runs.md) | `inspect_runs.py` | The execution time of every repeat, which repeats are kept and which are rejected as outliers. |
| [Time per module](timer_breakdown.md) | `timer_breakdown.py` | Percentage of the total time spent in every module of the code, as a function of the number of nodes. |

## 2. Obtaining scaling plots
For making scaling figures from new or archived benchmark data. Can also be used to compare different benchmarks (e.g. different commits, clusters, setups,...). 
Use these to verify what problem size to run on how many nodes for your production runs.

| Figure | Script | What it shows |
|---|---|---|
| [Execution time](execution_time.md) | `execution_time.py` | Time of a fixed problem as a function of the number of nodes. |
| [Strong scaling](strong_scaling.md) | `strong_scaling.py` | Speedup of a fixed problem with the number of nodes, compared with ideal scaling, with the parallel efficiency. | 
| [Weak scaling](weak_scaling.md) | `weak_scaling.py` | Efficiency when resolution and number of nodes grow together (2× resolution on 8× nodes), from 1 node. Also compares several benchmark results folders (commits, clusters). | 
| [Combined scaling](scaling_combo.md) | `scaling_combo.py` | Performance 1/t of all resolutions, with all strong and weak scaling series, in one plot. Gives an overview of what resolutions were benchmarked. |

## 3. Memory usage

| Figure | Script | What it shows |
|---|---|---|
| [Memory](memory.md) | `openmp/memory.py` | Memory per node and reduction with respect to MPI-only; grids and particles in use.  Whether a problem fits in memory, and how much OpenMP saves. |

## 4. Verifying the performance of a code change

For code developers and maintainers that need to check whether the code got faster or slower.

| Figure | Script | What it shows |
|---|---|---|
| [Version speedup](version_speedup.md) | `version_speedup.py` | Speedup of the code with respect to a reference version, as a function of the number of nodes.  |
| [Version evolution](version_evolution.md) | `version_evolution.py` | Execution time and speedup over several code versions, one line per number of nodes. |

## 5. Testing OpenMP

For users and developers testing the hybrid MPI×OpenMP configurations. Use these to see how much OpenMP improves performance and memory, and to choose the number of threads. The [scaling figures](#2-obtaining-scaling-plots) can also be used to compare scaling for different OpenMP configurations.


| Figure | Script | What it shows |
|---|---|---|
| [OpenMP speedup](openmp_speedup.md) | `openmp_speedup.py` | Speedup of the hybrid MPI×OMP configurations with respect to MPI-only using the same number of cores, as a function of the number of nodes. |
| [OpenMP configurations](openmp_configs.md) | `openmp_configs.py` | The speedup/slowdown of every tested number of threads, shown as a heatmap, marking the best OpenMP configurations on each number of nodes. Use this as a guide to choosing the number of threads to use. |
| [Gain decomposition](gain_decomposition.md) | `openmp/gain_decomposition.py` | Time saved by every module in the fastest hybrid configuration, adding up to the net gain. | Explaining the speedup of the best configuration. |



## Guides

- [Working with timers](timers.md): analyse a part of the code instead of the total time, with a
  timer of RAMSES, a module or a sum of timers, and show several timers in one figure.
- [Making multi-panel figures](multiplots.md): combine the panels of several figures (clusters,
  setups, versions) in one figure from a Python script, with the loading and drawing functions of
  the figure scripts.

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
  is rejected. A warning is printed when fewer than 2 repeats are left. The outliers are always
  found on the total time, also with `-t`: the time of a timer is the mean over the same repeats.
- **Value of a point:** the mean of the repeats that are kept.
- **Missing timers:** RAMSES does not write the timers that took (almost) no time, so a timer
  missing from the log of a run counts as 0 s. In a speedup, a timer missing in the hybrid run
  only gives an infinite speedup (the darkest color of the heatmaps).
- **Full nodes only:** only the configurations that use all cores of the node are compared.
