'''
Paper figure: speedup of the hybrid MPI×OMP configurations with respect to MPI-only,
per module, for the sedov, cosmo and galaxy setups on one cluster. The heatmaps of the
modules are arranged on a 4x4 grid so that the same module of different setups is
shown in neighbouring panels:

    sedov (2x2, top left)   | cosmo (2x2, top right)
    galaxy (2x4, bottom)

A frame with the name of the setup is drawn around its panels. All panels share the
same numbers of nodes and configurations, missing runs are hatched, and a timer missing
in the hybrid run counts as an infinite speedup.

Built from the figure analysis/openmp_configs.py --modules (openmp_configs.speedup_grids and
openmp_configs.draw_grid on every panel), with the module definitions of
analysis/timer_breakdown.py. The benchmark results are those of best_speedup.py (RESULTS_DIRS). The
configurations of EXCLUDED_THREADS are left out, and the configurations with a single
thread are only shown on the clusters of SINGLE_THREAD_CLUSTERS.

The figure width, cell shape and font sizes (FIG_WIDTH, CELL_ASPECT, *_SIZE) are also
used by the other module figures of the paper.

Output: omp_module_ratio_paper_<cluster>.png (the name of the former visu/omp_module_gain_paper.py).

Example (from any folder):
    python studies/openmp-paper-2026/paper_module_speedup.py -c marenostrum lumi
    python studies/openmp-paper-2026/paper_module_speedup.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
import timer_breakdown  # noqa: E402
from timer_breakdown import STYLE  # noqa: E402
from openmp_configs import speedup_grids, module_config_times, draw_grid, add_colorbar  # noqa: E402
from best_speedup import ARCHIVE, RESULTS_DIRS, setup_label  # noqa: E402

# Panels of every setup, as rows of modules (timer groups), None for an empty spot
LAYOUT = {
    ('sedov', '1024'): [['hydro - state copy', None],
                        ['hydro - godunov', 'hydro - communication']],
    ('cosmo', '1024'): [['particles - update', 'poisson - rho'],
                        ['particles - book keeping', 'poisson - phi multigrid']],
    ('galaxy', 'highres'): [['hydro - godunov', 'hydro - communication',
                             'particles - book keeping', 'poisson - phi multigrid'],
                            ['coarse levels', 'refine', 'load balance', 'poisson - rho']],
}
# position of the first panel of every setup on the 4x4 grid (row, column)
ORIGIN = {
    ('sedov', '1024'): (0, 0),
    ('cosmo', '1024'): (0, 2),
    ('galaxy', 'highres'): (2, 0),
}
# Numbers of OpenMP threads left out per cluster. On LUMI and MeluXina, only 4x32 is
# kept of the configurations spanning several NUMA domains, to illustrate the problem.
EXCLUDED_THREADS = {
    'lumi': [64, 128],
    'meluxina': [64, 128],
}
# Clusters on which the configuration with one OpenMP thread per process is shown,
# to show the overhead of the OpenMP build
SINGLE_THREAD_CLUSTERS = ['marenostrum', 'lumi']

# width of the figure in inches, small enough for the gaps between the panels to stay
# narrow. The height follows from the panels and the spaces below.
FIG_WIDTH = 7.2
# height of a cell relative to its width
CELL_ASPECT = 0.65
# vertical spaces in inches: between the rows of panels (titles), extra space between
# the top and bottom setups, above the panels (name of the setup) and below them
# (labels of the axes and colorbar)
ROW_GAP = 0.36
SETUP_GAP = 0.3
TOP_MARGIN = 0.45
BOTTOM_MARGIN = 0.95
# space around the panels inside the frame of a setup, and above them for its name, in inches
FRAME_PAD = 0.06
FRAME_LABEL = 0.24
# font sizes of the panel titles, the axis labels and the tick labels
TITLE_SIZE = 9
LABEL_SIZE = 8.5
TICK_SIZE = 7.5
# space between the frame of galaxy and the colorbar, and height of the colorbar, in inches
CBAR_GAP = 0.12
CBAR_HEIGHT = 0.15
# resolution of the saved figure
DPI = 200


''' Speed ratios of the modules of every setup of a cluster, on the numbers of nodes
    and configurations common to all setups (NaN where a run is missing). Returns the
    numbers of nodes, the configurations and {(setup, reso): {module: 2D array}}. '''
def gather_ratios(archive, cluster):
    results = {}
    for setup, reso in LAYOUT:
        results_dir = os.path.join(archive, RESULTS_DIRS[(cluster, setup)])
        times = timer_breakdown.load(results_dir)[reso]
        results[(setup, reso)] = speedup_grids(module_config_times(times), EXCLUDED_THREADS.get(cluster, []),
                                                              min_threads=1 if cluster in SINGLE_THREAD_CLUSTERS else 2)

    all_nodes = sorted({n for nodes, configs, ratios in results.values() for n in nodes})
    all_configs = sorted({c for nodes, configs, ratios in results.values() for c in configs},
                         key=lambda config: (config[1], config[0]))

    common = {}
    for key, (nodes, configs, ratios) in results.items():
        common[key] = {}
        for name, values in ratios.items():
            grid = np.full((len(all_configs), len(all_nodes)), np.nan)
            for iconf, config in enumerate(configs):
                for inode, n in enumerate(nodes):
                    grid[all_configs.index(config), all_nodes.index(n)] = values[iconf, inode]
            common[key][name] = grid
    return all_nodes, all_configs, common


''' Make the figure of a cluster, written to outdir. Returns the file name. '''
def plot(cluster, archive=ARCHIVE, outdir='.'):
    nodes, configs, results = gather_ratios(archive, cluster)

    with plt.rc_context(STYLE):
        # the panels fill the width, and their height follows from the shape of the cells
        # and the number of configurations
        left, right, wspace = 0.08, 0.98, 0.12
        panel_width = FIG_WIDTH*(right-left)/(4+3*wspace)
        panel_height = panel_width*CELL_ASPECT*len(configs)/len(nodes)
        # the gridspec spaces the rows by a fraction of their mean height, so the gaps in
        # inches are converted to that
        heights = [panel_height, panel_height, SETUP_GAP, panel_height, panel_height]
        mean_height = sum(heights)/len(heights)
        height = sum(heights)+4*ROW_GAP+TOP_MARGIN+BOTTOM_MARGIN
        fig = plt.figure(figsize=(FIG_WIDTH, height))
        # one grid for all panels, so that the columns of galaxy line up with those of
        # sedov and cosmo, with an empty row between the top and bottom setups. The
        # columns are evenly spaced, the gap between them separates the sedov and cosmo frames
        grid = fig.add_gridspec(5, 4, height_ratios=heights, left=left, right=right,
                                bottom=BOTTOM_MARGIN/height, top=1.-TOP_MARGIN/height,
                                wspace=wspace, hspace=ROW_GAP/mean_height)

        for (setup, reso), rows in LAYOUT.items():
            labels = timer_breakdown.setup_modules(setup)
            axes = []
            for irow, row in enumerate(rows):
                for icol, name in enumerate(row):
                    if name is None:
                        continue
                    row0, col0 = ORIGIN[(setup, reso)]
                    # skip the empty row between the top and bottom setups
                    ax = fig.add_subplot(grid[row0+irow+(1 if row0>=2 else 0), col0+icol])
                    axes.append(ax)
                    image = draw_grid(ax, results[(setup, reso)][name], nodes, configs, aspect=CELL_ASPECT,
                                      tick_size=TICK_SIZE, frame=True)
                    ax.set_title(labels[name], fontsize=TITLE_SIZE)
                    # only label the outer panels of every setup
                    if irow<len(rows)-1:
                        ax.set_xticklabels([])
                    else:
                        ax.set_xlabel('number of nodes', fontsize=LABEL_SIZE)
                    # the rows of all setups line up, so only the first panel of every
                    # row of the figure has labels
                    first = [i for i, other in enumerate(row) if other is not None][0]
                    if col0>0 or icol>first:
                        ax.set_yticklabels([])
                    else:
                        ax.set_ylabel('MPI × OMP', fontsize=LABEL_SIZE)

            # frame around the panels of the setup, with its name
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            boxes = [ax.get_tightbbox(renderer).transformed(fig.transFigure.inverted()) for ax in axes]
            x0 = min(box.x0 for box in boxes)-FRAME_PAD/FIG_WIDTH
            x1 = max(box.x1 for box in boxes)+FRAME_PAD/FIG_WIDTH
            y0 = min(box.y0 for box in boxes)-FRAME_PAD/height
            y1 = max(box.y1 for box in boxes)+FRAME_LABEL/height
            fig.patches.append(mpatches.FancyBboxPatch((x0, y0), x1-x0, y1-y0, transform=fig.transFigure,
                                                       boxstyle='round,pad=0,rounding_size=0.008',
                                                       fill=False, edgecolor='#555555', linewidth=1.))
            fig.text(x0+0.01, y1-0.04/height, setup_label(setup, reso), ha='left', va='top',
                     fontsize=10, fontweight='bold')

        # horizontal colorbar under the figure, under the frame of the last setup (galaxy)
        cax = fig.add_axes([0.1, y0-(CBAR_GAP+CBAR_HEIGHT)/height, 0.8, CBAR_HEIGHT/height])
        add_colorbar(fig, image, cax=cax, orientation='horizontal', extend='both')

        fig_name = os.path.join(outdir, f'omp_module_ratio_paper_{cluster}.png')
        os.makedirs(outdir, exist_ok=True)
        plt.savefig(fig_name, dpi=DPI, bbox_inches='tight')
        plt.close()
    print(f'Figure written to {fig_name}')
    return fig_name


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--clusters', nargs='+', default=['marenostrum'],
                        help='clusters, one figure each (default marenostrum)')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figures (default: current folder)')
    args = parser.parse_args()
    for cluster in args.clusters:
        plot(cluster, args.archive, args.outdir)
