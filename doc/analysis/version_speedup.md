[Home](../../README.md) › [Analysing benchmark results](README.md) › Speedup from one code version to another

# Analysis: speedup from one code version to another

This figure answers the question: *how much faster is a new version of the code, on the same cluster and setup?* For every number of nodes, it compares the times of one or
more versions with those of a reference version, at one resolution.

The speedup is S = t<sub>reference</sub> / t, on the same number of nodes and in the same
configuration: S > 1 means the new version is faster, S < 1 slower. The first benchmark results
folder given is the reference.

With `--configs best mpi`, the figure separates the two sources of the gain:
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
- [Example 3: table of the speedups](#example-3-table-of-the-speedups)
- [In a multi-panel figure](#in-a-multi-panel-figure)
- [How to interpret version speedup figures](#how-to-interpret-version-speedup-figures)


## How to make it

From the command line, the reference folder first, then one or more folders to compare with it:

```bash
python analysis/version_speedup.py <reference folder> <results folder> [...] [options]
```

This writes one figure per resolution, on the numbers of nodes that both folders have. The figure
output names are automatically generated from the chosen options. All options can be combined,
even when the combination makes little sense. The examples below demonstrate the combinations
that are useful.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves, every one compared with the same curve of the reference, one or more of: `best` (the fastest configuration of every folder on every number of nodes, MPI-only included), `mpi` (MPI-only compared with MPI-only, dashed with `best`: `--configs best mpi`), `all` (every configuration that both folders have, MPI-only included, one line each), or configurations, e.g. `16x7`, or `4x28 28x4 mpi` (one line each). Only the curves given are drawn. |
| `--markers` | `config` | `config`: the marker of every point shows the MPI×OMP configuration of the compared folder (a cross for MPI-only); `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | One or more timers instead of the total time, e.g. `-t 'hydro - godunov'`, modules or sums of timers, see [working with timers](timers.md). Several timers: one folder compared with the reference, one curve per timer, not with `--configs all`. Older versions can have other timer names: a sum can list the names of both versions. |
| `--modules` | off | Adds the modules (those taking at least 5% of the time) and `other` to the timers: a shortcut for `-t total <modules> other`, see [working with timers](timers.md#the-modules-shown---modules). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |
| `--legend` | `inside` | `inside`: the legends inside the axes, in the corner where they cover the least data; `outside`: right of the axes; `none`: no legend. |
| `--table` | no table | `markdown`, `latex` or `csv`: also write the speedup of every curve as a table next to the figure (same name, `.md`, `.tex` or `.csv`), see [example 3](#example-3-table-of-the-speedups). `--no-table-configs` leaves out the configurations, for narrower tables. |

From a Python script, with the same options (a list of folders, the reference first):

```python
import version_speedup
version_speedup.plot(results_dirs, configs='best', resos=None,
                     outdir='.', timer='total',
                     markers='config',
                     best_for='total', table=None)
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. `timer` is a timer, a
list of timers or a dict of sums of timers (see [working with timers](timers.md)). The function
returns the names of the figures. `version_speedup.table(...)`, with the same arguments as far as
they apply, gives the tables without drawing the figures (see
[example 3](#example-3-table-of-the-speedups)).


## Example 1: code improvements with/without OpenMP

```bash
python analysis/version_speedup.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --configs best mpi
```

```python
import version_speedup
version_speedup.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                      f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                     configs=['best', 'mpi'])
```

![Speedup of f5b7b39b with respect to 7308417b, MPI-only and best configuration, sedov 1024 on MareNostrum 5](images/version_speedup_best-mpi_sedov_1024_marenostrum_7308417b-f5b7b39b.png)

In this, we compare the version of October 2024 with the OpenMP version of October 2026. This correspond to the commits before and after the SPACE project.

Elements in the figure:
- **Blue line:** the best configuration of the new version compared with the best of the reference. The marker shape shows the MPI x OpenMP configuration of the new version. The reference has no
  OpenMP runs, so its best is MPI-only.
- **Dashed black line, small crosses:** MPI-only of the new version compared with MPI-only of the
  reference, drawn because of `--configs best mpi` (`configs=['best', 'mpi']`).

In the example, the 2026 version is faster than the 2024 version even with MPI-only. This is due low level optimisations in the hydro solver. The gain is similar on all number of nodes. With OpenMP, we gain even more and the gain is larger on more nodes (improved strong scaling).

## Example 2: several timers

```bash
python analysis/version_speedup.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --modules --configs best mpi
```

```python
version_speedup.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                      f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                     timer=['total', 'modules'], configs=['best', 'mpi'])
```

![Speedup of f5b7b39b with respect to 7308417b of the total time and the modules, sedov 1024 on MareNostrum 5](images/version_speedup_best-mpi_total+modules_sedov_1024_marenostrum_7308417b-f5b7b39b.png)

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


## Example 3: table of the speedups

```bash
python analysis/version_speedup.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --table markdown
```

```python
version_speedup.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                      f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                     table='markdown')
```

This makes the figure of [example 1](#example-1-code-improvements-withwithout-openmp), and writes
next to it `version_speedup_best_sedov_1024_marenostrum_7308417b-f5b7b39b.md`:

| nodes | MPI-only | best |
|---|---|---|
| 1 | 1.29 | 1.35 (16×7) |
| 2 | 1.31 | 1.40 (16×7) |
| 4 | 1.25 | 1.39 (16×7) |
| 8 | 1.30 | 1.46 (16×7) |
| 16 | 1.28 | 1.39 (16×7) |
| 32 | 1.21 | 1.44 (16×7) |
| 64 | 1.23 | 1.58 (8×14) |

The table has one row per number of nodes and one column per curve of the figure: `MPI-only`
(compared with MPI-only of the reference) and `best` (compared with the best of the reference),
or the configuration. With several compared folders or timers, the columns are named after the
folder (what differs between the folder names) or the timer, with `MPI-only` or `best` added when
both are shown. Every cell gives the speedup with respect to the reference on the same number of
nodes and, for the best curve, the configuration of the compared version in brackets when it is
not MPI-only. A `-` means that the curve has no value on that number of nodes (no run in one of
the versions, or a timer at 0 s). The other tables have the same layout, see
[OpenMP speedup](openmp_speedup.md#example-6-table-of-the-speedups).

`--table latex` writes a `tabular` environment (`.tex`) and `--table csv` a `.csv` file;
`version_speedup.table` returns the tables from Python, as for the other figures.

## In a multi-panel figure

The comparison of example 1 for sedov and cosmo on two clusters: one panel per setup, one color
per cluster. `version_speedup.draw(ax, ref_times, times, configs)` draws the curves of one
folder compared with the reference at one resolution, and `finish_panel` draws the line at 1 and
sets the axes from all curves of the panel. See [making multi-panel figures](multiplots.md) for the setup of the script.

```python
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import strong_scaling, version_speedup
from results import CLUSTER_LABELS
from style import results_styles, add_config_legend, save_figure

clusters = {'marenostrum': 'tab:blue', 'meluxina': 'tab:orange'}
setups = ['sedov', 'cosmo']
# the folder names without cluster and setup: reference, compared
folders = {'marenostrum': ('benchmark_dev_2024-10-17_7308417b', 'benchmark_openmp_2026-10-14_f5b7b39b'),
           'meluxina': ('benchmark_dev_2024-10-17_7308417b', 'benchmark_openmp_2026-05-20_e9846974')}

# load first: the markers of the configurations must be the same in all panels
times = {}
for setup in setups:
    for cluster, (old, new) in folders.items():
        times[(setup, cluster)] = (strong_scaling.load(f'{ARCHIVE_DEV2024}/{old}_{cluster}_{setup}')['1024'],
                                   strong_scaling.load(f'{ARCHIVE}/{new}_{cluster}_{setup}')['1024'])
# the markers of the configurations on the curves of all panels
markers, core_configs, _ = results_styles([list(configs.values()) for ref_times, new_times in times.values()
                                           for kind, s, configs in version_speedup.paired_curves(ref_times, new_times, 'best')])

fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, setup in zip(axes, setups):
    curves = []
    for cluster, color in clusters.items():
        # best compared with best (solid), MPI-only with MPI-only (dashed), in the color of the cluster
        curves += version_speedup.draw(ax, *times[(setup, cluster)], ['best', 'mpi'], color=color, markers=markers)
    # line at 1, log axes
    version_speedup.finish_panel(ax, curves, ylabel='speedup SPACE-v1.0 w.r.t. dev2024-10')
    ax.set_title(f'{setup} 1024')
axes[1].set_ylabel('')
handles = [mlines.Line2D([], [], color=c, label=CLUSTER_LABELS[k]) for k, c in clusters.items()]
handles += [mlines.Line2D([], [], color='grey', label='best configuration'),
            mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='MPI-only')]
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
  [inspect runs](../benchmarking/inspect_runs.md)); a curve that goes up and down around a value shows no real
  change.
- Both versions must have been run on the same cluster with the same setup, otherwise the figure
  also shows the differences between clusters or setups. Check the title: it shows what is the
  same for all folders.
- To get information on how well each version scales, use the
  [strong scaling figure](strong_scaling.md) with several folders.
