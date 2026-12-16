'''
Runs of one benchmark results folder, for the checks of this folder: every log, finished or
not, with its configuration, job ID and the slurm error file of the job.
'''

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import parse_run_dir  # noqa: E402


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


''' True if the run reached its end: RAMSES writes 'Run completed' at the end of the log '''
def is_completed(run):
    return 'Run completed' in run['text']


''' Short label of the configuration of a run: nodes and MPI processes × OpenMP threads per node,
    e.g. '4n 14x8' '''
def config_label(run):
    return f"{run['nodes']}n {run['mpi_procs_per_node']}x{max(run['omp_threads'], 1)}"


''' Key to sort runs by resolution, nodes, then from MPI-only to the most threads '''
def config_order(run):
    reso = run['resolution']
    # numbers first in numerical order (256 before 1024), then names such as highres
    reso_key = (0, int(reso), '') if reso.isdigit() else (1, 0, reso)
    return (reso_key, run['nodes'], -run['mpi_procs_per_node'], run['job'])
