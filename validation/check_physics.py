'''
Check that the completed runs of one benchmark results folder computed the same simulation:
the physical diagnostics RAMSES prints at every step must not depend on the configuration
(nodes, MPI processes, OpenMP threads). Runs that did not complete are left out (see
check_completion.py), and timings are not checked here (see inspect_runs.py).

Per resolution, every completed run is compared with a reference run, the first MPI-only
run. The configurations that differ are listed with these numbers (the largest over their
repeats):
    steps       number of fine steps
    t,dt,a      time, time step and expansion factor of the fine steps
    epot,ekin   potential and kinetic energy of the main steps
    mg error    error of the multigrid Poisson solver (only setups with gravity)
    mg iter     number of multigrid solves that took another number of iterations
    mcons,econs mass and energy conservation errors of the main steps
t,dt,a, epot,ekin and mg error are the largest relative difference over the steps, e.g.
1e-03 when the values differ in the third digit. mcons,econs is the largest absolute
difference: these are relative errors themselves, and when they are at round-off level
(e.g. 1e-12 for sedov) they differ between decompositions of the domain, so differences
below ROUNDOFF (1e-8) are accepted. A run differs if one of these is above the tolerance
(by default 0: the printed values must be the same), or if its number of steps or multigrid
iterations differs.

Usage:
    python3 check_physics.py <benchmark results folder> [--tol 1e-3] [--all]
'''

import argparse
import re
from collections import defaultdict

from colors import red, green, yellow, bold
from runs import load_runs, config_label, is_completed


# diagnostics printed by RAMSES, every line gives one entry of the run's sequence
FINE_STEP = re.compile(r'Fine step=\s*\d+ t=\s*(\S+) dt=\s*(\S+) a=\s*(\S+)')
MAIN_STEP = re.compile(r'Main step=\s*\d+ mcons=\s*(\S+) econs=\s*(\S+) epot=\s*(\S+) ekin=\s*(\S+)')
MULTIGRID = re.compile(r'==> Level=\s*\d+ Step=\s*(\d+) Error=\s*(\S+)')


''' The diagnostics of a log as lists of float tuples, one per printed line:
    fine: (t, dt, a), main: (mcons, econs, epot, ekin), multigrid: (iterations, error) '''
def read_diagnostics(text):
    def floats(pattern):
        return [tuple(float(x) for x in match) for match in pattern.findall(text)]
    return {'fine': floats(FINE_STEP), 'main': floats(MAIN_STEP), 'multigrid': floats(MULTIGRID)}


''' Largest relative difference between two sequences of tuples, over the given columns of
    the tuples; None if both are empty, infinity if their lengths differ '''
def max_relative_difference(seq, ref, columns):
    if len(seq)!=len(ref):
        return float('inf')
    largest = None
    for entry, ref_entry in zip(seq, ref):
        for c in columns:
            a, b = entry[c], ref_entry[c]
            scale = max(abs(a), abs(b))
            diff = abs(a-b)/scale if scale>0 else 0.
            largest = diff if largest is None else max(largest, diff)
    return largest


''' Number of multigrid solves with another number of iterations than in the reference '''
def iteration_differences(seq, ref):
    if len(seq)!=len(ref):
        return float('inf')
    return sum(entry[0]!=ref_entry[0] for entry, ref_entry in zip(seq, ref))


# differences of the conservation errors below this are round-off
ROUNDOFF = 1e-8


''' Largest absolute difference between two sequences of tuples, over the given columns;
    None if both are empty, infinity if their lengths differ '''
def max_absolute_difference(seq, ref, columns):
    if len(seq)!=len(ref):
        return float('inf')
    return max((abs(entry[c]-ref_entry[c]) for entry, ref_entry in zip(seq, ref) for c in columns),
               default=None)


''' Comparison of one run with the reference run, as a dict of numbers (see the module doc) '''
def compare(run, ref):
    d, r = run['diagnostics'], ref['diagnostics']
    return {'steps': len(d['fine']),
            't,dt,a': max_relative_difference(d['fine'], r['fine'], (0, 1, 2)),
            'epot,ekin': max_relative_difference(d['main'], r['main'], (2, 3)),
            'mg error': max_relative_difference(d['multigrid'], r['multigrid'], (1,)),
            'mg iter': iteration_differences(d['multigrid'], r['multigrid']) if r['multigrid'] else None,
            'mcons,econs': max_absolute_difference(d['main'], r['main'], (0, 1))}


''' A number of the comparison as text: '-' if the setup does not print it '''
def number_text(value, kind):
    if value is None:
        return '-'
    if value==float('inf'):
        return 'other length'
    if kind=='count':
        return str(value)
    return f'{value:.0e}' if value>0 else '0'


# numbers of the comparison of a run with the reference (see compare), with their kind
COLUMNS = [('steps', 'count'), ('t,dt,a', 'relative'), ('epot,ekin', 'relative'),
           ('mg error', 'relative'), ('mg iter', 'count'), ('mcons,econs', 'absolute')]


''' True if the run computed another simulation than the reference: another number of steps,
    of multigrid iterations, or values that differ by more than the tolerance '''
def differs(comparison, ref_comparison, tol):
    if comparison['steps']!=ref_comparison['steps']:
        return True
    if comparison['mg iter'] not in (None, 0):
        return True
    if comparison['mcons,econs'] is not None and comparison['mcons,econs']>max(tol, ROUNDOFF):
        return True
    return any(comparison[name] is not None and comparison[name]>tol
               for name in ('t,dt,a', 'epot,ekin', 'mg error'))


''' Row of the table for the repeats of one configuration: for each number the largest over the
    repeats, except steps: the numbers of steps of all repeats, e.g. 21/20 '''
def config_row(label, comparisons):
    row = [label, str(len(comparisons))]
    for name, kind in COLUMNS:
        if name=='steps':
            row.append('/'.join(str(n) for n in sorted({c['steps'] for c in comparisons}, reverse=True)))
        else:
            values = [c[name] for c in comparisons if c[name] is not None]
            row.append(number_text(max(values) if values else None, kind))
    return row


def print_table(rows):
    header = ['config', 'runs'] + [name for name, _ in COLUMNS]
    widths = [max(len(row[i]) for row in [header]+rows) for i in range(len(header))]
    for row in [header]+rows:
        print('  ' + '  '.join(cell.ljust(width) for cell, width in zip(row, widths)))


''' Print the comparison of the completed runs of one resolution with its reference run: the
    table of the configurations that differ (all configurations if show_all) '''
def print_resolution(reso, runs, tol, show_all):
    mpi_only = [run for run in runs if run['omp_threads']==0]
    ref = (mpi_only or runs)[0]
    ref_comparison = compare(ref, ref)
    by_config = defaultdict(list)
    for run in runs:
        by_config[config_label(run)].append(compare(run, ref))
    differing = [label for label, comparisons in by_config.items()
                 if any(differs(c, ref_comparison, tol) for c in comparisons)]

    print(f"\n{bold(f'== resolution {reso}')}: {len(runs)} completed runs in {len(by_config)} configurations, "
          f"reference {ref['run_dir']} job {ref['job']}")
    if differing:
        print(red(f'  {len(differing)} configurations DIFFER from the reference: {", ".join(differing)}'))
    else:
        print(green(f"  all the same as the reference ({ref_comparison['steps']} steps)"))
    labels = by_config if show_all else differing
    if labels:
        print_table([config_row(label, by_config[label]) for label in labels])


''' Print the comparison of the completed runs with the reference run of their resolution '''
def report(runs, tol=0., show_all=False):
    completed = [run for run in runs if is_completed(run)]
    print(f'{len(completed)} completed runs of {len(runs)}'
          + (yellow(' (see check_completion.py for the others)') if len(completed)<len(runs) else ''))
    by_reso = defaultdict(list)
    for run in completed:
        run['diagnostics'] = read_diagnostics(run['text'])
        by_reso[run['resolution']].append(run)
    for reso, reso_runs in by_reso.items():
        print_resolution(reso, reso_runs, tol, show_all)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    parser.add_argument('--tol', type=float, default=0.,
                        help='largest relative difference accepted (default: 0, the printed '
                             'values must be the same)')
    parser.add_argument('--all', action='store_true',
                        help='print the table for all configurations, not only those that differ')
    args = parser.parse_args()
    report(load_runs(args.results_dir), args.tol, args.all)


if __name__=='__main__':
    main()
