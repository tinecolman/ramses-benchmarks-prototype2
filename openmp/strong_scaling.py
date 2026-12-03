'''
Strong scaling of one set of benchmark results (code version × cluster × setup), one figure per resolution.

The speedup on n nodes is S(n) = n0 t_ref / t(n), so that ideal scaling is S = n.

--configs mpi  : MPI-only, t_ref its time on its smallest number of nodes n0.
--configs best : MPI-only and the fastest configuration on every number of nodes
                 (MPI-only included, marker = configuration), each curve with
                 respect to its own smallest number of nodes, as in the paper.
                 The parallel efficiency S/n at the largest number of nodes is
                 written next to the curves.
--configs all  : every MPI×OMP configuration, all with respect to the same t_ref,
                 the time of MPI-only on its smallest number of nodes (of the
                 fastest configuration if there is no MPI-only run), so that a
                 curve above another one is faster.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: strong_scaling.plot(results_dir, configs='all', ...).

Examples (from any folder):
    python openmp/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/strong_scaling.py <results folder> -r 1024 --configs all -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                  add_results_arguments)
from timings import config_times, best_time, is_mpi_only  # noqa: E402
from style import (results_styles, add_config_legend, side_legend, save_figure, set_nodes_axis,  # noqa: E402
                   draw_mpi_curve, draw_best_curve, draw_all_curves, mpi_best_handles,
                   annotate_point, MPI_COLOR, BEST_COLOR)

IDEAL_COLOR = 'lightgrey'


''' Strong scaling of a curve {nodes: time} with respect to its own smallest number
    of nodes n0: {nodes: n0 t(n0) / t(n)} '''
def own_scaling(times):
    n0 = min(times)
    return {n: n0*times[n0]/t for n, t in times.items()}


''' Strong scaling speedups of every configuration at one resolution, from
    config_times, all with respect to the time of MPI-only on its smallest number of
    nodes (of the fastest configuration if there is no MPI-only run): {config: {nodes: speedup}} '''
def scaling_curves(times):
    mpi = next((values for config, values in times.items() if is_mpi_only(config)), None)
    if mpi:
        n0 = min(mpi)
        ref = n0*mpi[n0]
    else:
        best = best_time(times)
        n0 = min(best)
        ref = n0*best[n0][0]
    return {config: {n: ref/t for n, t in values.items()} for config, values in times.items()}


''' MPI-only curve and curve of the fastest configuration, each with respect to its own
    smallest number of nodes: {nodes: speedup} and {nodes: (speedup, config)} '''
def mpi_best_curves(times):
    mpi = next((values for config, values in times.items() if is_mpi_only(config)), {})
    best = best_time(times)
    best_speedups = own_scaling({n: t for n, (t, config) in best.items()})
    return own_scaling(mpi) if mpi else {}, {n: (best_speedups[n], best[n][1]) for n in best}


''' Times of every configuration per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Efficiency S/n (in %) at the last point of a curve, written next to it '''
def annotate_efficiency(ax, nodes, values, color, offset):
    if len(nodes)>0:
        annotate_point(ax, nodes[-1], values[-1], f'{100*values[-1]/nodes[-1]:.0f}%', color, offset)


''' Draw the strong scaling of one resolution in ax (configs: mpi, best or all),
    from the times of its configurations. Returns the plotted nodes and speedups,
    and the artists for the legends. '''
def draw(ax, times, configs, markers, colors, core_configs):
    ideal = mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')
    legends = []
    if configs=='all':
        nodes, values, handles = draw_all_curves(ax, scaling_curves(times), markers, colors)
        legends.append(side_legend(ax, handles+[ideal], title='MPI×OMP'))
    else:
        mpi, best = mpi_best_curves(times)
        if configs=='mpi':
            best = {}
        nodes, values = draw_mpi_curve(ax, mpi)
        best_nodes, best_values = draw_best_curve(ax, best, markers) if best else ([], [])
        # the efficiency of the lowest curve below its last point
        mpi_lower = len(best_values)==0 or values[-1]<=best_values[-1]
        annotate_efficiency(ax, nodes, values, MPI_COLOR, -6 if mpi_lower else 6)
        annotate_efficiency(ax, best_nodes, best_values, BEST_COLOR, 6 if mpi_lower else -6)
        nodes, values = nodes+best_nodes, values+best_values
        legends.append(ax.legend(handles=mpi_best_handles(with_best=len(best)>0)+[ideal],
                                 loc='upper left', fontsize=8))
        if best:
            ax.add_artist(legends[0])
            shown = {config for speedup, config in best.values()}
            legends.append(add_config_legend(ax, {cores: [c for c in group if c in shown]
                                                  for cores, group in core_configs.items()
                                                  if any(c in shown for c in group)},
                                             markers, loc='upper left', bbox_to_anchor=(1.02, 1.)))
    # ideal scaling
    ax.plot([min(nodes), max(nodes)], [min(nodes), max(nodes)], color=IDEAL_COLOR, lw=1.5, zorder=0)
    return nodes, values, legends


''' Axes: log2 nodes, log2 speedup labelled at every power of 2 '''
def finish_axes(ax, nodes, values):
    set_nodes_axis(ax, set(nodes))
    # room on the right for the efficiencies
    ax.set_xlim(min(nodes)/1.4, max(nodes)*1.6)
    # square axes, the same factor along both axes
    ax.set_box_aspect(1)
    ax.set_yscale('log', base=2)
    ax.yaxis.set_major_locator(mticker.LogLocator(base=2, numticks=20))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}'))
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylim(min(min(values), min(nodes))/1.4, max(max(values), max(nodes))*1.4)
    ax.set_ylabel('strong scaling speedup')
    ax.grid(axis='y', which='major', alpha=0.3)


''' Strong scaling figures of the benchmark results, one per resolution (resos: list, ['all'] for all
    of the benchmark results, None for the default one, see results.choose_resolutions), written to outdir. configs: 'mpi', 'best' or 'all'. Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, configs='best', resos=None, outdir='.', timer='total', runs=None):
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[strong scaling] no data in', results_dir)
        return []
    markers, core_configs, colors = results_styles([list(times) for times in results.values()])
    if markers is None:
        return []

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[strong scaling] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        times = results[reso]
        if configs!='all' and not any(is_mpi_only(config) for config in times):
            print(f'[strong scaling] no MPI-only runs at resolution {reso}, use --configs all')
            continue
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        nodes, values, legends = draw(ax, times, configs, markers, colors, core_configs)
        finish_axes(ax, nodes, values)
        ax.set_title(results_title(results_dir, reso, timer))
        fig_name = figure_name(results_dir, f'strong_{configs}', reso, timer, outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser)
    parser.add_argument('--configs', choices=['mpi', 'best', 'all'], default='best',
                        help='mpi: MPI-only; best: MPI-only and the fastest configuration; '
                             'all: every configuration')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
