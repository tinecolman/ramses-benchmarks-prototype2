'''
Share of the total time spent in every module of the code as a function of the number
of nodes, as stacked areas, for one set of benchmark results (code version × cluster × setup), one figure per
resolution.

--configs mpi  : the MPI-only runs.
--configs best : the fastest hybrid configuration on every number of nodes, written
                 above the figure.

The modules shown depend on the setup (SETUP_MODULES), all other timers are summed
into 'other'. Some timers are summed into one module first (TIMER_GROUPS), and every
module has the same color in all figures (MODULE_COLORS). These definitions are shared
by the other module figures (module_speedup.py, gain_decomposition.py).

The timers are averaged over the MPI processes (second column of the timer block of
the log). Only the runs filling the whole node are used. Repeats whose total time is
more than 15% slower than the fastest one are left out, of both the total time and the
timers (gather/timings.py, remove_outliers), and the timers of the other repeats are
averaged. Runs without timer block (single MPI process) are left out.

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: timer_breakdown.plot(results_dir, configs='best', ...).

Examples (from any folder):
    python openmp/timer_breakdown.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/timer_breakdown.py <results folder> -r all --configs best -o figures

Ported from visu/mpi_module_share.py -l single (data and module definitions from
visu/openmp_timer_breakdown.py and visu/openmp_module_analysis.py).
'''

import os
import sys
from collections import defaultdict

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, parse_results_dir, resolutions, choose_resolutions, results_title,  # noqa: E402
                  figure_name, add_results_arguments)
from timings import select_full_node_runs, remove_outliers, run_label  # noqa: E402
from style import save_figure  # noqa: E402

# Timers summed into one module, as {timer: module}
TIMER_GROUPS = {
    # ghost zones exchanged between the MPI processes
    'hydro - rev ghostzones': 'hydro - communication',
    'hydro - ghostzones': 'hydro - communication',
    # copies of the hydro state between the old and new arrays
    'hydro - set uold': 'hydro - state copy',
    'hydro - set unew': 'hydro - state copy',
    # update of the particle positions and velocities
    'particles - move': 'particles - update',
    'particles - synchro': 'particles - update',
    # creation and destruction of the particle linked lists
    'particles - make tree': 'particles - book keeping',
    'particles - merge tree': 'particles - book keeping',
    'particles - kill tree': 'particles - book keeping',
}

# Modules shown separately per setup, as {module (timer or group of TIMER_GROUPS): label}.
# Courant (only noticeable in sedov) and the AMR flagging (small everywhere) are part of
# 'other'. Coarse levels is shown in all setups, since it grows strongly with the number
# of MPI processes in galaxy. For a setup not listed, all timers are in 'other'.
SETUP_MODULES = {
    'sedov': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'hydro - state copy': 'hydro - state copy',
        'coarse levels': 'amr - coarse levels',
    },
    'cosmo': {
        'poisson - phi multigrid': 'gravity - multigrid',
        'poisson - rho': 'gravity - rho (CIC)',
        'particles - update': 'particles - update',
        'particles - book keeping': 'particles - book keeping',
        'coarse levels': 'amr - coarse levels',
    },
    'galaxy': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'poisson - phi multigrid': 'gravity - multigrid',
        'poisson - rho': 'gravity - rho (CIC)',
        'particles - book keeping': 'particles - book keeping',
        'refine': 'amr - refine',
        'coarse levels': 'amr - coarse levels',
        'load balance': 'load balance',
    },
}

# Color of every module, the same in all setups. One hue per part of the code
# (blue: hydro, green: gravity, orange: particles, yellow: AMR), dark for the main
# module of that part and light for the secondary one. The order is also the order
# in which the modules are stacked, from the bottom.
MODULE_COLORS = {
    'hydro - godunov': '#1f4e9c',
    'hydro - communication': '#6fa8dc',
    'hydro - state copy': '#0b8a8a',
    'poisson - phi multigrid': '#2e7d32',
    'poisson - rho': '#8bc34a',
    'particles - update': '#e65100',
    'particles - book keeping': '#f5a35c',
    'refine': '#b8860b',
    'coarse levels': '#e6c35c',
    'flag': '#c49c94',
    'load balance': '#8c564b',
    'courant': '#e87ba4',
}
# colors of the modules not listed in MODULE_COLORS, and of 'other'
EXTRA_COLORS = ['#e87ba4', '#e34948', '#6250d6', '#008300']
OTHER_COLOR = '#a3a3a3'

# Groups of modules in the legends of the figures showing several setups, one column
# (or block) per part of the code
LEGEND_GROUPS = [
    ['hydro - godunov', 'hydro - communication', 'hydro - state copy'],
    ['poisson - phi multigrid', 'poisson - rho', 'particles - update', 'particles - book keeping'],
    ['refine', 'coarse levels', 'load balance', 'other'],
]

# matplotlib style of the module figures: light frame and grid, no top and right axes
STYLE = {'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
         'axes.edgecolor': '#888888', 'axes.grid': True,
         'grid.color': '#e6e6e6', 'grid.linewidth': 0.6}
# number of columns of the legend of a figure of the benchmark results
LEGEND_NCOL = 2


''' Modules of a setup, {module: label}, ordered as in MODULE_COLORS, i.e. grouped by
    part of the code '''
def setup_modules(setup):
    modules = SETUP_MODULES.get(setup, {})
    order = list(MODULE_COLORS)
    return {name: modules[name] for name in sorted(modules, key=lambda name:
                                                   order.index(name) if name in order else len(order))}


''' Labels and colors of the modules, 'other' included '''
def module_labels_colors(modules):
    labels = dict(modules)
    labels['other'] = 'other'
    unknown = [name for name in modules if name not in MODULE_COLORS]
    if len(unknown)>len(EXTRA_COLORS):
        print('[timer breakdown] too many modules without a color in MODULE_COLORS, colors are reused')
    colors = {name: MODULE_COLORS[name] for name in modules if name in MODULE_COLORS}
    colors.update({name: EXTRA_COLORS[i % len(EXTRA_COLORS)] for i, name in enumerate(unknown)})
    colors['other'] = OTHER_COLOR
    return labels, colors


''' Sum the timers belonging to the same module, see TIMER_GROUPS '''
def group_timers(timers):
    grouped = defaultdict(float)
    for name, value in timers.items():
        grouped[TIMER_GROUPS.get(name, name)] += value
    return dict(grouped)


''' Time of every module of a run and of 'other' (all remaining timers), and the
    total time, from its grouped timers: {module: time, 'other': time, 'total': time} '''
def module_times(timers, total, modules):
    times = {module: timers.get(module, 0.) for module in modules}
    times['other'] = sum(value for name, value in timers.items() if name not in modules)
    times['total'] = total
    return times


''' Time of every module of every MPI×OMP configuration filling the whole node, at one
    resolution: {(mpi_procs_per_node, omp_threads): {nodes: module_times}}.
    The repeats more than OUTLIER_FACTOR slower than the fastest one (total time) are
    left out, and every timer is averaged over the other repeats in which it is written
    (a timer too small is not written in the log). Runs without timers (single MPI
    process, whose log has another format) are left out. '''
def config_module_times(runs, reso, modules):
    repeats = defaultdict(list)
    for run in select_full_node_runs(runs, reso)[0]:
        if len(run['timers'])>0:
            repeats[(run['mpi_procs_per_node'], run['omp_threads'], run['nodes'])].append(run)
    result = {}
    for (mpi, omp, nnodes), config_runs in sorted(repeats.items()):
        keep = remove_outliers([run['total'] for run in config_runs],
                               run_label(config_runs[0]['setup'], reso, nnodes, mpi, omp))
        timer_values = defaultdict(list)
        for i in keep:
            for name, value in group_timers(config_runs[i]['timers']).items():
                timer_values[name].append(value)
        timers = {name: np.mean(values) for name, values in timer_values.items()}
        total = np.mean([config_runs[i]['total'] for i in keep])
        result.setdefault((mpi, omp), {})[nnodes] = module_times(timers, total, modules)
    return result


''' Module times of all configurations per resolution of the benchmark results, with the modules of
    its setup: {reso: config_module_times}.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def load(results_dir, runs=None):
    data = runs if runs is not None else load_results(results_dir)
    modules = setup_modules(parse_results_dir(results_dir)['setup'])
    times = {reso: config_module_times(data, reso, modules) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Names of the modules in the module times, 'other' last (without 'total') '''
def module_names(times):
    first = next(iter(next(iter(times.values())).values()))
    return [name for name in first if name!='total']


''' Share of the total time (in %) of every module of one configuration, on the
    numbers of nodes given: {name: list of shares} '''
def shares_of(curve, nodes, names):
    return {name: [100.*curve[n][name]/curve[n]['total'] for n in nodes] for name in names}


''' Shares of the modules of the MPI-only runs: the numbers of nodes and
    {name: list of shares} (no nodes if there are no MPI-only runs) '''
def mpi_shares(times):
    curve = next((values for config, values in times.items() if config[1]==0), {})
    nodes = sorted(curve)
    return nodes, shares_of(curve, nodes, module_names(times))


''' Fastest hybrid configuration on every number of nodes (total time), out of those
    with at least min_threads threads and a number of threads not in excluded_threads:
    {nodes: config} '''
def best_hybrid_configs(times, excluded_threads=(), min_threads=1):
    best = {}
    for config, values in times.items():
        if config[1]<min_threads or config[1] in excluded_threads:
            continue
        for nnodes, value in values.items():
            if nnodes not in best or value['total']<times[best[nnodes]][nnodes]['total']:
                best[nnodes] = config
    return best


''' Shares of the modules of the fastest hybrid configuration on every number of
    nodes (see best_hybrid_configs): the numbers of nodes, {name: list of shares}
    and the configurations '''
def best_shares(times, excluded_threads=(), min_threads=1):
    best = best_hybrid_configs(times, excluded_threads, min_threads)
    nodes = sorted(best)
    names = module_names(times)
    shares = {name: [100.*times[best[n]][n][name]/times[best[n]][n]['total'] for n in nodes] for name in names}
    return nodes, shares, [best[n] for n in nodes]


''' Draw the stacked shares of the modules in ax, bottom to top in the order of the
    shares, with the given colors. With configs, the configuration is written above
    the axes at every number of nodes. The x-axis spans all_nodes if given (so that
    panels of several benchmark results line up), otherwise the numbers of nodes of the data.
    Without data, "no data" is written instead. '''
def draw(ax, nodes, shares, colors, configs=None, all_nodes=None, config_size=6):
    if len(nodes)>0:
        ax.stackplot(nodes, list(shares.values()), colors=[colors[name] for name in shares],
                     edgecolor='white', linewidth=0.5)
        for nnodes, (mpi, omp) in zip(nodes if configs else [], configs or []):
            ax.text(nnodes, 101, f'{mpi}×{omp}', rotation=90, ha='center', va='bottom',
                    fontsize=config_size, clip_on=False)
    else:
        ax.text(0.5, 0.5, 'no data', transform=ax.transAxes, ha='center', va='center', color='grey')
    axis_nodes = sorted(set(all_nodes if all_nodes is not None else nodes))
    ax.set_xscale('log')
    ax.set_xticks(axis_nodes, labels=[str(n) for n in axis_nodes])
    ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.set_xlim(min(axis_nodes), max(axis_nodes))
    ax.grid(False)
    ax.set_ylim(0, 100)
    ax.tick_params(axis='x', labelsize=8)


''' Figures of the module shares of the benchmark results, one per resolution (resos: list, ['all']
    for all of the benchmark results, None for the default one, see results.choose_resolutions),
    written to outdir. configs: 'mpi' or 'best'. Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, configs='mpi', resos=None, outdir='.', runs=None):
    results = load(results_dir, runs)
    if len(results)==0:
        print('[timer breakdown] no data in', results_dir)
        return []
    labels, colors = module_labels_colors(setup_modules(parse_results_dir(results_dir)['setup']))

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[timer breakdown] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        if configs=='best':
            nodes, shares, best = best_shares(results[reso])
        else:
            (nodes, shares), best = mpi_shares(results[reso]), None
        if len(nodes)==0:
            print(f'[timer breakdown] no {"hybrid" if configs=="best" else "MPI-only"} runs at resolution {reso}')
            continue
        with plt.rc_context(STYLE):
            fig, ax = plt.subplots(figsize=(4.2, 3.))
            draw(ax, nodes, shares, colors, best)
            ax.set_xlabel('number of nodes')
            ax.set_ylabel('% of total time')
            # room for the configurations above the axes
            ax.set_title(results_title(results_dir, reso), pad=22 if best else None)
            # legend under the axes, the module on top of the stack first
            handles = ax.collections[::-1]
            legend = ax.legend(handles, [labels[name] for name in list(shares)[::-1]], frameon=False,
                               fontsize=8, ncol=LEGEND_NCOL, loc='upper center',
                               bbox_to_anchor=(0.5, -0.2), columnspacing=1., handlelength=1.5)
            fig_name = figure_name(results_dir, f'module_share_{configs}', reso, outdir=outdir)
            save_figure(fig, fig_name, [legend])
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir, shared by the figures of the benchmark results
    # (-t/--timer is also added, but has no meaning here: all timers are shown)
    add_results_arguments(parser)
    parser.add_argument('--configs', choices=['mpi', 'best'], default='mpi',
                        help='mpi: MPI-only runs; best: fastest hybrid configuration per number of nodes')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir)
    sys.exit(0 if fig_names else 1)
