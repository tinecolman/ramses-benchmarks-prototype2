# Analysis: speedup with respect to MPI-only

This figure answers the question: *how much faster is the code with OpenMP than with MPI only,
on the same number of nodes?* For every number of nodes, it compares the hybrid MPI×OMP
configurations with the MPI-only run, at one resolution.

The speedup is S = t<sub>MPI-only</sub> / t<sub>hybrid</sub>, on the same number of nodes:
S > 1 means the hybrid configuration is faster, S < 1 slower.

There are two versions:
- `--configs best` (default): only the fastest hybrid configuration on every number of nodes.
  This shows what OpenMP can bring, when the number of threads is chosen well.
- `--configs all`: one line per hybrid configuration. This shows which numbers of threads work
  and which don't. The [speedup heatmap](speedup_heatmap.md) shows the same data as a grid.

## How to make it

```bash
python openmp/speedup.py <results folder>
python openmp/speedup.py <results folder> --configs all
```

This writes one figure per resolution, `speedup_<best|all>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder. The benchmark results need MPI-only runs and hybrid runs on the same numbers of nodes.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--configs` | `best` | `best`: the fastest hybrid configuration per number of nodes; `all`: every configuration. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'hydro - godunov'`. |

From a Python script (see [inspect runs](inspect_runs.md#how-to-make-it) for the `sys.path` line):

```python
import speedup
speedup.plot(results_dir, configs='best', resos=['512', '1024'], outdir='figures', timer='total')
```

## Example

![Speedup of the best configuration, sedov 1024 on Leonardo](images/speedup_best_sedov_1024_leonardo_f5b7b39b.png)
![Speedup of all configurations, sedov 1024 on Leonardo](images/speedup_all_sedov_1024_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes (powers of 2).
- **Vertical axis:** speedup with respect to MPI-only, on a logarithmic scale, so that ×2 and ÷2
  are at the same distance from 1.
- **Dashed line at 1:** MPI-only. Points above it are faster than MPI-only.
- **`best`:** one blue line. The **marker shape** shows which MPI×OMP configuration is the fastest
  on that number of nodes; the legend lists only the configurations that appear. The best
  configuration is chosen among the hybrid ones only, so the line can go below 1 when every hybrid
  configuration is slower than MPI-only.
- **`all`:** one line per configuration. The color follows the number of OpenMP threads (dark for
  few threads, light for many), and the marker shape the configuration. The legend on the right
  lists the configurations as `MPI processes per node × OpenMP threads per process`.

A configuration keeps the same marker and color in all figures of the benchmark results, so the figures can be
compared side by side.

## How to read it

- A flat line well above 1 means OpenMP gives a constant gain at all scales, typically from less
  memory traffic or better vectorisation within a node.
- A line that rises with the number of nodes means the gain comes from communication: with fewer
  MPI processes, there are fewer and larger messages, and fewer ghost cells. This is the regime
  where hybrid runs help strong scaling.
- When the best configuration changes from one number of nodes to the next (different markers),
  the differences between the top configurations are often small. Check the `all` version or the
  [heatmap](speedup_heatmap.md) before concluding that one is really better.
- Differences of a few percent are within the spread between repeats (see
  [inspect runs](inspect_runs.md)).
