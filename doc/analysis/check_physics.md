[Documentation](../README.md) › [Analysing benchmark results](README.md) › Checking the physics

# Checking the physics: `check_physics`

Did all completed runs of a benchmark results folder compute the same simulation?

```bash
python validation/check_physics.py <results folder> [--tol 1e-3] [--all]
```

| Option | Default | Meaning |
|---|---|---|
| `--tol` | 0 | The largest relative difference accepted, e.g. `--tol 1e-3`. By default the printed values must be the same. |
| `--all` | only configurations that differ | Print the table for every configuration. |

The physical result of a benchmark must not depend on the number of nodes, MPI processes or
OpenMP threads. RAMSES prints diagnostics at every step; the script compares them between the
completed runs (the others are left out, see `check_completion.py`).

Per resolution, every completed run is compared with a reference run, the first MPI-only run, on:

| Column | Compared values |
|---|---|
| `steps` | number of fine steps |
| `t,dt,a` | time, time step and expansion factor of every fine step |
| `epot,ekin` | potential and kinetic energy of every main step |
| `mg error` | error of the multigrid Poisson solver (setups with gravity only) |
| `mg iter` | number of multigrid solves that took another number of iterations |
| `mcons,econs` | mass and energy conservation errors of every main step |

`t,dt,a`, `epot,ekin` and `mg error` are the largest relative difference over the steps: `2e-03`
means that the values differ in the third digit. `mcons,econs` is the largest absolute difference:
these are relative errors themselves (the change of the total mass and energy since the start).
When they are at round-off level, e.g. 1e-12 for sedov, they differ between decompositions of the
domain, so differences below 1e-8 are accepted. For cosmo and galaxy they are identical in all runs.
A configuration **differs** if one of them is above the tolerance, or if its number of steps or multigrid iterations is not the same as the reference. Only the
configurations that differ are shown in a table, with the largest value over their repeats.

Example, all runs agree:
```
$ python validation/check_physics.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_cosmo
250 completed runs of 250

== resolution 256: 36 completed runs in 12 configurations, reference reso256_nodes1_cores112_mpi112_omp0 job 64867861
  all the same as the reference (11 steps)

== resolution 512: 60 completed runs in 20 configurations, reference reso512_nodes1_cores112_mpi112_omp0 job 64867319
  all the same as the reference (11 steps)

== resolution 1024: 154 completed runs in 43 configurations, reference reso1024_nodes1_cores112_mpi112_omp0 job 64684381
  all the same as the reference (11 steps)
```

Example, configurations that differ (output of a test with modified logs):
```
  3 configurations DIFFER from the reference: 1n 56x2, 1n 16x7, 1n 8x14
  config   runs  steps  t,dt,a        epot,ekin  mg error  mg iter  mcons,econs
  1n 56x2  3     11     0             2e-03      0         0        0
  1n 16x7  3     11     0             0          0         1        0
  1n 8x14  3     11/10  other length  0          0         0        0
```
`11/10`: the repeats of this configuration did not all make the same number of steps.

**What to do.** A configuration that differs: do not use its times; small differences in the last
printed digit can be round-off in reductions over another number of processes (check with
`--tol`), larger ones point at a bug in the code, to be reported.
