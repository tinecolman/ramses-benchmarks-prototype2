'''
Figure of the SPACE report D1.8: performance of the final SPACE OpenMP version (SPACE-v1.0) on the
different clusters. One panel per setup (sedov 1024, cosmo 1024, galaxy highres), one color per
cluster (Leonardo, MareNostrum 5, LUMI, MeluXina).

--quantity time (default): execution time of the best MPI×OMP configuration on every number of
  nodes (the fastest one, MPI-only included), log-log, with the ideal scaling line of every cluster
  in its color (light). A lower curve is a faster cluster.
--quantity speedup: strong scaling speedup of the best configuration, every curve relative to its own
  smallest number of nodes (how well every cluster scales).
--quantity relative: time divided by that of the fastest cluster (best configuration) on the same
  number of nodes: 1 is the fastest cluster, 1.3 means 30% slower. Shows the differences between the
  clusters without the scaling.
--mpi also draws MPI-only, thin and dashed, in the color of the cluster.
The marker of every point shows its MPI×OMP configuration (a cross for MPI-only), the same in all
panels, with the legend right of them.

The benchmark results, colors and the setup names are those of the paper
(openmp-paper-2026/best_speedup.py: results_name, commit f5b7b39b), with Leonardo added. MeluXina sedov
and cosmo were run only with the older OpenMP version e9846974: drawn dashed (in the legend).

Built from analysis/execution_time.py and analysis/strong_scaling.py (curves and panel axes).

Examples:
    python studies/space-report-D1-8/cluster_comparison.py -o studies/space-report-D1-8
    python studies/space-report-D1-8/cluster_comparison.py -o studies/space-report-D1-8 --quantity speedup
    python studies/space-report-D1-8/cluster_comparison.py --quantity relative
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather'),
                os.path.join(REPO, 'studies', 'openmp-paper-2026')]
from style import results_styles, add_config_legend, save_figure, set_nodes_axis  # noqa: E402
from results import CLUSTER_LABELS  # noqa: E402
import strong_scaling  # noqa: E402
import execution_time  # noqa: E402
import best_speedup  # noqa: E402
from best_speedup import ARCHIVE, SETUPS, results_name, setup_label, is_older  # noqa: E402

# clusters, in the order of the legend
CLUSTERS = ['leonardo', 'marenostrum', 'lumi', 'meluxina']
# colors of the paper, with Leonardo added
CLUSTER_COLORS = dict(best_speedup.CLUSTER_COLORS, leonardo='#3C8D5A')
PANEL_SIZE = 3.2
DPI = 300
# space between the panels and the legends above and right of them, in figure fraction
LEGEND_GAP = 0.01


''' Times of every configuration (config_times) of every (cluster, setup) in the archive '''
def load_all(archive):
    data = {}
    for setup, reso in SETUPS:
        for cluster in CLUSTERS:
            results_dir = os.path.join(archive, results_name(cluster, setup))
            if not os.path.isdir(results_dir):
                print(f'[D1.8] no benchmark results {results_name(cluster, setup)} in {archive}')
                continue
            times = strong_scaling.load(results_dir).get(reso)
            if times:
                data[(cluster, setup)] = times
            else:
                print(f'[D1.8] no {setup} {reso} runs in {results_name(cluster, setup)}')
    return data


''' Curves of one cluster (not drawn): best configuration, and MPI-only if show_mpi (thin, dashed),
    the values being the times {nodes: time} for every quantity but speedup (converted later by
    convert_panel); the whole cluster dashed if it is an older version '''
def cluster_curves(times, quantity, color, older, show_mpi):
    values_of = strong_scaling.speedups_of if quantity=='speedup' else execution_time.times_of
    curves = strong_scaling.entry_curves(strong_scaling.folder_curves(times, 'best', show_mpi), 'best',
                                         values_of, color=color)
    for curve in curves:
        curve['kind'] = 'mpi' if curve['style'].get('ls')=='--' else 'best'
        if older:
            # the older version dashed, its MPI-only dotted
            curve['style']['ls'] = ':' if curve['kind']=='mpi' else '--'
    return curves


''' The values of the curves of a panel for the quantity, in place:
      relative: time divided by the fastest best configuration of all clusters on the same
                number of nodes (1 = the fastest cluster).
    Returns the reference {nodes: time} for relative, None otherwise. '''
def convert_panel(curves, quantity):
    if quantity!='relative':
        return None
    ref = {}
    for curve in curves:
        if curve['kind']=='best':
            for n, t in curve['speedups'].items():
                ref[n] = min(t, ref.get(n, t))
    for curve in curves:
        curve['speedups'] = {n: t/ref[n] for n, t in curve['speedups'].items() if n in ref}
    return ref


''' Axes of a relative panel: log2 nodes, linear ratio from 1, a line at 1 (the fastest cluster) '''
def finish_relative(ax, curves):
    nodes = [n for curve in curves for n in curve['speedups']]
    values = [v for curve in curves for v in curve['speedups'].values()]
    set_nodes_axis(ax, set(nodes))
    ax.axhline(1., color=strong_scaling.IDEAL_COLOR, lw=1.5, zorder=0)
    ax.set_ylim(0.97, 1.+1.08*(max(values)-1.))
    ax.grid(axis='y', which='major', alpha=0.3)


YLABELS = {'time': 'time [s]', 'speedup': 'strong scaling speedup',
           'relative': 'time relative to the fastest cluster'}


''' The figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, outdir='.', quantity='time', show_mpi=False):
    data = load_all(archive)
    fig, axes = plt.subplots(1, len(SETUPS), figsize=(PANEL_SIZE*len(SETUPS), PANEL_SIZE+0.5), squeeze=False)
    axes = axes[0]
    older_any = False
    panels = {}
    for setup, reso in SETUPS:
        curves = panels[setup] = []
        for cluster in CLUSTERS:
            if (cluster, setup) not in data:
                continue
            older = is_older(results_name(cluster, setup))
            older_any |= older
            curves += cluster_curves(data[(cluster, setup)], quantity, CLUSTER_COLORS[cluster], older, show_mpi)
    # the same marker for a configuration in all panels: assigned over the configurations on the
    # curves (None, plain circles, if there are not enough marker shapes)
    markers, core_configs, _ = results_styles([list(curve['configs'].values())
                                               for curves in panels.values() for curve in curves])
    for ax, (setup, reso) in zip(axes, SETUPS):
        ax.set_title(setup_label(setup, reso))
        curves = panels[setup]
        if not curves:
            continue
        convert_panel(curves, quantity)
        strong_scaling.draw_curves(ax, None, curves, markers)
        if quantity=='time':
            execution_time.finish_panel(ax, curves, ylabel='', ideal='per_color')
        elif quantity=='speedup':
            strong_scaling.finish_panel(ax, curves)
        else:
            finish_relative(ax, curves)
        ax.set_ylabel('')
        ax.set_box_aspect(1)
    axes[0].set_ylabel(YLABELS[quantity])
    fig.tight_layout()

    # legend above the panels: the clusters, then the line styles
    handles = [mlines.Line2D([], [], color=CLUSTER_COLORS[c], lw=2, label=CLUSTER_LABELS.get(c, c))
               for c in CLUSTERS]
    if show_mpi:
        handles.append(mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='MPI-only'))
    if older_any:
        handles.append(mlines.Line2D([], [], color='grey', lw=1.5, ls='--', label='older OpenMP version (e9846974)'))
    if quantity=='relative':
        handles.append(mlines.Line2D([], [], color=strong_scaling.IDEAL_COLOR, lw=1.5, label='fastest cluster'))
    else:
        per_color = quantity=='time'
        handles.append(mlines.Line2D([], [], color='grey' if per_color else strong_scaling.IDEAL_COLOR,
                                     lw=1.5, alpha=0.35 if per_color else 1, label='ideal'))
    # just above the panel titles (the square panels leave empty space at the top of the figure)
    fig.canvas.draw()
    top = max(ax.title.get_window_extent().transformed(fig.transFigure.inverted()).y1 for ax in axes)
    legend = fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.5, top+LEGEND_GAP), ncol=4,
                        frameon=False)
    legends = [legend]
    # the configurations right of the panels
    if core_configs:
        box = axes[-1].get_window_extent().transformed(fig.transFigure.inverted())
        legends.append(add_config_legend(fig, core_configs, markers, loc='center left',
                                         bbox_to_anchor=(box.x1+LEGEND_GAP, (box.y0+box.y1)/2), frameon=False))
    os.makedirs(outdir, exist_ok=True)
    name = os.path.join(outdir, f'cluster_comparison_{quantity}_best{"_mpi" if show_mpi else ""}_SPACE-v1.0.png')
    save_figure(fig, name, legends, dpi=DPI)
    return name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('-o', '--outdir', default=HERE, help='folder for the figure (default: this study folder)')
    parser.add_argument('--quantity', choices=['time', 'speedup', 'relative'], default='time',
                        help='execution time (default), strong scaling speedup, or time relative to the fastest cluster')
    parser.add_argument('--mpi', action='store_true', help='also draw MPI-only (thin, dashed)')
    args = parser.parse_args()
    plot(args.archive, args.outdir, args.quantity, args.mpi)
