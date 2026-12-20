'''
Paper figure: contribution of every module to the gain of the fastest hybrid MPI×OMP
configuration with respect to MPI-only, as a function of the number of nodes. One row
per setup (sedov 1024, cosmo 1024, galaxy highres) and one column per cluster, with
the module colors and legend groups of the module share figure.

The contribution of a module is the time it saves, t_MPI,m - t_hybrid,m, in percent of
the MPI-only total time, so that the contributions add up to the net gain
1 - t_hybrid/t_MPI (black marker, its shape showing the configuration, as in the
speedup figure). The gains are stacked upwards and the losses downwards from zero.
The axis on the right of every row gives the speedup S = t_MPI/t_hybrid
corresponding to a net gain.

Built from the figure analysis/gain_decomposition.py (gain_decomposition.decompose,
draw and set_gain_axes on every panel), with the module definitions of
analysis/timer_breakdown.py. The benchmark results are those of best_speedup.py (RESULTS_DIRS). The
configurations of EXCLUDED_THREADS (those of the module speedup figure) are left out.

Output: omp_gain_decomposition_<clusters>.png (the name of the former visu/omp_gain_decomposition.py).

Example (from any folder):
    python studies/openmp-paper-2026/paper_gain_decomposition.py
    python studies/openmp-paper-2026/paper_gain_decomposition.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.patches as mpatches

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
import timer_breakdown  # noqa: E402
from timer_breakdown import STYLE, LEGEND_GROUPS  # noqa: E402
from gain_decomposition import decompose, draw, finish_axes, set_gain_axes  # noqa: E402
from style import assign_config_markers, add_config_legend  # noqa: E402
from best_speedup import ARCHIVE, RESULTS_DIRS, PAPER_MODULES, SETUPS, CLUSTERS, setup_label, cluster_label  # noqa: E402
# same width, configurations and font sizes as the module speedup figure
from paper_module_speedup import FIG_WIDTH, TITLE_SIZE, LABEL_SIZE, TICK_SIZE, EXCLUDED_THREADS  # noqa: E402

# horizontal extent of the panels, as fractions of the figure width
LEFT = 0.12
RIGHT = 0.945
# resolution of the saved figure
DPI = 200


''' Gain decomposition of every (setup, cluster): the labels and colors of the modules
    of all setups, {(setup, cluster): decompose(...)} and the numbers of nodes of all panels '''
def gather_gains(archive, clusters):
    labels, colors, results = {}, {}, {}
    for setup, reso in SETUPS:
        setup_labels, setup_colors = timer_breakdown.module_labels_colors(PAPER_MODULES[setup])
        labels.update(setup_labels)
        colors.update(setup_colors)
        for cluster in clusters:
            times = timer_breakdown.load(os.path.join(archive, RESULTS_DIRS[(cluster, setup)]),
                                         modules=PAPER_MODULES[setup]).get(reso, {})
            result = decompose(times, EXCLUDED_THREADS.get(cluster, [])) if len(times)>0 else ([],)
            if len(result[0])==0:
                print('[paper gain decomposition] no runs to compare for', cluster, setup, reso)
                continue
            results[(setup, cluster)] = result
    all_nodes = sorted({n for nodes, *rest in results.values() for n in nodes})
    return labels, colors, results, all_nodes


''' Make the figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, clusters=CLUSTERS, outdir='.'):
    labels, colors, results, all_nodes = gather_gains(archive, clusters)
    # same marker per configuration as in the speedup figure, which has the same best configurations
    markers, core_configs = assign_config_markers([configs for nodes, configs, net, gains in results.values()])
    if markers is None:
        return None

    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(nrows=len(SETUPS), ncols=len(clusters), figsize=(FIG_WIDTH, 0.85*FIG_WIDTH),
                                 sharex=True, sharey='row', squeeze=False)
        fig.subplots_adjust(left=LEFT, right=RIGHT, wspace=0.1, hspace=0.15)

        for irow, (setup, reso) in enumerate(SETUPS):
            low, high = 0., 0.
            for icol, cluster in enumerate(clusters):
                ax = axes[irow, icol]
                if (setup, cluster) not in results:
                    ax.axhline(0., color='#333333', lw=0.8, zorder=1)
                    ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')
                    finish_axes(ax, all_nodes, TICK_SIZE)
                else:
                    nodes, configs, net, gains = results[(setup, cluster)]
                    down, up = draw(ax, nodes, configs, net, gains, colors, markers, all_nodes, TICK_SIZE)
                    low, high = min(low, down), max(high, up)
                if irow==0:
                    ax.set_title(cluster_label(cluster),
                                 fontsize=TITLE_SIZE)
                if irow==len(SETUPS)-1:
                    ax.set_xlabel('number of nodes', fontsize=LABEL_SIZE)
                if icol==0:
                    ax.set_ylabel(setup_label(setup, reso), fontsize=TITLE_SIZE)
            # range of the row (shared y-axis), speedup axis on the right of the row
            right = set_gain_axes(axes[irow, 0], low, high, axes[irow, -1], TICK_SIZE)
            if irow==len(SETUPS)//2:
                right.set_ylabel('total speedup', color='#555555', fontsize=LABEL_SIZE)

        # common label left of the setup names
        ylabel = fig.text(axes[0,0].get_position().x0-0.7/fig.get_figwidth(), 0.5,
                          'gain w.r.t. MPI-only [% of MPI-only time]', rotation='vertical',
                          ha='right', va='center', fontsize=LABEL_SIZE)

        # shared legend under the figure, one column per group of modules, filled column
        # by column (padded with blank entries)
        blank = mpatches.Patch(color='none', label=' ')
        columns = [[mpatches.Patch(color=colors[name], label=labels[name]) for name in group if name in colors]
                   for group in LEGEND_GROUPS]
        nrows = max(len(column) for column in columns)
        handles = [handle for column in columns for handle in column+[blank]*(nrows-len(column))]
        center = 0.5*(axes[-1,0].get_position().x0+axes[-1,-1].get_position().x1)
        legends = [fig.legend(handles=handles, ncol=len(columns), frameon=False, fontsize=LABEL_SIZE,
                              handlelength=1.2, handletextpad=0.6, columnspacing=1.5, loc='upper center',
                              bbox_to_anchor=(center, axes[-1,0].get_position().y0-0.5/fig.get_figheight()))]
        # legend of the configurations (markers of the net gain) under it
        fig.canvas.draw()
        bottom = legends[0].get_window_extent().transformed(fig.transFigure.inverted()).y0
        legends.append(add_config_legend(fig, core_configs, markers, loc='upper center', frameon=False,
                                         bbox_to_anchor=(center, bottom-0.1/fig.get_figheight())))
        legends[-1].set_title('net gain of the best configuration (MPI×OMP)', prop={'size': LABEL_SIZE})

        fig_name = os.path.join(outdir, f'omp_gain_decomposition_{"_".join(clusters)}.png')
        os.makedirs(outdir, exist_ok=True)
        plt.savefig(fig_name, dpi=DPI, bbox_inches='tight', bbox_extra_artists=legends+[ylabel])
        plt.close()
    print(f'Figure written to {fig_name}')
    return fig_name


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters, one column each')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.clusters, args.outdir) else 1)
