# Analysis: speedup with respect to MPI-only

This figure answers the question: *how much faster is the code with OpenMP than with MPI only,
on the same number of nodes?* For every number of nodes, it compares the hybrid MPI×OMP
configurations with the MPI-only run, at one resolution.

The speedup is S = t<sub>MPI-only</sub> / t<sub>hybrid</sub>, on the same number of nodes:
S > 1 means the hybrid configuration is faster, S < 1 slower. The benchmark results need MPI-only
runs and hybrid runs on the same numbers of nodes.

The script has three main uses, illustrated in the examples below:
- **best configuration** of one benchmark results folder (default): what OpenMP can bring, when
  the number of threads is chosen well;
- **all configurations** of one benchmark results folder: which numbers of threads work and which
  don't. The [speedup heatmap](speedup_heatmap.md) shows the same data as a grid;
- **comparison** of several benchmark results folders: two commits (before and after a code
  change), or several clusters. Any folders can be compared; it is up to you to make sure the
  comparison makes sense.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best configuration](#example-1-best-configuration)
- [Example 2: all configurations](#example-2-all-configurations)
- [Example 3: comparison of two commits](#example-3-comparison-of-two-commits)
- [Example 4: comparison of clusters](#example-4-comparison-of-clusters)
- [Example 5: one timer instead of the total time](#example-5-one-timer-instead-of-the-total-time)
- [How to interpret speedup figures](#how-to-interpret-speedup-figures)


## How to make it

From the command line, for analysing one folder use

```bash
python openmp/speedup.py <results folder> [options]
```

or for comparing multiple result folders, use
```bash
python openmp/speedup.py <results folder 1> <results folder 2> [...] [options]
```
with as many folders as you want.

This writes one figure per resolution. The figure output names are automatically generated from
the chosen options. All options can be combined, also with several folders, even when the
combination makes little sense (e.g. `--configs all` with several folders). The examples below
demonstrate the combinations that are useful.

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves of every folder: `best` (the fastest hybrid configuration on every number of nodes), `all` (every hybrid configuration, one line each) or one specific configuration, e.g. `16x7`. MPI-only is the reference (the dashed line at 1), so `mpi` is not accepted. |
| `--markers` | `config` | `config`: the marker of every point shows its MPI×OMP configuration; `circle`: simple circles. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'poisson - phi multigrid'`. |

From a Python script, with the same options (one folder, or a list of folders):

```python
import speedup
speedup.plot(results_dirs, configs='best', resos=None,
             outdir='.', timer='total',
             markers='config')
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. The function returns the
names of the figures.


## Example 1: best MPI x OMP configuration

```bash
python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
```

```python
import speedup
speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
```

![Speedup of the best configuration, cosmo 1024 on LUMI](images/speedup_best_cosmo_1024_lumi_f5b7b39b.png)

Elements in the figure:
- **Vertical axis:** speedup with respect to MPI-only, on a logarithmic scale, so that ×2 and ÷2
  are at the same distance from 1.
- **Dashed line at 1:** MPI-only. Points above it are faster than MPI-only.
- **Blue line:** the fastest hybrid configuration on every number of nodes. It is chosen among the
  hybrid configurations only, so the line *can* go below 1 when every hybrid configuration is slower
  than MPI-only.
- **Markers:** the marker shape shows which MPI×OMP configuration is the fastest on that number of
  nodes; the legend on the right lists only the configurations that appear. With
  `--markers circle`, all points would be plain circles.

In the example, OpenMP brings little up to 16 nodes, and makes cosmo 1024 more than 3 times faster
on 128 nodes, with 16×8.

## Example 2: all configurations

```bash
python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --configs all
```

```python
speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', configs='all')
```

![Speedup of all configurations, cosmo 1024 on LUMI](images/speedup_all_cosmo_1024_lumi_f5b7b39b.png)

The same data as example 1, with one line per hybrid configuration. The color follows the number of
OpenMP threads (dark for few threads, light for many), and the marker shape the configuration. The
legend on the right lists the configurations as `MPI processes per node × OpenMP threads per process`.
A configuration keeps the same marker and color in all figures of the benchmark results, so the
figures can be compared side by side.

In the example, 64×2, 32×4 and 16×8 are within a few percent of each other up to 32 nodes, which
is why the best configuration of example 1 changes from one number of nodes to the next. 4×32 is
half as fast as MPI-only on few nodes, but more than twice as fast on 128 nodes.

To show one configuration only, give it to `--configs`, e.g. `--configs 16x8`.

## Example 3: comparison of two commits

```bash
python openmp/speedup.py \
    $ARCHIVE_V05/benchmark_openmp_2026-05-20_e9846974_marenostrum_sedov \
    $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov
```

```python
speedup.plot([f'{ARCHIVE_V05}/benchmark_openmp_2026-05-20_e9846974_marenostrum_sedov',
              f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov'])
```

![Speedup of the best configuration, comparison of two commits, sedov 1024 on MareNostrum 5](images/speedup_compare_best_sedov_1024_marenostrum_e9846974-f5b7b39b.png)

This example compares the best configuration of two commits of the OpenMP branch.

Elements in the figure:
* One color per folder, in the order given on the command line (dark to light). The legend on
  the right shows the parts of the folder names that differ (here date and commit); the title
  shows those that are the same (here the setup, sedov 1024, and the cluster, MareNostrum 5).
* The configuration legend below it lists the configurations on all curves.
* Each commit is compared with its own MPI-only runs. The figure shows whether the gain of OpenMP
  changed, not whether the code became faster: a commit that makes MPI-only and hybrid runs equally
  faster gives the same curve. To compare the times, use the
  [strong scaling figure](strong_scaling.md) with `--reference common`.

In the example, the gain of OpenMP is the same within a few percent up to 16 nodes, and larger
for the newer commit from 32 nodes on. The older commit has no runs on 128 nodes.

## Example 4: comparison of clusters

```bash
python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo
```

```python
import glob
speedup.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')))
```

![Speedup of the best configuration, comparison of clusters, cosmo 1024](images/speedup_compare_best_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png)

This example compares the same commit on three clusters. The legend shows the cluster, the only
part of the folder names that differs. The configuration legend has one column per number of
cores per node, as the clusters have different nodes.

With many folders the configuration markers become hard to read: use `--markers circle`. If
there are more configurations than marker shapes, only the configurations on the curves get a
shape (as here: the shapes then differ from those of the one-folder figures); if there are still
too many, circles are drawn.

## Example 5: one timer instead of the total time

```bash
python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t 'poisson - phi multigrid'
```

```python
speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
             timer='poisson - phi multigrid')
```

![Speedup of the multigrid Poisson solver, best configuration, cosmo 1024 on LUMI](images/speedup_best_poisson-phi-multigrid_cosmo_1024_lumi_f5b7b39b.png)

This example is similar to example 1, but uses one of the module timers instead of the total
time. The timer is given by its name as written in the timer table at the end of the RAMSES log
(e.g. `poisson - phi multigrid`, `hydro - godunov`, `particles - move`). The title and the file
name show the timer. The `-t` option works with all other options.

The best configuration is the fastest one *for this timer*, on every number of nodes; it can
differ from the best configuration for the total time (here 8×16 on 128 nodes, against 16×8 for
the total). The [speedup per module](module_speedup.md) figure shows the speedup of all modules
at once.


## How to interpret speedup figures

- A flat line well above 1 means OpenMP gives a constant gain at all scales, typically from less
  memory traffic or better vectorisation within a node.
- A line that rises with the number of nodes means the gain comes from communication: with fewer
  MPI processes, there are fewer and larger messages, and fewer ghost cells. This is the regime
  where hybrid runs help strong scaling (examples 1 and 4).
- When the best configuration changes from one number of nodes to the next (different markers),
  the differences between the top configurations are often small. Check the `all` version or the
  [heatmap](speedup_heatmap.md) before concluding that one is really better.
- Differences of a few percent are within the spread between repeats (see
  [inspect runs](inspect_runs.md)).
- The speedup says nothing about how well MPI-only itself scales: a large speedup on many nodes
  often means that MPI-only stops scaling there. Read it together with the
  [strong scaling figure](strong_scaling.md).
