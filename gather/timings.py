'''
Reducing the times of the repeats of a configuration, from the runs of the benchmark results
(see results.load_results).

Moved from visu/io_timings.py (outlier filter, process_times, labels) and
visu/openmp_nthreads_execution_time.py (select_full_node_runs).
'''

from collections import defaultdict

import numpy as np

from results import select_runs

# Runs slower than OUTLIER_FACTOR times the fastest run of the same configuration
# are discarded as outliers (slow node, system hiccup), and a warning is printed
# when fewer than MIN_VALID_RUNS runs remain in a configuration.
OUTLIER_FACTOR = 1.15
MIN_VALID_RUNS = 2

# This variable gathers warnings already printed, so that they are only shown once
_printed_warnings = set()
# TC: reviewed
def _warn_once(message):
    if message not in _printed_warnings:
        _printed_warnings.add(message)
        print(message)


''' Label of a configuration in the warnings, e.g. "cosmo 1024 nodes8 mpi28 omp4" '''
def run_label(test, reso, nodes, mpi, omp):
    return f'{test} {reso} nodes{nodes} mpi{mpi} omp{omp}'.strip()


''' Indices of the runs to keep: the runs slower than OUTLIER_FACTOR times the
    fastest one are removed, with a warning. With check_count (for the
    configurations using the full node), another warning is printed if fewer
    than MIN_VALID_RUNS runs remain. '''
# TC: reviewed
def remove_outliers(times, label=None, check_count=True):
    times = np.asarray(times, dtype=float)
    if len(times)==0:
        return np.arange(0)
    keep = np.flatnonzero(times<=OUTLIER_FACTOR*np.min(times))
    name = f' for {label}' if label else ''
    if len(keep)<len(times):
        _warn_once(f'WARNING: outliers found, {len(times)-len(keep)}/{len(times)} entries removed{name}')
    if check_count and len(keep)<MIN_VALID_RUNS:
        _warn_once(f'WARNING: only {len(keep)} valid entries (fewer than {MIN_VALID_RUNS}){name}')
    return keep


''' Average time and error bars (distance to the fastest and slowest repeat),
    after removing the outliers (see remove_outliers) '''
# TC: reviewed
def process_times(times, label=None, check_count=True):
    times = np.asarray(times, dtype=float)[remove_outliers(times, label, check_count)]
    if len(times)>0:
        time = np.average(times)
        error_min = time-np.min(times)
        error_max = np.max(times)-time
    else:
        time = np.nan
        error_min = 0
        error_max = 0
    return time, error_min, error_max


''' Number of cores occupied on a node by a run.
    An MPI-only run has omp_threads=0 and an OpenMP-only run mpi_procs_per_node=0'''
# TC: change name to get_used_cores_per_node
# TC: the comment was wrong. When omp_threads=0 there is no threading, only mpi ranks.
def get_cores_per_node(run):
    return max(run["mpi_procs_per_node"], 1)*max(run["omp_threads"], 1)


''' Runs at the requested resolution that fill the entire node (the largest
    number of cores per node at this resolution), and that number of cores '''
def select_full_node_runs(runs, reso):
    runs = select_runs(runs, resolution=reso)
    if len(runs)==0:
        return [], 0
    cores_per_node = max(get_cores_per_node(run) for run in runs)
    # TC: this is a bit hand-wavy. It would be safer to get the number of cores per node from
    #     a list with machine specifications.
    return [run for run in runs if get_cores_per_node(run)==cores_per_node], cores_per_node


''' Time of a run: its total time, or the time of a timer (None if absent) '''
def run_time(run, timer='total'):
    return run['total'] if timer=='total' else run['timers'].get(timer)


''' Times of all repeats of every MPI×OMP configuration filling the whole node, at one
    resolution, of the total time or of a timer:
    {(mpi_procs_per_node, omp_threads): {nodes: [times of the repeats]}}.
    MPI-only is the configuration with omp_threads=0. '''
def config_repeats(runs, reso, timer='total'):
    repeats = defaultdict(list)
    for run in select_full_node_runs(runs, reso)[0]:
        time = run_time(run, timer)
        if time is not None:
            repeats[(run['mpi_procs_per_node'], run['omp_threads'], run['nodes'])].append(time)
    result = {}
    for (mpi, omp, nnodes), values in sorted(repeats.items()):
        result.setdefault((mpi, omp), {})[nnodes] = values
    return result


''' Average time over the repeats (after removing the outliers) of every MPI×OMP
    configuration filling the whole node, at one resolution, of the total time or
    of a timer: {(mpi_procs_per_node, omp_threads): {nodes: time}}.
    MPI-only is the configuration with omp_threads=0. '''
def config_times(runs, reso, timer='total'):
    times = {}
    for (mpi, omp), values in config_repeats(runs, reso, timer).items():
        for nnodes, repeats in values.items():
            label = run_label(runs[0]['setup'], reso, nnodes, mpi, omp)
            times.setdefault((mpi, omp), {})[nnodes] = process_times(repeats, label)[0]
    return times


''' Whether a configuration (mpi_procs_per_node, omp_threads) is MPI-only '''
def is_mpi_only(config):
    return config[1]==0


''' Fastest configuration on every number of nodes, MPI-only included, from
    config_times: {nodes: (time, config)} '''
def best_time(times):
    best = {}
    for config, values in times.items():
        for nnodes, time in values.items():
            if nnodes not in best or time<best[nnodes][0]:
                best[nnodes] = (time, config)
    return best
