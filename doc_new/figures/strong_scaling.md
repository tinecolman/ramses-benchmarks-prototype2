# Analysis: strong scaling

This figure answers the question: *how much faster does a run of fixed size get when more nodes are
used?* It shows, for one resolution, the speedup as a function of the number of nodes, compared
with ideal scaling.

The speedup on n nodes is S(n) = n<sub>0</sub> · t<sub>ref</sub> / t(n), where t<sub>ref</sub> is
the time on the smallest number of nodes n<sub>0</sub>. With this definition, ideal scaling is
S = n, and the curves start on the ideal line. The parallel efficiency is S/n: 100% is ideal.

There are three versions:
- `--configs best` (default): MPI-only, and the fastest configuration on every number of nodes,
  each curve with respect to its own smallest number of nodes. This is the version of the paper.
- `--configs mpi`: MPI-only. This is the version made for benchmark results without OpenMP runs.
- `--configs all`: every MPI×OMP configuration.

## How to make it

```bash
python openmp/strong_scaling.py <results folder>
python openmp/strong_scaling.py <results folder> --configs all
```

This writes one figure per resolution, `strong_<mpi|best|all>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `mpi`, `best` or `all`, see above. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'poisson - phi multigrid'`. |

From a Python script:

```python
import strong_scaling
strong_scaling.plot(results_dir, configs='best', resos='all', outdir='figures', timer='total')
```

## Example

![Strong scaling, MPI-only and best configuration, sedov 1024 on Leonardo](images/strong_best_sedov_1024_leonardo_f5b7b39b.png)
![Strong scaling, all configurations, sedov 1024 on Leonardo](images/strong_all_sedov_1024_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes. **Vertical axis:** strong scaling speedup. Both axes are
  logarithmic in base 2, with the same factor along both, so that ideal scaling is the diagonal.
- **Grey line:** ideal scaling, S = n.
- **`best` and `mpi`:**
  - **Black line, crosses:** MPI-only.
  - **Blue line:** the fastest configuration on every number of nodes, MPI-only included. The
    marker shape shows which configuration it is (legend on the right).
  - **Percentages:** the parallel efficiency S/n at the largest number of nodes.
  - Each curve is relative to its own time on the smallest number of nodes. So the blue curve shows
    how well the best configuration *scales*, not how much faster it is than MPI-only. For that,
    see the [speedup figure](speedup.md).
- **`all`:** one line per configuration, colors and markers as in the
  [speedup figure](speedup.md). All curves are relative to the same reference, the MPI-only time
  on its smallest number of nodes (or the fastest configuration if there is no MPI-only run). So
  here a curve above another one is also faster.

## How to read it

- Curves close to the diagonal scale well. The point where a curve bends away from it is where
  communication and load imbalance start to dominate; in practice, use the code up to the number
  of nodes where the efficiency is still about 50–70%.
- When the best configuration has a higher efficiency than MPI-only at the largest number of nodes,
  OpenMP extends the useful range of nodes.
- An efficiency above 100% (a curve above the diagonal) usually comes from cache effects: the data
  per node becomes small enough to fit in the cache.
