[Documentation](../README.md) › [Analysing benchmark results](README.md) › Checking slow runs

# Checking slow runs: `check_slow_runs`

Why are some repeats of a benchmark results folder slower than others, and is a bad node the
cause? Use it when the [inspect runs](inspect_runs.md) figures show many rejected repeats or a
large scatter. It does the checks of [how to deal with outliers](inspect_runs.md#how-to-deal-with-outliers)
for you.

```bash
python validation/check_slow_runs.py <results folder>
```

## Slow runs

Every completed run is compared with the fastest repeat of its configuration. A run more than 5%
slower is classified as:

| Kind | Meaning | Detail printed |
|---|---|---|
| `stall` | Most of the extra time comes from a few steps much longer than the others: all processes waited, e.g. a hiccup of the file system or the network. | the longest steps, and the median step time |
| `imbalance` | In a compute timer (no communication: `hydro - godunov` for sedov and galaxy, `particles - move` for cosmo), the slowest process is more than 10% further above the average than in the fastest repeat: one slow node. | the rank of the slowest process and its node, and how much larger the imbalance (max/avg) is than in the fastest repeat |
| `uniform` | All steps slower, without a slow process, e.g. network contention. | the two timers with the most extra time, see below |

For a uniform run, the timers tell which part of the code slowed down: the extra time is the
average time of the timer over the processes minus that of the fastest repeat, with the ratio of
the two. Extra time in communication-heavy timers (`hydro - ghostzones`, `hydro - rev ghostzones`,
`poisson - phi multigrid`, ...) points at the network; extra time in compute timers (`hydro - godunov`) at the
nodes, e.g. a lower clock frequency. In very short runs (less than a second), a few hundredths of a
second are enough to be 5% slower: such slow runs are noise.

The node of the slowest process is found from the MPI binding in `slurm_<jobid>.err`, so only on
clusters that print it (see [check_binding](check_binding.md)); otherwise it shows as `?`.

## Suspect nodes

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

## Example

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

## What to do

Add the bad nodes to `HPCclusters/<cluster>/bad_nodes.txt`, so that the launcher keeps them out
of the next jobs, and report them to the computing centre. Relaunch the runs they slowed down. For
stalls and uniform slowdowns, relaunch at another time (see
[how to deal with outliers](inspect_runs.md#how-to-deal-with-outliers)).
