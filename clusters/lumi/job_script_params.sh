#!/bin/bash

CLUSTER_PARTITION=standard
MEM_LINE=""

# Large memory nodes are in the small partition
# Allocated by specifying memory
case "$NODE_TYPE" in
    largemem)
        CLUSTER_PARTITION=small
        MEM_LINE="#SBATCH --mem=480G"
        ;;
    hugemem)
        CLUSTER_PARTITION=small
        MEM_LINE="#SBATCH --mem=992G"
        ;;
esac

cat <<JOBSCRIPT > "$OUTPUT_FILE"
#!/bin/bash -l
#SBATCH --job-name=${JOB_NAME}
#SBATCH --account=${CLUSTER_ACCOUNT}
#SBATCH --partition=${CLUSTER_PARTITION}
#SBATCH --nodes=${NBNODES}
#SBATCH --ntasks-per-node=${NTASKS_PER_NODE}
#SBATCH --cpus-per-task=${CPUS_PER_TASK}
#SBATCH --threads-per-core=1
#SBATCH --exclusive
#SBATCH --hint=nomultithread
#SBATCH --time=${TIME_LIMIT}
#SBATCH --output=slurm_%j.out
#SBATCH --error=slurm_%j.err
${MEM_LINE}

export FI_CXI_RX_MATCH_MODE=hybrid

JOBSCRIPT
