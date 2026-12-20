#!/bin/bash
# Recreate the sandbox to test launch_benchmark_suite.sh without a cluster:
# fake Slurm commands, a fake RAMSES git repository, and copies of the cluster
# settings whose scratch points into the sandbox.
#   bash tools/setup_sandbox.sh [<benchmark repo> [<sandbox folder>]]
# (defaults: this repo, ${TMPDIR:-/tmp}/ramses_sandbox). Then test with, e.g.:
#   S=/tmp/ramses_sandbox/launchtest; cd $S/repo
#   HOME=$S/home PATH=$S/bin2:$S/bin:$PATH ./launch_benchmark_suite.sh -c lumi -b sedov \
#       -a ehpc414 -s $S/home/ramses_tine_github -r 256 -n 1 -m 0
# bin2 makes sleep return at once; put binseq first in PATH to step sacct through the
# job states listed in <sandbox folder>/sacct_states (NONE: not known yet).
# The benchmark folders are written to $S/fakegpfs.
set -e
P=${1:-$(cd "$(dirname "$0")/.." && pwd)}
SP=${2:-${TMPDIR:-/tmp}/ramses_sandbox}
mkdir -p $SP
SP=$(cd $SP && pwd)
S=$SP/launchtest
rm -rf $S; mkdir -p $S/bin $S/bin2 $S/binseq $S/home/ramses_tine_github/bin $S/repo $S/fakegpfs

# copy of the benchmark scripts (refreshed before every test)
cp $P/*.sh $S/repo/
cp -r $P/launch_tools $S/repo/
# only the small sedov setup: setups/ holds 38 GB of initial conditions
mkdir -p $S/repo/setups && cp -r $P/setups/sedov $S/repo/setups/
cp -r $P/HPCclusters $S/repo/
for c in marenostrum lumi leonardo; do
   sed -i "s#^CLUSTER_SCRATCH=.*#CLUSTER_SCRATCH=$S/fakegpfs#" $S/repo/HPCclusters/$c/cluster_info.sh
done

# fake RAMSES repository: HEAD~1 has a Makefile whose OpenMP builds fail, HEAD a working one
cd $S/home/ramses_tine_github && git init -q
cat > bin/Makefile <<'EOF'
all:
	@echo "building $(EXEC)"; if [ "$(OPENMP)" = 1 ]; then echo "error: undefined reference to omp_get_thread_num"; exit 2; fi; printf '#!/bin/bash\necho "RAMSES $(EXEC) ran with $$1"\n' > $(EXEC)3d; chmod +x $(EXEC)3d
clean:
	@true
EOF
git add . && git -c user.email=a@b -c user.name=t commit -qm "failing openmp"
cat > bin/Makefile <<'EOF'
all:
	@echo "building $(EXEC)"; printf '#!/bin/bash\necho "RAMSES $(EXEC) ran with $$1"\n' > $(EXEC)3d; chmod +x $(EXEC)3d
clean:
	@true
EOF
git -c user.email=a@b -c user.name=t commit -qam "working"

# fake sbatch: runs the script at once in --chdir, output to slurm_4242.out/.err
cat > $S/bin/sbatch <<EOF
#!/bin/bash
dir=\$PWD; script=""
for a in "\$@"; do case \$a in --chdir=*) dir=\${a#--chdir=} ;; *) script=\$a ;; esac; done
( cd "\$dir" && SLURM_JOBID=4242 bash "\$script" > slurm_4242.out 2> slurm_4242.err ); echo \$? > $SP/last_status
echo "Submitted batch job 4242"
EOF
# fake sacct: accounting table for job.sh, job state (from the exit status) for the launcher
cat > $S/bin/sacct <<EOF
#!/bin/bash
if [[ "\$*" == *JobName* ]]; then
cat <<'TABLE'
JobID           JobName    Elapsed      State ExitCode     MaxRSS ConsumedEnergy 
------------ ---------- ---------- ---------- -------- ---------- -------------- 
4242              sedov   00:03:12    RUNNING      0:0                    1.21M 
4242.batch        batch   00:03:12    RUNNING      0:0     12344K         1.21M 
4242.0     benchmark_e+   00:03:05  COMPLETED      0:0   2102384K         1.19M 
TABLE
else
[ "\$(cat $SP/last_status)" = 0 ] && echo "4242 COMPLETED" || echo "4242 FAILED"
fi
EOF
# fake sacct stepping through the states listed in sacct_states (NONE: unknown yet)
cat > $S/binseq/sacct <<EOF
#!/bin/bash
n=\$(cat $SP/sacct_count 2>/dev/null || echo 0); echo \$((n+1)) > $SP/sacct_count
states=(\$(cat $SP/sacct_states)); s=\${states[\$n]:-\${states[-1]}}
[ "\$s" = NONE ] || echo "4242 \$s"
EOF
cat > $S/bin/sacctmgr <<EOF
#!/bin/bash
echo "   Account"; echo "----------"; cat $SP/projects 2>/dev/null
EOF
echo ehpc414 > $SP/projects
printf '#!/bin/bash\n' > $S/bin/squeue
printf '#!/bin/bash\necho "fake mpif90 1.0"\n' > $S/bin/mpif90
printf '#!/bin/bash\nwhile [[ $1 == -* ]]; do shift; done\n"$@"\n' > $S/bin/srun
printf '#!/bin/bash\ntrue\n' > $S/bin2/sleep
chmod +x $S/bin/* $S/bin2/* $S/binseq/*
echo "sandbox ready in $S"
