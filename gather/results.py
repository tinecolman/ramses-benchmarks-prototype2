'''
Identifying and loading one set of benchmark results (code version x cluster x setup).

Benchmark results are identified by their folder name:
    benchmark_<branch>_<date>_<commit>_<cluster>_<setup>/
It contains the executables and additional info about the benchmarking campaign:
        builds/  launches.txt
and the actual run directories for different configurations, named:
    reso<resolution>_nodes<N>_cores<cores per node>_mpi<tasks per node>_omp<threads>
which contain the log files, one run_*.log per repeat.
The cluster and the setup are read from the end of the folder name (the branch
can contain '_').
'''

import os
import re
from logs import read_log
# names of the clusters in the figures, from CLUSTER_LABEL in clusters/<cluster>/info.sh
from definitions import CLUSTER_LABELS, cluster_label  # noqa: F401


''' Fields of a benchmark results folder name, as a dict with branch, date, commit, cluster
    and setup. Raises ValueError if the name is not that of benchmark results. '''
def parse_results_dir(results_dir):
    name = os.path.basename(os.path.normpath(results_dir))
    fields = name.split('_')
    # the fourth field from the end must be a date, YYYY-MM-DD
    is_date = re.fullmatch(r'\d{4}-\d{2}-\d{2}', fields[-4]) is not None if len(fields)>=4 else False
    if len(fields)<6 or not fields[0].endswith('benchmark') or not is_date:
        raise ValueError(f'{name} is not a benchmark results folder: '
                         'benchmark_<branch>_<date>_<commit>_<cluster>_<setup>')
    return {'branch': '_'.join(fields[1:-4]), 'date': fields[-4], 'commit': fields[-3],
            'cluster': fields[-2], 'setup': fields[-1]}


''' Configuration in the name of a run directory,
    reso<resolution>_nodes<N>_cores<C>_mpi<tasks>_omp<threads>, as a dict with
    resolution (string), nodes, cores, mpi_procs_per_node and omp_threads '''
def parse_run_dir(run_dir):
    [reso, nodes, cores, mpi, omp] = os.path.basename(os.path.normpath(run_dir)).split('_')
    return {'resolution': reso[len('reso'):], 'nodes': int(nodes[len('nodes'):]),
            'cores': int(cores[len('cores'):]), 'mpi_procs_per_node': int(mpi[len('mpi'):]),
            'omp_threads': int(omp[len('omp'):])}


# header of the log written by the launcher, and the matching field of the run directory name
HEADER_FIELDS = {'Resolution': 'resolution', 'Nodes': 'nodes', 'MPI per node': 'mpi_procs_per_node',
                 'OMP threads': 'omp_threads'}


''' Warn if the header of a log does not match the name of its run directory '''
def check_header(run, logfile):
    for key, field in HEADER_FIELDS.items():
        if key in run['meta'] and run['meta'][key]!=str(run[field]):
            print(f'WARNING: {key}: {run["meta"][key]} in the header of {logfile}, '
                  f'but {run[field]} in the name of its run directory')


''' Runs of the benchmark results: one dict per finished run (log with a TOTAL line), with
     - the configuration of its run directory, i.e. nodes, openmp, etc (see parse_run_dir)
     - setup: the name of the benchmark setup, e.g. sedov (the cluster, branch, commit
       are the same for all runs of the benchmark results, see parse_results_dir)
     - log: path of the log, relative to the benchmark results folder
     - info extracted from the log, i.e. timers, memory, meta (see logs.read_log)
    To make several figures of the benchmark results, load it once and pass the runs to the
    plot functions (see analysis/all_figures.py). '''
def load_results(results_dir):
    setup = parse_results_dir(results_dir)['setup']
    runs = []
    for item in sorted(os.listdir(results_dir)):
        run_dir = os.path.join(results_dir, item)
        if not (item.startswith('reso') and os.path.isdir(run_dir)):
            continue
        config = parse_run_dir(item)
        for logfile in sorted(os.listdir(run_dir)):
            if not logfile.endswith('.log'):
                continue
            # one dict made of several: **d inside {...} copies all keys and values
            # of the dict d, so the run gets the keys of config (resolution, nodes,
            # ...), setup and log, and the keys returned by read_log (total, timers,
            # memory, meta)
            run = {**config, 'setup': setup, 'log': os.path.join(item, logfile),
                   **read_log(os.path.join(run_dir, logfile))}
            if run['total'] is None:
                continue
            check_header(run, run['log'])
            runs.append(run)
    print(f'Read {len(runs)} runs from', results_dir)
    return runs


''' Runs matching all given fields, e.g.
        select_runs(runs, resolution='1024', nodes=128, mpi_procs_per_node=16, omp_threads=8)
    gives the repeats of one configuration (one point in a figure). Any field of a run
    can be used (see load_results); the fields not given can have any value.
    **fields collects the keyword arguments into a dict, e.g.
    {'resolution': '1024', 'nodes': 128, 'mpi_procs_per_node': 16, 'omp_threads': 8}. '''
def select_runs(runs, **fields):
    return [run for run in runs if all(run[key]==value for key, value in fields.items())]


# order of the named resolutions (galaxy), from small to large
NAMED_RESOLUTIONS = ['lowres', 'mediumres', 'highres']


''' Sort key of the resolutions, from small to large: numbers in numerical order (256 before
    1024), then the names of NAMED_RESOLUTIONS in that order, then other names alphabetically '''
def reso_key(reso):
    if reso.isdigit():
        return (0, int(reso), '')
    if reso in NAMED_RESOLUTIONS:
        return (1, NAMED_RESOLUTIONS.index(reso), '')
    return (2, 0, reso)


''' Resolutions present in the data, from small to large (reso_key) '''
def resolutions(data):
    return sorted({entry['resolution'] for entry in data}, key=reso_key)


# resolution of the figures made per resolution, if none is asked for
DEFAULT_RESOLUTION = '1024'


''' Resolutions to plot among the available ones (ordered as by resolutions):
    requested (list) if given, all of them if requested is ['all'], otherwise
    DEFAULT_RESOLUTION, or the largest one if the benchmark results do not have it '''
def choose_resolutions(available, requested=None):
    if requested==['all']:
        return list(available)
    if requested:
        return requested
    return [DEFAULT_RESOLUTION] if DEFAULT_RESOLUTION in available else list(available)[-1:]


''' Title of a figure of the benchmark results, e.g. "sedov 1024 – LUMI (f5b7b39b)": the resolution
    if given (reso), the extra text if given (e.g. "weak scaling"), and the timer if
    not the total time '''
def results_title(results_dir, reso=None, timer='total', extra=None):
    info = parse_results_dir(results_dir)
    cluster = cluster_label(info['cluster'])
    title = f'{info["setup"]}{"" if reso is None else " "+reso} – {cluster} ({info["commit"]})'
    for text in [extra, None if timer=='total' else timer]:
        if text:
            title += f', {text}'
    return title


''' File name of a figure of the benchmark results:
    <kind>[_<timer>]_<setup>[_<reso>]_<cluster>_<commit>.png, in outdir
    (kind e.g. "speedup_best"; the timer if not the total time, without spaces) '''
def figure_name(results_dir, kind, reso=None, timer='total', outdir='.'):
    info = parse_results_dir(results_dir)
    fields = [kind]
    if timer!='total':
        fields.append(timer.replace(' - ', '-').replace(' ', '-'))
    fields.append(info['setup'])
    if reso is not None:
        fields.append(reso)
    fields += [info['cluster'], info['commit']]
    return os.path.join(outdir, '_'.join(fields)+'.png')


''' Command line arguments shared by the scripts making the figures of the benchmark results
    (-r only if resolutions is set; default_resolutions='all' for a script plotting all
    resolutions by default, only changes the help text; several: one or more folders,
    results_dir is then a list; several_timers: one or more timers, timer is then a list) '''
''' The timers given on the command line: -t, with 'modules' added for --modules '''
def timer_arguments(args):
    timers = list(args.timer) if not isinstance(args.timer, str) else [args.timer]
    return timers+(['modules'] if getattr(args, 'modules', False) else [])


def add_results_arguments(parser, resolutions=True, default_resolutions=None, several=False,
                          several_timers=False, timers=True):
    if several:
        parser.add_argument('results_dir', nargs='+',
                            help='benchmark results folders: benchmark_<branch>_<date>_<commit>_<cluster>_<setup>')
    else:
        parser.add_argument('results_dir', help='benchmark results folder: benchmark_<branch>_<date>_<commit>_<cluster>_<setup>')
    if resolutions:
        default = ('all of the benchmark results' if default_resolutions=='all'
                   else f'{DEFAULT_RESOLUTION}, or the largest one if absent')
        parser.add_argument('-r', '--resolutions', nargs='+', default=None,
                            help=f"resolutions to plot, 'all' for all of the benchmark results (default: {default})")
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figures (default: current folder)')
    if timers:
        # the table of timers and modules (imported here: timings imports this module)
        from timings import add_timer_table_argument
        add_timer_table_argument(parser)
    if not timers:
        pass
    elif several_timers:
        parser.add_argument('-t', '--timer', nargs='+', default=['total'],
                            help="timers to analyse, e.g. total 'poisson - phi multigrid' 'particles - book keeping'; "
                                 "the modules of gather/timer_modules.md (e.g. 'gravity - multigrid') also work; "
                                 "a sum of timers as 'label=timer a+timer b' (default: total time; "
                                 "see doc/analysis/timers.md)")
        parser.add_argument('--modules', action='store_true',
                            help="add the modules taking at least 5%% of the time and 'other' to the timers (shortcut for "
                                 "-t total modules, see doc/analysis/timers.md)")
    else:
        parser.add_argument('-t', '--timer', default='total',
                            help="timer to analyse, e.g. 'poisson - phi multigrid'; a sum of timers as "
                                 "'label=timer a+timer b' (default: total time; see doc/analysis/timers.md)")
