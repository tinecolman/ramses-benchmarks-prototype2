'''
Figure: RAMSES (CPU nodes) and Shamrock (GPU nodes) on the Sedov blast wave with a uniform grid,
compared per node. x: number of nodes, so that both codes are compared on the same hardware.
Top panel: cell updates per second of the whole run; bottom panel: the same per node. One color
per cluster; Shamrock solid with circles, RAMSES dashed with triangles. Two axes on top give the
number of cells as a multiple of 256^3 (= number of GPUs of the Shamrock weak scaling, 2^24 cells
per GPU): 4 GPUs per node on MareNostrum 5 and MeluXina, 8 GCDs per node on LUMI.

RAMSES is taken at the same number of cells per node as Shamrock on full nodes (2^26 on
MareNostrum 5 and MeluXina, 2^27 on LUMI), with its fastest MPI×OMP configuration. RAMSES only has
cubic boxes (512^3, 1024^3, 2048^3 = 8, 64, 512 × 256^3). Shamrock runs on less than a full node
(1 or 2 GPUs, fractions of a node on the x axis) are drawn with open markers in the top panel only:
without communication between GPUs, their rate times the GPUs of a node would overestimate a node.
The ratio Shamrock / RAMSES is written in the bottom panel where both have a point.

RAMSES benchmark results: SPACE-v1.0 (commit f5b7b39b), except MeluXina sedov (older OpenMP
version e9846974). Shamrock: see load_data.py.

Examples:
    python studies/shamrock-comparison/rate_vs_nodes.py
    python studies/shamrock-comparison/rate_vs_nodes.py -o studies/shamrock-comparison
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from load_data import load_shamrock, load_ramses_rates, SHAMROCK_JSON, GPUS_PER_NODE, CELLS_PER_GPU  # noqa: E402
from style import save_figure  # noqa: E402
from results import CLUSTER_LABELS  # noqa: E402

ARCHIVE = os.path.expanduser('~/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0')
# clusters with both codes, in the order of the legend
CLUSTERS = ['marenostrum', 'lumi', 'meluxina']
RESULTS_DIRS = {'marenostrum': 'benchmark_openmp_2026-10-14_f5b7b39b_marenostrum_sedov',
                'lumi': 'benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov',
                # MeluXina sedov was only run with the older OpenMP version
                'meluxina': 'benchmark_openmp_2026-05-20_e9846974_meluxina_sedov'}
# colors of the paper (openmp-paper-2026/best_speedup.py)
CLUSTER_COLORS = {'marenostrum': '#1F3A68', 'lumi': '#B5462F', 'meluxina': '#CC9124'}
# line style, marker, marker size; RAMSES drawn above Shamrock where they overlap
STYLES = {'Shamrock': dict(ls='-', marker='o', ms=6.5), 'RAMSES': dict(ls='--', marker='^', ms=8.5)}
ZORDERS = {'Shamrock': 3, 'RAMSES': 4}
DPI = 300


''' Tick label of a number of nodes, possibly a fraction of a node (1/4) '''
def nodes_label(n):
    return f'{n:g}' if n>=1 else f'1/{round(1/n)}'


''' Tick label of a multiple of 256^3, none below 1 (less than one GPU) '''
def cells_label(x):
    return f'{x:g}' if x>=1 else ''


''' Draw one curve {x: value}: full nodes filled with a white edge (to separate overlapping markers),
    less than a node (in partial) open '''
def draw(ax, curve, color, code, partial=()):
    xs = sorted(curve)
    style = STYLES[code]
    ax.plot(xs, [curve[x] for x in xs], color=color, ls=style['ls'], lw=1.5, zorder=2)
    for x in xs:
        is_open = x in partial
        ax.plot(x, curve[x], marker=style['marker'], ms=style['ms'], ls='', mfc='white' if is_open else color,
                mec=color if is_open else 'white', mew=1.5 if is_open else 0.8, zorder=ZORDERS[code])


''' Make the figure, written to outdir. Returns the file name, None if there is no data. '''
def plot(archive=ARCHIVE, shamrock_json=SHAMROCK_JSON, clusters=CLUSTERS, outdir='.'):
    shamrock = load_shamrock(shamrock_json)
    # per cluster and code: {nodes: (rate, rate per node)}, nodes a fraction for less than a node
    data = {}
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
        # RAMSES at the cells per node of Shamrock on full nodes
        ramses = {}
        for (reso, nodes), best in load_ramses_rates(results_dir).items():
            if nodes*GPUS_PER_NODE[cluster]*CELLS_PER_GPU==best['cells']:
                ramses[nodes] = (best['rate'], best['rate']/nodes)
                print(f'  RAMSES {cluster} {reso}^3 on {nodes} nodes: {best["step_time"]:.3f} s/step, '
                      f'mpi{best["mpi_procs_per_node"]} omp{best["omp_threads"]} ({best["repeats"]} repeats)')
        data[(cluster, 'RAMSES')] = ramses
    if not any(data.values()):
        print('[shamrock comparison] no data')
        return None

    fig, (ax_rate, ax_node) = plt.subplots(2, 1, figsize=(6.4, 7.2), sharex=True,
                                           gridspec_kw={'height_ratios': [1.3, 1], 'hspace': 0.06})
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
        # per node only on full nodes: one GPU alone does not communicate, so its rate times the
        # GPUs of a node overestimates that of a node
        per_node = {x: v[1] for x, v in curve.items() if x not in part}
        draw(ax_node, per_node, color, code)
        node_max = max([node_max, *per_node.values()])

    # ratio Shamrock / RAMSES per node where both have a point, above right of the higher one
    print('Shamrock / RAMSES, per node at the same cells per node:')
    for cluster in clusters:
        sh, ra = data.get((cluster, 'Shamrock'), {}), data.get((cluster, 'RAMSES'), {})
        for x in sorted(set(sh) & set(ra)):
            ratio = sh[x][1]/ra[x][1]
            print(f'  {CLUSTER_LABELS.get(cluster, cluster)} {x:g} nodes: '
                  f'{sh[x][1]:.3e} / {ra[x][1]:.3e} = {ratio:.2f}')
            ax_node.annotate(f'×{ratio:.2f}', (x, max(sh[x][1], ra[x][1])), xytext=(5, 7),
                             textcoords='offset points', fontsize=8.5, ha='left', va='bottom', color='0.2',
                             bbox=dict(boxstyle='square,pad=0.1', fc='white', ec='none'))

    # main x axis: number of nodes, powers of 2
    xticks = [2.**i for i in range(-3, 10) if min(all_x)<=2**i<=max(all_x)]
    for ax in (ax_rate, ax_node):
        ax.set_xscale('log', base=2)
        ax.set_xticks(xticks)
        ax.xaxis.set_minor_locator(mticker.NullLocator())
        ax.grid(which='major', alpha=0.3)
        ax.set_xlim(min(all_x)/1.5, max(all_x)*2.2)
    ax_node.set_xticklabels([nodes_label(x) for x in xticks])
    ax_node.set_xlabel('number of nodes')

    ax_rate.set_yscale('log')
    ax_rate.set_ylabel('cell updates per second')
    ax_node.set_ylabel('cell updates per second per node')
    # room above the highest point for the ratios
    ax_node.set_ylim(0, 1.12*node_max)
    ax_node.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f'{v/1e8:g}e8' if v else '0'))

    # number of cells / 256^3 on top, one axis per number of GPUs per node
    tops = []
    groups = {}
    for cluster in clusters:
        groups.setdefault(GPUS_PER_NODE[cluster], []).append(CLUSTER_LABELS.get(cluster, cluster))
    for i, (gpus, names) in enumerate(sorted(groups.items())):
        top = ax_rate.secondary_xaxis(1 + 0.14*i, functions=(lambda n, g=gpus: n*g, lambda x, g=gpus: x/g))
        top.set_xticks([n*gpus for n in xticks], labels=[cells_label(n*gpus) for n in xticks], fontsize=8.5)
        top.xaxis.set_minor_locator(mticker.NullLocator())
        top.set_xlabel(f'cells / 256³ = Shamrock GPUs, {gpus} per node ({", ".join(names)})',
                       fontsize=8.5, labelpad=2)
        # the cubic boxes once, above the top axis
        if i==len(groups)-1:
            top.set_xlabel(top.get_xlabel() + '\n[8 = 512³, 64 = 1024³, 512 = 2048³]', fontsize=8.5, labelpad=2)
        tops.append(top)

    handles = [mlines.Line2D([], [], color=CLUSTER_COLORS[c], lw=6, label=CLUSTER_LABELS.get(c, c))
               for c in clusters]
    # no white edge in the legend: it would cut the line next to the marker
    handles += [mlines.Line2D([], [], color='0.3', lw=1.5, label=f'{code} ({hw})', **STYLES[code])
                for code, hw in (('Shamrock', 'GPU nodes'), ('RAMSES', 'CPU nodes, best MPI×OMP'))]
    handles.append(mlines.Line2D([], [], color='0.3', marker='o', mfc='white', ls='', ms=6.5, mew=1.5,
                                 label='Shamrock, part of a node'))
    legend = ax_rate.legend(handles=handles, loc='upper left', fontsize=8.5, frameon=False)
    ax_node.text(0.99, 0.03, 'RAMSES MeluXina: older OpenMP version (e9846974)', transform=ax_node.transAxes,
                 ha='right', va='bottom', fontsize=7.5, color='0.4')
    title = fig.suptitle('Sedov, uniform grid: Shamrock (GPU) vs RAMSES SPACE-v1.0 (CPU)', y=1.09, fontsize=11)

    fig_name = os.path.join(outdir, 'shamrock_ramses_rate_sedov.png')
    # the extra artists replace the default ones in the tight bounding box: all of them are given
    save_figure(fig, fig_name, [legend, title, *tops], dpi=DPI)
    return fig_name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the RAMSES benchmark results (default {ARCHIVE})')
    parser.add_argument('--shamrock', default=SHAMROCK_JSON, help=f'Shamrock JSON file (default {SHAMROCK_JSON})')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters to draw')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.shamrock, args.clusters, args.outdir) else 1)
