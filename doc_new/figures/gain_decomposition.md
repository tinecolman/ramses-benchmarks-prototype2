# Analysis: gain decomposition

This figure explains the [speedup](openmp_speedup.md) of the fastest hybrid configuration: it splits the
time saved with respect to MPI-only into the contributions of the modules of the code. It shows
which modules make the gain, and which ones eat part of it.

The contribution of a module is the time it saves, t<sub>MPI,module</sub> − t<sub>hybrid,module</sub>,
in % of the MPI-only total time. The contributions add up to the net gain
1 − t<sub>hybrid</sub>/t<sub>MPI</sub>.

## How to make it

```bash
python openmp/gain_decomposition.py <results folder>
```

This writes one figure per resolution, `gain_decomposition_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder. The benchmark results need MPI-only runs, as the reference.

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `--exclude-threads` | none | Numbers of OpenMP threads not considered for the fastest configuration, e.g. `--exclude-threads 64 128`. |
| `-r` | 1024, or the largest resolution | Resolutions to plot, e.g. `-r 512 1024`, or `-r all`. |
| `-o` | current folder | Folder for the figures. |

The `-t` option is accepted but has no effect.

From a Python script:

```python
import gain_decomposition
gain_decomposition.plot(results_dir, resos='all', outdir='figures', excluded_threads=[64, 128])
```

## Example

![Gain decomposition, cosmo 1024 on Leonardo](images/gain_decomposition_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **Horizontal axis:** number of nodes, one bar per number of nodes.
- **Left axis:** gain with respect to MPI-only, in % of the MPI-only total time.
- **Stacked bars:** the contribution of every module, with the colors of the
  [time per module](timer_breakdown.md) figure. Modules that save time are stacked upwards from
  zero, modules that lose time downwards.
- **Black marker:** the net gain, the sum of all contributions. Its shape shows which configuration
  is the fastest on that number of nodes (legend at the bottom right). The fastest configuration is
  chosen among the hybrid ones only, in total time.
- **Right axis:** the speedup S = t<sub>MPI</sub>/t<sub>hybrid</sub> = 1/(1 − gain) corresponding to
  a net gain.

## How to read it

- The net gain is often small compared with the bars: large gains in some modules are partly
  cancelled by losses in others. In the example, on 1 to 8 nodes, the gain of the multigrid solver
  is cancelled by the loss in the CIC mass deposition and the particles, and the net gain is close
  to zero or negative.
- A marker below zero means that every hybrid configuration is slower than MPI-only on that number
  of nodes.
- The modules with the largest losses are those to look at first when improving the OpenMP
  implementation; the [speedup per module](openmp_configs.md#speedup-per-module) figure shows how they behave in the other
  configurations.
