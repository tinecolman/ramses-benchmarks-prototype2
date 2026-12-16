'''
Check the binding of the runs of one benchmark results folder: every MPI process must be
bound to its own block of cores, and every OpenMP thread to one core of its process's block.
The binding is only known if the run printed it:
  - MPI:    srun --cpu-bind=verbose writes one line per process to slurm_<jobid>.err,
            'cpu-bind=MASK - <host>, task <rank> <local rank> [<pid>]: mask 0xff00 set'
  - OpenMP: OMP_DISPLAY_AFFINITY (Intel/LLVM runtime) writes one line per thread to the log,
            'OMP: pid <pid> tid <tid> thread <n> bound to OS proc set {<cores>}'
Not all clusters print them (e.g. MareNostrum and MeluXina do not); such runs are counted,
not flagged.

MPI checks: one mask per process (nodes × MPI processes per node), each mask a block of
consecutive cores as large as the number of threads, no two masks sharing a core on a node.
OpenMP checks: one line per thread, each thread bound to a single core, and the threads of a
process bound one per core to the cores of its MPI mask (matched by the pid, which both
lines print).

Usage:
    python3 check_binding.py <benchmark results folder> [-p 'reso1024*'] [--all]
'''

import argparse
import re
import sys
from collections import Counter, defaultdict

from runs import find_runs, config_order


MPI_MASK = re.compile(r'cpu-bind=MASK - (\S+), task\s+\d+\s+\d+ \[(\d+)\]: mask (0x[0-9a-f]+) set')
OMP_THREAD = re.compile(r'OMP: pid (\d+) tid \d+ thread \d+ bound to OS proc set \{([^}]*)\}')


''' The MPI masks of a run as a list of (host, pid, cores), cores a list of core numbers;
    empty if the slurm error file has none '''
def read_mpi_masks(run):
    if run['err'] is None:
        return []
    with open(run['err']) as f:
        text = f.read()
    return [(host, pid, mask_cores(int(mask, 16))) for host, pid, mask in MPI_MASK.findall(text)]


''' Numbers of the cores of a mask, e.g. 0x3f80 -> [7, 8, ..., 13] '''
def mask_cores(mask):
    return [core for core in range(mask.bit_length()) if mask >> core & 1]


''' The OpenMP threads of a run as a list of (pid, cores), cores a list of core numbers;
    the proc set is a list of cores and ranges, e.g. '16' or '0-3,64-67' '''
def read_omp_threads(run):
    threads = []
    for pid, proc_set in OMP_THREAD.findall(run['text']):
        cores = []
        for part in proc_set.split(','):
            first, _, last = part.partition('-')
            cores += range(int(first), int(last or first)+1)
        threads.append((pid, cores))
    return threads


''' Problems of the MPI binding of a run, as a list of text '''
def check_mpi(run, masks):
    threads = max(run['omp_threads'], 1)
    expected = run['nodes'] * run['mpi_procs_per_node']
    problems = []
    if len(masks)!=expected:
        problems.append(f'{len(masks)} MPI masks, expected {expected}')
    used = defaultdict(Counter)
    for host, pid, cores in masks:
        consecutive = cores==list(range(cores[0], cores[0]+threads)) if cores else False
        if not consecutive:
            problems.append(f'{host} pid {pid}: cores {format_cores(cores)}, expected {threads} consecutive')
        used[host].update(cores)
    for host, count in used.items():
        shared = sorted(core for core, n in count.items() if n>1)
        if shared:
            problems.append(f'{host}: cores {format_cores(shared)} in several masks')
    return problems


''' Problems of the OpenMP binding of a run, as a list of text. Without MPI masks, only the
    number of threads and their pinning to single cores are checked. '''
def check_omp(run, threads, masks):
    expected = run['nodes'] * run['mpi_procs_per_node'] * run['omp_threads']
    problems = []
    if len(threads)!=expected:
        problems.append(f'{len(threads)} OpenMP threads, expected {expected}')
    unpinned = [pid for pid, cores in threads if len(cores)!=1]
    if unpinned:
        problems.append(f'{len(unpinned)} threads bound to several cores')
    if masks and not unpinned:
        # pids are only unique per node, two processes on different nodes can have the same:
        # the cores of the threads with a pid must be those of the masks with that pid
        mask_cores_by_pid = defaultdict(Counter)
        for host, pid, cores in masks:
            mask_cores_by_pid[pid].update(cores)
        thread_cores_by_pid = defaultdict(Counter)
        for pid, cores in threads:
            thread_cores_by_pid[pid].update(cores)
        for pid, cores in thread_cores_by_pid.items():
            if cores!=mask_cores_by_pid[pid]:
                problems.append(f'pid {pid}: threads on cores {format_cores(sorted(cores.elements()))}, '
                                f'MPI mask {format_cores(sorted(mask_cores_by_pid[pid].elements()))}')
    return problems


''' Cores as short text, e.g. [0, 1, 2, 3, 8] -> '0-3,8' '''
def format_cores(cores):
    parts = []
    for core in cores:
        if parts and core==parts[-1][1]+1:
            parts[-1][1] = core
        else:
            parts.append([core, core])
    return ','.join(str(a) if a==b else f'{a}-{b}' for a, b in parts)


''' Problems of the binding of one run (empty if fine or not printed); notes in the run
    whether the MPI and OpenMP binding were printed '''
def check_run(run):
    masks = read_mpi_masks(run)
    threads = read_omp_threads(run) if run['omp_threads']>0 else []
    run['mpi printed'] = bool(masks)
    run['omp printed'] = bool(threads)
    problems = []
    if masks:
        problems += check_mpi(run, masks)
    if threads:
        problems += check_omp(run, threads, masks)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    parser.add_argument('-p', '--pattern', default='*',
                        help="glob on the run directories, e.g. 'reso1024*' (default: all)")
    parser.add_argument('--all', action='store_true', help='print a line for every run')
    args = parser.parse_args()

    runs = sorted(find_runs(args.results_dir, args.pattern), key=config_order)
    if not runs:
        sys.exit(f'No run logs in {args.results_dir} matching {args.pattern}')
    for run in runs:
        run['problems'] = check_run(run)

    hybrid = [run for run in runs if run['omp_threads']>0]
    print(f'{len(runs)} runs: MPI binding printed by {sum(r["mpi printed"] for r in runs)}, '
          f'OpenMP binding printed by {sum(r["omp printed"] for r in hybrid)} of the {len(hybrid)} with OpenMP')
    bad = [run for run in runs if run['problems']]
    print(f'{len(bad)} runs with a binding problem' + (':' if bad else ''))
    for run in runs:
        if run['problems']:
            print(f"  BAD {run['run_dir']} job {run['job']}: " + '; '.join(run['problems'][:3])
                  + (f' (+{len(run["problems"])-3} more)' if len(run['problems'])>3 else ''))
        elif args.all:
            printed = [kind for kind in ('mpi', 'omp') if run[f'{kind} printed']]
            status = 'ok (' + ', '.join(printed) + ')' if printed else 'not printed'
            print(f"  {run['run_dir']} job {run['job']}: {status}")


if __name__=='__main__':
    main()
