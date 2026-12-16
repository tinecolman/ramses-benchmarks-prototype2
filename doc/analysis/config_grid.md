[Documentation](../README.md) › [Analysing benchmark results](README.md) › Configurations on one node

# Analysis: configurations on one node

This figure shows the execution time of every MPI×OMP configuration run on a given number of nodes
(one by default), as a grid of MPI processes per node × OpenMP threads per process. Unlike the other
OpenMP figures, it also uses the runs that do not fill the whole node. A campaign on one node that
explores the configuration space (1 to 128 cores, every split between MPI and OpenMP) is then shown
in one grid. It was made for the collapse-MHD setup, whose runs fit on one node. For the scaling
setups, the [OpenMP configurations heatmap](openmp_configs.md) compares the configurations on every
number of nodes instead.

## How to make it

```bash
python analysis/config_grid.py <results folder>
```

This writes one figure per resolution, `config_grid_nodes<N>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `-n` | 1 | Number of nodes of the runs to show. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r med`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'hydro - godunov'`, a module or a sum of timers, see [working with timers](timers.md). |
| `--overhead` | off | Keep the runs with 1 MPI process or 1 OpenMP thread, see [overhead runs](#overhead-runs). The file name gets `_overhead`. |
| `--no-stars` | stars drawn | Leave out the stars that mark the fastest configurations. |

From a Python script:

```python
import config_grid
config_grid.plot(results_dir, resos='all', outdir='figures', timer='total',
                 nnodes=1, overhead=False, stars=True)
```

## Example

```bash
python analysis/config_grid.py <archive>/benchmark_openmp_2026-04-02_b0f9456b_meluxina_collapse-MHD
```

![Configurations on one node, collapse-MHD med on MeluXina](images/config_grid_nodes1_collapse-MHD_med_meluxina_b0f9456b.png)

## What it shows

- **Rows:** MPI processes per node, increasing upwards. `none` is a run without MPI (OpenMP only).
- **Columns:** OpenMP threads per MPI process. `none` is a run without OpenMP (MPI only).
- **Cells:** the time in seconds (mean of the repeats, outliers left out), with the color on a
  logarithmic scale: teal fast, orange slow.
- **Anti-diagonals:** the runs on the same number of cores. The top cell of the first column and the
  cells along the hatched edge fill the whole node; the cells further down and to the left use part
  of it.
- **Stars:** the fastest configuration (large star), and those within 2% (medium) and 5% (small) of it.
- **Hatched cells:** configurations not run, or that need more cores than the node has.

## How to read it

- **Along a row or a column:** doubling the number of threads (or of processes) at a fixed number
  of the other. Halving the time is perfect scaling.
- **Along an anti-diagonal:** the same number of cores split differently between MPI and OpenMP, the
  comparison made by the other OpenMP figures on full nodes.
- In the example, the fastest run (large star) is 4 × 16, on 64 cores only: it is slightly faster
  than the fastest full-node run, 4 × 32 (small star, within 5%). MPI-only (128 × none) is 2.5 times
  slower than 4 × 32.

## Overhead runs

The runs with 1 MPI process (`mpi1`) or 1 thread (`omp1`) measure the cost of MPI or OpenMP: compare them
with the runs without MPI (`none`) or without OpenMP. They are left out by default. With
`--overhead`, they are added as a row and a column.

## A timer

```bash
python analysis/config_grid.py <results folder> -t 'hydro - godunov'
```

![Godunov solver on one node, collapse-MHD med on MeluXina](images/config_grid_nodes1_hydro-godunov_collapse-MHD_med_meluxina_b0f9456b.png)

The Godunov solver is fastest with MPI only. The gain of the hybrid runs in the total time comes from
other parts of the code.
