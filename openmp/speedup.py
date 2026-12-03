'''
Speedup t_MPI/t_hybrid with respect to the MPI-only run on the same number of
nodes, for one set of benchmark results (code version × cluster × setup), one figure per resolution.

--configs best : speedup of the fastest MPI×OMP configuration on every number
                 of nodes, the marker shape showing which configuration it is.
--configs all  : one line per MPI×OMP configuration.

A configuration keeps the same marker and color in all figures of the benchmark results. Only
the runs filling the whole node are compared. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: speedup.plot(results_dir, configs='all', ...).

Examples (from any folder):
    python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/speedup.py <results folder> -r 1024 --configs all -o figures
'''

import os
import sys

from matplotlib import pyplot as plt

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                  add_results_arguments)
from timings import config_times, is_mpi_only  # noqa: E402
from style import (results_styles, plot_config_markers, add_config_legend, config_handles,  # noqa: E402
                   side_legend, save_figure, set_nodes_axis, set_log_speedup_ticks, pad_limits,
                   make_room_for_legend,
                   BEST_COLOR)


''' Speedup of every hybrid configuration with respect to MPI-only on the same
    number of nodes, from config_times: {(mpi_procs_per_node, omp_threads): {nodes: speedup}} '''
def config_speedups(times):
    mpi_times = next((values for config, values in times.items() if is_mpi_only(config)), {})
    speedups = {}
    for config, values in times.items():
        if is_mpi_only(config):
            continue
        for nnodes, time in values.items():
            if nnodes in mpi_times:
                speedups.setdefault(config, {})[nnodes] = mpi_times[nnodes]/time
    return speedups


''' Fastest configuration on every number of nodes: (nodes, speedups, configs) '''
def best_config(speedups):
    best = {}
    for config, values in speedups.items():
        for nnodes, speedup in values.items():
            if nnodes not in best or speedup>best[nnodes][0]:
                best[nnodes] = (speedup, config)
    nodes = sorted(best)
    return nodes, [best[n][0] for n in nodes], [best[n][1] for n in nodes]


''' Speedups of all configurations per resolution of the benchmark results: {reso: config_speedups} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    results = {}
    for reso in resolutions(data):
        speedups = config_speedups(config_times(data, reso, timer))
        if len(speedups)>0:
            results[reso] = speedups
        else:
            print(f'[speedup] no MPI-only and hybrid runs to compare at resolution {reso}')
    return results


''' Best configuration on every number of nodes, marker = configuration, line style ls.
    Returns the plotted nodes and speedups. '''
def draw_best(ax, speedups, markers, color=BEST_COLOR, ls='-'):
    nodes, values, configs = best_config(speedups)
    ax.plot(nodes, values, color=color, ls=ls)
    plot_config_markers(ax, nodes, values, configs, markers, color)
    return nodes, values


''' One line per configuration, with the colors and markers of the benchmark results.
    Returns the plotted nodes and speedups, and the legend handles. '''
def draw_all(ax, speedups, markers, colors):
    configs = sorted(speedups, key=lambda config: (config[1], config[0]))
    all_nodes, all_values = [], []
    for config in configs:
        nodes = sorted(speedups[config])
        values = [speedups[config][n] for n in nodes]
        ax.plot(nodes, values, color=colors[config], lw=1.2, alpha=0.9)
        plot_config_markers(ax, nodes, values, [config]*len(nodes), markers, colors[config])
        all_nodes += nodes
        all_values += values
    return all_nodes, all_values, config_handles(configs, markers, colors)


''' Axes shared by both figures: log2 nodes, log speedup, MPI-only reference '''
def finish_axes(ax, nodes, values):
    ax.axhline(1., color='black', linestyle='--', linewidth=1, zorder=0)
    set_nodes_axis(ax, set(nodes))
    ax.set_yscale('log')
    ax.set_ylim(pad_limits(ax.yaxis, min(min(values), 0.95), max(max(values), 1.05)))
    set_log_speedup_ticks(ax)
    ax.set_ylabel('speedup w.r.t. MPI-only')
    ax.grid(axis='y', which='major', alpha=0.3)
    # square axes
    ax.set_box_aspect(1)


''' Speedup figures of the benchmark results, one per resolution (resos: list, ['all'] for all of
    the benchmark results, None for the default one, see results.choose_resolutions), written to outdir. configs: 'best' or 'all'. Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, configs='best', resos=None, outdir='.', timer='total', runs=None):
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[speedup] no data in', results_dir)
        return []
    markers, core_configs, colors = results_styles([list(speedups) for speedups in results.values()])
    if markers is None:
        return []

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[speedup] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        speedups = results[reso]
        if configs=='best':
            fig, ax = plt.subplots(figsize=(4.5, 4.5))
            nodes, values = draw_best(ax, speedups, markers)
            finish_axes(ax, nodes, values)
            # legend of the configurations shown, inside the axes, above the data
            shown = set(best_config(speedups)[2])
            legend = add_config_legend(ax, {cores: [c for c in group if c in shown]
                                            for cores, group in core_configs.items()
                                            if any(c in shown for c in group)},
                                       markers, loc='upper left')
            make_room_for_legend(ax, legend)
            set_log_speedup_ticks(ax)
        else:
            fig, ax = plt.subplots(figsize=(5.5, 4.5))
            nodes, values, handles = draw_all(ax, speedups, markers, colors)
            legend = side_legend(ax, handles, title='MPI×OMP')
            finish_axes(ax, nodes, values)
        ax.set_title(results_title(results_dir, reso, timer))
        fig_name = figure_name(results_dir, f'speedup_{configs}', reso, timer, outdir)
        save_figure(fig, fig_name, [legend])
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser)
    parser.add_argument('--configs', choices=['best', 'all'], default='best',
                        help='best: fastest configuration per number of nodes; all: every configuration')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
