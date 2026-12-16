'''
Paper figure: weak scaling efficiency of MPI-only (thin lines) and of the fastest
hybrid MPI×OMP configuration (thick lines), each with respect to its own run on
1 node: 256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes. One column per setup
with weak scaling (sedov, cosmo; galaxy has no numerical resolution) and one row
per cluster. The efficiencies on the largest number of nodes run with both are
written next to the curves, the lowest one below its point.

Built from the figure analysis/weak_scaling.py (standard_series, series_times,
own_efficiency) and the helpers of best_strong_scaling.py. As there, the best
curve is chosen among the hybrid configurations only, and benchmark results of an older
commit (MeluXina sedov and cosmo) is drawn dashed.

Output: omp_best_weak_scaling_total_<clusters>.png (the name of the former visu/openmp_best_weak_scaling.py).

Example (from any folder):
    python studies/openmp-paper-2026/best_weak_scaling.py
    python studies/openmp-paper-2026/best_weak_scaling.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from weak_scaling import standard_series, series_times, own_efficiency  # noqa: E402
from style import set_nodes_axis, save_figure  # noqa: E402
from best_speedup import ARCHIVE, CLUSTERS, RESULTS_DIRS, CLUSTER_COLORS, is_older  # noqa: E402
from best_strong_scaling import (load_all_results, mpi_and_best_hybrid, annotate_efficiency, draw_curves,  # noqa: E402
                                 make_grid, label_rows, style_handles, IDEAL_COLOR)

# setups of the figure, one column each
WEAK_SETUPS = ['sedov', 'cosmo']
# panel size in inches
PANEL_WIDTH = 2.1
PANEL_HEIGHT = 2.0
DPI = 400


''' Make the figure, written to outdir. Returns the file name, None if there is no data. '''
def plot(archive=ARCHIVE, clusters=CLUSTERS, outdir='.', timer='total'):
    all_results = load_all_results(archive, clusters, WEAK_SETUPS, timer, 'paper weak scaling')
    # efficiencies of MPI-only and of the best hybrid configuration of every panel,
    # and the resolution of every number of nodes of the series
    results = {}
    series_resos = {}
    for setup in WEAK_SETUPS:
        for cluster in clusters:
            times = all_results.get((cluster, setup), {})
            series = standard_series(times)
            mpi, best = mpi_and_best_hybrid(series_times(times, series)) if series else ({}, {})
            if len(mpi)==0 or len(best)==0:
                print(f'[paper weak scaling] no data to compare for {cluster} {setup}')
                continue
            results[(setup, cluster)] = (own_efficiency(mpi), own_efficiency(best))
            series_resos.setdefault(setup, {}).update({n: reso for reso, n in series})
    if len(results)==0:
        print('[paper weak scaling] no data')
        return None

    fig, axes = make_grid(clusters, WEAK_SETUPS, PANEL_WIDTH, PANEL_HEIGHT, wspace=0.08, hspace=0.08)
    for icol, setup in enumerate(WEAK_SETUPS):
        # the panels of a column share the numbers of nodes
        column_nodes = {n for cluster in clusters for curve in results.get((setup, cluster), ())
                        for n in curve}
        for irow, cluster in enumerate(clusters):
            ax = axes[irow, icol]
            ax.axhline(100., color=IDEAL_COLOR, lw=1.5, zorder=0)
            if (setup, cluster) in results:
                mpi, best = results[(setup, cluster)]
                color = CLUSTER_COLORS[cluster]
                draw_curves(ax, mpi, best, color, '--' if is_older(RESULTS_DIRS[(cluster, setup)]) else '-')
                common = set(mpi) & set(best)
                if len(common)>0:
                    n = max(common)
                    # the lowest efficiency below its point
                    mpi_lower = mpi[n]<=best[n]
                    annotate_efficiency(ax, n, mpi[n], mpi[n], color, -4 if mpi_lower else 4)
                    annotate_efficiency(ax, n, best[n], best[n], color, 4 if mpi_lower else -4)
            else:
                ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')

            set_nodes_axis(ax, column_nodes)
            # more room on the right for the efficiencies
            if len(column_nodes)>0:
                ax.set_xlim(min(column_nodes)/2.2, max(column_nodes)*2.8)
            ax.grid(axis='y', which='major', alpha=0.3)
            if irow==0:
                ax.set_title(setup)
            if irow<len(clusters)-1:
                ax.set_xlabel('')
            else:
                # the resolution under the number of nodes
                resos = series_resos.get(setup, {})
                ax.set_xticks(ax.get_xticks(), labels=[f'{n:g}\n({resos.get(n, "")})' for n in ax.get_xticks()],
                              fontsize=8.5)
                ax.set_xlabel('number of nodes\n(resolution)')

    axes[0, 0].set_ylim(0, 119)
    axes[0, 0].set_yticks([0, 25, 50, 75, 100])
    ylabel = label_rows(fig, axes, clusters, 'weak scaling efficiency [%]')

    # line styles on two rows, to fit above the two columns
    older = any(is_older(RESULTS_DIRS[(cluster, setup)]) for setup, cluster in results)
    handles = style_handles(older)
    legend = fig.legend(handles=handles, loc='lower center', ncol=(len(handles)+1)//2, frameon=False, fontsize=9,
                        bbox_to_anchor=(0.5, axes[0, 0].get_position().y1+0.03))

    fig_name = os.path.join(outdir, f'omp_best_weak_scaling_{timer.replace(" ", "")}_{"_".join(clusters)}.png')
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
