'''
Check that the completed runs of one benchmark results folder computed the same simulation:
the physical diagnostics RAMSES prints at every step must not depend on the configuration
(nodes, MPI processes, OpenMP threads). Runs that did not complete are left out (see
check_completion.py), and timings are not checked here (see inspect_runs.py).

Per resolution, every completed run is compared with a reference run, the first MPI-only
run, on these quantities:
    steps       number of fine steps
    time steps  time t, time step dt and expansion factor a of every fine step
    energies    potential, kinetic and internal energy of every main step (eint only for the
                setups that print it)
    multigrid   number of iterations and error of every multigrid solve (setups with gravity)
    grids       number of grids per level of the AMR tree (mesh structure printed before every
                main step)
For every configuration that differs, the report gives the number of repeats that differ and,
per quantity, the largest difference over them in words: where (step, level), the value and
the value of the reference, and the relative difference, e.g.
    64n 128 MPI-only: 3 of 3 repeats differ
      grids: main step 3, level 11: 109729 grids instead of 109734 (relative difference 5e-05)
A run differs if a relative difference is above the tolerance (by default 0: the printed values
must be the same), or if its number of steps, of printed values, of multigrid iterations or of
AMR levels differs. The conservation errors mcons and econs are not compared: they are
relative errors themselves, at round-off level for sedov, where they differ between
decompositions of the domain.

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
# the energies of a main step: epot, ekin, and eint for the setups that print it
MAIN_STEP = re.compile(r'Main step=\s*\d+ mcons=\s*\S+ econs=\s*\S+ epot=\s*(\S+) ekin=\s*(\S+)(?: eint=\s*(\S+))?')
# a line of a mesh structure: level and its number of grids
MESH_LEVEL = re.compile(r'^\s*Level\s+(\d+) has\s+(\d+) grids', re.M)
# a multigrid solve: level, number of iterations, error
MULTIGRID = re.compile(r'==> Level=\s*(\d+) Step=\s*(\d+) Error=\s*(\S+)')


''' The mesh structures of a log, one per print: tuples of (level, number of grids). The
    lines of the levels of one structure follow each other. '''
def read_meshes(text):
    meshes = []
    previous_end = None
    for match in MESH_LEVEL.finditer(text):
        # a level line right after the previous one (only its newline between) continues the structure
        if previous_end is None or text[previous_end:match.start()].strip():
            meshes.append([])
        meshes[-1].append((int(match.group(1)), int(match.group(2))))
        previous_end = match.end()
        # skip the rest of the line (the grids per process)
        newline = text.find('\n', previous_end)
        previous_end = len(text) if newline<0 else newline
    return [tuple(mesh) for mesh in meshes]


''' The diagnostics of a log as lists of tuples, one per printed line: fine: (t, dt, a),
    main: (epot, ekin[, eint]), multigrid: (level, iterations, error), meshes: ((level, grids), ...) '''
def read_diagnostics(text):
    def floats(pattern):
        return [tuple(float(x) for x in match if x!='') for match in pattern.findall(text)]
    return {'fine': floats(FINE_STEP), 'main': floats(MAIN_STEP), 'multigrid': floats(MULTIGRID),
            'meshes': read_meshes(text)}


FINE_NAMES = ('t', 'dt', 'a')
MAIN_NAMES = ('epot', 'ekin', 'eint')


''' Relative difference of two values (0 if both are 0) '''
def relative(a, b):
    scale = max(abs(a), abs(b))
    return abs(a-b)/scale if scale>0 else 0.


''' Name of the mesh structure of index i: the first one is printed before the first step,
    the others before every main step '''
def mesh_name(i):
    return 'initial mesh' if i==0 else f'main step {i}'


''' Largest relative difference of the values of two sequences of tuples, as (difference,
    explanation), None if they are the same. names: the name of every column of the tuples (None
    to skip it); place(i, entry): where the entry i is printed, e.g. 'fine step 3' '''
def largest_difference(seq, ref, names, place):
    largest = None
    for i, (entry, ref_entry) in enumerate(zip(seq, ref)):
        for c, name in enumerate(names):
            if name is None or c>=len(entry) or c>=len(ref_entry):
                continue
            diff = relative(entry[c], ref_entry[c])
            if diff>0 and (largest is None or diff>largest[0]):
                largest = (diff, f'{name} at {place(i, entry)}: {entry[c]:.6g} instead of {ref_entry[c]:.6g}')
    return largest


''' Largest relative difference of the number of grids of a level, as (difference, explanation),
    None if the same; difference None if the levels differ '''
def mesh_difference(seq, ref):
    largest = None
    for i, (mesh, ref_mesh) in enumerate(zip(seq, ref)):
        if [level for level, _ in mesh]!=[level for level, _ in ref_mesh]:
            return (None, f'{mesh_name(i)}: levels 1 to {mesh[-1][0]} instead of 1 to {ref_mesh[-1][0]}')
        for (level, n), (_, n_ref) in zip(mesh, ref_mesh):
            diff = relative(n, n_ref)
            if diff>0 and (largest is None or diff>largest[0]):
                largest = (diff, f'{mesh_name(i)}, level {level}: {n} grids instead of {n_ref}')
    return largest


''' The differences of one run with the reference: a list of (quantity, relative difference,
    explanation), the largest difference of each quantity that differs. A relative difference of
    None is a difference that no tolerance accepts (another number of steps, of printed values,
    of multigrid iterations or of AMR levels). '''
def compare(run, ref):
    d, r = run['diagnostics'], ref['diagnostics']
    found = []
    if len(d['fine'])!=len(r['fine']):
        found.append(('steps', None, f"{len(d['fine'])} fine steps instead of {len(r['fine'])}"))
    largest = largest_difference(d['fine'], r['fine'], FINE_NAMES, lambda i, entry: f'fine step {i}')
    if largest:
        found.append(('time steps', *largest))

    if len(d['main'])!=len(r['main']):
        found.append(('energies', None, f"{len(d['main'])} main steps printed instead of {len(r['main'])}"))
    else:
        largest = largest_difference(d['main'], r['main'], MAIN_NAMES, lambda i, entry: f'main step {i+1}')
        if largest:
            found.append(('energies', *largest))

    if len(d['multigrid'])!=len(r['multigrid']):
        found.append(('multigrid', None, f"{len(d['multigrid'])} multigrid solves instead of {len(r['multigrid'])}"))
    else:
        other = [i for i, (entry, ref_entry) in enumerate(zip(d['multigrid'], r['multigrid']))
                 if entry[1]!=ref_entry[1]]
        if other:
            i = other[0]
            found.append(('multigrid', None, f"{len(other)} of {len(r['multigrid'])} solves took another number "
                          f"of iterations, the first: solve {i+1} (level {d['multigrid'][i][0]:.0f}), "
                          f"{d['multigrid'][i][1]:.0f} iterations instead of {r['multigrid'][i][1]:.0f}"))
        largest = largest_difference(d['multigrid'], r['multigrid'], (None, None, 'error'),
                                     lambda i, entry: f'solve {i+1} (level {entry[0]:.0f})')
        if largest:
            found.append(('multigrid', *largest))

    if len(d['meshes'])!=len(r['meshes']):
        found.append(('grids', None, f"{len(d['meshes'])} mesh structures printed instead of {len(r['meshes'])}"))
    else:
        largest = mesh_difference(d['meshes'], r['meshes'])
        if largest:
            found.append(('grids', *largest))
    return found


''' The differences of a run that the tolerance does not accept '''
def significant(found, tol):
    return [(name, diff, text) for name, diff, text in found if diff is None or diff>tol]


''' Print the comparison of the completed runs of one resolution with its reference run: for
    every configuration that differs, the number of its repeats that differ and, per quantity,
    the largest difference over them, with where it is and the values; with show_all also the
    configurations that are the same '''
def print_resolution(reso, runs, tol, show_all):
    mpi_only = [run for run in runs if run['omp_threads']==0]
    ref = (mpi_only or runs)[0]
    by_config = defaultdict(list)
    for run in runs:
        by_config[config_label(run)].append(significant(compare(run, ref), tol))
    differing = [label for label, found in by_config.items() if any(found)]

    print(f"\n{bold(f'== resolution {reso}')}: {len(runs)} completed runs in {len(by_config)} configurations, "
          f"reference {ref['run_dir']} job {ref['job']}")
    if differing:
        print(red(f'  {len(differing)} configurations DIFFER from the reference'))
    else:
        print(green(f"  all the same as the reference ({len(ref['diagnostics']['fine'])} fine steps)"))
    for label, found in by_config.items():
        repeats = [f for f in found if f]
        if not repeats:
            if show_all:
                print(f'  {label}: the same ({len(found)} repeats)')
            continue
        print(f"  {red(label)}: {len(repeats)} of {len(found)} repeats differ")
        # per quantity, the largest difference over the repeats (a difference without size first)
        worst = {}
        for f in repeats:
            for name, diff, text in f:
                key = float('inf') if diff is None else diff
                if (name, diff is None) not in worst or key>worst[(name, diff is None)][0]:
                    worst[(name, diff is None)] = (key, diff, text)
        for (name, _), (_, diff, text) in worst.items():
            size = '' if diff is None else f' (relative difference {diff:.0e})'
            print(f'    {name}: {text}{size}')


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
                        help='also list the configurations that are the same')
    args = parser.parse_args()
    report(load_runs(args.results_dir), args.tol, args.all)


if __name__=='__main__':
    main()
