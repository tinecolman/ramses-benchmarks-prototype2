[Home](../../README.md) › [Benchmarking](README.md) › Grid allocation and memory

# Grid allocation and memory

RAMSES preallocates its grids and particles: every MPI rank reserves `ngridmax` grids and
`npartmax` particles at the start. Too few and the run stops with "Increase ngridmax"
("Increase npartmax"); too many and it needs more memory than the node has. A benchmark runs the
same namelist on 1 to hundreds of nodes, so a single value rarely fits all of them. The launcher
therefore adapts the allocation of every run, estimates the memory it needs and picks a node type
with enough of it.

1. [Grid allocation](#grid-allocation): uniform grids, `ALLOC_GHOST_COEF`
2. [Tables per number of ranks](#tables-per-number-of-ranks): concentrated particles and refinement
3. [Memory estimate](#memory-estimate): `MEM_*` constants
4. [Node types](#node-types): standard and large-memory nodes
5. [When a run fails](#when-a-run-fails)

The parameters of the setup are set in `setups/<setup>/scaling_config.sh`, those of the cluster in
`clusters/<cluster>/info.sh`. All of them are optional: without them, the namelist is used as it is
and all jobs use the nodes requested by `job_script_params.sh` of the cluster. The code is in
`launch_tools/ngridmax_tools.sh` and `launch_tools/memory_tools.sh`.

Every change the launcher makes to a namelist is marked with a comment on the changed line, in the
namelist of the run directory, and printed at launch.

## Grid allocation

In the namelist, set `ngridtot` (and `nparttot`), the total over all MPI ranks, rather than
`ngridmax`. RAMSES divides it over the ranks. With many ranks, the ghost zones around each rank's
domain take up a growing part of its grids, until the run stops with "Increase ngridmax".

For setups that set `ALLOC_GHOST_COEF` in `scaling_config.sh`, the launcher replaces `ngridtot` by a
larger per-rank `ngridmax` when `ngridtot`/ranks is too small:

```
own      = ALLOC_OCCUPANCY × ngridtot / ranks         grids owned per rank
need     = own × (1 + ALLOC_GHOST_COEF × own^(-1/3))   plus the ghost zones
ngridmax = need / ALLOC_TARGET
```

The same is done for `nparttot`.

| Variable | Default | Meaning |
|---|---|---|
| `ALLOC_GHOST_COEF` | none: no adaptation | Size of the ghost zones relative to the surface of the domain of a rank. `12` fits the uniform-grid sedov and cosmo setups. AMR setups have more complex domains and load imbalance; leave it out unless it has been determined for the setup. |
| `ALLOC_OCCUPANCY` | 0.7 | Fraction of `ngridtot` actually used by the mesh. |
| `ALLOC_TARGET` | 0.8 | Fraction of `ngridmax` that may be filled. |

A namelist that sets `ngridmax` (`npartmax`) itself is used as it is, whatever the number of ranks.

The [grids in use](../analysis/grids_in_use.md) figure shows how many grids the runs actually
used, to check these values.

## Tables per number of ranks

In setups whose particles and refinement are concentrated in a small region, such as the galaxy,
the allocation per rank cannot be derived from the total:

- **Particles.** RAMSES places the particles of the initial conditions on the rank that owns their
  position, before the first load balancing, with equal-volume domains. The rank owning the centre
  of the galaxy then holds a large part of the particles, so `npartmax` has to be much larger than
  `nparttot`/ranks. That rank holds much less with many ranks than with a few, so a single
  `npartmax` that works for the runs with the fewest ranks wastes memory in the runs with many (and
  can make them need large-memory nodes).
- **Grids.** Likewise, the ranks owning the refined centre need many more grids than
  `ngridtot`/ranks while the initial grid is built, and runs with many ranks stop with "Increase
  ngridmax".

Tables in `scaling_config.sh` set `npartmax` and `ngridmax` per number of MPI ranks instead, one pair
per resolution `<reso>`, with entries "minimum number of ranks:value":

```bash
NPARTMAX_BY_RANKS_highres=("1:22000000" "4:6000000" "128:2400000")
NGRIDMAX_BY_RANKS_highres=("1024:180000" "2048:90000")
```

The last entry with at most the number of ranks of the run replaces `npartmax` or `nparttot`
(`ngridmax` or `ngridtot`) of the namelist. For fewer ranks than the first entry, the namelist is
kept. The tables are applied after the `ALLOC_GHOST_COEF` adaptation, so their values take
precedence.

To fill the tables:
- **Particles:** `tools/init_particle_peak.py` computes the particles of the busiest rank at the
  initial placement for every number of ranks, from the initial conditions. Add a margin (1.5 for
  the galaxy setup).
- **Grids:** from runs that failed and runs that completed.

## Memory estimate

With the `MEM_*` constants of the setup, the launcher estimates the memory per node of every
configuration. The memory per rank is

```
  MEM_PER_GRID_KB × grids + MEM_PER_PARTICLE_B × particles + MEM_PER_RANK_GB
+ MEM_PER_RANK_IN_RUN_KB × number of ranks in the run
+ MPI_MEMORY_PER_PROCESS_GB
```

with the grids and particles allocated per rank in the namelist of the run directory (`ngridmax`,
or `ngridtot` divided over the ranks), so after the adaptations above. The memory per node is that
times the ranks per node, times a safety factor of 1.1.

| Variable | Set in | Meaning |
|---|---|---|
| `MEM_PER_GRID_KB` | `scaling_config.sh` | Memory per allocated grid (kB). |
| `MEM_PER_PARTICLE_B` | `scaling_config.sh` | Memory per allocated particle (bytes). |
| `MEM_PER_RANK_GB` | `scaling_config.sh` | Fixed memory per MPI rank (GB). Without it, no estimate is made. |
| `MEM_PER_RANK_IN_RUN_KB` | `scaling_config.sh` | Memory per rank that grows with the total number of ranks in the run (kB per rank), e.g. communication buffers. |
| `MPI_MEMORY_PER_PROCESS_GB` | `info.sh` | Memory used by the MPI library per process (GB). |

Example, the uniform-grid sedov setup:

```bash
MEM_PER_GRID_KB=0.87
MEM_PER_PARTICLE_B=0
MEM_PER_RANK_GB=0.18
MEM_PER_RANK_IN_RUN_KB=12
```

The constants of a setup are fitted on the memory measured in its runs: the `MaxRSS` of the Slurm
accounting at the end of `slurm_<job id>.out`, for several resolutions and numbers of ranks. The
[memory](../analysis/memory.md) figure shows the measured memory per node.

## Node types

Clusters with nodes of different memory list them in `info.sh`, smallest memory first. Example for
LUMI:

```bash
NODE_TYPES=(standard largemem hugemem)
NODE_MEMORY_GB=(224 480 992)
NODE_MAX_NODES=(0 4 4)
MPI_MEMORY_PER_PROCESS_GB=0
```

| Variable | Meaning |
|---|---|
| `NODE_TYPES` | Names of the node types, smallest memory first. |
| `NODE_MEMORY_GB` | Usable memory per node of each node type (GiB), as given by Slurm: `sinfo -o "%m"` (MiB) / 1024. |
| `NODE_MAX_NODES` | Maximum number of nodes per job for each node type (0: no limit). |

For every configuration, the launcher selects the first node type with enough memory for the
estimate that allows the number of nodes of the run. The chosen name is available as `NODE_TYPE` in
`job_script_params.sh` of the cluster, which turns it into the partition or the `--mem` of the job
(see the LUMI file). A configuration that fits on no node type is skipped with a warning.

Without node types, or for setups without memory estimate, all jobs use the first node type (or
just the nodes requested by `job_script_params.sh`).

## When a run fails

[check_completion.py](validation.md#completion) finds the runs that stopped, with the reason:

- **"Increase ngridmax" or "Increase npartmax"**: one rank needed more than it had. Increase
  `ngridtot`/`nparttot` of the namelist, or recalibrate `ALLOC_GHOST_COEF` or the tables of the
  setup.
- **Out of memory** (`oom_kill` in `slurm_<job id>.err`): the ranks of a node needed more memory
  than the node has, typically while reading the initial conditions. Decrease
  `ngridtot`/`nparttot` if possible, or set the memory constants of the setup and the node types of
  the cluster so that the run goes to large-memory nodes. If the estimate was too low, refit the
  constants.
