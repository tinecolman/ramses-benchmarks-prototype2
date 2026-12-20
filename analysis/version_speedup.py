'''
Speedup of one or more code versions with respect to a reference version, on the same cluster
and setup: S = t_reference / t, on the same number of nodes, one figure per resolution. The
first benchmark results folder is the reference (the line at 1), every other folder gives
its curves.

--configs chooses the curves, every one compared with the same curve of the reference:
  best (default): the fastest configuration of every folder on every number of nodes (MPI-only
                  included; for a reference without OpenMP runs, MPI-only), the marker showing
                  the configuration of the compared folder; and MPI-only compared with MPI-only,
                  dashed (unless --no-mpi). MPI-only shows the gain from the code alone, best
                  the gain a user sees when choosing the fastest configuration of each version.
  all           : every configuration that both folders have, one line each (MPI-only unless
                  --no-mpi).
  mpi, or e.g. 16x7: that configuration only.
With several compared folders, every folder gets one color, and the legend shows what differs
between the folder names. Nothing checks that the comparison makes sense: any folders can be
compared, but only folders of the same cluster and setup give a meaningful result.

-t gives one or more timers instead of the total time (modules, sums of timers 'label=a+b', see
doc/analysis/timers.md; several timers: one folder compared with the reference, one color per
timer, not with all); with best, the configuration is the fastest for the total time
(--best-for total, default) or for every timer (--best-for timer). --markers config
(default) gives every point the marker of its MPI×OMP configuration, MPI-only a cross;
--markers circle simple circles. The legends are right of the axes.

--table markdown|latex|csv also writes the speedup of every curve on every number of nodes as a
table next to the figure (same name, .md, .tex or .csv), with the configuration of the compared
folder on the best curve when it is not MPI-only.

Only the runs filling the whole node are used. Repeats more than 15% slower than the fastest one
are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: version_speedup.plot([reference_dir, results_dir], ...).

Examples (from any folder):
    python analysis/version_speedup.py <reference folder> <results folder>
    python analysis/version_speedup.py <reference folder> <results folder 1> <results folder 2> --configs mpi
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import choose_resolutions, add_results_arguments, timer_arguments, parse_results_dir  # noqa: E402
from timings import timer_specs  # noqa: E402
from style import (results_styles, config_colors, config_handles, mpi_best_handles, save_figure,  # noqa: E402
                   MPI_COLOR, BEST_COLOR)
# the curves are chosen, styled and labelled as in the strong scaling figure
from strong_scaling import (load, parse_config, parse_configs, config_kind, folder_curves, curve_style, make_curve, draw_curves,  # noqa: E402
                            differing_fields, compare_label, compare_title, compare_figure_name, figure_kind,
                            config_name, best_for_total, best_for_suffix, best_for_title, timer_title,
                            timers_name, timer_labels, folder_runs, all_runs,
                            COMPARE_CMAP, COMPARE_CMAP_RANGE, MPI_MARKER_SCALE, BEST_FOR_HELP)
# the axes and legends are those of the speedup figure
from openmp_speedup import finish_axes, add_legends, speedup_cells  # noqa: E402
from style import LEGEND_PLACES, LEGEND_HELP  # noqa: E402
from strong_scaling import curves_table, entry_names  # noqa: E402
from tables import write_table, add_table_argument  # noqa: E402

# line at 1, the reference version (not dashed: MPI-only is dashed)
REFERENCE_STYLE = {'color': 'lightgrey', 'linewidth': 1.5}


''' Speedup t_ref/t of a curve {nodes: time} with respect to the reference curve, on the numbers
    of nodes both have: {nodes: S} '''
def ratio(ref_times, times):
    # a timer at 0 s (not written in the log) has no speedup
    return {n: ref_times[n]/t for n, t in times.items() if n in ref_times and t>0}


''' Curves of one folder compared with the reference, at one resolution (times, ref_times:
    config_times; select, ref_select: those choosing the best configuration, see
    strong_scaling.folder_curves): a list of (kind, speedups {nodes: S}, configs {nodes: config}),
    every curve (strong_scaling.folder_curves) compared with the same curve of the reference.
    The best curve of a reference without OpenMP runs is MPI-only. '''
def paired_curves(ref_times, times, config, show_mpi=True, ref_select=None, select=None):
    ref = {kind: t for kind, t, c in folder_curves(ref_times, config, show_mpi, ref_select)}
    if 'best' not in ref and 'mpi' in ref:
        ref['best'] = ref['mpi']
    result = []
    for kind, curve_times, configs in folder_curves(times, config, show_mpi, select):
        if kind not in ref:
            continue
        speedups = ratio(ref[kind], curve_times)
        if speedups:
            result.append((kind, speedups, {n: configs[n] for n in speedups}))
    return result


''' Curves (strong_scaling.make_curve) of the entries of paired_curves. color and label: one
    color and label for all curves (MPI-only told apart by its line style); None: the colors of
    the configurations (colors: {config: color}; MPI-only black, best blue). '''
def paired_entry_curves(entries, config, colors=None, color=None, label=None):
    curves = []
    for kind, speedups, configs in entries:
        if color is not None:
            curve_color, curve_label = color, label
        elif kind=='best':
            curve_color, curve_label = BEST_COLOR, 'best configuration'
        else:
            config_of = configs[min(configs)]
            curve_color, curve_label = (MPI_COLOR if kind=='mpi' else colors[config_of]), config_name(config_of)
        # the markers of MPI-only smaller next to the best curve
        alone = len(entries)==1
        scale = MPI_MARKER_SCALE if kind=='mpi' and config=='best' and not alone else 1.
        curves.append(make_curve(curve_label, speedups, curve_color, configs, scale,
                                 **curve_style(kind, config, alone)))
    return curves


''' Curves of the figure at one resolution (strong_scaling.make_curve) and the legend of the
    curves: (curves, handles, title). data: {timer label: {results_dir: {reso: config_times}}},
    results_dirs the reference first; select: {results_dir: {reso: config_times}} choosing the
    best configuration, or None. One timer and one compared folder: the colors are those of the
    configurations (MPI-only black, best blue); several compared folders: one color per folder
    (COMPARE_CMAP, in the order given); several timers (labels: {timer label: (label, color)},
    one compared folder): one color per timer. '''
def figure_curves(data, results_dirs, reso, config, show_mpi, colors, markers, select=None, labels=None):
    ref_dir, others = results_dirs[0], results_dirs[1:]
    def select_of(d):
        return None if select is None else select[d].get(reso)
    # the series of curves: (timer label, folder, label, color), label and color None when the
    # colors are those of the configurations
    if labels is not None:
        series = [(t, others[0], labels[t][0], labels[t][1]) for t in data]
    else:
        timer = next(iter(data))
        differ, same = differing_fields(results_dirs)
        cmap = plt.get_cmap(COMPARE_CMAP)
        low, high = COMPARE_CMAP_RANGE
        position = {d: low + (high-low)*i/max(len(others)-1, 1) for i, d in enumerate(others)}
        series = [(timer, d, compare_label(d, differ), cmap(position[d])) if len(others)>1 else (timer, d, None, None)
                  for d in others]
    grouped = series[0][2] is not None
    curves, handles = [], []
    for timer, d, series_label, series_color in series:
        ref_times, times = data[timer][ref_dir].get(reso), data[timer][d].get(reso)
        entries = (paired_curves(ref_times, times, config, show_mpi, select_of(ref_dir), select_of(d))
                   if ref_times and times else [])
        if not entries:
            name = timer if labels is not None else os.path.basename(os.path.normpath(d))
            print(f'[version speedup] {name}: no {config_name(config)} runs to compare with the reference, '
                  f'resolution {reso}')
            continue
        curves += paired_entry_curves(entries, config, colors, series_color if grouped else None,
                                      series_label if grouped else None)
        if grouped:
            handles.append(mlines.Line2D([], [], color=series_color, label=series_label))
    title = None
    if grouped:
        if any(c['style'].get('ls')=='--' for c in curves):
            handles.append(mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='dashed: MPI-only'))
    elif config=='best':
        handles = mpi_best_handles(with_best=any(c['label']=='best configuration' for c in curves),
                                   with_mpi=any(c['label']=='MPI-only' for c in curves), mpi_marker=False,
                                   mpi_ls='--' if len(curves)>1 else '-')
    else:
        shown = [c['configs'][min(c['configs'])] for c in curves]
        handles = config_handles(shown, markers or {}, colors, with_markers=markers is not None)
        title = 'MPI×OMP' if config_kind(config)=='all' else None
    return curves, handles, title


#--------- One panel ----------------------------------------------------------------------------
# For figures of several panels (see doc/analysis/multiplots.md): draw the curves of one folder
# compared with the reference at one resolution, possibly several in the same axes, then
# finish_panel.

''' Draw in ax the speedup of one benchmark results folder with respect to the reference at one
    resolution (ref_times, times: config_times, e.g. load(results_dir)['1024']). Returns the
    curves (for finish_panel), none if they have no runs in common.
    config, show_mpi, color, label, markers: as in strong_scaling.draw.
    ref_select, select: config_times of the total time choosing the best configuration of the
    reference and of the folder, when the times are those of a timer. '''
def draw(ax, ref_times, times, config='best', show_mpi=True, color=None, label=None, markers=None,
         ref_select=None, select=None):
    config = parse_configs(config)
    entries = paired_curves(ref_times, times, config, show_mpi, ref_select, select)
    all_configs = [list(ref_times), list(times)]
    if markers=='config':
        markers = results_styles(all_configs)[0]
    curves = paired_entry_curves(entries, config, config_colors(all_configs), color, label)
    draw_curves(ax, None, curves, markers)
    return curves


''' Line at 1 (the reference) and axes of a panel (see openmp_speedup.finish_axes) after draw,
    from all curves drawn in it (the lists returned by draw, joined) '''
def finish_panel(ax, curves, ylabel='speedup w.r.t. the reference'):
    curves = [curve for curve in curves if curve['speedups']]
    finish_axes(ax, [n for curve in curves for n in curve['speedups']],
                [s for curve in curves for s in curve['speedups'].values()], ylabel, REFERENCE_STYLE)


''' The folders (duplicates removed), configuration, timers and data of a figure: (results_dirs,
    config, timers, data, select, labels), data {timer label: {results_dir: {reso: config_times}}},
    select {results_dir: {reso: config_times}} of the total time choosing the best configuration
    (or None), labels {timer label: (label, color)} with several timers (or None) '''
def figure_inputs(results_dirs, configs, timer, best_for):
    results_dirs = list(dict.fromkeys(results_dirs))
    if len(results_dirs)<2:
        raise ValueError('give the reference folder, then at least one folder to compare with it')
    config = parse_configs(configs)
    runs_of = folder_runs(results_dirs)
    # the modules of 'modules' selected from the runs of all folders
    timers = timer_specs(timer, all_runs(runs_of))
    if len(timers)>1 and len(results_dirs)>2:
        raise ValueError('several timers: one folder compared with the reference only')
    if len(timers)>1 and config_kind(config)=='all':
        raise ValueError('several timers: one curve per timer, use --configs best or one configuration')
    data = {label: {d: load(d, spec, runs_of[d]) for d in results_dirs} for label, spec in timers.items()}
    select = ({d: load(d, 'total', runs_of[d]) for d in results_dirs}
              if best_for_total(timers, config, best_for) else None)
    labels = timer_labels(timers) if len(timers)>1 else None
    return results_dirs, config, timers, data, select, labels


#--------- Table ----------------------------------------------------------------------------

''' Table of the curves of the figure at one resolution (strong_scaling.curves_table): one row
    per number of nodes, one column per curve (paired_curves of every compared folder, or with
    several timers of every timer, as in figure_curves), with the speedup with respect to the
    reference and, on the best curve, the configuration of the compared folder when it is not
    MPI-only, e.g. '1.35 (16×7)'; '-' where a curve has no value. With several compared folders
    or timers, the columns are named after the folder (what differs between the folder names)
    or timer. '''
def table_rows(data, results_dirs, reso, config, show_mpi=True, select=None, labels=None, with_configs=True):
    ref_dir, others = results_dirs[0], results_dirs[1:]
    def select_of(d):
        return None if select is None else select[d].get(reso)
    # the entries: (timer label, compared folder), named after the timer or the folder
    if labels is not None:
        keys = {t: (t, others[0]) for t in data}
    else:
        timer = next(iter(data))
        keys = {d: (timer, d) for d in others}
    entries = {}
    for key, (t, d) in keys.items():
        ref_times, times = data[t][ref_dir].get(reso), data[t][d].get(reso)
        if ref_times and times:
            curves = paired_curves(ref_times, times, config, show_mpi, select_of(ref_dir), select_of(d))
            if curves:
                entries[key] = curves
    names = entry_names(list(keys), labels, len(others)>1, all_dirs=results_dirs)
    return curves_table(entries, names, speedup_cells, with_configs=with_configs)


''' Tables of the version speedup figures (see plot for the arguments), without drawing them:
    {reso: (columns, rows)} (table_rows), e.g. for tables.format_table '''
def table(results_dirs, configs='best', resos=None, timer='total', runs=None, show_mpi=True, best_for='total',
          with_configs=True):
    results_dirs, config, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, best_for)
    ref_dir = results_dirs[0]
    available = sorted({reso for t in data for reso in data[t][ref_dir]},
                       key=lambda r: (not r.isdigit(), int(r) if r.isdigit() else r))
    tables = {}
    for reso in choose_resolutions(available, resos):
        columns, rows = table_rows(data, results_dirs, reso, config, show_mpi, select, labels, with_configs)
        if rows:
            tables[reso] = (columns, rows)
    return tables


''' Version speedup figures, one per resolution (resos: list, ['all'] for all resolutions, None
    for the default one, see results.choose_resolutions), written to outdir. Returns the file
    names.
    results_dirs: the reference folder, then one or more folders compared with it.
    configs: 'best', 'all', 'mpi' or a configuration, e.g. '16x7' or (16, 7).
    show_mpi: with best and all, also compare MPI-only with MPI-only.
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: a timer, or several timers (one folder compared with the reference, not with all: one
      curve per timer), see timings.timer_specs.
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for every timer.
    table: 'markdown', 'latex' or 'csv': also write the speedups as a table next to the figure
      (see table_rows), None: no table; table_configs: with the configurations of the best curve.
    legend: 'inside', the legends inside the axes, in the corner where they cover the least data,
      'outside', right of the axes, or 'none', no legend.
    runs: not used (several folders: the logs are always read), for the same call as the other
    figures. '''
def plot(results_dirs, configs='best', resos=None, outdir='.', timer='total', runs=None,
         show_mpi=True, markers='config', best_for='total', table=None, table_configs=True, legend='inside'):
    results_dirs, config, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, best_for)
    ref_dir = results_dirs[0]
    if not any(data[t][ref_dir] for t in data):
        print('[version speedup] no data in the reference', ref_dir)
        return []

    # markers and colors of the configurations, from all configurations of all folders; with
    # too many configurations for the marker shapes, from those of the curves only, or circles
    all_times = [times for folders in data.values() for results in folders.values() for times in results.values()]
    all_configs = [list(times) for times in all_times]
    colors = config_colors(all_configs)
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, t, configs in folder_curves(times, config, show_mpi) for c in configs.values()}
             for times in all_times])
        if style_markers is None and markers=='config':
            print('[version speedup] drawn with circles')
    point_markers = style_markers if markers=='config' else None
    kind = (figure_kind(config, False, show_mpi, 'own', prefix='version_speedup')
            + best_for_suffix(timers, config, best_for))
    differ, same = differing_fields(results_dirs)
    ylabel = f'speedup w.r.t. {compare_label(ref_dir, differ)}'

    available = sorted({reso for t in data for reso in data[t][ref_dir]},
                       key=lambda r: (not r.isdigit(), int(r) if r.isdigit() else r))
    fig_names = []
    for reso in choose_resolutions(available, resos):
        if reso not in available:
            print(f'[version speedup] no data for resolution {reso} in the reference, available: {" ".join(available)}')
            continue
        curves, handles, title = figure_curves(data, results_dirs, reso, config, show_mpi, colors, point_markers,
                                               select, labels)
        if not curves:
            continue
        title = title or best_for_title(timers, config, best_for)
        if title and not handles:
            # one curve: a legend only to say for which time the configuration is the best
            handles = [mlines.Line2D([], [], color=BEST_COLOR, label='best configuration')]
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        nodes, values, _ = draw_curves(ax, None, curves, point_markers)
        finish_axes(ax, nodes, values, ylabel, REFERENCE_STYLE)
        shown = {c for curve in curves for c in curve['configs'].values()}
        legends = add_legends(ax, handles, title, shown, point_markers, core_configs,
                              configs_legend=config=='best' or len(results_dirs)>2 or labels is not None,
                              place=legend)
        ax.set_title(compare_title(results_dirs, reso, config, timer_title(timers)))
        fig_name = compare_figure_name(results_dirs, kind, reso, timers_name(timers), outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
        if table is not None:
            write_table(*table_rows(data, results_dirs, reso, config, show_mpi, select, labels, table_configs),
                        table, fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (the reference, then one or more), -r/--resolutions, -o/--outdir and -t/--timer,
    # shared by the figures of the benchmark results
    add_results_arguments(parser, several=True, several_timers=True)
    parser.add_argument('--configs', nargs='+', default='best',
                        help='curves: best (default), all, mpi or one or more configurations MPIxOMP, e.g. 16x7, '
                             'or 4x28 28x4')
    parser.add_argument('--no-mpi', action='store_true', help='best and all: do not compare MPI-only')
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
