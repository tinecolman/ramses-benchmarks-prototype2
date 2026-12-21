'''
Weak scaling of one or more sets of benchmark results (code version × cluster × setup),
standard series.

The standard series starts on 1 node at the smallest resolution, and keeps the work per node
constant: doubling the resolution (8 times more cells in 3D) goes with 8 times more nodes,
e.g. 256 on 1 node, 512 on 8 nodes, 1024 on 64 nodes. Only setups with numerical resolutions
(uniform grids) have weak scaling. The other series (starting on more nodes or at a larger
resolution) are shown in the combined strong and weak scaling figure (scaling_combo.py).

The efficiency is E = t_ref / t, so that ideal weak scaling is E = 100%.

The options are those of strong_scaling.py (the curves are chosen in the same way), without
the efficiency panel (the figure shows the efficiency) and without -r:
--configs chooses the curves of every benchmark results folder:
  best (default): the fastest configuration on every number of nodes (MPI-only included),
                  the marker showing which configuration it is, and MPI-only for comparison
                  as a dashed line (unless --no-mpi). Without OpenMP runs, only MPI-only.
  all           : every MPI×OMP configuration, one line each (MPI-only unless --no-mpi).
  mpi, or e.g. 16x7: that configuration only.
With several folders (e.g. two commits, or several clusters), every folder gets one color,
and the legend shows what differs between the folder names. Nothing checks that the
comparison makes sense: any folders can be compared.

--reference sets t_ref:
  own (default): every curve relative to its own start: how well the curves scale;
  common       : all curves relative to the time of MPI-only of the first folder at the start
                 of its series (of its fastest configuration if it has no MPI-only run there),
                 so that a curve above another one is faster.

--annotate writes the efficiency at the end of every curve (the style of the paper).
--markers config (default) gives every point the marker of its MPI×OMP configuration, MPI-only
a cross; --markers circle simple circles. All combinations of the options are allowed, even
those that make little sense.

-t gives one or more timers instead of the total time: timer names of the log, modules of
gather/timer_modules.md (e.g. 'particles - book keeping', 'gravity - multigrid') or sums
'label=timer a+timer b' (in
Python also a dict {label: timer or list of timers}); see doc/analysis/timers.md. Several
timers: one folder only, one curve per timer in the colors of the time per module figure, not
with all. With best, the
configuration is the fastest for the total time (--best-for total, default: the configuration
of the run you would choose) or for every timer (--best-for timer).

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: weak_scaling.plot(results_dir, configs='all', ...), or
weak_scaling.plot([results_dir1, results_dir2], ...) for a comparison.

Examples (from any folder):
    python analysis/weak_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python analysis/weak_scaling.py <results folder> --annotate
    python analysis/weak_scaling.py <results folder> --configs all --reference common -o figures
    python analysis/weak_scaling.py <results folder 1> <results folder 2> --no-mpi
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.ticker as mticker

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, results_title, figure_name, add_results_arguments,  # noqa: E402
                     timer_arguments, parse_results_dir)
from timings import config_times, timer_specs  # noqa: E402
from style import (results_styles, config_colors, save_figure, set_nodes_axis, annotate_point,  # noqa: E402
                   place_legends_outside, hide_legends, set_legend_loc, LEGEND_PLACES)
# the curves are chosen, styled and labelled as in the strong scaling figure
from strong_scaling import (parse_config, parse_configs, config_kind, folder_curves, figure_curves, draw_curves, draw_legends,  # noqa: E402
                            compare_title, compare_figure_name, figure_kind, config_name,
                            check_timers, figure_data, folder_runs, all_runs, timers_name, timer_title, best_for_title, best_for_suffix,
                            BEST_FOR_HELP)
import strong_scaling  # noqa: E402

IDEAL_COLOR = 'lightgrey'
# work per node constant: resolution x2 <-> nodes x8 (3D)
RESO_FACTOR = 2
NODES_FACTOR = 8
# key of the times along the series in the figure data (in place of a resolution)
SERIES_KEY = 'the weak scaling series'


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


''' Times per resolution of the benchmark results, and its standard weak scaling series '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return times, standard_series(times)


''' Weak scaling efficiencies (in %) of a curve {nodes: time} along a series: relative to its
    own start if ref_curve is None, else relative to the reference curve ref_curve
    {nodes: time} at its start (see strong_scaling.figure_curves) '''
def efficiencies_of(times, ref_curve=None):
    ref = ref_curve or times
    return {n: 100.*ref[min(ref)]/t for n, t in times.items()}


''' Efficiency at the end of every curve, written next to it: below the point for the
    lowest curve, above for the others '''
def annotate_ends(ax, curves):
    curves = [curve for curve in curves if curve['speedups']]
    if not curves:
        return
    last = [(max(curve['speedups']), curve['speedups'][max(curve['speedups'])]) for curve in curves]
    lowest = min(range(len(curves)), key=lambda i: last[i][1])
    for i, (curve, (nnodes, value)) in enumerate(zip(curves, last)):
        annotate_point(ax, nnodes, value, f'{value:.0f}%', curve['color'], -6 if i==lowest else 6)


''' Box of an artist in axes fraction: (x0, y0, x1, y1) '''
def axes_box(ax, artist):
    (x0, y0), (x1, y1) = ax.transAxes.inverted().transform(artist.get_window_extent().get_points())
    return x0, y0, x1, y1


''' Legends at the lower left of the axes, below the curves (weak scaling efficiencies drop to
    the right, so the lower left is usually free): the configurations at the bottom, the curves
    above them '''
def place_legends(ax, legends):
    if len(legends)<2:
        return
    set_legend_loc(legends[1], 'lower left')
    ax.figure.canvas.draw()
    legends[0].set_bbox_to_anchor((0, axes_box(ax, legends[1])[3]), transform=ax.transAxes)


''' Lower the bottom of the (linear) y-axis so that the points (nodes, value) above a legend
    (and the efficiencies written below them) stay above it, with a margin (in axes fraction),
    but not below 0 '''
def make_room_below(ax, legends, points, margin=0.04):
    ax.figure.canvas.draw()
    boxes = [axes_box(ax, legend) for legend in legends]
    # room for the texts written below the points (annotate_ends)
    texts = {t.xy: axes_box(ax, t)[3]-axes_box(ax, t)[1] for t in ax.texts if t.get_va()=='top'}
    low, high = ax.get_ylim()
    new_low = low
    for nnodes, value in points:
        x = ax.transAxes.inverted().transform(ax.transData.transform((nnodes, value)))[0]
        for x0, y0, x1, y1 in boxes:
            if x0-0.03<x<x1+0.03:
                f = y1 + margin + (texts[(nnodes, value)]+0.02 if (nnodes, value) in texts else 0)
                # the point at the fraction f of the axes: (value-L)/(high-L) = f
                new_low = min(new_low, (value-f*high)/(1-f))
    if new_low<low:
        ax.set_ylim(max(new_low, min(0, low)), high)


''' Axes: log2 nodes with the resolution below (if the same for all folders), linear
    efficiency adapted to the data. series: {nodes: set of resolutions}. '''
def finish_axes(ax, series, values, annotate=False):
    nodes = sorted(series)
    set_nodes_axis(ax, set(nodes))
    ax.set_xlim(min(nodes)/1.8, max(nodes)*(2.5 if annotate else 1.8))
    same = all(len(resos)==1 for resos in series.values())
    ax.set_xticks(nodes, labels=[f'{n}\n({next(iter(series[n]))})' if same else f'{n}' for n in nodes])
    ax.set_xlabel('number of nodes\n(resolution)' if same else 'number of nodes')
    # from just below the lowest efficiency to just above 100% (or the highest)
    low, high = min(values), max(100, max(values))
    margin = 0.1*(high-low) or 5
    ax.set_ylim(low-margin, high+margin)
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylabel('weak scaling efficiency [%]')
    ax.grid(axis='y', which='major', alpha=0.3)


#--------- One panel ----------------------------------------------------------------------------
# For figures of several panels (see doc/analysis/multiplots.md): draw the curves of one or more
# folders in an axes, then finish_panel.

''' Draw the weak scaling efficiencies of one benchmark results folder along its standard series
    in ax (loaded: load(results_dir), or load(results_dir, timer)). Returns the curves (for
    finish_panel), none if the folder has no standard series.
    config, show_mpi, color, label, markers, reference: as in strong_scaling.draw.
    select: load(results_dir) of the total time, choosing the best configuration when loaded
    holds the times of a timer. '''
def draw(ax, loaded, config='best', show_mpi=True, color=None, label=None, markers=None, reference='own',
         select=None):
    times, chain = loaded
    if len(chain)<2:
        return []
    curves = strong_scaling.draw(ax, series_times(times, chain), config, None, show_mpi, color, label, markers,
                                 reference, None if select is None else series_times(select[0], chain),
                                 values_of=efficiencies_of)
    # the resolution of every point, for the node labels (finish_panel)
    for curve in curves:
        curve['resos'] = {n: reso for reso, n in chain}
    return curves


''' 100% line and axes of a panel (see finish_axes) after draw, from all curves drawn in it (the
    lists returned by draw, joined); annotate: the efficiency at the end of every curve '''
def finish_panel(ax, curves, annotate=False):
    curves = [curve for curve in curves if curve['speedups']]
    series = {}
    for curve in curves:
        for n in curve['speedups']:
            series.setdefault(n, set()).add(curve['resos'][n])
    ax.axhline(100., color=IDEAL_COLOR, lw=1.5, zorder=0)
    if annotate:
        annotate_ends(ax, curves)
    finish_axes(ax, series, [v for curve in curves for v in curve['speedups'].values()], annotate)


''' Data of the weak scaling figure (see plot for the arguments): (config, timers, data, select,
    labels) as strong_scaling.figure_data, data holding the times along the standard series of
    every folder under the key SERIES_KEY, and the series {nodes: set of resolutions}. The folders
    without a standard series are left out (with a message). '''
def series_data(results_dirs, configs, timer, runs, best_for):
    config = parse_configs(configs)
    # the runs of every folder, also to select the modules of 'modules' from all of them
    runs = folder_runs(results_dirs, runs)
    timers = timer_specs(timer, all_runs(runs))
    check_timers(timers, results_dirs, config)
    series = {}
    def series_load(d, timer, runs):
        times, chain = load(d, timer, runs)
        if len(chain)<2:
            return {}
        for reso, n in chain:
            series.setdefault(n, set()).add(reso)
        return {SERIES_KEY: series_times(times, chain)}
    data, select, labels = figure_data(results_dirs, timers, config, best_for, runs, series_load)
    for d in [d for d, results in data.items() if not results]:
        print('[weak scaling] no standard weak scaling series (smallest resolution on 1 node, '
              'then 2x resolution on 8x nodes) in', d)
        del data[d]
    return config, timers, data, select, labels, series


''' Table of the weak scaling figure (see plot for the arguments), without drawing it: (columns,
    rows) as strong_scaling.table_rows, one row per number of nodes with its resolution, e.g.
    '64 (1024³)', one column per curve with the efficiency relative to its own start, e.g. '89%'
    (with the configuration of the best curve, e.g. '89% (8×14)'). None without a standard
    series. '''
def table(results_dirs, configs='best', timer='total', runs=None, show_mpi=True, best_for='total',
          with_configs=True):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config, timers, data, select, labels, series = series_data(results_dirs, configs, timer, runs, best_for)
    if not data:
        return None
    columns, rows = strong_scaling.table_rows(
        data, SERIES_KEY, config, show_mpi, select, labels,
        lambda times: {n: f'{e:.0f}%' for n, e in own_efficiency(times).items()}, with_configs=with_configs)
    columns[0] = 'nodes (resolution)'
    for row in rows:
        resos = sorted(series[int(row[0])])
        row[0] += ' (' + ', '.join(f'{r}³' if r.isdigit() else r for r in resos) + ')'
    return columns, rows


''' Weak scaling figure of one or more benchmark results folders (standard series), written
    to outdir. Returns the file names (none or one).
    results_dirs: a folder, or a list of folders (a comparison, one color per folder).
    configs: the curves of every folder, see strong_scaling.folder_curves: 'best', 'all', 'mpi'
      or a configuration, e.g. '16x7' or (16, 7).
    show_mpi: with best and all, also draw MPI-only.
    reference: 'own', every curve relative to its own start, or 'common', all relative to
      MPI-only of the first folder at the start of its series (to its fastest configuration if
      it has no MPI-only run there).
    annotate: efficiency at the end of every curve.
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: a timer, or a list of timers (one folder only, not with all: one curve per timer,
      colors of the time per module figure).
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for every timer.
    legend: 'inside', the legends at the bottom left, the y-axis lowered so that they cover no
      point, 'outside', right of the axes, or 'none', no legend.
    All other combinations are allowed, even those that make little sense.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise
    the logs are read (one folder only). '''
def plot(results_dirs, configs='best', outdir='.', timer='total', runs=None,
         show_mpi=True, reference='own', annotate=False, markers='config', best_for='total', legend='inside'):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    # the times of every configuration along the standard series of every folder (and timer)
    config, timers, data, select, labels, series = series_data(results_dirs, configs, timer, runs, best_for)
    key = SERIES_KEY
    if not data:
        return []
    compare = len(data)>1 and labels is None
    results_dir = results_dirs[0]

    # markers and colors of the configurations, as in strong_scaling.plot
    all_configs = [list(results[key]) for results in data.values()]
    colors = config_colors(all_configs)
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, t, configs in folder_curves(results[key], config, show_mpi) for c in configs.values()}
             for results in data.values()])
        if style_markers is None and markers=='config':
            print('[weak scaling] drawn with circles')
            markers = 'circle'
    point_markers = style_markers if markers=='config' else None

    curves, legend_spec = figure_curves(data, key, config, reference, show_mpi, colors, point_markers,
                                        values_of=efficiencies_of, select=select, labels=labels)
    if not curves:
        return []
    legend_spec['title'] = legend_spec.get('title') or best_for_title(timers, config, best_for)
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.axhline(100., color=IDEAL_COLOR, lw=1.5, zorder=0)
    nodes, values, _ = draw_curves(ax, None, curves, point_markers)
    points = list(zip(nodes, values))
    if annotate:
        annotate_ends(ax, curves)
    finish_axes(ax, series, values, annotate)
    legends = draw_legends(ax, legend_spec, curves, point_markers, core_configs, locs=('lower left', 'lower left'))
    if legend=='none':
        hide_legends(legends)
    elif legend=='outside':
        place_legends_outside(ax, legends)
    else:
        # the legends at the bottom, below the curves
        place_legends(ax, legends)
        make_room_below(ax, legends, points)
    kind = figure_kind(config, compare, show_mpi, reference, prefix='weak') + best_for_suffix(timers, config, best_for)
    if compare:
        ax.set_title(compare_title(list(data), None, config, timer_title(timers), extra='weak scaling'))
        fig_name = compare_figure_name(list(data), kind, None, timer_title(timers), outdir)
    else:
        extra = 'weak scaling' + ('' if config_kind(config) in ('best', 'all') else f', {config_name(config)}')
        # several timers: in the legend, not in the title
        ax.set_title(results_title(results_dir, timer=timer_title(timers), extra=extra))
        fig_name = figure_name(results_dir, kind, timer=timers_name(timers), outdir=outdir)
    save_figure(fig, fig_name, legends)
    return [fig_name]


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (one or more), -o/--outdir and -t/--timer, shared by the figures of the
    # benchmark results
    add_results_arguments(parser, resolutions=False, several=True, several_timers=True)
    parser.add_argument('--configs', nargs='+', default='best',
                        help='curves of every folder: best (default), all, mpi or one or more configurations '
                             'MPIxOMP, e.g. 16x7, or 4x28 28x4')
    parser.add_argument('--no-mpi', action='store_true', help='best and all: do not draw MPI-only')
    parser.add_argument('--reference', choices=['own', 'common'], default='own',
                        help='own: every curve relative to its own start (default); '
                             'common: all relative to MPI-only of the first folder')
    parser.add_argument('--annotate', action='store_true', help='write the efficiency at the end of every curve')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    parser.add_argument('--best-for', choices=['total', 'timer'], default='total', help=BEST_FOR_HELP)
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside',
                        help='inside: the legends at the bottom left, the axis lowered so that they cover no '
                             'point (default); outside: right of the axes; none: no legend')
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.outdir, timer_arguments(args),
                         show_mpi=not args.no_mpi, reference=args.reference, annotate=args.annotate,
                         markers=args.markers, best_for=args.best_for, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
