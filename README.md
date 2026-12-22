# RAMSES benchmarks

With this package, we continuously assess the performance of [RAMSES](https://github.com/ramses-organisation/ramses) on various supercomputers for a selection of typical setups.
These scripts make benchmarking RAMSES easy:
* for users, that need scaling plots for proposals,
* for developers, that need to verify performance,
* for maintainers, to verify code quality of pull requests.

This package has been developed in the context of the [SPACE CoE project](https://www.space-coe.eu/).

## Documentation

* [Benchmarking](doc/benchmarking/README.md): run any benchmark setup on a any cluster.
* [Analysing benchmark results](doc/analysis/README.md): produce figures and tables from the results.
* [Browsing results](https://github.com/ramses-organisation/ramses-benchmarks-results): consult the database of existing benchmark results.
* [Updating database](doc/database/results_pages.md): add new entries or update existing pages of the result database.

## Quick start

On the login node of the cluster, execute the benchmark launcher, for example the Sedov setup at resolution 1024 on 1 to 8 nodes on LUMI, with 3 repeats:
```bash
./launch_benchmark_suite.sh -c lumi -b sedov -r 1024 -n "1 2 4 8" -i 3
```
Once the runs are done, copy the results folder to your computer to make figures. For example, the strong scaling of the cosmo setup comparing three clusters, with the fastest MPI×OpenMP configuration on every number of nodes:
```bash
python analysis/strong_scaling.py benchmark_openmp_2026-10-14_f5b7b39b_*_cosmo
```
<p align="center">
  <img src="doc/analysis/images/strong_compare_best_cosmo_1024_leonardo-lumi-marenostrum_f5b7b39b.png" width="420" alt="Strong scaling of cosmo 1024 on Leonardo, LUMI and MareNostrum 5, best configuration">
</p>
