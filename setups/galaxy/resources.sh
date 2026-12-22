TIME_LIMIT=00:20:00
# memory estimate per MPI rank (see launch_tools/memory_tools.sh), fitted on the LUMI runs
# of the openmp branch of 2026-10/11: per allocated grid (kB), per allocated
# particle (bytes), fixed per rank (GB), per rank in the run (kB)
MEM_PER_GRID_KB=1.31
MEM_PER_PARTICLE_B=74
MEM_PER_RANK_GB=0.27
MEM_PER_RANK_IN_RUN_KB=25
# per-rank npartmax of the highres runs (see set_alloc_by_ranks in
# launch_tools/ngridmax_tools.sh): "minimum number of MPI ranks:npartmax".
# 1.5 x the particles of the busiest rank at the initial placement, for all
# runs with at least that many ranks (tools/init_particle_peak.py on
# ICs_highres/ic_part, galaxy 1 only: galaxy 2 is outside the box), except 1
# rank (22000000 as before, 16.0M needed).
#    ranks       1     2     3     4    24    64   128   512  2048
#    peak [M] 16.0   8.0   5.9   4.0   1.8   1.7   1.6   1.5   1.3
NPARTMAX_BY_RANKS_highres=("1:22000000" "2:12000000" "3:9000000" "4:6000000" "24:2800000" "64:2600000" "128:2400000" "512:2200000" "2048:2100000")
# per-rank ngridmax of the highres runs from 1024 ranks (fewer ranks: ngridtot of
# the namelist). The ranks owning the galaxy centre need many grids while the
# initial grid is built. dev2024-10 stopped with "Increase ngridmax" with
# ngridtot=110M at 1024, 2048 and 4096 ranks (LUMI, 2026-12) and ran with 180M
# (MeluXina, 2026-07); SPACE-v1.0 ran with 110M up to 4096 ranks and needed 150M
# at 8192. 8192 ranks failed with 180M (22k per rank) in dev2024-10: the
# per-rank value is not lowered further.
#    ranks          1024    2048   4096   8192
#    ngridtot [M]    184     184    184    369
NGRIDMAX_BY_RANKS_highres=("1024:180000" "2048:90000" "4096:45000")
