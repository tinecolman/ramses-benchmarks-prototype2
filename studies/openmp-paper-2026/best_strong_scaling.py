'''
Paper figure: strong scaling of MPI-only (thin lines) and of the fastest hybrid
MPI×OMP configuration (thick lines), each with respect to its own smallest number
of nodes, so that ideal scaling is speedup = number of nodes. One column per setup
(sedov 1024, cosmo 1024, galaxy highres) and one row per cluster. The parallel
efficiency on the largest number of nodes run with both is written next to the
curves. Which configuration is the fastest is shown in the speedup figure
(best_speedup.py).

Built from the figure analysis/strong_scaling.py (strong_scaling.load and
own_scaling). The benchmark results, colors and labels are those of best_speedup.py; benchmark
results of another commit than MAIN_COMMIT (MeluXina sedov and cosmo) is drawn dashed.
Unlike strong_scaling.py --configs best, the best curve is chosen among the hybrid
configurations only, as in the paper.

Output: omp_best_strong_scaling_total_<clusters>.png (the name of the former visu/openmp_best_scaling.py).

Example (from any folder):
    python studies/openmp-paper-2026/best_strong_scaling.py
    python studies/openmp-paper-2026/best_strong_scaling.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from strong_scaling import load, own_scaling  # noqa: E402
from timings import best_time, is_mpi_only  # noqa: E402
from style import set_nodes_axis, save_figure  # noqa: E402
from results import load_results  # noqa: E402
from best_speedup import (ARCHIVE, SETUPS, CLUSTERS, RESULTS_DIRS, CLUSTER_COLORS,  # noqa: E402
                          setup_label, cluster_label, is_older)

IDEAL_COLOR = 'lightgrey'
# panel size in inches
PANEL_WIDTH = 2.9
PANEL_HEIGHT = 2.6
DPI = 400


''' MPI-only times and times of the fastest hybrid configuration on every number of
    nodes, from config_times: {nodes: time} and {nodes: time}. MPI-only is not a
    candidate for the best configuration here, so that both curves can be compared. '''
def mpi_and_best_hybrid(times):
    mpi = next((values for config, values in times.items() if is_mpi_only(config)), {})
    hybrid = best_time({config: values for config, values in times.items() if not is_mpi_only(config)})
    return mpi, {n: t for n, (t, config) in hybrid.items()}


''' Times of every configuration per resolution of every (cluster, setup) present in
    the archive: {(cluster, setup): {reso: config_times}}. Every benchmark results folder is read once. '''
def load_all_results(archive, clusters, setups, timer='total', tag='paper'):
    results = {}
    for cluster in clusters:
        for setup in setups:
            results_dir = os.path.join(archive, RESULTS_DIRS[(cluster, setup)])
            if not os.path.isdir(results_dir):
                print(f'[{tag}] no benchmark results {RESULTS_DIRS[(cluster, setup)]} in {archive}')
                continue
            results[(cluster, setup)] = load(results_dir, timer, load_results(results_dir))
    return results


''' Write the efficiency (in percent) next to the point (x, y), above it if offset>0
    and below it otherwise '''
def annotate_efficiency(ax, x, y, efficiency, color, offset):
    ax.annotate(f'{efficiency:.0f}%', (x, y), textcoords='offset points', xytext=(0, offset),
                ha='center', va='bottom' if offset>0 else 'top', fontsize=11, color=color)


''' MPI-only and best hybrid curves of one panel, the thin and the thick line '''
def draw_curves(ax, mpi, best, color, ls):
    for values, kwargs in [(mpi, dict(lw=1, alpha=0.6, markersize=3)), (best, dict(markersize=4))]:
        nodes = sorted(values)
        ax.plot(nodes, [values[n] for n in nodes], color=color, ls=ls, marker='o', **kwargs)


''' Grid of panels, one row per cluster and one column per entry of columns.
    Returns the figure and the axes [row, column]. '''
def make_grid(clusters, columns, panel_width, panel_height, wspace, hspace):
    fig, axes = plt.subplots(nrows=len(clusters), ncols=len(columns),
                             figsize=(panel_width*len(columns), panel_height*len(clusters)),
                             sharex='col', sharey=True, squeeze=False)
    fig.subplots_adjust(wspace=wspace, hspace=hspace)
    return fig, axes


''' Labels of the grid: cluster names left of the rows, colored, and a common label
    of the vertical axis left of them. Returns the common label (to keep it in the
    saved figure). '''
def label_rows(fig, axes, clusters, ylabel):
    for irow, cluster in enumerate(clusters):
        axes[irow, 0].set_ylabel(cluster_label(cluster), color=CLUSTER_COLORS[cluster], fontweight='bold')
    return fig.text(axes[0, 0].get_position().x0-0.68/fig.get_figwidth(), 0.5, ylabel, rotation='vertical',
                    ha='right', va='center', fontsize='large')


''' Legend entries of the line styles: MPI-only, best hybrid, ideal, and the older
    version if one of the panels shows it '''
def style_handles(older):
    handles = [mlines.Line2D([], [], color='grey', lw=1, alpha=0.6, marker='o', markersize=3, label='MPI-only'),
               mlines.Line2D([], [], color='grey', lw=1.5, marker='o', markersize=4, label='best hybrid'),
               mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')]
    if older:
        handles.append(mlines.Line2D([], [], color='black', lw=2, ls='--', label='older hybrid version'))
    return handles


''' Make the figure, written to outdir. Returns the file name, None if there is no data. '''
def plot(archive=ARCHIVE, clusters=CLUSTERS, outdir='.', timer='total'):
    all_results = load_all_results(archive, clusters, [setup for setup, reso in SETUPS], timer, 'paper strong scaling')
    # strong scaling of MPI-only and of the best hybrid configuration of every panel
    results = {}
    for setup, reso in SETUPS:
        for cluster in clusters:
            mpi, best = mpi_and_best_hybrid(all_results.get((cluster, setup), {}).get(reso, {}))
            if len(mpi)==0 or len(best)==0:
                print(f'[paper strong scaling] no data to compare for {cluster} {setup} {reso}')
                continue
            results[(setup, cluster)] = (own_scaling(mpi), own_scaling(best))
    if len(results)==0:
        print('[paper strong scaling] no data')
        return None

    fig, axes = make_grid(clusters, SETUPS, PANEL_WIDTH, PANEL_HEIGHT, wspace=0.05, hspace=0.08)
    all_speedups = []
    for icol, (setup, reso) in enumerate(SETUPS):
        # the panels of a column share the numbers of nodes
        column_nodes = {n for cluster in clusters for curve in results.get((setup, cluster), ())
                        for n in curve}
        for irow, cluster in enumerate(clusters):
            ax = axes[irow, icol]
            if len(column_nodes)>0:
                ax.plot([min(column_nodes), max(column_nodes)], [min(column_nodes), max(column_nodes)],
                        color=IDEAL_COLOR, lw=1.5, zorder=0)
            if (setup, cluster) in results:
                mpi, best = results[(setup, cluster)]
                color = CLUSTER_COLORS[cluster]
                draw_curves(ax, mpi, best, color, '--' if is_older(RESULTS_DIRS[(cluster, setup)]) else '-')
                # efficiencies on the largest number of nodes run with both; the best
                # hybrid mostly scales better, so its efficiency goes above the curve
                common = set(mpi) & set(best)
                if len(common)>0:
                    n = max(common)
                    for curve, offset in [(mpi, -4), (best, 4)]:
                        annotate_efficiency(ax, n, curve[n], 100.*curve[n]/n, color, offset)
                all_speedups += list(mpi.values()) + list(best.values())
            else:
                ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')

            set_nodes_axis(ax, column_nodes)
            # more room on the right for the efficiencies
            if len(column_nodes)>0:
                ax.set_xlim(min(column_nodes)/1.4, max(column_nodes)*1.9)
            ax.grid(axis='y', which='major', alpha=0.3)
            # only the outer panels are labelled
            if irow==0:
                ax.set_title(setup_label(setup, reso))
            if irow<len(clusters)-1:
                ax.set_xlabel('')

    # shared vertical axis: log2, labelled at every power of 2
    axes[0, 0].set_yscale('log', base=2)
    axes[0, 0].yaxis.set_major_locator(mticker.LogLocator(base=2, numticks=20))
    axes[0, 0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}'))
    axes[0, 0].yaxis.set_minor_locator(mticker.NullLocator())
    # room above the highest points for the efficiencies
    axes[0, 0].set_ylim(min(all_speedups)/1.4, max(all_speedups)*2.2)
    ylabel = label_rows(fig, axes, clusters, 'strong scaling speedup')

    # the clusters are given by the rows, so only the line styles are in the legend
    older = any(is_older(RESULTS_DIRS[(cluster, setup)]) for setup, cluster in results)
    handles = style_handles(older)
    legend = fig.legend(handles=handles, loc='lower center', ncol=len(handles), frameon=False,
                        bbox_to_anchor=(0.5, axes[0, 0].get_position().y1+0.035))

    fig_name = os.path.join(outdir, f'omp_best_strong_scaling_{timer.replace(" ", "")}_{"_".join(clusters)}.png')
    save_figure(fig, fig_name, [legend, ylabel], dpi=DPI)
    return fig_name


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters, one row each')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    parser.add_argument('-t', '--timer', default='total',
                        help="timer to analyse, e.g. 'poisson - phi multigrid' (default: total time)")
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.clusters, args.outdir, args.timer) else 1)
