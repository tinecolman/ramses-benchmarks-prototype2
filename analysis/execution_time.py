'''
Execution time as a function of the number of nodes, of one or more sets of benchmark results
(code version × cluster × setup), one figure per resolution.

The time of every point is the mean over the repeats kept (the value of the line in the inspect
runs figure, without the repeats and the checks). The curves are chosen as in the strong scaling
figure, so that the times of the MPI×OMP configurations, or of several clusters or commits, can
be compared directly:

--configs chooses the curves of every benchmark results folder:
  best (default): the fastest configuration on every number of nodes (MPI-only included),
                  the marker showing which configuration it is, and MPI-only for comparison
                  as a dashed line (unless --no-mpi). Without OpenMP runs, only MPI-only.
  all           : every MPI×OMP configuration, one line each (MPI-only unless --no-mpi).
  mpi, or e.g. 16x7: that configuration only.
With several folders (e.g. two commits, or several clusters), every folder gets one color,
and the legend shows what differs between the folder names (branch, date, commit, cluster,
setup). Nothing checks that the comparison makes sense: any folders can be compared.

--markers config (default) gives every point the marker of its MPI×OMP configuration, MPI-only a
cross; --markers circle simple circles.

-t gives one or more timers instead of the total time (see doc/analysis/timers.md), --modules
adds the modules taking at least 5% of the time; several timers: one folder only, one curve per timer, not with
all. With best, the configuration is the fastest for the total time (--best-for total, default)
or for every timer (--best-for timer).

With the total time among other timers (e.g. --modules), the total time is a thick line.

A light grey line shows ideal scaling, t(n) = t0 n0/n, from the fastest time on the smallest number
of nodes; with several folders, one line per folder, in its color; with several timers, only for
the total time.

--table markdown|latex|csv also writes the times as a table next to the figure (same name, .md,
.tex or .csv), with the configuration of the best curve when it is not MPI-only.

Only the runs filling the whole node are used. Repeats more than 15% slower than the fastest one
are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: execution_time.plot(results_dir, configs='all', ...), or
execution_time.plot([results_dir1, results_dir2], ...) for a comparison.

Examples (from any folder):
    python analysis/execution_time.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python analysis/execution_time.py <results folder> -r 1024 --configs all -o figures
    python analysis/execution_time.py <results folder 1> <results folder 2> --no-mpi --table markdown
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.ticker as mticker

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (choose_resolutions, results_title, figure_name, add_results_arguments,  # noqa: E402
                     timer_arguments)
from style import results_styles, config_colors, save_figure, set_nodes_axis, pad_limits, LEGEND_PLACES, LEGEND_HELP  # noqa: E402
from tables import write_table, add_table_argument  # noqa: E402
# the curves are chosen, styled and labelled as in the strong scaling figure
from strong_scaling import (figure_inputs, figure_curves, folder_curves, draw_curves, draw_legends,  # noqa: E402
                            table_rows, compare_title, compare_figure_name, figure_kind, config_name,
                            timer_title, timers_name, best_for_title, best_for_suffix, BEST_FOR_HELP)
import strong_scaling  # noqa: E402
from strong_scaling import reso_key  # noqa: E402


# line width of the total time when it is drawn with other timers (e.g. the modules)
TOTAL_LW = 2.8


''' The values of a curve {nodes: time}: the times themselves (for strong_scaling.figure_curves,
    which gives the reference curve, not used here) '''
def times_of(times, ref_curve=None):
    return dict(times)


''' A time in seconds as text, with at least 3 significant digits and at least one decimal, e.g.
    242.5, 15.6, 2.57, 0.0473 '''
def time_text(time):
    if not time>0:
        return f'{time:.1f}'
    decimals = max(1, 2-int(np.floor(np.log10(time))))
    return f'{time:.{decimals}f}'


''' Cells of the time table of a curve {nodes: time}, in seconds (time_text) '''
def time_cells(times):
    return {n: time_text(t) for n, t in times.items()}


''' Axes: log2 nodes, log time (labelled 50, 100, 200, ... rather than powers of ten) '''
def finish_axes(ax, nodes, values, ylabel='time [s]'):
    set_nodes_axis(ax, set(nodes))
    ax.set_yscale('log')
    ax.set_ylim(pad_limits(ax.yaxis, min(values), max(values), margin=0.1))
    ax.yaxis.set_major_locator(mticker.LogLocator(base=10, subs=(1, 2, 5)))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}'))
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylabel(ylabel)
    ax.grid(axis='y', which='major', alpha=0.3)
    ax.set_box_aspect(1)


''' Ideal scaling lines t(n) = t0 n0/n, from the fastest time t0 on the smallest number of nodes n0 of
    the curves (the dicts of strong_scaling.figure_curves or draw): one light grey line for all
    curves, or with per_color one line per color of the curves (one per folder in a comparison),
    in that color. Returns the times at the ends of the lines (for the axes limits). '''
def draw_ideal(ax, curves, per_color=False):
    groups = {}
    for curve in curves:
        if curve['speedups']:
            groups.setdefault(curve['color'] if per_color else None, []).append(curve['speedups'])
    ends = []
    for color, group in groups.items():
        n0 = min(n for times in group for n in times)
        t0 = min(times[n0] for times in group if n0 in times)
        n1 = max(n for times in group for n in times)
        if n1==n0:
            continue
        style = dict(color=strong_scaling.IDEAL_COLOR) if color is None else dict(color=color, alpha=0.35)
        ax.plot([n0, n1], [t0, t0*n0/n1], lw=1.5, zorder=0, **style)
        ends += [t0, t0*n0/n1]
    return ends


#--------- One panel ----------------------------------------------------------------------------
# For figures of several panels (see doc/analysis/multiplots.md): draw the curves of one or more
# folders in an axes, then finish_panel.

''' Draw the execution time of one benchmark results folder at one resolution in ax (times:
    config_times, e.g. strong_scaling.load(results_dir)['1024']). Returns the curves (for
    finish_panel). config, show_mpi, color, label, markers, select: as in strong_scaling.draw;
    lw: the line width of all curves (e.g. TOTAL_LW for the total time among modules), None for
    the usual ones. '''
def draw(ax, times, config='best', show_mpi=True, color=None, label=None, markers=None, select=None, lw=None):
    config = strong_scaling.parse_configs(config)
    if markers=='config':
        markers = results_styles([list(times)])[0]
    curves = strong_scaling.entry_curves(folder_curves(times, config, show_mpi, select), config, times_of,
                                         None, config_colors([list(times)]), color, label)
    if lw is not None:
        for curve in curves:
            curve['style']['lw'] = lw
    draw_curves(ax, None, curves, markers)
    return curves


''' Axes of a panel (see finish_axes) after draw, from all curves drawn in it (the lists returned
    by draw, joined), with the ideal scaling line (draw_ideal): ideal 'one' (one grey line),
    'per_color' (one per color, e.g. per cluster) or None (no line) '''
def finish_panel(ax, curves, ylabel='time [s]', ideal='one'):
    curves = [curve for curve in curves if curve['speedups']]
    ends = draw_ideal(ax, curves, ideal=='per_color') if ideal else []
    finish_axes(ax, [n for curve in curves for n in curve['speedups']],
                [t for curve in curves for t in curve['speedups'].values()] + ends, ylabel)


''' Tables of the times of the figures (see plot for the arguments), without drawing them:
    {reso: (columns, rows)} (strong_scaling.table_rows, in seconds), e.g. for
    tables.format_table '''
def table(results_dirs, configs='best', resos=None, timer='total', runs=None, show_mpi=True, best_for='total',
          with_configs=True):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, runs, best_for)
    available = sorted({reso for results in data.values() for reso in results}, key=reso_key)
    tables = {}
    for reso in choose_resolutions(available, resos):
        columns, rows = table_rows(data, reso, config, show_mpi, select, labels, time_cells, 's', with_configs)
        if rows:
            tables[reso] = (columns, rows)
    return tables


''' Execution time figures of one or more benchmark results folders, one per resolution (resos:
    list, ['all'] for all resolutions, None for the default one, see results.choose_resolutions),
    written to outdir. Returns the file names.
    results_dirs: a folder, or a list of folders (a comparison, one color per folder).
    configs: the curves of every folder, see strong_scaling.folder_curves: 'best', 'all', 'mpi' or
      a configuration, e.g. '16x7' or (16, 7).
    show_mpi: with best and all, also draw MPI-only.
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: a timer, or a list of timers (one folder only, not with all: one curve per timer).
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for every timer.
    table: 'markdown', 'latex' or 'csv': also write the times as a table next to the figure,
      None: no table; table_configs: with the configurations of the best curve.
    legend: 'inside', the legends inside the axes, in the corner where they cover the least data,
      'outside', right of the axes, or 'none', no legend.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise
    the logs are read (one folder only). '''
def plot(results_dirs, configs='best', resos=None, outdir='.', timer='total', runs=None,
         show_mpi=True, markers='config', best_for='total', table=None, table_configs=True, legend='inside'):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, runs, best_for)
    if not data:
        return []
    compare = len(data)>1 and labels is None
    results_dir = results_dirs[0]

    # markers and colors of the configurations, as in strong_scaling.plot
    all_configs = [list(times) for results in data.values() for times in results.values()]
    colors = config_colors(all_configs)
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, t, configs in folder_curves(times, config, show_mpi) for c in configs.values()}
             for results in data.values() for times in results.values()])
        if style_markers is None and markers=='config':
            print('[execution time] drawn with circles')
            markers = 'circle'
    point_markers = style_markers if markers=='config' else None
    kind = figure_kind(config, compare, show_mpi, 'own', prefix='time') + best_for_suffix(timers, config, best_for)

    available = sorted({reso for results in data.values() for reso in results}, key=reso_key)
    fig_names = []
    for reso in choose_resolutions(available, resos):
        if reso not in available:
            print(f'[execution time] no data for resolution {reso}, available: {" ".join(available)}')
            continue
        curves, legend_spec = figure_curves(data, reso, config, 'own', show_mpi, colors, point_markers,
                                            values_of=times_of, select=select, labels=labels)
        if not curves:
            continue
        legend_spec['title'] = legend_spec.get('title') or best_for_title(timers, config, best_for)
        if labels is not None and len(labels)>1:
            # the total time among other timers: a thick line, also in the legend
            total = {labels[key][0] for key in labels if timers.get(key)=='total'}
            for curve in curves:
                if curve['label'] in total:
                    curve['style']['lw'] = TOTAL_LW
            for handle in legend_spec['curves']:
                if handle.get_label() in total:
                    handle.set_linewidth(TOTAL_LW)
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        nodes, values, _ = draw_curves(ax, None, curves, point_markers)
        # ideal scaling from the smallest number of nodes: one line per folder when they are compared;
        # with several timers, of the total time only (none without it)
        if labels is not None:
            total = {labels[key][0] for key in labels if timers.get(key)=='total'}
            ends = draw_ideal(ax, [curve for curve in curves if curve['label'] in total])
        else:
            ends = draw_ideal(ax, curves, per_color=compare)
        finish_axes(ax, nodes, values + ends)
        legends = draw_legends(ax, legend_spec, curves, point_markers, core_configs, ideal=bool(ends), place=legend)
        if compare:
            ax.set_title(compare_title(list(data), reso, config, timer_title(timers)))
            fig_name = compare_figure_name(list(data), kind, reso, timer_title(timers), outdir)
        else:
            extra = None if strong_scaling.config_kind(config) in ('best', 'all') else config_name(config)
            # several timers: in the legend, not in the title
            ax.set_title(results_title(results_dir, reso, timer_title(timers), extra))
            fig_name = figure_name(results_dir, kind, reso, timers_name(timers), outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
        if table is not None:
            write_table(*table_rows(data, reso, config, show_mpi, select, labels, time_cells, 's', table_configs),
                        table, fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (one or more), -r/--resolutions, -o/--outdir, -t/--timer and --modules, shared by
    # the figures of the benchmark results
    add_results_arguments(parser, several=True, several_timers=True)
    parser.add_argument('--configs', nargs='+', default='best',
                        help='curves of every folder: best (default), all, mpi or one or more configurations '
                             'MPIxOMP, e.g. 16x7, or 4x28 28x4')
    parser.add_argument('--no-mpi', action='store_true', help='best and all: do not draw MPI-only')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    parser.add_argument('--best-for', choices=['total', 'timer'], default='total', help=BEST_FOR_HELP)
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    add_table_argument(parser)
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, timer_arguments(args),
                         show_mpi=not args.no_mpi, markers=args.markers, best_for=args.best_for, table=args.table,
                         table_configs=not args.no_table_configs, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
