'''
Combined strong and weak scaling of one set of benchmark results (code version × cluster × setup), all
resolutions in one figure.

The performance 1/t is plotted as a function of the number of nodes:
  - one strong scaling curve per resolution (solid, colored), with its ideal
    scaling (dotted line of slope 1 from its first point);
  - every weak scaling series (dashed, dark grey): runs keeping the work per node
    constant, (reso, n) -> (2 reso, 8 n) -> ..., for numerical resolutions, with
    its ideal (dotted horizontal line from its first point).

--configs mpi  : MPI-only.
--configs best : fastest configuration on every number of nodes (MPI-only
                 included, marker = configuration).
--configs both : MPI-only and best side by side, sharing the axes.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: scaling_combo.plot(results_dir, configs='best', ...).

Examples (from any folder):
    python openmp/scaling_combo.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/scaling_combo.py <results folder> --configs both -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import load_results, resolutions, results_title, figure_name, add_results_arguments  # noqa: E402
from timings import config_times, best_time, is_mpi_only  # noqa: E402
from style import (results_styles, add_config_legend, save_figure, set_nodes_axis,  # noqa: E402
                   plot_config_markers)
from weak_scaling import series_from, RESO_FACTOR, NODES_FACTOR  # noqa: E402

WEAK_COLOR = '0.15'
IDEAL_COLOR = '0.4'
CMAP = 'viridis'


''' Curves per resolution: {reso: {nodes: (time, config)}}, of MPI-only (configs='mpi')
    or of the fastest configuration (configs='best') '''
def curves(times, configs):
    result = {}
    for reso, config_values in times.items():
        if configs=='mpi':
            curve = {n: (t, config) for config, v in config_values.items() if is_mpi_only(config)
                     for n, t in v.items()}
        else:
            curve = best_time(config_values)
        if curve:
            result[reso] = curve
    return result


''' All weak scaling series of at least 2 points among the curves: lists of (reso, nodes) '''
def weak_series(reso_curves):
    points = {(int(reso), n) for reso, curve in reso_curves.items() if reso.isdigit() for n in curve}
    series = []
    for reso, n in sorted(points):
        # not a start if the previous point of the series exists
        if n%NODES_FACTOR==0 and reso%RESO_FACTOR==0 and (reso//RESO_FACTOR, n//NODES_FACTOR) in points:
            continue
        chain = series_from(points, reso, n)
        if len(chain)>=2:
            series.append(chain)
    return series


''' Times per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Draw the strong scaling curves of all resolutions and the weak scaling series in
    ax, from the curves (see curves). markers: marker per configuration (results_styles).
    Returns the plotted nodes and performances, and the colors of the resolutions. '''
def draw(ax, reso_curves, markers):
    cmap = plt.get_cmap(CMAP)
    colors = {reso: cmap(0.85*i/max(len(reso_curves)-1, 1)) for i, reso in enumerate(reso_curves)}
    all_nodes, all_perfs = [], []
    for reso, curve in reso_curves.items():
        nodes = sorted(curve)
        perfs = [1./curve[n][0] for n in nodes]
        ax.plot(nodes, perfs, color=colors[reso], lw=1.7, zorder=3)
        plot_config_markers(ax, nodes, perfs, [curve[n][1] for n in nodes], markers, colors[reso])
        # ideal strong scaling from the first point
        ax.plot([nodes[0], nodes[-1]], [perfs[0], perfs[0]*nodes[-1]/nodes[0]],
                ls=':', lw=0.8, color=IDEAL_COLOR, zorder=1)
        all_nodes += nodes
        all_perfs += perfs
    for series in weak_series(reso_curves):
        nodes = [n for reso, n in series]
        perfs = [1./reso_curves[reso][n][0] for reso, n in series]
        ax.plot(nodes, perfs, ls='--', lw=1.3, color=WEAK_COLOR, zorder=2)
        # ideal weak scaling from the first point
        ax.plot([nodes[0], nodes[-1]], [perfs[0], perfs[0]], ls=':', lw=0.8, color=IDEAL_COLOR, zorder=1)
    return all_nodes, all_perfs, colors


''' Axes: log2 nodes, log performance '''
def finish_axes(ax, nodes, perfs):
    set_nodes_axis(ax, set(nodes))
    ax.set_yscale('log')
    ax.set_ylabel('performance 1/t [1/s]')
    ax.grid(axis='y', which='major', alpha=0.3)


''' Legend of the resolutions and line styles right of the axes '''
def add_legend(ax, colors):
    handles = [mlines.Line2D([], [], color=color, lw=1.7, label=reso) for reso, color in colors.items()]
    handles += [mlines.Line2D([], [], color=WEAK_COLOR, ls='--', lw=1.3, label='weak scaling'),
                mlines.Line2D([], [], color=IDEAL_COLOR, ls=':', lw=0.8, label='ideal')]
    return ax.legend(handles=handles, title='resolution', loc='upper left', bbox_to_anchor=(1.02, 1.),
                     fontsize=8, title_fontsize=8)


''' Combined strong and weak scaling figure of the benchmark results, written to outdir.
    configs: 'mpi', 'best' or 'both'. Returns the file names (none or one).
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, configs='best', outdir='.', timer='total', runs=None):
    times = load(results_dir, timer, runs)
    if len(times)==0:
        print('[scaling combo] no data in', results_dir)
        return []
    markers, core_configs, _ = results_styles([list(values) for values in times.values()])
    if markers is None:
        return []

    panels = ['mpi', 'best'] if configs=='both' else [configs]
    panel_curves = {panel: curves(times, panel) for panel in panels}
    if any(len(c)==0 for c in panel_curves.values()):
        print('[scaling combo] no MPI-only runs in', results_dir)
        return []
    if not any(weak_series(c) for c in panel_curves.values()):
        print('[scaling combo] no weak scaling series in', results_dir)
        return []

    fig, axes = plt.subplots(ncols=len(panels), figsize=(6*len(panels)-0.5*(len(panels)-1), 4.5),
                             sharex=True, sharey=True, squeeze=False)
    axes = axes[0]
    all_nodes, all_perfs = [], []
    for ax, panel in zip(axes, panels):
        nodes, perfs, colors = draw(ax, panel_curves[panel], markers)
        all_nodes += nodes
        all_perfs += perfs
        if len(panels)>1:
            ax.set_title('MPI-only' if panel=='mpi' else 'best configuration')
    for ax in axes:
        finish_axes(ax, all_nodes, all_perfs)
    for ax in axes[1:]:
        ax.set_ylabel('')

    legends = [add_legend(axes[-1], colors)]
    if 'best' in panels:
        shown = {config for curve in panel_curves['best'].values() for t, config in curve.values()}
        legends.append(add_config_legend(axes[-1], {cores: [c for c in group if c in shown]
                                                    for cores, group in core_configs.items()
                                                    if any(c in shown for c in group)},
                                         markers, loc='lower left', bbox_to_anchor=(1.02, 0.)))
        axes[-1].add_artist(legends[0])
    title = results_title(results_dir, timer=timer, extra='strong and weak scaling')
    if len(panels)>1:
        # above the titles of the panels, kept in the saved figure
        legends.append(fig.suptitle(title, y=1.02))
    else:
        axes[0].set_title(title)
    fig_name = figure_name(results_dir, f'combo_{configs}', timer=timer, outdir=outdir)
    save_figure(fig, fig_name, legends)
    return [fig_name]


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser, resolutions=False)
    parser.add_argument('--configs', choices=['mpi', 'best', 'both'], default='best',
                        help='mpi: MPI-only; best: fastest configuration; both: side by side')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.configs, args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
