'''
Paper figure: speedup t_MPI/t_hybrid of the total time of every hybrid MPI×OMP
configuration (rows) and number of nodes (columns), as heatmaps: one row per cluster
and one column per setup (sedov 1024, cosmo 1024, galaxy highres). It shows which
configurations, besides the fastest one, also perform well. Stars mark the fastest
configuration on every number of nodes (largest) and those whose time is within the
factors of openmp_configs.STAR_LEVELS of it (smaller further from it). Missing runs
are hatched. All panels of a column have the same numbers of nodes, all panels of a
row the same configurations, and all cells the same shape.

Built from the figure analysis/openmp_configs.py (speedup_grids of the total time,
draw_grid and draw_stars on every panel). The benchmark results are those of best_speedup.py (RESULTS_DIRS). The
configurations with a single thread and those of GRID_EXCLUDED_THREADS are left out.

Output: omp_total_ratio_grid_plain_<clusters>.png (the name of the former
visu/omp_total_ratio_grid.py --plain; its variants with the values written in the
cells and --relative are not ported).

Example (from any folder):
    python studies/openmp-paper-2026/paper_total_speedup_grid.py
    python studies/openmp-paper-2026/paper_total_speedup_grid.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
import timer_breakdown  # noqa: E402
from timer_breakdown import STYLE  # noqa: E402
from openmp_configs import speedup_grids, module_config_times, draw_grid, draw_stars, add_colorbar  # noqa: E402
from best_speedup import ARCHIVE, RESULTS_DIRS, PAPER_MODULES, SETUPS, CLUSTERS, setup_label, cluster_label  # noqa: E402
# same width, cell shape and font sizes as the module speedup figure
from paper_module_speedup import FIG_WIDTH, CELL_ASPECT, TITLE_SIZE, LABEL_SIZE, TICK_SIZE  # noqa: E402

# Numbers of OpenMP threads left out per cluster: the configurations spanning several
# NUMA domains on LUMI (except 4x32, to show the effect) and on MeluXina.
# 7x16 on MareNostrum 5 is kept, to show the effect of crossing the sockets.
GRID_EXCLUDED_THREADS = {
    'lumi': [64, 128],
    'meluxina': [32, 64, 128],
}
# horizontal extent of the panels, as fractions of the figure width
LEFT = 0.1
RIGHT = 1.
# resolution of the saved figure
DPI = 200


''' Speed ratio of the total time of every (cluster, setup):
    {(cluster, setup): (nodes, configs, 2D array [configuration, nodes])} '''
def load_panels(archive, clusters):
    data = {}
    for cluster in clusters:
        for setup, reso in SETUPS:
            times = timer_breakdown.load(os.path.join(archive, RESULTS_DIRS[(cluster, setup)]),
                                         modules=PAPER_MODULES[setup])[reso]
            nodes, configs, ratios = speedup_grids(module_config_times(times), GRID_EXCLUDED_THREADS.get(cluster, []),
                                                   min_threads=2)
            data[(cluster, setup)] = (nodes, configs, ratios['total'])
    return data


''' Make the figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, clusters=CLUSTERS, outdir='.'):
    data = load_panels(archive, clusters)
    # same numbers of nodes for all clusters in the column of a setup
    column_nodes = {setup: sorted({n for cluster in clusters for n in data[(cluster, setup)][0]})
                    for setup, reso in SETUPS}
    # configurations of a cluster, the same for all its setups
    row_configs = {cluster: sorted({c for setup, reso in SETUPS for c in data[(cluster, setup)][1]},
                                   key=lambda config: (config[1], config[0]))
                   for cluster in clusters}

    # panel sizes proportional to their numbers of cells, so that all cells have the
    # same shape, CELL_ASPECT times as high as wide
    widths = [len(column_nodes[setup]) for setup, reso in SETUPS]
    heights = [len(row_configs[cluster]) for cluster in clusters]
    # the panels fill the figure between LEFT and RIGHT (fractions of FIG_WIDTH), so
    # that the figure has the width of the module figure; width of a cell in inches
    wspace = 0.08
    cell = FIG_WIDTH*(RIGHT-LEFT)/(sum(widths)+wspace*np.mean(widths)*(len(widths)-1))
    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(FIG_WIDTH, CELL_ASPECT*cell*sum(heights)+0.9*len(clusters)+0.8))
        grid = fig.add_gridspec(len(clusters), len(SETUPS), width_ratios=widths, height_ratios=heights,
                                wspace=wspace, hspace=0.15, left=LEFT, right=RIGHT)

        for irow, cluster in enumerate(clusters):
            configs = row_configs[cluster]
            for icol, (setup, reso) in enumerate(SETUPS):
                all_nodes = column_nodes[setup]
                # the ratios of the benchmark results on the common grid of the panel, NaN where missing
                nodes, setup_configs, values = data[(cluster, setup)]
                ratios = np.full((len(configs), len(all_nodes)), np.nan)
                for iconf, config in enumerate(setup_configs):
                    for inode, n in enumerate(nodes):
                        ratios[configs.index(config), all_nodes.index(n)] = values[iconf, inode]

                ax = fig.add_subplot(grid[irow, icol])
                image = draw_grid(ax, ratios, all_nodes, configs, aspect=CELL_ASPECT, tick_size=TICK_SIZE, frame=True)
                draw_stars(ax, ratios, cell)
                if irow==0:
                    ax.set_title(setup_label(setup, reso), fontsize=TITLE_SIZE)
                if irow==len(clusters)-1:
                    ax.set_xlabel('number of nodes', fontsize=LABEL_SIZE)
                if icol==0:
                    label = cluster_label(cluster)
                    ax.set_ylabel(f'{label}\nMPI × OMP', fontsize=LABEL_SIZE)
                else:
                    ax.set_yticklabels([])

        add_colorbar(fig, image, ax=fig.axes, orientation='horizontal', spacing='uniform',
                     shrink=0.8, aspect=50, pad=0.08, extend='neither')

        fig_name = os.path.join(outdir, f'omp_total_ratio_grid_plain_{"_".join(clusters)}.png')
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
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters, one row each')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.clusters, args.outdir) else 1)
