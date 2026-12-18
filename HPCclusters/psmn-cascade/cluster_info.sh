# name of the cluster in the figures and the results pages
CLUSTER_LABEL="PSMN Cascade"
CLUSTER_SCRATCH=/scratch/Cral/$USER
CLUSTER_CORES_PER_NODE=96

COMPILER_FLAVOR=GNU
# NUMPROCS is filled in later
RUN_COMMAND="mpirun -np \${NUMPROCS}"
MPIF90="mpif90"