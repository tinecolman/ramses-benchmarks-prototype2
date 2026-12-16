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


# Timers summed into one module, as {timer: module}
TIMER_GROUPS = {
    # ghost zones exchanged between the MPI processes
    'hydro - rev ghostzones': 'hydro - communication',
    'hydro - ghostzones': 'hydro - communication',
    # copies of the hydro state between the old and new arrays
    'hydro - set uold': 'hydro - state copy',
    'hydro - set unew': 'hydro - state copy',
    # update of the particle positions and velocities
    'particles - move': 'particles - update',
    'particles - synchro': 'particles - update',
    # creation and destruction of the particle linked lists
    'particles - make tree': 'particles - book keeping',
    'particles - merge tree': 'particles - book keeping',
    'particles - kill tree': 'particles - book keeping',
}

# the timers of every module of TIMER_GROUPS: {module: [timers]}
GROUP_TIMERS = {}
for _timer, _module in TIMER_GROUPS.items():
    GROUP_TIMERS.setdefault(_module, []).append(_timer)

# Modules shown separately per setup, as {module (timer or group of TIMER_GROUPS): label}, used
# by the module figures and by --modules. Courant (only noticeable in sedov) and the AMR flagging
# (small everywhere) are part of 'other'. Coarse levels is shown in all setups, since it grows
# strongly with the number of MPI processes in galaxy. For a setup not listed, all timers are in
# 'other'.
SETUP_MODULES = {
    'sedov': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'hydro - state copy': 'hydro - state copy',
        'coarse levels': 'amr - coarse levels',
    },
    'cosmo': {
        'poisson - phi multigrid': 'gravity - multigrid',
        'poisson - rho': 'gravity - rho (CIC)',
        'particles - update': 'particles - update',
        'particles - book keeping': 'particles - book keeping',
        'coarse levels': 'amr - coarse levels',
    },
    'galaxy': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'poisson - phi multigrid': 'gravity - multigrid',
        'poisson - rho': 'gravity - rho (CIC)',
        'particles - book keeping': 'particles - book keeping',
        'refine': 'amr - refine',
        'coarse levels': 'amr - coarse levels',
        'load balance': 'load balance',
    },
}


''' A module of SETUP_MODULES used as a timer (from 'modules', see timer_specs): a timer name,
    marked so that the file names can say 'modules' instead of listing them all '''
class ModuleTimer(str):
    pass


''' 'other' of the modules of a setup, as a timer: the sum of all timers that are not in the
    given modules (after grouping with TIMER_GROUPS), as in the time per module figure '''
class Other:
    def __init__(self, modules):
        self.modules = tuple(modules)

    def __eq__(self, other):
        return isinstance(other, Other) and other.modules==self.modules

    def __hash__(self):
        return hash(('other',)+self.modules)

    def __repr__(self):
        return 'other'


''' Time of a run (None if absent): its total time ('total'), the time of a timer (its name in
    the timer table of the log, e.g. 'poisson - phi multigrid'), of a module of TIMER_GROUPS
    (e.g. 'particles - book keeping'), or the sum of a list of these. A timer missing from the
    log counts as 0 in a sum (RAMSES leaves out the timers it did not use); the sum is None
    only if all are missing. timer can also be Other, the sum of the timers outside some
    modules (0 if there are none, None if the log has no timer table). '''
def run_time(run, timer='total'):
    if isinstance(timer, Other):
        if len(run['timers'])==0:
            return None
        return sum(value for name, value in run['timers'].items()
                   if TIMER_GROUPS.get(name, name) not in timer.modules)
    if timer=='total':
        return run['total']
    if isinstance(timer, str) and timer not in GROUP_TIMERS:
        return run['timers'].get(timer)
    names = GROUP_TIMERS[timer] if isinstance(timer, str) else timer
    values = [value for value in (run_time(run, name) for name in names) if value is not None]
    return sum(values) if values else None


''' One timer given as text: (label, timer) with timer as for run_time. 'label=a+b' is the sum of
    the timers a and b, labelled label; 'label=a' the timer a labelled label; 'a' the timer a. '''
def parse_timer(text):
    if '=' not in text:
        return text.strip(), text.strip()
    label, names = text.split('=', 1)
    names = [name.strip() for name in names.split('+')]
    return label.strip(), names[0] if len(names)==1 else names


''' The modules of a setup as timers: {label: ModuleTimer}, then {'other': Other} '''
def module_timers(setup):
    modules = SETUP_MODULES.get(setup, {})
    timers = {label: ModuleTimer(module) for module, label in modules.items()}
    timers['other'] = Other(modules)
    return timers


''' The module of SETUP_MODULES of the setup whose label (as in the figures) is name, e.g. 'gravity -
    multigrid' -> 'poisson - phi multigrid'; the label can be given without its part in brackets
    ('gravity - rho' for 'gravity - rho (CIC)'). None if no label matches. '''
def module_of_label(name, setup):
    for module, label in SETUP_MODULES.get(setup, {}).items():
        if name in (label, label.split(' (')[0]) and name!=module:
            return module
    return None


''' A timer (as for run_time) with the module labels of the setup replaced by their module
    (module_of_label), so that the names shown in the figures can be given as timers '''
def resolve_labels(timer, setup):
    if setup is None or isinstance(timer, Other):
        return timer
    if isinstance(timer, str):
        return module_of_label(timer, setup) or timer
    return [module_of_label(name, setup) or name for name in timer]


''' Names that can be given as timers for the runs, close to name (for a hint when a timer has no
    data): the timers in the logs, the modules of TIMER_GROUPS and the module labels of the setup '''
def close_timer_names(name, runs, setup=None):
    import difflib
    names = {n for run in runs for n in run['timers']} | set(GROUP_TIMERS)
    names |= set(SETUP_MODULES.get(setup, {}).values())
    return difflib.get_close_matches(name, sorted(names), n=3, cutoff=0.5)


''' The timers of a figure as {label: timer} (timer as for run_time), from: a timer (text, see
    parse_timer), a list of timers (text), or a dict {label: timer name or list of timer names}
    (the list summed). E.g. {'total': 'total', 'multigrid': 'poisson - phi multigrid',
    'particles update': ['particles - move', 'particles - synchro']}. The text 'modules' stands for
    the modules of the setup and 'other' (module_timers; setup needed), as with --modules. With the
    setup, the module labels shown in the figures can be used as timer names (module_of_label),
    e.g. 'gravity - multigrid' for 'poisson - phi multigrid'. '''
def timer_specs(timer, setup=None):
    if isinstance(timer, dict):
        return {label: value if isinstance(value, (str, Other)) else list(value) for label, value in timer.items()}
    timers = {}
    for text in ([timer] if isinstance(timer, str) else timer):
        if text=='modules':
            if setup is None:
                raise ValueError("'modules' needs the setup of the benchmark results")
            timers.update(module_timers(setup))
        else:
            label, names = parse_timer(text)
            timers[label] = resolve_labels(names, setup)
    return timers


''' Whether some timers ({label: timer}) come from 'modules' (module_timers) '''
def has_modules(timers):
    return any(isinstance(timer, (ModuleTimer, Other)) for timer in timers.values())


''' The only timer of a figure that takes one timer: (label, timer), see timer_specs; a
    ValueError if several are given '''
def single_timer(timer):
    timers = timer_specs(timer)
    if len(timers)!=1:
        raise ValueError('several timers: give one timer (it can be a sum of timers, label=a+b)')
    return next(iter(timers.items()))


''' Times of all repeats of every MPI×OMP configuration filling the whole node, at one
    resolution, of the total time or of a timer, with the total times of the same repeats:
    {(mpi_procs_per_node, omp_threads): {nodes: (times, total times)}} (numpy arrays).
    MPI-only is the configuration with omp_threads=0. The outliers are always found on the
    total times (see config_times). A timer missing from the log of a run counts as 0: RAMSES
    does not write the timers it (almost) did not use; for a timer, the runs whose log has no
    timer table are left out. A timer in none of the runs of the resolution gives no data ({}). '''
def config_repeats(runs, reso, timer='total'):
    selected = select_full_node_runs(runs, reso)[0]
    # for a timer, the runs whose log has no timer table are left out (unexpected format)
    if timer!='total':
        selected = [run for run in selected if len(run['timers'])>0]
    times = [run_time(run, timer) for run in selected]
    if all(time is None for time in times):
        return {}
    repeats = defaultdict(lambda: ([], []))
    for run, time in zip(selected, times):
        point = repeats[(run['mpi_procs_per_node'], run['omp_threads'], run['nodes'])]
        point[0].append(0. if time is None else time)
        point[1].append(run['total'])
    result = {}
    for (mpi, omp, nnodes), (values, totals) in sorted(repeats.items()):
        result.setdefault((mpi, omp), {})[nnodes] = (np.asarray(values, dtype=float),
                                                     np.asarray(totals, dtype=float))
    return result


''' Average time over the repeats of every MPI×OMP configuration filling the whole node, at
    one resolution, of the total time or of a timer: {(mpi_procs_per_node, omp_threads): {nodes: time}}.
    The repeats more than OUTLIER_FACTOR slower than the fastest one in total time are left out
    (remove_outliers), also for a timer: the time of a timer is the mean over the same repeats as
    the total time. MPI-only is the configuration with omp_threads=0. '''
def config_times(runs, reso, timer='total'):
    times = {}
    for (mpi, omp), values in config_repeats(runs, reso, timer).items():
        for nnodes, (repeats, totals) in values.items():
            label = run_label(runs[0]['setup'], reso, nnodes, mpi, omp)
            keep = remove_outliers(totals, label)
            times.setdefault((mpi, omp), {})[nnodes] = np.mean(repeats[keep]) if len(keep)>0 else np.nan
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
