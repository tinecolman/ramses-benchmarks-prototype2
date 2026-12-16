# Future developments

Ideas and planned changes that are not implemented yet, with the reasoning behind them.
Newest entries at the top.

## Compiler toolchains as cluster variants (2026-11-25)

**Problem.** The compiler is fixed per cluster (`MPIF90` and `COMPILER_FLAVOR` in
`HPCclusters/<cluster>/cluster_info.sh`, modules in `modules.sh`). Comparing compilers
(e.g. ifort and ifx on MareNostrum 5) means editing these files. The launcher then refuses
to reuse the existing build of the benchmark results, because the make command differs. Older data mixed
compilers in the same run directories and was filtered at loading time
(`EXCLUDED_COMPILERS = ['mpiifx']` in `visu/tagged_data.py`), a hidden filter we want to avoid.

**Proposal.** Treat a toolchain (compiler, MPI library, modules) as a variant of the cluster:

1. One file per toolchain in the cluster definition, e.g.
   `HPCclusters/marenostrum/compilers/ifort.sh` and `ifx.sh`, setting `MPIF90`,
   `COMPILER_FLAVOR` and the modules. `cluster_info.sh` names the default one.
2. Launcher option, e.g. `-C ifx`; the default toolchain when omitted.
3. Folder name: the cluster field becomes `<cluster>-<toolchain>` for a non-default
   toolchain, e.g. `benchmark_openmp_2026-10-14_f5b7b39b_marenostrum-ifx_sedov`. Benchmark results
   of the default toolchain keep their names. There is no extra `_`, so the parsing of the name
   (`gather/results.py`) and the figure scripts work unchanged. Figure title, e.g.
   "sedov 1024 – MareNostrum 5 ifx (f5b7b39b)".
4. One toolchain per benchmark results folder. Each has its own `builds/`, and the "make command differs"
   check prevents mixing. Zenodo tarballs are per toolchain, and loaders
   need no compiler filter.
5. Comparison figures take several benchmark results folders and overlay them, labelled by the field that
   differs. The same script then compares compilers, code versions or clusters.
6. Publishing: official results use the default toolchain. Compiler comparisons can be added
   to a Zenodo record as extra benchmark results, or kept as studies.
7. Migration of old archives with mixed compilers: split the logs into separate benchmark results folders by the
   compile command in the RAMSES header (as builds are split by compile date in
   `tools/migrate_f5b7b39b.sh`).

**Rejected alternatives.**
- Compiler in the run directory name: breaks the 5-field name
  `reso_nodes_cores_mpi_omp` and mixes builds within a benchmark results folder.
- Compiler only in the metadata, filtered when loading: invisible in the folder structure,
  and every script has to apply the filter.

**Open question.** Suffix only for non-default toolchains (proposed), or always
(`marenostrum-ifort`)? "Always" is more explicit, but renames the benchmark results folders whenever the default
changes.
