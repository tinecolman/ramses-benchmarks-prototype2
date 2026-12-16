'''
Check that the runs of one benchmark results folder computed the same simulation: the
physical diagnostics RAMSES prints at every step must not depend on the configuration
(nodes, MPI processes, OpenMP threads). Timings are not checked here (see inspect_runs).

1. Completion: the runs without 'Run completed' in their log, with the last line of the log
   and the first error line of the slurm error file, which usually tell why.
2. Per resolution, every completed run is compared with a reference run, the first
   MPI-only run. The configurations that differ are listed with these numbers (the
   largest over their repeats):
     steps       number of fine steps
     t,dt,a      time, time step and expansion factor of the fine steps
     epot,ekin   potential and kinetic energy of the main steps
     mg error    error of the multigrid Poisson solver (only setups with gravity)
     mg iter     number of multigrid solves that took another number of iterations
     |mcons|, |econs|  mass and energy conservation errors, the largest over the run
   t,dt,a, epot,ekin and mg error are the largest relative difference over the steps,
   e.g. 1e-03 when the values differ in the third digit. A run differs if one of these
   is above the tolerance (by default 0: the printed values must be the same), or if
   its number of steps or multigrid iterations differs. The conservation errors are
   not compared; their largest value is printed per resolution.

Usage:
    python3 check_physics.py <benchmark results folder> [-p 'reso1024*'] [--tol 1e-3] [--all]
'''

import argparse
import re
import sys
from collections import defaultdict

from runs import find_runs, config_label, config_order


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


''' Largest absolute value of one column of a sequence, None if the sequence is empty '''
def largest_value(seq, column):
    return max((abs(entry[column]) for entry in seq), default=None)


''' Comparison of one run with the reference run, as a dict of numbers (see the module doc) '''
def compare(run, ref):
    d, r = run['diagnostics'], ref['diagnostics']
    return {'steps': len(d['fine']),
            't,dt,a': max_relative_difference(d['fine'], r['fine'], (0, 1, 2)),
            'epot,ekin': max_relative_difference(d['main'], r['main'], (2, 3)),
            'mg error': max_relative_difference(d['multigrid'], r['multigrid'], (1,)),
            'mg iter': iteration_differences(d['multigrid'], r['multigrid']) if r['multigrid'] else None,
            '|mcons|': largest_value(d['main'], 0),
            '|econs|': largest_value(d['main'], 1)}


# lines of a slurm error file that tell why a run stopped
ERROR_LINE = re.compile(r'error|CANCELLED|killed|Abort|Terminated|TIME LIMIT', re.IGNORECASE)


''' Why a run did not complete, in one line: the last line of its log (often a RAMSES message
    such as 'Increase ngridmax') and the first error line of its slurm error file '''
def failure_reason(run):
    log_lines = [line.strip() for line in run['text'].splitlines() if line.strip()]
    reason = f"log ends with '{log_lines[-1] if log_lines else ''}'"
    if run['err'] is not None:
        with open(run['err']) as f:
            # the spank plugin warnings of some clusters (Leonardo) are not about the run
            errors = [line.strip() for line in f if ERROR_LINE.search(line) and 'spank' not in line]
        if errors:
            reason += f", slurm: '{errors[0]}'"
    return reason[:160]


''' Print the number of completed runs and why the others stopped '''
def print_completion(runs):
    failed = [run for run in runs if not run['completed']]
    print(f'{len(runs)} runs, {len(runs)-len(failed)} completed')
    for run in failed:
        print(f"  NOT COMPLETED {run['run_dir']} job {run['job']}: {failure_reason(run)}")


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
           ('mg error', 'relative'), ('mg iter', 'count'), ('|mcons|', 'value'), ('|econs|', 'value')]


''' True if the run computed another simulation than the reference: another number of steps,
    of multigrid iterations, or values that differ by more than the tolerance '''
def differs(comparison, ref_comparison, tol):
    if comparison['steps']!=ref_comparison['steps']:
        return True
    if comparison['mg iter'] not in (None, 0):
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

    print(f"\n== resolution {reso}: {len(runs)} completed runs in {len(by_config)} configurations, "
          f"reference {ref['run_dir']} job {ref['job']}")
    if differing:
        print(f'  {len(differing)} configurations DIFFER from the reference: {", ".join(differing)}')
    else:
        print(f"  all identical to the reference ({ref_comparison['steps']} steps)")
    conservation = [c for comparisons in by_config.values() for c in comparisons]
    for name in ('|mcons|', '|econs|'):
        values = [c[name] for c in conservation if c[name] is not None]
        if values:
            print(f'  {name} up to {max(values):.0e}')
    labels = by_config if show_all else differing
    if labels:
        print_table([config_row(label, by_config[label]) for label in labels])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    parser.add_argument('-p', '--pattern', default='*',
                        help="glob on the run directories, e.g. 'reso1024*' (default: all)")
    parser.add_argument('--tol', type=float, default=0.,
                        help='largest relative difference accepted (default: 0, the printed '
                             'values must be the same)')
    parser.add_argument('--all', action='store_true',
                        help='print the table for all configurations, not only those that differ')
    args = parser.parse_args()

    runs = sorted(find_runs(args.results_dir, args.pattern), key=config_order)
    if not runs:
        sys.exit(f'No run logs in {args.results_dir} matching {args.pattern}')
    for run in runs:
        run['completed'] = 'Run completed' in run['text']
        run['diagnostics'] = read_diagnostics(run['text'])
    print_completion(runs)

    by_reso = defaultdict(list)
    for run in runs:
        if run['completed']:
            by_reso[run['resolution']].append(run)
    for reso, reso_runs in by_reso.items():
        print_resolution(reso, reso_runs, args.tol, args.all)


if __name__=='__main__':
    main()
