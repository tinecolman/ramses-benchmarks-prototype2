[Home](../../README.md) › [Analysing benchmark results](README.md) › Memory footprint

# Analysis: memory footprint

This figure shows how much memory the runs use, and how much OpenMP saves. With fewer MPI
processes per node, less memory is spent on what every process holds for itself: its ghost zones,
its share of the preallocated arrays, and the buffers of the MPI library. This matters when a
problem does not fit in memory on a given number of nodes.

There are two versions:
- `--kind memory` (default): the memory per node.
- `--kind reduction`: the reduction factor of the memory with respect to MPI-only (only for
  benchmark results with hybrid runs).

The number of grids and particles in use is shown by the [grids in use](grids_in_use.md) and
[particles in use](particles_in_use.md) figures.

## How to make it

```bash
python analysis/memory.py <results folder>
python analysis/memory.py <results folder> --kind reduction
python analysis/memory.py <results folder> --configs all
```

This writes one figure per resolution, `memory_<configs>_<setup>_<resolution>_<cluster>_<commit>.png`
or `memory_reduction_<configs>_...png`, in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--kind` | `memory` | `memory`: memory per node; `reduction`: reduction factor with respect to MPI-only. |
| `--configs` | `best` | The curves, as in the other figures, one or more of: `best`, the fastest configuration on every number of nodes (MPI-only without OpenMP runs); `mpi`, MPI-only (e.g. `--configs best mpi`); `all`, one line per configuration, MPI-only included; or configurations, e.g. `16x7`, or `4x28 28x4 mpi`. Only the curves given are drawn. |
| `--legend` | `inside` | `inside`: the legends in the corner of the axes where they cover the least data; `outside`: right of the axes; `none`. |
| `--table` | none | Also write the numbers as a table next to the figure, `markdown`, `latex` or `csv`: one row per number of nodes, one column per curve (with the configuration of the fastest one). |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

From a Python script:

```python
import memory
memory.plot(results_dir, kind='memory', configs='best', resos='all', outdir='figures', table=None, legend='inside')
```

## Example

![Memory per node, cosmo 1024 on Leonardo](images/memory_all_cosmo_1024_leonardo_f5b7b39b.png)
![Memory reduction with respect to MPI-only, cosmo 1024 on Leonardo](images/memory_reduction_all_cosmo_1024_leonardo_f5b7b39b.png)

With `--configs best mpi`, the memory of the configuration you would choose for the time, and of
MPI-only:

![Memory per node of MPI-only and the fastest configuration, cosmo 1024 on Leonardo](images/memory_best-mpi_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

One line per configuration: MPI-only in black with crosses, the hybrid configurations with the
marker of their configuration (the same as in the other figures of the benchmark results) and a
color from dark to light with the number of threads. The colors are those of the memory figures,
on purpose different from those of the time figures. With `--configs best`, the fastest
configuration on every number of nodes is one line, its marker showing which configuration it is
(a cross where MPI-only is the fastest). Only the configurations that use all cores of the node are
shown.

**`--kind memory`:**
- **Memory per node [GB]:** the "Used memory" printed by RAMSES (the resident memory of the
  process that uses the most), times the number of MPI processes per node. It is the largest value
  over the run and over the repeats. There is no outlier filter here: a slow repeat uses the same
  memory.
- **Dotted line, ideal:** from the lowest memory of the curves drawn on the fewest nodes, decreasing in
  proportion to the number of nodes.

**`--kind reduction`:**
- **Memory reduction:** the factor M<sub>MPI-only</sub>/M<sub>hybrid</sub> on the same number
  of nodes. ×2 means the hybrid run needs half the memory. MPI-only is the line at ×1.

## How to read it

- In the example, the MPI-only memory per node hardly decreases beyond 4 nodes, while the hybrid
  configurations with 7 threads or more stay close to the ideal line. The memory that does not
  decrease with the number of nodes is per process, so it is divided by the number of threads in a
  hybrid run.
- The main reason is not the number of grids: `ngridmax` and `npartmax` are preallocated, so the
  arrays of a process hardly change with the number of processes. The memory that grows comes from
  the arrays whose size depends on the number of MPI processes. The [grids in use](grids_in_use.md)
  and [particles in use](particles_in_use.md) figures show how fast the ghost zones grow, to choose
  `ngridmax` and `npartmax`.
- With `--configs best`, the fastest configuration is often MPI-only on a few nodes, and a hybrid
  configuration that needs much less memory on many nodes.
- To check whether a problem fits on a number of nodes, compare the memory per node with the memory
  of the nodes of the cluster (`NODE_MEMORY_GB` in `clusters/<cluster>/info.sh`).
