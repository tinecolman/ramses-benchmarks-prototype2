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

## In a multi-panel figure

The functions of `timer_breakdown.py` can draw the module shares of several benchmark results, or
of MPI-only and the best configuration, side by side. See
[making multi-panel figures](multiplots.md) for the `sys.path` lines at the top of the script.

### One panel per setup

The MPI-only shares of sedov, cosmo and galaxy on Leonardo, with one legend, as in the paper:

```python
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches
import timer_breakdown
from style import save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
setups = {'sedov': '1024', 'cosmo': '1024', 'galaxy': 'highres'}

# load first: the legend holds the modules of all setups, and the panels share the x-axis
labels, colors, data = {}, {}, {}
for setup, reso in setups.items():
    setup_labels, setup_colors = timer_breakdown.module_labels_colors(timer_breakdown.setup_modules(setup))
    labels.update(setup_labels)
    colors.update(setup_colors)
    times = timer_breakdown.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_{setup}')[reso]
    data[setup] = timer_breakdown.mpi_shares(times)
all_nodes = sorted({n for nodes, shares in data.values() for n in nodes})

with plt.rc_context(timer_breakdown.STYLE):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3), sharey=True)
    for ax, (setup, reso) in zip(axes, setups.items()):
        nodes, shares = data[setup]
        timer_breakdown.draw(ax, nodes, shares, colors, all_nodes=all_nodes)
        ax.set_title(f'{setup} {reso}')
        ax.set_xlabel('number of nodes')
    axes[0].set_ylabel('% of total time')
    # one legend for all panels, under them, in the order of MODULE_COLORS ('other' last)
    order = list(timer_breakdown.MODULE_COLORS)
    names = sorted(colors, key=lambda name: order.index(name) if name in order else len(order))
    handles = [mpatches.Patch(color=colors[name], label=labels[name]) for name in names]
    legend = fig.legend(handles=handles, ncol=4, frameon=False, loc='upper center', bbox_to_anchor=(0.5, 0.02))
    save_figure(fig, 'multiplot_module_share_leonardo.png', extra_artists=[legend])
```

![Time per module, MPI-only, sedov 1024, cosmo 1024 and galaxy highres on Leonardo](images/multiplot_module_share_leonardo.png)

- The setups have different modules: the labels and colors of all setups are merged
  (`module_labels_colors` of every setup), and the legend shows them all. A module has the same
  color in every panel.
- `all_nodes` gives all panels the same x-axis, so that a setup with fewer numbers of nodes (here
  galaxy, up to 64 nodes) stops early instead of being stretched.
- `timer_breakdown.STYLE` gives the light frame of the single figures.

### MPI-only and the best configuration

The two versions of the figure, `--configs mpi` and `--configs best`, side by side for cosmo 1024
on LUMI:

```python
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches
import timer_breakdown
from style import save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
times = timer_breakdown.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')['1024']
labels, colors = timer_breakdown.module_labels_colors(timer_breakdown.setup_modules('cosmo'))

mpi_nodes, mpi = timer_breakdown.mpi_shares(times)
best_nodes, best, configs = timer_breakdown.best_shares(times)
all_nodes = sorted(set(mpi_nodes) | set(best_nodes))

with plt.rc_context(timer_breakdown.STYLE):
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    timer_breakdown.draw(axes[0], mpi_nodes, mpi, colors, all_nodes=all_nodes)
    timer_breakdown.draw(axes[1], best_nodes, best, colors, configs, all_nodes)
    axes[0].set_title('MPI-only', pad=22)
    axes[1].set_title('best hybrid configuration (MPI×OMP)', pad=22)   # room for the configurations
    for ax in axes:
        ax.set_xlabel('number of nodes')
    axes[0].set_ylabel('% of total time')
    # legend right of the panels, the module on top of the stack first
    handles = [mpatches.Patch(color=colors[name], label=labels[name]) for name in list(mpi)[::-1]]
    legend = axes[1].legend(handles=handles, frameon=False, loc='upper left', bbox_to_anchor=(1.02, 1))
    save_figure(fig, 'multiplot_module_share_mpi_best_cosmo_1024_lumi.png', extra_artists=[legend])
```

![Time per module, MPI-only and best hybrid configuration, cosmo 1024 on LUMI](images/multiplot_module_share_mpi_best_cosmo_1024_lumi.png)

- `mpi_shares` returns the numbers of nodes and the shares; `best_shares` also returns the
  configurations, which `draw` writes above the axes. The titles get `pad=22` to leave room for
  them.
- `best_shares` takes `excluded_threads` and `min_threads`, to leave configurations out, e.g.
  `best_shares(times, excluded_threads=[64, 128], min_threads=2)`.
- Both panels come from the same benchmark results, so they have the same modules and one legend.
