'''
Figure of the SPACE report D2.9: strong scaling of the starting commit of SPACE (dev2024-10,
MPI-only: it has no OpenMP runs; thin line) and of the final SPACE release (SPACE-v1.0, best
configuration on every number of nodes, MPI-only included; thick line), each with respect to its own
smallest number of nodes, so that ideal scaling is speedup = number of nodes. One column per setup
(sedov 1024, cosmo 1024, galaxy highres), one row per machine, in the layout and colors of the paper
figure (openmp-paper-2026/best_strong_scaling.py). The parallel efficiency on the largest number of
nodes run with both versions is written next to the curves.

The comparisons are those of comparisons.py (COMPARISONS); MareNostrum 5 galaxy has
none (the only dev2024-10 run was built with another compiler): its panel shows SPACE-v1.0 only.

Example:
    python studies/space-report-D2-9/version_strong_scaling.py
    python studies/space-report-D2-9/version_strong_scaling.py -o <folder>
'''

import os
import sys

import matplotlib.lines as mlines
import matplotlib.ticker as mticker

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'studies', 'openmp-paper-2026'), os.path.join(REPO, 'analysis'),
                os.path.join(REPO, 'gather')]
from strong_scaling import load, own_scaling  # noqa: E402
from timings import best_time, is_mpi_only  # noqa: E402
from style import set_nodes_axis, save_figure  # noqa: E402
from best_speedup import CLUSTERS, CLUSTER_COLORS, setup_label  # noqa: E402
from best_strong_scaling import (IDEAL_COLOR, PANEL_WIDTH, PANEL_HEIGHT, DPI, annotate_efficiency,  # noqa: E402
                                 make_grid, label_rows)
from comparisons import ARCHIVE, REFERENCE, FINAL, COMPARISONS  # noqa: E402

SETUPS = [('sedov', '1024'), ('cosmo', '1024'), ('galaxy', 'highres')]
OLD_LABEL = 'dev2024-10 (MPI-only)'
NEW_LABEL = 'SPACE-v1.0 (best configuration)'


''' Strong scaling of both versions on every machine and setup: {(cluster, setup): (old, new)}, each
    {nodes: speedup with respect to its own smallest number of nodes}, old {} without a comparison
    (SPACE-v1.0 of FINAL then) '''
def load_all(archive, clusters):
    folders = {(cluster, setup): folder for setup, reso, cluster, folder in COMPARISONS}
    results = {}
    for cluster in clusters:
        for setup, reso in SETUPS:
            new_dir = os.path.join(archive, f'{folders.get((cluster, setup), FINAL)}_{cluster}_{setup}')
            if not os.path.isdir(new_dir):
                print('[D2.9] missing, left out:', new_dir)
                continue
            new = {n: t for n, (t, config) in best_time(load(new_dir).get(reso, {})).items()}
            old = {}
            if (cluster, setup) in folders:
                old_times = load(os.path.join(archive, f'{REFERENCE}_{cluster}_{setup}')).get(reso, {})
                old = next((values for config, values in old_times.items() if is_mpi_only(config)), {})
            if new:
                results[(cluster, setup)] = (own_scaling(old) if old else {}, own_scaling(new))
    return results


''' The old (thin) and new (thick) curves of a panel '''
def draw_curves(ax, old, new, color):
    for values, kwargs in [(old, dict(lw=1, alpha=0.6, markersize=3)), (new, dict(markersize=4))]:
        if not values:
            continue
        nodes = sorted(values)
        ax.plot(nodes, [values[n] for n in nodes], color=color, marker='o', **kwargs)


''' The figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, outdir=HERE, clusters=CLUSTERS):
    results = load_all(archive, clusters)
    fig, axes = make_grid(clusters, SETUPS, PANEL_WIDTH, PANEL_HEIGHT, wspace=0.05, hspace=0.08)
    all_speedups = []
    for icol, (setup, reso) in enumerate(SETUPS):
        # the panels of a column share the numbers of nodes
        column_nodes = {n for cluster in clusters for curve in results.get((cluster, setup), ()) for n in curve}
        for irow, cluster in enumerate(clusters):
            ax = axes[irow, icol]
            if column_nodes:
                ax.plot([min(column_nodes), max(column_nodes)], [min(column_nodes), max(column_nodes)],
                        color=IDEAL_COLOR, lw=1.5, zorder=0)
            if (cluster, setup) in results:
                old, new = results[(cluster, setup)]
                color = CLUSTER_COLORS[cluster]
                draw_curves(ax, old, new, color)
                # efficiencies on the largest number of nodes run with both: that of the higher curve
                # above it, the other one below
                common = set(old) & set(new)
                if not old:
                    # no dev2024-10 curve: the efficiency of SPACE-v1.0 on its largest number of nodes
                    n = max(new)
                    annotate_efficiency(ax, n, new[n], 100.*new[n]/n, color, 4)
                    ax.text(0.04, 0.95, 'no comparable\ndev2024-10 runs', transform=ax.transAxes, ha='left',
                            va='top', color='grey', fontsize=8)
                elif common:
                    n = max(common)
                    low, high = sorted([old, new], key=lambda curve: curve[n])
                    for curve, offset in [(low, -4), (high, 4)]:
                        annotate_efficiency(ax, n, curve[n], 100.*curve[n]/n, color, offset)
                all_speedups += list(old.values()) + list(new.values())
            else:
                ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')
            set_nodes_axis(ax, column_nodes)
            # more room on the right for the efficiencies
            if column_nodes:
                ax.set_xlim(min(column_nodes)/1.4, max(column_nodes)*1.9)
            ax.grid(axis='y', which='major', alpha=0.3)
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

    handles = [mlines.Line2D([], [], color='grey', lw=1, alpha=0.6, marker='o', markersize=3, label=OLD_LABEL),
               mlines.Line2D([], [], color='grey', lw=1.5, marker='o', markersize=4, label=NEW_LABEL),
               mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')]
    legend = fig.legend(handles=handles, loc='lower center', ncol=len(handles), frameon=False,
                        bbox_to_anchor=(0.5, axes[0, 0].get_position().y1+0.035))
    os.makedirs(outdir, exist_ok=True)
    fig_name = os.path.join(outdir, 'version_strong_scaling_dev2024-10_SPACE-v1.0.png')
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
