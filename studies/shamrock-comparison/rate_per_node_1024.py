'''
Figure: RAMSES (CPU nodes) and Shamrock (GPU nodes) on the Sedov blast wave with a uniform grid,
compared per node, as a function of the number of nodes. Top panel: cell updates per second of the
whole run; middle panel: the same per node; bottom panel: ratio Shamrock / RAMSES of the rate per
node. One color per cluster; Shamrock solid with circles, RAMSES dashed.

Shamrock: weak scaling with 256^3 cells per GPU, 4 GPUs per node on MareNostrum 5 (H100) and
MeluXina (A100), 8 on LUMI (GCDs: a MI250X holds two, seen as two GPUs). Its runs on less than a
full node (1 or 2 GPUs, fractions of a node on the x axis) are drawn with open markers in the top
panel only: without communication between GPUs, their rate times the GPUs of a node would
overestimate a node.

RAMSES: strong scaling at a fixed resolution (RESOLUTION, 1024^3 by default, the one with the most
numbers of nodes), with the fastest MPI×OMP configuration. Its rate per node depends little on the
load per node (within about 5% for loads from 0.5 to 16 times that of Shamrock), so it can be compared
with Shamrock on the same number of nodes although the two do not have the same number of cells.
Runs with steps shorter than MIN_STEP_TIME are left out: the step times are printed with 2 decimals.

RAMSES benchmark results: SPACE-v1.0 (commit f5b7b39b), except MeluXina sedov (older OpenMP
version e9846974). Shamrock: see load_data.py. The figure with RAMSES at exactly the load per node
of Shamrock is rate_vs_nodes.py.

Examples:
    python studies/shamrock-comparison/rate_per_node_1024.py
    python studies/shamrock-comparison/rate_per_node_1024.py -o studies/shamrock-comparison
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from load_data import load_shamrock, load_ramses_rates, SHAMROCK_JSON  # noqa: E402
from style import save_figure  # noqa: E402
from results import CLUSTER_LABELS  # noqa: E402
from rate_vs_nodes import ARCHIVE, CLUSTERS, RESULTS_DIRS, CLUSTER_COLORS, nodes_label  # noqa: E402

# RAMSES resolution
RESOLUTION = 1024
# GPUs of a node in the Shamrock runs, for the legend
NODE_GPUS = {'marenostrum': '4 H100', 'lumi': '4 MI250X = 8 GCDs', 'meluxina': '4 A100'}
STYLES = {'Shamrock': dict(ls='-', marker='o', ms=6.5), 'RAMSES': dict(ls='--', marker='')}
# shortest RAMSES step [s] to be used: the times of the steps have 2 decimals in the logs
MIN_STEP_TIME = 0.15
DPI = 300


''' Draw one curve {x: value}: with markers (if its style has one), filled with a white edge (to
    separate overlapping markers), open for the x in open_points '''
def draw(ax, curve, color, code, open_points=()):
    xs = sorted(curve)
    style = STYLES[code]
    ax.plot(xs, [curve[x] for x in xs], color=color, ls=style['ls'], lw=1.5, zorder=2)
    if not style['marker']:
        return
    for x in xs:
        is_open = x in open_points
        ax.plot(x, curve[x], marker=style['marker'], ms=style['ms'], ls='', mfc='white' if is_open else color,
                mec=color if is_open else 'white', mew=1.5 if is_open else 0.8, zorder=3)


''' Make the figure, written to outdir. Returns the file name, None if there is no data. '''
def plot(archive=ARCHIVE, shamrock_json=SHAMROCK_JSON, clusters=CLUSTERS, outdir='.', resolution=RESOLUTION):
    shamrock = load_shamrock(shamrock_json)
    # per cluster and code: {nodes: (rate, rate per node)}, nodes a fraction for less than a node
    data = {}
    # Shamrock runs on less than a node, per cluster (open markers)
    partial = {}
    for cluster in clusters:
        runs = [run for run in shamrock if run['cluster']==cluster]
        data[(cluster, 'Shamrock')] = {run['node_fraction']: (run['rate'], run['rate']/run['node_fraction'])
                                       for run in runs}
        partial[cluster] = {run['node_fraction'] for run in runs if run['node_fraction']<1}
        results_dir = os.path.join(archive, RESULTS_DIRS[cluster])
        if not os.path.isdir(results_dir):
            print(f'[shamrock comparison] no benchmark results {RESULTS_DIRS[cluster]} in {archive}')
            continue
        # RAMSES at the given resolution, on every number of nodes with long enough steps
        ramses = {}
        for (reso, nodes), run in sorted(load_ramses_rates(results_dir).items()):
            if reso!=resolution:
                continue
            if run['step_time']<MIN_STEP_TIME:
                print(f'  RAMSES {cluster} {reso}^3 on {nodes} nodes left out: {run["step_time"]:.3f} s/step')
                continue
            ramses[nodes] = (run['rate'], run['rate']/nodes)
            print(f'  RAMSES {cluster} {reso}^3 on {nodes} nodes: {run["step_time"]:.3f} s/step, '
                  f'mpi{run["mpi_procs_per_node"]} omp{run["omp_threads"]} ({run["repeats"]} repeats)')
        data[(cluster, 'RAMSES')] = ramses
    if not any(data.values()):
        print('[shamrock comparison] no data')
        return None

    fig, (ax_rate, ax_node, ax_ratio) = plt.subplots(3, 1, figsize=(6.4, 8.2), sharex=True,
                                                     gridspec_kw={'height_ratios': [1.3, 1, 0.6], 'hspace': 0.06})
    all_x = set()
    # highest plotted rate per node
    node_max = 0.
    for (cluster, code), curve in data.items():
        if not curve:
            continue
        all_x |= set(curve)
        color = CLUSTER_COLORS[cluster]
        part = partial[cluster] if code=='Shamrock' else ()
        draw(ax_rate, {x: v[0] for x, v in curve.items()}, color, code, part)
        # per node: Shamrock only on full nodes, one GPU alone does not communicate, so its rate
        # times the GPUs of a node overestimates that of a node
        per_node = {x: v[1] for x, v in curve.items() if x not in part}
        draw(ax_node, per_node, color, code)
        node_max = max([node_max, *per_node.values()])

    # ratio Shamrock / RAMSES per node, on the full nodes where both have a point
    print('Shamrock / RAMSES per node:')
    ratio_values = []
    for cluster in clusters:
        sh, ra = data.get((cluster, 'Shamrock'), {}), data.get((cluster, 'RAMSES'), {})
        ratios = {x: sh[x][1]/ra[x][1] for x in set(sh) & set(ra) if x>=1}
        for x in sorted(ratios):
            print(f'  {CLUSTER_LABELS.get(cluster, cluster)} {x:g} nodes: '
                  f'{sh[x][1]:.3e} / {ra[x][1]:.3e} = {ratios[x]:.2f}')
        if ratios:
            ratio_values += ratios.values()
            draw(ax_ratio, ratios, CLUSTER_COLORS[cluster], 'Shamrock')
    ax_ratio.axhline(1., color='0.5', lw=1, zorder=1)
    ax_ratio.set_ylabel('Shamrock / RAMSES\nper node')
    if ratio_values:
        ax_ratio.set_ylim(min(0.9, min(ratio_values)-0.1), max(ratio_values)+0.15)

    # x axis: number of nodes, powers of 2
    xticks = [2.**i for i in range(-3, 10) if min(all_x)<=2**i<=max(all_x)]
    for ax in (ax_rate, ax_node, ax_ratio):
        ax.set_xscale('log', base=2)
        ax.set_xticks(xticks)
        ax.xaxis.set_minor_locator(mticker.NullLocator())
        ax.grid(which='major', alpha=0.3)
        ax.set_xlim(min(all_x)/1.5, max(all_x)*1.5)
    ax_ratio.set_xticklabels([nodes_label(x) for x in xticks])
    ax_ratio.set_xlabel('number of nodes')

    ax_rate.set_yscale('log')
    ax_rate.set_ylabel('cell updates per second')
    ax_node.set_ylabel('cell updates per second per node')
    ax_node.set_ylim(0, 1.08*node_max)
    ax_node.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f'{v/1e8:g}e8' if v else '0'))

    # no white edge in the legend: it would cut the line next to the marker
    handles = [mlines.Line2D([], [], color=CLUSTER_COLORS[c], lw=6,
                             label=f'{CLUSTER_LABELS.get(c, c)} (GPU node: {NODE_GPUS[c]})') for c in clusters]
    handles += [mlines.Line2D([], [], color='0.3', lw=1.5, label='Shamrock, 256³ per GPU (GPU nodes)',
                              **STYLES['Shamrock']),
                mlines.Line2D([], [], color='0.3', lw=1.5, label=f'RAMSES, {resolution}³ (CPU nodes, best MPI×OMP)',
                              **STYLES['RAMSES']),
                mlines.Line2D([], [], color='0.3', marker='o', mfc='white', ls='', ms=6.5, mew=1.5,
                              label='Shamrock, part of a node')]
    legend = ax_rate.legend(handles=handles, loc='upper left', fontsize=8, frameon=False)
    ax_node.text(0.99, 0.03, 'RAMSES MeluXina: older OpenMP version (e9846974)', transform=ax_node.transAxes,
                 ha='right', va='bottom', fontsize=7.5, color='0.4')
    fig.align_ylabels([ax_rate, ax_node, ax_ratio])
    title = fig.suptitle('Sedov, uniform grid: Shamrock (GPU) vs RAMSES SPACE-v1.0 (CPU)', y=0.92, fontsize=11)

    fig_name = os.path.join(outdir, f'shamrock_ramses_rate_per_node_{resolution}.png')
    # the extra artists replace the default ones in the tight bounding box: all of them are given
    save_figure(fig, fig_name, [legend, title], dpi=DPI)
    return fig_name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the RAMSES benchmark results (default {ARCHIVE})')
    parser.add_argument('--shamrock', default=SHAMROCK_JSON, help=f'Shamrock JSON file (default {SHAMROCK_JSON})')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters to draw')
    parser.add_argument('-r', '--resolution', type=int, default=RESOLUTION,
                        help=f'RAMSES resolution (default {RESOLUTION})')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.shamrock, args.clusters, args.outdir, args.resolution) else 1)
