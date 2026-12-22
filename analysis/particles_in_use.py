'''
Number of particles in use in the MPI×OMP configurations, for one set of benchmark results (code
version × cluster × setup), one figure per resolution. The difference with the number of particles
of the setup (given in its description, setups/<setup>/description.md) is the overhead of the domain
decomposition: the ghost particles and the imbalance between processes. It helps to choose npartmax.
No figure for a setup without particles (e.g. sedov).

The same figure as grids_in_use.py, with its functions and options; see there how the numbers are
read.

Examples (from any folder):
    python analysis/particles_in_use.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
    python analysis/particles_in_use.py <results folder> -r all --configs all -o figures
'''

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grids_in_use import plot_fill, main  # noqa: E402


''' Figures of the particles in use, see grids_in_use.plot_fill '''
def plot(results_dir, configs='best', resos=None, outdir='.', timer='total', runs=None, legend='inside'):
    return plot_fill('particles', results_dir, configs, resos, outdir, timer, runs, legend)


if __name__ == '__main__':
    main('particles', __doc__)
