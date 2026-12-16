'''
Figure of the SPACE report D2.9: weak scaling efficiency of the starting commit of SPACE
(dev2024-10, MPI-only: it has no OpenMP runs; thin line) and of the final SPACE release (SPACE-v1.0,
best configuration on every number of nodes, MPI-only included; thick line), each with respect to its
own run on 1 node, along the standard series: 256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes. One
column per setup with weak scaling (sedov, cosmo; galaxy has no numerical resolution), one row per
machine, in the layout and colors of the paper figure (openmp-paper-2026/best_weak_scaling.py), as
version_strong_scaling.py. The efficiencies on the largest number of nodes run with both versions are
written next to the curves, the lowest one below its point.

The folders are those of version_strong_scaling.py. Where dev2024-10 has no series (only one
resolution was run), the panel shows SPACE-v1.0 only and says so.

Example:
    python studies/space-report-D2-9/version_weak_scaling.py
    python studies/space-report-D2-9/version_weak_scaling.py -o <folder>
'''

import os
import sys

import matplotlib.lines as mlines

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'studies', 'openmp-paper-2026'), os.path.join(REPO, 'analysis'),
                os.path.join(REPO, 'gather')]
import weak_scaling  # noqa: E402
from weak_scaling import series_times, own_efficiency  # noqa: E402
from timings import best_time, is_mpi_only  # noqa: E402
from style import set_nodes_axis, save_figure  # noqa: E402
from best_speedup import CLUSTERS, CLUSTER_COLORS  # noqa: E402
from best_strong_scaling import IDEAL_COLOR, DPI, annotate_efficiency, make_grid, label_rows  # noqa: E402
from best_weak_scaling import PANEL_WIDTH, PANEL_HEIGHT  # noqa: E402
from comparisons import ARCHIVE, REFERENCE, FINAL, COMPARISONS  # noqa: E402
from version_strong_scaling import OLD_LABEL, NEW_LABEL, draw_curves  # noqa: E402

SETUPS = ['sedov', 'cosmo']


''' Weak scaling efficiencies of both versions on every machine and setup: {(cluster, setup): (old,
    new, {nodes: resolution})}, old and new {nodes: efficiency in %}, old {} without a series '''
def load_all(archive, clusters):
    folders = {(cluster, setup): folder for setup, reso, cluster, folder in COMPARISONS}
    results = {}
    for cluster in clusters:
        for setup in SETUPS:
            new_dir = os.path.join(archive, f'{folders.get((cluster, setup), FINAL)}_{cluster}_{setup}')
            if not os.path.isdir(new_dir):
                print('[D2.9] missing, left out:', new_dir)
                continue
            times, series = weak_scaling.load(new_dir)
            if len(series)<2:
                print(f'[D2.9] no weak scaling series in {new_dir}')
                continue
            new = {n: t for n, (t, config) in best_time(series_times(times, series)).items()}
            old = {}
            old_dir = os.path.join(archive, f'{REFERENCE}_{cluster}_{setup}')
            if (cluster, setup) in folders and os.path.isdir(old_dir):
                old_times, old_series = weak_scaling.load(old_dir)
                if len(old_series)>=2:
                    old = next((values for config, values in series_times(old_times, old_series).items()
                                if is_mpi_only(config)), {})
            results[(cluster, setup)] = (own_efficiency(old) if old else {}, own_efficiency(new),
                                         {n: reso for reso, n in series})
    return results


''' The figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, outdir=HERE, clusters=CLUSTERS):
    results = load_all(archive, clusters)
    fig, axes = make_grid(clusters, SETUPS, PANEL_WIDTH, PANEL_HEIGHT, wspace=0.08, hspace=0.08)
    for icol, setup in enumerate(SETUPS):
        # the panels of a column share the numbers of nodes
        column_nodes = {n for cluster in clusters for curve in results.get((cluster, setup), ())[:2] for n in curve}
        resos = {n: r for cluster in clusters for n, r in results.get((cluster, setup), ({}, {}, {}))[2].items()}
        for irow, cluster in enumerate(clusters):
            ax = axes[irow, icol]
            ax.axhline(100., color=IDEAL_COLOR, lw=1.5, zorder=0)
            if (cluster, setup) in results:
                old, new, _ = results[(cluster, setup)]
                color = CLUSTER_COLORS[cluster]
                draw_curves(ax, old, new, color)
                if not old:
                    n = max(new)
                    annotate_efficiency(ax, n, new[n], new[n], color, -4)
                    ax.text(0.04, 0.05, 'no dev2024-10\nweak scaling series', transform=ax.transAxes, ha='left',
                            va='bottom', color='grey', fontsize=7)
                elif set(old) & set(new):
                    # efficiencies on the largest number of nodes run with both, the lowest below its point
                    n = max(set(old) & set(new))
                    low, high = sorted([old, new], key=lambda curve: curve[n])
                    for curve, offset in [(low, -4), (high, 4)]:
                        annotate_efficiency(ax, n, curve[n], curve[n], color, offset)
            else:
                ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')
            set_nodes_axis(ax, column_nodes)
            # more room on the right for the efficiencies
            if column_nodes:
                ax.set_xlim(min(column_nodes)/2.2, max(column_nodes)*2.8)
            ax.grid(axis='y', which='major', alpha=0.3)
            if irow==0:
                ax.set_title(setup)
            if irow<len(clusters)-1:
                ax.set_xlabel('')
            else:
                # the resolution under the number of nodes
                ax.set_xticks(ax.get_xticks(), labels=[f'{n:g}\n({resos.get(n, "")})' for n in ax.get_xticks()],
                              fontsize=8.5)
                ax.set_xlabel('number of nodes\n(resolution)')

    axes[0, 0].set_ylim(0, 119)
    axes[0, 0].set_yticks([0, 25, 50, 75, 100])
    ylabel = label_rows(fig, axes, clusters, 'weak scaling efficiency [%]')

    # on two rows, to fit above the two columns
    handles = [mlines.Line2D([], [], color='grey', lw=1, alpha=0.6, marker='o', markersize=3, label=OLD_LABEL),
               mlines.Line2D([], [], color='grey', lw=1.5, marker='o', markersize=4, label=NEW_LABEL),
               mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')]
    legend = fig.legend(handles=handles, loc='lower center', ncol=2, frameon=False, fontsize=9,
                        bbox_to_anchor=(0.5, axes[0, 0].get_position().y1+0.03))
    os.makedirs(outdir, exist_ok=True)
    fig_name = os.path.join(outdir, 'version_weak_scaling_dev2024-10_SPACE-v1.0.png')
    save_figure(fig, fig_name, [legend, ylabel], dpi=DPI)
    return fig_name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('-o', '--outdir', default=HERE, help='folder for the figure (default: this study folder)')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='machines, one row each')
    args = parser.parse_args()
    plot(args.archive, args.outdir, args.clusters)
