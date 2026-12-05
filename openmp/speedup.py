'''
Speedup t_MPI/t_hybrid with respect to the MPI-only run on the same number of nodes, for one
or more sets of benchmark results (code version × cluster × setup), one figure per resolution.

--configs chooses the curves of every benchmark results folder:
  best (default): the fastest hybrid configuration on every number of nodes, the marker
                  showing which configuration it is;
  all           : one line per hybrid configuration;
  e.g. 16x7     : that configuration only.
(MPI-only is the reference: the dashed line at 1.)
With several folders (e.g. two commits, or several clusters), every folder gets one color,
and the legend shows what differs between the folder names (branch, date, commit, cluster,
setup). Nothing checks that the comparison makes sense: any folders can be compared.

--markers config (default) gives every point the marker of its MPI×OMP configuration; --markers
circle simple circles. The legends are right of the axes.

A configuration keeps the same marker and color in all figures of the benchmark results. Only
the runs filling the whole node are compared. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: speedup.plot(results_dir, configs='all', ...), or
speedup.plot([results_dir1, results_dir2], ...) for a comparison.

Examples (from any folder):
    python openmp/speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/speedup.py <results folder> -r 1024 --configs all -o figures
    python openmp/speedup.py <results folder 1> <results folder 2>
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                     add_results_arguments)
from timings import config_times, is_mpi_only  # noqa: E402
from style import (results_styles, config_colors, plot_config_markers, add_config_legend, config_handles,  # noqa: E402
                   save_figure, set_nodes_axis, set_log_speedup_ticks, pad_limits, config_label,
                   BEST_COLOR)
# the comparisons are labelled and named as in the strong scaling figure
from strong_scaling import (parse_config, differing_fields, compare_label, compare_title,  # noqa: E402
                            compare_figure_name, figure_kind, config_name,
                            COMPARE_CMAP, COMPARE_CMAP_RANGE, CIRCLE_SIZE)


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


''' Curves of one benchmark results folder at one resolution (speedups: config_speedups), chosen
    by config, as a list of (kind, speedups {nodes: S}, configs {nodes: config}), kind being
    'best' or the configuration: 'best', the fastest hybrid configuration on every number of
    nodes; 'all', every hybrid configuration (by number of threads); or one configuration. '''
def folder_curves(speedups, config):
    if config=='best':
        nodes, values, configs = best_config(speedups)
        return [('best', dict(zip(nodes, values)), dict(zip(nodes, configs)))] if nodes else []
    chosen = sorted(speedups, key=lambda c: (c[1], c[0])) if config=='all' else [config]
    return [(c, speedups[c], {n: c for n in speedups[c]}) for c in chosen if c in speedups]


''' Points of a curve: the marker of the configuration of every point if markers is given,
    otherwise simple circles '''
def draw_points(ax, nodes, values, configs, color, markers):
    if markers is not None:
        plot_config_markers(ax, nodes, values, configs, markers, color)
    else:
        ax.plot(nodes, values, ls='', marker='o', markersize=CIRCLE_SIZE, markeredgewidth=0, alpha=0.8, color=color)


''' Draw the curves of the figure at one resolution. data: {results_dir: {reso: config_speedups}},
    in the order given. With one folder, the colors are those of the configurations (best in
    blue); with several, one color per folder (COMPARE_CMAP, in the order given). Returns the
    plotted nodes and speedups, the legend handles of the curves (and its title) and the
    configurations on the curves. '''
def draw(ax, data, reso, config, colors, markers):
    results_dirs = [d for d in data if reso in data[d] and folder_curves(data[d][reso], config)]
    for d in data:
        if d not in results_dirs:
            print(f'[speedup] {os.path.basename(os.path.normpath(d))}: no {config_name(config)} runs, resolution {reso}')
    compare = len(data)>1
    if compare:
        differ, same = differing_fields(list(data))
        cmap = plt.get_cmap(COMPARE_CMAP)
        low, high = COMPARE_CMAP_RANGE
        # the colors follow the order of all folders given, the same in every figure
        position = {d: low + (high-low)*i/max(len(data)-1, 1) for i, d in enumerate(data)}
    all_nodes, all_values, shown, handles = [], [], set(), []
    for d in results_dirs:
        for kind, speedups, configs in folder_curves(data[d][reso], config):
            if compare:
                color = cmap(position[d])
            else:
                color = BEST_COLOR if kind=='best' else colors[kind]
            nodes = sorted(speedups)
            values = [speedups[n] for n in nodes]
            style = {} if kind=='best' or compare else {'lw': 1.2, 'alpha': 0.9}
            ax.plot(nodes, values, color=color, **style)
            draw_points(ax, nodes, values, [configs[n] for n in nodes], color, markers)
            all_nodes += nodes
            all_values += values
            shown |= set(configs.values())
        if compare:
            handles.append(mlines.Line2D([], [], color=cmap(position[d]), label=compare_label(d, differ)))
    title = None
    if not compare and config!='best':
        # one line per configuration: the configurations in the legend of the curves
        configs = [kind for kind, s, c in folder_curves(data[results_dirs[0]][reso], config)] if results_dirs else []
        handles = config_handles(configs, markers or {}, colors, with_markers=markers is not None)
        title = 'MPI×OMP'
    return all_nodes, all_values, handles, title, shown


''' Legends right of the axes: the curves (if any handles) at the top, the configurations on
    the curves below them (if markers is given and they are not already in the legend of the
    curves). Returns the legends. '''
def add_legends(ax, handles, title, shown, markers, core_configs, configs_legend):
    legends = []
    style = dict(fontsize=8, title_fontsize=8, labelspacing=0.4)
    if handles:
        legends.append(ax.legend(handles=handles, title=title, loc='upper left', bbox_to_anchor=(1.02, 1.), **style))
    if configs_legend and markers is not None:
        if legends:
            ax.add_artist(legends[0])
            ax.figure.canvas.draw()
            y0 = ax.transAxes.inverted().transform(legends[0].get_window_extent().get_points())[0][1]
        groups = {cores: [c for c in group if c in shown] for cores, group in core_configs.items()
                  if any(c in shown for c in group)}
        legends.append(add_config_legend(ax, groups, markers, loc='upper left',
                                         bbox_to_anchor=(1.02, y0-0.02 if legends else 1.)))
    return legends


''' Axes shared by all figures: log2 nodes, log speedup, MPI-only reference '''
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


''' Speedup figures of one or more benchmark results folders, one per resolution (resos: list,
    ['all'] for all resolutions, None for the default one, see results.choose_resolutions),
    written to outdir. Returns the file names.
    results_dirs: a folder, or a list of folders (a comparison, one color per folder).
    configs: the curves of every folder, 'best', 'all' or a configuration, e.g. '16x7' or (16, 7).
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise
    the logs are read (one folder only). '''
def plot(results_dirs, configs='best', resos=None, outdir='.', timer='total', runs=None, markers='config'):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config = parse_config(configs) if isinstance(configs, str) else tuple(configs)
    if config=='mpi':
        raise ValueError('configuration mpi: MPI-only is the reference (speedup 1), use best, all or MPIxOMP')
    data = {d: load(d, timer, runs if len(results_dirs)==1 else None) for d in dict.fromkeys(results_dirs)}
    for d in [d for d, results in data.items() if not results]:
        print('[speedup] no data in', d)
        del data[d]
    if not data:
        return []
    compare = len(data)>1

    # markers and colors of the configurations, from all configurations of all folders; with
    # too many configurations for the marker shapes (e.g. several clusters), from those on the
    # curves only, or else with circles
    all_configs = [list(speedups) for results in data.values() for speedups in results.values()]
    colors = config_colors(all_configs)
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, s, configs in folder_curves(speedups, config) for c in configs.values()}
             for results in data.values() for speedups in results.values()])
        if style_markers is None and markers=='config':
            print('[speedup] drawn with circles')
    point_markers = style_markers if markers=='config' else None
    kind = figure_kind(config, compare, True, 'own', prefix='speedup')

    available = sorted({reso for results in data.values() for reso in results}, key=lambda r: (not r.isdigit(), int(r) if r.isdigit() else r))
    fig_names = []
    for reso in choose_resolutions(available, resos):
        if reso not in available:
            print(f'[speedup] no data for resolution {reso}, available: {" ".join(available)}')
            continue
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        nodes, values, handles, title, shown = draw(ax, data, reso, config, colors, point_markers)
        if not nodes:
            plt.close(fig)
            continue
        finish_axes(ax, nodes, values)
        legends = add_legends(ax, handles, title, shown, point_markers, core_configs,
                              configs_legend=compare or config=='best')
        if compare:
            ax.set_title(compare_title(list(data), reso, config, timer))
            fig_name = compare_figure_name(list(data), kind, reso, timer, outdir)
        else:
            extra = None if config in ('best', 'all') else config_label(config)
            ax.set_title(results_title(list(data)[0], reso, timer, extra))
            fig_name = figure_name(list(data)[0], kind, reso, timer, outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (one or more), -r/--resolutions, -o/--outdir and -t/--timer, shared by the
    # figures of the benchmark results
    add_results_arguments(parser, several=True)
    parser.add_argument('--configs', default='best',
                        help='curves of every folder: best (default), all or a configuration MPIxOMP, e.g. 16x7')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, args.timer,
                         markers=args.markers)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
