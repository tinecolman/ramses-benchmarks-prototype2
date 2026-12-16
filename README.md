# RAMSES benchmarks

As of 2025, we continuously assess the performance of RAMSES on various supercomputers for a selection of typical setups. The scripts to do so have been developed in the context of the SPACE CoE project and are stored in this repository. The goal of these script is to make benchmarking RAMSES easy:
* for users, that need scaling plots for proposals,
* for developers, that need to verify performance,
* for maintainers, to verify code quality of pull requests.

## Documentation

* [Benchmarking](doc/benchmarking/README.md): run benchmarks on a cluster, retrieve and verify the results, add your own setups and clusters.
* [Analysing benchmark results](doc/figures/README.md): produce figures and tables from the results.

## Quick start

On the login node of the cluster, with `RAMSES_SOURCE_DIR` pointing to your RAMSES repository, launch the Sedov setup at resolution 1024 on 1 to 8 nodes on LUMI, with 3 repeats:
```bash
./launch_benchmark_suite.sh -c lumi -b sedov -r 1024 -n "1 2 4 8" -i 3
```
Once the runs are done, copy the results folder to your computer and make figures from it. For example, the strong scaling of the cosmo setup on three clusters, with the fastest MPI×OpenMP configuration on every number of nodes:
```bash
python openmp/strong_scaling.py benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo --no-mpi
```
<p align="center">
  <img src="doc/figures/images/strong_compare_best_nompi_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png" width="420" alt="Strong scaling of cosmo 1024 on Leonardo, LUMI and MareNostrum 5, best configuration">
</p>

## Browsing the latest benchmark results

| Cluster     | sedov        | sedov-amr    | cosmo        | cosmo-amr    | galaxy       |
| ----------- | :-----------:| :----------: | :----------: | :----------: | :----------: |
| Meluxina    | [✓][SED-MEL] | [✓][SAM-MEL] | [✓][COS-MEL] | [✓][CAM-MEL] | [✓][GAL-MEL] |
| Marenostrum | [✓][SED-MAR] | [✓][SAM-MAR] | [][COS-MAR] | [][CAM-MAR] | [][GAL-MAR] |

[SED-MEL]: results/results_sedov_meluxina.md
[SAM-MEL]: results/results_sedov-amr_meluxina.md
[COS-MEL]: results/results_cosmo_meluxina.md
[CAM-MEL]: results/results_cosmo-amr_meluxina.md
[GAL-MEL]: results/results_galaxy_meluxina.md

[SED-MAR]: results/results_sedov_marenostrum.md
[SAM-MAR]: results/results_sedov-amr_marenostrum.md
[COS-MAR]: results/results_cosmo_marenostrum.md
[CAM-MAR]: results/results_cosmo-amr_marenostrum.md
[GAL-MAR]: results/results_galaxy_marenostrum.md

## Repository layout

```
launch_benchmark_suite.sh   benchmark launcher, run on the cluster
launch_tools/               functions used by the launcher (builds, jobs, memory, ngridmax)
setups/                     benchmark setups: namelists, compile flags, scaling configuration
setups-mini-ramses/         setups for mini-ramses
HPCclusters/                cluster presets: modules, job script template, OpenMP settings
gather/                     reading the results: log files, timers, results folders
openmp/                     one script per figure type (scaling, speedup, timers, memory, ...)
studies/                    figures and tables of papers and reports
doc/                        documentation
results/                    results pages of earlier campaigns
analysis/, visu/            older analysis scripts, being replaced by gather/ and openmp/
```
