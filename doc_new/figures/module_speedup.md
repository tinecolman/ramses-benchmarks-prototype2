# Analysis: OpenMP speedup per module

This figure shows how each module of the code responds to OpenMP on its own. It has the layout
of the [speedup heatmap](speedup_heatmap.md), one panel per module: for every hybrid MPI×OMP
configuration and number of nodes, the speedup of the time of that module with respect to
MPI-only. The total speedup of a configuration is a mix of modules that gain and modules that
lose; this figure separates them.

## How to make it

```bash
python openmp/module_speedup.py <results folder>
```

This writes one figure per resolution, `module_speedup_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder. The benchmark results need MPI-only runs, as the reference.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--exclude-threads` | none | Numbers of OpenMP threads to leave out, e.g. `--exclude-threads 1 64 128`. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

The `-t` option is accepted but has no effect.

From a Python script:

```python
import module_speedup
module_speedup.plot(results_dir, resos='all', outdir='figures', excluded_threads=[1])
```

## Example

![Speedup per module, cosmo 1024 on Leonardo](images/module_speedup_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **One panel per module**, with the modules of the [time per module](timer_breakdown.md) figure,
  then `other` and the **total time** (bold title).
- **Columns:** numbers of nodes. **Rows:** hybrid configurations, `MPI processes per node × OpenMP
  threads per process`, with the number of threads increasing from bottom to top.
- **Color:** the speedup t<sub>MPI-only</sub> / t<sub>hybrid</sub> of the module, with the scale of
  the [speedup heatmap](speedup_heatmap.md): teal faster, orange slower, white within 2%, saturated
  at ×10 and ÷10.
- **Hatched cells:** configurations not run on that number of nodes.
- A timer that is missing from the log of the hybrid run (RAMSES leaves out timers that are too
  small) counts as an infinite speedup, and is shown in the darkest teal.

## How to read it

- Read the panels together with the [time per module](timer_breakdown.md): a module with a large
  speedup but a small share of the time does not change the total much.
- A module that is orange in every configuration does not benefit from OpenMP, or is slowed down by
  it: in the example, the CIC mass deposition (`gravity - rho (CIC)`) on Leonardo. These are the
  candidates for further work on the OpenMP implementation.
- A module that turns teal at large numbers of nodes gains from having fewer MPI processes, e.g.
  through fewer and larger messages, rather than from the threads themselves.
