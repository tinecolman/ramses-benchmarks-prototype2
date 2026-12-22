[Home](../../README.md) › [Benchmarking](README.md) › Validating benchmark results

# Validating benchmark results

The [inspect runs figures](inspect_runs.md) show which points of a benchmark results
folder need more repeats. The scripts of `validation/` go further. They check the following:
1. [Completion](#completion): *Did all runs complete? If not, why not?*
2. [Physics results](#checking-the-physics): *Is the result of the simulation the same across all runs?*
3. [Binding](#checking-the-binding): *Where MPI processes and OpenMP threads properly bound to cores?*
4. [Slowdowns](#checking-slow-runs): *Where there any abnormally slow runs? If so, what may have been the cause?*

To run all checks at once (including inspect runs):
```bash
python validation/validate.py <results folder>
```
A report for each check is listed with problems in red. The figures are written to the folder given with `-o` (default: the current folder); `--no-figures` skips them. `--tol` is passed to the physics check.

For mode details on each check and how to run them on their own, see the sections below.

## Completion

This check answers the question: *Which runs did not complete, and why?* To run it:

```bash
python validation/check_completion.py <results folder>
```

A run is completed if its log contains `Run completed` and the timer table with the total time
(`TOTAL` line) that RAMSES writes after it. For those not satisfying this condition, the script prints the end of the log and the first error line of `slurm_<jobid>.err` (e.g. a time limit or a crash). These are the missing points of the inspect runs figures. Fix the issue before
relaunching. Some examples of possible issues:

- **Not enough grids or particles per process**
  ```
  NOT COMPLETED reso256_nodes4_cores112_mpi112_omp0 job ...: log ends with 'Increase ngridmax', slurm: 'Abort(1) on node 200 (rank 200 in comm 0): application called MPI_Abort(...)'
  ```
  One MPI process needed more grids (or particles, 'Increase npartmax') than allocated. This can happen with many MPI processes when ghostzones become large, or when the grids are not spread evenly over the processes. 
  Either increase `ngridtot`/`nparttot` manually for the affected configurations or recalibrate the parameters `ALLOC_GHOST_COEF`,  `NGRIDMAX_BY_RANKS_<reso>`, `NPARTMAX_BY_RANKS_<reso>`, in the `resources.sh` of the setup (see
  [Grid allocation and memory](grids_and_memory.md)).

- **Time limit**
  ```
  NOT COMPLETED resolvl5-10_nodes64_cores128_mpi128_omp0 job ...: log ends with 'Total running time:   894.459961     s', slurm: 'error: *** job 4612507 CANCELLED DUE TO TIME LIMIT ***'
  ```
  Increase `TIME_LIMIT` in `resources.sh` of the setup: it must
  fit the slowest configuration, the fewest nodes at the largest resolution.

- **Out of memory**
  ```
  NOT COMPLETED resohighres_nodes2_cores112_mpi112_omp0 job ...: log ends with 'Init particles : rotated/shifted/kicked galaxies', slurm: 'slurmstepd: error: Detected 7 oom_kill events in StepId=43990745.0. Some of the step tasks have been OOM Killed.'
  ```
  The processes of a node needed more memory than the node has, typically while reading the initial
  conditions. Decrease `ngridtot`/`nparttot` if possible or use large-memory nodes (see [Grid allocation and memory](grids_and_memory.md#node-types)).

- **Namelist not matching the code version**
  ```
  NOT COMPLETED resohighres_nodes1_cores128_mpi128_omp0 job ...: log ends with 'last commit     = 7308417be58346e05f6a4f3da95e14e5af506dbc', slurm: 'Fortran runtime error: Cannot match namelist object name condinit_kind'
  ```
  The log stops after the header: RAMSES could not read the namelist, here because the version
  benchmarked does not know a parameter of the setup. Fix the namelist.
  Other problems of the setup (e.g. a missing initial conditions file) also stop the run right after
  the header; the full slurm error file tells which.

- **Processes not started**
  ```
  NOT COMPLETED reso1024_nodes128_cores112_mpi16_omp7 job ...: log ends with '#########################################', slurm: 'srun: error: Task launch for StepId=64698137.0 failed on node lrd...'
  ```
  Slurm could not start all processes, so RAMSES did not start (the log stops at the launcher
  header). A problem of the cluster, not of the run: relaunch. If it happens again on the same node,
  add it to `clusters/<cluster>/bad_nodes.txt` (see [Bad nodes](bad_nodes.md)).

## Checking the physics

This check answers the question: *Did all runs give the same physics results?* To run it:

```bash
python validation/check_physics.py <results folder> [--tol 1e-3] [--all]
```

| Option | Default | Meaning |
|---|---|---|
| `--tol` | 0 | The largest relative difference accepted, e.g. `--tol 1e-3`. By default the printed values must be the same. |
| `--all` | only configurations that differ | Also list the configurations that are the same. |

The physical result of a benchmark must not depend on the number of nodes, MPI processes or
OpenMP threads. RAMSES prints diagnostics at every step; the script compares them between the
completed runs. 
Per resolution, every completed run is compared with a reference run, the first MPI-only run, on:

| Quantity | Compared values |
|---|---|
| `steps` | number of fine steps |
| `time steps` | time `t`, time step `dt` and expansion factor `a` of every fine step |
| `energies` | potential, kinetic and internal energy of every main step (`eint` only for the setups that print it, e.g. galaxy) |
| `multigrid` | number of iterations and error of every multigrid solve (setups with gravity only) |
| `grids` | number of grids per level of the AMR tree, from the mesh structure printed before every main step |

A configuration **differs** if a value differs by more than the tolerance (relative difference), or
if its number of steps, of printed values, of multigrid iterations or of AMR levels is not the same
as the reference. For every configuration that differs, the report gives how many of its repeats
differ and, per quantity, the largest difference over them: where it is (step, level), the value
and that of the reference, and the relative difference (`2e-03` means that the values differ in the
third digit).

Example, all runs agree:
```
$ python validation/check_physics.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_cosmo
250 completed runs of 250

== resolution 256: 36 completed runs in 12 configurations, reference reso256_nodes1_cores112_mpi112_omp0 job 64867861
  all the same as the reference (11 fine steps)

== resolution 512: 60 completed runs in 20 configurations, reference reso512_nodes1_cores112_mpi112_omp0 job 64867319
  all the same as the reference (11 fine steps)

== resolution 1024: 154 completed runs in 43 configurations, reference reso1024_nodes1_cores112_mpi112_omp0 job 64684381
  all the same as the reference (11 fine steps)
```

Example, a configuration that differs:
```
$ python validation/check_physics.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_galaxy
138 completed runs of 164 (see check_completion.py for the others)

== resolution highres: 138 completed runs in 45 configurations, reference resohighres_nodes1_cores128_mpi128_omp0 job 23037308
  1 configurations DIFFER from the reference
  64n 128 MPI-only: 3 of 3 repeats differ
    grids: main step 3, level 11: 109729 grids instead of 109734 (relative difference 5e-05)
```
The MPI-only runs on 64 nodes (8192 processes) have 5 grids fewer on level 11 at main step 3; all
other values are the same. MareNostrum 5 and Leonardo show a similar difference (1e-05) for their
MPI-only runs on 64 nodes. This is probably a refinement decision at the threshold that depends on
the decomposition. `--tol 1e-4` accepts it.

Other examples (made by modifying logs):
```
  1n 16x7: 2 of 3 repeats differ
    energies: ekin at main step 3: 9.99e-09 instead of 3.71e-08 (relative difference 7e-01)
    multigrid: 2 of 11 solves took another number of iterations, the first: solve 1 (level 8), 6 iterations instead of 5
  1n 56x2: 1 of 3 repeats differ
    steps: 10 fine steps instead of 11
```

**What to do.** A configuration that differs: do not use its times; small differences in the last
printed digit can be round-off in reductions over another number of processes (check with
`--tol`), larger ones point at a bug in the code, to be reported.

## Checking the binding

Was every MPI process and OpenMP thread of a benchmark results folder placed on its own cores?
Use it on a cluster you run on for the first time, or when the [inspect runs](inspect_runs.md)
figures show a large scatter between repeats.

```bash
python validation/check_binding.py <results folder> [--all]
```

| Option | Default | Meaning |
|---|---|---|
| `--all` | only runs with a problem | Print a line for every run. |

A run is only representative if every MPI process has its own block of cores and every OpenMP
thread its own core of that block. The script checks:

- **MPI**: one mask per process (nodes × MPI processes per node), each mask a block of consecutive
  cores as large as the number of threads, no two masks sharing a core on a node.
- **OpenMP**: one line per thread, every thread bound to a single core, and the threads of a
  process bound to the cores of its MPI mask (matched by the process ID, which both print).

The binding is only known if the run printed it, which is set per cluster in `clusters/<cluster>/`:

| Binding | Printed by | Where | Set in |
|---|---|---|---|
| MPI | `srun --cpu-bind=verbose` | `slurm_<jobid>.err` | `RUN_COMMAND` in `info.sh` |
| OpenMP | `OMP_DISPLAY_AFFINITY=TRUE` (Intel and LLVM OpenMP runtimes) | run log | `openmp.sh` |

Currently Leonardo prints both, LUMI the MPI binding only. Runs that do not print the binding are counted,
not flagged.

Example:
```
$ python validation/check_binding.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_sedov
348 runs: MPI binding printed by 348, OpenMP binding printed by 277 of the 279 with OpenMP
3 runs with a binding problem:
  BAD reso1024_nodes64_cores112_mpi112_omp0 job 64607876: 7056 MPI masks, expected 7168
  BAD reso1024_nodes128_cores112_mpi16_omp7 job 64698137: 2032 MPI masks, expected 2048
  BAD reso1024_nodes128_cores112_mpi14_omp8 job 64698145: 1722 MPI masks, expected 1792
```
Here the three runs did not complete (see [completion](#completion)): the job stopped before all
processes had started, so the error file has fewer masks. The OpenMP binding of the two hybrid ones was not printed for the same reason.

**What to do.** Fewer masks or threads than expected in a completed run, masks that are not blocks
of consecutive cores, or threads outside their process's mask: the binding settings of the
cluster are wrong (see [Adding a cluster](adding_a_cluster.md)). Fix them and
relaunch; the times of these runs are not representative.

## Checking slow runs

Why are some repeats of a benchmark results folder slower than others, and is a bad node the
cause? Use it when the [inspect runs](inspect_runs.md) figures show many rejected repeats or a
large scatter. It does the checks of [how to deal with outliers](inspect_runs.md#how-to-deal-with-outliers)
for you.

```bash
python validation/check_slow_runs.py <results folder>
```

### Kinds of slow runs

Every completed run is compared with the fastest repeat of its configuration. A run more than 5%
slower is classified as:

| Kind | Meaning | Detail printed |
|---|---|---|
| `stall` | Most of the extra time comes from a few steps much longer than the others: all processes waited, e.g. a hiccup of the file system or the network. | the longest steps, and the median step time |
| `imbalance` | In the compute timer (the timer of kind `compute` in [`gather/timer_modules.md`](../../gather/timer_modules.md), i.e. without communication, with the most time, if it takes at least 5% of the time: e.g. `hydro - godunov` for sedov and galaxy, `particles - synchro` for cosmo), the slowest process is more than 10% further above the average than in the fastest repeat: one slow node. | the rank of the slowest process and its node, and how much larger the imbalance (max/avg) is than in the fastest repeat |
| `uniform` | All steps slower, without a slow process, e.g. network contention. | the two timers with the most extra time, see below |

For a uniform run, the timers tell which part of the code slowed down: the extra time is the
average time of the timer over the processes minus that of the fastest repeat, with the ratio of
the two. Extra time in communication-heavy timers (`hydro - ghostzones`, `hydro - rev ghostzones`,
`poisson - phi multigrid`, ...) points at the network; extra time in compute timers (`hydro - godunov`) at the
nodes, e.g. a lower clock frequency. In very short runs (less than a second), a few hundredths of a
second are enough to be 5% slower: such slow runs are noise.

The node of the slowest process is found from the MPI binding in `slurm_<jobid>.err`, so only on
clusters that print it (see [checking the binding](#checking-the-binding)); otherwise it shows as `?`.

### Suspect nodes

A bad node is in (almost) no run without problem. The suspect nodes are:

- the nodes holding the slowest process of at least two imbalanced runs, or of one if the node
  is in no run without problem;
- the nodes in at least two slow runs that are not explained otherwise (not a stall, not an
  imbalance with a known node) and in no run without problem. This is how bad nodes are found
  on clusters that do not print the binding.

The other nodes of runs slowed down by a known bad node are not counted. When many large runs
are slow together (e.g. network contention), all their nodes qualify; only the first 10 are
printed, and a bad node then stands out by being in many more slow runs than the others.

The stalls are listed by start time: stalls of runs that started close together point at a
problem of the cluster at that moment, not at the runs.

### Example

```
$ python validation/check_slow_runs.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_leonardo_sedov
A run is slow if it is more than 5% slower than the fastest repeat of its configuration.
345 completed runs: 269 ok, 8 stall, 34 imbalance, 34 uniform

== stall: a few steps much longer than the others, all processes waited (file system or network hiccup); by start time
  run directory                            job       start             slower  details
  reso1024_nodes64_cores112_mpi14_omp8     64698202  2026-11-17_18h53  ×3.78   5 long steps, longest: step 17 1.22 s, step 19 1.32 s, step 20 1.84 s (median step 0.11 s)
  reso512_nodes2_cores112_mpi112_omp0      64845481  2026-11-19_14h12  ×2.74   3 long steps, longest: step 1 1.08 s, step 2 6.65 s, step 3 2.71 s (median step 0.30 s)
  reso2048_nodes32_cores112_mpi112_omp0    64850477  2026-11-19_14h33  ×2.06   8 long steps, longest: step 6 4.23 s, step 8 3.97 s, step 9 5.62 s (median step 1.44 s)
  ...

== imbalance: one process slower than the others in a compute timer: one slow node
  run directory                            job       start             slower  details
  reso2048_nodes128_cores112_mpi56_omp2    64853845  2026-11-19_15h21  ×1.68   slowest rank 5090 on lrdn4473, imbalance (max/avg) ×1.16 compared with the fastest repeat
  reso512_nodes16_cores112_mpi56_omp2      64845581  2026-11-19_13h32  ×1.65   slowest rank 481 on lrdn4473, imbalance (max/avg) ×1.75 compared with the fastest repeat
  reso1024_nodes128_cores112_mpi16_omp7    64683958  2026-11-17_17h23  ×1.55   slowest rank 1773 on lrdn4780, imbalance (max/avg) ×1.62 compared with the fastest repeat
  ...

== uniform: all steps slower, no slow process (e.g. network contention)
  run directory                            job       start             slower  details
  reso2048_nodes128_cores112_mpi112_omp0   64853842  2026-11-19_15h17  ×1.30   extra time in hydro - ghostzones +0.92 s (×2.76), coarse levels +0.82 s (×4.42)
  reso256_nodes1_cores112_mpi112_omp0      64845352  2026-11-19_14h13  ×1.25   extra time in hydro - rev ghostzones +0.21 s (×2.10), hydro - ghostzones +0.11 s (×2.45); single node lrdn4755
  reso1024_nodes64_cores112_mpi14_omp8     64607918  2026-11-16_17h55  ×1.22   extra time in hydro - ghostzones +0.19 s (×1.98), hydro - rev ghostzones +0.12 s (×1.29)
  ...

== suspect nodes
  lrdn4780: 0 runs without problem; slowest process of 14 imbalanced runs (jobs 64683956, ...)
  lrdn4473: 8 runs without problem, in 1 slow runs not explained otherwise; slowest process of 3 imbalanced runs (jobs 64845577, 64845581, 64853845)
  lrdn4592: 0 runs without problem, in 2 slow runs not explained otherwise
```

Here lrdn4780 held the slowest process of 14 runs and is in no run without problem: a bad node.
lrdn4473 is less clear, as it is also in 8 runs without problem. The stalls of 19 November
all started between 14h12 and 15h25: a problem of the cluster at that time. The uniform runs lost
their time in the exchange of ghost zones, i.e. in communication.

**What to do.** Add the bad nodes to `clusters/<cluster>/bad_nodes.txt` (see [Bad nodes](bad_nodes.md)), so that the launcher keeps them out
of the next jobs, and report them to the computing centre. Relaunch the runs they slowed down. For
stalls and uniform slowdowns, relaunch at another time (see
[how to deal with outliers](inspect_runs.md#how-to-deal-with-outliers)).

### Symptoms and causes

Slow runs come in two kinds: a repeat slower than the other repeats of its configuration, and a
configuration of which all repeats are slow. Only the first kind shows up in the
[inspect runs](inspect_runs.md) figures and in `check_slow_runs.py`.

**One repeat slower than the others of its configuration** (rejected repeats or a large scatter
in the inspect runs figures):

| Symptom | Kind | Likely cause | What to do |
|---|---|---|---|
| A few steps much longer than the others, the other steps at normal speed | `stall` | All processes waited: a hiccup of the file system or the network. | Relaunch. Stalls of runs that started close together point at a problem of the cluster at that time. |
| One process much slower than the average in the compute timer, larger imbalance (max/avg) than in the fastest repeat | `imbalance` | One slow node: lower clock frequency, hardware fault, overheating. | Find the node, add it to `bad_nodes.txt`, report it and relaunch (see [Bad nodes](bad_nodes.md)). |
| The same node holds the slowest process of several runs and is in no run without problem | `imbalance` | A bad node, e.g. `lrdn4780` on Leonardo, `nid002654` on LUMI. | As above. |
| Slow runs have a node in common, on a cluster that does not print the binding | not explained otherwise | A bad node or a bad network link of a node, e.g. `lrdn4067` on Leonardo, in all 8 slow cosmo runs on 128 nodes. | As above. |
| All steps slower, extra time in the communication timers (`hydro - ghostzones`, `hydro - rev ghostzones`, `poisson - phi multigrid`), compute timers as usual | `uniform` | Network contention by other jobs on the cluster, mostly in large runs. | Relaunch at another time of day. If it persists, contact the support of the cluster. |
| All steps slower, extra time in the compute timers, no slow process | `uniform` | All nodes slower than usual, e.g. a lower clock frequency on the whole partition. | Relaunch at another time and compare. |
| A run of less than a second more than 5% slower | `uniform` | Noise: a few hundredths of a second are enough. | Nothing. |

**All repeats of a configuration slow** (no scatter between repeats, but a point that does not fit
the curve, or a configuration slower than expected):

| Symptom | Likely cause | What to do |
|---|---|---|
| Fewer MPI masks than expected, masks sharing cores, threads outside the cores of their process | Bad binding: processes or threads sharing cores, or spread over NUMA domains. | Run [check_binding.py](#checking-the-binding), fix `RUN_COMMAND`, `job_script_params.sh` or `openmp.sh` of the cluster and relaunch. |
| Hybrid runs much slower than MPI-only on a new cluster | OpenMP threads not bound (`OMP_PLACES`, `OMP_PROC_BIND` not set). | Set `OMP_DISPLAY_AFFINITY=TRUE` in `openmp.sh` and check the binding of the threads. |
| Twice as many threads as cores in the binding | Hyperthreads used. | Add `--threads-per-core=1` (or `--hint=nomultithread`) in `job_script_params.sh`. |
| All runs on one cluster slower than expected compared with the other clusters | Toolchain: compiler, compiler flags (e.g. no `-march=native`) or MPI library. | Check the make command in `builds/<exe>.txt` and the modules in `builds/<exe>.env`; compare with another toolchain. |
| Times differ from an earlier campaign with the same code version | Uncommitted changes in the build, another commit, or a change of the software stack of the cluster. | Compare `builds/<exe>.txt` and `builds/<exe>.env` of the two benchmark results folders. |
| Runs on partial nodes faster per core than on full nodes | Contention for memory bandwidth on a full node. | A property of the setup, not an error: see [partial nodes](launch_script_details.md#mpi-and-openmp-configurations). |
| Many threads per MPI process slow on a few nodes | Parts of the code not parallelised with OpenMP. | Expected: choose the configuration with the [OpenMP configurations](../analysis/openmp_configs.md) figure. |
| Speedup that flattens or goes down at many nodes | Too little work per process: communication dominates. | Expected strong scaling limit: use a larger resolution or fewer nodes. |
| AMR setups that scale worse than the uniform-grid ones | Load imbalance of the refined region, e.g. the centre of the galaxy. | A property of the setup: look at the imbalance (max/avg) of the timers. |
