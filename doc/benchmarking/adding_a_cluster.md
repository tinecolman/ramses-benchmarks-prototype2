[Home](../../README.md) › [Benchmarking](README.md) › Adding a new compute cluster

# Adding a new compute cluster

Each cluster is defined by a folder in `clusters/`. The folder name is the name used with
`-c` and in the name of the results folders, so keep it short and use lower case, e.g. `lumi`. It should not contain `_`.
Currently, only clusters with the Slurm job scheduler are supported.

A cluster folder contains:
- `description.md`: information on how to use the cluster.
- `info.sh`: a set of variables that describe the configuration of the cluster: scratch path, cores per node, compiler, run command, node types.
- `modules.sh`: commands to load the modules, used to compile and to run RAMSES.
- `job_script_params.sh`: template of the `#SBATCH` block of the job scripts.
- `openmp.sh`: (only for OpenMP runs) OpenMP environment setting for the job scripts.
- `bad_nodes.txt`: (optional) Nodes to keep out of the jobs.

Below we provide more details for each of these files. For examples, look at the existing clusters in this repository. The easiest way to start is to copy the folder of a similar cluster and adapt it. For example LUMI (AMD, Cray compiler), Leonardo (Intel) or MeluXina (AMD, GNU).

After adding the new cluster, test it in a variety of configurations.


## description.md

Information for future users of the cluster, with the sections:

- **Info:** where the machine is hosted, links to its documentation and the support contact.
- **Characteristics:** number of nodes, CPU, cores and memory per node, cache and network.
- **Access:** how to apply for time, create an account and log in.
- **Usage:** how to get RAMSES, compile it, submit a job and check the time left.

Add a link to it in the cluster list in the file [`doc/benchmarking/clusters.md`](clusters.md).


## info.sh

This file contains bash variables describing the cluster, which are needed to configure the benchmark jobs. It is read by the launcher after the project account has been
chosen (so `CLUSTER_ACCOUNT` can be used in the paths). Example for LUMI:

```bash
CLUSTER_LABEL="LUMI"
CLUSTER_SCRATCH=/scratch/${CLUSTER_ACCOUNT}
CLUSTER_CORES_PER_NODE=128

COMPILER_FLAVOR=CRAY
RUN_COMMAND="srun --cpu-bind=verbose"
MPIF90="ftn"

NODE_TYPES=(standard largemem hugemem)
NODE_MEMORY_GB=(224 480 992)
NODE_MAX_NODES=(0 4 4)
MPI_MEMORY_PER_PROCESS_GB=0
```

| Variable | Meaning |
|---|---|
| `CLUSTER_LABEL` | Name of the cluster in the figures and the results pages, e.g. `"MareNostrum 5"`. Without it, the folder name is used. |
| `CLUSTER_SCRATCH` | Folder where the results folders are written and the jobs run. Usually the scratch file system. |
| `CLUSTER_CORES_PER_NODE` | Number of physical cores per node (without hyperthreads). Used for determining how many MPI ranks and OpenMP threads to use. |
| `COMPILER_FLAVOR` | Compiler family, passed to the RAMSES Makefile as `COMPILER=`, which sets the compiler flags: `GNU`, `INTEL` (ifort), `INTELX` (ifx) or `CRAY`. |
| `MPIF90` | Compiler command, passed to the Makefile as `MPIF90=`. It can include flags, e.g. `"mpiifort -march=native"`. |
| `RUN_COMMAND` | Parallel launcher in the job script, e.g. `srun` or `mpirun`. Adding `--cpu-bind=verbose` to `srun` writes the binding of every process to `slurm_<job id>.err`. Serial and OpenMP-only runs are started without it. |
| **Memory settings** | **(optional)** |
| `NODE_TYPES` | (optional) Names of the node types with different memory, smallest memory first. The chosen name is available as `NODE_TYPE` in `job_script_params.sh`. |
| `NODE_MEMORY_GB` | Usable memory per node of each node type (GiB), as given by Slurm: `sinfo -o "%m"` (MiB) / 1024. |
| `NODE_MAX_NODES` | Maximum number of nodes per job for each node type (0: no limit). |
| `MPI_MEMORY_PER_PROCESS_GB` | Memory used by the MPI library per process (GB), added to the memory estimate of the setup. |

The memory setting are used to choose, for every configuration, the node types with enough memory
(see [What the launcher does](launch_script_details.md#6-memory-and-node-type)). Without them,
all jobs use the nodes requested by `job_script_params.sh`.

The launcher also passes `MACHINE=<cluster>` to the Makefile, which selects the cluster-specific
options in `bin/clusters.mk` of RAMSES, if the cluster is listed there. The variables of `info.sh` are passed on the make command line, so they take precedence over
those of `clusters.mk`. This allows using old versions of RAMSES for which `clusters.mk` does not exist. When adding a new cluster, we encourage to create a pull request to the RAMSES repository to update `clusters.mk`.

## modules.sh

This file lists the commands that load the compiler, the MPI library and any other module needed. They are
copied into the compile job and into every job script, so the code runs with the environment it
was compiled with. For example, on MeluXina:

```bash
module load GCC/13.3.0
module load OpenMPI/5.0.3-GCC-13.3.0
```

Start with `module purge` if the default environment of the cluster could conflict. The loaded
modules are recorded with every build (`builds/<exe>.env`).

Currently, these provide a working combination but maybe not the most performant one. They should be updated when the software stack of the cluster evolves.

## job_script_params.sh

A bash script that writes the start of the job script to `$OUTPUT_FILE`. The first part can set
variables that depend on the job, for example the partition or the QoS. The second part writes the
`#SBATCH` block with a Here document (`cat <<JOBSCRIPT > "$OUTPUT_FILE"` ... `JOBSCRIPT`): the
lines in between are copied to the file, with the `${...}` variables filled in. Example for
Leonardo, where jobs on more than 16 nodes need another QoS:

```bash
#!/bin/bash

CLUSTER_PARTITION=dcgp_usr_prod
CLUSTER_QOS=normal
if [[ $NBNODES -gt 16 ]]; then
    CLUSTER_QOS=dcgp_qos_bprod
fi

cat <<JOBSCRIPT > "$OUTPUT_FILE"
#!/bin/bash -l
#SBATCH --job-name=${JOB_NAME}
#SBATCH --account=${CLUSTER_ACCOUNT}
#SBATCH --partition=${CLUSTER_PARTITION}
#SBATCH --qos=${CLUSTER_QOS}
#SBATCH --nodes=${NBNODES}
#SBATCH --ntasks-per-node=${NTASKS_PER_NODE}
#SBATCH --cpus-per-task=${CPUS_PER_TASK}
#SBATCH --threads-per-core=1
#SBATCH --exclusive
#SBATCH --time=${TEST_TIME}
#SBATCH --output=slurm_%j.out
#SBATCH --error=slurm_%j.err

JOBSCRIPT
```

The following variables are set automatically by the launcher:

| Variable | Meaning |
|---|---|
| `JOB_NAME` | The setup name (`compile` for the compile job). |
| `CLUSTER_ACCOUNT` | The project account (`-a`). |
| `NBNODES` | Number of nodes. |
| `NTASKS_PER_NODE` | MPI processes per node (1 for serial and OpenMP-only runs). |
| `CPUS_PER_TASK` | OpenMP threads per process (1 without OpenMP). |
| `TEST_TIME` | Time limit, from `scaling_config.sh` of the setup. |
| `NODE_TYPE` | Node type chosen for the memory, if `NODE_TYPES` is set (see the LUMI file, which selects the partition and `--mem` from it). |

Points to watch:

- The job script must start with `#!/bin/bash -l` on the first line: no empty line before it.
- Keep `--output=slurm_%j.out` and `--error=slurm_%j.err`: these names are expected in the run
  directories.
- Use `--exclusive`, so that no other job shares the nodes, also for runs on partial nodes.
- `--threads-per-core=1` (or `--hint=nomultithread`) keeps one process or thread per physical core.
- Environment variables needed by every run (e.g. network settings) can be exported in the Here
  document, after the `#SBATCH` lines. Write `\$` for variables that must be evaluated when the job
  runs, not when the script is written.

The launcher adds the rest of the job script: OpenMP settings, modules, log header, run command and Slurm accounting.

## openmp.sh

The OpenMP environment, appended to the job scripts of runs with threads (`-m` > 0). Also a Here
document, appended to the file started by `job_script_params.sh` (with `>>`). Example from LUMI and Leonardo:

```bash
#!/bin/bash

cat <<JOBSCRIPT >> "$OUTPUT_FILE"

export SRUN_CPUS_PER_TASK=\${SLURM_CPUS_PER_TASK}
export OMP_NUM_THREADS=\${SLURM_CPUS_PER_TASK}
export OMP_PLACES=cores
export OMP_PROC_BIND=close
export OMP_STACKSIZE=2048M

JOBSCRIPT
```

`OMP_PLACES=cores` and `OMP_PROC_BIND=close` keep the threads of a process on neighbouring cores,
in the same NUMA domain where possible. `OMP_DISPLAY_AFFINITY=TRUE` prints the binding of every
thread in the run log, useful to check a new cluster. Without this file, OpenMP runs cannot be
launched on the cluster.

## bad_nodes.txt

Nodes to exclude from all jobs (`sbatch --exclude`). One node per line: name, date found and
reason. Lines starting with `#` and empty lines are ignored; comment a node out to use it again.

Example:
```
# Nodes kept out of the benchmark jobs on LUMI (sbatch --exclude).
nid002654   2026-10-20   in all 7 sedov 512 runs that were 1.31-1.68x slower, and in no normal run
```

See [How to deal with outliers](../analysis/inspect_runs.md#how-to-deal-with-outliers) for how to
find bad nodes.


## Testing the new cluster

1. Launch a small setup on one node, MPI-only, one repeat:
   ```bash
   ./launch_benchmark_suite.sh -c <cluster> -b sedov -r 256 -n 1
   ```
   This checks the modules, the compilation and the job script. If the compilation fails, the
   launcher prints the end of the build log (`builds/<exe>.make.log`).
2. Check the run log (`run_<date>_<job id>.log`, it ends with the timer table and a `TOTAL` line)
   and the process binding in `slurm_<job id>.err`.
3. For OpenMP, launch a hybrid configuration (e.g. `-m 4`) and check the thread binding.
4. Launch a few nodes with 3 repeats and look at the [inspect runs figure](../analysis/inspect_runs.md):
   the spread between repeats should be a few percent.
