# RAMSES benchmarks

As of 2025, we continuously assess the performance of RAMSES on various supercomputers for a selection of typical setups. The scripts to do so have been developed in the context of the SPACE CoE project and are stored in this repository. The goal of these script is to make benchmarking RAMSES easy:
* for users, that need scaling plots for proposals,
* for developers, that need to verify performance,
* for maintainers, to verify code quality of pull requests.

## Documentation

To run your own benchmarks:
* [Running benchmarks](doc/benchmarking/running_benchmarks.md)
* [Adding your own setup](doc/benchmarking/adding_a_setup.md)
* [Adding your own cluster](doc/benchmarking/adding_a_cluster.md)

To analyse the results and produce figures and tables:
* [Analysing benchmark results](doc/figures/README.md)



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

