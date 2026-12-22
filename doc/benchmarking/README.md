[Home](../../README.md) › Benchmarking

# Benchmarking

## Getting started

👉 **[Running benchmarks](running_benchmarks.md)**: a guide from launching the runs to checking the results.

Once you have results, see [Analysing benchmark results](../analysis/README.md) to make figures and tables.

## Setups and clusters
What is available:
* [Benchmark setups](setups.md): the predefined setups
* [Computing clusters](clusters.md): the clusters with presets

Adding your own:
* [Adding a setup](adding_a_setup.md): benchmark your own simulation
* [Adding a cluster](adding_a_cluster.md): run on a machine that is not listed yet


## More details

* [Launch script details](launch_script_details.md): all launcher options, MPI and OpenMP configurations, and what the launcher does step by step
* [Results data layout](result_data_layout.md): what is in a benchmark results folder
* [Grid allocation and memory](grids_and_memory.md): how the launcher adapts `ngridmax` and `npartmax` to the number of ranks, estimates the memory and picks a node type
* [Bad nodes](bad_nodes.md): finding slow nodes of a cluster and keeping them out of the jobs
* [Inspect runs](inspect_runs.md): the time of every repeat, the outliers and which points need more repeats; how to deal with outliers
* [Validating benchmark results](validation.md): check if runs crashed, were not abnormally slow, had probably bound processes/threads and produced the correct physics results.

