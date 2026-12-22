[Home](../../README.md) › [Benchmarking](README.md) › Bad nodes

# Bad nodes

A bad node is a node of the cluster that is slower than the others, e.g. because of a lower clock
frequency, a hardware fault or a bad network link. All processes of a run wait for the slowest one,
so a single bad node slows down the whole run, and its repeats show up as outliers. The launcher
keeps known bad nodes out of the benchmark jobs.

## Finding bad nodes

A bad node is in (almost) no run without problem. Look for one when the
[inspect runs](../analysis/inspect_runs.md) figures show many rejected repeats or a large scatter
between repeats.

[check_slow_runs.py](validation.md#checking-slow-runs) does the search for you: it classifies
every slow run and lists the suspect nodes. On clusters that print the MPI binding, it finds the
node of the slowest process of every run; on the others, it uses the nodes that slow runs have in
common.

By hand, in the RAMSES logs of the slow runs:
- Check whether the slow runs have a node in common (the node list is at the top of the run logs).
- Look at the timers: a large difference between the minimum and maximum over the processes in a
  compute-bound timer (e.g. `hydro - godunov`) means that the others waited for one slow process.
  The node of that process is in the MPI binding in `slurm_<job id>.err`.

A slowdown of the communication-heavy timers only, with similar compute timers, points at the
network rather than at a node: relaunch at another time (see
[how to deal with outliers](../analysis/inspect_runs.md#how-to-deal-with-outliers)).

## Excluding bad nodes

List them in `clusters/<cluster>/bad_nodes.txt`, one node per line: name, date found and reason.
Lines starting with `#` and empty lines are ignored; comment a node out to use it again. Example:

```
# Nodes kept out of the benchmark jobs on LUMI (sbatch --exclude).
# One node per line: name, date found, reason. Empty lines and lines starting
# with # are ignored; comment out a node to use it again.
nid002654   2026-10-20   in all 7 sedov 512 runs that were 1.31-1.68x slower (compute timer imbalanced), and in no normal run
```

The launcher submits all jobs, including the compile job, with `sbatch --exclude=<nodes>`, and
prints the excluded nodes at launch. The file is optional.

Then:
- **Report** the node to the support of the computing centre, with the evidence. Once it is fixed,
  comment it out.
- **Relaunch** the runs it slowed down (see
  [Verify and relaunch](running_benchmarks.md#4-verify-and-relaunch)).
