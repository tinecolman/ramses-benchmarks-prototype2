[Home](../../README.md) › [Analysing benchmark results](README.md) › Grids in use

# Analysis: grids in use

This figure shows an estimate of how many grids are in use, that is the usage percentage times ngridtot. This includes the ghost zones around the domain of every process, and
the imbalance between the processes. It shows how fast the ghost zones and imbalance grow with the number of
processes.
This figure can be used to help to choose `ngridmax`. OpenMP, with fewer processes, can reduces it.

The particles are shown by the same figure, made by `analysis/particles_in_use.py`: see
[particles in use](particles_in_use.md).

## How to make it

```bash
python analysis/grids_in_use.py <results folder> [options]
```

This writes one figure per resolution, `grids_in_use_<configs>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | The curves, as in the other figures, one or more of: `best`, the fastest configuration on every number of nodes (MPI-only without OpenMP runs); `mpi`, MPI-only (e.g. `--configs best mpi`); `all`, one line per configuration, MPI-only included; or configurations, e.g. `16x7`, or `4x28 28x4 mpi`. Only the curves given are drawn. |
| `--legend` | `inside` | `inside`: the legends in the corner of the axes where they cover the least data; `outside`: right of it; `none`. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

From a Python script:

```python
import grids_in_use
grids_in_use.plot(results_dir, configs='best', resos='all', outdir='figures', legend='inside')
```

## Examples

Cosmo, a uniform grid: the mesh is the same in all runs, and the ghost zones grow steadily with
the number of processes.

![Grids in use, cosmo 1024 on Leonardo](images/grids_in_use_all_cosmo_1024_leonardo_f5b7b39b.png)

Galaxy, a non-uniform grid (adaptive refinement): the dotted line is the mesh at the end of the run
(of the first run), and the grids are concentrated in the disk. They are not spread evenly over
the processes, so the fullest process holds many more grids than the average: MPI-only already
needs twice the grids of the mesh on one node. As `ngridmax` is per process, the fullest process is
what counts to choose it.

![Grids in use, galaxy highres on Leonardo](images/grids_in_use_all_galaxy_highres_leonardo_f5b7b39b.png)

## What it shows

- **Grids in use [10⁶]:** in the power of ten (10³, 10⁶, 10⁹) that fits the numbers, read from the fill level of the preallocated arrays, printed on the
  `Fine step` lines of the log (`mem= 75.0% 77.0%`, the first number), times the size of the arrays
  (`ngridmax` from the namelist, or `ngridtot` divided by the number of processes) and the number of
  processes. The fill level is that of the fullest process, so this is an upper bound of the total.
  Peak over the run, mean over the repeats.
- **Dotted line:** the number of grids of the mesh (from the last `Mesh structure` in the log). The difference indicates the overhead of ghost zones and load imbalance between processes.
- **Lines:** MPI-only in shown black with crosses, the hybrid
  configurations with their marker and a color from dark to light with the number of threads.
