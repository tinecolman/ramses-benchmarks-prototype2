[Home](../../README.md) › [Analysing benchmark results](README.md) › Strong scaling

# Analysis: strong scaling

This figure answers the question: *how much faster does a run of fixed size get when more nodes are
used?* It shows, for one resolution, the speedup as a function of the number of nodes, compared
with ideal scaling, and below it the parallel efficiency.

The speedup on n nodes is S(n) = n<sub>0</sub> · t<sub>ref</sub> / t(n), where t<sub>ref</sub> is
the time on the smallest number of nodes n<sub>0</sub>. With this definition, ideal scaling is
S = n. The parallel efficiency is S/n, always relative to the curve's own smallest number of nodes: 100% is ideal.


The script has three main uses, illustrated in the examples below:
- **best scaling** of one benchmark results folder (default): how far the code scales, MPI-only or
  hybrid MPI+OpenMP;
- **all configurations** of one benchmark results folder: which MPI×OMP configuration scales best;
- **comparison** of several benchmark results folders: two commits (before and after a code
  change), or several clusters. Any folders can be compared; it is up to you to make sure the comparison makes sense.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best scaling for MPI+OpenMP versus MPI-only](#example-1-best-scaling-for-mpiopenmp-versus-mpi-only)
- [Example 2: all MPI+OMP configurations, with common reference](#example-2-all-mpiomp-configurations-with-common-reference)
- [Example 3: all configurations, each relative to itself](#example-3-all-configurations-each-relative-to-itself)
- [Example 4: comparison of two commits](#example-4-comparison-of-two-commits)
- [Example 5: comparison of clusters](#example-5-comparison-of-clusters)
- [Example 6: several timers](#example-6-several-timers)
- [Example 7: several timers, best configuration per timer](#example-7-several-timers-best-configuration-per-timer)
- [Example 8: table of the efficiencies](#example-8-table-of-the-efficiencies)
- [In a multi-panel figure](#in-a-multi-panel-figure)
- [How to interpret strong scaling figures](#how-to-interpret-strong-scaling-figures)


## How to make it

From the command line, for analysing one folder use

```bash
python analysis/strong_scaling.py <results folder> [options]
```

or for comparing multiple result folders, use
```bash
python analysis/strong_scaling.py <results folder 1> <results folder 2> [...] [options]
```
with as many folders as you want.

The figure output names are automatically generated from the chosen options.
All options can be combined, also with several folders, even when the combination makes little
sense (e.g. `--configs all` with several folders). The examples below demonstrate the combinations
that are useful.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves of every folder: `best` (the fastest configuration on every number of nodes, MPI-only included), `all` (every configuration, one line each), `mpi` (MPI-only), one configuration, e.g. `16x7`, or several, e.g. `--configs 4x28 28x4` (one line each, as with `all`; MPI-only too unless `--no-mpi`). |
| `--no-mpi` | MPI-only drawn | With `best` and `all`: leave out the MPI-only comparison curve. Without OpenMP runs, `best` still draws MPI-only, as it is the fastest. |
| `--reference` | `own` | `own`: every curve relative to its own smallest number of nodes so that it starts at 1, which shows pure scaling; `common`: all curves relative to the same reference time so that the figure also encodes speedup. |
| `--no-efficiency` | panel drawn | Leave out the efficiency panel. The efficiency is always relative to each curve's own smallest number of nodes, whatever `--reference`. |
| `--annotate` | no | Write the efficiency at the largest number of nodes next to every curve. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration (a cross for MPI-only); `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | One or more timers instead of the total time: timer names, modules (e.g. `'particles - book keeping'`) or sums of timers (`'label=timer a+timer b'`), see [working with timers](timers.md). Several timers: one folder only, one curve per timer, not with `--configs all`. |
| `--modules` | off | Adds the modules (those taking at least 5% of the time) and `other` to the timers: a shortcut for `-t total <modules> other`, see [working with timers](timers.md#the-modules-shown---modules). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |
| `--legend` | `inside` | `inside`: the legends inside the axes, in the corner where they cover the least data; `outside`: right of the axes; `none`: no legend. |
| `--table` | no table | `markdown`, `latex` or `csv`: also write the efficiency of every curve as a table next to the figure (same name, `.md`, `.tex` or `.csv`), see [example 8](#example-8-table-of-the-efficiencies). `--no-table-configs` leaves out the configurations, for narrower tables. |

From a Python script, with the same options (one folder, or a list of folders):

```python
import strong_scaling
strong_scaling.plot(results_dirs, configs='best', resos=None, 
                    outdir='.', timer='total',
                    show_mpi=True, reference='own', 
                    efficiency=True, annotate=False,
                    markers='config', best_for='total', table=None)
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. `timer` is a timer
name or a list of timer names. The function returns the
names of the figures. `strong_scaling.table(...)`, with the same arguments as far as they apply,
gives the tables without drawing the figures (see [example 8](#example-8-table-of-the-efficiencies)).



## Example 1: best scaling for MPI+OpenMP versus MPI-only
```bash
$ python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --no-efficiency --annotate
```

```python
import strong_scaling
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    efficiency=False, annotate=True)
```


![Strong scaling, MPI-only and best configuration, cosmo 1024 on LUMI](images/strong_best_cosmo_1024_lumi_f5b7b39b.png)

Elements in the figure:
- **Blue line:** the fastest configuration on every number of nodes, MPI-only included. The marker shape shows which configuration it is.
- **Dashed black line, small crosses:** MPI-only, for comparison. Can be removed with `--no-mpi` or `show_mpi=False`. For benchmark results without OpenMP runs, it is the only curve, detected
  automatically.
- **Grey line:** ideal scaling, S = n.
- **Markers:** every point has a marker whose shape shows the
  MPI×OMP configuration of the point, a cross for MPI-only (legend of the configurations). With `--markers circle`, all points would be plain circles.
- **Percentages:** the parallel efficiency of every curve at its largest number of nodes
  (`--annotate`). This is the style of the paper Colman et al 2026, without the efficiency panel
  (`--no-efficiency`). Without these two options, the efficiency on every number of nodes is
  shown in a panel below (see some of the other examples).


Note that each curve is relative to its own time on the smallest number of nodes. So the blue curve shows
how well the best configuration *scales*, not how much faster it is than MPI-only; for that,
see the [speedup figure](openmp_speedup.md).

## Example 2: all MPI+OMP configurations, with common reference

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --configs all --reference common --no-efficiency --markers circle
```

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    configs='all', reference='common',
                    efficiency=False, markers='circle')
```

![Strong scaling, all configurations, cosmo 1024 on LUMI](images/strong_all_common_cosmo_1024_lumi_f5b7b39b.png)

This figure uses the same data as example 1 but now shows the behaviour of each MPI x OMP configuration seperatly, instead of picking those that perform best. 
It shows one line per configuration, colors as in the [speedup figure](openmp_speedup.md), with simple circles as markers. With the default `--markers config`, each gets its own marker shape.

Note that contrary to example 1, here all curves are relative to the time of MPI-only on its smallest number of nodes (using `--reference common). A curve above another one means it is faster: in the example, MPI-only is the
fastest on 1 node, and 4×32 runs at half its speed. On 128 nodes however, MPI-only and 128×1 are the slowest.

## Example 3: all configurations, each relative to itself

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --configs all --markers circle
```

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    configs='all', markers='circle')
```

![Strong scaling, all configurations, each relative to itself, cosmo 1024 on LUMI](images/strong_all_cosmo_1024_lumi_f5b7b39b.png)

This example is the same as example 2, except that ow each configuration starts at 1 on 1 node, and we add the efficiency panel. This shows how well each
configuration scales, not how fast it is: in the example, 4×32 keeps about 100% efficiency up to 128 nodes, although example 2 shows it is one of the slowest OpenMP configurations.

## Example 4: comparison of two commits

```bash
python analysis/strong_scaling.py \
    $ARCHIVE_DEV2024/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov \
    --no-mpi
```

```python
strong_scaling.plot([f'{ARCHIVE_DEV2024}/benchmark_dev_2024-10-17_7308417b_marenostrum_sedov',
                     f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'],
                    show_mpi=False)
```

![Strong scaling, comparison of two commits, best configuration, sedov 1024 on MareNostrum 5](images/strong_compare_best_nompi_sedov_1024_marenostrum_7308417b-f5b7b39b.png)

This example, compares two commits using the MPI x OMP configuration with the best performance for each data point. Since the code did not have OpenMP in 2024, the best (and only) config for this line is MPI-only.

Elements in the figure:
* One color per folder, in the order given on the command line (dark to light). The legend shows
  the parts of the folder names that differ (here branch, date and commit); the title shows those that are the same (here the setup, sedov 1024, and cluster, MareNostrum).
* With `--no-mpi`, the MPI-only comparison curve of the 2026 version is not shown.
* With the default `--reference own`, each curve starts at 1 on its own smallest number of
  nodes: the figure compares how well the two commits scale but says nothing about a possible speedup. To see which version is faster, and not only which scales better, use `--reference common`.
* In this example, both curves are close to ideal and almost overlap in the speedup panel. The
efficiency panel makes the difference apparent.


## Example 5: comparison of clusters

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo --no-mpi
```

```python
import glob
strong_scaling.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')),
                    show_mpi=False)
```

![Strong scaling, comparison of clusters, best configuration, cosmo 1024](images/strong_compare_best_nompi_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png)

This example compares the same commit on three clusters (the best configuration of each, relative to itself). The legend
shows the cluster, the only part of the folder names that differs.

With many folders the configuration markers become hard to read: use `--markers circle`. If
there are more configurations than marker shapes, only the configurations on the curves get a
shape; if there are still too many, circles are drawn.

## Example 6: several timers

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'poisson - phi multigrid' 'poisson - rho' 'particles - update' 'particles - book keeping' \
    --no-mpi
```

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    timer=['total', 'poisson - phi multigrid', 'poisson - rho',
                           'particles - update', 'particles - book keeping'],
                    show_mpi=False)
```

![Strong scaling of the total time and four timers, best configuration for the total time, cosmo on LUMI](images/strong_best_nompi_total+poisson-phi-multigrid+poisson-rho+particles-update+particles-book-keeping_cosmo_1024_lumi_f5b7b39b.png)

This example is similar to example 1, but shows several timers, one curve each: two timers of the
gravity solver and two modules of the particles (sums of timers). See
[working with timers](timers.md) for the names, the sums of timers, the colors and the
restrictions. For timers that are not modules, see
[the timers of a module](timers.md#example-the-timers-of-a-module). `--no-mpi` leaves out the MPI-only curve of every timer, which would double the
number of curves.

By default (`--best-for total`), every timer is shown on the configuration that is the fastest for
the total time: the run you would choose. In this example, the multigrid solver takes the majority of time and thus follows the total time. The particle update scales better than ideal, while the
particle book keeping drops significantly. The `poisson - rho` module loses 20%
from 1 to 2 nodes, where the best configuration changes from MPI-only to 32×4. The
[time per module](timer_breakdown.md) figure shows the share of every timer.

## Example 7: several timers, best configuration per timer

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    --modules --no-mpi --best-for timer
```

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    timer=['total', 'modules'],
                    show_mpi=False,
                    best_for='timer')
```

![Strong scaling of the total time and the modules, best configuration per timer, cosmo on LUMI](images/strong_best_nompi_besttimer_total+modules_cosmo_1024_lumi_f5b7b39b.png)

`--modules` adds the modules to the total time: the modules (those taking at least 5% of the time) of the
[time per module](timer_breakdown.md) figure, and `other` for the rest of the time. It is a shortcut
for listing them with `-t` (see [working with timers](timers.md#the-modules-shown---modules)):
the timers of example 6 (as modules, e.g. `gravity - multigrid` for `poisson - phi multigrid`) and
`other`. Every one is now shown on the
configuration that is the fastest *for that timer*, on every number of nodes (`--best-for timer`):
the best each part of the code could do on its own.

In the example, `gravity - rho (CIC)` (`poisson - rho`) and the particle book keeping are the fastest with MPI-only
(crosses) up to 32 or 64 nodes, and then scale better than in example 6. This shows that these modules have significant overhead with OpenMP in their current implementation.

## Example 8: table of the efficiencies

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo --no-mpi --table markdown
```

```python
import glob
strong_scaling.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')),
                    show_mpi=False, table='markdown')
```

This makes the figure of [example 5](#example-5-comparison-of-clusters), and writes next to it
`strong_compare_best_nompi_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.md`:

| nodes | Leonardo | LUMI | MareNostrum 5 |
|---|---|---|---|
| 1 | 100% (16×7) | 100% | 100% |
| 2 | 99% | 97% (32×4) | 94% (16×7) |
| 4 | 98% | 98% (32×4) | 94% (16×7) |
| 8 | 95% | 101% (64×2) | 94% (16×7) |
| 16 | 88% (16×7) | 104% (32×4) | 92% (16×7) |
| 32 | 80% (16×7) | 104% (32×4) | 85% (16×7) |
| 64 | 47% (8×14) | 95% (16×8) | 72% (16×7) |
| 128 | 25% (56×2) | 72% (16×8) | 55% (16×7) |

The table has one row per number of nodes and one column per curve of the figure. It gives the
strong scaling efficiency of the curve, relative to its own smallest number of nodes (the values
of the efficiency panel, whatever `--reference`), and for the best curve the configuration in
brackets when it is not MPI-only. A `-` means that the curve has no run on that number of
nodes. The columns are named after the curves: `MPI-only`, `best` or the configuration for one
folder; the folder (what differs between the folder names) or the timer when there are several,
with `MPI-only` or `best` added when a folder has both.

`--table latex` writes a `tabular` environment (`.tex`, no LaTeX package needed) to include in a
document with `\input`, and `--table csv` a `.csv` file. From Python, `strong_scaling.table`
returns the tables without drawing the figures, `{reso: (columns, rows)}`, and
`tables.format_table(columns, rows, fmt)` (in `gather/`) formats one of them:

```python
import strong_scaling, tables
results = strong_scaling.table(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
print(tables.format_table(*results['1024'], 'markdown'))
```

The table replaces `table_strong_scaling` of `visu/scaling_strong.py`, which gave the
efficiency of several versions as a fraction (0.870 instead of 87%).

## In a multi-panel figure

A figure like the one of the paper: one panel per setup, the three clusters in every panel, with
the best configuration and MPI-only. For the general setup of such a script (the Python path, the
archive), see [making multi-panel figures](multiplots.md).

```python
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import strong_scaling
from results import CLUSTER_LABELS
from style import save_figure

ARCHIVE = f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0'
clusters = {'marenostrum': 'tab:blue', 'lumi': 'tab:orange', 'leonardo': 'tab:green'}
setups = [('sedov', '1024'), ('cosmo', '1024'), ('galaxy', 'highres')]

fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
for ax, (setup, reso) in zip(axes, setups):
    curves = []
    for cluster, color in clusters.items():
        times = strong_scaling.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_{setup}')[reso]
        # MPI-only (dashed) and the best configuration on every number of nodes, in the color of the cluster
        curves += strong_scaling.draw(ax, times, 'best', color=color)
    # ideal scaling, log axes
    strong_scaling.finish_panel(ax, curves)
    ax.set_title(f'{setup} {reso}')
for ax in axes[1:]:
    ax.set_ylabel('')
# one legend above the panels: the clusters (colors) and the curves (line styles)
cluster_handles = [mlines.Line2D([], [], color=color, label=CLUSTER_LABELS.get(cluster, cluster))
                   for cluster, color in clusters.items()]
style_handles = [mlines.Line2D([], [], color='grey', label='best'),
                 mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='MPI-only'),
                 mlines.Line2D([], [], color='lightgrey', lw=1.5, label='ideal')]
legend = fig.legend(handles=cluster_handles+style_handles, loc='lower center', ncol=6,
                    bbox_to_anchor=(0.5, 0.98), frameon=False)
save_figure(fig, 'multiplot_strong_scaling_setups.png', extra_artists=[legend])
```

![Strong scaling of sedov 1024, cosmo 1024 and galaxy highres on three clusters, best configuration and MPI-only](images/multiplot_strong_scaling_setups.png)

`strong_scaling.draw(ax, times, configs)` draws the curves of one folder at one resolution
(`times`: `load(folder)[reso]`) and returns them. With `color`, all curves of the folder are
drawn in that color, MPI-only dashed; without it, in the colors of the configurations, as in the
figure script (`markers='config'` for the markers of the configurations, `ax_eff` for an
efficiency panel). Several folders can be drawn in the same panel. `finish_panel(ax, curves)` then
draws the ideal line and sets the axes from all curves of the panel. Every panel has its own
y-axis range; the y label is kept on the first panel only.

The colors give the cluster and the line style the curve, so one legend above the panels is enough; `save_figure` keeps it in the
saved image (`extra_artists`). As in the figure script, the best configuration can be MPI-only;
the paper script (`studies/openmp-paper-2026/best_strong_scaling.py`) chooses it among the hybrid
configurations only, and adds the efficiencies and one row per cluster.

## How to interpret strong scaling figures

- Curves close to the diagonal scale well. The point where a curve bends away from it is where
  communication and load imbalance start to dominate; in practice, use the code up to the number
  of nodes where the efficiency is still about 50–70%.
- A speedup curve that goes *down* means that the run is slower than with fewer nodes: more nodes
  cost more time than they save (MPI-only in example 1, from 64 to 128 nodes). Before that point, the speedup curve is usually
  almost flat: more nodes bring little (MPI-only from 32 to 64 nodes in example 1).
- When the best configuration has a higher efficiency than MPI-only at the largest number of nodes,
  OpenMP extends the useful range of nodes.
- An efficiency above 100% (a curve above the diagonal) usually comes from cache effects: the data
  per node becomes small enough to fit in the cache (LUMI in examples 3, 5 and 6, from 16 nodes on).
- In a comparison with a common reference, a curve that starts below 1 is slower already on the
  smallest number of nodes; a curve that starts at the same height but bends away earlier scales
  worse.