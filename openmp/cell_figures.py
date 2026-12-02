'''
All figures of one or more cells, each cell in its own folder <outdir>/<cell folder name>/:
  inspect runs   all            (inspect_runs.py, one figure per resolution, all resolutions)
  speedup        best           (speedup.py, one figure per resolution)
  heatmap                       (speedup_heatmap.py, one figure per resolution)
  strong scaling best           (strong_scaling.py, one figure per resolution)
  weak scaling   best           (weak_scaling.py, standard series)
For a cell without OpenMP runs, the MPI-only versions are made instead. The other
versions (--configs all) and the combined strong and weak scaling figure
(scaling_combo.py) are made by running these scripts directly.

Example (from any folder):
    python openmp/cell_figures.py $ARCHIVE/benchmark_*_lumi_* -o $ARCHIVE/figures
'''

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
import inspect_runs  # noqa: E402
import speedup  # noqa: E402
import speedup_heatmap  # noqa: E402
import strong_scaling  # noqa: E402
import weak_scaling  # noqa: E402
from cell import load_cell  # noqa: E402

# (module with plot(cell_dir, ..., outdir=..., timer=..., runs=...), the extra keyword
#  arguments of every figure for a cell with OpenMP runs, the same for a cell without)
FIGURES = [
    # the raw data, all resolutions, for cells with and without OpenMP runs
    (inspect_runs, [{}], [{}]),
    (speedup, [{'configs': 'best'}], []),
    (speedup_heatmap, [{}], []),
    (strong_scaling, [{'configs': 'best'}], [{'configs': 'mpi'}]),
    (weak_scaling, [{'configs': 'best'}], [{'configs': 'mpi'}]),
]


''' Make all figures of a cell in <outdir>/<cell folder name>/. Returns the file names. '''
def plot(cell_dir, outdir='.', timer='total'):
    cell_outdir = os.path.join(outdir, os.path.basename(os.path.normpath(cell_dir)))
    # the logs are read once, for all figures
    runs = load_cell(cell_dir)
    has_openmp = any(run['omp_threads']>0 for run in runs)
    fig_names = []
    for module, figures_openmp, figures_mpi in FIGURES:
        for kwargs in figures_openmp if has_openmp else figures_mpi:
            fig_names += module.plot(cell_dir, outdir=cell_outdir, timer=timer, runs=runs, **kwargs)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('cell_dirs', nargs='+',
                        help='cell folders: benchmark_<branch>_<date>_<commit>_<cluster>_<setup>')
    parser.add_argument('-o', '--outdir', required=True, help='folder for the figures, one subfolder per cell')
    parser.add_argument('-t', '--timer', default='total',
                        help="timer to analyse, e.g. 'poisson - phi multigrid' (default: total time)")
    args = parser.parse_args()
    total = 0
    for cell_dir in args.cell_dirs:
        total += len(plot(cell_dir, args.outdir, args.timer))
    print(f'{total} figures written to {args.outdir}')
    sys.exit(0 if total else 1)
