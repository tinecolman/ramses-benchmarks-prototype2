[RAMSES benchmarks](../README.md) › Documentation

# Documentation

New documentation of the RAMSES benchmark package, replacing `doc/` once reviewed.

| Page | Content |
|---|---|
| [Running the benchmarks](benchmarking/running_benchmarks.md) | Launch a campaign with `launch_benchmark_suite.sh`, find the results, check them and relaunch what is missing. |
| [Launch script details](benchmarking/launch_script_details.md) | All options of the launcher, MPI and OpenMP configurations, and what the launcher does step by step. |
| [Results data layout](benchmarking/result_data_layout.md) | Content of the benchmark results folder: builds, `launches.txt`, run directories and log files. |
| [Adding a setup](benchmarking/adding_a_setup.md) | Define a new benchmark setup in `setups/`: compile flags, namelists, time limit and memory estimate. |
| [Adding a cluster](benchmarking/adding_a_cluster.md) | Define a new cluster in `HPCclusters/`: scratch, compiler, modules, job script template, OpenMP settings and bad nodes. |
| [Figures](figures/README.md) | Overview of the figures that can be made from a benchmark folder, with one page per figure. |



### Content of the package
* `launch_benchmark_suite.sh`: the script for launching the benchmarks
* `setups/`: a directory containing the different predefined benchmark setups.
* `HPCclusters/`: a directory containing presets for different machines.
* `analysis/`: python scripts to extract the results from the log files and make figures
* `results/`: directory where the results are gathered
* `doc/`: collection of markdown files containing with documentation on how to use and extend the package
