# Analysis: speedup from one code version to another

This figure answers the question: *how much faster is a new version of the code, on the same cluster and setup?* For every number of nodes, it compares the times of one or
more versions with those of a reference version, at one resolution.

The speedup is S = t<sub>reference</sub> / t, on the same number of nodes and in the same
configuration: S > 1 means the new version is faster, S < 1 slower. The first benchmark results
folder given is the reference.

With the default `--configs best`, the figure separates the two sources of the gain:
- **MPI-only compared with MPI-only** (dashed): the gain from changes in the code alone;
- **best compared with best** (solid): the gain a user sees when running each version in its
  fastest MPI x OpenMP configuration. For a reference code version without OpenMP runs, its best is
  MPI-only.
 
The difference between these two curves is the gain from OpenMP.

Unlike the [openmp speedup figure](openmp_speedup.md), which compares the hybrid configurations with MPI-only
*within* one benchmark results folder, this figure compares *between* folders. Any folders can be
compared; it is up to you to make sure the comparison makes sense (the same cluster and setup).


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: code improvements with/without OpenMP](#example-1-code-improvements-withwithout-openmp)
- [Example 2: several timers](#example-2-several-timers)
- [In a multi-panel figure](#in-a-multi-panel-figure)
- [How to interpret version speedup figures](#how-to-interpret-version-speedup-figures)


## How to make it

From the command line, the reference folder first, then one or more folders to compare with it:

```bash
python openmp/version_speedup.py <reference folder> <results folder> [...] [options]
```

This writes one figure per resolution, on the numbers of nodes that both folders have. The figure
output names are automatically generated from the chosen options. All options can be combined,
even when the combination makes little sense. The examples below demonstrate the combinations
that are useful.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves, every one compared with the same curve of the reference: `best` (the fastest configuration of every folder on every number of nodes, MPI-only included), `all` (every configuration that both folders have, one line each), `mpi` (MPI-only) or one configuration, e.g. `16x7`. |
| `--no-mpi` | MPI-only drawn | With `best` and `all`: leave out the MPI-only curve. |
| `--markers` | `config` | `config`: the marker of every point shows the MPI×OMP configuration of the compared folder (a cross for MPI-only); `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | One or more timers instead of the total time, e.g. `-t 'hydro - godunov'`, modules or sums of timers, see [working with timers](timers.md). Several timers: one folder compared with the reference, one curve per timer, not with `--configs all`. Older versions can have other timer names: a sum can list the names of both versions. |
| `--modules` | off | Adds the modules of the setup and `other` to the timers: a shortcut for `-t total <modules> other`, see [working with timers](timers.md#the-modules-of-a-setup---modules). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |

From a Python script, with the same options (a list of folders, the reference first):

```python
import version_speedup
version_speedup.plot(results_dirs, configs='best', resos=None,
                     outdir='.', timer='total',
                     show_mpi=True, markers='config',
                     best_for='total')
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. `timer` is a timer, a
list of timers or a dict of sums of timers (see [working with timers](timers.md)). The function
returns the names of the figures.


## Example 1: code improvements with/without OpenMP

```bash
python openmp/version_speedup.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov
```

```python
import version_speedup
version_speedup.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                      f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'])
```

![Speedup of f5b7b39b with respect to 7308417b, MPI-only and best configuration, sedov 1024 on MareNostrum 5](images/version_speedup_best_sedov_1024_marenostrum_7308417b-f5b7b39b.png)

In this, we compare the version of October 2024 with the OpenMP version of October 2026. This correspond to the commits before and after the SPACE project.

Elements in the figure:
- **Blue line:** the best configuration of the new version compared with the best of the reference. The marker shape shows the MPI x OpenMP configuration of the new version. The reference has no
  OpenMP runs, so its best is MPI-only.
- **Dashed black line, small crosses:** MPI-only of the new version compared with MPI-only of the
  reference. Can be removed with `--no-mpi` or `show_mpi=False`.

In the example, the 2026 version is faster than the 2024 version even with MPI-only. This is due low level optimisations in the hydro solver. The gain is similar on all number of nodes. With OpenMP, we gain even more and the gain is larger on more nodes (improved strong scaling).

## Example 2: several timers

```bash
python openmp/version_speedup.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --modules
```

```python
version_speedup.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                      f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                     timer=['total', 'modules'])
```

![Speedup of f5b7b39b with respect to 7308417b of the total time and the modules, sedov 1024 on MareNostrum 5](images/version_speedup_best_total+modules_sedov_1024_marenostrum_7308417b-f5b7b39b.png)

The same comparison as example 1, for the modules of the code as well as the total time: one
color per timer, best (solid) and MPI-only (dashed) as in example 1. `--modules` adds the modules of
the setup and `other` (the rest of the time) to the total time: the modules of the
[time per module](timer_breakdown.md) figure. The `hydro - communication` module is
the sum of the ghost zone exchanges (see [working with timers](timers.md)). To choose the timers
yourself, list them with `-t`, e.g. `-t 'hydro - godunov' 'hydro - communication'`. Several timers need
one folder compared with the reference. Both versions have the same timer names here; for
versions with different timers, use sums of timers that list the names of both.

By default (`--best-for total`), every timer is compared on the configuration that is the fastest
for the total time, in each version: MPI-only for 2024, 16×7 or 8×14 for 2026.

In the example, the Godunov solver is 25 to 40% faster in the 2026 version, both with MPI-only and with OpenMP: this gain comes from optimisations in the solver code, not from OpenMP. Contrary, most of the speedup in the communication comes from OpenMP. With fewer MPI processes, there are fewer ghost zones to exchange.
The gain of OpenMP in example 1 comes from the communication.


## In a multi-panel figure

The comparison of example 1 for sedov and cosmo on two clusters: one panel per setup, one color
per cluster. `paired_curves` gives the curves of one folder compared with the reference; you
draw them yourself. See [making multi-panel figures](multiplots.md) for the setup of the script.

```python
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import strong_scaling, version_speedup
from results import CLUSTER_LABELS
from style import results_styles, plot_config_markers, add_config_legend, set_nodes_axis, save_figure

clusters = {'marenostrum': 'tab:blue', 'meluxina': 'tab:orange'}
setups = ['sedov', 'cosmo']
# the folder names without cluster and setup: reference, compared
folders = {'marenostrum': ('benchmark_dev_2024-10-17_7308417b', 'benchmark_openmp_2026-10-14_f5b7b39b'),
           'meluxina': ('benchmark_dev_2024-10-17_7308417b', 'benchmark_openmp_2026-05-20_e9846974')}

# load first: the markers of the configurations must be the same in all panels
curves = {}
for setup in setups:
    for cluster, (old, new) in folders.items():
        ref_times = strong_scaling.load(f'{ARCHIVE_DEV2024}/{old}_{cluster}_{setup}')['1024']
        times = strong_scaling.load(f'{ARCHIVE}/{new}_{cluster}_{setup}')['1024']
        # [(kind, {nodes: speedup}, {nodes: config})], kind 'best' or 'mpi'
        curves[(setup, cluster)] = version_speedup.paired_curves(ref_times, times, 'best')
markers, core_configs, _ = results_styles([list(configs.values()) for entries in curves.values()
                                           for kind, s, configs in entries])

fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
for ax, setup in zip(axes, setups):
    plotted = []
    for cluster, color in clusters.items():
        for kind, speedups, configs in curves[(setup, cluster)]:
            nodes = sorted(speedups)
            values = [speedups[n] for n in nodes]
            ax.plot(nodes, values, color=color, ls='--' if kind=='mpi' else '-')
            plot_config_markers(ax, nodes, values, [configs[n] for n in nodes], markers, color,
                                0.6 if kind=='mpi' else 1.)
            plotted += nodes
    ax.axhline(1, color='lightgrey', zorder=0)
    set_nodes_axis(ax, set(plotted))
    ax.set_title(f'{setup} 1024')
axes[0].set_ylabel('speedup SPACE-v1.0 w.r.t. dev2024-10')
handles = [mlines.Line2D([], [], color=c, label=CLUSTER_LABELS[k]) for k, c in clusters.items()]
handles += [mlines.Line2D([], [], color='grey', label='best configuration'),
            mlines.Line2D([], [], color='grey', ls='--', label='MPI-only')]
axes[0].legend(handles=handles, loc='upper left', fontsize=8)
legend = add_config_legend(axes[1], core_configs, markers, loc='upper left', bbox_to_anchor=(1.02, 1))
save_figure(fig, 'multiplot_version_speedup_1024.png', extra_artists=[legend])
```

![Speedup of SPACE-v1.0 with respect to dev2024-10, sedov and cosmo 1024 on MareNostrum 5 and MeluXina](images/multiplot_version_speedup_1024.png)

The curves are those of example 1: best compared with best (solid), MPI-only compared with
MPI-only (dashed, smaller markers). The markers of the configurations are chosen once from the
curves of all panels (`results_styles`), so one legend of the configurations is valid for the
whole figure. MareNostrum 5 and MeluXina have a different number of cores per node, hence two
columns in that legend.

The SPACE-v1.0 results of MeluXina are of an earlier commit (e9846974) than those of MareNostrum 5
(f5b7b39b). In the figure, the gain of OpenMP (the gap between the solid and dashed lines) is
largest for cosmo on 64 nodes, on both clusters. On MeluXina, MPI-only is the best configuration
on most numbers of nodes for sedov.


## How to interpret version speedup figures

- A gap between the MPI-only and best curves that grows with the number of nodes means that the
  new version gains mostly from OpenMP at scale; a constant MPI-only speedup means a gain in the
  computation itself.
- Differences of a few percent are within the spread between repeats (see
  [inspect runs](inspect_runs.md)); a curve that goes up and down around a value shows no real
  change.
- Both versions must have been run on the same cluster with the same setup, otherwise the figure
  also shows the differences between clusters or setups. Check the title: it shows what is the
  same for all folders.
- To get information on how well each version scales, use the
  [strong scaling figure](strong_scaling.md) with several folders.
