# Analysis: combined strong and weak scaling

This figure shows all resolutions of the benchmark results in one plot, with both the strong scaling and all the
weak scaling series. It gives a complete overview of the scaling of a setup on a cluster, and shows
which combinations of resolution and number of nodes have been run.

The quantity plotted is the performance 1/t (higher is better), as a function of the number of
nodes:
- **Strong scaling:** one curve per resolution. Ideal scaling is a line of slope 1: twice the nodes,
  twice the performance.
- **Weak scaling:** runs with the same work per node, (resolution, n nodes) → (2 × resolution,
  8n nodes) → ... Ideal weak scaling is a horizontal line: same work per node, same time. Unlike the
  [weak scaling figure](weak_scaling.md), all series are shown, not only the one starting on 1 node.

There are three versions:
- `--configs best` (default): the fastest configuration on every number of nodes, MPI-only included.
- `--configs mpi`: MPI-only.
- `--configs both`: MPI-only and best side by side, sharing the axes.

## How to make it

```bash
python openmp/scaling_combo.py <results folder> --configs both
```

This writes one figure per benchmark results folder, `combo_<mpi|best|both>_<setup>_<cluster>_<commit>.png`, in the
current folder. It needs at least one weak scaling series, so numerical resolutions.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `mpi`, `best` or `both`, see above. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time. |

From a Python script:

```python
import scaling_combo
scaling_combo.plot(results_dir, configs='both', outdir='figures', timer='total')
```

## Example

![Combined strong and weak scaling, sedov on Leonardo](images/combo_both_sedov_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes. **Vertical axis:** performance 1/t in 1/s, logarithmic.
- **Solid colored lines:** strong scaling, one color per resolution (legend on the right).
- **Dashed dark lines:** weak scaling series.
- **Dotted lines:** the ideal of each curve, from its first point: slope 1 for strong scaling,
  horizontal for weak scaling.
- **Markers:** in the `best` panel, the shape shows the fastest configuration on that point (the
  cross is MPI-only); in the `mpi` panel, all markers are crosses.

## How to read it

- The vertical distance between a curve and its dotted line is the loss of efficiency.
- The weak scaling lines connect the strong scaling curves: a flat dashed line means that the code
  handles a 2× larger resolution on 8× more nodes in the same time.
- Comparing the two panels of `--configs both` shows where OpenMP helps: the best curves are higher
  than the MPI-only ones, mostly at the largest numbers of nodes of each resolution.
