[Home](../../README.md) › [Analysing benchmark results](README.md) › Gain decomposition

# Analysis: gain decomposition

This figure explains the [speedup](openmp_speedup.md) of the fastest hybrid configuration: it splits the
time saved with respect to MPI-only into the contributions of the modules of the code. It shows
which modules make the gain, and which ones eat part of it.

The contribution of a module is the time it saves, t<sub>MPI,module</sub> − t<sub>hybrid,module</sub>,
in % of the MPI-only total time. The contributions add up to the net gain
1 − t<sub>hybrid</sub>/t<sub>MPI</sub>.

## How to make it

```bash
python analysis/gain_decomposition.py <results folder>
```

This writes one figure per resolution, `gain_decomposition_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder. The benchmark results need MPI-only runs, as the reference.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `best`: the fastest hybrid configuration on every number of nodes; or one configuration, e.g. `--configs 4x28`, on the numbers of nodes where it has runs. |
| `--exclude-threads` | none | Numbers of OpenMP threads not considered for the fastest configuration, e.g. `--exclude-threads 64 128`. |
| `--legend` | `inside` | `inside`: the legends inside the axes, in the corner where they cover the fewest bars; `outside`: right of the axes; `none`: no legend. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | the modules | The timers to show instead of the modules: other groupings of the timers, or a subset, e.g. `-t 'gravity=poisson - phi multigrid+poisson - rho'`. `other` is then the rest of the total time, so that the contributions still add up to the net gain. See [working with timers](timers.md). |

From a Python script:

```python
import gain_decomposition
gain_decomposition.plot(results_dir, resos='all', outdir='figures', excluded_threads=[64, 128],
                        timer=None, legend='inside', configs='best')
```

## Example

![Gain decomposition, cosmo 1024 on Leonardo](images/gain_decomposition_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes, one bar per number of nodes.
- **Left axis:** gain with respect to MPI-only, in % of the MPI-only total time.
- **Stacked bars:** the contribution of every module, with the colors of the
  [time per module](timer_breakdown.md) figure. Modules that save time are stacked upwards from
  zero, modules that lose time downwards.
- **Black marker:** the net gain, the sum of all contributions. Its shape shows which configuration
  is the fastest on that number of nodes (legend of the configurations). The fastest configuration is
  chosen among the hybrid ones only, in total time. A configuration has the same marker as in the
  [OpenMP speedup](openmp_speedup.md) figure of the same benchmark results.
- **Right axis:** the speedup S = t<sub>MPI</sub>/t<sub>hybrid</sub> = 1/(1 − gain) corresponding to
  a net gain.

## How to read it

- The net gain is often small compared with the bars: large gains in some modules are partly
  cancelled by losses in others. In the example, on 1 to 8 nodes, the gain of the multigrid solver
  is cancelled by the loss in the CIC mass deposition and the particles, and the net gain is close
  to zero or negative.
- A marker below zero means that every hybrid configuration is slower than MPI-only on that number
  of nodes.
- The modules with the largest losses are those to look at first when improving the OpenMP
  implementation; the [speedup per module](openmp_configs.md#speedup-per-module) figure shows how they behave in the other
  configurations.

## Your own groups of timers

```bash
python analysis/gain_decomposition.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_cosmo \
    -t 'gravity=poisson - phi multigrid+poisson - rho' 'particles=particles - update+particles - book keeping'
```

```python
gain_decomposition.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_cosmo',
                        timer={'gravity': ['poisson - phi multigrid', 'poisson - rho'],
                               'particles': ['particles - update', 'particles - book keeping']})
```

![Gain decomposition into gravity, particles and other, cosmo 1024 on Leonardo](images/gain_decomposition_gravity+particles_cosmo_1024_leonardo_f5b7b39b.png)

With `-t`, the bars show the given timers instead of the modules: here the gravity
solver and the particles, each a sum of two modules. `other` is the rest of the total time, so
that the bars still add up to the net gain. Timers can also be a subset, e.g. `-t 'poisson - rho'`
to see how much of the gain a single timer makes, the rest going into `other`. See
[working with timers](timers.md) for the names and the sums of timers.

## In a multi-panel figure

The gain decomposition of cosmo 1024 on three clusters, side by side, with shared axes and
legends, as in the paper. See [making multi-panel figures](multiplots.md) for the `sys.path` lines
at the top of the script.

```python
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches
import gain_decomposition, timer_breakdown
from results import CLUSTER_LABELS
from style import assign_config_markers, add_config_legend, save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
clusters = ['marenostrum', 'lumi', 'leonardo']
# the same modules in all panels
modules = ['gravity - multigrid', 'gravity - rho (CIC)', 'particles - update', 'particles - book keeping']
labels, colors = timer_breakdown.module_labels_colors(modules)

# load first: the markers and the x- and y-axes are the same in all panels
data = {cluster: gain_decomposition.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_cosmo',
                                         modules=modules)['1024']
        for cluster in clusters}
markers, core_configs = assign_config_markers([configs for nodes, configs, net, gains in data.values()])
all_nodes = sorted({n for nodes, *rest in data.values() for n in nodes})

with plt.rc_context(timer_breakdown.STYLE):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3), sharey=True)
    low, high = 0., 0.
    for ax, cluster in zip(axes, clusters):
        down, up = gain_decomposition.draw(ax, *data[cluster], colors, markers, all_nodes)
        low, high = min(low, down), max(high, up)
        ax.set_title(f'{CLUSTER_LABELS.get(cluster, cluster)}, cosmo 1024')
        ax.set_xlabel('number of nodes')
    # range of all panels, speedup axis right of the last panel
    right = gain_decomposition.set_gain_axes(axes[0], low, high, axes[-1])
    right.set_ylabel('total speedup')
    axes[0].set_ylabel('gain w.r.t. MPI-only\n[% of MPI-only time]')
    # legends under the panels: the modules, and the configurations of the net gain markers
    handles = [mpatches.Patch(color=colors[name], label=labels[name]) for name in colors]
    module_legend = fig.legend(handles=handles, ncol=3, frameon=False, loc='upper right', bbox_to_anchor=(0.5, 0.02))
    config_legend = add_config_legend(fig, core_configs, markers, loc='upper left', bbox_to_anchor=(0.52, 0.02), frameon=False)
    save_figure(fig, 'multiplot_gain_decomposition_cosmo_1024.png', extra_artists=[module_legend, config_legend])
```

![Gain decomposition of cosmo 1024 on MareNostrum 5, LUMI and Leonardo](images/multiplot_gain_decomposition_cosmo_1024.png)

- `load` returns, per resolution, the numbers of nodes, the best configurations, the net gains
  and the contributions of the modules: `*data[cluster]` passes them on to `draw` in that order.
- The markers of the net gain are chosen once from the best configurations of all panels
  (`assign_config_markers`), so that one legend of the configurations is valid for the whole
  figure.
- `draw` returns the lowest and highest end of the bars. `set_gain_axes` sets the range of all
  panels from them (`sharey=True`), and adds the speedup axis on the right of the last panel.
- `load` takes `excluded_threads`, as `--exclude-threads`. For several setups, merge the labels
  and colors of their modules, as in the [time per module](timer_breakdown.md#in-a-multi-panel-figure)
  example.
