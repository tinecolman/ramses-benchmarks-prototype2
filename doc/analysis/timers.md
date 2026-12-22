[Home](../../README.md) › [Analysing benchmark results](README.md) › Working with timers

# Working with timers

By default, the figures use the total time of the runs. With `-t`, they use the time of one part
of the code instead: a timer of RAMSES, a module made of several timers, or your own sum of
timers. Some figures can also show several timers at once, one curve each. This page explains how
to choose the timers. The figure pages show examples:
[speedup](openmp_speedup.md#example-4-several-timers),
[strong scaling](strong_scaling.md#example-6-several-timers) and
[weak scaling](weak_scaling.md#example-6-several-timers).


## Contents

- [Timer names](#timer-names)
- [Modules: timers summed by part of the code](#modules-timers-summed-by-part-of-the-code)
- [The modules shown: `--modules`](#the-modules-shown---modules)
- [Your own sums of timers](#your-own-sums-of-timers)
- [Several timers in one figure](#several-timers-in-one-figure)
- [Best configuration for the total time or for every timer](#best-configuration-for-the-total-time-or-for-every-timer)
- [Which figures take which timers](#which-figures-take-which-timers)


## Timer names

At the end of its log, RAMSES writes a table of timers. For example, cosmo 1024 on 16 nodes of
LUMI (MPI-only):

```
     minimum       average       maximum  standard dev        std/av       %   rmn   rmx  TIMER
       0.009         0.128         0.211         0.034         0.266     0.8   144 650    coarse levels
       0.464         0.465         0.466         0.001         0.001     3.0  1127 900    particles - make tree
       0.076         0.085         0.091         0.002         0.024     0.5  16821197    poisson - save phi
       0.964         0.970         0.979         0.002         0.002     6.3  1197 963    poisson - rho
       0.068         0.072         0.077         0.001         0.019     0.5   7001158    particles - kill tree
      11.464        11.469        11.474         0.002         0.000    74.0   955 536    poisson - phi multigrid
       0.426         0.429         0.432         0.001         0.002     2.8   541 643    poisson - force
       0.727         0.816         0.967         0.040         0.050     5.3   6501144    particles - synchro
       0.125         0.277         0.365         0.040         0.146     1.8  1144 650    courant
       0.712         0.795         0.914         0.034         0.043     5.1   650 144    particles - move
      15.507     100.0    TOTAL
```

The figures use the **average** over the MPI processes (second column), and the name in the last
column, e.g. `-t 'poisson - phi multigrid'`. `total` is the total time (the `TOTAL` line).
Put names with spaces in quotes on the command line.

RAMSES only writes the timers it used, so the names depend on the setup. In SPACE-v1.0:

| Setup | Timers |
|---|---|
| sedov | `hydro - godunov`, `hydro - ghostzones`, `hydro - rev ghostzones`, `hydro - set unew`, `hydro - set uold`, `courant`, `coarse levels`, `refine`, `particles - make tree`, `cooling`, `feedback` |
| cosmo | `poisson - phi multigrid`, `poisson - rho`, `poisson - force`, `poisson - save phi`, `particles - move`, `particles - synchro`, `particles - make tree`, `particles - kill tree`, `hydro - set unew`, `courant`, `coarse levels`, `refine`, `cooling`, `feedback` |
| galaxy | those of sedov and cosmo, and `flag`, `load balance`, `hydro upload fine`, `poisson - boundaries`, `poisson - hydro` |

The names also depend on the version of RAMSES: older versions have coarser timers. In
dev2024-10, for example, cosmo has only `poisson`, `particles`, `rho`, `courant` and
`coarse levels`. To list the timers of a run:

```bash
awk '/TIMER/{flag=1; next} /TOTAL/{flag=0} flag {print substr($0, 91)}' run_*.log | sort -u
```

A timer that is in none of the runs gives no data: the script prints that it found no data, and
writes no figure. A timer missing in some runs only counts as 0 s in those runs: RAMSES does not
write the timers that took (almost) no time.

The repeats rejected as outliers are always those of the total time: the time of a timer is the
mean over the repeats kept for the total time, so that all timers of a point come from the same
repeats (see [how the times are computed](README.md#how-the-times-are-computed)).


## Modules: timers summed by part of the code

The timers are summed into modules, as given by the table
[`gather/timer_modules.md`](../../gather/timer_modules.md): for example `particles - move` and
`particles - synchro` into `particles - update`. A module name can be used everywhere a timer name
can, e.g. `-t 'particles - book keeping'`, and the module is what the
[time per module](timer_breakdown.md) figure shows. The name of a module is its name in the
figures; it can be given without its part in brackets (`gravity - rho` for `gravity - rho (CIC)`).

RAMSES versions name their timers differently. The table lists the names of all versions, so that
the same module can be compared across versions where the names have an equivalent: e.g. `rho`
(older versions) and `poisson - rho` (SPACE-v1.0) are both `gravity - rho (CIC)`. Where an older
version has a single timer for what a newer one splits, the older timer has its own module, e.g.
`poisson` in `gravity`, and `particles` in `particles`. A timer that is not in the table goes to
the module named by the part of its name before ` - ` (e.g. `rt - chemistry` in `rt`), with a
warning: add it to the table.

The table also gives the kind of every timer: `compute` (pure computation, without communication
between the MPI processes), `communication` or `mixed` (both, or not known). The
[slow run check](../benchmarking/validation.md#checking-slow-runs) looks for a slow node in the
compute timer with the most time.

**Your own grouping.** To group the timers differently, copy `gather/timer_modules.md`, change it,
and give it to any figure script with `--timer-table my_table.md` (in Python:
`timings.use_timer_table('my_table.md')` before making the figures). The file needs a table with
the columns `module | color` (the modules in the order of the figures, with their color) and a table
with the columns `timer | module | kind`.

```bash
python analysis/timer_breakdown.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov \
    --timer-table my_table.md
```


## The modules shown: `--modules`

The figures with modules show every module that takes at least 5% of the total time in some run
of the figure (`MODULE_THRESHOLD` in `gather/timings.py`); all other timers are summed into
`other`. The choice is made over all the runs of the figure, so that a figure comparing several
benchmark results shows the same modules for all of them. For example on LUMI with SPACE-v1.0:

| Setup | Modules shown |
|---|---|
| sedov | `hydro - godunov`, `hydro - communication`, `hydro - state copy`, `amr - coarse levels`, `courant` |
| cosmo | `gravity - multigrid`, `gravity - rho (CIC)`, `particles - update`, `particles - book keeping` |
| galaxy | `hydro - godunov`, `hydro - communication`, `gravity - multigrid`, `gravity - rho (CIC)`, `particles - book keeping`, `amr - refine`, `amr - coarse levels`, `load balance`, `cooling` |

`--modules` adds these modules and `other` to the timers of a figure, with the colors of the time
per module figure. With the default `-t total`, it is a shortcut for `-t total <the modules> other`.
In Python, give `'modules'` in the list of timers, e.g. `timer=['total', 'modules']`. The file name
then says `modules` instead of listing them.
Examples: [speedup](openmp_speedup.md#example-4-several-timers),
[strong scaling](strong_scaling.md#example-7-several-timers-best-configuration-per-timer),
[weak scaling](weak_scaling.md#example-7-several-timers-best-configuration-per-timer),
[version speedup](version_speedup.md#example-2-several-timers) and
[OpenMP configurations](openmp_configs.md#speedup-per-module) (one panel per module).

To show other modules, list them with `-t`, see [the timers of a module](#example-the-timers-of-a-module).
In Python, the module figures (`timer_breakdown.plot`, `timer_breakdown.load`,
`gain_decomposition.plot`) take `modules=[...]`, a fixed list of modules instead of the selection, as
in the figures of a paper that must not change when new runs are added:

```python
import timer_breakdown
modules = ['gravity - multigrid', 'gravity - rho (CIC)', 'particles - update', 'particles - book keeping']
timer_breakdown.plot('benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo', modules=modules)
```

```bash
python analysis/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_cosmo \
    -t total 'gravity - multigrid' 'gravity - rho' --configs mpi
```

The name you type is kept in the legend and the file name. A timer with no data gives a hint with
the closest names, e.g. `no data for timer gravity - multgrid (did you mean: 'gravity - multigrid',
...?)`.


## Your own sums of timers

On the command line, a sum of timers is written `'label=timer a+timer b'`: the label is the name
in the legend, title and file name, followed by the timers to add, separated by `+`. The timers
can be timer names or modules:

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t total 'gravity=poisson - phi multigrid+poisson - rho+poisson - force' \
       'particles=particles - update+particles - book keeping' --configs best mpi
```

`'label=timer'` gives one timer another label, e.g. `'multigrid=poisson - phi multigrid'`.

From Python, give a dict {label: timer name or list of timer names}, a list being summed:

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    timer={'total': 'total',
                           'gravity': ['poisson - phi multigrid', 'poisson - rho', 'poisson - force'],
                           'particles': ['particles - update', 'particles - book keeping']},
                    configs=['best', 'mpi'])
```

The text form also works from Python, e.g. `timer=['total', 'gravity=poisson - phi multigrid+poisson - rho']`.

![Strong scaling of the total time, gravity and particles, cosmo 1024 on LUMI](images/strong_best-mpi_total+gravity+particles_cosmo_1024_lumi_f5b7b39b.png)

In the example, the gravity solver scales like the total time, with MPI-only (dashed) and with the
best configuration; the particles scale well even with MPI-only, so OpenMP helps the scaling of
cosmo through the gravity solver.

A timer that is missing from a log counts as 0 in a sum (RAMSES does not write the timers it did
not use); a run has no value only if all the timers of the sum are missing. A sum can therefore
list the timers of several versions of RAMSES, to compare versions with different timers, e.g.
`'gravity=poisson+rho+poisson - phi multigrid+poisson - rho+poisson - force'` for dev2024-10 and
SPACE-v1.0. Check that the timers cover the same parts of the code in both versions.


## Several timers in one figure

The [speedup](openmp_speedup.md), [version speedup](version_speedup.md#example-2-several-timers),
[strong scaling](strong_scaling.md) and [weak scaling](weak_scaling.md) figures can show several
timers, one curve each: give several timers after `-t` (or a list or a dict in Python).

- One benchmark results folder only (for the version speedup: one folder compared with the
  reference), and not with `--configs all`: one curve per timer.
- The modules have the colors of the [time per module](timer_breakdown.md) figure (also for a
  sum whose label, first timer or timers belong to one module); the total time is black, the
  other timers get the remaining colors.
- The legend shows the labels; the file name lists them, joined by `+`. With one timer, the title
  shows it instead.
- With `--configs best mpi`, strong scaling, weak scaling and version speedup also draw the MPI-only
  curve of every timer: with more than two or three timers, use the default `--configs best`.

### Example: the timers of a module

To look inside a module, list its timers yourself with `-t`. Here the particle book keeping of
cosmo and the three timers it sums, with strong scaling:

```bash
python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo \
    -t 'particles - book keeping' 'particles - make tree' 'particles - merge tree' 'particles - kill tree'
```

```python
strong_scaling.plot(f'{ARCHIVE}/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo',
                    timer=['particles - book keeping', 'particles - make tree',
                           'particles - merge tree', 'particles - kill tree'])
```

![Strong scaling of the particle book keeping and its timers, cosmo 1024 on LUMI](images/strong_best_particles-book-keeping+particles-make-tree+particles-merge-tree+particles-kill-tree_cosmo_1024_lumi_f5b7b39b.png)

The module has the color of the time per module figure; its timers get the remaining colors.
`particles - make tree` takes most of the time of the module and scales like it, while
`particles - kill tree` scales poorly (about 10× on 128 nodes). `particles - merge tree` is in none of these
logs (RAMSES leaves out the timers it did not use): it has no data and no curve. `particles - kill
tree` is not written in the MPI-only runs on 1 node, the best configuration there: its curve starts
at 2 nodes. The same works in every figure that takes several timers, with any timer names of the
timer table, modules and sums.


## Best configuration for the total time or for every timer

With `--configs best`, the curve of a timer follows the best configuration on every number of
nodes. `--best-for` chooses for which time it is the best:

- `--best-for total` (default): the configuration fastest for the *total time*, the same for all
  timers. This is the configuration of the run you would choose, and the figure shows how every
  part of the code behaves in that run. A module that is slower with OpenMP can then look bad,
  because the run is set up for the modules that gain.
- `--best-for timer`: the configuration fastest for *every timer* on its own. This shows the best
  each part of the code could do, although a run uses one configuration for all of them.

Comparing the two shows which parts of the code lose because the run is set up for the total
time. The legend title says which one is used ("best: fastest for the total time" or "best:
fastest for every timer"), and `--best-for timer` adds `_besttimer` to the file name. With the
total time only, the option changes nothing. In the [speedup](openmp_speedup.md) figure, the best
configuration is chosen among the hybrid configurations only, as always in that figure.


## Which figures take which timers

| Figure | `-t` | Several timers | `--modules` | `--best-for` |
|---|---|---|---|---|
| [Inspect runs](../benchmarking/inspect_runs.md) | one timer or sum | no | – | – |
| [Speedup](openmp_speedup.md) | yes | yes | yes | yes |
| [OpenMP configurations](openmp_configs.md) | yes | yes (one panel per timer) | yes (one panel per module, then the total time) | – |
| [Version speedup](version_speedup.md) | yes | yes (one folder compared with the reference) | yes | yes |
| [Version evolution](version_evolution.md) | one timer or sum | no | – | yes |
| [Strong scaling](strong_scaling.md) | yes | yes | yes | yes |
| [Weak scaling](weak_scaling.md) | yes | yes | yes | yes |
| [Combined scaling](scaling_combo.md) | one timer or sum | no (one curve per resolution) | – | yes |
| [Gain decomposition](gain_decomposition.md) | yes: the timers to show instead of the modules | yes | default | – |
| [Time per module](timer_breakdown.md) | ignored | – | always | – |
| [Memory](memory.md) | ignored | – | – | – |

The time per module figure always shows the modules (those taking at least 5% of the time, see
[The modules shown](#the-modules-shown---modules)); `-t` has no effect there.
