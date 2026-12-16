#!/bin/bash
# Copy benchmark_openmp_2026-10-14_f5b7b39b (leonardo, lumi, marenostrum) from
# DATA_ARCHIVE_OPENMP_DEV into the new layout in BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0:
#   benchmark_openmp_2026-10-14_f5b7b39b_<cluster>_<setup>/<run dirs>
#   benchmark_openmp_2026-10-14_f5b7b39b_<cluster>_<setup>/builds/<exe>_<compile date>{,.txt}
# (one benchmark results folder per version x cluster x setup)
# The source is only read.
set -eu

SRC=$HOME/Dropbox/SPACE/DATA_ARCHIVE_OPENMP_DEV
DST=$HOME/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0
NAME=benchmark_openmp_2026-10-14_f5b7b39b

for cluster in leonardo lumi marenostrum; do
  for setup in cosmo galaxy sedov; do
    src=${SRC}/${cluster}/${NAME}/${setup}
    dst=${DST}/${NAME}_${cluster}_${setup}
    echo "=== ${cluster} ${setup}"
    mkdir -p ${dst}/builds

    # run dirs without executables
    rsync -a --exclude='benchmark_exe_*' ${src}/ ${dst}/

    # one copy per distinct executable, named after the compile date stored in the binary
    find ${src} -name 'benchmark_exe_*' -type f -exec md5sum {} + | sort -u -k1,1 |
    while read -r sum exe; do
      date=$(strings ${exe} | grep -m1 -oE '[0-9]{2}/[0-9]{2}/[0-9]{2}-[0-9]{2}:[0-9]{2}:[0-9]{2}')
      # mm/dd/yy-HH:MM:SS -> 20yy-mm-dd_HHMMSS
      stamp=$(echo ${date} | sed -E 's|(..)/(..)/(..)-(..):(..):(..)|20\3-\1-\2_\4\5\6|')
      name=$(basename ${exe})_${stamp}
      cp -p ${exe} ${dst}/builds/${name}

      # build info from the header of a log that ran this build
      log=$(grep -l -m1 "compile date    = ${date}" ${src}/*/run_*.log | head -1 || true)
      {
        echo "executable: ${name}"
        echo "migrated from: DATA_ARCHIVE_OPENMP_DEV/${cluster}/${NAME}/${setup} ($(date +%F))"
        if [ -n "${log}" ]; then
          echo "runs with this build: logs with 'compile date = ${date}'"
          echo "######## RAMSES log header (${log#${src}/})"
          grep -E '^ (compile date|compile command|patch dir|remote repo|local branch|last commit) ' ${log}
        else
          echo "compile date: ${date} (no log found with this compile date)"
        fi
      } > ${dst}/builds/${name}.txt
      echo "  builds/${name}"
    done
  done
done
