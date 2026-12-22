#!/bin/bash

# cluster specific settings
CLUSTER_PARTITION=Cascade

cat <<JOBSCRIPT > "$OUTPUT_FILE"
#!/bin/bash -l
#SBATCH --job-name=${JOB_NAME}
##SBATCH --account=${CLUSTER_ACCOUNT}
#SBATCH --partition=${CLUSTER_PARTITION}
#SBATCH --nodes=${NBNODES}
#SBATCH --ntasks-per-node=${NTASKS_PER_NODE}
#SBATCH --cpus-per-task=${CPUS_PER_TASK}
#SBATCH --exclusive
#SBATCH --time=${TIME_LIMIT}
#SBATCH --output=slurm_%j.out
#SBATCH --error=slurm_%j.err

JOBSCRIPT
