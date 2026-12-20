[Home](../../README.md) › [Analysing benchmark results](README.md) › Time per module

# Analysis: time per module

This figure how the total execution time is divided among the different modules of the code (hydro solver, gravity, particles, AMR, ...), as a function of the number of nodes. It
shows which parts of the code dominate at small and at large scale, and so which parts would be worth optimising.

The shares only say how the time is divided. For the absolute times, use the [execution time](execution_time.md) figure with `-t`.
To study in more detail the difference between MPI-only and OpenMP use [gain decomposition](gain_decomposition.md). 


## How to make it

From the command line:
```bash
python analysis/timer_breakdown.py <results folder> [options]
```

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `best`: use the fastest configuration per number of nodes, MPI-only included; `mpi`: use only data from MPI-only runs. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |


From a Python script:
```python
import timer_breakdown
timer_breakdown.plot(results_dir, configs='mpi', resos='all', outdir='./')
```

## Example: breakdown for the best MPI x OPM config

![Time per module, best configuration, cosmo 1024 on Leonardo](images/module_share_best_cosmo_1024_leonardo_f5b7b39b.png)

Elements in the figure:
- **Horizontal axis:** number of nodes. **Vertical axis:** % of the total time, stacked to 100%.
- **Colored areas:** one per module or module group (sum of multiple timers). The time of a module is read from the timer table at the end
  of the RAMSES log (average over the MPI processes).
- **Modules shown** are those that take at least 5% of the total time in some run (see
[the modules shown](timers.md#the-modules-shown---modules)). The timers are summed into modules as
given by [`gather/timer_modules.md`](../../gather/timer_modules.md); to group them differently, see
[your own grouping](timers.md#modules-timers-summed-by-part-of-the-code). All timers not shown
separately are grouped under **`other` (grey)**.
- **MPI x OMP config at the top**: when using `best`, the configuration used on every number of nodes is written above the axes. It is the fastest configuration in total time, MPI-only included.

The colors for modules are defined in [`gather/timer_modules.md`](../../gather/timer_modules.md), so a module keeps the same color across all figures (see for example [speedup per module](openmp_configs.md#speedup-per-module) and 
[gain decomposition](gain_decomposition.md)). By default: blues for hydro, greens for gravity, oranges for
particles, yellows and browns for AMR and load balance.

In this example, we see that the share of the multigrid solver increases for large number of nodes, hinting at bad strong scaling.

## Multi-panel example: a multi-panel figure

The functions of `timer_breakdown.py` can draw the module shares of several benchmark results, or
of MPI-only and the best configuration, side by side. See
[making multi-panel figures](multiplots.md) for the `sys.path` lines at the top of the script.

### One panel per setup

The MPI-only shares of sedov, cosmo and galaxy on Leonardo, with one legend, as in the paper:

```python
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches
import timer_breakdown
from results import load_results
from timings import select_modules
from style import save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
setups = {'sedov': '1024', 'cosmo': '1024', 'galaxy': 'highres'}

# load first: the legend holds the modules of all setups, and the panels share the x-axis
labels, colors, data = {}, {}, {}
for setup, reso in setups.items():
    results_dir = f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_{setup}'
    runs = load_results(results_dir)
    # the modules taking at least 5% of the time in the runs of the setup
    modules = select_modules(runs)
    setup_labels, setup_colors = timer_breakdown.module_labels_colors(modules)
    labels.update(setup_labels)
    colors.update(setup_colors)
    times = timer_breakdown.load(results_dir, runs, modules)[reso]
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
# a fixed list of modules (or timings.select_modules(runs), as the figure script)
modules = ['gravity - multigrid', 'gravity - rho (CIC)', 'particles - update', 'particles - book keeping']
times = timer_breakdown.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', modules=modules)['1024']
labels, colors = timer_breakdown.module_labels_colors(modules)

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
