'''
Evolution of the performance over code versions, on one cluster and setup: the versions on the
horizontal axis (in the order given), one line per number of nodes, one figure per resolution.
Top panel: the execution time (a light grey guideline at the time of the first version of every
line); bottom panel: the speedup with respect to the first version, t_first / t (not drawn for
the numbers of nodes the first version was not run on).

--configs chooses the curves of every number of nodes:
  best (default): the fastest configuration of every version (MPI-only included; for a version
                  without OpenMP runs, MPI-only), the marker showing which configuration it is;
                  and MPI-only, dashed (unless --no-mpi). MPI-only shows the gain from the code
                  alone, best the gain a user sees when choosing the fastest configuration.
  mpi, or e.g. 16x7: that configuration only.
(all is refused: one line per number of nodes.)

The versions are labelled by their tag (the RAMSES version in the logs, e.g. SPACE-v1.0) if the
logs have one, otherwise by the version of the archive folder holding them (RAMSES_bench_<version>),
otherwise by the branch, date and commit of the folder name; --labels gives other labels. -t gives one timer instead of the total time (a module or a sum of timers 'label=a+b',
see doc/analysis/timers.md); with best, the configuration is the fastest for the total time
(--best-for total, default) or for the timer (--best-for timer). --markers config (default) gives
every point the marker of its MPI×OMP configuration, MPI-only a cross; --markers circle simple
circles. The legends are right of the axes.

Only the runs filling the whole node are used. Repeats more than 15% slower than the fastest one
are left out (gather/timings.py, remove_outliers). Nothing checks that the folders are of the same
cluster and setup (a warning is printed otherwise).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: version_evolution.plot([results_dir1, results_dir2, ...], ...).

Examples (from any folder):
    python analysis/version_evolution.py <results folder 1> <results folder 2> <results folder 3>
    python analysis/version_evolution.py <folders> --configs mpi --labels 2024 2025 2026
'''

import os
import re
import sys
from collections import Counter

import matplotlib
import matplotlib.colors as mcolors
import matplotlib.lines as mlines
from matplotlib import pyplot as plt

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import parse_results_dir, choose_resolutions, add_results_arguments  # noqa: E402
from timings import timer_specs  # noqa: E402
from style import (results_styles, add_config_legend, plot_config_markers, save_figure,  # noqa: E402
                   set_log_speedup_ticks, pad_limits, arrange_legends, LEGEND_PLACES, LEGEND_HELP)
# the curves are chosen, labelled and named as in the strong scaling figure
from strong_scaling import (load, parse_config, folder_curves, compare_title, compare_figure_name,  # noqa: E402
                            figure_kind, config_name, best_for_total, best_for_suffix, best_for_title,
                            timer_title, timers_name, folder_runs, CIRCLE_SIZE, MPI_MARKER_SCALE, BEST_FOR_HELP)

# colors of the numbers of nodes (log scale), as in the old EuroHPC dashboard
NODES_CMAP = 'managua'
# managua exists only since matplotlib 3.10: for older versions, the same colormap from 17 of its colors
if NODES_CMAP not in matplotlib.colormaps:
    matplotlib.colormaps.register(mcolors.LinearSegmentedColormap.from_list(NODES_CMAP, [
        '#ffcf67', '#ebb05d', '#d89353', '#c5794a', '#b16243', '#9a4c3d', '#813939', '#692c3b', '#572948',
        '#4e3361', '#4c4680', '#505d9c', '#5775b4', '#618fc7', '#6baada', '#76c7ec', '#81e7ff']))
# line at speedup 1, the first version
REFERENCE_STYLE = {'color': 'lightgrey', 'linewidth': 1.5}
# height of the speedup panel relative to the time panel
SPEEDUP_HEIGHT = 0.7
GUIDE_STYLE = dict(color='lightgrey', lw=0.8)


ARCHIVE_PREFIX = 'RAMSES_bench_'


''' Label of a version: its tag (the most frequent 'RAMSES version' of the logs, written by the
    launcher from git describe) if it has one; otherwise the version of the archive folder
    holding it (RAMSES_bench_<version>); otherwise branch, date and commit of the folder name, one
    per line '''
def version_label(results_dir, runs):
    versions = Counter(run['meta'].get('RAMSES version') for run in runs)
    versions.pop(None, None)
    if versions:
        version = versions.most_common(1)[0][0].rstrip('+')
        # without a tag, git describe gives the commit only
        if not re.fullmatch(r'[0-9a-f]{7,}', version):
            return version
    # folder of a version in the archive: RAMSES_bench_<version>
    parent = os.path.basename(os.path.dirname(os.path.abspath(results_dir)))
    if parent.startswith(ARCHIVE_PREFIX):
        return parent[len(ARCHIVE_PREFIX):]
    info = parse_results_dir(results_dir)
    return f'{info["branch"]}\n{info["date"]}\n{info["commit"]}'


''' Curves of one version at one resolution (times: config_times; select: those choosing the
    best configuration, see strong_scaling.folder_curves): {kind: {nodes: (time, config)}}, kind
    'best', 'mpi' or the configuration. The best curve of a version without OpenMP runs is
    MPI-only. '''
def version_curves(times, config, show_mpi, select=None):
    curves = {kind: {n: (t, configs[n]) for n, t in curve.items()}
              for kind, curve, configs in folder_curves(times, config, show_mpi, select)}
    if config=='best' and 'best' not in curves and 'mpi' in curves:
        curves['best'] = curves['mpi']
        if not show_mpi:
            del curves['mpi']
    return curves


''' Lines of the figure at one resolution: {(nodes, kind): [(version index, time, config)]},
    data: [{reso: config_times}] in the order of the versions, select: the same choosing the
    best configuration, or None '''
def evolution_lines(data, select, reso, config, show_mpi):
    lines = {}
    for i, times in enumerate(data):
        if reso not in times:
            continue
        curves = version_curves(times[reso], config, show_mpi, None if select is None else select[i].get(reso))
        for kind, curve in curves.items():
            for n, (t, c) in curve.items():
                lines.setdefault((n, kind), []).append((i, t, c))
    return lines


''' Draw the lines: time in ax, speedup with respect to the first version in ax_s. Solid for the
    chosen curve, dashed with smaller markers for MPI-only drawn for comparison; in ax, a light
    grey guideline at the time of the first version of every solid line. A line without the first
    version (e.g. a number of nodes run in later versions only) has no speedup and no guideline.
    Returns the plotted times and speedups. '''
def draw(ax, ax_s, lines, config, colors, markers):
    times, speedups = [], []
    for (n, kind), points in sorted(lines.items(), key=lambda item: (item[0][0], item[0][1]!='mpi')):
        compared = kind=='mpi' and config=='best'
        style = {'lw': 1.2, 'ls': '--'} if compared else {'lw': 1.5}
        xs = [i for i, t, c in points]
        ts = [t for i, t, c in points]
        has_first = xs[0]==0
        ss = [ts[0]/t for t in ts] if has_first else []
        if has_first and not compared:
            # guideline at the time of the first version, to read the gain in the time panel
            ax.hlines(ts[0], xs[0], xs[0]+1000, zorder=0, **GUIDE_STYLE)
        for axis, values in [(ax, ts), (ax_s, ss)] if has_first else [(ax, ts)]:
            axis.plot(xs, values, color=colors[n], **style)
            if markers is not None:
                plot_config_markers(axis, xs, values, [c for i, t, c in points], markers, colors[n],
                                    MPI_MARKER_SCALE if compared else 1.)
            else:
                axis.plot(xs, values, ls='', marker='o', markeredgewidth=0, alpha=0.8, color=colors[n],
                          markersize=CIRCLE_SIZE*(MPI_MARKER_SCALE if compared else 1.))
        times += ts
        speedups += ss
    return times, speedups


''' Legends of the time panel: the numbers of nodes, the line styles (if MPI-only is drawn for
    comparison), the configurations (if the markers show them), placed by style.arrange_legends:
    place 'inside', in the corner where they cover the least data, or 'outside', right of the
    axes, one below the other (the axes must be final). Returns the legends. '''
def add_legends(ax, colors, lines, config, markers, core_configs, place='outside'):
    style = dict(fontsize=8, title_fontsize=8, labelspacing=0.4)
    legends = [ax.legend(handles=[mlines.Line2D([], [], color=colors[n], label=str(n)) for n in sorted(colors)],
                         title='nodes', **style)]
    if config=='best' and any(kind=='mpi' for n, kind in lines):
        ax.add_artist(legends[-1])
        legends.append(ax.legend(handles=[mlines.Line2D([], [], color='grey', lw=1.5, label='best configuration'),
                                          mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='MPI-only')],
                                 **style))
    if markers is not None and config=='best':
        shown = {c for points in lines.values() for i, t, c in points}
        groups = {cores: [c for c in group if c in shown] for cores, group in core_configs.items()
                  if any(c in shown for c in group)}
        ax.add_artist(legends[-1])
        legends.append(add_config_legend(ax, groups, markers))
    arrange_legends(ax, legends, place)
    return legends


''' Axes: the versions on the shared horizontal axis, log time above, log speedup below '''
def finish_axes(ax, ax_s, labels, times, speedups, ylabel_speedup):
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_xlim(-0.4, len(labels)-0.6)
    ax.tick_params(axis='x', labelbottom=False)
    ax_s.tick_params(axis='x', labelbottom=True)
    ax.set_yscale('log')
    ax.set_ylim(pad_limits(ax.yaxis, min(times), max(times)))
    set_log_speedup_ticks(ax)
    ax.set_ylabel('time [s]')
    ax_s.axhline(1., zorder=0, **REFERENCE_STYLE)
    ax_s.set_yscale('log')
    ax_s.set_ylim(pad_limits(ax_s.yaxis, min(min(speedups), 0.95), max(max(speedups), 1.05)))
    set_log_speedup_ticks(ax_s)
    ax_s.set_ylabel(ylabel_speedup)
    ax_s.grid(axis='y', which='major', alpha=0.3)


''' Evolution figures, one per resolution (resos: list, ['all'] for all resolutions, None for the
    default one, see results.choose_resolutions), written to outdir. Returns the file names.
    results_dirs: the folders of the versions, in the order of the horizontal axis.
    configs: 'best', 'mpi' or a configuration, e.g. '16x7' or (16, 7).
    show_mpi: with best, also draw MPI-only (dashed).
    labels: the labels of the versions, None for their tag, archive or folder name (version_label).
    markers: 'config', the marker of every point shows its configuration, or 'circle', simple
      circles.
    timer: one timer, see timings.timer_specs.
    best_for: with best and a timer, 'total', the configuration fastest for the total time, or
      'timer', the configuration fastest for the timer.
    legend: 'outside', the legends right of the time panel, or 'inside', inside it, in the corner
      where they cover the least data (the lines of the numbers of nodes usually fill the panel), or
      'none', no legend.
    runs: not used (several folders: the logs are always read), for the same call as the other
    figures. '''
def plot(results_dirs, configs='best', resos=None, outdir='.', timer='total', runs=None,
         show_mpi=True, labels=None, markers='config', best_for='total', legend='outside'):
    results_dirs = list(dict.fromkeys(results_dirs))
    if len(results_dirs)<2:
        raise ValueError('give the folders of at least two versions')
    if labels is not None and len(labels)!=len(results_dirs):
        raise ValueError(f'{len(labels)} labels for {len(results_dirs)} folders')
    config = parse_config(configs) if isinstance(configs, str) else tuple(configs)
    if config=='all':
        raise ValueError('configuration all: one line per number of nodes, use best, mpi or MPIxOMP, e.g. 16x7')
    timers = timer_specs(timer)
    if len(timers)>1:
        raise ValueError('several timers: give one timer (it can be a sum of timers, label=a+b)')
    spec = next(iter(timers.values()))
    for field in ['cluster', 'setup']:
        values = {parse_results_dir(d)[field] for d in results_dirs}
        if len(values)>1:
            print(f'[version evolution] warning: the folders have different {field}s: {" ".join(sorted(values))}')

    runs_of = folder_runs(results_dirs)
    data = [load(d, spec, runs_of[d]) for d in results_dirs]
    select = [load(d, 'total', runs_of[d]) for d in results_dirs] if best_for_total(timers, config, best_for) else None
    labels = labels or [version_label(d, runs_of[d]) for d in results_dirs]

    # markers of the configurations, from all configurations of all versions; with too many
    # configurations for the marker shapes, from those on the curves only, or circles
    all_configs = [list(times) for results in data for times in results.values()]
    style_markers, core_configs, _ = results_styles(all_configs)
    if style_markers is None:
        style_markers, core_configs, _ = results_styles(
            [{c for kind, t, configs in folder_curves(times, config, show_mpi) for c in configs.values()}
             for results in data for times in results.values()])
        if style_markers is None and markers=='config':
            print('[version evolution] drawn with circles')
    point_markers = style_markers if markers=='config' else None
    kind = figure_kind(config, False, show_mpi, 'own', prefix='evolution') + best_for_suffix(timers, config, best_for)

    available = sorted({reso for results in data for reso in results},
                       key=lambda r: (not r.isdigit(), int(r) if r.isdigit() else r))
    fig_names = []
    for reso in choose_resolutions(available, resos):
        lines = evolution_lines(data, select, reso, config, show_mpi)
        if not lines:
            print(f'[version evolution] no {config_name(config)} runs at resolution {reso}')
            continue
        nodes = sorted({n for n, k in lines})
        cmap = plt.get_cmap(NODES_CMAP)
        norm = mcolors.LogNorm(vmin=min(nodes), vmax=max(max(nodes), 2*min(nodes)))
        colors = {n: cmap(norm(n)) for n in nodes}
        fig, (ax, ax_s) = plt.subplots(2, 1, sharex=True, figsize=(4.5+0.35*len(results_dirs), 4*(1+SPEEDUP_HEIGHT)+0.6),
                                       gridspec_kw={'height_ratios': [1, SPEEDUP_HEIGHT], 'hspace': 0.05})
        times, speedups = draw(ax, ax_s, lines, config, colors, point_markers)
        finish_axes(ax, ax_s, labels, times, speedups, 'speedup w.r.t. first version')
        legends = add_legends(ax, colors, lines, config, point_markers, core_configs, legend)
        title = best_for_title(timers, config, best_for)
        ax.set_title(compare_title(results_dirs, reso, config, timer_title(timers))
                     + (f'\n{title}' if title else ''), fontsize=10)
        fig_name = compare_figure_name(results_dirs, kind, reso, timers_name(timers), outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir (the versions, in order), -r/--resolutions, -o/--outdir and -t/--timer, shared by
    # the figures of the benchmark results
    add_results_arguments(parser, several=True)
    parser.add_argument('--configs', default='best',
                        help='curves: best (default), mpi or a configuration MPIxOMP, e.g. 16x7')
    parser.add_argument('--no-mpi', action='store_true', help='best: do not draw MPI-only')
    parser.add_argument('--labels', nargs='+', default=None,
                        help='labels of the versions, one per folder (default: the tag in the logs, '
                             'the version of the archive folder RAMSES_bench_<version>, or branch, '
                             'date and commit of the folder name)')
    parser.add_argument('--markers', choices=['config', 'circle'], default='config',
                        help='config: the marker shows the MPI×OMP configuration of every point (default); '
                             'circle: simple circles')
    parser.add_argument('--best-for', choices=['total', 'timer'], default='total', help=BEST_FOR_HELP)
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='outside',
                        help='outside: the legends right of the time panel (default); inside: inside it, in '
                             'the corner where they cover the least data; none: no legend')
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, args.timer,
                         show_mpi=not args.no_mpi, labels=args.labels, markers=args.markers,
                         best_for=args.best_for, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
