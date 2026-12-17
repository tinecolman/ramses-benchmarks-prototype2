[Documentation](../README.md) › [Analysing benchmark results](README.md) › Grids and particles in use

# Analysis: grids and particles in use

This figure shows how many grids and particles the runs hold, compared with the mesh and the
number of particles of the simulation. The difference is the overhead of the domain
decomposition: the ghost grids and particles around the domain of every process, and the imbalance
between the processes. It grows with the number of processes, so OpenMP, with fewer processes,
reduces it. It explains part of the [memory](memory.md) per node.

## How to make it

```bash
python analysis/grids_in_use.py <results folder>
python analysis/grids_in_use.py <results folder> --configs best
```

This writes one figure per resolution, `grids_in_use_<configs>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `all` | The curves, as in the other figures: `all`, one line per configuration; `best`, MPI-only and the fastest configuration on every number of nodes; `mpi`, MPI-only only; or configurations, e.g. `16x7`, or `4x28 28x4` (with MPI-only). |
| `--legend` | `inside` | `inside`: the legends in the corner of the left panel where they cover the least data; `outside`: right of it; `none`. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

From a Python script:

```python
import grids_in_use
grids_in_use.plot(results_dir, configs='all', resos='all', outdir='figures', legend='inside')
```

## Example

![Grids and particles in use, cosmo 1024 on Leonardo](images/grids_in_use_all_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **Left, grids in use; right, particles in use [millions]:** read from the fill level of the
  preallocated arrays, printed on the `Fine step` lines of the log (`mem= 75.0% 77.0%`), times the
  size of the arrays (`ngridmax`, `npartmax` from the namelist, or `ngridtot`, `nparttot` divided by
  the number of processes) and the number of processes. The fill level is that of the fullest
  process, so this is an upper bound of the total. Peak over the run, mean over the repeats.
- **Dotted lines:** the number of grids of the mesh (from the last `Mesh structure` in the log) and,
  for cosmo, the number of particles (resolution³). The distance between a line and its reference
  is the overhead: ghost grids and the imbalance between processes.
- **Lines:** as in the [memory](memory.md) figure, MPI-only in black with crosses, the hybrid
  configurations with their marker and a color from dark to light with the number of threads.
- A panel without particles (e.g. sedov) says "no particles".

The figure is not meaningful for setups whose arrays are sized per process in the namelist, such as
galaxy (`npartmax`).

## How to read it

- In the example, MPI-only needs about 50% more grids than the mesh on 128 nodes, 8×14 about 15%:
  fewer processes have fewer domain boundaries.
