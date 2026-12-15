TEST_TIME=00:20:00
# memory estimate per MPI rank (see launch_tools/memory_tools.sh), fitted on the LUMI runs
# of the openmp branch of 2026-10/11: per allocated grid (kB), per allocated
# particle (bytes), fixed per rank (GB), per rank in the run (kB)
MEM_PER_GRID_KB=1.31
MEM_PER_PARTICLE_B=74
MEM_PER_RANK_GB=0.27
MEM_PER_RANK_IN_RUN_KB=25
# per-rank npartmax of the highres runs (see set_npartmax_by_ranks in
# launch_tools/ngridmax_tools.sh): "minimum number of MPI ranks:npartmax".
# 1.5 x the particles of the busiest rank at the initial placement, for all
# runs with at least that many ranks (tools/init_particle_peak.py on
# ICs_highres/ic_part, galaxy 1 only: galaxy 2 is outside the box), except 1
# rank (22000000 as before, 16.0M needed).
#    ranks       1     2     3     4    24    64   128   512  2048
#    peak [M] 16.0   8.0   5.9   4.0   1.8   1.7   1.6   1.5   1.3
NPARTMAX_BY_RANKS_highres=("1:22000000" "2:12000000" "3:9000000" "4:6000000" "24:2800000" "64:2600000" "128:2400000" "512:2200000" "2048:2100000")
