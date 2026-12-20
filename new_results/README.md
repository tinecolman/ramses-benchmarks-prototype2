[Home](../README.md) › Results

# Benchmark results

Performance of RAMSES on European supercomputers, for every benchmark setup.

## Latest release: 2026.05

Commit `7050a55b` (2026-05-20)

| Cluster | sedov | cosmo | galaxy |
|---|:---:|:---:|:---:|
| MareNostrum 5 | [✓](2026.05/sedov_marenostrum.md) | ✓ | ✓* |
| MeluXina | ✓ | ✓ | ✓ |
| Discoverer | ✓ |  |  |

\* with another toolchain or compiler than the default one of the cluster

## In development: openmp version (SPACE-v1.0)

The hybrid MPI×OpenMP version of the SPACE CoE project, on the openmp branch. Commit `f5b7b39b` (2026-10-14), `e9846974` (2026-05-20)

| Cluster | sedov | cosmo | galaxy |
|---|:---:|:---:|:---:|
| MareNostrum 5 | [✓](SPACE-v1.0/sedov_marenostrum.md) | ✓ | ✓ |
| LUMI | ✓ | ✓ | ✓ |
| Leonardo | ✓ | ✓ | ✓ |
| MeluXina | ✓ | ✓ | ✓ |

## More

* [Previous releases](previous_releases.md)
* Performance across code versions:
   * [sedov](evolution/sedov.md)
   * cosmo,
   * galaxy
* [How to add your own benchmarks to the database](../doc/benchmarking/results_pages.md)
