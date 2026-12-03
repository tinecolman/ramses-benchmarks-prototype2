# Analysis: weak scaling

This figure answers the question: *does the time stay the same when the problem and the number of
nodes grow together?* It follows runs with the same amount of work per node: doubling the
resolution gives 8 times more cells (in 3D), run on 8 times more nodes.

Weak scaling is only possible for setups whose resolutions are numbers of cells per dimension
(uniform grids, e.g. sedov and cosmo), not for setups with resolution labels such as `highres`.

The figure uses the **standard series**: it starts on 1 node at the smallest resolution, e.g.
256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes. It stops at the first point that was not run. The
other series (starting on more nodes or at a larger resolution) are shown in the
[combined scaling figure](scaling_combo.md).

The efficiency is E = t<sub>ref</sub> / t, where t<sub>ref</sub> is the time at the start of the
series: ideal weak scaling is E = 100%.

There are three versions, as for [strong scaling](strong_scaling.md):
- `--configs best` (default): MPI-only and the fastest configuration on every number of nodes, each
  curve with respect to its own start. This is the version of the paper.
- `--configs mpi`: MPI-only.
- `--configs all`: every configuration, all with respect to the MPI-only time at the start, so that
  a curve above another one is faster.

## How to make it

```bash
python openmp/weak_scaling.py <results folder>
```

This writes one figure per benchmark results folder, `weak_<mpi|best|all>_<setup>_<cluster>_<commit>.png`, in the
current folder. There is no `-r` option, since the series uses several resolutions.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `mpi`, `best` or `all`, see above. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time. |

From a Python script:

```python
import weak_scaling
weak_scaling.plot(results_dir, configs='best', outdir='figures', timer='total')
```

## Example

![Weak scaling, MPI-only and best configuration, sedov on Leonardo](images/weak_best_sedov_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes, with the resolution below in brackets.
- **Vertical axis:** weak scaling efficiency in %, linear.
- **Grey line at 100%:** ideal weak scaling.
- **Black line, crosses:** MPI-only. **Blue line:** the fastest configuration on every number of
  nodes, the marker shape showing which configuration it is.
- **Percentages:** the efficiency at the end of the series.

## How to read it

- The efficiency always drops somewhat: with more nodes, there are more MPI processes to
  communicate with, and global operations (time step, load balancing) cost more.
- A strong drop from the first to the second point is expected: the first point runs on a single
  node, without communication over the network.
- As for strong scaling, each curve is relative to its own start. A best configuration with a lower
  efficiency than MPI-only can still be faster at every point, if it starts lower; compare the
  times with the [speedup figure](speedup.md) or with `--configs all`.
