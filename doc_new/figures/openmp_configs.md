# Analysis: OpenMP speedup heatmap

This figure shows the speedup (or slowdown) of every hybrid MPI×OMP configuration with respect to MPI-only, for
every number of nodes, as a colored grid. It allows to show at  glance which configurations perform best. 
It contains the same data as
[`openmp_speedup.py --configs all`](openmp_speedup.md), but stays readable with many configurations.

## How to make it

```bash
python openmp/openmp_configs.py <results folder>
```

This writes one figure per resolution, `openmp_configs_<setup>_<resolution>_<cluster>_<commit>.png`, in
the current folder. The benchmark results need MPI-only runs, as the reference.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |
| `-t` | total time | A timer of the RAMSES timer table instead of the total time, e.g. `-t 'hydro - godunov'`, a module or a sum of timers, see [working with timers](timers.md). |

From a Python script:

```python
import openmp_configs
openmp_configs.plot(results_dir, resos='all', outdir='figures', timer='total')
```

## Example

![Speedup heatmap, sedov 1024 on Leonardo](images/openmp_configs_sedov_1024_leonardo_f5b7b39b.png)

## What it shows

- **Columns:** numbers of nodes.
- **Rows:** hybrid configurations, `MPI processes per node × OpenMP
  threads per process`, with the number of threads increasing from bottom to top (MPI-only is the reference and has no row).
- **Color:** the speedup as a factor t<sub>MPI-only</sub> / t<sub>hybrid</sub>.
  - **Teal:** faster than MPI-only; **orange:** slower.
  - **White:** within 2% of MPI-only.
  - The color scale is stretched near 1, so that differences of 10% are clearly visible, and saturates at
    ×10 and ÷10. The colorbar is labelled in factors: ×1.2 is 20% faster, ÷2 twice as slow.
- **Stars:** in every column, the fastest hybrid configuration (large star), and the configurations
  within 2% (medium) and 5% (small) of it. Several stars in a column mean that the choice between
  them does not matter much.
- **Hatched cells:** configurations not run, or without valid runs, on that number of nodes.

## How to read it

- A row of stars across all columns is a configuration that can be used at every scale.
- A row that turns from orange to teal with the number of nodes is a configuration that only pays
  off at large scale, when communication dominates.
- Rows with many threads per MPI process are often slower (orange) on a few nodes: the parts of the
  code that are not yet parallelised with OpenMP run on one thread per process.
