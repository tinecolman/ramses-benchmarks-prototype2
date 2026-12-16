[Documentation](../README.md) › [Analysing benchmark results](README.md) › Checking the binding

# Checking the binding: `check_binding`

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

The binding is only known if the run printed it, which is set per cluster in `HPCclusters/<cluster>/`:

| Binding | Printed by | Where | Set in |
|---|---|---|---|
| MPI | `srun --cpu-bind=verbose` | `slurm_<jobid>.err` | `RUN_COMMAND` in `cluster_info.sh` |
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
Here the three runs did not complete (see [check_completion](check_completion.md)): the job stopped before all
processes had started, so the error file has fewer masks. The OpenMP binding of the two hybrid ones was not printed for the same reason.

**What to do.** Fewer masks or threads than expected in a completed run, masks that are not blocks
of consecutive cores, or threads outside their process's mask: the binding settings of the
cluster are wrong (see [Adding a cluster](../benchmarking/adding_a_cluster.md)). Fix them and
relaunch; the times of these runs are not representative.
