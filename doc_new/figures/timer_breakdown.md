# Analysis: time per module

This figure shows where the time goes: the share of the total time spent in every module of
the code (hydro solver, gravity, particles, AMR, ...), as a function of the number of nodes. It
shows which parts of the code dominate at small and at large scale, and so which parts are worth
optimising or parallelising with OpenMP.

There are two versions:
- `--configs mpi` (default): the MPI-only runs.
- `--configs best`: the fastest hybrid configuration on every number of nodes, written above the
  figure.

## How to make it

```bash
python openmp/timer_breakdown.py <results folder>
python openmp/timer_breakdown.py <results folder> --configs best
```

This writes one figure per resolution, `module_share_<mpi|best>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `mpi` | `mpi`: MPI-only; `best`: the fastest hybrid configuration per number of nodes. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

The `-t` option is accepted but has no effect: the figure always shows all timers.

From a Python script (see [inspect runs](inspect_runs.md#how-to-make-it) for the `sys.path` line):

```python
import timer_breakdown
timer_breakdown.plot(results_dir, configs='mpi', resos='all', outdir='figures')
```

## Example

![Time per module, MPI-only, cosmo 1024 on Leonardo](images/module_share_mpi_cosmo_1024_leonardo_f5b7b39b.png)
![Time per module, best hybrid configuration, cosmo 1024 on Leonardo](images/module_share_best_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes. **Vertical axis:** % of the total time, stacked to 100%.
- **Colored areas:** one per module. The time of a module is read from the timer table at the end
  of the RAMSES log (average over the MPI processes).
- **`other` (grey):** all timers not shown separately.
- **`best`:** the configuration used on every number of nodes is written above the axes, as
  `MPI processes per node × OpenMP threads per process`. It is the fastest hybrid configuration
  in total time.

The modules shown depend on the benchmark setup, and are set in `SETUP_MODULES` in
`openmp/timer_breakdown.py`. Some RAMSES timers are summed into one module (`TIMER_GROUPS`), e.g.
the hydro ghost-zone exchanges into `hydro - communication`. A module keeps the same color in all
module figures (this one, the [speedup per module](openmp_configs.md#speedup-per-module) and the
[gain decomposition](gain_decomposition.md)): blues for hydro, greens for gravity, oranges for
particles, yellows and browns for AMR and load balance.

The times are computed as for the other figures (see
[How the times are computed](README.md#how-the-times-are-computed)): a repeat whose total time is
more than 15% slower than the fastest one is left out, and the timers of the other repeats are
averaged. A timer missing in a repeat (too small to be written) counts as 0 s. With a single MPI process (serial, or OpenMP-only on one node), RAMSES writes a
simpler timer table, with the time of its only process; it is read as well.

## How to read it

- A module whose share grows with the number of nodes scales worse than the rest of the code. In
  the example, the multigrid solver goes from about 70% to almost 90% of the time.
- Comparing `mpi` and `best` shows which modules gain from OpenMP: their share shrinks in the
  hybrid runs. The [gain decomposition](gain_decomposition.md) shows this directly, in % of the
  MPI-only time.
- The shares only say how the time is divided. For the absolute times, use the
  [strong scaling](strong_scaling.md) figure with `-t`, e.g. `-t 'poisson - phi multigrid'`.
