'''
All checks of one benchmark results folder at once, each in its own section:
  inspect runs inspect_runs.py     figures of the time of every repeat, one per resolution
                                   (written to the output folder, -o)
  completion  check_completion.py  runs that did not complete, and why
  physics     check_physics.py     completed runs that computed another simulation
  binding     check_binding.py     processes or threads that shared cores
  slow runs   check_slow_runs.py   slow repeats classified, suspect nodes
The logs are read once for the text checks. Each check can also be run on its own, with its
own options.

Usage:
    python3 validate.py <benchmark results folder> [-o <figures folder>] [--no-figures] [--tol 1e-3]
'''

import argparse

from colors import bold, cyan
from runs import load_runs, results_setup
import inspect_runs
import check_completion
import check_physics
import check_binding
import check_slow_runs


def section(title):
    print(bold(cyan(f"\n{'='*30} {title} {'='*30}\n")))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    parser.add_argument('-o', '--outdir', default='.',
                        help='folder for the inspect runs figures (default: current folder)')
    parser.add_argument('--no-figures', action='store_true', help='skip the inspect runs figures')
    parser.add_argument('--tol', type=float, default=0.,
                        help='check_physics: largest relative difference accepted (default: 0)')
    args = parser.parse_args()

    runs = load_runs(args.results_dir)
    print(bold(args.results_dir))
    if not args.no_figures:
        section('inspect runs')
        inspect_runs.plot(args.results_dir, outdir=args.outdir)
    section('completion')
    check_completion.report(runs)
    section('physics')
    check_physics.report(runs, args.tol)
    section('binding')
    check_binding.report(runs)
    section('slow runs')
    check_slow_runs.report(runs, results_setup(args.results_dir))


if __name__=='__main__':
    main()
