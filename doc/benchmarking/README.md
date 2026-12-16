[Documentation](../README.md) › Benchmarking

# Benchmarking

How to run benchmarks of RAMSES on a cluster with `launch_benchmark_suite.sh`, retrieve and verify the results, and extend the package with your own setups and clusters.

```
login ─> launch ─> retrieve ─> verify ─> analyse
            ^                      |
            │                      |
            └──────────────────────┘
```

**Start here:** [Running benchmarks](running_benchmarks.md), a quick start that goes through these steps once. The analysis step is described in [Analysing benchmark results](../figures/README.md).

| Page | Content |
|---|---|
| [Running benchmarks](running_benchmarks.md) | Quick start: launch a campaign, find the results, check them and relaunch what is missing. |
| [Launch script details](launch_script_details.md) | All options of the launcher, MPI and OpenMP configurations, and what the launcher does step by step. |
| [Results data layout](result_data_layout.md) | Content of the benchmark results folder: builds, `launches.txt`, run directories and log files. |
| [Benchmark setups](setups.md) | The predefined setups in `setups/`. |
| [Computing clusters](clusters.md) | The clusters with presets in `HPCclusters/`. |
| [Adding a setup](adding_a_setup.md) | Define a new benchmark setup in `setups/`: compile flags, namelists, time limit and memory estimate. |
| [Adding a cluster](adding_a_cluster.md) | Define a new cluster in `HPCclusters/`: scratch, compiler, modules, job script template, OpenMP settings and bad nodes. |
