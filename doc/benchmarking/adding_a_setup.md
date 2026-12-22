[Home](../../README.md) › [Benchmarking](README.md) › Adding a new benchmark setup

# Adding a new benchmark setup

Each benchmark setup is defined by a folder in `setups/`. The folder name is the name used with
`-b` and in the name of the results folders, e.g. `sedov` or `cosmo-amr`. It should not contain `_`.
Variations of a setup get their own folder, e.g. `sedov` (uniform grid) and `sedov-amr`.

A setup folder contains:
- `description.md`: a description of the setup and which parts of the code it benchmarks.
- `config.txt`: the compilation parameters, same format as for the test suite.
- `<setup>_<resolution>.nml`: the RAMSES namelist, one per resolution
- `resources.sh`: some additional run parameters, i.e. time limit, grid allocation and memory estimate.

Below we provide more details for each of these files. For examples, look into the existing setups in this repository.

After adding the new setup, test it in a variety of configurations.

## description.md

This file contains a short description of the setup. Describe what is being simulated and list the scientific or numerical purpose. List whether there are variations, and what this variation studies specifically.

Lists which RAMSES modules are used and where most of the time is spend, as shown by the RAMSES timers outputted at the end of the log or in individual outputs. If known, comment on the behaviour with OpenMP.

To register your setup, add a link to this description file in the [list of setups](setups.md) (`doc/benchmarking/setups.md`).


## config.txt

One line with the flags passed to `make` when compiling RAMSES, as for test cases:

```
FLAGS: NDIM=3 SOLVER=hydro NVECTOR=16
```

The launcher adds the compiler, MPI and OpenMP settings itself. A patch is given relative to the
`bin/` folder of RAMSES, e.g. `PATCH=../patch/hydro/merger`.

## Namelists

One namelist per resolution, named `<setup>_<resolution>.nml`. The resolution is the label used
with `-r` and in the run directory names, e.g. `sedov_1024.nml` for `-r 1024`.

- **Resolution labels:** for uniform grids, use the number of cells per dimension (`256`, `512`, `1024`). This makes configuration for weak scaling straighforward. Other examples could be `lowres` or `lvl8-12`, but these need interpretation before weak scaling can be measured.
  launching 
- **Fixed amount of work:** stop the run after a fixed number of steps (`nstepmax` in
  `&RUN_PARAMS`), so that every run does the same work. A benchmark run should last a few minutes.
- **No outputs:** set `foutput=0` in `&OUTPUT_PARAMS`, so that the time measures the computation and not the file system. This also avoid writing many big output files when doing many runs.
- **Grid allocation:** setting a general `ngridtot` or `ngridmax` that works for any number of nodes can be non-trivial. Set `ngridtot` (and `nparttot`), the total over all MPI ranks, rather than `ngridmax`: the launcher can then adapt the allocation per rank (see [Grid allocation and memory](grids_and_memory.md)). A namelist that sets `ngridmax` is used as it is, whatever the number of ranks.
- **Initial conditions:** the run directory is `$CLUSTER_SCRATCH/<results folder>/<run dir>/`, and
  the namelist is read from there. Put the initial conditions in `$CLUSTER_SCRATCH/ICs/` on the
  cluster and refer to them relative to the run directory, e.g.
  `initfile(1)='../../ICs/cosmo_256/'`. The launcher does not copy them, but checks that they
  exist before compiling. Publish them, e.g. on [Zenodo](https://zenodo.org), so that other people can download them, and link the record from the `description.md` of the setup.

## resources.sh

This file contains bash variables read by the launcher. For example:

```bash
TIME_LIMIT=00:15:00
ALLOC_GHOST_COEF=12

MEM_PER_GRID_KB=0.87
MEM_PER_PARTICLE_B=0
MEM_PER_RANK_GB=0.18
MEM_PER_RANK_IN_RUN_KB=12
```

| Variable | Mandatory | Meaning |
|---|---|---|
| `TIME_LIMIT` | yes | Time limit of the jobs (`hh:mm:ss`). Long enough for the slowest configuration (the smallest number of nodes at the largest resolution), with some margin. |
| `ALLOC_GHOST_COEF` | no | Enables the adaptation of the grid allocation per rank, for runs with many ranks. `12` fits the uniform-grid sedov and cosmo setups. |
| `ALLOC_OCCUPANCY`, `ALLOC_TARGET` | no | Further parameters of that adaptation (defaults 0.7 and 0.8). |
| `NPARTMAX_BY_RANKS_<reso>`, `NGRIDMAX_BY_RANKS_<reso>` | no | Tables of the per-rank `npartmax` and `ngridmax` of resolution `<reso>` by number of MPI ranks, for setups with concentrated particles and refinement (galaxy). |
| `MEM_PER_GRID_KB`, `MEM_PER_PARTICLE_B`, `MEM_PER_RANK_GB`, `MEM_PER_RANK_IN_RUN_KB` | no | Constants of the memory estimate, used to choose a node type with enough memory. |

All but `TIME_LIMIT` are explained in [Grid allocation and memory](grids_and_memory.md): what they
do, and how to determine them for a new setup.

## Testing the new setup

1. Launch the smallest resolution on one node, MPI-only, one repeat:
   ```bash
   ./launch_benchmark_suite.sh -c <cluster> -b <setup> -r <resolution> -n 1
   ```
2. Check the end of the run log (`run_<date>_<job id>.log`): it ends with the timer table and a
   `TOTAL` line. Check the run time against `TIME_LIMIT`.
3. Launch the largest numbers of nodes you plan to use, to check the grid allocation with many
   ranks (no "Increase ngridmax"), and the largest resolution on the smallest number of nodes, to
   check the memory.
4. Launch the full campaign with 3 repeats and look at the [inspect runs figure](inspect_runs.md).
