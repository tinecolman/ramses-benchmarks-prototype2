'''
All figures of one or more benchmark results folders, each in its own folder <outdir>/<results folder name>/:
  inspect runs   all            (validation/inspect_runs.py, one figure per resolution, all resolutions)
  speedup        best           (openmp_speedup.py, one figure per resolution)
  OpenMP configs (heatmap)      (openmp_configs.py, one figure per resolution)
  strong scaling best           (strong_scaling.py, one figure per resolution)
  weak scaling   best           (weak_scaling.py, standard series)
For benchmark results without OpenMP runs, inspect runs, strong scaling (which then shows
MPI-only) and the MPI-only weak scaling are made. The other
versions (--configs all) and the combined strong and weak scaling figure
(scaling_combo.py) are made by running these scripts directly.

Example (from any folder):
    python analysis/all_figures.py $ARCHIVE/benchmark_*_lumi_* -o $ARCHIVE/figures
'''

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'validation'))
import inspect_runs  # noqa: E402
import openmp_speedup  # noqa: E402
import openmp_configs  # noqa: E402
import strong_scaling  # noqa: E402
import weak_scaling  # noqa: E402
from results import load_results  # noqa: E402

# (module with plot(results_dir, ..., outdir=..., timer=..., runs=...), the extra keyword
#  arguments of every figure for benchmark results with OpenMP runs, the same for those without)
FIGURES = [
    # the raw data, all resolutions, for benchmark results with and without OpenMP runs
    (inspect_runs, [{}], [{}]),
    (openmp_speedup, [{'configs': 'best'}], []),
    (openmp_configs, [{}], []),
    (strong_scaling, [{'configs': 'best'}], [{'configs': 'best'}]),
    (weak_scaling, [{'configs': 'best'}], [{'configs': 'mpi'}]),
]


''' Make all figures of the benchmark results in <outdir>/<results folder name>/. Returns the file names. '''
def plot(results_dir, outdir='.', timer='total'):
    results_outdir = os.path.join(outdir, os.path.basename(os.path.normpath(results_dir)))
    # the logs are read once, for all figures
    runs = load_results(results_dir)
    has_openmp = any(run['omp_threads']>0 for run in runs)
    fig_names = []
    for module, figures_openmp, figures_mpi in FIGURES:
        for kwargs in figures_openmp if has_openmp else figures_mpi:
            fig_names += module.plot(results_dir, outdir=results_outdir, timer=timer, runs=runs, **kwargs)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dirs', nargs='+',
                        help='benchmark results folders: benchmark_<branch>_<date>_<commit>_<cluster>_<setup>')
    parser.add_argument('-o', '--outdir', required=True, help='folder for the figures, one subfolder per benchmark results folder')
    parser.add_argument('-t', '--timer', default='total',
                        help="timer to analyse, e.g. 'poisson - phi multigrid' (default: total time)")
    args = parser.parse_args()
    total = 0
    for results_dir in args.results_dirs:
        total += len(plot(results_dir, args.outdir, args.timer))
    print(f'{total} figures written to {args.outdir}')
    sys.exit(0 if total else 1)
