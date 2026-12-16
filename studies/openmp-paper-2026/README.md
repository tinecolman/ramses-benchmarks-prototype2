# Figures of the OpenMP paper

Scripts that make the figures of the paper on the hybrid MPI×OpenMP parallelisation of RAMSES.
The paper draft and its figures are in
`~/Dropbox/SPACE/paper_parallel_computing/text_draft/paper_MPI_OpenMP_RAMSES_final/`.

Every script is built from the drawing functions of a figure script in `analysis/` (named in its
docstring), so the numbers are computed as described in [the figure pages](../../doc/analysis/README.md).

## Data

The scripts read the benchmark results from the archive folder of SPACE-v1.0,
`~/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0/`. Use `--archive <folder>` to read them
from another place.

| | sedov 1024 | cosmo 1024 | galaxy highres |
|---|---|---|---|
| MareNostrum 5 | `f5b7b39b` | `f5b7b39b` | `f5b7b39b` |
| LUMI | `f5b7b39b` | `f5b7b39b` | `f5b7b39b` |
| MeluXina | `e9846974` | `e9846974` | `f5b7b39b` |

All benchmark results are from commit `f5b7b39b` (2026-10-14), except sedov and cosmo on MeluXina,
which were not run again: they are from `e9846974` (2026-05-20) and drawn dashed in the figures of
the clusters comparison. The list of benchmark results is `RESULTS_DIRS` in `best_speedup.py`,
shared by all scripts.

Only the runs that use all cores of the node are taken into account.

## Making the figures

Run from the folder where the figures should go, or give it with `-o`:

```bash
cd ~/Dropbox/SPACE/paper_parallel_computing/text_draft/paper_MPI_OpenMP_RAMSES_final
P=~/Codes/ramses-benchmarks-prototype2/studies/openmp-paper-2026
```

| Section | Figure in the paper | Command |
|---|---|---|
| 3 | `omp_best_speedup_total_marenostrum_lumi_meluxina.png` | `python $P/best_speedup.py` |
| 4 | `omp_best_strong_scaling_total_marenostrum_lumi_meluxina.png` | `python $P/best_strong_scaling.py` |
| 4 | `omp_best_weak_scaling_total_marenostrum_lumi_meluxina.png` | `python $P/best_weak_scaling.py` |
| 4 | `omp_total_ratio_grid_plain_marenostrum_lumi_meluxina.png` | `python $P/paper_total_speedup_grid.py` |
| 5 | `mpi_module_share_row_marenostrum.png` | `python $P/paper_module_share.py -c marenostrum` |
| 5, appendix | `omp_module_ratio_paper_marenostrum.png`, `omp_module_ratio_paper_lumi.png` | `python $P/paper_module_speedup.py -c marenostrum lumi` |
| 5 | `omp_gain_decomposition_marenostrum_lumi_meluxina.png` | `python $P/paper_gain_decomposition.py` |
| 6 | `memory_row_paper_cosmo_1024_lumi.png` | `python $P/paper_memory.py --row` |

`cell_index.png` (section 2) is not made by these scripts.

Every script prints its options with `-h`. The ones shared by most scripts:
- **`-c`:** the clusters, in the order of the legend, rows or columns. Default: MareNostrum 5, LUMI
  and MeluXina; MareNostrum 5 only for the module figures.
- **`-o`:** folder for the figure. Default: the current folder.
- **`-t`:** a timer instead of the total time (speedup, strong and weak scaling).
- **`--archive`:** folder with the benchmark results.

## The figures

**Comparison of the clusters** (`best_speedup.py`, `best_strong_scaling.py`,
`best_weak_scaling.py`): one column per setup, one color per cluster (one row per cluster for
the scaling figures).
- **Speedup:** t<sub>MPI-only</sub>/t<sub>hybrid</sub> of the fastest hybrid configuration on every
  number of nodes; the marker shape shows that configuration.
- **Strong scaling:** MPI-only (thin lines) and the fastest hybrid configuration (thick lines), each
  relative to its own smallest number of nodes, with the efficiency on the largest number of nodes
  written next to the curves.
- **Weak scaling:** the same for the series 256 on 1 node, 512 on 8 nodes and 1024 on 64 nodes;
  sedov and cosmo only (galaxy has no weak scaling series).
- Unlike the scripts of `analysis/` with `--configs best`, the best curve is chosen among the hybrid
  configurations only.

**Total speedup of every configuration** (`paper_total_speedup_grid.py`): heatmaps of
t<sub>MPI-only</sub>/t<sub>hybrid</sub> per configuration and number of nodes, one row per cluster
and one column per setup. Stars mark the fastest configuration (largest) and those within 2% and
5% of it.

**Time per module** (`paper_module_share.py`): share of the total time spent in every module, as
stacked areas, for the MPI-only runs. With `--best` (`-b`), the shares of the fastest hybrid
configuration instead, written above the panels (`best_hybrid_module_share_row_<clusters>.png`).

**Speedup per module** (`paper_module_speedup.py`): heatmaps of t<sub>MPI-only</sub>/t<sub>hybrid</sub>
per module, sedov and cosmo at the top, galaxy below, the same module of different setups in
neighbouring panels. On MareNostrum 5 and LUMI (`SINGLE_THREAD_CLUSTERS`), the bottom row is the
hybrid executable with one thread per process, which shows the overhead of the OpenMP build. The
figure width, cell shape and font sizes set here are also used by the other module figures.

**Gain decomposition** (`paper_gain_decomposition.py`): time saved by every module in the fastest
hybrid configuration, in % of the MPI-only time, adding up to the net gain (black marker); the axis
on the right gives the corresponding speedup.

**Memory** (`paper_memory.py`): cosmo 1024 on LUMI by default (`-c`, `-b`, `-r` for another one).
- `--row`: the paper figure, grids in use, particles in use and memory per node.
- Default: memory per node and memory relative to MPI-only; `--factor` for the reduction factor
  instead, `--column` to stack the panels; `--fill` for grids and particles in use.
- Galaxy is not suitable for the fill panels: its `npartmax` is set per process in the namelist.

### Configurations left out

Some configurations are left out of the paper figures, to keep the heatmaps readable or because
they are far from the best:

| Setting | Script | Left out |
|---|---|---|
| `EXCLUDED_THREADS` | `paper_module_speedup.py`, `paper_gain_decomposition.py`, `paper_memory.py` | 64 and 128 threads on LUMI and MeluXina |
| `GRID_EXCLUDED_THREADS` | `paper_total_speedup_grid.py` | 64 and 128 threads on LUMI, 32 and more on MeluXina |
| `BEST_EXCLUDED_THREADS` | `paper_module_share.py --best` | the same as the total speedup grid |

The configurations with a single thread are also left out, except in the bottom row of the speedup
per module on the clusters of `SINGLE_THREAD_CLUSTERS`. Whether these lists should be unified is an
open question (see the To do list of the migration).

## Not ported

These figures of the former `visu/` scripts were not ported and their scripts have been removed.
None of them is in the current draft:
- the effect of MPI processes spanning several NUMA domains: the time per module of 7×16 versus
  8×14 on MareNostrum 5 and of 4×32 versus 8×16 on LUMI;
- the variants of the total speedup grid with the values written in the cells, and with the extra
  time with respect to the fastest configuration (`--relative`).

The figures per setup and cluster are made by the scripts of `analysis/`, see
[Analysing benchmark results](../../doc/analysis/README.md).

## After updating the data

When new runs are added, rerun the commands above. Then check the captions that describe the data,
for example which numbers of nodes have no MPI-only reference, or which configurations were not run.
