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
  don't. The [openmp configs](openmp_configs.md) shows the same data as a grid;
- **comparison** of several benchmark results folders, e.g. several clusters. Any folders can be
  compared; it is up to you to make sure the comparison makes sense. To compare two commits,
  the [version speedup](version_speedup.md) figure is usually more useful: it gives the speedup
  of one commit over the other, instead of the gain of OpenMP in each.


## Contents

- [How to make it](#how-to-make-it)
- [Example 1: best MPI x OMP configuration](#example-1-best-mpi-x-omp-configuration)
- [Example 2: all configurations](#example-2-all-configurations)
- [Example 3: comparison of clusters](#example-3-comparison-of-clusters)
- [Example 4: several timers](#example-4-several-timers)
- [Example 5: several timers, best configuration per timer](#example-5-several-timers-best-configuration-per-timer)
- [How to interpret speedup figures](#how-to-interpret-speedup-figures)


## How to make it

From the command line, for analysing one folder use

```bash
python openmp/openmp_speedup.py <results folder> [options]
```

or for comparing multiple result folders, use
```bash
python openmp/openmp_speedup.py <results folder 1> <results folder 2> [...] [options]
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
| `-t` | total time | One or more timers instead of the total time: timer names, modules (e.g. `'particles - book keeping'`) or sums of timers (`'label=timer a+timer b'`), see [working with timers](timers.md). Several timers: one folder only, one curve per timer, not with `--configs all`. |
| `--best-for` | `total` | With `--configs best` and a timer: `total`, the configuration fastest for the total time; `timer`, the configuration fastest for every timer. See [working with timers](timers.md#best-configuration-for-the-total-time-or-for-every-timer). |

From a Python script, with the same options (one folder, or a list of folders):

```python
import openmp_speedup
openmp_speedup.plot(results_dirs, configs='best', resos=None,
             outdir='.', timer='total',
             markers='config', best_for='total')
```

`resos` is a list of resolutions, `['all']`, or `None` for the default one. `timer` is a timer
name or a list of timer names. The function returns the
names of the figures.


## Example 1: best MPI x OMP configuration

```bash
python openmp/openmp_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
```

```python
import openmp_speedup
openmp_speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo')
```

![Speedup of the best configuration, cosmo 1024 on LUMI](images/openmp_speedup_best_cosmo_1024_lumi_f5b7b39b.png)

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
python openmp/openmp_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo --configs all
```

```python
openmp_speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', configs='all')
```

![Speedup of all configurations, cosmo 1024 on LUMI](images/openmp_speedup_all_cosmo_1024_lumi_f5b7b39b.png)

The same data as example 1, with one line per hybrid configuration. The color follows the number of
OpenMP threads (dark for few threads, light for many), and the marker shape the configuration. The
legend on the right lists the configurations as `MPI processes per node × OpenMP threads per process`.
A configuration keeps the same marker and color in all figures of the benchmark results, so the
figures can be compared side by side.

In the example, 64×2, 32×4 and 16×8 are within a few percent of each other up to 32 nodes, which
is why the best configuration of example 1 changes from one number of nodes to the next. 4×32 is
half as fast as MPI-only on few nodes, but more than twice as fast on 128 nodes.

To show one configuration only, give it to `--configs`, e.g. `--configs 16x8`.

## Example 3: comparison of clusters

```bash
python openmp/openmp_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo
```

```python
import glob
openmp_speedup.plot(sorted(glob.glob(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo')))
```

![Speedup of the best configuration, comparison of clusters, cosmo 1024](images/openmp_speedup_compare_best_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png)

This example compares the same commit on three clusters. The legend shows the cluster, the only
part of the folder names that differs. The configuration legend has one column per number of
cores per node, as the clusters have different nodes.

With many folders the configuration markers become hard to read: use `--markers circle`. If
there are more configurations than marker shapes, only the configurations on the curves get a
shape (as here: the shapes then differ from those of the one-folder figures); if there are still
too many, circles are drawn.

## Example 4: several timers

```bash
python openmp/openmp_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'poisson - phi multigrid' 'poisson - rho' 'particles - update' 'particles - book keeping'
```

```python
openmp_speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
             timer=['total', 'poisson - phi multigrid', 'poisson - rho',
                    'particles - update', 'particles - book keeping'])
```

![Speedup of the total time and four timers, best configuration for the total time, cosmo on LUMI](images/openmp_speedup_best_total+poisson-phi-multigrid+poisson-rho+particles-update+particles-book-keeping_cosmo_1024_lumi_f5b7b39b.png)

This example is similar to example 1, but shows the speedup of every timer, S = t<sub>MPI-only</sub> / t<sub>hybrid</sub>
for that timer, one curve each: two timers of the gravity solver and two modules of the particles
(sums of timers). See [working with timers](timers.md) for the names, the sums of timers, the
colors and the restrictions.

By default (`--best-for total`), every timer is shown on the configuration that is the fastest for
the total time: the run you would choose. In the example, the multigrid solver gains more than the
total time (4× on 128 nodes), while `poisson - rho` is 20 to 25% slower than with MPI-only up to
32 nodes, and the particle book keeping 15 to 30% slower up to 64 nodes. The
[speedup per module](module_speedup.md) figure shows all modules and configurations at once.

## Example 5: several timers, best configuration per timer

```bash
python openmp/openmp_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'poisson - phi multigrid' 'poisson - rho' 'particles - update' 'particles - book keeping' \
    --best-for timer
```

```python
openmp_speedup.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
             timer=['total', 'poisson - phi multigrid', 'poisson - rho',
                    'particles - update', 'particles - book keeping'],
             best_for='timer')
```

![Speedup of the total time and four timers, best configuration per timer, cosmo on LUMI](images/openmp_speedup_best_besttimer_total+poisson-phi-multigrid+poisson-rho+particles-update+particles-book-keeping_cosmo_1024_lumi_f5b7b39b.png)

The same timers, every one on the hybrid configuration that is the fastest *for that timer*
(`--best-for timer`): the best each part of the code could gain on its own.

In the example, the particle book keeping is within 10% of MPI-only up to 32 nodes on its best
configuration (mostly 128×1), and gains from 64 nodes on with 64×2: in example 4, it loses
because the run uses more threads, chosen for the multigrid solver. `poisson - rho` stays below 1
up to 64 nodes even on its best configuration: no number of threads makes it faster than
MPI-only.

## How to interpret speedup figures

- A flat line well above 1 means OpenMP gives a constant gain at all scales, typically from less
  memory traffic or better vectorisation within a node.
- A line that rises with the number of nodes means the gain comes from communication: with fewer
  MPI processes, there are fewer and larger messages, and fewer ghost cells. This is the regime
  where hybrid runs help strong scaling (examples 1 and 3).
- When the best configuration changes from one number of nodes to the next (different markers),
  the differences between the top configurations are often small. Check the `all` version or the
  [heatmap](openmp_configs.md) before concluding that one is really better.
- Differences of a few percent are within the spread between repeats (see
  [inspect runs](inspect_runs.md)).
- The speedup says nothing about how well MPI-only itself scales: a large speedup on many nodes
  often means that MPI-only stops scaling there. Read it together with the
  [strong scaling figure](strong_scaling.md).
