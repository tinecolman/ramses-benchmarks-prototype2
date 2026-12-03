'''
Weak scaling of one set of benchmark results (code version × cluster × setup), standard series.

The standard series starts on 1 node at the smallest resolution, and keeps the
work per node constant: doubling the resolution (8 times more cells in 3D) goes
with 8 times more nodes, e.g. 256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes.
Only setups with numerical resolutions (uniform grids) have weak scaling. The
other series (starting on more nodes or at a larger resolution) are shown in the
combined strong and weak scaling figure (scaling_combo.py).

The efficiency is E = t_ref / t, so that ideal weak scaling is E = 100%.

--configs mpi  : MPI-only, t_ref its time at the start of the series.
--configs best : MPI-only and the fastest configuration on every number of nodes
                 (MPI-only included, marker = configuration), each curve with
                 respect to its own start, as in the paper.
--configs all  : every MPI×OMP configuration, all with respect to the same t_ref,
                 the time of MPI-only at the start of the series (of the fastest
                 configuration if there is no MPI-only run there), so that a curve
                 above another one is faster.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: weak_scaling.plot(results_dir, configs='all', ...).

Examples (from any folder):
    python openmp/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/weak_scaling.py <results folder> --configs all -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import load_results, resolutions, results_title, figure_name, add_results_arguments  # noqa: E402
from timings import config_times, best_time, is_mpi_only  # noqa: E402
from style import (results_styles, add_config_legend, side_legend, save_figure, set_nodes_axis,  # noqa: E402
                   draw_mpi_curve, draw_best_curve, draw_all_curves, mpi_best_handles,
                   annotate_point, MPI_COLOR, BEST_COLOR)

IDEAL_COLOR = 'lightgrey'
# work per node constant: resolution x2 <-> nodes x8 (3D)
RESO_FACTOR = 2
NODES_FACTOR = 8


''' Points (reso, nodes) present in the times per resolution ({reso: config_times}),
    for the numerical resolutions '''
def run_points(times):
    return {(int(reso), n) for reso, configs in times.items() if reso.isdigit()
            for values in configs.values() for n in values}


''' Weak scaling series starting at (reso, nodes): the points (2 reso, 8 nodes), ...
    present in points, as a list of (reso, nodes) with the resolution as a string '''
def series_from(points, reso, nodes):
    chain = [(reso, nodes)]
    while (chain[-1][0]*RESO_FACTOR, chain[-1][1]*NODES_FACTOR) in points:
        chain.append((chain[-1][0]*RESO_FACTOR, chain[-1][1]*NODES_FACTOR))
    return [(str(r), n) for r, n in chain]


''' Standard weak scaling series: from the smallest resolution on 1 node. Empty if
    there is no numerical resolution, or no run on 1 node at the smallest one. '''
def standard_series(times):
    points = run_points(times)
    if len(points)==0:
        return []
    reso0 = min(reso for reso, n in points)
    return series_from(points, reso0, 1) if (reso0, 1) in points else []


''' Times along a series of every configuration: {config: {nodes: time}} '''
def series_times(times, series):
    values = {}
    for reso, n in series:
        for config, config_values in times[reso].items():
            if n in config_values:
                values.setdefault(config, {})[n] = config_values[n]
    return values


''' Efficiency (in %) of a curve {nodes: time} with respect to its own start '''
def own_efficiency(times):
    n0 = min(times)
    return {n: 100.*times[n0]/t for n, t in times.items()}


''' Efficiency (in %) of every configuration along a series, all with respect to the
    time of MPI-only at its start (of the fastest configuration if there is no
    MPI-only run there): {config: {nodes: efficiency}} '''
def efficiency_curves(values):
    n0 = min(n for config_values in values.values() for n in config_values)
    mpi = next((v for config, v in values.items() if is_mpi_only(config)), {})
    ref = mpi[n0] if n0 in mpi else best_time(values)[n0][0]
    return {config: {n: 100.*ref/t for n, t in config_values.items()} for config, config_values in values.items()}


''' MPI-only curve and curve of the fastest configuration along a series, each with
    respect to its own start: {nodes: efficiency} and {nodes: (efficiency, config)} '''
def mpi_best_curves(values):
    mpi = next((v for config, v in values.items() if is_mpi_only(config)), {})
    best = best_time(values)
    best_effs = own_efficiency({n: t for n, (t, config) in best.items()})
    return own_efficiency(mpi) if mpi else {}, {n: (best_effs[n], best[n][1]) for n in best}


''' Times per resolution of the benchmark results, and its standard weak scaling series '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return times, standard_series(times)


''' Draw the weak scaling along a series in ax (configs: mpi, best or all), from the
    times of its configurations (series_times). Returns the plotted nodes and
    efficiencies, and the artists for the legends. '''
def draw(ax, values, configs, markers, colors, core_configs):
    ax.axhline(100., color=IDEAL_COLOR, lw=1.5, zorder=0)
    ideal = mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')
    legends = []
    if configs=='all':
        nodes, effs, handles = draw_all_curves(ax, efficiency_curves(values), markers, colors)
        legends.append(side_legend(ax, handles+[ideal], title='MPI×OMP'))
    else:
        mpi, best = mpi_best_curves(values)
        if configs=='mpi':
            best = {}
        nodes, effs = draw_mpi_curve(ax, mpi)
        best_nodes, best_effs = draw_best_curve(ax, best, markers) if best else ([], [])
        # the efficiency at the last point, the lowest one below its point
        mpi_lower = len(best_effs)==0 or effs[-1]<=best_effs[-1]
        annotate_point(ax, nodes[-1], effs[-1], f'{effs[-1]:.0f}%', MPI_COLOR, -6 if mpi_lower else 6)
        if best:
            annotate_point(ax, best_nodes[-1], best_effs[-1], f'{best_effs[-1]:.0f}%', BEST_COLOR,
                           6 if mpi_lower else -6)
        nodes, effs = nodes+best_nodes, effs+best_effs
        legends.append(ax.legend(handles=mpi_best_handles(with_best=len(best)>0)+[ideal],
                                 loc='lower left', fontsize=8))
        if best:
            ax.add_artist(legends[0])
            shown = {config for eff, config in best.values()}
            legends.append(add_config_legend(ax, {cores: [c for c in group if c in shown]
                                                  for cores, group in core_configs.items()
                                                  if any(c in shown for c in group)},
                                             markers, loc='upper left', bbox_to_anchor=(1.02, 1.)))
    return nodes, effs, legends


''' Axes: log2 nodes with the resolution below, linear efficiency '''
def finish_axes(ax, series, effs):
    nodes = [n for reso, n in series]
    set_nodes_axis(ax, set(nodes))
    ax.set_xlim(min(nodes)/1.8, max(nodes)*1.8)
    ax.set_xticks(nodes, labels=[f'{n}\n({reso})' for reso, n in series])
    ax.set_xlabel('number of nodes\n(resolution)')
    ax.set_ylim(0, max(110, max(effs)*1.1))
    ax.set_ylabel('weak scaling efficiency [%]')
    ax.grid(axis='y', which='major', alpha=0.3)


''' Weak scaling figure of the benchmark results (standard series), written to outdir.
    configs: 'mpi', 'best' or 'all'. Returns the file names (none or one).
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, configs='best', outdir='.', timer='total', runs=None):
    times, series = load(results_dir, timer, runs)
    if len(series)<2:
        print('[weak scaling] no standard weak scaling series (smallest resolution on 1 node, '
              'then 2x resolution on 8x nodes) in', results_dir)
        return []
    markers, core_configs, colors = results_styles([list(configs_times) for configs_times in times.values()])
    if markers is None:
        return []
    values = series_times(times, series)
    if configs!='all' and not any(is_mpi_only(config) for config in values):
        print('[weak scaling] no MPI-only runs in the weak scaling series, use --configs all')
        return []

    # narrow: at most 3 or 4 points
    fig, ax = plt.subplots(figsize=(3.4, 4))
    nodes, effs, legends = draw(ax, values, configs, markers, colors, core_configs)
    finish_axes(ax, series, effs)
    ax.set_title(results_title(results_dir, timer=timer, extra='weak scaling'))
    fig_name = figure_name(results_dir, f'weak_{configs}', timer=timer, outdir=outdir)
    save_figure(fig, fig_name, legends)
    return [fig_name]


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser, resolutions=False)
    parser.add_argument('--configs', choices=['mpi', 'best', 'all'], default='best',
                        help='mpi: MPI-only; best: MPI-only and the fastest configuration; '
                             'all: every configuration')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.configs, args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
