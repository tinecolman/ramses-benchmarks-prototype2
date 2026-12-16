'''
Combined strong and weak scaling of one set of benchmark results (code version × cluster ×
setup), all resolutions in one figure. It needs a weak scaling series (numerical resolutions);
for other setups, use strong_scaling.py.

The performance 1/t is plotted as a function of the number of nodes:
  - one strong scaling curve per resolution (solid, colored), with its ideal
    scaling (dotted line of slope 1 from its first point);
  - every weak scaling series (dashed, dark grey): runs keeping the work per node
    constant, (reso, n) -> (2 reso, 8 n) -> ..., for numerical resolutions, with
    its ideal (dotted horizontal line from its first point).

--configs chooses the curve of every resolution:
  best (default): the fastest configuration on every number of nodes (MPI-only included),
                  the marker showing which configuration it is;
  mpi           : MPI-only;
  e.g. 16x7     : that configuration.
The vertical axis covers the times of all configurations of the benchmark results, so that
the figures of one folder for different --configs can be compared side by side.
--markers config (default) gives every point the marker of its MPI×OMP configuration, MPI-only
a cross; --markers circle simple circles.
-t gives one timer, module or sum of timers (see doc/analysis/timers.md; one curve per
resolution: no several timers, as in strong_scaling.py); with
best, the configuration is the fastest for the total time (--best-for total, default) or for the
timer (--best-for timer).

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: scaling_combo.plot(results_dir, configs='best', ...).

Examples (from any folder):
    python analysis/scaling_combo.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python analysis/scaling_combo.py <results folder> --configs mpi
'''

import math
import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import load_results, resolutions, results_title, figure_name, add_results_arguments  # noqa: E402
from timings import config_times, timer_specs  # noqa: E402
from style import (results_styles, add_config_legend, save_figure, set_nodes_axis, plot_config_markers,  # noqa: E402
                   place_legends_outside, hide_legends, LEGEND_PLACES)
from weak_scaling import series_from, RESO_FACTOR, NODES_FACTOR  # noqa: E402
# the curve of every resolution is chosen as in the strong scaling figure
from strong_scaling import (parse_config, folder_curves, config_name, best_for_total, best_for_suffix,  # noqa: E402
                            timer_title, CIRCLE_SIZE, BEST_FOR_HELP)

WEAK_COLOR = '0.15'
IDEAL_COLOR = '0.4'
# colormap of the resolutions, and the part of it used: different from those of the OpenMP
# threads (viridis) and of the comparisons of benchmark results (plasma)
CMAP = 'cool'
CMAP_RANGE = (0.0, 0.9)


''' Curves per resolution: {reso: {nodes: (time, config)}}, of the chosen configuration
    (config: 'best', 'mpi' or (MPI per node, threads), see strong_scaling.folder_curves).
    select: times per resolution choosing the best configuration (e.g. of the total time), None
    for times itself. '''
def curves(times, config, select=None):
    result = {}
    for reso, config_values in times.items():
        chosen = [c for c in folder_curves(config_values, config, show_mpi=False,
                                           select=None if select is None else select.get(reso))]
        if chosen:
            kind, curve_times, configs = chosen[-1]
            result[reso] = {n: (t, configs[n]) for n, t in curve_times.items()}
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
    ax, from the curves (see curves). markers: marker per configuration (results_styles),
    None for simple circles. colors: color per resolution. '''
def draw(ax, reso_curves, markers, colors):
    for reso, curve in reso_curves.items():
        nodes = sorted(curve)
        perfs = [1./curve[n][0] for n in nodes]
        ax.plot(nodes, perfs, color=colors[reso], lw=1.7, zorder=3)
        if markers is not None:
            plot_config_markers(ax, nodes, perfs, [curve[n][1] for n in nodes], markers, colors[reso])
        else:
            ax.plot(nodes, perfs, ls='', marker='o', markersize=CIRCLE_SIZE, markeredgewidth=0, alpha=0.8,
                    color=colors[reso], zorder=3)
        # ideal strong scaling from the first point
        ax.plot([nodes[0], nodes[-1]], [perfs[0], perfs[0]*nodes[-1]/nodes[0]],
                ls=':', lw=0.8, color=IDEAL_COLOR, zorder=1)
    for series in weak_series(reso_curves):
        nodes = [n for reso, n in series]
        perfs = [1./reso_curves[reso][n][0] for reso, n in series]
        ax.plot(nodes, perfs, ls='--', lw=1.3, color=WEAK_COLOR, zorder=2)
        # ideal weak scaling from the first point
        ax.plot([nodes[0], nodes[-1]], [perfs[0], perfs[0]], ls=':', lw=0.8, color=IDEAL_COLOR, zorder=1)


''' Axes: log2 nodes, log performance, over the nodes and times of all configurations
    (times: {reso: config_times}), so that the figures for different configurations of the
    same benchmark results have the same axes '''
def finish_axes(ax, times):
    nodes = {n for values in times.values() for curve in values.values() for n in curve}
    set_nodes_axis(ax, nodes)
    ax.set_yscale('log')
    low, high = performance_range(times)
    ax.set_ylim(low/1.5, high*1.5)
    ax.set_ylabel('performance 1/t [1/s]')


''' Lowest and highest performance 1/t of all configurations (times: {reso: config_times}) '''
def performance_range(times):
    perfs = [1./t for values in times.values() for curve in values.values() for t in curve.values()]
    return min(perfs), max(perfs)


''' Box of an artist in axes fraction: (x0, y0, x1, y1) '''
def axes_box(ax, artist):
    (x0, y0), (x1, y1) = ax.transAxes.inverted().transform(artist.get_window_extent().get_points())
    return x0, y0, x1, y1


''' Legends inside the axes, where the curves (rising to the right) leave room: the
    configurations on the curves (if markers is given and the curves are the best
    configuration: otherwise the configuration is in the title) and the resolutions (all of the
    benchmark results, colors) at the bottom right, placed by place_legends, and the guide lines
    (weak scaling, ideal) at the upper right. Returns the legends at the bottom (those of the
    configurations first if any) and the legend at the top. '''
def add_legends(ax, colors, reso_curves, markers, core_configs, config):
    style = dict(fontsize=8, title_fontsize=8, labelspacing=0.4, handlelength=1.8)
    bottom = []
    if markers is not None and config=='best':
        shown = {c for curve in reso_curves.values() for t, c in curve.values()}
        groups = {cores: [c for c in group if c in shown] for cores, group in core_configs.items()
                  if any(c in shown for c in group)}
        bottom.append(add_config_legend(ax, groups, markers, loc='lower right'))
        ax.add_artist(bottom[-1])
    handles = [mlines.Line2D([], [], color=color, lw=1.7, label=reso) for reso, color in colors.items()]
    bottom.append(ax.legend(handles=handles, title='resolution', loc='lower right', **style))
    ax.add_artist(bottom[-1])
    guides = []
    if weak_series(reso_curves):
        guides.append(mlines.Line2D([], [], color=WEAK_COLOR, ls='--', lw=1.3, label='weak scaling'))
    guides.append(mlines.Line2D([], [], color=IDEAL_COLOR, ls=':', lw=0.8, label='ideal'))
    top = ax.legend(handles=guides, loc='upper right', **style)
    return bottom, top


''' Place the legends at the bottom: the configurations at the lower right, the resolutions
    left of them (to call again when the axes change) '''
def place_legends(ax, bottom):
    *configs, resos = bottom
    right = 1
    if configs:
        ax.figure.canvas.draw()
        right = axes_box(ax, configs[0])[0]-0.01
    resos.set_bbox_to_anchor((right, 0), transform=ax.transAxes)


''' Extend the (logarithmic) y-axis until the points (nodes, perf) under a legend at the bottom
    are above it and those under the legend at the top below it, with a margin (in axes
    fraction), keeping the same factor along both axes (ideal strong scaling on the diagonal) '''
def make_room(ax, bottom, top, points, margin=0.03):
    to_axes = ax.transAxes.inverted()
    for i in range(8):
        (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
        ax.set_box_aspect(math.log(y1/y0)/math.log(x1/x0))
        place_legends(ax, bottom)
        ax.figure.canvas.draw()
        new_low, new_high = y0, y1
        for nnodes, perf in points:
            x = to_axes.transform(ax.transData.transform((nnodes, perf)))[0]
            for bx0, by0, bx1, by1 in [axes_box(ax, legend) for legend in bottom]:
                if bx0-0.02<x<bx1+0.02:
                    # the point at the fraction f of the (log) axis: log(perf/L) = f log(y1/L)
                    f = by1 + margin
                    new_low = min(new_low, math.exp((math.log(perf)-f*math.log(y1))/(1-f)))
            bx0, by0, bx1, by1 = axes_box(ax, top)
            if bx0-0.02<x<bx1+0.02:
                # the point at the fraction f of the (log) axis: log(perf/y0) = f log(H/y0)
                f = by0 - margin
                new_high = max(new_high, y0*math.exp(math.log(perf/y0)/f))
        if new_low>=y0*0.999 and new_high<=y1*1.001:
            return
        ax.set_ylim(new_low, new_high)


''' Combined strong and weak scaling figure of the benchmark results, written to outdir.
    Returns the file names (none or one).
    configs: the curve of every resolution, 'best', 'mpi' or a configuration, e.g. '16x7' or
      (16, 7).
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: one timer (a list of several timers is refused).
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for the timer.
    legend: 'inside', the legends in the corners left free by the curves, the y-axis extended so
      that they cover no point, 'outside', right of the axes, or 'none', no legend.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise
    the logs are read. '''
def plot(results_dir, configs='best', outdir='.', timer='total', runs=None, markers='config',
         best_for='total', legend='inside'):
    config = parse_config(configs) if isinstance(configs, str) else tuple(configs)
    if config=='all':
        raise ValueError('configuration all: one curve per resolution, use best, mpi or MPIxOMP, e.g. 16x7')
    if timer=='modules' or (isinstance(timer, (list, tuple)) and 'modules' in timer):
        raise ValueError("modules: one curve per resolution, give one timer or module (it can be a sum of "
                         "timers, label=a+b)")
    timers = timer_specs(timer)
    if len(timers)>1:
        raise ValueError('several timers: one curve per resolution, give one timer (it can be a sum of timers, label=a+b)')
    timer = next(iter(timers.values()))
    runs = runs if runs is not None else load_results(results_dir)
    times = load(results_dir, timer, runs)
    if len(times)==0:
        print('[scaling combo] no data in', results_dir)
        return []
    select = load(results_dir, 'total', runs) if best_for_total(timers, config, best_for) else None
    reso_curves = curves(times, config, select)
    if not reso_curves:
        print(f'[scaling combo] no {config_name(config)} runs in', results_dir)
        return []
    if not weak_series(reso_curves):
        print('[scaling combo] no weak scaling series (strong scaling only) in', results_dir)
    style_markers, core_configs, _ = results_styles([list(values) for values in times.values()])
    if style_markers is None:
        # too many configurations for the marker shapes: those on the curves only
        style_markers, core_configs, _ = results_styles(
            [{c for t, c in curve.values()} for curve in reso_curves.values()])
        if style_markers is None and markers=='config':
            print('[scaling combo] drawn with circles')
    point_markers = style_markers if markers=='config' else None

    cmap = plt.get_cmap(CMAP)
    # the colors of all resolutions of the benchmark results, the same for every --configs
    low, high = CMAP_RANGE
    colors = {reso: cmap(low + (high-low)*i/max(len(times)-1, 1)) for i, reso in enumerate(times)}
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    draw(ax, reso_curves, point_markers, colors)
    finish_axes(ax, times)
    bottom, top = add_legends(ax, colors, reso_curves, point_markers, core_configs, config)
    legends = bottom+[top]
    # the points of all configurations, so that the figures for every --configs have the same axes
    points = [(n, 1./t) for values in times.values() for curve in values.values() for n, t in curve.items()]
    if legend in ('outside', 'none'):
        # the same factor along both axes (ideal strong scaling on the diagonal), as in make_room
        (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
        ax.set_box_aspect(math.log(y1/y0)/math.log(x1/x0))
        if legend=='none':
            hide_legends(legends)
        else:
            place_legends_outside(ax, [top]+bottom[::-1])
    else:
        make_room(ax, bottom, top, points)
    ax.set_title(results_title(results_dir, timer=timer_title(timers), extra=config_name(config)))
    kind = 'combo_' + config_name(config, for_file=True) + best_for_suffix(timers, config, best_for)
    fig_name = figure_name(results_dir, kind, timer=timer_title(timers), outdir=outdir)
    save_figure(fig, fig_name, legends)
    return [fig_name]


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser, resolutions=False)
    parser.add_argument('--configs', default='best',
                        help='curve of every resolution: best (default), mpi or a configuration MPIxOMP, e.g. 16x7')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    parser.add_argument('--best-for', choices=['total', 'timer'], default='total', help=BEST_FOR_HELP)
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside',
                        help='inside: the legends in the corners left free by the curves, the axis extended so '
                             'that they cover no point (default); outside: right of the axes; none: no legend')
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.outdir, args.timer, markers=args.markers,
                         best_for=args.best_for, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
