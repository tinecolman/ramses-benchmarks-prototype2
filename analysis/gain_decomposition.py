'''
Contribution of every module of the code to the gain of the fastest hybrid MPI×OMP
configuration with respect to MPI-only, as a function of the number of nodes, for one
set of benchmark results (code version × cluster × setup), one figure per resolution.

The contribution of a module is the time it saves, t_MPI,m - t_hybrid,m, in percent of
the MPI-only total time, so that the contributions add up to the net gain
1 - t_hybrid/t_MPI (black marker, its shape showing the configuration). The gains are
stacked upwards and the losses downwards from zero. The axis on the right gives the
speedup S = t_MPI/t_hybrid corresponding to a net gain.

The modules, their timers and colors are those of timer_breakdown.py (gather/timer_modules.md). With -t,
the given timers are shown instead (other groupings of the timers, or a subset), and 'other' is
the rest of the total time, so that the contributions still add up to the net gain.
--configs 4x28 decomposes the gain of that configuration instead of the fastest one (on the
numbers of nodes where it has runs).
Only the runs filling the whole node are used. Repeats more than 15% slower than the
fastest one are left out (gather/timings.py, remove_outliers), see timer_breakdown.py.

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: gain_decomposition.plot(results_dir, ...).

Examples (from any folder):
    python analysis/gain_decomposition.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python analysis/gain_decomposition.py <results folder> -r all --exclude-threads 64 128 -o figures
    python analysis/gain_decomposition.py <results folder> -t 'gravity=poisson - phi multigrid+poisson - rho' \
        'particles=particles - update+particles - book keeping'

Ported from visu/omp_gain_decomposition.py (one panel of it).
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, parse_results_dir, choose_resolutions, results_title,  # noqa: E402
                     figure_name, add_results_arguments, timer_arguments)
from timings import config_times, timer_specs, Other, select_modules, order_modules  # noqa: E402
from style import (assign_config_markers, results_styles, add_config_legend, marker_size, save_figure, config_label,  # noqa: E402
                   place_legends_inside, hide_legends, LEGEND_PLACES, LEGEND_HELP)
from openmp_speedup import config_speedups  # noqa: E402
from strong_scaling import parse_config  # noqa: E402
import timer_breakdown  # noqa: E402
from timer_breakdown import module_names, best_hybrid_configs, STYLE  # noqa: E402

# speedups marked on the axis on the right, a loss written as ÷ and a gain as ×
SPEEDUP_TICKS = [1/2., 1/1.5, 1/1.2, 1., 1.2, 1.5, 2., 3., 5.]


''' Fastest hybrid configuration on every number of nodes with an MPI-only run (out
    of those with a number of threads not in excluded_threads), or the given configuration
    (config, e.g. (4, 28)) instead of the fastest one, and the contribution of
    every module to its gain, in percent of the MPI-only total time, from
    timer_breakdown.config_module_times. Returns the numbers of nodes, the
    configurations, the net gains and {name: list of contributions}. '''
def decompose(times, excluded_threads=(), config='best'):
    mpi = next((values for c, values in times.items() if c[1]==0), {})
    if config=='best':
        best = best_hybrid_configs(times, excluded_threads)
    else:
        best = {n: config for n in times.get(config, {})}
    names = module_names(times)
    nodes = [n for n in sorted(mpi) if n in best]
    configs = [best[n] for n in nodes]
    net = [100.*(mpi[n]['total']-times[best[n]][n]['total'])/mpi[n]['total'] for n in nodes]
    gains = {name: [100.*(mpi[n][name]-times[best[n]][n][name])/mpi[n]['total'] for n in nodes]
             for name in names}
    return nodes, configs, net, gains


''' Times of the given timers ({label: timer}, timings.timer_specs) at one resolution, in the
    format of timer_breakdown.config_module_times: {config: {nodes: {label: time, 'other': time,
    'total': time}}}. 'other' is the rest of the total time (unless a timer is already Other), so
    that the timers add up to the total. '''
def config_timer_times(runs, reso, timers):
    total = config_times(runs, reso)
    values = {label: config_times(runs, reso, timer) for label, timer in timers.items() if timer!='total'}
    add_other = not any(isinstance(timer, Other) for timer in timers.values())
    times = {}
    for config, nodes_times in total.items():
        for nnodes, t in nodes_times.items():
            point = {label: values[label].get(config, {}).get(nnodes, 0.) for label in values}
            if add_other:
                point['other'] = t-sum(point.values())
            point['total'] = t
            times.setdefault(config, {})[nnodes] = point
    return times


''' Gain decomposition of all resolutions of the benchmark results: {reso: decompose(...)}
    (resolutions without MPI-only and hybrid runs on the same number of nodes are left out).
    timers: None for the modules (timer_breakdown.py: the modules given, or those selected from the
    runs if modules is None), or {label: timer} (timings.timer_specs), with 'other' the rest of the
    total time.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def load(results_dir, runs=None, excluded_threads=(), timers=None, config='best', modules=None):
    results = {}
    if timers is None:
        loaded = timer_breakdown.load(results_dir, runs, modules)
    else:
        data = runs if runs is not None else load_results(results_dir)
        loaded = {reso: config_timer_times(data, reso, timers) for reso in resolutions(data)}
    for reso, times in loaded.items():
        if len(times)==0:
            continue
        result = decompose(times, excluded_threads, config)
        if len(result[0])>0:
            results[reso] = result
        else:
            which = 'hybrid' if config=='best' else config_label(config)
            print(f'[gain decomposition] no MPI-only and {which} runs to compare at resolution {reso}')
    return results


''' Draw the contributions of the modules as stacked bars in ax, at log2 of the number
    of nodes (so that panels of several benchmark results can share the x-axis), and the net gain
    with the marker of its configuration (markers from style.assign_config_markers).
    The x-axis spans all_nodes if given, otherwise the numbers of nodes of the data.
    Returns the lowest and highest end of the bars. '''
def draw(ax, nodes, configs, net, gains, colors, markers, all_nodes=None, tick_size=7.5):
    ax.axhline(0., color='#333333', lw=0.8, zorder=1)
    xpos = np.log2(nodes)
    up = np.zeros(len(nodes))
    down = np.zeros(len(nodes))
    for name, values in gains.items():
        gain = np.array(values)
        pos = np.where(gain>0., gain, 0.)
        neg = np.where(gain<0., gain, 0.)
        ax.bar(xpos, pos, bottom=up, color=colors[name], width=0.7, edgecolor='white', lw=0.5, zorder=2)
        ax.bar(xpos, neg, bottom=down, color=colors[name], width=0.7, edgecolor='white', lw=0.5, zorder=2)
        up += pos
        down += neg
    # white edge, to be visible on the dark bars
    for x, value, config in zip(xpos, net, configs):
        ax.plot(x, value, marker=markers[config], color='black', mec='white', mew=0.6,
                ms=marker_size(markers[config], 0.9), zorder=4)
    finish_axes(ax, all_nodes if all_nodes is not None else nodes, tick_size)
    return down.min(), up.max()


''' Grid and x-axis of a panel, also for a panel without data '''
def finish_axes(ax, all_nodes, tick_size=7.5):
    ax.grid(False)
    ax.grid(axis='y', which='major', color='#e6e6e6', lw=0.6, zorder=0)
    ax.set_xticks(np.log2(all_nodes), labels=[str(n) for n in all_nodes], fontsize=tick_size)
    ax.tick_params(axis='y', labelsize=tick_size)
    ax.set_xlim(np.log2(all_nodes[0])-0.6, np.log2(all_nodes[-1])+0.6)


''' Loss as ÷1.5 and gain as ×1.5 '''
def ratio_label(value, pos=None):
    if np.isclose(value, 1.):
        return '1'
    return f'×{value:g}' if value>1. else f'÷{1./value:.3g}'


''' Range of the gain axis ax from the lowest and highest end of the bars, labelled in
    %, and the speedup axis on the right of right_ax (ax itself by default), with the
    same range. Returns the speedup axis. '''
def set_gain_axes(ax, low, high, right_ax=None, tick_size=7.5):
    span = high-low
    ax.set_ylim(low-0.05*span, high+0.08*span)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}%'))
    # speedup S corresponding to a net gain g = 1-1/S
    gain_low, gain_high = ax.get_ylim()
    right = (ax if right_ax is None else right_ax).twinx()
    right.set_ylim(gain_low, gain_high)
    ticks = [speedup for speedup in SPEEDUP_TICKS if gain_low<=100.*(1.-1./speedup)<=gain_high]
    right.set_yticks([100.*(1.-1./speedup) for speedup in ticks],
                     labels=[ratio_label(speedup) for speedup in ticks], fontsize=tick_size)
    right.tick_params(axis='y', colors='#555555')
    right.grid(False)
    right.spines['right'].set_visible(True)
    right.spines['top'].set_visible(False)
    return right


''' Gain decomposition figures of the benchmark results, one per resolution (resos: list, ['all'] for
    all of the benchmark results, None for the default one, see results.choose_resolutions), written to
    outdir. The configurations with a number of threads in excluded_threads are left
    out. timer: None (or 'total', 'modules') for the modules, otherwise the timers to show (see
    timings.timer_specs), with 'other' the rest of the total time. modules: the modules to show
    (list), None for those selected from the runs (timings.select_modules).
    configs: 'best', the fastest hybrid configuration on every number of nodes, or one
      configuration, e.g. '4x28' or (4, 28) (excluded_threads then plays no role).
    legend: 'inside', the legends inside the axes, where they cover the fewest bars, 'outside',
    right of the axes, or 'none', no legend.
    Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, resos=None, outdir='.', runs=None, excluded_threads=(), timer=None, legend='inside',
         configs='best', modules=None):
    config = parse_config(configs) if isinstance(configs, str) else tuple(configs)
    if config=='all' or config=='mpi' or (config!='best' and config[1]==0):
        raise ValueError('configuration: best or one hybrid configuration MPIxOMP, e.g. 4x28 '
                         '(MPI-only is the reference)')
    texts = [] if timer is None else ([timer] if isinstance(timer, str) else list(timer))
    texts = [text for text in texts if text not in ('total', 'modules')] if not isinstance(timer, dict) else timer
    runs = runs if runs is not None else load_results(results_dir)
    timers = timer_specs(texts, runs) if len(texts)>0 else None
    modules = order_modules(modules) if modules is not None else select_modules(runs)
    results = load(results_dir, runs, excluded_threads, timers, config, modules)
    if len(results)==0:
        print('[gain decomposition] no data in', results_dir)
        return []
    if timers is None:
        labels, colors = timer_breakdown.module_labels_colors(modules)
    else:
        from strong_scaling import timer_labels
        styles = timer_labels(timers)
        labels = {label: styles[label][0] for label in timers}
        colors = {label: styles[label][1] for label in timers}
        labels['other'], colors['other'] = 'other', timer_breakdown.OTHER_COLOR
    # the same marker for a configuration in the figures of all resolutions, and as in the OpenMP
    # speedup figure: from all hybrid configurations compared with MPI-only (openmp_speedup.py); with
    # too many configurations for the marker shapes, from the best configurations only
    markers, core_configs, _ = results_styles(
        [list(config_speedups(config_times(runs, reso))) for reso in resolutions(runs)])
    if markers is None:
        markers, core_configs = assign_config_markers([result[1] for result in results.values()])
    if markers is None:
        return []

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[gain decomposition] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        nodes, configs, net, gains = results[reso]
        with plt.rc_context(STYLE):
            fig, ax = plt.subplots(figsize=(5., 3.5))
            low, high = draw(ax, nodes, configs, net, gains, colors, markers)
            right = set_gain_axes(ax, low, high)
            right.set_ylabel('total speedup', color='#555555')
            ax.set_xlabel('number of nodes')
            ax.set_ylabel('gain w.r.t. MPI-only\n[% of MPI-only time]')
            ax.set_title(results_title(results_dir, reso, extra=None if config=='best' else config_label(config)))
            # legends: the modules (top of the stack first), and the configurations of the markers;
            # inside the axes where they cover the fewest bars, or right of the axes
            handles = [mpatches.Patch(color=colors[name], label=labels[name]) for name in list(gains)[::-1]]
            shown = set(configs)
            groups = {cores: [c for c in group if c in shown] for cores, group in core_configs.items()
                      if any(c in shown for c in group)}
            if legend=='none':
                legends = []
            elif legend=='inside':
                legends = [ax.legend(handles=handles, fontsize=8)]
                ax.add_artist(legends[0])
                legends.append(add_config_legend(ax, groups, markers))
                place_legends_inside(ax, legends)
            else:
                legends = [fig.legend(handles=handles, frameon=False, fontsize=8, loc='upper left',
                                      bbox_to_anchor=(1.02, 0.9))]
                legends.append(add_config_legend(fig, groups, markers, loc='lower left', frameon=False,
                                                 bbox_to_anchor=(1.02, 0.1)))
            kind = 'gain_decomposition' + ('' if config=='best' else f'_{config[0]}x{config[1]}')
            fig_name = figure_name(results_dir, kind, reso,
                                   'total' if timers is None else '+'.join(timers), outdir)
            save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir, shared by the figures of the benchmark results
    # and -t/--timer: the timers to show instead of the modules
    add_results_arguments(parser, several_timers=True)
    parser.add_argument('--exclude-threads', nargs='+', type=int, default=[],
                        help='numbers of OpenMP threads to leave out, e.g. 64 128')
    parser.add_argument('--configs', default='best',
                        help='best: the fastest hybrid configuration on every number of nodes (default); '
                             'or one configuration MPIxOMP, e.g. 4x28')
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.resolutions, args.outdir, excluded_threads=args.exclude_threads,
                         timer=timer_arguments(args), legend=args.legend, configs=args.configs)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
