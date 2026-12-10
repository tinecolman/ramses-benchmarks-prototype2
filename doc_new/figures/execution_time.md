# Analysis: execution time

This figure shows the execution time as a function of the number of nodes (similarly to [inspect runs]).
It allows to compare the times for different code versions, clusters, etc, directly.
A curve below another one is faster. Use it to see how long a run takes, and which configuration or cluster is the fastest.

## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best configuration versus MPI-only](#example-1-best-configuration-versus-mpi-only)
- [Example 2: all MPI×OMP configurations](#example-2-all-mpiomp-configurations)
- [Example 3: comparison of clusters, with a table](#example-3-comparison-of-clusters-with-a-table)
- [Example 4: the modules](#example-4-the-modules)
- [In a multi-panel figure](#in-a-multi-panel-figure)


## How to make it

```bash
python openmp/execution_time.py <results folder> [options]
python openmp/execution_time.py <results folder 1> <results folder 2> [...] [options]
```

One figure per resolution. With several folders, every folder gets one color, and the legend shows
what differs between the folder names (cluster, commit, ...).

The light grey line shows ideal scaling, t(n) = t<sub>0</sub> n<sub>0</sub>/n, from the fastest time
t<sub>0</sub> on the smallest number of nodes n<sub>0</sub>. A curve above it scales less than
ideally. With several folders, every folder gets its own line, in its color (lighter). With
several timers, only the total time gets the line (none without `total`).

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves of every folder: `best` (the fastest configuration on every number of nodes, MPI-only included), `all` (every configuration, one line each), `mpi` (MPI-only), one configuration, e.g. `16x7`, or several, e.g. `--configs 4x28 28x4` (one line each, as with `all`; MPI-only too unless `--no-mpi`). |
| `--no-mpi` | MPI-only drawn | With `best` and `all`: leave out the MPI-only comparison curve. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration (a cross for MPI-only); `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | One or more timers instead of the total time, see [working with timers](timers.md). Several timers: one folder only, one curve per timer, not with `--configs all`. |
| `--modules` | off | Adds the modules of the setup and `other` to the timers, see [working with timers](timers.md#the-modules-of-a-setup---modules). |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. |
| `--legend` | `inside` | `inside`: the legends inside the axes, in the corner where they cover the least data; `outside`: right of the axes; `none`: no legend. |
| `--table` | no table | `markdown`, `latex` or `csv`: also write the times as a table next to the figure (same name, `.md`, `.tex` or `.csv`), see [example 3](#example-3-comparison-of-clusters-with-a-table). `--no-table-configs` leaves out the configurations, for narrower tables. |

From a Python script, with the same options (one folder, or a list of folders):

```python
import execution_time
execution_time.plot(results_dirs, configs='best', resos=None, outdir='.', timer='total',
                    show_mpi=True, markers='config', best_for='total', table=None)
```

The function returns the names of the figures. `execution_time.table(...)` gives the tables
without drawing the figures.


## Example 1: best hybrid configuration versus MPI-only

```bash
python openmp/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
```

```python
execution_time.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
```

![Execution time, best configuration and MPI-only, cosmo 1024 on LUMI](images/time_best_cosmo_1024_lumi_f5b7b39b.png)

The best configuration on every number of nodes (blue, the marker giving the configuration) and
MPI-only (black, dashed). Up to 16 nodes the two are close, and close to the ideal line. Beyond, MPI-only stops getting faster
and becomes slower again on 128 nodes, while the hybrid configurations keep getting faster: on 128
nodes, 2.6 s with 16×8 against 9.0 s with MPI-only. The [OpenMP speedup](openmp_speedup.md)
figure shows the ratio of the two curves.


## Example 2: all MPI×OMP configurations

```bash
python openmp/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --configs all
```

```python
execution_time.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', configs='all')
```

![Execution time of all configurations, cosmo 1024 on LUMI](images/time_all_cosmo_1024_lumi_f5b7b39b.png)

One line per configuration. On few nodes, the configurations with many threads (4×32) are the
slowest; on many nodes, MPI-only and 128×1 stop scaling beyond 64 nodes and 64×2 flattens, while
the configurations with 4 to 16 threads keep getting faster. The [OpenMP configurations](openmp_configs.md) heatmap shows the same data as the ratio
to MPI-only.


## Example 3: comparison of clusters, with a table

```bash
python openmp/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo --no-mpi --table markdown
```

```python
import glob
execution_time.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')),
                    show_mpi=False, table='markdown')
```

![Execution time, comparison of clusters, best configuration, cosmo 1024](images/time_compare_best_nompi_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png)

The best configuration of every cluster. Next to the figure, the table
`time_compare_best_nompi_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.md`:

| nodes | Leonardo [s] | LUMI [s] | MareNostrum 5 [s] |
|---|---|---|---|
| 1 | 215.0 (16×7) | 242.5 | 223.0 |
| 2 | 108.5 | 124.8 (32×4) | 118.4 (16×7) |
| 4 | 54.8 | 62.0 (32×4) | 59.3 (16×7) |
| 8 | 28.4 | 30.0 (64×2) | 29.7 (16×7) |
| 16 | 15.3 (16×7) | 14.5 (32×4) | 15.1 (16×7) |
| 32 | 8.40 (16×7) | 7.28 (32×4) | 8.17 (16×7) |
| 64 | 7.16 (8×14) | 4.01 (16×8) | 4.82 (16×7) |
| 128 | 6.83 (56×2) | 2.63 (16×8) | 3.16 (16×7) |

The table has one row per number of nodes and one column per curve of the figure, named as the
curves in the legend, with the time in seconds (at least three significant digits) and, for the
best curve, the configuration in brackets when it is not MPI-only. A `-` means that the curve has
no run on that number of nodes. The table of the [strong scaling](strong_scaling.md#example-8-table-of-the-efficiencies)
figure has the same layout, with the efficiency.

Leonardo is the fastest on few nodes, but stops scaling beyond 32 nodes. `--table latex` writes a
`tabular` environment (`.tex`) and `--table csv` a `.csv` file. From Python:

```python
import execution_time, tables
results = execution_time.table(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
print(tables.format_table(*results['1024'], 'latex'))
```


## Example 4: the modules

```bash
python openmp/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --modules --no-mpi
```

```python
execution_time.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    timer=['total', 'modules'], show_mpi=False)
```

![Execution time of the total and the modules, best configuration for the total time, cosmo 1024 on LUMI](images/time_best_nompi_total+modules_cosmo_1024_lumi_f5b7b39b.png)

The total time (thick line) and the time of every module of the setup, on the configuration
fastest for the total time. Whenever the total time is drawn with other timers, it is a thick line.
Unlike the [time per module](timer_breakdown.md) figure, which gives the shares, this
shows the absolute times: the multigrid solver takes most of the time on every number of nodes.
See [working with timers](timers.md) for other timers and `--best-for timer`.


## In a multi-panel figure

`execution_time.draw(ax, times, configs, color=...)` draws the curves of one folder at one
resolution (`times`: `strong_scaling.load(folder)[reso]`) and returns them, with the options of
[`strong_scaling.draw`](strong_scaling.md#in-a-multi-panel-figure), and `lw` for the line width of
all curves (e.g. `lw=execution_time.TOTAL_LW` for the total time among modules); several folders
can be drawn in the same panel. `finish_panel(ax, curves)` then sets the axes from all curves of the panel and
draws the ideal line: `ideal='one'` (default, one grey line from the fastest time on the smallest
number of nodes), `ideal='per_color'` (one line per color, here per cluster) or `ideal=None`. For
the setup of the script, see [making multi-panel figures](multiplots.md).

```python
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, setup in zip(axes, ['sedov', 'cosmo']):
    curves = []
    for cluster, color in {'marenostrum': 'tab:blue', 'lumi': 'tab:orange', 'leonardo': 'tab:green'}.items():
        times = strong_scaling.load(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_{cluster}_{setup}')['1024']
        curves += execution_time.draw(ax, times, 'best', color=color)
    execution_time.finish_panel(ax, curves, ideal='per_color')
    ax.set_title(f'{setup} 1024')
```

The study script `studies/execution-time-modules/time_modules_mpi_hybrid.py` is a complete
example: the total time and the modules of one folder, MPI-only on the left and one hybrid
configuration on the right, with the same axes.
