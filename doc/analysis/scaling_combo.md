[Documentation](../README.md) › [Analysing benchmark results](README.md) › Combined strong and weak scaling

# Analysis: combined strong and weak scaling

This figure shows all resolutions of one benchmark results folder in one plot, with both the strong
scaling and all the weak scaling series. It gives a complete overview of the scaling of a setup on a
cluster, and shows which combinations of resolution and number of nodes have been run.

The quantity plotted is the performance 1/t (higher is better), as a function of the number of
nodes:
- **Strong scaling:** one curve per resolution. Ideal scaling is a line of slope 1: twice the nodes,
  twice the performance.
- **Weak scaling:** runs with the same work per node, (resolution, n nodes) → (2 × resolution,
  8n nodes) → ... Ideal weak scaling is a horizontal line: same work per node, same time. Unlike the
  [weak scaling figure](weak_scaling.md), all series are shown, not only the one starting on 1 node.

For this figure to make sense, the setup needs at least one weak scaling series, so resolutions
that are numbers of cells per dimension (uniform grids, e.g. sedov and cosmo). For other setups,
use the [strong scaling](strong_scaling.md) script instead.

The script has fewer options than the strong scaling script: it takes one benchmark results
folder, and the figure shows one curve per resolution, for the configuration chosen with
`--configs`, in a single panel.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best configuration](#example-1-best-configuration)
- [Example 2: MPI-only to compare to best configuration](#example-2-mpi-only-to-compare-to-best-configuration)
- [Example 3: more resolutions, with circle markers](#example-3-more-resolutions-with-circle-markers)
- [In a multi-panel figure](#in-a-multi-panel-figure)
- [How to interpret combined scaling figures](#how-to-interpret-combined-scaling-figures)


## How to make it

From the command line, use

```bash
python analysis/scaling_combo.py <results folder> [options]
```

The figure output names are automatically generated from the chosen options, e.g.
`combo_best_cosmo_lumi_f5b7b39b.png`. All resolutions of the benchmark results are plotted, so
there is no `-r` option.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curve of every resolution: `best` (the fastest configuration on every number of nodes, MPI-only included), `mpi` (MPI-only) or one configuration, e.g. `16x7`. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration (a cross for MPI-only); `circle`: simple circles. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'poisson - phi multigrid'`, a module or a sum of timers, see [working with timers](timers.md). One timer only: the figure already has one curve per resolution (for several timers, see the [strong](strong_scaling.md#example-6-several-timers) and [weak](weak_scaling.md#example-6-several-timers) scaling figures). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for the timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |
| `--legend` | `inside` | `inside`: the legends in the corners left free by the curves, the y-axis extended so that they cover no point; `outside`: right of the axes; `none`: no legend. |

From a Python script, with the same options:

```python
import scaling_combo
scaling_combo.plot(results_dir, configs='best',
                   outdir='.', timer='total',
                   markers='config', best_for='total')
```

The function returns the names of the figures.


## Example 1: best configuration

```bash
python analysis/scaling_combo.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
```

```python
import scaling_combo
scaling_combo.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
```

![Combined strong and weak scaling, best configuration, cosmo on LUMI](images/combo_best_cosmo_lumi_f5b7b39b.png)

Elements in the figure:
- **Solid colored lines:** strong scaling, one color per resolution.
  of the OpenMP configurations in the other figures.
- **Dashed dark lines:** weak scaling series, connecting the resolutions.
- **Dotted lines:** the ideal of each curve, from its first point: diagonal for strong scaling,
  horizontal for weak scaling.
- **Markers:** the shape shows the fastest configuration on that point, a cross for MPI-only
  (legend at the lower right). With `--markers circle`, all points would be plain circles.
- **Vertical axis range:** it covers the times of all configurations of the benchmark results, not
  only those plotted, so that the figures of the same folder for different `--configs` have the
  same axes (see [example 2](#example-2-mpi-only-to-compare-to-best-configuration)).


## Example 2: MPI-only to compare to best configuration

```bash
python analysis/scaling_combo.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --configs mpi
```

```python
scaling_combo.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', configs='mpi')
```

![Combined strong and weak scaling, MPI-only, cosmo on LUMI](images/combo_mpi_cosmo_lumi_f5b7b39b.png)

To compare MPI-only with the best configuration, make the figure with `--configs mpi` and put it
next to the default one (example 1). Both have the same axes and the same colors, so the curves
can be compared directly. For any other fixed configuration, use e.g. `--configs 16x8`. The configuration is listed in the title.

In the example, MPI-only is as fast as the best configuration up to 8 nodes, but its strong
scaling curves flatten earlier. Because of this, also the weak scaling
series of MPI-only falls.

## Example 3: more resolutions, with circle markers

```bash
python analysis/scaling_combo.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov --markers circle
```

```python
scaling_combo.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov', markers='circle')
```

![Combined strong and weak scaling, best configuration, circle markers, sedov on LUMI](images/combo_best_sedov_lumi_f5b7b39b.png)

Sedov on LUMI has four resolutions, 256 to 2048, and more weak scaling series than cosmo. With
`--markers circle` the points are plain circles and there is no legend of the configurations.

In the example the scaling is excellent: the weak scaling series are almost flat and the strong scaling curves stay close to their ideal
up to the largest numbers of nodes.

## In a multi-panel figure

The combined figure of cosmo, best configuration, on three clusters side by side. For the general
setup of such a script (the Python path, the archive), see
[making multi-panel figures](multiplots.md).

```python
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import scaling_combo
from results import CLUSTER_LABELS
from style import results_styles, add_config_legend, set_nodes_axis, save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
clusters = ['marenostrum', 'lumi', 'leonardo']

# load first: the colors of the resolutions and the markers must be the same in all panels
curves = {}   # {cluster: {reso: {nodes: (time, config)}}}, of the best configuration
for cluster in clusters:
    times = scaling_combo.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_cosmo')
    curves[cluster] = scaling_combo.curves(times, 'best')
resos = sorted({reso for reso_curves in curves.values() for reso in reso_curves}, key=int)
colors = {reso: plt.get_cmap(scaling_combo.CMAP)(0.9*i/(len(resos)-1)) for i, reso in enumerate(resos)}
markers, core_configs, _ = results_styles([[c for t, c in curve.values()] for reso_curves in curves.values()
                                           for curve in reso_curves.values()])

fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
for ax, cluster in zip(axes, clusters):
    scaling_combo.draw(ax, curves[cluster], markers, colors)
    set_nodes_axis(ax, {n for curve in curves[cluster].values() for n in curve})
    ax.set_yscale('log')
    ax.set_title(CLUSTER_LABELS.get(cluster, cluster))
axes[0].set_ylabel('performance 1/t [1/s]')
# one legend for the resolutions and the guide lines, one for the configurations
handles = [mlines.Line2D([], [], color=color, lw=1.7, label=reso) for reso, color in colors.items()]
handles += [mlines.Line2D([], [], color=scaling_combo.WEAK_COLOR, ls='--', label='weak scaling'),
            mlines.Line2D([], [], color=scaling_combo.IDEAL_COLOR, ls=':', label='ideal')]
legend = fig.legend(handles=handles, loc='lower center', ncol=len(handles), bbox_to_anchor=(0.5, 0.98),
                    frameon=False)
config_legend = add_config_legend(axes[-1], core_configs, markers, loc='upper left', bbox_to_anchor=(1.02, 1))
save_figure(fig, 'multiplot_scaling_combo_cosmo.png', extra_artists=[legend, config_legend])
```

![Combined strong and weak scaling, best configuration, cosmo on MareNostrum 5, LUMI and Leonardo](images/multiplot_scaling_combo_cosmo.png)

`curves(times, 'best')` gives the best curve of every resolution, and `draw` draws them, with the
weak scaling series and the ideal lines, in the axes you give. All curves are made before drawing,
so that the colors of the resolutions and the markers of the configurations (`results_styles`) are
the same in all panels. The colors use the colormap of the figure script (`scaling_combo.CMAP`).

The panels share the y-axis, so the performance of the clusters can be compared directly. The
legend of the resolutions and guide lines is above the panels, that of the configurations right of
the last panel; `save_figure` keeps both in the saved image (`extra_artists`).

## How to interpret combined scaling figures

- The vertical distance between a curve and its dotted line is the loss of efficiency.
- The weak scaling lines connect the strong scaling curves: a flat dashed line means that the code
  handles a 2× larger resolution on 8× more nodes in the same time.
- A strong scaling curve that goes down means that the run is slower than with fewer nodes.
- Comparing the figures of `--configs mpi` and `--configs best` shows where OpenMP helps: the best
  curves are higher than the MPI-only ones, mostly at the largest numbers of nodes of each
  resolution.

See also  [strong scaling figure](strong_scaling.md) and [weak scaling figure](weak_scaling.md)