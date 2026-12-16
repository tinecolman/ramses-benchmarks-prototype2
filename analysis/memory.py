'''
Memory footprint of the MPI×OMP configurations, for one set of benchmark results (code version × cluster ×
setup), one figure per resolution and kind:

--kind memory    : memory per node, with the ideal scaling of the MPI-only run on
                   the fewest nodes.
--kind reduction : reduction factor M_MPI/M_hybrid with respect to MPI-only on the
                   same number of nodes (only if there are hybrid runs).
--kind fill   : number of grids (left) and particles (right) in use, with the
                number of grids of the mesh and (cosmo) of particles as a reference.

Only the runs filling the whole node are shown (gather/timings.py, select_full_node_runs).

Memory per node: the "Used memory" printed by RAMSES (resident memory, maximum over
the MPI processes) times the number of processes per node. It is the largest value
over the run and over the repeats (no outlier filter: a slow repeat uses the same
memory).

Grids and particles in use: from the fill level of the preallocated arrays on the
'Fine step' lines ('mem= 75.0% 77.0%', see gather/logs.py). These are the
percentages of the fullest process, so ngridmax × % × number of processes is an
upper bound of the total. ngridmax (npartmax) is read from the namelist of the
run, or is ngridtot (nparttot) divided by the number of processes if the namelist
only sets the total (gather/namelist.py). Peak over the run, mean over the repeats.
Not meaningful for galaxy, whose npartmax is set per process.

The paper figure (studies/openmp-paper-2026/paper_memory.py) is built from the draw
functions of this file, and the figures of the benchmark results use its style (lines with round
markers, dark to light with the number of threads) rather than that of analysis/style.py.

--table markdown|latex|csv (memory and reduction) also writes the numbers of the figure as a
table next to it (same name, .md, .tex or .csv): one row per number of nodes, one column per
configuration.

Examples (from any folder):
    python analysis/memory.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
    python analysis/memory.py <results folder> -r all --kind reduction --table markdown
    python analysis/memory.py <results folder> -r 1024 --kind fill -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import load_results, parse_results_dir, resolutions, choose_resolutions, results_title, figure_name, add_results_arguments  # noqa: E402
from timings import select_full_node_runs, is_mpi_only  # noqa: E402
from namelist import read_namelist, allocation_per_process  # noqa: E402
from style import config_label, save_figure  # noqa: E402
from tables import write_table, TABLE_FORMATS  # noqa: E402

# style of the memory figures (moved from visu/openmp_module_analysis.py, STYLE):
# light axes and grid, no top and right spines
MEMORY_STYLE = {'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                'axes.edgecolor': '#888888', 'axes.grid': True,
                'grid.color': '#e6e6e6', 'grid.linewidth': 0.6}
# colormap of the hybrid configurations, dark to light with the number of threads,
# without its darkest and lightest parts (too close to black, too pale)
MEMORY_CMAP = 'inferno'
MEMORY_CMAP_RANGE = (0.15, 0.85)
# lines with round markers, open for MPI-only
CURVE_STYLE = {'marker': 'o', 'ms': 3.5, 'lw': 1.5}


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


''' Number of grid and particle slots in use, summed over the MPI processes, of
    every configuration filling the whole node, at one resolution:
    {config: {nodes: (grids, particles)}}, the mean over the repeats of the peak
    of the run (particles None without particles). Also returns the number of grids
    of the mesh (last 'Mesh structure' of the first run that prints one). '''
def allocation_fill(runs, reso, results_dir):
    per_run = {}
    mesh = None
    for run in select_full_node_runs(runs, reso)[0]:
        if run['fill'] is None:
            continue
        nprocs = run['nodes']*max(run['mpi_procs_per_node'], 1)
        ngridmax, npartmax = allocation_per_process(
            read_namelist(os.path.join(results_dir, os.path.dirname(run['log']))) or '', nprocs)
        if ngridmax is None:
            continue
        grid_level, particle_level = run['fill']
        # RAMSES divides by ngridmax+1 (npartmax+1)
        grids = grid_level/100.*(ngridmax+1)*nprocs
        particles = (None if particle_level is None or npartmax is None
                     else particle_level/100.*(npartmax+1)*nprocs)
        key = (run['mpi_procs_per_node'], run['omp_threads'], run['nodes'])
        per_run.setdefault(key, []).append((grids, particles))
        # the mesh is the same in all runs of a unigrid setup: the first one is taken
        mesh = mesh or run['mesh_grids']
    fill = {}
    for (mpi, omp, nnodes), values in sorted(per_run.items()):
        grids = np.mean([grid for grid, particles in values])
        particles = [particles for grid, particles in values if particles is not None]
        fill.setdefault((mpi, omp), {})[nnodes] = (grids, np.mean(particles) if particles else None)
    return fill, mesh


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


''' Memory and fill of every resolution of the benchmark results:
    {reso: {'memory': memory_per_node, 'fill': fill of allocation_fill, 'mesh': grids of the mesh}}.
    timer is not used (the memory is that of the whole run), kept for the common interface. '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    results = {}
    for reso in resolutions(data):
        memory = memory_per_node(data, reso)
        fill, mesh = allocation_fill(data, reso, results_dir)
        if len(memory)>0 or len(fill)>0:
            results[reso] = {'memory': memory, 'fill': fill, 'mesh': mesh}
        else:
            print(f'[memory] no full-node runs with memory at resolution {reso}')
    return results


''' Fill curves of one kind, 'grids' or 'particles': {config: {nodes: value}}
    (configurations without particles left out) '''
def fill_curves(fill, kind):
    index = 0 if kind=='grids' else 1
    curves = {}
    for config, values in fill.items():
        for nnodes, value in values.items():
            if value[index] is not None:
                curves.setdefault(config, {})[nnodes] = value[index]
    return curves


''' Configurations without the given numbers of threads (e.g. [1]: 128×1 is close to
    MPI-only), in a curves dict '''
def exclude_threads(curves, threads):
    return {config: values for config, values in curves.items() if config[1] not in threads}


#--------- Drawing -----------

''' Color and label of every configuration: the hybrid ones dark to light with the
    number of threads (MEMORY_CMAP), MPI-only in black. Returns two dicts {config: ...}. '''
def config_styles(configs):
    configs = sorted(configs, key=lambda config: (config[1], config[0]))
    hybrid = [config for config in configs if not is_mpi_only(config)]
    cmap = plt.get_cmap(MEMORY_CMAP)
    low, high = MEMORY_CMAP_RANGE
    colors = {config: cmap(low+(high-low)*i/max(len(hybrid)-1, 1)) for i, config in enumerate(hybrid)}
    colors.update({config: 'black' for config in configs if is_mpi_only(config)})
    return colors, {config: config_label(config) for config in configs}


''' One line per configuration, in the order of the number of threads (MPI-only
    first, open markers), values divided by unit. mpi_on_top: MPI-only drawn above the
    other lines (e.g. 128×1 hides it otherwise), still first in the legend. '''
def draw_curves(ax, curves, colors, labels, unit=1., mpi_on_top=False):
    for config in sorted(curves, key=lambda config: (config[1], config[0])):
        nodes = sorted(curves[config])
        on_top = {'zorder': 3} if mpi_on_top and is_mpi_only(config) else {}
        ax.plot(nodes, np.array([curves[config][n] for n in nodes])/unit, color=colors[config],
                mfc='white' if is_mpi_only(config) else colors[config], label=labels[config],
                **CURVE_STYLE, **on_top)


''' Ideal scaling of the MPI-only curve, from its fewest nodes (dotted black line) '''
def draw_ideal(ax, mpi_curve, label='ideal'):
    first, last = min(mpi_curve), max(mpi_curve)
    ax.plot([first, last], [mpi_curve[first], mpi_curve[first]/(last/first)], color='black',
            ls=':', lw=1.2, label=label, zorder=1)


''' Horizontal reference line (grey, dotted), its label written on the line at the
    right end of the axes '''
def draw_reference(ax, value, label, fontsize=7):
    ax.axhline(value, color='grey', ls=':', lw=1.2, zorder=1)
    ax.annotate(label, (1., value), xycoords=('axes fraction', 'data'), xytext=(-2, -3),
                textcoords='offset points', ha='right', va='top', fontsize=fontsize, color='grey')


''' Logarithmic x-axis labelled with the given numbers of nodes, written as integers
    (moved from visu/io_timings.py, set_node_ticks; unlike style.set_nodes_axis, base
    10 and without padding, as in the paper figure) '''
def set_node_ticks(ax, nodes):
    ax.set_xscale('log')
    ticks = sorted(set(nodes))
    ax.set_xticks(ticks, labels=[str(n) for n in ticks])
    ax.xaxis.set_minor_locator(plt.NullLocator())


''' Labels of a logarithmic ratio axis: plain numbers with a prefix (e.g. ×2), the
    minor ticks labelled only at 2 and 5 times a power of ten '''
def set_ratio_labels(ax, prefix=''):
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, pos: f'{prefix}{value:g}'))
    ax.yaxis.set_minor_formatter(plt.FuncFormatter(
        lambda value, pos: f'{prefix}{value:g}' if round(value/10**np.floor(np.log10(value))) in (2, 5) else ''))


''' Memory per node (axes[0]) and memory with respect to MPI-only (axes[1]): the
    reduction factor (factor=True) or the relative memory. column: axes stacked (x label
    on the lower one only, shorter y label). Returns the legend (in axes[1]). '''
def draw_memory_panels(axes, memory, colors, labels, factor=True, column=False, fontsize=7.5, mpi_on_top=False):
    draw_curves(axes[0], memory, colors, labels, mpi_on_top=mpi_on_top)
    draw_curves(axes[1], memory_ratio(memory, factor), colors, labels, mpi_on_top=mpi_on_top)
    mpi_curve = next(values for config, values in memory.items() if is_mpi_only(config))
    draw_ideal(axes[0], mpi_curve)

    all_nodes = {n for values in memory.values() for n in values}
    for ax in axes:
        set_node_ticks(ax, all_nodes)
        ax.set_yscale('log')
    axes[1].set_xlabel('number of nodes')
    if not column:
        axes[0].set_xlabel('number of nodes')
    axes[0].set_ylabel('memory per node [GB]')
    if factor:
        axes[1].set_ylabel('reduction w.r.t. MPI-only' if column else 'memory reduction w.r.t. MPI-only')
    else:
        axes[1].set_ylabel('memory relative to MPI-only')
    set_ratio_labels(axes[1], '×' if factor else '')
    # legend in the empty upper (factor) or lower (relative) left corner of the right panel
    handles, leg_labels = axes[0].get_legend_handles_labels()
    return axes[1].legend(handles, leg_labels, frameon=False, fontsize=fontsize, title='MPI×OMP per node',
                          title_fontsize=fontsize, loc='upper left' if factor else 'lower left', handlelength=1.8)


''' Grids (axes[0]) and particles (axes[1]) in use, in millions, with the number of
    grids of the mesh (mesh) and of particles (particles, None for none) as a reference.
    column: axes stacked. Returns the legend (in axes[0]). '''
def draw_fill_panels(axes, fill, mesh, particles, reso, colors, labels, column=False, fontsize=7.5,
                     mpi_on_top=False):
    references = [mesh, particles]
    for ax, kind, reference, name in zip(axes, ['grids', 'particles'], references,
                                         ['grids of the mesh', f'{reso}$^3$ particles']):
        curves = fill_curves(fill, kind)
        draw_curves(ax, curves, colors, labels, unit=1e6, mpi_on_top=mpi_on_top)
        if len(curves)==0:
            # e.g. sedov, without particles
            ax.text(0.5, 0.5, f'no {kind}', transform=ax.transAxes, ha='center', va='center', color='grey')
        if reference:
            draw_reference(ax, reference/1e6, name)

    all_nodes = {n for values in fill.values() for n in values}
    for ax in axes:
        set_node_ticks(ax, all_nodes)
    axes[1].set_xlabel('number of nodes')
    if not column:
        axes[0].set_xlabel('number of nodes')
    axes[0].set_ylabel('grids in use [millions]')
    axes[1].set_ylabel('particles in use [millions]')
    # room for the reference under the lines and for the legend above them
    for ax, reference, top in zip(axes, references, [0.6, 0.05]):
        low, high = ax.get_ylim()
        if reference:
            low = min(low, 0.94*reference/1e6)
        ax.set_ylim(low, high+top*(high-low))
    return axes[0].legend(frameon=False, fontsize=fontsize, title='MPI×OMP per node', title_fontsize=fontsize,
                          loc='upper left', ncol=2, handlelength=1.8, columnspacing=1.)


''' One panel of the memory per node (kind 'memory') or of the reduction factor with respect to
    MPI-only (kind 'reduction'), one line per configuration, the legend right of the axes.
    Returns the legend. '''
def draw_memory_panel(ax, memory, kind, colors, labels, fontsize=7.5, mpi_on_top=False):
    if kind=='memory':
        draw_curves(ax, memory, colors, labels, mpi_on_top=mpi_on_top)
        draw_ideal(ax, next(values for config, values in memory.items() if is_mpi_only(config)))
        ax.set_ylabel('memory per node [GB]')
    else:
        draw_curves(ax, memory_ratio(memory), colors, labels, mpi_on_top=mpi_on_top)
        ax.set_ylabel('memory reduction w.r.t. MPI-only')
    set_node_ticks(ax, {n for values in memory.values() for n in values})
    ax.set_yscale('log')
    if kind=='reduction':
        set_ratio_labels(ax, '×')
    ax.set_xlabel('number of nodes')
    return ax.legend(frameon=False, fontsize=fontsize, title='MPI×OMP per node', title_fontsize=fontsize,
                     loc='upper left', bbox_to_anchor=(1.02, 1.), handlelength=1.8)


''' Table of the memory per node in GB (kind 'memory') or of the reduction factor (kind
    'reduction'): the columns and the rows, one row per number of nodes, one column per
    configuration (MPI-only first, then by number of threads), '-' where there is no run '''
def memory_table(memory, kind):
    curves = memory if kind=='memory' else memory_ratio(memory)
    configs = sorted(curves, key=lambda config: (config[1], config[0]))
    if kind=='reduction':
        configs = [config for config in configs if not is_mpi_only(config)]
    unit = ' [GB]' if kind=='memory' else ''
    columns = ['nodes'] + [config_label(config) + unit for config in configs]
    rows = []
    for nnodes in sorted({n for config in configs for n in curves[config]}):
        cells = [str(nnodes)]
        for config in configs:
            value = curves[config].get(nnodes)
            cells.append('-' if value is None else (f'{value:.1f}' if kind=='memory' else f'×{value:.2f}'))
        rows.append(cells)
    return columns, rows


''' Two panels side by side (kind 'memory' or 'fill'), or stacked with column=True.
    mpi_on_top: see draw_curves. Returns the figure, its axes and the legend. '''
def make_panels(results, reso, setup, kind, column=False, factor=True, mpi_on_top=False):
    if column:
        fig, axes = plt.subplots(nrows=2, ncols=1, figsize=(3.4, 4.8), sharex=True)
        fig.subplots_adjust(hspace=0.08)
    else:
        fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(7.2, 3.))
        fig.subplots_adjust(wspace=0.3)
    if kind=='memory':
        colors, labels = config_styles(results['memory'])
        legend = draw_memory_panels(axes, results['memory'], colors, labels, factor, column,
                                    mpi_on_top=mpi_on_top)
    else:
        colors, labels = config_styles(results['fill'])
        # reso³ particles: the number of dark matter particles of cosmo
        particles = int(reso)**3 if setup=='cosmo' else None
        legend = draw_fill_panels(axes, results['fill'], results['mesh'], particles, reso, colors, labels,
                                  column, mpi_on_top=mpi_on_top)
    return fig, axes, legend


''' Memory figures of the benchmark results, one per resolution (resos: list, ['all'] for all of the
    benchmark results, None for the default one, see results.choose_resolutions), written to outdir.
    kind: 'memory' (memory per node), 'reduction' (with respect to MPI-only, only with hybrid runs) or
    'fill' (grids and particles in use, two panels). table: 'markdown', 'latex' or 'csv': also write
    the numbers of the figure as a table next to it (memory and reduction), None: no table.
    Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, kind='memory', resos=None, outdir='.', timer='total', runs=None, table=None):
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[memory] no data in', results_dir)
        return []
    setup = parse_results_dir(results_dir)['setup']

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[memory] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        values = results[reso]['fill' if kind=='fill' else 'memory']
        if len(values)==0 or (kind!='fill' and not any(is_mpi_only(config) for config in values)):
            print(f'[memory] no {kind} data (with MPI-only) for resolution {reso}')
            continue
        if kind=='reduction' and all(is_mpi_only(config) for config in values):
            print(f'[memory] no hybrid runs to compare with MPI-only at resolution {reso}')
            continue
        with plt.rc_context(MEMORY_STYLE):
            if kind=='fill':
                # all configurations are shown, 128×1 included, which hides MPI-only
                fig, axes, legend = make_panels(results[reso], reso, setup, kind, mpi_on_top=True)
                title = fig.suptitle(results_title(results_dir, reso), fontsize=10)
                name = 'memory_fill'
            else:
                fig, ax = plt.subplots(figsize=(3.8, 3.))
                colors, labels = config_styles(values)
                legend = draw_memory_panel(ax, values, kind, colors, labels, mpi_on_top=True)
                title = ax.set_title(results_title(results_dir, reso), fontsize=10)
                name = 'memory' if kind=='memory' else 'memory_reduction'
            fig_name = figure_name(results_dir, name, reso, outdir=outdir)
            # the title and the legend can be outside of the axes: listed to be kept in the saved figure
            save_figure(fig, fig_name, [legend, title])
        if table is not None and kind!='fill':
            write_table(*memory_table(values, kind), table, fig_name)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir, shared by the figures of the benchmark results
    # (no -t/--timer: the memory is that of the whole run)
    add_results_arguments(parser, timers=False)
    parser.add_argument('--kind', choices=['memory', 'reduction', 'fill'], default='memory',
                        help='memory: memory per node; reduction: reduction factor w.r.t. MPI-only '
                             '(only with hybrid runs); fill: grids and particles in use')
    parser.add_argument('--table', choices=list(TABLE_FORMATS), default=None,
                        help='memory and reduction: also write the numbers of the figure as a table next to '
                             'it: markdown (.md), latex (.tex) or csv (.csv)')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.kind, args.resolutions, args.outdir, table=args.table)
    sys.exit(0 if fig_names else 1)
