[Documentation](../README.md) › [Analysing benchmark results](README.md) › OpenMP speedup heatmap

# Analysis: OpenMP speedup heatmap

This figure shows the speedup (or slowdown) of every hybrid MPI×OMP configuration with respect to MPI-only, for
every number of nodes, as a colored grid. It allows to show at  glance which configurations perform best. 
It contains the same data as
[`openmp_speedup.py --configs all`](openmp_speedup.md), but stays readable with many configurations.

## How to make it

```bash
python analysis/openmp_configs.py <results folder>
```

This writes one figure per resolution, `openmp_configs_<setup>_<resolution>_<cluster>_<commit>.png`, in
the current folder. The benchmark results need MPI-only runs, as the reference.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'hydro - godunov'`, a module or a sum of timers, see [working with timers](timers.md). Several timers give one panel each, see [several timers](#several-timers). |
| `--modules` | off | One panel per module, see [speedup per module](#speedup-per-module). `-t` is then ignored. |
| `--exclude-threads` | none | Numbers of OpenMP threads to leave out, e.g. `--exclude-threads 1 64 128`. |
| `--no-stars` | stars drawn | Leave out the stars that mark the fastest configurations. |

From a Python script:

```python
import openmp_configs
openmp_configs.plot(results_dir, resos='all', outdir='figures', timer='total',
                    modules=False, excluded_threads=(), stars=True)
```

`timer` is one timer, or a list of timers for one panel each.

## Example

![Speedup heatmap, sedov 1024 on Leonardo](images/openmp_configs_sedov_1024_leonardo_f5b7b39b.png)

## What it shows

- **Columns:** numbers of nodes.
- **Rows:** hybrid configurations, `MPI processes per node × OpenMP
  threads per process`, with the number of threads increasing from bottom to top (MPI-only is the reference and has no row).
- **Color:** the speedup as a factor t<sub>MPI-only</sub> / t<sub>hybrid</sub>.
  - **Teal:** faster than MPI-only; **orange:** slower.
  - **White:** within 2% of MPI-only.
  - The color scale is stretched near 1, so that differences of 10% are clearly visible, and saturates at
    ×10 and ÷10. The colorbar is labelled in factors: ×1.2 is 20% faster, ÷2 twice as slow.
- **Stars:** in every column, the fastest hybrid configuration (large star), and the configurations
  within 2% (medium) and 5% (small) of it. Several stars in a column mean that the choice between
  them does not matter much.
- **Hatched cells:** configurations not run, or without valid runs, on that number of nodes.

## How to read it

- A row of stars across all columns is a configuration that can be used at every scale.
- A row that turns from orange to teal with the number of nodes is a configuration that only pays
  off at large scale, when communication dominates.
- Rows with many threads per MPI process are often slower (orange) on a few nodes: the parts of the
  code that are not yet parallelised with OpenMP run on one thread per process.

## Speedup per module

```bash
python analysis/openmp_configs.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_cosmo --modules --no-stars
```

With `--modules`, the figure has one panel per module of the code, to show how each module responds
to OpenMP on its own. The total speedup of a configuration is a mix of modules that gain and modules
that lose; this figure separates them. The file name is
`openmp_configs_modules_<setup>_<resolution>_<cluster>_<commit>.png`.

![Speedup per module, cosmo 1024 on Leonardo](images/openmp_configs_modules_cosmo_1024_leonardo_f5b7b39b.png)

- **One panel per module**, with the modules of the [time per module](timer_breakdown.md) figure,
  then `other` and the **total time** (bold title). All panels have the same rows and columns.
- **Stars** (left out here with `--no-stars`): the fastest configurations for every module on its
  own. They show which configuration suits a module best, which is often not the fastest one for
  the total time (bold panel).
- A timer missing from the log of the hybrid run (RAMSES leaves out timers that are too small)
  counts as 0 s, an infinite speedup, shown in the darkest teal.

How to read it:
- Read the panels together with the [time per module](timer_breakdown.md): a module with a large
  speedup but a small share of the time does not change the total much.
- A module that is orange in every configuration does not benefit from OpenMP, or is slowed down by
  it: in the example, the CIC mass deposition (`gravity - rho (CIC)`) on Leonardo. These are the
  candidates for further work on the OpenMP implementation.
- A module that turns teal at large numbers of nodes gains from having fewer MPI processes, e.g.
  through fewer and larger messages, rather than from the threads themselves.

## Several timers

```bash
python analysis/openmp_configs.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'poisson - rho' 'poisson - phi multigrid' 'particles=particles - update+particles - book keeping' \
    --exclude-threads 64 128
```

Several timers give one panel each, in the given order, with the same layout as the speedup per
module: here the total time, two gravity timers and the sum of the particle timers, without the
configurations of 64 and 128 threads.

![Speedup of the total time and three timers, cosmo 1024 on LUMI](images/openmp_configs_total+poisson-rho+poisson-phi-multigrid+particles_cosmo_1024_lumi_f5b7b39b.png)

## In a multi-panel figure

The heatmaps of sedov 1024 on three clusters, side by side, with one colorbar (see
[making multi-panel figures](multiplots.md) for the setup of the script):

```python
from matplotlib import pyplot as plt
import openmp_configs
from results import CLUSTER_LABELS
from style import save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
clusters = ['marenostrum', 'lumi', 'leonardo']

fig, axes = plt.subplots(1, 3, figsize=(13, 3.5), layout='constrained')
for ax, cluster in zip(axes, clusters):
    times = openmp_configs.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_sedov')
    image, ticks, labels = openmp_configs.draw(ax, times['1024'])
    ax.set_title(CLUSTER_LABELS.get(cluster, cluster))
for ax in axes[1:]:
    ax.set_ylabel('')
# one colorbar for all panels: the color scale is the same in all heatmaps
cbar = fig.colorbar(image, ax=axes, pad=0.02, fraction=0.03)
cbar.set_ticks(ticks, labels=labels)
cbar.ax.minorticks_off()
cbar.set_label('slower  |  faster than MPI-only')
save_figure(fig, 'multiplot_heatmaps_sedov_1024.png')
```

![Speedup heatmaps of sedov 1024 on MareNostrum 5, LUMI and Leonardo](images/multiplot_heatmaps_sedov_1024.png)

The clusters have different numbers of cores per node, and so different configurations: the
panels do not share the y-axis.

`draw` makes one heatmap with its stars and returns the image and the ticks of the colorbar. For
panels that must share their rows and columns, e.g. several timers of one cluster, use
`speedup_grids`, then `draw_grid` and `draw_stars` on every panel.
