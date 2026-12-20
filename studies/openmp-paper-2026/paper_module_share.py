'''
Paper figure: share of the total time spent in every module as stacked areas, as a
function of the number of nodes, for the MPI-only runs (or, with --best, the fastest
hybrid configuration, written above the panels). One row per cluster and one column
per setup (sedov 1024, cosmo 1024, galaxy highres), meant for a single cluster. The
legend is shared, under the panels, with one column per part of the code
(timer_breakdown.LEGEND_GROUPS, top of the stack first). All panels span the same
range of numbers of nodes, which shows the runs stopping at fewer nodes.

Built from the figure analysis/timer_breakdown.py (timer_breakdown.load,
mpi_shares / best_shares and draw on every panel). The benchmark results are those of
best_speedup.py (RESULTS_DIRS). With --best, the configurations with a single thread and
those of BEST_EXCLUDED_THREADS are left out, as in the total speedup grid.

Output: mpi_module_share_row_<clusters>.png, best_hybrid_module_share_row_<clusters>.png with
--best (the names of the former visu/mpi_module_share.py -l row).

Example (from any folder):
    python studies/openmp-paper-2026/paper_module_share.py -c marenostrum
    python studies/openmp-paper-2026/paper_module_share.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.patches as mpatches

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
import timer_breakdown  # noqa: E402
from timer_breakdown import STYLE, LEGEND_GROUPS  # noqa: E402
from best_speedup import ARCHIVE, RESULTS_DIRS, PAPER_MODULES, SETUPS, setup_label  # noqa: E402
# same width and font sizes as the module speedup figure
from paper_module_speedup import FIG_WIDTH, TITLE_SIZE, LABEL_SIZE, TICK_SIZE  # noqa: E402

# Numbers of OpenMP threads left out per cluster for --best: the same configurations
# as in the stars of the total speedup grid (GRID_EXCLUDED_THREADS of
# paper_total_speedup_grid.py)
BEST_EXCLUDED_THREADS = {
    'lumi': [64, 128],
    'meluxina': [32, 64, 128],
}
# clusters of the figure by default (one row each)
DEFAULT_CLUSTERS = ('marenostrum',)
# resolution of the saved figure
DPI = 200


''' Shares of the modules of every (setup, cluster): the labels and colors of the
    modules of all setups, {(setup, cluster): (nodes, shares, configurations or None)}
    and the numbers of nodes of all panels '''
def gather_shares(archive, clusters, best=False):
    labels, colors, results = {}, {}, {}
    for setup, reso in SETUPS:
        setup_labels, setup_colors = timer_breakdown.module_labels_colors(PAPER_MODULES[setup])
        labels.update(setup_labels)
        colors.update(setup_colors)
        for cluster in clusters:
            times = timer_breakdown.load(os.path.join(archive, RESULTS_DIRS[(cluster, setup)]),
                                         modules=PAPER_MODULES[setup]).get(reso, {})
            if len(times)==0:
                result = [], {}, None
            elif best:
                result = timer_breakdown.best_shares(times, BEST_EXCLUDED_THREADS.get(cluster, []), min_threads=2)
            else:
                result = timer_breakdown.mpi_shares(times)+(None,)
            if len(result[0])==0:
                print('[paper module share] no runs found for', cluster, setup, reso)
                continue
            results[(setup, cluster)] = result
    all_nodes = sorted({n for nodes, shares, configs in results.values() for n in nodes})
    return labels, colors, results, all_nodes


''' Make the figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, clusters=DEFAULT_CLUSTERS, outdir='.', best=False):
    labels, colors, results, all_nodes = gather_shares(archive, clusters, best)

    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(nrows=len(clusters), ncols=len(SETUPS),
                                 figsize=(FIG_WIDTH, 0.3*FIG_WIDTH*len(clusters)),
                                 sharex=True, sharey=True, squeeze=False)
        # room for the configurations above the panels
        fig.subplots_adjust(left=0.08, right=1., wspace=0.22, hspace=0.35 if best else 0.12)

        for irow, cluster in enumerate(clusters):
            for icol, (setup, reso) in enumerate(SETUPS):
                ax = axes[irow, icol]
                nodes, shares, configs = results.get((setup, cluster), ([], {}, None))
                timer_breakdown.draw(ax, nodes, shares, colors, configs, all_nodes)
                ax.tick_params(labelsize=TICK_SIZE)
                if irow==0:
                    ax.set_title(setup_label(setup, reso), fontsize=TITLE_SIZE, pad=22 if best else None)
                if irow==len(clusters)-1:
                    ax.set_xlabel('number of nodes', fontsize=LABEL_SIZE)
                if icol==0:
                    ax.set_ylabel('% of total time' if len(clusters)==1
                                  else f'{cluster}\n% of total time', fontsize=LABEL_SIZE)

        # shared legend under the panels, one column per group of modules. The legend
        # is filled column by column, so the groups are padded to the same length.
        blank = mpatches.Patch(color='none', label=' ')
        columns = []
        for group in LEGEND_GROUPS:
            group = [name for name in group if name in colors]
            columns.append([mpatches.Patch(color=colors[name], label=labels[name]) for name in group[::-1]])
        nrows = max(len(column) for column in columns)
        handles = [handle for column in columns for handle in column+[blank]*(nrows-len(column))]
        legends = [fig.legend(handles=handles, ncol=len(columns), frameon=False, fontsize=LABEL_SIZE,
                              handlelength=1.2, handletextpad=0.6, columnspacing=1.5,
                              loc='upper center',
                              bbox_to_anchor=(0.5*(axes[-1,0].get_position().x0+axes[-1,-1].get_position().x1),
                                              axes[-1,0].get_position().y0-0.5/fig.get_figheight()))]

        prefix = 'best_hybrid' if best else 'mpi'
        fig_name = os.path.join(outdir, f'{prefix}_module_share_row_{"_".join(clusters)}.png')
        os.makedirs(outdir, exist_ok=True)
        plt.savefig(fig_name, dpi=DPI, bbox_inches='tight', bbox_extra_artists=legends)
        plt.close()
    print(f'Figure written to {fig_name}')
    return fig_name


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--clusters', nargs='+', default=list(DEFAULT_CLUSTERS), help='clusters, one row each')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    parser.add_argument('-b', '--best', action='store_true',
                        help='shares of the fastest hybrid configuration instead of MPI-only')
    args = parser.parse_args()
    plot(args.archive, args.clusters, args.outdir, args.best)
