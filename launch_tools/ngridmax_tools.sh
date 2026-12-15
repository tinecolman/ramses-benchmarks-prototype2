#!/bin/bash
#######################################################################
#
# Per-rank allocation of grids and particles, used by
# launch_benchmark_suite.sh (sourced from it, after the scaling_config.sh
# of the setup, whose values of the parameters below are kept).
#
#######################################################################

# defaults, used for the parameters not set in scaling_config.sh
ALLOC_GHOST_COEF=${ALLOC_GHOST_COEF:-}   # empty: no adaptation
ALLOC_OCCUPANCY=${ALLOC_OCCUPANCY:-0.7}
ALLOC_TARGET=${ALLOC_TARGET:-0.8}

# RAMSES divides ngridtot (nparttot) of the namelist over the MPI ranks.
# With many ranks, the ghost zones around the domain of each rank take up a
# growing fraction of the allocated grids, until the run fails with
# "Increase ngridmax". For setups that set ALLOC_GHOST_COEF in their
# scaling_config.sh, ngridtot is replaced by a per-rank ngridmax that leaves
# room for the ghost zones, when ngridtot/nranks is too small:
#    own      = ALLOC_OCCUPANCY * ngridtot / nranks   (grids owned per rank)
#    need     = own * (1 + ALLOC_GHOST_COEF * own^(-1/3))
#    ngridmax = need / ALLOC_TARGET
# The same is done for nparttot. ALLOC_GHOST_COEF=12 fits the unigrid cosmo
# and sedov runs. AMR setups have more complex domains and load imbalance,
# so the coefficient would have to be determined for each of them.

# Per-rank allocation for a total over all ranks, or nothing if the total
# divided over the ranks is large enough
per_rank_ngridmax () {
   local total=$1
   local nranks=$2
   awk -v total=$total -v nranks=$nranks -v occupancy=$ALLOC_OCCUPANCY \
       -v coef=$ALLOC_GHOST_COEF -v target=$ALLOC_TARGET 'BEGIN {
      base = total/nranks
      own = occupancy*base
      need = own*(1 + coef*own^(-1./3.))
      if (need/target > base) printf "%d\n", need/target + 0.5
   }'
}

# Replace ngridtot (nparttot) in the namelist by ngridmax (npartmax) if needed
adapt_ngridmax () {
   local namelist=$1
   local nranks=$2
   if [[ -z "$ALLOC_GHOST_COEF" ]]; then
      return
   fi
   local total_name per_rank_name total per_rank
   for total_name in ngridtot nparttot; do
      per_rank_name=${total_name/tot/max}
      # skip if the namelist sets the per-rank value itself
      if grep -qi "^\s*${per_rank_name}\s*=" $namelist; then
         continue
      fi
      # value without trailing comment, e.g. "ngridtot=220000000 !comment"
      total=$(grep -i "^\s*${total_name}\s*=" $namelist | sed 's/!.*//' | cut -d'=' -f2 | tr -d ' ')
      if [[ -z "$total" ]]; then
         continue
      fi
      per_rank=$(per_rank_ngridmax $total $nranks)
      if [[ -n "$per_rank" ]]; then
         sed -i "s/^\(\s*\)${total_name}\s*=.*/\1${per_rank_name}=${per_rank} ! instead of ${total_name}=${total} for ${nranks} MPI ranks/I" $namelist
         log "   ${total_name}=${total} replaced by ${per_rank_name}=${per_rank} for ${nranks} MPI ranks"
      fi
   done
}

# Per-rank allocation (npartmax, ngridmax) from tables of the setup, for setups
# whose particles and refinement are concentrated in a small region (galaxy).
#
# npartmax: RAMSES places the particles of the initial conditions on the rank
# that owns their position, before the first load balancing, with equal-volume
# domains (equal Hilbert key ranges). The rank owning the centre of a galaxy
# then holds a large part of its particles, and npartmax has to fit that rank:
# much more than nparttot/nranks, but much less with many ranks than with a
# few. A single npartmax in the namelist has to fit the run with the fewest
# ranks, and wastes memory in the runs with many. tools/init_particle_peak.py
# computes the particles of the busiest rank at the initial placement.
#
# ngridmax: likewise, the ranks owning the refined centre of the galaxy need
# many more grids than ngridtot/nranks while the initial grid is built, which
# makes runs with many ranks stop with "Increase ngridmax".
#
# The tables of resolution <reso> are set in scaling_config.sh as
#    NPARTMAX_BY_RANKS_<reso>=("1:22000000" "4:6000000" "128:2400000")
#    NGRIDMAX_BY_RANKS_<reso>=("1024:180000" "2048:90000")
# entries "minimum number of ranks:value", by increasing number of ranks. The
# last entry with at most the number of ranks of the run is used, and replaces
# npartmax or nparttot (ngridmax or ngridtot) of the namelist. Without a table,
# or for fewer ranks than its first entry, the namelist is kept.

# Value of the table $1 (name of the array) for $2 ranks (empty if none)
value_by_ranks () {
   local table="$1[@]"
   local nranks=$2
   local entry value=""
   for entry in "${!table}"; do
      if (( nranks >= ${entry%%:*} )); then
         value=${entry##*:}
      fi
   done
   echo "$value"
}

# Replace npartmax (nparttot) and ngridmax (ngridtot) of namelist $1 for
# resolution $2 and $3 MPI ranks by the values of the tables of the setup
set_alloc_by_ranks () {
   local namelist=$1
   local reso=$2
   local nranks=$3
   if [[ ! "$reso" =~ ^[A-Za-z0-9_]+$ ]]; then
      return
   fi
   local param total table value
   for param in npartmax ngridmax; do
      total=${param/max/tot}
      table="${param^^}_BY_RANKS_${reso}"
      value=$(value_by_ranks $table $nranks)
      if [[ -z "$value" ]]; then
         continue
      fi
      if ! grep -qiE "^\s*(${param}|${total})\s*=" $namelist; then
         log "WARNING: no ${param} or ${total} in $(basename $namelist), ${table} not applied"
         continue
      fi
      sed -i -E "s/^(\s*)(${param}|${total})\s*=.*/\1${param}=${value} ! for ${nranks} MPI ranks (${table} of scaling_config.sh)/I" $namelist
      log "   ${param}=${value} for ${nranks} MPI ranks"
   done
}
