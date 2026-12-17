'''
Runs of one benchmark results folder, for the checks of this folder: every log, finished or
not, with its configuration, job ID and the slurm error file of the job; and what the checks
read from the slurm error file (the MPI binding).
'''

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import parse_run_dir, parse_results_dir  # noqa: E402


''' One dict per log run_<date>_<jobid>.log of the benchmark results, sorted by run directory,
    with the configuration of its run directory (see results.parse_run_dir) and
     - run_dir: name of the run directory, e.g. reso1024_nodes1_cores112_mpi14_omp8
     - job:     Slurm job ID
     - log:     path of the log
     - err:     path of slurm_<jobid>.err, None if missing
     - text:    content of the log '''
def find_runs(results_dir):
    runs = []
    for run_dir in sorted(os.listdir(results_dir)):
        path = os.path.join(results_dir, run_dir)
        if not (run_dir.startswith('reso') and os.path.isdir(path)):
            continue
        for name in sorted(os.listdir(path)):
            match = re.fullmatch(r'run_.*_(\d+)\.log', name)
            if match is None:
                continue
            job = match.group(1)
            err = os.path.join(path, f'slurm_{job}.err')
            with open(os.path.join(path, name)) as f:
                text = f.read()
            runs.append({**parse_run_dir(run_dir), 'run_dir': run_dir, 'job': job,
                         'log': os.path.join(path, name),
                         'err': err if os.path.exists(err) else None, 'text': text})
    return runs


''' Setup of the benchmark results from its folder name, e.g. sedov; None if the folder name
    is not that of benchmark results '''
def results_setup(results_dir):
    try:
        return parse_results_dir(results_dir)['setup']
    except ValueError:
        return None


''' The runs of the benchmark results (see find_runs), sorted by configuration (see config_order);
    stops with a message if there are none '''
def load_runs(results_dir):
    runs = sorted(find_runs(results_dir), key=config_order)
    if not runs:
        sys.exit(f'No run logs in {results_dir}')
    return runs


# one line per MPI process of srun --cpu-bind=verbose in slurm_<jobid>.err, e.g.
# 'cpu-bind=MASK - lrdn4292, task  1  1 [2757254]: mask 0xff00 set'
MPI_MASK = re.compile(r'cpu-bind=MASK - (\S+), task\s+(\d+)\s+\d+ \[(\d+)\]: mask (0x[0-9a-f]+) set')


''' The MPI binding of a run, one dict per process with host, task (MPI rank - 1), pid and cores
    (list of core numbers); empty if the slurm error file has none '''
def read_mpi_masks(run):
    if run['err'] is None:
        return []
    with open(run['err']) as f:
        text = f.read()
    return [{'host': host, 'task': int(task), 'pid': pid, 'cores': mask_cores(int(mask, 16))}
            for host, task, pid, mask in MPI_MASK.findall(text)]


''' Numbers of the cores of a mask, e.g. 0x3f80 -> [7, 8, ..., 13] '''
def mask_cores(mask):
    return [core for core in range(mask.bit_length()) if mask >> core & 1]


# line of the total time in the timer table at the end of the log, e.g. '   2.106   100.0    TOTAL'
TOTAL = re.compile(r'^\s+(\S+)\s+100\.0\s+TOTAL', re.M)


''' True if the log has the timer table with the total time (TOTAL line), which RAMSES writes
    after 'Run completed' '''
def has_total(run):
    return TOTAL.search(run['text']) is not None


''' True if the run reached its end and can be used for benchmarking: RAMSES writes 'Run
    completed' and the timer table with the total time (TOTAL line) at the end of the log '''
def is_completed(run):
    return 'Run completed' in run['text'] and has_total(run)


''' Short label of the configuration of a run: nodes and MPI processes × OpenMP threads per node,
    e.g. '4n 14x8'; '4n 112 MPI-only' without OpenMP (to tell it from the hybrid build on one
    thread, '4n 112x1') '''
def config_label(run):
    if run['omp_threads']==0:
        return f"{run['nodes']}n {run['mpi_procs_per_node']} MPI-only"
    return f"{run['nodes']}n {run['mpi_procs_per_node']}x{run['omp_threads']}"


''' Key to sort runs by resolution, nodes, then from MPI-only to the most threads '''
def config_order(run):
    reso = run['resolution']
    # numbers first in numerical order (256 before 1024), then names such as highres
    reso_key = (0, int(reso), '') if reso.isdigit() else (1, 0, reso)
    return (reso_key, run['nodes'], -run['mpi_procs_per_node'], run['job'])
