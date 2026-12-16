[Documentation](../README.md) › [Analysing benchmark results](README.md) › Memory footprint

# Analysis: memory footprint

This figure shows how much memory the runs use, and how much OpenMP saves. With fewer MPI
processes per node, less memory is spent on what every process holds for itself: its ghost zones,
its share of the preallocated arrays, and the buffers of the MPI library. This matters when a
problem does not fit in memory on a given number of nodes.

There are three versions:
- `--kind memory` (default): the memory per node.
- `--kind reduction`: the reduction factor of the memory with respect to MPI-only (only for
  benchmark results with hybrid runs).
- `--kind fill`: the number of grids and particles in use, from the fill level of the preallocated
  arrays.

## How to make it

```bash
python analysis/memory.py <results folder>
python analysis/memory.py <results folder> --kind reduction
python analysis/memory.py <results folder> --kind fill
```

This writes one figure per resolution, `memory_<setup>_<resolution>_<cluster>_<commit>.png`,
`memory_reduction_...png` or `memory_fill_...png`, in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--kind` | `memory` | `memory`: memory per node; `reduction`: reduction factor with respect to MPI-only; `fill`: grids and particles in use. |
| `--table` | none | `memory` and `reduction`: also write the numbers as a table next to the figure, `markdown`, `latex` or `csv`: one row per number of nodes, one column per configuration. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

From a Python script:

```python
import memory
memory.plot(results_dir, kind='memory', resos='all', outdir='figures')
```

## Example

![Memory per node, cosmo 1024 on Leonardo](images/memory_cosmo_1024_leonardo_f5b7b39b.png)
![Memory reduction with respect to MPI-only, cosmo 1024 on Leonardo](images/memory_reduction_cosmo_1024_leonardo_f5b7b39b.png)
![Grids and particles in use, cosmo 1024 on Leonardo](images/memory_fill_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

All versions have one line per configuration: MPI-only in black with open markers, the hybrid
configurations from dark to light with the number of threads. Only the configurations that use
all cores of the node are shown.

**`--kind memory`:**
- **Memory per node [GB]:** the "Used memory" printed by RAMSES (the resident memory of the
  process that uses the most), times the number of MPI processes per node. It is the largest value
  over the run and over the repeats. There is no outlier filter here: a slow repeat uses the same
  memory.
- **Dotted line, ideal:** the memory of the MPI-only run on the fewest nodes, divided by the number
  of nodes.

**`--kind reduction`:**
- **Memory reduction:** the factor M<sub>MPI-only</sub>/M<sub>hybrid</sub> on the same number
  of nodes. ×2 means the hybrid run needs half the memory. MPI-only is the line at ×1.

**`--kind fill`:**
- **Left, grids in use; right, particles in use [millions]:** read from the fill level of the
  preallocated arrays, printed on the `Fine step` lines of the log (`mem= 75.0% 77.0%`), times the
  size of the arrays (`ngridmax`, `npartmax` from the namelist, or `ngridtot`, `nparttot` divided by
  the number of processes) and the number of processes. The fill level is that of the fullest
  process, so this is an upper bound of the total. Peak over the run, mean over the repeats.
- **Dotted lines:** the number of grids of the mesh (from the last `Mesh structure` in the log) and,
  for cosmo, the number of particles (resolution³). The distance between a line and its reference
  is the overhead: ghost grids and the imbalance between processes.
- A panel without particles (e.g. sedov) says "no particles".

The fill figure is not meaningful for setups whose arrays are sized per process in the namelist,
such as galaxy (`npartmax`).

## How to read it

- In the example, the MPI-only memory per node hardly decreases beyond 4 nodes, while the hybrid
  configurations with 7 threads or more stay close to the ideal line. The memory that does not
  decrease with the number of nodes is per process, so it is divided by the number of threads in a
  hybrid run.
- The fill figure shows part of the reason: with more processes, more grids and particles are
  needed for the ghost zones of the domains, while the mesh itself stays the same.
- To check whether a problem fits on a number of nodes, compare the memory per node with the memory
  of the nodes of the cluster (`NODE_MEMORY_GB` in `HPCclusters/<cluster>/cluster_info.sh`).
