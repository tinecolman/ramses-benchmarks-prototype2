[Home](../../README.md) › [Analysing benchmark results](README.md) › Particles in use

# Analysis: particles in use

This figure shows how many particles the runs hold. The difference with the number of particles of
the simulation, given in the description of the setup (e.g. N_part³ for
[cosmo](../../setups/cosmo/description.md)), is the overhead of the domain decomposition: the ghost
particles around the domain of every process, and the imbalance between the processes. It helps to choose
`npartmax`. It is the same figure as [grids in use](grids_in_use.md), for the particles; there is no
figure for a setup without particles, such as sedov.

## How to make it

```bash
python analysis/particles_in_use.py <results folder>
python analysis/particles_in_use.py <results folder> --configs all
```

This writes one figure per resolution, `particles_in_use_<configs>_<setup>_<resolution>_<cluster>_<commit>.png`,
in the current folder. The options are those of [grids in use](grids_in_use.md#how-to-make-it).

From a Python script:

```python
import particles_in_use
particles_in_use.plot(results_dir, configs='best', resos='all', outdir='figures', legend='inside')
```

## Example

![Particles in use, cosmo 1024 on Leonardo](images/particles_in_use_all_cosmo_1024_leonardo_f5b7b39b.png)

## What it shows

- **Particles in use [10⁹]:** in the power of ten (10³, 10⁶, 10⁹) that fits the numbers, read from the fill level of the preallocated arrays, printed on
  the `Fine step` lines of the log (`mem= 75.0% 77.0%`, the second number), times the size of the
  arrays (`npartmax` from the namelist, or `nparttot` divided by the number of processes) and the
  number of processes. The fill level is that of the fullest process, so this is an upper bound of
  the total. Peak over the run, mean over the repeats.
- **Lines:** as in the [memory](memory.md) figure.

## How to read it

- In the example, with 1024³ ≈ 1.07 × 10⁹ particles, MPI-only holds about 28% more particles on
  128 nodes, 8×14 about 14%.
- Because the fill level is that of the fullest process, a large imbalance between the processes
  makes the number much larger than the particles really held.
