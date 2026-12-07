# Analysis: evolution of the performance over code versions

This figure is used to monitor the evolution of the performance of the code across versions. It shows
- **top panel:** the execution time as a function of version, with a line for each number of nodes. A light grey guideline is added to indicate the time of the first version.
- **bottom panel:** the speedup with respect to the first version, t<sub>first</sub> / t, so that all lines start at 1.

To compare two versions in detail, as a function of the number of nodes, use the [version speedup](version_speedup.md) figure.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: half-yearly updates during the SPACE project](#example-1-half-yearly-updates-during-the-space-project)
- [Example 2: Custom labels](#example-2-custom-labels)


## How to make it

From the command line,

```bash
python openmp/version_evolution.py <results folder 1> <results folder 2> [...] [options]
```
The versions will be shown on the x-axis in this given order.
This writes one figure per resolution. The folders should be of the same cluster and setup: the
script prints a warning otherwise. The figure output names are automatically generated from the
chosen options.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves of every number of nodes: `best` (the fastest configuration of every version, MPI-only included), `mpi` (MPI-only) or one configuration, e.g. `16x7`. `all` is not accepted: there is already one line per number of nodes. |
| `--no-mpi` | MPI-only drawn | With `best`: leave out the MPI-only lines. |
| `--labels` | tag, or archive folder | Labels of the versions, one per folder, e.g. `--labels dev2024-10 SPACE-v1.0`. By default the tag of the version in the logs (`RAMSES version`, e.g. `SPACE-v1.0`), written by the launcher in new campaigns; without a tag, the version of the archive folder holding the results (`RAMSES_bench_<version>`); otherwise the branch, date and commit of the folder name. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration (a cross for MPI-only); `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer instead of the total time, a module or a sum of timers, see [working with timers](timers.md). One timer only. Older versions can have other timer names: a sum can list the names of all versions. |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for the timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |

From a Python script, with the same options (a list of folders, in order):

```python
import version_evolution
version_evolution.plot(results_dirs, configs='best', resos=None,
                       outdir='.', timer='total',
                       show_mpi=True, labels=None,
                       markers='config', best_for='total')
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. The function returns the
names of the figures.


## Example 1: half-yearly updates during the SPACE project

The examples use the folders of the archive, `$BENCH_ARCHIVE` being the folder holding the
`RAMSES_bench_<version>` folders. The versions are given in chronological order: the `.05` versions
are releases, the `-10` versions half-year tags of the dev branch. Here we have five versions on MeluXina, from October 2024 to the OpenMP release SPACE-v1.0 in October 2026.

```bash
python openmp/version_evolution.py \
    $BENCH_ARCHIVE/RAMSES_bench_dev2024-10/benchmark_dev_2024-10-17_7308417b_meluxina_sedov \
    $BENCH_ARCHIVE/RAMSES_bench_2025.05/benchmark_dev_2025-05-21_2d87442e_meluxina_sedov \
    $BENCH_ARCHIVE/RAMSES_bench_dev2025-10/benchmark_dev_2025-10-03_456b33e2_meluxina_sedov \
    $BENCH_ARCHIVE/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_meluxina_sedov \
    $BENCH_ARCHIVE/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-05-20_e9846974_meluxina_sedov \
    --markers circle
```

```python
import version_evolution
version_evolution.plot([f'{BENCH_ARCHIVE}/RAMSES_bench_dev2024-10/benchmark_dev_2024-10-17_7308417b_meluxina_sedov',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_2025.05/benchmark_dev_2025-05-21_2d87442e_meluxina_sedov',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_dev2025-10/benchmark_dev_2025-10-03_456b33e2_meluxina_sedov',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_meluxina_sedov',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-05-20_e9846974_meluxina_sedov'],
                       markers='circle')
```

![Evolution of sedov 1024 on MeluXina over five versions](images/evolution_best_sedov_1024_meluxina_7308417b-2d87442e-456b33e2-7050a55b-e9846974.png)


Elements in the figure:
- **Solid lines**: With the default `--configs best`, they shows the fastest configuration for every version. 
- **Dashed lines**: The performance of MPI-only runs. For a version without OpenMP runs, its best is MPI-only and the two lines coinide. The versions before SPACE-v1.0 have no OpenMP.
Leave it out with `--no-mpi`.
- **Colors:** one per number of nodes.
- **Markers:** simple circles, smaller for MPI-only. Without `--markers circle`, they show the
  configuration of every point (see example 2).
- **Grey guidelines** (time panel): the time of the first version, for every number of nodes.
- **Labels:** these logs have no tag, so the versions are automatically labelled by the archive folder holding   them (`RAMSES_bench_<version>`).


## Example 2: Custom labels

```bash
python openmp/version_evolution.py \
    $BENCH_ARCHIVE/RAMSES_bench_dev2024-10/benchmark_dev_2024-10-17_7308417b_marenostrum_cosmo \
    $BENCH_ARCHIVE/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_marenostrum_cosmo \
    $BENCH_ARCHIVE/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_cosmo \
    --no-mpi --labels SPACE-init 'release 26.05' SPACE-final
```

```python
version_evolution.plot([f'{BENCH_ARCHIVE}/RAMSES_bench_dev2024-10/benchmark_dev_2024-10-17_7308417b_marenostrum_cosmo',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_marenostrum_cosmo',
                        f'{BENCH_ARCHIVE}/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_cosmo'],
                       show_mpi=False, labels=['SPACE-init', 'release 26.05', 'SPACE-final'])
```

![Evolution of cosmo 1024 on MareNostrum 5 over three versions](images/evolution_best_nompi_cosmo_1024_marenostrum_7308417b-7050a55b-f5b7b39b.png)

This example shows the cosmo benchmark setup on MareNostrum 5 at the start of SPACE (dev2024-10), at release 2026.05 and at the end of
SPACE (SPACE-v1.0), with custom labels (`--labels`). The markers show the MPI x OMP configuration of every point. We removed the MPI-only lines to make the figure less crowded.

A number of nodes the first version was not run on has no speedup line
  (and no guideline): it only appears in the top panel.
The run on 128 nodes exists for SPACE-final only, so it is a single point in the top panel, without a speedup.
