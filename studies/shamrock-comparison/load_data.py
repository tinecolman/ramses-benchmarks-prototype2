'''
Loading the data of the RAMSES / Shamrock comparison on the Sedov blast wave (uniform grid).

Shamrock (GPU, Godunov solver): a JSON file made by the person who ran the Shamrock benchmarks,
with the analysis notebook, in
    BENCHMARK_ARCHIVE/SHAMROCK_bench_anass/sedov_eurohpc.json
structured as {cluster: {'name': label, '<N>N-<G>GPU': metrics}}, N nodes with G GPUs used on
each. On LUMI a "GPU" is one GCD (half an MI250X, 8 per node). This is a weak scaling with 2^24 =
256^3 cells per GPU and one patch per GPU (MPI rank); doubling the GPUs doubles one side of the
box (2 GPUs: 512x256x256). The metrics are those of the TOTAL row of Shamrock's per-step report
(src/shammodels/common/src/timestep_report.cpp), averaged over 9 steps (every value is a
multiple of 1/9: probably 10 iterations, the first one dropped):
    rates       cell updates per second of the whole run
    nobjs       number of cells
    npatches    number of patches
    tsteps      wall time per step [s]
    mpis        time in MPI [% of the step]
    allocs_d/h  time allocating device/host memory [% of the step]
    mems_max_d/h  peak memory, summed over the ranks, written by Shamrock with a unit (base 1000)
                that was dropped in the JSON: GB, except LUMI 8N-8GPU device memory (1.7: TB)
    temp_wtime  probably the wall time of the loop of timed steps (about 10-20 steps)
    sim_wtime   wall time of the whole run, setup included
sedov_eurohpc_node.json only holds the full-node entries of sedov_eurohpc.json (LUMI relabelled per
MI250X) and is not used.

RAMSES (CPU): the time per step is read from the 'Time elapsed since last coarse step' lines of
the logs (printed in s with 2 decimals), the first step (step 0) left out as for Shamrock.
'''

import os
import sys
import json
import statistics

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'gather')]
from results import load_results, parse_results_dir  # noqa: E402

SHAMROCK_JSON = os.path.expanduser('~/Dropbox/SPACE/BENCHMARK_ARCHIVE/SHAMROCK_bench_anass/sedov_eurohpc.json')
# GPUs per node in the Shamrock runs (GCDs on LUMI)
GPUS_PER_NODE = {'lumi': 8, 'marenostrum': 4, 'meluxina': 4}
# cells per GPU of the Shamrock weak scaling: 256^3
CELLS_PER_GPU = 256**3


''' Peak memory in GB from a value of the JSON, whose unit was dropped: GB normally, but TB
    when it is too small to be GB (less than 0.1 GB per rank, the 2^24 cells of a rank need
    about 25 GB). '''
def memory_in_gb(value, nranks):
    return value*1000 if value/nranks<0.1 else value


''' Shamrock runs of the JSON file: one dict per run with cluster, label (name of the cluster),
    nodes, gpus_per_node (used), gpus, node_fraction (nodes used as a fraction of the GPUs of a node:
    0.25 for 1 GPU on a node of 4), cells, patches, rate [cells/s], step_time [s], mpi_percent,
    alloc_device_percent, alloc_host_percent, mem_device_gb, mem_host_gb, loop_wtime, sim_wtime '''
def load_shamrock(json_file=SHAMROCK_JSON):
    with open(json_file) as f:
        data = json.load(f)
    runs = []
    for cluster, entries in data.items():
        for key, v in entries.items():
            if key=='name':
                continue
            # '2N-4GPU': 2 nodes, 4 GPUs each
            nodes_str, gpus_str = key.split('-')
            nodes, gpus_per_node = int(nodes_str[:-1]), int(gpus_str[:-len('GPU')])
            if nodes*gpus_per_node!=v['nranks']:
                print(f'WARNING: {cluster} {key}: {v["nranks"]} ranks, not one per GPU')
            runs.append({'cluster': cluster, 'label': entries.get('name', cluster), 'nodes': nodes,
                         'gpus_per_node': gpus_per_node, 'gpus': v['nranks'],
                         'node_fraction': v['nranks']/GPUS_PER_NODE[cluster],
                         'cells': v['nobjs'], 'patches': v['npatches'], 'rate': v['rates'],
                         'step_time': v['tsteps'], 'mpi_percent': v['mpis'],
                         'alloc_device_percent': v['allocs_d'], 'alloc_host_percent': v['allocs_h'],
                         'mem_device_gb': memory_in_gb(v['mems_max_d'], v['nranks']),
                         'mem_host_gb': memory_in_gb(v['mems_max_h'], v['nranks']),
                         'loop_wtime': v['temp_wtime'], 'sim_wtime': v['sim_wtime']})
    return runs


''' Times of the steps of a RAMSES log, from the 'Time elapsed since last coarse step' lines,
    without the first step (step 0) '''
def ramses_step_times(logfile):
    times = []
    with open(logfile, errors='ignore') as f:
        for line in f:
            if 'Time elapsed since last coarse step' in line:
                times.append(float(line.split(':')[1].split()[0]))
    return times[1:]


''' RAMSES time per step of every (resolution, nodes) of benchmark results, for the fastest MPI×OMP
    configuration (MPI-only included): {(resolution, nodes): dict with resolution (int), nodes,
    cells, step_time [s] (mean over the steps of a run, then median over the repeats), rate
    [cells/s], mpi_procs_per_node, omp_threads, repeats}. Runs with fewer than min_steps steps
    (after step 0) are left out. '''
def load_ramses_rates(results_dir, min_steps=5):
    setup = parse_results_dir(results_dir)['setup']
    if setup!='sedov':
        print(f'WARNING: {results_dir} is not a uniform grid sedov setup')
    # step time of every repeat, per configuration
    configs = {}
    for run in load_results(results_dir):
        if not run['resolution'].isdigit():
            continue
        times = ramses_step_times(os.path.join(results_dir, run['log']))
        if len(times)<min_steps:
            continue
        key = (int(run['resolution']), run['nodes'], run['mpi_procs_per_node'], run['omp_threads'])
        configs.setdefault(key, []).append(statistics.mean(times))
    best = {}
    for (reso, nodes, mpi, omp), repeats in configs.items():
        step_time = statistics.median(repeats)
        if (reso, nodes) not in best or step_time<best[(reso, nodes)]['step_time']:
            best[(reso, nodes)] = {'resolution': reso, 'nodes': nodes, 'cells': reso**3, 'step_time': step_time,
                                   'rate': reso**3/step_time, 'mpi_procs_per_node': mpi, 'omp_threads': omp,
                                   'repeats': len(repeats)}
    return best
