[Documentation](../README.md) › [Benchmarking](README.md) › Running benchmarks

# Running benchmarks

This page is a quick start on how to run your own benchmarks. We will assume your simulation setup is already defined in the `setups` folder (see the [list of setups](setups.md)) and the cluster you are running on is listed in the `HPCclusters` folder (see the [list of clusters](clusters.md)). If this is not the case, consult the pages [Adding a setup](adding_a_setup.md) or [Adding a cluster](adding_a_cluster.md).

The process goes as follows

```
login ─> launch ─> retrieve ─> verify ─> analyse
            ^                      |
            │                      |
            └──────────────────────┘
```

**Steps**
1. [Before you start](#1-before-you-start)
2. [Launch benchmarks](#2-launch-benchmarks)
3. [Retrieve results](#3-retrieve-results)
4. [Verify and relaunch](#4-verify-and-relaunch)
5. [Analyse](#5-analyse)

## 1. Before you start

Login to the cluster and git clone this benchmark package and RAMSES, if not already done so.
Set the path to the RAMSES source code with:
```bash
export RAMSES_SOURCE_DIR=my_stuff/my_ramses
```
It is recommended to add this export line to your `.bashrc`.

> [!WARNING]
> The launcher will compile the version of RAMSES that is currently checked out in your RAMSES repository, **including uncommitted changes**. Check out the branch or commit you want to benchmark, and clean unwanted changes. Uncommitted changes are recorded with the build, but the results will be assigned to the checked out commit.


## 2. Launch benchmarks

The benchmark launcher script is run on the login node of the cluster, from this repository:

```bash
cd my_stuff/my_ramses-benchmarks
./launch_benchmark_suite.sh -c <cluster> -b <setup> -r "<resolutions>" -n "<numbers of nodes>" [options]
```
For example, the Sedov setup at resolution 1024 on 1 to 8 nodes on LUMI, MPI-only, 3 repeats:

```bash
./launch_benchmark_suite.sh -c lumi -b sedov -r 1024 -n "1 2 4 8" -i 3
```
For more launch options, see [Launch script options](launch_script_details.md#options). For more details on how to run with different OpenMP threads and MPI ranks, see [MPI and OpenMP configurations](launch_script_details.md#mpi-and-openmp-configurations)

This script will compile the code, create run directories, write job scripts and launch the jobs. For more details, see [What the launcher does](launch_script_details.md#what-the-launcher-does).

## 3. Retrieve results

The results can be found on the scratch of the cluster (`$CLUSTER_SCRATCH`, as set in `HPCclusters/<cluster>/cluster_info.sh`). They are gathered in a folder specific to the code version, cluster and setup:
```
benchmark_<branch>_<commit date>_<commit_hash>_<cluster>_<setup>/
```

Retrieve the results by copying the whole folder, keeping its name, for example:
```bash
rsync -av <cluster>:<scratch>/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov ~/archive/
```

For more info on what this folder contains, see [Results data layout](result_data_layout.md).

## 4. Verify and relaunch

Make the [inspect runs figures](../analysis/inspect_runs.md), for example:

```bash
python validation/inspect_runs.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
```

These figures visualize the time of every repeat, the repeats rejected as outliers and the number of repeats kept per point. Look for:

- **Red numbers** (fewer than 2 repeats kept): these indicate data points that rests on a single run. Relaunch this configuration to verify outliers.
- **Missing points:** these indicate configurations that crashed or did not finish. To list the uncompleted runs and the reason (e.g. time limit, ngridmax,...), use the script
  ```bash
  python validation/check_completion.py <result folder>
  ```
  This will check the end of the log and the `slurm_*.err` file. Fix the issues before relaunching.
- **Many rejected repeats or large scatter**: this may hint at bad nodes or network issues. Investigate using the guidelines in [inspect runs](../analysis/inspect_runs.md#how-to-deal-with-outliers). [check_slow_runs](../analysis/check_slow_runs.md) classifies the slow repeats and lists the suspect nodes:
  ```bash
  python validation/check_slow_runs.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
  ```
- **Unexpected slowdown with OpenMP**: Threads or processes may not be properly bound to physical cores. Use the [check_binding](../analysis/check_binding.md) also tells you whether processes or threads shared cores:
  ```bash
  python validation/check_binding.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
  ```

The times only make sense if every run computed the same simulation. It is advised to check that the logs report the same physical results whatever the number of nodes, MPI processes and OpenMP threads, with [check_physics](../analysis/check_physics.md). This matters most after a change in the code or the setup:

```bash
python validation/check_physics.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
```

Configurations reported as **DIFFER** computed another simulation than the MPI-only run: do not use their times.

All these checks, including the inspect runs figures, can also be run at once, each in its own section of the output, with problems in red:

```bash
python validation/validate.py ~/archive/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov -o figures
```
The figures are written to the folder given with `-o` (default: the current folder); `--no-figures` skips them.

To **relaunch**, run the launcher again for the same version, with only the missing
configurations. The new repeats go to the same run folders, next to the existing ones, and the
builds are reused. For example, two more repeats of 16×8 on 64 and 128 nodes:

```bash
./launch_benchmark_suite.sh -c lumi -b sedov -r 1024 -n "64 128" -m 8 -i 2
```

Then retrieve the benchmark results again and make the figure again, until every point has at least 2 kept
repeats.


## 5. Analyse

Once you are happy with the collected data, you can start analysing it. This package includes scripts for reading, processing and visualising the data. For an overview of the types of analysis that can be done, see [Analysing benchmark results](../analysis/README.md).
