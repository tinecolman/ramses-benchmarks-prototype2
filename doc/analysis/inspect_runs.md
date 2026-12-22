[Home](../../README.md) › [Analysing benchmark results](README.md) › Inspect runs

# Analysis `inspect_runs`: checking benchmark run times and repeats

This figure shows the raw data of the benchmark results: the execution time of every repeat, which repeats are kept and which are rejected as outliers, and how many repeats are left for every point. This is the first figure to look at after a campaign, before trusting the averages in the other figures. It also
tells you which runs to redo.

## How to make it

```bash
python validation/inspect_runs.py <results folder> [options]
```

This writes one figure per resolution of the benchmark results,
in the current folder. It has a panel for every MPI x OpenMP configuration of the benchmark results. Benchmark result folders with only MPI-only runs have a single panel.

| Option | Default        | Meaning |
|--------|----------------|---------|
| `-r`   | all available  | Specify resolutions to analyse, e.g. `-r 512 1024`. |
| `-o`   | current folder | Folder for the output figures, e.g. `-o figures` |
| `-t`   | total time     | Choose a different timer of the RAMSES timer table instead of the total time, e.g. `-t 'hydro - godunov'`, a module or a sum of timers, see [working with timers](timers.md). |

From a python script:
```python
import inspect_runs
inspect_runs.plot(f'{archive}/{name}',
                  resos='all',      # all resolutions or a list, e.g. ['512','1024']
                  outdir='./', # folder for the figures
                  timer='total')    # total time, or a timer, e.g. 'hydro - godunov'
```
The `plot` function returns the names of the figures it wrote.

## Example

Example, resolution 1024 of the benchmark results copied from the cluster:
```bash
python validation/inspect_runs.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_sedov -o figures -r 1024
```
```python
import sys
# add folder which contains the script to the sys.path.
sys.path.insert(0, '/my_codes/ramses-benchmarks-prototype2/validation')
import inspect_runs

archive = '/my_documents/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0'
name = 'benchmark_openmp_2026-10-14_f5b7b39b_leonardo_sedov'
inspect_runs.plot(f'{archive}/{name}', resos=['1024'], outdir='figures')
```

![Inspect runs, sedov 1024 on Leonardo](images/inspect_runs_sedov_1024_leonardo_f5b7b39b.png)


## What it shows

There is **one panel per MPI×OMP configuration**: MPI-only first, then the hybrid configurations
by increasing number of OpenMP threads, each in its own color. Benchmark results with only MPI-only runs give a single panel. All panels share their axes. Only the configurations that use all cores of
the node are shown.

Every panel has two parts, sharing the number of nodes on the horizontal axis:

- **Top, time [s]:** the execution time of every repeat, on a logarithmic scale.
  - **Dots:** repeats that are kept.
  - **Crosses:** repeats that are rejected: more than 15% slower than the fastest repeat of the
    same configuration and number of nodes, in total time. With `-t`, the times of the timer are
    shown, but the repeats are still kept or rejected based on their total time.
  - **Line:** the mean of the kept repeats. This is the value used in all other figures.
  - **Numbers at the top:** `kept/total` repeats for every number of nodes, for example `3/3`,
    or `2/5` when 3 of 5 repeats were rejected. **In red** when fewer than 2 repeats are kept:
    the value of that point rests on a single run.
- **Bottom, diff. [%]:** the difference of every repeat with respect to the mean of the kept
  repeats, t/t_mean − 1. This shows the spread between repeats at the same scale for every
  number of nodes. The scale is linear between −10% and
  +10%, and logarithmic beyond, so that far outliers still fit.
  - **Dotted grey lines:** ±5% around the mean.
  - **Red dashed line:** the rejection threshold, 15% above the fastest repeat. On this scale it
    lies at 1.15·t_min/t_mean − 1, usually around +10 to +13%. Every repeat above it is rejected.
    (Not drawn with `-t` since the threshold is on the total time.)

## How to deal with outliers

Normally the spread between repeats is small (2-5%).
Outliers can occur for various reasons. A single outlier is usually not a big issue and can simply be a system hiccup. Try relaunching the offending run. Ideally, you should be able to reproduce the execution time at least twice. The figure warns when there are fewer than two repeats whose time is within 15% of the fastest (red labels, e.g. 1/3). In that case, the value of a data point would rest on a single run. Relaunch runs that need more repeats
(see [Verify and relaunch](../benchmarking/running_benchmarks.md#4-verify-and-relaunch)).

If there are many outliers or the spread between points is often larger than 5%, you should check the following in the RAMSES logs. [check_slow_runs](../benchmarking/validation.md#checking-slow-runs) does these checks for you.

- Check whether slow runs have a node in common (see list at the top of the log files). This could indicate a **bad node** on the cluster.

- **Bad nodes** will also show up in the timer breakdown. If there is a large difference between the min and max for a compute- or memory-bound timer, this implies nodes have to wait for the slow node to complete computation.

- If the timers for communication-heavy regions show a slowdown while the times for compute-bound regions remain similar, this points to an issue with **MPI** or the **network**.


**To exclude suspected bad nodes**, add them to `clusters/<cluster>/bad_nodes.txt` (see [Bad nodes](../benchmarking/bad_nodes.md)). It is encouraged to also report these to the computing center.

**Network issues** are more tricky to handle. You can try resubmitting at a different time of the day. If the problem persists, you may try changing the MPI configuration. Best is simply to contact the cluster support.

