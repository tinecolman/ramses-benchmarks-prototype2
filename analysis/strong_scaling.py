'''
Strong scaling of one or more sets of benchmark results (code version × cluster × setup), one
figure per resolution.

The speedup on n nodes is S(n) = n0 t_ref / t(n), so that ideal scaling is S = n. A panel
below shows the parallel efficiency n0 t(n0) / (n t(n)) of every curve, relative to its own
smallest number of nodes n0 whatever --reference (with --reference own, it is S/n).

--configs chooses the curves of every benchmark results folder, one or more of:
  best (default): the fastest configuration on every number of nodes (MPI-only included),
                  the marker showing which configuration it is. Without OpenMP runs, MPI-only.
  mpi           : MPI-only; with best, drawn dashed for comparison (--configs best mpi).
  all           : every MPI×OMP configuration, MPI-only included, one line each.
  e.g. 16x7     : that configuration; several, e.g. 4x28 28x4 mpi, one line each.
Only the curves given are drawn. best and all go with mpi only.
With several folders (e.g. two commits, or several clusters), every folder gets one color,
and the legend shows what differs between the folder names (branch, date, commit, cluster,
setup). Nothing checks that the comparison makes sense: any folders can be compared.

--reference sets t_ref:
  own (default): every curve relative to its own smallest number of nodes n0: how well the
                 curves scale;
  common       : all curves relative to the time of MPI-only of the first folder on its
                 smallest number of nodes (of its fastest configuration if it has no MPI-only
                 run), so that a curve above another one is faster.

--no-efficiency leaves out the efficiency panel; --annotate writes the efficiency at the
largest number of nodes next to every curve (the style of the paper). --markers config
(default) gives every point the marker of its MPI×OMP configuration, MPI-only a cross;
--markers circle simple circles. All combinations of the options are allowed, even those
that make little sense.

-t gives one or more timers instead of the total time: timer names of the log, modules of
gather/timer_modules.md (e.g. 'particles - book keeping', 'gravity - multigrid') or sums
'label=timer a+timer b' (in
Python also a dict {label: timer or list of timers}); see doc/analysis/timers.md. Several
timers: one folder only, one curve per timer in the colors of the time per module figure, not
with all. With best, the
configuration is the fastest for the total time (--best-for total, default: the configuration
of the run you would choose) or for every timer (--best-for timer).

--table markdown|latex|csv also writes the efficiency of every curve on every number of nodes
as a table next to the figure (same name, .md, .tex or .csv), with the configuration of the
best curve when it is not MPI-only.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: strong_scaling.plot(results_dir, configs='all', ...), or
strong_scaling.plot([results_dir1, results_dir2], ...) for a comparison.

Examples (from any folder):
    python analysis/strong_scaling.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python analysis/strong_scaling.py <results folder> --configs best mpi --no-efficiency --annotate
    python analysis/strong_scaling.py <results folder> -r 1024 --configs all --reference common -o figures
    python analysis/strong_scaling.py <results folder 1> <results folder 2> --reference common
'''

import os
import re
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, reso_key, choose_resolutions, results_title, figure_name,  # noqa: E402
                     parse_results_dir, add_results_arguments, timer_arguments, CLUSTER_LABELS)
from timings import config_times, best_time, is_mpi_only, timer_specs, close_timer_names, Other, ModuleTimer, module_of  # noqa: E402
from style import (results_styles, config_colors, add_config_legend, save_figure, set_nodes_axis,  # noqa: E402
                   config_handles, config_label, mpi_best_handles, plot_config_markers, annotate_point,
                   MPI_COLOR, BEST_COLOR, arrange_legends, LEGEND_PLACES, LEGEND_HELP)
from tables import write_table, add_table_argument  # noqa: E402

IDEAL_COLOR = 'lightgrey'
# colormap of the curves of a comparison of benchmark results, in the order given, and the
# part of it used (the lightest yellows are too pale on white)
COMPARE_CMAP = 'plasma'
COMPARE_CMAP_RANGE = (0.0, 0.8)
# height of the efficiency panel, relative to that of the (square) speedup panel
EFFICIENCY_HEIGHT = 0.4
# size of the circles at the points with --markers circle
CIRCLE_SIZE = 4
# size of the markers of MPI-only when it is drawn for comparison with best, relative to the
# others, so that its crosses are not taken for those of the best curve
MPI_MARKER_SCALE = 0.6
# fields of the folder names used to label the curves of a comparison, in this order
LABEL_FIELDS = ['branch', 'date', 'commit', 'cluster', 'setup']
# color of the total time among several timers (the modules have the colors of the time per
# module figure, timer_breakdown.MODULE_COLORS)
TOTAL_COLOR = 'black'
# help of --best-for, shared by the figures that take several timers
BEST_FOR_HELP = ('with --configs best and a timer: total, the configuration fastest for the total time '
                 '(default); timer, the configuration fastest for every timer')


''' Strong scaling of a curve {nodes: time} with respect to its own smallest number
    of nodes n0: {nodes: n0 t(n0) / t(n)} '''
def own_scaling(times):
    # a timer at 0 s (not written in the log) cannot be the reference: the curve starts at the
    # smallest number of nodes with a time
    times = {n: t for n, t in times.items() if t>0} or times
    n0 = min(times)
    return {n: n0*times[n0]/t for n, t in times.items()}


''' Strong scaling of a curve {nodes: time} with respect to the reference ref = n0 t_ref:
    {nodes: ref / t(n)} '''
def common_scaling(times, ref):
    return {n: ref/t for n, t in times.items()}


''' Reference n0 t(n0) of a curve {nodes: time}, on its smallest number of nodes n0 '''
def reference_of(times):
    n0 = min(times)
    return n0*times[n0]


''' Reference n0 t(n0) of the common reference of one benchmark results folder at one
    resolution (times: config_times): MPI-only on its smallest number of nodes, or the
    fastest configuration if there is no MPI-only run '''
def common_reference(times):
    return reference_of(reference_curve(times))


''' Curve {nodes: time} giving the common reference of a folder (times: config_times):
    MPI-only, or the fastest configuration if there is no MPI-only run '''
def reference_curve(times):
    mpi = next((values for config, values in times.items() if is_mpi_only(config)), None)
    return mpi if mpi else {n: t for n, (t, config) in best_time(times).items()}


''' Strong scaling speedups of a curve {nodes: time}: relative to its own smallest number of
    nodes if ref_curve is None, else relative to the reference curve ref_curve on its smallest
    number of nodes (see reference_curve) '''
def speedups_of(times, ref_curve=None):
    return own_scaling(times) if ref_curve is None else common_scaling(times, reference_of(ref_curve))


''' Fastest configuration on every number of nodes of select (config_times, e.g. of the total
    time), with its time in times (config_times, e.g. of a timer): {nodes: (time, config)}, on
    the numbers of nodes where times has that configuration '''
def best_by(times, select):
    return {n: (times[c][n], c) for n, (t, c) in best_time(select).items() if n in times.get(c, {})}


''' Whether there are hybrid (or OpenMP-only) runs among the configurations '''
def has_openmp(times):
    return any(not is_mpi_only(config) for config in times)


''' Times of every configuration per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


#--------- Curves ---------------------------------------------------------------------------
# A curve is a dict: label, speedups {nodes: S}, color, style (keyword arguments of
# ax.plot), configs {nodes: config} if the markers show the configuration, and the size of
# its markers relative to the default.

def make_curve(label, speedups, color, configs=None, marker_scale=1., **style):
    # a timer at 0 s (too small to be written in the log) gives an infinite or zero speedup:
    # left out, it cannot be drawn on a log axis
    speedups = {n: s for n, s in speedups.items() if np.isfinite(s) and s>0}
    return {'label': label, 'speedups': speedups, 'color': color, 'configs': configs,
            'marker_scale': marker_scale, 'style': style}


''' Points of a curve in ax: the marker of the configuration of every point if markers
    ({config: marker}) is given, otherwise simple circles '''
def draw_points(ax, nodes, values, curve, markers=None):
    if markers is not None:
        plot_config_markers(ax, nodes, values, [curve['configs'][n] for n in nodes], markers, curve['color'],
                            curve['marker_scale'])
    else:
        ax.plot(nodes, values, ls='', marker='o', markersize=CIRCLE_SIZE*curve['marker_scale'],
                markeredgewidth=0, alpha=0.8,
                color=curve['color'], zorder=curve['style'].get('zorder'))


''' Parallel efficiency (in %) of a curve {nodes: S}, always relative to its own smallest
    number of nodes n0, whatever the reference of S: S(n) = ref/t(n) for any reference, so
    the efficiency n0 t(n0) / (n t(n)) is n0 S(n) / (n S(n0)). Returns {nodes: efficiency}. '''
def own_efficiencies(speedups):
    n0 = min(speedups)
    return {n: 100*n0*s/(n*speedups[n0]) for n, s in speedups.items()}


''' Draw the curves in ax, in the order of the list (the last one on top), and their
    efficiency (own_efficiencies) in ax_eff if given, with a marker at every point: that of
    its configuration if markers ({config: marker}) is given, otherwise a circle.
    Returns the plotted nodes, speedups and efficiencies. '''
def draw_curves(ax, ax_eff, curves, markers=None):
    all_nodes, all_values, all_efficiencies = [], [], []
    for curve in curves:
        # a curve without finite values (e.g. a timer at 0 s on its first number of nodes)
        if not curve['speedups']:
            print(f"[strong scaling] no finite values for {curve['label']}, left out")
            continue
        nodes = sorted(curve['speedups'])
        values = [curve['speedups'][n] for n in nodes]
        ax.plot(nodes, values, color=curve['color'], **curve['style'])
        draw_points(ax, nodes, values, curve, markers)
        efficiencies = own_efficiencies(curve['speedups'])
        efficiencies = [efficiencies[n] for n in nodes]
        if ax_eff is not None:
            ax_eff.plot(nodes, efficiencies, color=curve['color'], **curve['style'])
            draw_points(ax_eff, nodes, efficiencies, curve, markers)
        all_nodes += nodes
        all_values += values
        all_efficiencies += efficiencies
    return all_nodes, all_values, all_efficiencies


''' Efficiency (own_efficiencies, in %) at the largest number of nodes of every curve,
    written next to it: below the point for the lowest curve, above for the others '''
def annotate_efficiencies(ax, curves):
    curves = [curve for curve in curves if curve['speedups']]
    if not curves:
        return
    last = [(max(curve['speedups']), curve['speedups'][max(curve['speedups'])]) for curve in curves]
    # the first of the lowest curves at their last point
    lowest = min(range(len(curves)), key=lambda i: last[i][1])
    for i, (curve, (nnodes, value)) in enumerate(zip(curves, last)):
        efficiency = own_efficiencies(curve['speedups'])[nnodes]
        annotate_point(ax, nnodes, value, f'{efficiency:.0f}%', curve['color'], -6 if i==lowest else 6)


#--------- Curves of the figure ---------------------------------------------------------------

''' Configuration given on the command line, 'best', 'all', 'mpi' or e.g. '16x7' (as a
    tuple (MPI per node, threads)) '''
def parse_config(configs):
    if configs in ('best', 'mpi', 'all'):
        return configs
    match = re.fullmatch(r'(\d+)[x×](\d+)', configs)
    if match is None:
        raise ValueError(f'configuration {configs}: best, all, mpi or MPIxOMP, e.g. 16x7')
    return (int(match.group(1)), int(match.group(2)))


''' The curves of a figure, from --configs: one or more of best (the fastest configuration on every
    number of nodes), all (every configuration, MPI-only included), mpi (MPI-only) and configurations
    MPIxOMP, e.g. ['best', 'mpi'] or ['4x28', '28x4']. Only the curves given are drawn; best and all
    go with mpi only. configs: a text, a configuration (tuple), or a list of texts or configurations.
    Returns (config, show_mpi) as used by folder_curves: config 'best', 'all', 'mpi', a configuration
    or a list of configurations (several, drawn as with all), show_mpi whether MPI-only is drawn. '''
def parse_configs(configs):
    if isinstance(configs, str) or (isinstance(configs, tuple) and len(configs)==2
                                    and all(isinstance(v, int) for v in configs)):
        configs = [configs]
    values = list(dict.fromkeys(parse_config(c) if isinstance(c, str) else tuple(c) for c in configs))
    mpi = 'mpi' in values
    others = [v for v in values if v!='mpi']
    if not others:
        return 'mpi', True
    if 'best' in others or 'all' in others:
        if len(others)>1:
            raise ValueError('best and all go with mpi only, e.g. --configs best mpi; '
                             'or give the configurations, e.g. 4x28 28x4 mpi')
        return others[0], mpi or others[0]=='all'
    if len(others)==1 and not mpi:
        return others[0], False
    return others + (['mpi'] if mpi else []), mpi


# help of --configs, shared by the figures of the benchmark results
CONFIGS_HELP = ('curves of every folder, one or more of: best (default, the fastest configuration), mpi '
                '(MPI-only), all (every configuration), or configurations MPIxOMP, e.g. 16x7; '
                'e.g. --configs best mpi, or 4x28 28x4 mpi')


''' Whether config gives several configurations (a list, see parse_configs) '''
def is_several(config):
    return isinstance(config, list)


''' config as used where several configurations behave as 'all' (styles, titles) '''
def config_kind(config):
    return 'all' if is_several(config) else config


''' Curves of one benchmark results folder at one resolution (times: config_times), chosen
    by config, as a list of (kind, times {nodes: time}, configs {nodes: config}), kind being
    'mpi', 'best' or the configuration:
      'best': the fastest configuration on every number of nodes (MPI-only included), and
              MPI-only if show_mpi; without OpenMP runs, MPI-only only (it is the fastest);
      'all': every configuration, MPI-only if show_mpi;
      'mpi' or (MPI per node, threads): that configuration only;
      a list of configurations (parse_configs): those, MPI-only if show_mpi or 'mpi' is in it.
    select: config_times choosing the best configuration (e.g. of the total time when times
    are those of a timer), None for times itself. MPI-only comes first. '''
def folder_curves(times, config, show_mpi=True, select=None):
    mpi_config = next((c for c in times if is_mpi_only(c)), None)
    def curve(c):
        return ('mpi' if is_mpi_only(c) else c, times[c], {n: c for n in times[c]})
    if config=='mpi':
        return [curve(mpi_config)] if mpi_config else []
    if isinstance(config, tuple):
        return [curve(config)] if config in times else []
    curves = []
    if is_several(config):
        if mpi_config and (show_mpi or 'mpi' in config):
            curves.append(curve(mpi_config))
        return curves + [curve(c) for c in config if c!='mpi' and c in times and not is_mpi_only(c)]
    if mpi_config and (show_mpi or not has_openmp(times)):
        curves.append(curve(mpi_config))
    if config=='best' and has_openmp(times):
        best = best_time(times) if select is None else best_by(times, select)
        curves.append(('best', {n: t for n, (t, c) in best.items()}, {n: c for n, (t, c) in best.items()}))
    if config=='all':
        curves += [curve(c) for c in sorted(times, key=lambda c: (c[1], c[0])) if not is_mpi_only(c)]
    return curves


''' Line style of a curve of the given kind: MPI-only drawn for comparison with other curves of
    its folder (alone: it is the only one) dashed under the best curve with best, thin on top of
    the other configurations with all; the single configurations thinner than best '''
def curve_style(kind, config, alone=False):
    if kind=='mpi':
        return {} if alone else {'best': {'lw': 1.2, 'ls': '--'}, 'all': {'lw': 1, 'zorder': 3}}.get(config_kind(config), {})
    if kind=='best':
        return {}
    return {'lw': 1.2, 'alpha': 0.9}


''' Curves (make_curve) of the entries of one folder (folder_curves), the values given by
    values_of(times, ref_curve) (see figure_curves). color and label: one color and label for all
    curves of the folder (a comparison, MPI-only told apart by its line style); None: the colors
    of the configurations (colors: {config: color}; MPI-only black, best blue). '''
def entry_curves(entries, config, values_of=speedups_of, ref_curve=None, colors=None, color=None, label=None):
    curves = []
    for kind, times, configs in entries:
        if color is not None:
            curve_color, curve_label = color, label
        elif kind=='best':
            curve_color, curve_label = BEST_COLOR, 'best configuration'
        else:
            config_of = configs[min(configs)]
            curve_color, curve_label = MPI_COLOR if kind=='mpi' else colors[config_of], config_label(config_of)
        # the markers of MPI-only smaller next to the best curve
        alone = len(entries)==1
        scale = MPI_MARKER_SCALE if kind=='mpi' and config=='best' and not alone else 1.
        curves.append(make_curve(curve_label, values_of(times, ref_curve), curve_color, configs, scale,
                                 **curve_style(kind, config, alone)))
    return curves


''' Curves of the figure at one resolution, and the legends to draw (see draw_legends).
    data: {results_dir: {reso: config_times}}, in the order given. With one folder, the
    colors are those of the configurations (MPI-only black, best blue); with several, one
    color per folder (COMPARE_CMAP, in the order given), the labels showing what differs
    between the folder names. reference: 'own', every curve relative to its own smallest
    number of nodes, or 'common', all relative to reference_curve of the first folder.
    values_of(times, ref_curve): the values plotted for a curve {nodes: time}, ref_curve
    None for the own reference (speedups_of; weak_scaling.py gives the efficiencies).
    select: {key of data: {reso: config_times}} choosing the best configuration of every entry
    of data (see folder_curves), None to choose it from the times plotted.
    labels: {key of data: (label, color)} for entries that are not folders (e.g. timers),
    drawn as a comparison with these labels and colors. '''
def figure_curves(data, reso, config, reference='own', show_mpi=True, colors=None, markers=None,
                  values_of=speedups_of, select=None, labels=None):
    def select_of(d):
        return None if select is None else select[d].get(reso)
    results_dirs = [d for d in data if reso in data[d]
                    and folder_curves(data[d][reso], config, show_mpi, select_of(d))]
    for d in data:
        if d not in results_dirs:
            where = f'resolution {reso}' if reso.isdigit() else reso
            print(f'[scaling] {os.path.basename(os.path.normpath(d))}: no {config_name(config)} runs, {where}')
    if not results_dirs:
        return [], {}
    compare = len(data)>1 or labels is not None
    if compare and labels is None:
        differ, same = differing_fields(list(data))
        cmap = plt.get_cmap(COMPARE_CMAP)
        low, high = COMPARE_CMAP_RANGE
        # the colors follow the order of all folders given, the same in every figure
        position = {d: low + (high-low)*i/max(len(data)-1, 1) for i, d in enumerate(data)}
    ref_curve = None if reference=='own' else reference_curve(data[results_dirs[0]][reso])
    curves = []
    folders = {}
    for d in results_dirs:
        entries = folder_curves(data[d][reso], config, show_mpi, select_of(d))
        color = label = None
        if labels is not None:
            label, color = labels[d]
        elif compare:
            color, label = cmap(position[d]), compare_label(d, differ)
        if color is not None:
            folders[label] = color
        curves += entry_curves(entries, config, values_of, ref_curve, colors, color, label)
    if compare:
        # one line per folder, and the line style of MPI-only drawn for comparison
        handles = [mlines.Line2D([], [], color=color, label=label) for label, color in folders.items()]
        if any(c['style'].get('ls')=='--' for c in curves):
            handles.append(mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='dashed: MPI-only'))
        elif any(c['style'].get('lw')==1 for c in curves):
            handles.append(mlines.Line2D([], [], color='grey', lw=1, label='thin: MPI-only'))
        return curves, {'curves': handles, 'configs': True}
    if config=='best':
        handles = mpi_best_handles(with_best=any(c['label']=='best configuration' for c in curves),
                                   with_mpi=any(c['label']=='MPI-only' for c in curves), mpi_marker=False,
                                   mpi_ls='--' if len(curves)>1 else '-')
        return curves, {'curves': handles, 'configs': True}
    # one line per configuration: the legend of the curves shows the configurations (with
    # their markers if given), no separate legend of the markers
    shown = [c['configs'][min(c['configs'])] for c in curves]
    handles = config_handles(shown, markers or {}, colors, with_markers=markers is not None)
    return curves, {'curves': handles, 'title': 'MPI×OMP' if config_kind(config)=='all' else None, 'configs': False}


''' Fields of the folder names that differ between the benchmark results, and those that are the same:
    two lists of field names (see LABEL_FIELDS) '''
def differing_fields(results_dirs):
    infos = [parse_results_dir(d) for d in results_dirs]
    differ = [field for field in LABEL_FIELDS if len({info[field] for info in infos})>1]
    return differ, [field for field in LABEL_FIELDS if field not in differ]


''' Label of a benchmark results folder in a comparison: the fields that differ '''
def compare_label(results_dir, differ):
    info = parse_results_dir(results_dir)
    label = ' '.join(CLUSTER_LABELS.get(info[f], info[f]) if f=='cluster' else info[f] for f in differ)
    return label or os.path.basename(os.path.normpath(results_dir))


''' Name of the chosen curves in titles and file names '''
def config_name(config, for_file=False):
    if is_several(config):
        return ('-' if for_file else ', ').join(config_name(c, for_file) for c in config)
    if isinstance(config, tuple):
        return f'{config[0]}x{config[1]}' if for_file else config_label(config)
    if for_file:
        return config
    return {'best': 'best configuration', 'mpi': 'MPI-only', 'all': 'all configurations'}[config]


''' Title of a comparison: the fields that are the same for all folders and the resolution (the
    chosen curves are in the legend) '''
def compare_title(results_dirs, reso, config, timer='total', extra=None):
    differ, same = differing_fields(results_dirs)
    info = parse_results_dir(results_dirs[0])
    title = info['setup'] if 'setup' in same else ''
    title = f'{title} {reso or ""}'.strip()
    if 'cluster' in same:
        title += f' – {CLUSTER_LABELS.get(info["cluster"], info["cluster"])}'
    if 'commit' in same:
        title += f' ({info["commit"]})'
    if extra:
        title += f', {extra}'
    if timer!='total':
        title += f', {timer}'
    return title


''' Kind of figure in the file name: <prefix>[_compare]_<curves>[_common], the curves as given to
    --configs joined by '-', e.g. best, best-mpi, all or 4x28-28x4-mpi '''
def figure_kind(config, compare, show_mpi, reference, prefix='strong'):
    kind = prefix + '_' + ('compare_' if compare else '') + config_name(config, for_file=True)
    if show_mpi and config=='best':
        kind += '-mpi'
    if reference=='common':
        kind += '_common'
    return kind


''' File name of a comparison: <kind>[_<timer>]_<setups>_<reso>_<clusters>_<commits>.png,
    the values that differ joined by "-" '''
def compare_figure_name(results_dirs, kind, reso, timer='total', outdir='.'):
    infos = [parse_results_dir(d) for d in results_dirs]
    def joined(field):
        return '-'.join(dict.fromkeys(info[field] for info in infos))
    fields = [kind]
    if timer!='total':
        fields.append(timer.replace(' - ', '-').replace(' ', '-'))
    fields += [joined('setup')] + ([reso] if reso else []) + [joined('cluster'), joined('commit')]
    return os.path.join(outdir, '_'.join(fields)+'.png')


#--------- Timers ---------------------------------------------------------------------------

''' Several timers only with one folder, and one curve per timer (not all). timers:
    {label: timer} (timings.timer_specs) '''
def check_timers(timers, results_dirs, config):
    if len(timers)>1 and len(results_dirs)>1:
        raise ValueError('several timers: one benchmark results folder only')
    if len(timers)>1 and config_kind(config)=='all':
        raise ValueError('several timers: one curve per timer, use --configs best or one configuration')


''' Color of a timer (label, timer as for timings.run_time): the total time black, a module its
    color in the table of modules (timings.MODULE_COLORS), found from the label, the timer, or the
    module of all its timers (timings.module_of); None for the others '''
def timer_color(label, timer):
    from timer_breakdown import MODULE_COLORS, OTHER_COLOR
    if timer=='total':
        return TOTAL_COLOR
    if isinstance(timer, Other):
        return OTHER_COLOR
    names = [timer] if isinstance(timer, str) else timer
    modules = {name if name in MODULE_COLORS else module_of(name) for name in names}
    for candidate in [label] + names + (list(modules) if len(modules)==1 else []):
        if MODULE_COLORS.get(candidate):
            return MODULE_COLORS[candidate]
    return None


''' Labels and colors of the timers ({label: timer}, timings.timer_specs), {label: (label,
    color)}: see timer_color, the others (and a color already used) in the extra colors of the
    time per module figure '''
def timer_labels(timers):
    from timer_breakdown import EXTRA_COLORS
    colors = {label: timer_color(label, timer) for label, timer in timers.items()}
    # a color already taken by an earlier timer (e.g. a timer of a module shown with the
    # module) goes to the extra colors
    seen = set()
    for label, color in colors.items():
        if color in seen:
            colors[label] = None
        elif color is not None:
            seen.add(color)
    unknown = [label for label, color in colors.items() if color is None]
    for i, label in enumerate(unknown):
        colors[label] = EXTRA_COLORS[i % len(EXTRA_COLORS)]
    return {label: ('total time' if timers[label]=='total' else label, colors[label]) for label in timers}


''' Whether the timers ({label: timer}) are only the total time '''
def only_total(timers):
    return all(timer=='total' for timer in timers.values())


''' Timer in the title and file name of a figure: the label of the only timer, 'total' for
    the total time or for several timers (then in the legend) '''
def timer_title(timers):
    return next(iter(timers)) if len(timers)==1 and not only_total(timers) else 'total'


''' Timers in the file name: the labels joined by "+" ('total' for the total time only), the
    modules of --modules as 'modules' '''
def timers_name(timers):
    if only_total(timers):
        return 'total'
    labels = []
    # 'other' is part of 'modules' only with the modules (an Other given alone keeps its label)
    with_modules = any(isinstance(timer, ModuleTimer) for timer in timers.values())
    for label, timer in timers.items():
        name = 'modules' if isinstance(timer, ModuleTimer) or (isinstance(timer, Other) and with_modules) else label
        if name not in labels:
            labels.append(name)
    return '+'.join(labels)


''' Whether the best configuration is chosen for the total time instead of the timer(s): with
    best, best_for 'total' and a timer that is not the total time '''
def best_for_total(timers, config, best_for):
    return config=='best' and best_for=='total' and not only_total(timers)


''' Title of the legend of the curves saying for which time the best configuration is chosen
    (None with the total time only, or without best) '''
def best_for_title(timers, config, best_for):
    if config!='best' or only_total(timers):
        return None
    if best_for=='total':
        return 'best: fastest for the total time'
    return 'best: fastest for every timer' if len(timers)>1 else 'best: fastest for this timer'


''' Suffix of the kind of figure: _besttimer when the best configuration is chosen per timer '''
def best_for_suffix(timers, config, best_for):
    return '_besttimer' if config=='best' and best_for=='timer' and not only_total(timers) else ''


''' Runs of every folder (results.load_results), read once: runs if given (one folder only), or
    runs itself if it is already {results_dir: runs} '''
def folder_runs(results_dirs, runs=None):
    if isinstance(runs, dict):
        return runs
    return {d: runs if runs is not None and len(results_dirs)==1 else load_results(d)
            for d in dict.fromkeys(results_dirs)}


''' All runs of the folders, {results_dir: runs} (folder_runs), in one list '''
def all_runs(runs_of):
    return [run for runs in runs_of.values() for run in runs]


''' Data of a figure: (data, select, labels) for figure_curves, with load(results_dir, timer,
    runs) giving {key: config_times} for one folder and one timer (e.g. {reso: config_times}).
    timers: {label: timer} (timings.timer_specs). One timer: data {results_dir: load(...)},
    labels None; several timers (one folder): data {label: load(...)}, labels of the timers
    (timer_labels). select: the same for the total time, choosing the best configuration
    (best_for_total), else None. '''
def figure_data(results_dirs, timers, config, best_for, runs, load):
    runs_of = folder_runs(results_dirs, runs)
    total = best_for_total(timers, config, best_for)
    if len(timers)==1:
        timer = next(iter(timers.values()))
        data = {d: load(d, timer, runs_of[d]) for d in runs_of}
        select = {d: load(d, 'total', runs_of[d]) for d in runs_of} if total else None
        return data, select, None
    d = results_dirs[0]
    data = {label: load(d, timer, runs_of[d]) for label, timer in timers.items()}
    select = {label: load(d, 'total', runs_of[d]) for label in timers} if total else None
    return data, select, timer_labels(timers)


''' The curves (parse_configs), timers (timer_specs) and data of a figure (see figure_data), the
    folders (or with several timers, the timers) without data left out with a message:
    (config, show_mpi, timers, data, select, labels) '''
def figure_inputs(results_dirs, configs, timer, runs, best_for):
    config, show_mpi = parse_configs(configs)
    # the runs of every folder, also to select the modules of 'modules' from all of them
    runs_of = folder_runs(results_dirs, runs)
    timers = timer_specs(timer, all_runs(runs_of))
    check_timers(timers, results_dirs, config)
    data, select, labels = figure_data(results_dirs, timers, config, best_for, runs_of, load)
    # a folder (or with several timers, a timer) without data is left out
    for d in [d for d, results in data.items() if not results]:
        if labels is None:
            print('[strong scaling] no data in', d)
        else:
            # a timer name that is not in the logs: the closest names that are
            names = timers[d] if isinstance(timers[d], list) else [timers[d]]
            hints = [h for name in names if isinstance(name, str) for h in close_timer_names(name, runs_of[results_dirs[0]])]
            print(f'[strong scaling] no data for timer {d}'
                  + (f" (did you mean: {', '.join(repr(h) for h in dict.fromkeys(hints))}?)" if hints else ''))
        del data[d]
        for other in (select, labels):
            if other is not None:
                other.pop(d, None)
    return config, show_mpi, timers, data, select, labels


#--------- Table ----------------------------------------------------------------------------

''' Cells of the efficiency table of a curve {nodes: time}: the strong scaling efficiency
    (own_efficiencies, relative to the smallest number of nodes of the curve), e.g. '87%' '''
def efficiency_cells(times):
    # a timer at 0 s has no finite speedup (see make_curve)
    speedups = {n: s for n, s in own_scaling(times).items() if np.isfinite(s) and s>0}
    return {n: f'{e:.0f}%' for n, e in (own_efficiencies(speedups) if speedups else {}).items()}


''' Table of curves: (columns, rows), one row per number of nodes, one column per curve.
    entries: {key: [(kind, values {nodes: value}, configs {nodes: config})]} (e.g. folder_curves
    of every folder), kind 'mpi', 'best' or a configuration; names: {key: name}, the name of the
    entry (folder or timer), or None for a single entry. cells_of(values) gives the cells of a
    curve as text, {nodes: text}; the configuration is added for the best curve when it is not
    MPI-only, e.g. '87% (16×7)', unless with_configs is False; '-' where a curve has no value. The columns are named after the
    curve (MPI-only, best, the configuration), preceded by the name of the entry if any (only the
    name if the entry has one curve); unit, if given, is added to every name, e.g. 'best [s]'. '''
def curves_table(entries, names, cells_of, unit=None, with_configs=True):
    columns, values = ['nodes'], []
    for key, curves in entries.items():
        name = names.get(key)
        for kind, curve_values, configs in curves:
            kind_name = {'mpi': 'MPI-only', 'best': 'best'}.get(kind) if isinstance(kind, str) else config_label(kind)
            column = kind_name if name is None else f'{name}, {kind_name}' if len(curves)>1 else name
            columns.append(column if unit is None else f'{column} [{unit}]')
            cells = cells_of(curve_values)
            for n in cells:
                if with_configs and kind=='best' and not is_mpi_only(configs[n]):
                    cells[n] += f' ({config_label(configs[n])})'
            values.append(cells)
    nodes = sorted({n for cells in values for n in cells})
    rows = [[str(n)] + [cells.get(n, '-') for cells in values] for n in nodes]
    return columns, rows


''' Names of the entries of a table (see curves_table): None for a single folder; the label of
    every timer (labels: {timer label: (label, color)}); or what differs between the folder
    names (compare_label, differences among all_dirs, by default the keys of data) '''
def entry_names(keys, labels=None, several=False, all_dirs=None):
    if labels is not None:
        return {k: labels[k][0] for k in keys}
    if not several:
        return {}
    differ, same = differing_fields(list(all_dirs if all_dirs is not None else keys))
    return {k: compare_label(k, differ) for k in keys}


''' Table of the curves of the figure at one resolution (curves_table): one column per curve
    (folder_curves of every entry of data, as in figure_curves), the cells given by
    cells_of(times {nodes: time}), by default the strong scaling efficiency (efficiency_cells).
    With several folders or timers, the columns are named after the folder (what differs
    between the folder names) or timer. '''
def table_rows(data, reso, config, show_mpi=True, select=None, labels=None, cells_of=efficiency_cells, unit=None,
               with_configs=True):
    def select_of(d):
        return None if select is None else select[d].get(reso)
    entries = {d: folder_curves(data[d][reso], config, show_mpi, select_of(d)) for d in data if reso in data[d]}
    entries = {d: curves for d, curves in entries.items() if curves}
    names = entry_names(list(data), labels, len(data)>1)
    return curves_table(entries, names, cells_of, unit, with_configs)


''' Tables of the strong scaling figures (see plot for the arguments), without drawing them:
    {reso: (columns, rows)} (table_rows), e.g. for tables.format_table '''
def table(results_dirs, configs='best', resos=None, timer='total', runs=None, best_for='total',
          with_configs=True):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config, show_mpi, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, runs, best_for)
    available = sorted({reso for results in data.values() for reso in results}, key=reso_key)
    tables = {}
    for reso in choose_resolutions(available, resos):
        columns, rows = table_rows(data, reso, config, show_mpi, select, labels, with_configs=with_configs)
        if rows:
            tables[reso] = (columns, rows)
    return tables


#--------- Figure ---------------------------------------------------------------------------

''' Figure and axes: a square speedup panel, and below it the efficiency panel if
    efficiency is set (else None), of the same width '''
def make_axes(efficiency):
    if not efficiency:
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        ax.set_box_aspect(1)
        return fig, ax, None
    fig = plt.figure(figsize=(4.5, 4.5*(1+EFFICIENCY_HEIGHT)+0.3))
    grid = fig.add_gridspec(2, 1, height_ratios=[1, EFFICIENCY_HEIGHT], hspace=0)
    ax = fig.add_subplot(grid[0])
    ax_eff = fig.add_subplot(grid[1], sharex=ax)
    # the aspect ratios follow the height ratios, so that both panels have the same width;
    # the panels are pushed together, the speedup to the bottom of its space, the efficiency to the top
    ax.set_box_aspect(1)
    ax_eff.set_box_aspect(EFFICIENCY_HEIGHT)
    ax.set_anchor('S')
    ax_eff.set_anchor('N')
    return fig, ax, ax_eff


''' Ideal scaling, S = n, over the plotted numbers of nodes (and 100% in the efficiency panel) '''
def draw_ideal(ax, ax_eff, nodes):
    ax.plot([min(nodes), max(nodes)], [min(nodes), max(nodes)], color=IDEAL_COLOR, lw=1.5, zorder=0)
    if ax_eff is not None:
        ax_eff.axhline(100, color=IDEAL_COLOR, lw=1.5, zorder=0)


''' Legends of the speedup panel: the curves (with the ideal line, under the title if any), and, if
    'configs' and the markers show the configurations (markers given), the configurations on the
    curves; ideal: with the ideal line in the legend of the curves. place: 'inside', in the corner
    where they cover the least data, or 'outside', right of the axes (style.arrange_legends; the
    axes must be final), or None, at the fixed positions locs inside the axes. Returns the legends. '''
def draw_legends(ax, legend_spec, curves, markers, core_configs, locs=('upper left', 'lower right'), ideal=True,
                 place=None):
    extra = [mlines.Line2D([], [], color=IDEAL_COLOR, lw=1.5, label='ideal')] if ideal else []
    legends = [ax.legend(handles=legend_spec['curves']+extra, title=legend_spec.get('title'), loc=locs[0],
                         fontsize=8, title_fontsize=8, labelspacing=0.4)]
    if legend_spec.get('configs') and markers is not None:
        ax.add_artist(legends[0])
        # the configurations that appear on the curves, MPI-only included
        shown = {config for curve in curves for config in curve['configs'].values()}
        groups = {cores: [c for c in group if c in shown] for cores, group in core_configs.items()
                  if any(c in shown for c in group)}
        legends.append(add_config_legend(ax, groups, markers, loc=locs[1]))
    if place is not None:
        arrange_legends(ax, legends, place)
    return legends


''' Axes: log2 nodes, log2 speedup labelled at every power of 2; the efficiency panel in
    % below, sharing the nodes axis (the speedup panel then has no node labels) '''
def finish_axes(ax, ax_eff, nodes, values, efficiencies, annotate=False):
    set_nodes_axis(ax, set(nodes))
    if annotate:
        # room on the right for the efficiencies
        ax.set_xlim(min(nodes)/1.4, max(nodes)*1.6)
    ax.set_yscale('log', base=2)
    ax.yaxis.set_major_locator(mticker.LogLocator(base=2, numticks=20))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}'))
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylim(min(min(values), min(nodes))/1.4, max(max(values), max(nodes))*1.4)
    ax.set_ylabel('strong scaling speedup')
    ax.grid(axis='y', which='major', alpha=0.3)
    if ax_eff is None:
        return
    ax.set_xlabel('')
    # the node ticks inside the speedup panel, without labels (those are on the efficiency panel)
    ax.tick_params(axis='x', which='both', direction='in', labelbottom=False)
    ax_eff.set_xlabel('number of nodes')
    # from just below the lowest efficiency to just above 100% (or the highest)
    low, high = min(efficiencies), max(100, max(efficiencies))
    margin = 0.1*(high-low) or 5
    ax_eff.set_ylim(low-margin, high+margin)
    ax_eff.yaxis.set_major_locator(mticker.MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    ax_eff.yaxis.set_minor_locator(mticker.NullLocator())
    ax_eff.set_ylabel('efficiency [%]')
    ax_eff.grid(axis='y', which='major', alpha=0.3)


#--------- One panel ----------------------------------------------------------------------------
# For figures of several panels (see doc/analysis/multiplots.md): draw the curves of one folder
# at one resolution in an axes, possibly several folders in the same axes, then finish_panel.

''' Draw the strong scaling curves of one benchmark results folder at one resolution in ax
    (times: config_times, e.g. load(results_dir)['1024']), and their efficiency in ax_eff if
    given. Returns the curves (for finish_panel).
    configs: the curves, see parse_configs: e.g. 'best', ['best', 'mpi'], 'all', 'mpi', '16x7' or
      (16, 7).
    color, label: one color (and label) for all curves, e.g. one per cluster, MPI-only dashed
      with best; None: the colors of the configurations (MPI-only black, best blue).
    markers: None, circles; 'config', the marker of every point shows its configuration (the
      markers of the configurations of times); or {config: marker}.
    reference: 'own' or 'common' (see plot). select: config_times choosing the best
    configuration (e.g. load(results_dir) of the total time when times are those of a timer). '''
def draw(ax, times, configs='best', ax_eff=None, color=None, label=None, markers=None,
         reference='own', select=None, values_of=speedups_of):
    config, show_mpi = parse_configs(configs)
    entries = folder_curves(times, config, show_mpi, select)
    ref_curve = None if reference=='own' else reference_curve(times)
    if markers=='config':
        markers = results_styles([list(times)])[0]
    curves = entry_curves(entries, config, values_of, ref_curve, config_colors([list(times)]), color, label)
    draw_curves(ax, ax_eff, curves, markers)
    return curves


''' Ideal scaling and axes of a panel (see finish_axes) after draw, from all curves drawn in it
    (the lists returned by draw, joined); annotate: the efficiency at the largest number of
    nodes next to every curve '''
def finish_panel(ax, curves, ax_eff=None, annotate=False):
    curves = [curve for curve in curves if curve['speedups']]
    nodes = [n for curve in curves for n in curve['speedups']]
    values = [s for curve in curves for s in curve['speedups'].values()]
    efficiencies = [e for curve in curves for e in own_efficiencies(curve['speedups']).values()]
    if annotate:
        annotate_efficiencies(ax, curves)
    draw_ideal(ax, ax_eff, nodes)
    finish_axes(ax, ax_eff, nodes, values, efficiencies, annotate)


''' Strong scaling figures of one or more benchmark results folders, one per resolution (resos:
    list, ['all'] for all resolutions, None for the default one, see
    results.choose_resolutions), written to outdir. Returns the file names.
    results_dirs: a folder, or a list of folders (a comparison, one color per folder).
    configs: the curves of every folder, see parse_configs: e.g. 'best', ['best', 'mpi'], 'all',
      'mpi', '16x7' or (16, 7), or several configurations, e.g. ['4x28', '28x4', 'mpi'].
    reference: 'own', every curve relative to its own smallest number of nodes, or 'common',
      all relative to MPI-only of the first folder on its smallest number of nodes (to its
      fastest configuration if it has no MPI-only run).
    efficiency: efficiency panel below the speedup panel, every curve relative to its own
      smallest number of nodes (own_efficiencies), whatever the reference.
    annotate: that efficiency at the largest number of nodes next to every curve.
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: a timer, or a list of timers (one folder only, not with all: one curve per timer,
      colors of the time per module figure).
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for every timer.
    table: 'markdown', 'latex' or 'csv': also write the table of the figure next to it (see
      table_rows), None: no table; table_configs: with the configurations of the best curve.
    legend: 'inside', the legends inside the axes, in the corner where they cover the least data,
      'outside', right of the axes, or 'none', no legend.
    All other combinations are allowed, even those that make little sense.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise
    the logs are read (one folder only). '''
def plot(results_dirs, configs='best', resos=None, outdir='.', timer='total', runs=None,
         reference='own', efficiency=True, annotate=False, markers='config',
         best_for='total', table=None, table_configs=True, legend='inside'):
    if isinstance(results_dirs, str):
        results_dirs = [results_dirs]
    config, show_mpi, timers, data, select, labels = figure_inputs(results_dirs, configs, timer, runs, best_for)
    if not data:
        return []
    compare = len(data)>1 and labels is None
    results_dir = results_dirs[0]

    # markers and colors of the configurations, from all configurations of all folders; with
    # too many configurations for the marker shapes (e.g. several clusters), from those on the
    # curves only, or else with circles
    all_configs = [list(times) for results in data.values() for times in results.values()]
    colors = config_colors(all_configs)
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, t, configs in folder_curves(times, config, show_mpi) for c in configs.values()}
             for results in data.values() for times in results.values()])
        if style_markers is None and markers=='config':
            print('[strong scaling] drawn with circles')
            markers = 'circle'
    point_markers = style_markers if markers=='config' else None
    kind = figure_kind(config, compare, show_mpi, reference) + best_for_suffix(timers, config, best_for)

    available = sorted({reso for results in data.values() for reso in results}, key=reso_key)
    fig_names = []
    for reso in choose_resolutions(available, resos):
        if reso not in available:
            print(f'[strong scaling] no data for resolution {reso}, available: {" ".join(available)}')
            continue
        curves, legend_spec = figure_curves(data, reso, config, reference, show_mpi, colors, point_markers,
                                            select=select, labels=labels)
        if not curves:
            continue
        legend_spec['title'] = legend_spec.get('title') or best_for_title(timers, config, best_for)
        fig, ax, ax_eff = make_axes(efficiency)
        nodes, values, efficiencies = draw_curves(ax, ax_eff, curves, point_markers)
        if annotate:
            annotate_efficiencies(ax, curves)
        draw_ideal(ax, ax_eff, nodes)
        finish_axes(ax, ax_eff, nodes, values, efficiencies, annotate)
        legends = draw_legends(ax, legend_spec, curves, point_markers, core_configs, place=legend)
        if compare:
            ax.set_title(compare_title(list(data), reso, config, timer_title(timers)))
            fig_name = compare_figure_name(list(data), kind, reso, timer_title(timers), outdir)
        else:
            # the configurations are in the legend; several timers too, not in the title
            ax.set_title(results_title(results_dir, reso, timer_title(timers)))
            fig_name = figure_name(results_dir, kind, reso, timers_name(timers), outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
        if table is not None:
            write_table(*table_rows(data, reso, config, show_mpi, select, labels, with_configs=table_configs),
                        table, fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (one or more), -r/--resolutions, -o/--outdir and -t/--timer, shared by the
    # figures of the benchmark results
    add_results_arguments(parser, several=True, several_timers=True)
    parser.add_argument('--configs', nargs='+', default='best', help=CONFIGS_HELP)
    parser.add_argument('--reference', choices=['own', 'common'], default='own',
                        help='own: every curve relative to its own smallest number of nodes (default); '
                             'common: all relative to MPI-only of the first folder')
    parser.add_argument('--no-efficiency', action='store_true', help='no efficiency panel')
    parser.add_argument('--annotate', action='store_true',
                        help='write the efficiency at the largest number of nodes next to every curve')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    parser.add_argument('--best-for', choices=['total', 'timer'], default='total', help=BEST_FOR_HELP)
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    add_table_argument(parser)
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, timer_arguments(args),
                         reference=args.reference,
                         efficiency=not args.no_efficiency, annotate=args.annotate,
                         markers=args.markers, best_for=args.best_for, table=args.table,
                         table_configs=not args.no_table_configs, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
