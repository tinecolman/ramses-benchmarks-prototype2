'''
Reducing the times of the repeats of a configuration, from the runs of the benchmark results
(see results.load_results), and the timers of RAMSES summed into modules (see timer_modules.md).

Moved from visu/io_timings.py (outlier filter, process_times, labels) and
visu/openmp_nthreads_execution_time.py (select_full_node_runs).
'''

import argparse
import os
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


#--------- Modules ------------------------------------------------------------------------------

# The table of the timers of RAMSES and the modules they belong to, read from timer_modules.md (see
# that file), or from another file with use_timer_table:
#   MODULE_COLORS {module: color or None}, in the order of the figures (stacks, legends)
#   TIMER_MODULES {timer: module}
#   TIMER_KINDS   {timer: 'compute', 'communication' or 'mixed'}
# (filled in place, so that modules importing them see another table too)
TIMER_TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timer_modules.md')
MODULE_COLORS = {}
TIMER_MODULES = {}
TIMER_KINDS = {}
KINDS = ('compute', 'communication', 'mixed')
# a module is shown in the figures with modules if it takes at least this fraction of the total
# time in some run of the figure (select_modules); the others are summed into 'other'
MODULE_THRESHOLD = 0.05


''' The markdown tables of a file: {name of the first column: rows}, a row being the list of its
    cells (the header and the separator line left out) '''
def read_markdown_tables(path):
    tables = {}
    rows = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line.startswith('|'):
                rows = None
                continue
            cells = [cell.strip() for cell in line.strip('|').split('|')]
            if rows is None:
                rows = tables.setdefault(cells[0].lower(), [])
            elif not all(set(cell) <= set('-: ') for cell in cells):
                rows.append(cells)
    return tables


''' Use the table of timers and modules of the file path (markdown, see timer_modules.md): a table
    with the columns module | color and a table with the columns timer | module | kind '''
def use_timer_table(path):
    global TIMER_TABLE
    tables = read_markdown_tables(path)
    if 'module' not in tables or 'timer' not in tables:
        raise ValueError(f'{path}: a table "| module | color |" and a table "| timer | module | kind |" are needed')
    colors, modules, kinds = {}, {}, {}
    for row in tables['module']:
        colors[row[0]] = row[1] if len(row)>1 and row[1] else None
    for row in tables['timer']:
        if len(row)<3 or row[2] not in KINDS:
            raise ValueError(f'{path}: timer row {" | ".join(row)}: give timer | module | kind, '
                             f'kind one of {", ".join(KINDS)}')
        modules[row[0]], kinds[row[0]] = row[1], row[2]
        # a module without a row in the module table comes after the others, without a color
        colors.setdefault(row[1], None)
    for table, values in [(MODULE_COLORS, colors), (TIMER_MODULES, modules), (TIMER_KINDS, kinds)]:
        table.clear()
        table.update(values)
    TIMER_TABLE = path


use_timer_table(TIMER_TABLE)


''' argparse action of --timer-table: use the table of the file given (use_timer_table) '''
class TimerTableAction(argparse.Action):
    def __call__(self, parser, namespace, path, option_string=None):
        try:
            use_timer_table(path)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        setattr(namespace, self.dest, path)


''' Command line option --timer-table, shared by the scripts that use the modules '''
def add_timer_table_argument(parser):
    parser.add_argument('--timer-table', action=TimerTableAction, metavar='FILE',
                        help='table of the timers and their modules, instead of gather/timer_modules.md '
                             '(see that file)')


''' Module of a timer of the log: from the table; a module itself for the name of a module; for a
    timer that is not in the table, the part of its name before ' - ' (e.g. 'rt' for
    'rt - chemistry'), with a warning '''
def module_of(timer):
    module = TIMER_MODULES.get(timer)
    if module is None and timer in MODULE_COLORS:
        return timer
    if module is None:
        module = timer.split(' - ')[0].strip()
        _warn_once(f"WARNING: timer '{timer}' is not in the timer table ({TIMER_TABLE}), "
                   f"counted in module '{module}'")
    return module


''' Kind of a timer of the log: 'compute', 'communication' or 'mixed' ('mixed' if not in the table) '''
def timer_kind(timer):
    return TIMER_KINDS.get(timer, 'mixed')


''' Whether name is a module of the table '''
def is_module(name):
    return name in MODULE_COLORS


''' The modules in the order of the table, the modules that are not in it after them, sorted '''
def order_modules(modules):
    order = list(MODULE_COLORS)
    return sorted(dict.fromkeys(modules), key=lambda m: (order.index(m), '') if m in order else (len(order), m))


''' The timers of a run summed per module: {module: time} '''
def group_timers(timers):
    grouped = defaultdict(float)
    for name, value in timers.items():
        grouped[module_of(name)] += value
    return dict(grouped)


''' The modules shown separately in the figures of the runs (several benchmark results together,
    so that their figures show the same modules): those that take at least threshold of the total
    time in some run, in the order of the table '''
def select_modules(runs, threshold=None):
    threshold = MODULE_THRESHOLD if threshold is None else threshold
    shares = {}
    for run in runs:
        if not run['timers'] or not run['total']:
            continue
        for module, value in group_timers(run['timers']).items():
            shares[module] = max(shares.get(module, 0.), value/run['total'])
    return order_modules(module for module, share in shares.items() if share>=threshold)


''' A module used as a timer (from 'modules', see timer_specs): its name, marked so that the file
    names can say 'modules' instead of listing them all '''
class ModuleTimer(str):
    pass


''' 'other' of some modules, as a timer: the sum of all timers that are not in the given modules
    (module_of), as in the time per module figure '''
class Other:
    def __init__(self, modules):
        self.modules = tuple(modules)

    def __eq__(self, other):
        return isinstance(other, Other) and other.modules==self.modules

    def __hash__(self):
        return hash(('other',)+self.modules)

    def __repr__(self):
        return 'other'


''' Time of a run (None if absent): its total time ('total'), the time of a module (sum of its
    timers, see module_of, e.g. 'particles - update'), of a timer (its name in the timer table of the
    log, e.g. 'particles - move'), or the sum of a list of these. A name of the table of modules is a
    module; another name is a timer of the log if the log has it, otherwise a module of the timers
    that are not in the table (e.g. 'rt'). A timer missing from the log counts as 0 in a sum (RAMSES
    leaves out the timers it did not use); the sum is None only if all are missing. timer can also
    be Other, the sum of the timers outside some modules (0 if there are none, None if the log has no
    timer table). '''
def run_time(run, timer='total'):
    if isinstance(timer, Other):
        if len(run['timers'])==0:
            return None
        return sum(value for name, value in run['timers'].items() if module_of(name) not in timer.modules)
    if timer=='total':
        return run['total']
    if isinstance(timer, str):
        if not is_module(timer) and timer in run['timers']:
            return run['timers'][timer]
        values = [value for name, value in run['timers'].items() if module_of(name)==timer]
        return sum(values) if values else None
    values = [value for value in (run_time(run, name) for name in timer) if value is not None]
    return sum(values) if values else None


''' One timer given as text: (label, timer) with timer as for run_time. 'label=a+b' is the sum of
    the timers a and b, labelled label; 'label=a' the timer a labelled label; 'a' the timer a. '''
def parse_timer(text):
    if '=' not in text:
        return text.strip(), text.strip()
    label, names = text.split('=', 1)
    names = [name.strip() for name in names.split('+')]
    return label.strip(), names[0] if len(names)==1 else names


''' Modules as timers: {module: ModuleTimer}, then {'other': Other}. modules: the modules to show
    (in the order of the table), or None for those selected from the runs (select_modules) '''
def module_timers(runs=None, modules=None):
    if modules is None:
        if runs is None:
            raise ValueError("'modules' needs the runs, to select the modules to show")
        modules = select_modules(runs)
    modules = order_modules(modules)
    timers = {module: ModuleTimer(module) for module in modules}
    timers['other'] = Other(modules)
    return timers


''' A timer (as for run_time) with a module given without its part in brackets replaced by the
    module, e.g. 'gravity - rho' -> 'gravity - rho (CIC)' '''
def resolve_labels(timer):
    if isinstance(timer, Other):
        return timer
    if isinstance(timer, list):
        return [resolve_labels(name) for name in timer]
    if timer=='total' or is_module(timer):
        return timer
    return next((module for module in MODULE_COLORS if module.split(' (')[0]==timer), timer)


''' Names that can be given as timers for the runs, close to name (for a hint when a timer has no
    data): the timers in the logs and the modules '''
def close_timer_names(name, runs):
    import difflib
    names = {n for run in runs for n in run['timers']} | set(MODULE_COLORS)
    return difflib.get_close_matches(name, sorted(names), n=3, cutoff=0.5)


''' The timers of a figure as {label: timer} (timer as for run_time), from: a timer (text, see
    parse_timer), a list of timers (text), or a dict {label: timer name or list of timer names}
    (the list summed). E.g. {'total': 'total', 'multigrid': 'gravity - multigrid',
    'move': 'particles - move'}. The text 'modules' stands for the modules and 'other'
    (module_timers), as with --modules: the modules given, or those selected from the runs (all
    runs of the figure). A module can be given without its part in brackets (resolve_labels). '''
def timer_specs(timer, runs=None, modules=None):
    if isinstance(timer, dict):
        return {label: value if isinstance(value, (str, Other)) else list(value) for label, value in timer.items()}
    timers = {}
    for text in ([timer] if isinstance(timer, str) else timer):
        if text=='modules':
            timers.update(module_timers(runs, modules))
        else:
            label, names = parse_timer(text)
            timers[label] = resolve_labels(names)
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
