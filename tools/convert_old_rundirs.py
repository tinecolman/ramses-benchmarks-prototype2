"""Copy an old setup folder (run dirs named nodes<N>_reso<R>[_omp<M>]) to a staging folder with
the new run dir names reso<R>_nodes<N>_cores<C>_mpi<P>_omp<M>, so that tools/migrate_results.sh
can take it. The source is only read.

The number of MPI ranks per node P comes from 'Working with nproc' in each log, the threads M
from the old name (0 if absent); C = P * max(M, 1). Each log goes to the run dir of its own
configuration, with its slurm files; job.sh and the namelist are copied along. The old
executable benchmark_exe_3d is renamed to benchmark_exe_{mpi,hyb,omp,ser}3d after its variant.

usage: python3 tools/convert_old_rundirs.py <old setup folder> <staging folder>
"""
import os
import re
import shutil
import sys

OLD = re.compile(r'^nodes(\d+)_reso([^_]+)(?:_omp(\d+))?$')


def nproc_of(log):
    with open(log, errors='replace') as f:
        for i, line in enumerate(f):
            m = re.search(r'Working with nproc =\s*(\d+)', line)
            if m:
                return int(m[1])
            if i > 8000:
                break
    return None


def variant(P, M):
    if P == 0:
        return 'omp' if M > 0 else 'ser'
    return 'hyb' if M > 0 else 'mpi'


def main(src, dst):
    if os.path.exists(dst):
        sys.exit(f'ERROR: {dst} exists already')
    for d in sorted(os.listdir(src)):
        m = OLD.match(d)
        if not m:
            print(f'  SKIP {d}: not an old run dir name')
            continue
        N, R, M = int(m[1]), m[2], int(m[3] or 0)
        rd = os.path.join(src, d)
        files = os.listdir(rd)
        logs = sorted(f for f in files if f.startswith('run_') and f.endswith('.log'))
        targets = set()
        for log in logs:
            nproc = nproc_of(os.path.join(rd, log))
            if nproc is None:
                print(f'  SKIP {d}/{log}: no nproc in the log')
                continue
            # note: a pure OpenMP run (1 process) shows up as a hybrid run with 1 rank per node
            P = nproc // N
            if nproc % N:
                print(f'  WARNING {d}/{log}: nproc {nproc} not a multiple of {N} nodes')
            new = f'reso{R}_nodes{N}_cores{P * max(M, 1)}_mpi{P}_omp{M}'
            out = os.path.join(dst, new)
            os.makedirs(out, exist_ok=True)
            job = re.sub(r'.*_(\d+)\.log$', r'\1', log)
            for f in files:
                if f == log or f.startswith(f'slurm_{job}.'):
                    shutil.copy2(os.path.join(rd, f), out)
            targets.add((new, P))
        if len(targets) > 1:
            print(f'  WARNING {d}: logs of several configurations {sorted(targets)}; job.sh may fit only one')
        for new, P in targets:
            out = os.path.join(dst, new)
            for f in files:
                p = os.path.join(rd, f)
                if f == 'job.sh' or f.endswith('.nml'):
                    shutil.copy2(p, out)
                elif f.startswith('benchmark_exe'):
                    shutil.copy2(p, os.path.join(out, f'benchmark_exe_{variant(P, M)}3d'))
                elif not (f.startswith(('run_', 'slurm_'))):
                    print(f'  not copied: {d}/{f}')
        for new, _ in sorted(targets):
            print(f'  {d} -> {new}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
