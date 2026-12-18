# name of the cluster in the figures and the results pages
CLUSTER_LABEL="MeluXina"
CLUSTER_SCRATCH=$HOME/myruns
CLUSTER_CORES_PER_NODE=128

COMPILER_FLAVOR=GNU
RUN_COMMAND=srun
MPIF90="mpif90 -march=native -flto -fwhole-program"