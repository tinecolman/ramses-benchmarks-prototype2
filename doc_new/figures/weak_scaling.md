# Analysis: weak scaling

This figure answers the question: *does the time stay the same when the problem and the number of
nodes grow together?* It follows runs with the same amount of work per node: doubling the
resolution gives 8 times more cells (in 3D), run on 8 times more nodes.

Weak scaling is currently only possible for setups whose resolutions are numbers of cells per dimension
(uniform grids, e.g. sedov and cosmo), not for setups with resolution labels such as `highres`. When AMR is enabled, the number of cells per MPI ranks is harder to control.

The figure uses the standard series: it starts on 1 node at the smallest resolution, e.g.
256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes. The
other series (starting on more nodes or at a larger resolution) are shown in the
[combined scaling figure](scaling_combo.md).

The efficiency is E = t<sub>ref</sub> / t, where t<sub>ref</sub> is the time at the start of the
series: ideal weak scaling is E = 100%.

The script works like the [strong scaling](strong_scaling.md) script, with the same options and
the same three main uses, illustrated in the examples below:
- **best scaling** of one benchmark results folder (default): how well the code weak scales,
  MPI-only or hybrid MPI+OpenMP;
- **all configurations** of one benchmark results folder: which MPI×OMP configuration scales best;
- **comparison** of several benchmark results folders: two commits (before and after a code
  change), or several clusters. Any folders can be compared; it is up to you to make sure the
  comparison makes sense.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best scaling for MPI+OpenMP versus MPI-only](#example-1-best-scaling-for-mpiopenmp-versus-mpi-only)
- [Example 2: all MPI+OMP configurations, with common reference](#example-2-all-mpiomp-configurations-with-common-reference)
- [Example 3: all configurations, each relative to itself](#example-3-all-configurations-each-relative-to-itself)
- [Example 4: comparison of two commits](#example-4-comparison-of-two-commits)
- [Example 5: comparison of clusters](#example-5-comparison-of-clusters)
- [Example 6: several timers](#example-6-several-timers)
- [Example 7: several timers, best configuration per timer](#example-7-several-timers-best-configuration-per-timer)
- [In a multi-panel figure](#in-a-multi-panel-figure)
- [How to interpret weak scaling figures](#how-to-interpret-weak-scaling-figures)


## How to make it

From the command line, for analysing one folder use

```bash
python openmp/weak_scaling.py <results folder> [options]
```

or for comparing multiple result folders, use
```bash
python openmp/weak_scaling.py <results folder 1> <results folder 2> [...] [options]
```
with as many folders as you want.

The figure output names are automatically generated from the chosen options, e.g.
`weak_best_cosmo_lumi_f5b7b39b.png`. All options can be combined, also with several folders,
even when the combination makes little sense (e.g. `--configs all` with several folders). The
examples below demonstrate the combinations that are useful.

The options are those of the strong scaling script, except two: there is no `-r`, since the series
uses several resolutions, and no efficiency panel, since the figure itself shows the efficiency.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves of every folder: `best` (the fastest MPI x OMP configuration on every number of nodes, MPI-only included), `all` (every configuration, one line each), `mpi` (MPI-only) or one configuration, e.g. `16x7`. |
| `--no-mpi` | MPI-only drawn | With `best` and `all`: leave out the MPI-only comparison curve. Without OpenMP runs, `best` still draws MPI-only, as it is the fastest. |
| `--reference` | `own` | `own`: every curve relative to its own start, so that it starts at 100%, which shows pure scaling; `common`: all curves relative to the same reference time (MPI-only of the first folder at the start of its series), so that a curve above another one is faster. |
| `--annotate` | no | Write the efficiency at the end of every curve. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration (a cross for MPI-only); `circle`: simple circles. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | One or more timers instead of the total time: timer names, modules (e.g. `'particles - book keeping'`) or sums of timers (`'label=timer a+timer b'`), see [working with timers](timers.md). Several timers: one folder only, one curve per timer, not with `--configs all`. |
| `--modules` | off | Adds the modules of the setup and `other` to the timers: a shortcut for `-t total <modules> other`, see [working with timers](timers.md#the-modules-of-a-setup---modules). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |

From a Python script, with the same options (one folder, or a list of folders):

```python
import weak_scaling
weak_scaling.plot(results_dirs, configs='best',
                  outdir='.', timer='total',
                  show_mpi=True, reference='own',
                  annotate=False, markers='config', best_for='total')
```

`timer` is a timer name or a list of timer names. The function returns the names of the figures.


## Example 1: best scaling for MPI+OpenMP versus MPI-only

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --annotate
```

```python
import weak_scaling
weak_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', annotate=True)
```

![Weak scaling, MPI-only and best configuration, cosmo on LUMI](images/weak_best_cosmo_lumi_f5b7b39b.png)

Elements in the figure:
- **Horizontal axis:** number of nodes, with the resolution below in brackets.
- **Vertical axis:** weak scaling efficiency in %, on a linear scale adapted to the data.
- **Blue line:** the fastest configuration on every number of nodes, MPI-only included. The marker
  shape shows which configuration it is.
- **Dashed black line, small crosses:** MPI-only, for comparison. Can be removed with `--no-mpi`
  or `show_mpi=False`. For benchmark results without OpenMP runs, it is the only curve, detected
  automatically.
- **Grey line:** ideal weak scaling, E = 100%.
- **Markers:** every point has a marker whose shape shows the MPI×OMP configuration of the point,
  a cross for MPI-only (legend at the lower left). With `--markers circle`, all points would be
  plain circles.
- **Percentages:** the efficiency at the end of every curve (`--annotate`). This is the style of
  the paper Colman et al 2026.

In the example, MPI-only keeps 86% efficiency on 8 nodes but drops to 42% on 64 nodes: the run at
resolution 1024 on 64 nodes takes more than twice as long as the run at 256 on 1 node. The best
configuration (64×2 on 8 nodes, 16×8 on 64 nodes) keeps 77%.

Note that each curve is relative to its own start. So the blue curve shows how well the best
configuration *scales*, not how much faster it is than MPI-only; for that, see example 2 or the
[speedup figure](openmp_speedup.md).

## Example 2: all MPI+OMP configurations, with common reference

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --configs all --reference common --markers circle
```

```python
weak_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                  configs='all', reference='common',
                  markers='circle')
```

![Weak scaling, all configurations, common reference, cosmo on LUMI](images/weak_all_common_cosmo_lumi_f5b7b39b.png)

This figure uses the same data as example 1 but now shows the behaviour of each MPI×OMP
configuration separately. It shows one line per configuration, colors as in the
[speedup figure](openmp_speedup.md), with simple circles as markers. With the default `--markers config`,
each gets its own marker shape.

Here all curves are relative to the time of MPI-only at the start of the series (using
`--reference common`). A curve above another one means it is faster: in the example, MPI-only is
the fastest on 1 node, and 4×32 runs at 56% of its speed. On 64 nodes, MPI-only and 128×1 are the
slowest, and 16×8 is the fastest (77% of the time of MPI-only on 1 node).

## Example 3: all configurations, each relative to itself

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --configs all --markers circle
```

```python
weak_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                  configs='all', markers='circle')
```

![Weak scaling, all configurations, each relative to itself, cosmo on LUMI](images/weak_all_cosmo_lumi_f5b7b39b.png)

The same data as in example 2, but now each configuration starts at 100%. This shows how well each
configuration scales, not how fast it is: in the example, the more threads, the better the
scaling. 4×32 keeps 83% on 64 nodes, although example 2 shows it is one of the slowest
configurations; MPI-only and 128×1 drop to 42% and 44%.

## Example 4: comparison of two commits

```bash
python openmp/weak_scaling.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --no-mpi
```

```python
weak_scaling.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                   f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                  show_mpi=False)
```

![Weak scaling, comparison of two commits, best configuration, sedov on MareNostrum 5](images/weak_compare_best_nompi_sedov_marenostrum_7308417b-f5b7b39b.png)

Elements in the figure:
* One color per folder, in the order given on the command line (dark to light). The legend shows
  the parts of the folder names that differ (here branch, date and commit); the title shows those
  that are the same (sedov setup on MareNostrum).
* With the default `--configs best`, every folder has its fastest configuration, the markers
  showing which one. dev2024-10 has no OpenMP runs, so its curve is MPI-only. `--no-mpi` leaves
  out the MPI-only comparison curve of SPACE-v1.0 (without it, it is drawn as a dashed line).
* With the default `--reference own`, each curve starts at 100%: the figure compares how well the
  two commits scale. `--reference common` shows which one is faster.

In the example, the vertical axis only spans about 85–100%: both versions weak scale well.

## Example 5: comparison of clusters

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo --no-mpi
```

```python
import glob
weak_scaling.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')),
                  show_mpi=False)
```

![Weak scaling, comparison of clusters, best configuration, cosmo](images/weak_compare_best_nompi_cosmo_leonardo-lumi-marenostrum_f5b7b39b.png)

The same commit on three clusters, the best configuration of each, relative to itself. The

With many folders the configuration markers become hard to read: use `--markers circle`. If there
are more configurations than marker shapes, only the configurations on the curves get a shape; if
there are still too many, circles are drawn.

## Example 6: several timers

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'poisson - phi multigrid' 'poisson - rho' 'particles - update' 'particles - book keeping' \
    --no-mpi
```

```python
weak_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                  timer=['total', 'poisson - phi multigrid', 'poisson - rho',
                         'particles - update', 'particles - book keeping'],
                  show_mpi=False)
```

![Weak scaling of the total time and four timers, best configuration for the total time, cosmo on LUMI](images/weak_best_nompi_total+poisson-phi-multigrid+poisson-rho+particles-update+particles-book-keeping_cosmo_lumi_f5b7b39b.png)

This example is similar to example 1, but shows several timers, one curve each: two timers of the
gravity solver and two modules of the particles (sums of timers). See
[working with timers](timers.md) for the names, the sums of timers, the colors and the
restrictions, and [the timers of a module](timers.md#example-the-timers-of-a-module) for timers
that are not modules. `--no-mpi` leaves out the MPI-only curve of every timer, which would double the
number of curves.

By default (`--best-for total`), every timer is shown on the configuration that is the fastest for
the total time: the run you would choose. In the example, the multigrid solver follows the total
time: it sets the weak scaling of the whole code since it takes most of the total time. The particle update scales very well, while the particle book keeping scales badly.

## Example 7: several timers, best configuration per timer

```bash
python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --modules --no-mpi --best-for timer
```

```python
weak_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                  timer=['total', 'modules'],
                  show_mpi=False,
                  best_for='timer')
```

![Weak scaling of the total time and the modules, best configuration per timer, cosmo on LUMI](images/weak_best_nompi_besttimer_total+modules_cosmo_lumi_f5b7b39b.png)

`--modules` adds the modules of the setup and `other` to the total time, a shortcut for listing
them with `-t` (see [working with timers](timers.md#the-modules-of-a-setup---modules)): the timers
of example 6, plus `amr - coarse levels` and `other`. Every one is now shown on the configuration
that is the fastest *for that timer* (`--best-for timer`): the best each part of the code could do
on its own.

In the example, the particle update keeps perfect scaling with MPI-only, and the book keeping is a bit better than in example 6. We see however that the optimal number of OpenMP threads for is different from the one chosen for the multigrid solver. Since the mulitgrid solver is what dominates the time, the loss of scaling for the particle modules shown in
example 6 comes from running with the number of threads chosen for the multigrid solver.

## In a multi-panel figure

A figure like the one of the paper: one panel per setup with weak scaling, the three clusters in
every panel, with the best configuration and MPI-only. For the general setup of such a script (the
Python path, the archive), see [making multi-panel figures](multiplots.md).

```python
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import weak_scaling, strong_scaling
from results import CLUSTER_LABELS
from style import set_nodes_axis, save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
clusters = {'marenostrum': 'tab:blue', 'lumi': 'tab:orange', 'leonardo': 'tab:green'}
setups = ['sedov', 'cosmo']

fig, axes = plt.subplots(1, 2, figsize=(8, 3.8), sharey=True)
for ax, setup in zip(axes, setups):
    resos = {}   # resolution of every number of nodes of the series
    for cluster, color in clusters.items():
        times, series = weak_scaling.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_{setup}')
        resos.update({n: reso for reso, n in series})
        # MPI-only and the best configuration on every number of nodes of the series
        for kind, curve_times, configs in strong_scaling.folder_curves(weak_scaling.series_times(times, series), 'best'):
            efficiencies = weak_scaling.own_efficiency(curve_times)
            nodes = sorted(efficiencies)
            style = dict(lw=1, ls='--', alpha=0.7) if kind=='mpi' else dict(lw=2)
            ax.plot(nodes, [efficiencies[n] for n in nodes], color=color, marker='o', markersize=3, **style)
    ax.axhline(100, color='lightgrey', zorder=0)   # ideal
    set_nodes_axis(ax, set(resos))
    # the resolution under the number of nodes
    ax.set_xticks(sorted(resos), labels=[f'{n}\n({resos[n]})' for n in sorted(resos)])
    ax.set_xlabel('number of nodes (resolution)')
    ax.set_title(setup)
axes[0].set_ylim(0, 110)
axes[0].set_ylabel('weak scaling efficiency [%]')
# one legend above the panels: the clusters (colors) and the curves (line styles)
cluster_handles = [mlines.Line2D([], [], color=color, lw=2, label=CLUSTER_LABELS.get(cluster, cluster))
                   for cluster, color in clusters.items()]
style_handles = [mlines.Line2D([], [], color='grey', lw=2, label='best'),
                 mlines.Line2D([], [], color='grey', lw=1, ls='--', label='MPI-only'),
                 mlines.Line2D([], [], color='lightgrey', label='ideal')]
legend = fig.legend(handles=cluster_handles+style_handles, loc='lower center', ncol=6, fontsize=9,
                    handlelength=1.5, bbox_to_anchor=(0.5, 0.98), frameon=False)
save_figure(fig, 'multiplot_weak_scaling_setups.png', extra_artists=[legend])
```

![Weak scaling efficiency of sedov and cosmo on three clusters, best configuration and MPI-only](images/multiplot_weak_scaling_setups.png)

`weak_scaling` has no function that draws one panel: `load` gives the times of every
configuration and the standard series, `series_times` keeps the times along the series,
`strong_scaling.folder_curves(..., 'best')` chooses the curves (MPI-only first, then the best
configuration), and `own_efficiency` gives the efficiency of a curve relative to its own start.

The resolution of every number of nodes is taken from the series and written under the ticks. The
panels share the y-axis, and one legend above the panels gives the clusters (colors) and the curves
(line styles). The paper script (`studies/openmp-paper-2026/best_weak_scaling.py`) chooses the best
configuration among the hybrid ones only, and adds the efficiencies and one row per cluster.

## How to interpret weak scaling figures

- The efficiency always drops somewhat: with more nodes, there are more MPI processes to
  communicate with, and global operations (time step, load balancing) cost more.
- A strong drop from the first to the second point is expected: the first point runs on a single
  node, without communication over the network.
- An efficiency of 50% means that the larger problem on more nodes takes twice as long as the
  smaller one on fewer nodes.
- As for strong scaling, each curve is relative to its own start by default. A best configuration
  with a lower efficiency than MPI-only can still be faster at every point, if it starts lower;
  compare the times with `--reference common` or with the [speedup figure](openmp_speedup.md).
