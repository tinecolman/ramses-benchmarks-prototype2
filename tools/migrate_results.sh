#!/bin/bash
# Copy one setup folder of an old benchmark archive into a benchmark results folder of the
# new layout:
#   <results>/<run dirs>                      logs, namelists, job scripts, slurm output
#   <results>/builds/<exe>_<compile date>     one copy per build
#   <results>/builds/<exe>_<compile date>.txt build info from a log header
# The source is only read; the results folder must not exist yet.
#
# Usage:
#   bash tools/migrate_results.sh [-f] <source setup folder> <results folder>
#   -f: only the run dirs that use the full node (the largest cores<C> of the
#       folder names); partial-node runs are left out
# Example:
#   bash tools/migrate_results.sh -f \
#       ~/Dropbox/SPACE/DATA_ARCHIVE_OPENMP_DEV/meluxina/benchmark_openmp_2026-05-20_e9846974/sedov \
#       ~/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-05-20_e9846974_meluxina_sedov
#
# Builds: the old launcher recompiled at every launch, so a folder can hold
# several copies of the same build, differing only by the compile date that
# RAMSES writes into the binary. Executables of the same variant that are
# identical apart from that date are kept once (the earliest); the other
# compile dates are listed in its .txt, since the logs that ran them name them.
set -eu

FULL_NODES=false
if [[ "${1:-}" == "-f" ]]; then
  FULL_NODES=true
  shift
fi
if [[ $# -ne 2 ]]; then
  sed -n '2,16p' "$0"
  exit 1
fi
SRC=$(cd "$1" && pwd)
DST=$2
if [[ -e ${DST} ]]; then
  echo "ERROR: ${DST} exists already" >&2
  exit 1
fi

# run dirs to copy
RUNDIRS=$(cd ${SRC} && ls -d reso*_nodes*_cores*_mpi*_omp* )
if ${FULL_NODES}; then
  maxcores=$(echo "${RUNDIRS}" | sed -E 's/.*_cores([0-9]+)_.*/\1/' | sort -n | tail -1)
  RUNDIRS=$(echo "${RUNDIRS}" | grep "_cores${maxcores}_")
fi
echo "=== ${SRC} -> ${DST}"
echo "  $(echo "${RUNDIRS}" | wc -l) run dirs$(${FULL_NODES} && echo " (full nodes: ${maxcores} cores)")"

mkdir -p ${DST}/builds

# run dirs without executables
for d in ${RUNDIRS}; do
  rsync -a --exclude='benchmark_exe_*' ${SRC}/${d} ${DST}/
done

# compile date stored in a binary: mm/dd/yy-HH:MM:SS
# As a string, or (gfortran -flto) as immediates of movabs instructions: '06/18/25',
# '-18:47:1' and the last digit in a following byte move (DATE_SPLIT).
DATE_SPLIT='(\d\d/\d\d/\d\d)H.(-\d\d:\d\d:\d).{0,40}?\xc6\x05.{4}(\d)'
compile_date () {
  python3 -c '
import re, sys
data = open(sys.argv[1], "rb").read()
m = re.search(rb"\d\d/\d\d/\d\d-\d\d:\d\d:\d\d", data)
if m:
    print(m[0].decode())
else:
    m = re.search(sys.argv[2].encode(), data, re.S)
    if m:
        print((m[1] + m[2] + m[3]).decode())' "$1" "${DATE_SPLIT}"
}
# mm/dd/yy-HH:MM:SS -> 20yy-mm-dd_HHMMSS (sorts by date)
stamp () {
  echo "$1" | sed -E 's|(..)/(..)/(..)-(..):(..):(..)|20\3-\1-\2_\4\5\6|'
}
# checksum of a binary with its compile date and its GNU build-id (a hash that the
# linker computes over the whole binary, so it changes with the date) blanked out
build_sum () {
  python3 -c '
import hashlib, re, sys
data = open(sys.argv[1], "rb").read()
data = re.sub(rb"\d\d/\d\d/\d\d-\d\d:\d\d:\d\d", b"x"*17, data)
data = re.sub(sys.argv[2].encode(), lambda m: m[0][:m.start(1)-m.start()] + b"x"*8
              + m[0][m.end(1)-m.start():m.start(2)-m.start()] + b"x"*8
              + m[0][m.end(2)-m.start():-1] + b"x", data, count=1, flags=re.S)
data = re.sub(rb"(\x04\x00\x00\x00\x14\x00\x00\x00\x03\x00\x00\x00GNU\x00).{20}",
              lambda m: m.group(1) + b"x"*20, data, count=1, flags=re.S)
print(hashlib.md5(data).hexdigest())' "$1" "${DATE_SPLIT}"
}

# distinct executables of the copied run dirs: variant, compile date, path
TMP=$(mktemp)
trap 'rm -f ${TMP}' EXIT
for d in ${RUNDIRS}; do
  for exe in ${SRC}/${d}/benchmark_exe_*; do
    [[ -f ${exe} ]] || continue
    date=$(compile_date ${exe})
    echo "$(basename ${exe}) $(stamp ${date}) ${date} $(build_sum ${exe}) ${exe}"
  done
done | sort -u -k1,2 > ${TMP}

# one build per variant and checksum: the earliest compile date
for variant in $(cut -d' ' -f1 ${TMP} | sort -u); do
  for sum in $(awk -v v=${variant} '$1==v {print $4}' ${TMP} | sort -u); do
    group=$(awk -v v=${variant} -v s=${sum} '$1==v && $4==s' ${TMP} | sort -k2,2)
    read -r _ st date _ exe <<< "$(echo "${group}" | head -1)"
    name=${variant}_${st}
    cp -p ${exe} ${DST}/builds/${name}
    log=$(grep -l -m1 "compile date    = ${date}" ${SRC}/*/run_*.log | head -1 || true)
    {
      echo "executable: ${name}"
      echo "migrated from: ${SRC#${HOME}/} ($(date +%F))"
      echo "runs with this build: logs with 'compile date = ${date}'"
      others=$(echo "${group}" | tail -n +2 | cut -d' ' -f3)
      if [[ -n "${others}" ]]; then
        echo "identical builds (recompiled, differing only by the compile date in the binary),"
        echo "also used by the logs with these compile dates:"
        for o in ${others}; do echo "   ${o}"; done
      fi
      if [[ -n "${log}" ]]; then
        echo "######## RAMSES log header (${log#${SRC}/})"
        grep -E '^ (compile date|compile command|patch dir|remote repo|local branch|last commit) ' ${log}
      fi
    } > ${DST}/builds/${name}.txt
    echo "  builds/${name}$([[ -n "${others}" ]] && echo " (+ $(echo "${others}" | wc -w) identical)")"
  done
done

# compile dates named by copied logs without any executable left
known=$(cut -d' ' -f3 ${TMP} | sort -u)
for d in ${RUNDIRS}; do
  grep -h -m1 "compile date" ${SRC}/${d}/run_*.log 2>/dev/null | sed 's/.*= //' || true
done | sort -u | while read -r date; do
  if ! echo "${known}" | grep -qx "${date}"; then
    echo "  WARNING: no executable found for compile date ${date} (named in the logs)"
  fi
done
