'''
Memory per node of the MPI×OMP configurations, for one set of benchmark results (code version ×
cluster × setup), one figure per resolution:

--kind memory    : memory per node (default), with the ideal scaling from the lowest memory on
                   the fewest nodes, among the curves drawn.
--kind reduction : reduction factor M_MPI/M with respect to MPI-only on the same number of nodes
                   (only if there are hybrid runs).

--configs chooses the curves, as in the other figures (strong_scaling.py):
  best (default): MPI-only and the fastest configuration on every number of nodes (the
                  configuration you would choose for the time), the marker showing which one;
  all           : one line per configuration, MPI-only included;
  mpi           : MPI-only only;
  e.g. 16x7, or 4x28 28x4 : those configurations, with MPI-only.
The markers of the configurations are those of the other figures of the benchmark results, the
colors those of the memory figures: dark to light with the number of threads (MEMORY_CMAP), to
tell them from the figures of the time. MPI-only is black. The legends are inside the axes, in
the corner where they cover the least data; --legend outside puts them right of the axes.

Memory per node: the "Used memory" printed by RAMSES (resident memory, maximum over the MPI
processes) times the number of processes per node. It is the largest value over the run and over
the repeats (no outlier filter: a slow repeat uses the same memory). Only the runs filling the
whole node are shown (gather/timings.py, select_full_node_runs). The fastest configuration is
chosen on the times, with the outlier filter of the other figures (gather/timings.py,
config_times).

--table markdown|latex|csv also writes the numbers of the curves as a table next to the figure
(same name, .md, .tex or .csv): one row per number of nodes, one column per curve.

The grids and particles in use are shown by grids_in_use.py and particles_in_use.py. The paper figure
(studies/openmp-paper-2026/paper_memory.py) uses the data of both, with its own style.

Examples (from any folder):
    python analysis/memory.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
    python analysis/memory.py <results folder> -r all --kind reduction --table markdown
    python analysis/memory.py <results folder> --configs best -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import load_results, resolutions, choose_resolutions, results_title, figure_name, add_results_arguments  # noqa: E402
from timings import select_full_node_runs, is_mpi_only, config_times  # noqa: E402
from style import (results_styles, config_colors, config_handles, plot_config_markers, draw_mpi_curve,  # noqa: E402
                   save_figure, set_nodes_axis, set_log_speedup_ticks, pad_limits, MPI_COLOR,
                   LEGEND_PLACES, LEGEND_HELP)
from strong_scaling import parse_configs, folder_curves, config_kind, config_name, figure_kind, curves_table  # noqa: E402
from openmp_speedup import add_legends  # noqa: E402
from tables import write_table, add_table_argument  # noqa: E402

# colors of the hybrid configurations in the memory figures, dark to light with the number of
# threads, without the darkest and lightest parts of the colormap (too close to black, too pale)
MEMORY_CMAP = 'inferno'
MEMORY_CMAP_RANGE = (0.15, 0.85)
# color of the curve of the fastest configuration
FASTEST_COLOR = plt.get_cmap(MEMORY_CMAP)(0.5)
FASTEST_LABEL = 'fastest configuration'


#--------- Data -----------
# curves: {config: {nodes: value}}, config = (mpi_procs_per_node, omp_threads),
# MPI-only included (omp_threads=0)

''' Memory per node in GB of every configuration filling the whole node, at one
    resolution: {config: {nodes: memory}}. The largest "Used memory" over the
    repeats (memory per process) times the number of processes per node. '''
def memory_per_node(runs, reso):
    largest = {}
    for run in select_full_node_runs(runs, reso)[0]:
        if run['memory'] is None:
            continue
        key = (run['mpi_procs_per_node'], run['omp_threads'], run['nodes'])
        largest[key] = max(largest.get(key, run['memory']), run['memory'])
    memory = {}
    for (mpi, omp, nnodes), value in sorted(largest.items()):
        # MB per process to GB per node (an OpenMP-only run has one process per node)
        memory.setdefault((mpi, omp), {})[nnodes] = value*max(mpi, 1)/1e3
    return memory


''' Memory of every configuration with respect to MPI-only on the same number of
    nodes: the reduction factor M_MPI/M (factor=True) or the relative memory M/M_MPI.
    {config: {nodes: value}}, MPI-only included (1 everywhere). '''
def memory_ratio(memory, factor=True):
    reference = next((values for config, values in memory.items() if is_mpi_only(config)), {})
    ratios = {}
    for config, values in memory.items():
        for nnodes, value in values.items():
            if nnodes in reference:
                relative = value/reference[nnodes]
                ratios.setdefault(config, {})[nnodes] = 1./relative if factor else relative
    return ratios


''' Configurations without the given numbers of threads (e.g. [1]: 128×1 is close to
    MPI-only), in a curves dict '''
def exclude_threads(curves, threads):
    return {config: values for config, values in curves.items() if config[1] not in threads}


''' Memory and times of every resolution of the benchmark results:
    {reso: {'memory': memory_per_node, 'times': config_times}} (the times choose the fastest
    configuration). timer is not used (the memory is that of the whole run), kept for the
    common interface. '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    results = {}
    for reso in resolutions(data):
        memory = memory_per_node(data, reso)
        if len(memory)>0:
            results[reso] = {'memory': memory, 'times': config_times(data, reso)}
        else:
            print(f'[memory] no full-node runs with memory at resolution {reso}')
    return results


''' The curves of values ({config: {nodes: value}}, e.g. the memory) chosen by config (see
    strong_scaling.folder_curves; 'best' is chosen on the times): a list of (kind, {nodes: value},
    {nodes: config}), kind being 'mpi', 'best' or the configuration. MPI-only comes first. '''
def value_curves(values, times, config):
    curves = []
    for kind, _, configs in folder_curves(times, config):
        points = {n: c for n, c in configs.items() if n in values.get(c, {})}
        if points:
            curves.append((kind, {n: values[c][n] for n, c in points.items()}, points))
    return curves


#--------- Drawing -----------

''' Markers (those of the other figures of the benchmark results), configurations grouped by
    number of cores per node, and colors (MEMORY_CMAP) of the configurations of the given lists '''
def memory_styles(arr_configs):
    markers, core_configs, _ = results_styles(arr_configs)
    colors = config_colors(arr_configs, MEMORY_CMAP, MEMORY_CMAP_RANGE)
    return markers, core_configs, colors


''' Draw the curves (value_curves) in ax: MPI-only in black on top, the fastest configuration in
    FASTEST_COLOR with the marker of its configuration on every point, the other configurations in
    their colors and markers. values divided by unit. Returns the plotted nodes and values, the
    legend handles of the curves (and their title) and the configurations on the curves. '''
def draw(ax, curves, colors, markers, unit=1.):
    all_nodes, all_values, shown = [], [], set()
    # MPI-only drawn last, on top of the other curves
    for kind, values, configs in sorted(curves, key=lambda curve: curve[0]=='mpi'):
        nodes = sorted(values)
        points = [values[n]/unit for n in nodes]
        if kind=='mpi':
            draw_mpi_curve(ax, dict(zip(nodes, points)), zorder=3)
        else:
            color = FASTEST_COLOR if kind=='best' else colors[kind]
            ax.plot(nodes, points, color=color, **({} if kind=='best' else {'lw': 1.2, 'alpha': 0.9}))
            plot_config_markers(ax, nodes, points, [configs[n] for n in nodes], markers, color)
        all_nodes += nodes
        all_values += points
        shown |= set(configs.values())
    kinds = [kind for kind, values, configs in curves]
    if 'best' in kinds:
        handles = [mlines.Line2D([], [], color=MPI_COLOR, lw=1, label='MPI-only')] if 'mpi' in kinds else []
        handles.append(mlines.Line2D([], [], color=FASTEST_COLOR, label=FASTEST_LABEL))
        return all_nodes, all_values, handles, None, shown
    configs = [configs[next(iter(configs))] for kind, values, configs in curves]
    return all_nodes, all_values, config_handles(configs, markers, colors), 'MPI×OMP', shown


''' Ideal scaling of the memory (dotted black line), from the lowest point of the curves
    (value_curves) on the fewest nodes, to their largest number of nodes. Returns the legend handle,
    None if the curves have only one number of nodes. '''
def draw_ideal(ax, curves):
    nodes = {n for kind, values, configs in curves for n in values}
    first, last = min(nodes), max(nodes)
    if first==last:
        return None
    start = min(values[first] for kind, values, configs in curves if first in values)
    ax.plot([first, last], [start, start/(last/first)], color='black', ls=':', lw=1.2, zorder=1)
    return mlines.Line2D([], [], color='black', ls=':', lw=1.2, label='ideal')


''' Axes of the memory figures: log2 nodes, log values with labelled ticks (prefix, e.g. ×), the
    y label, a grid and square axes '''
def finish_axes(ax, nodes, values, ylabel, prefix=''):
    set_nodes_axis(ax, set(nodes))
    ax.set_yscale('log')
    ax.set_ylim(pad_limits(ax.yaxis, min(values), max(values)))
    set_log_speedup_ticks(ax)
    if prefix:
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, pos: f'{prefix}{value:g}'))
    ax.set_ylabel(ylabel)
    ax.grid(axis='y', which='major', alpha=0.3)
    ax.set_box_aspect(1)


''' Table of the curves (value_curves) of one figure: one row per number of nodes, one column per
    curve, with the configuration of the fastest one (strong_scaling.curves_table) '''
def table_rows(curves, kind):
    if kind=='memory':
        columns, rows = curves_table({None: curves}, {}, lambda values: {n: f'{v:.1f}' for n, v in values.items()}, 'GB')
    else:
        columns, rows = curves_table({None: curves}, {}, lambda values: {n: f'×{v:.2f}' for n, v in values.items()})
    return [column.replace('best', 'fastest') for column in columns], rows


''' Tables of the memory figures (see plot for the arguments), without drawing them:
    {reso: (columns, rows)} (table_rows), e.g. for tables.format_table '''
def table(results_dir, kind='memory', configs='best', resos=None, timer='total', runs=None):
    config = parse_configs(configs)
    results = load(results_dir, timer, runs)
    tables = {}
    for reso in choose_resolutions(list(results), resos):
        memory = results.get(reso, {}).get('memory', {})
        if not any(is_mpi_only(c) for c in memory):
            continue
        if kind=='reduction' and all(is_mpi_only(c) for c in memory):
            continue
        values = memory if kind=='memory' else memory_ratio(memory)
        curves = value_curves(values, results[reso]['times'], config)
        if curves:
            tables[reso] = table_rows(curves, kind)
    return tables


''' Memory figures of the benchmark results, one per resolution (resos: list, ['all'] for all of the
    benchmark results, None for the default one, see results.choose_resolutions), written to outdir.
    kind: 'memory' (memory per node) or 'reduction' (with respect to MPI-only, only with hybrid
    runs). configs: the curves, see the module doc. table: 'markdown', 'latex' or 'csv': also write
    the numbers of the curves as a table next to the figure, None: no table. legend: 'inside',
    'outside' or 'none' (style.arrange_legends). Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, kind='memory', configs='best', resos=None, outdir='.', timer='total', runs=None,
         table=None, legend='inside'):
    config = parse_configs(configs)
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[memory] no data in', results_dir)
        return []
    # the same markers and colors in all figures of the benchmark results
    markers, core_configs, colors = memory_styles([list(r['memory']) for r in results.values()])

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[memory] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        memory = results[reso]['memory']
        if not any(is_mpi_only(c) for c in memory):
            print(f'[memory] no MPI-only runs at resolution {reso}')
            continue
        if kind=='reduction' and all(is_mpi_only(c) for c in memory):
            print(f'[memory] no hybrid runs to compare with MPI-only at resolution {reso}')
            continue
        values = memory if kind=='memory' else memory_ratio(memory)
        curves = value_curves(values, results[reso]['times'], config)
        if not curves:
            print(f'[memory] no {config_name(config)} runs at resolution {reso}')
            continue

        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        nodes, points, handles, title, shown = draw(ax, curves, colors, markers)
        if kind=='memory':
            ideal = draw_ideal(ax, curves)
            if ideal is not None:
                handles = handles+[ideal]
            finish_axes(ax, nodes, points, 'memory per node [GB]')
        else:
            finish_axes(ax, nodes, points+[1.], 'memory reduction w.r.t. MPI-only', prefix='×')
        legends = add_legends(ax, handles, title, shown, markers, core_configs,
                              # the legend of the markers only with a fastest-configuration curve (title
                              # None), not for benchmark results with MPI-only runs only
                              configs_legend=config_kind(config)=='best' and title is None, place=legend)
        # the configurations are in the legend
        ax.set_title(results_title(results_dir, reso))
        name = figure_kind(config, False, True, 'own', prefix='memory' if kind=='memory' else 'memory_reduction')
        fig_name = figure_name(results_dir, name, reso, outdir=outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
        if table is not None:
            write_table(*table_rows(curves, kind), table, fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir, shared by the figures of the benchmark results
    # (no -t/--timer: the memory is that of the whole run)
    add_results_arguments(parser, timers=False)
    parser.add_argument('--kind', choices=['memory', 'reduction'], default='memory',
                        help='memory: memory per node (default); reduction: reduction factor w.r.t. MPI-only '
                             '(only with hybrid runs)')
    parser.add_argument('--configs', nargs='+', default='best',
                        help='curves: best (default, the fastest configuration and MPI-only), all, mpi, or one or more '
                             'configurations MPIxOMP, e.g. 16x7, or 4x28 28x4')
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    add_table_argument(parser)
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.kind, args.configs, args.resolutions, args.outdir,
                         table=args.table, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
