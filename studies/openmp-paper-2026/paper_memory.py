'''
Paper figure (Section 6): memory footprint of the hybrid MPI-OpenMP configurations,
illustrated with one set of benchmark results (default: cosmo 1024 on LUMI).

--row    : one row of three panels, the paper figure: grids in use, particles in use
           (fullest process times the number of processes, with the grids of the mesh
           and reso³ particles as a reference) and memory per node (with the ideal
           scaling of the MPI-only run on one node).
default  : memory per node and memory relative to MPI-only (--factor: the reduction
           factor M_MPI/M_hybrid instead), side by side or stacked with --column.
--fill   : grids and particles in use, side by side or stacked with --column.

Built from the data of analysis/memory.py and analysis/grids_in_use.py (their load functions),
see there how the memory and the fill levels are computed; the look of the figures is defined here. The configurations with
1 thread (128×1, close to MPI-only) and those of EXCLUDED_THREADS are left out.

Output, the file names of the former visu/memory_paper.py:
memory_row_paper_<setup>_<reso>_<cluster>.png, memory_paper[_factor][_column]_*.png and
memory_fill_paper[_column]_*.png.

Examples (from any folder):
    python studies/openmp-paper-2026/paper_memory.py --row
    python studies/openmp-paper-2026/paper_memory.py --factor --column -o figures
    python studies/openmp-paper-2026/paper_memory.py --fill --column --archive <folder with the benchmark results>
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
import memory  # noqa: E402
import grids_in_use  # noqa: E402
from memory import exclude_threads, memory_ratio  # noqa: E402
from grids_in_use import fill_curves  # noqa: E402
from timings import is_mpi_only  # noqa: E402
from style import config_label  # noqa: E402
from best_speedup import ARCHIVE, results_name, cluster_label  # noqa: E402

# The look of the paper figures (lines with round markers, inferno colors, base-10 node axis),
# moved from analysis/memory.py. The figures of the benchmark results (analysis/memory.py,
# grids_in_use.py) use the markers and axes of the other figures instead.

# style of the memory figures (from visu/openmp_module_analysis.py, STYLE):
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


# numbers of threads left out of the figure besides 1 (on LUMI and MeluXina, 64 and 128
# threads span several NUMA domains and are much slower)
EXCLUDED_THREADS = {'lumi': [64, 128], 'meluxina': [64, 128]}
# the row has the same size, font size and resolution as the speedup figure of
# Section 4 (best_speedup.py), so that both have the same shape in the paper
ROW_COLUMN_WIDTH = 3.6
ROW_HEIGHT = 3
ROW_DPI = 400
# resolution of the other versions
DPI = 200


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


''' Benchmark results folder of a cluster and setup in the archive (best_speedup.results_name) '''
def results_path(archive, cluster, setup):
    return os.path.join(archive, results_name(cluster, setup))


''' Memory and fill of the benchmark results at one resolution (memory.load, grids_in_use.load), without the
    excluded numbers of threads. None if there is no data. '''
def load_figure_data(archive, cluster, setup, reso):
    results_dir = results_path(archive, cluster, setup)
    if not os.path.isdir(results_dir):
        print(f'[paper memory] no benchmark results {os.path.basename(results_dir)} in {archive}')
        return None
    memory_results = memory.load(results_dir).get(reso)
    fill_results = grids_in_use.load(results_dir).get(reso, {'fill': {}, 'mesh': None})
    results = None if memory_results is None else {'memory': memory_results['memory'], 'fill': fill_results['fill'],
                                                   'mesh': fill_results['mesh']}
    if results is None or not any(is_mpi_only(config) for config in results['memory']):
        print(f'[paper memory] no memory data with MPI-only for {cluster} {setup} {reso}')
        return None
    excluded = [1]+EXCLUDED_THREADS.get(cluster, [])
    return {**results, 'memory': exclude_threads(results['memory'], excluded),
            'fill': exclude_threads(results['fill'], excluded)}


''' One row of three panels: grids in use, particles in use and memory per node.
    Returns the file name. '''
def plot_row(results, setup, reso, fig_name):
    memory = results['memory']
    colors, labels = config_styles(memory)
    # (curves, unit, reference, its label, y-axis label)
    panels = [
        (fill_curves(results['fill'], 'grids'), 1e8, results['mesh'], 'grids of the mesh',
         r'max grids in use [$10^8$]'),
        (fill_curves(results['fill'], 'particles'), 1e9, int(reso)**3 if setup=='cosmo' else None,
         f'{reso}$^3$ particles', r'max particles in use [$10^9$]'),
        (memory, 1., None, None, 'memory per node [GB]'),
    ]

    with plt.rc_context({**MEMORY_STYLE, 'font.size': 10}):
        fig, axes = plt.subplots(nrows=1, ncols=3, figsize=(ROW_COLUMN_WIDTH*3, ROW_HEIGHT))
        fig.subplots_adjust(wspace=0.32)
        all_nodes = {n for values in memory.values() for n in values}

        for ax, (curves, unit, reference, ref_label, ylabel) in zip(axes, panels):
            draw_curves(ax, curves, colors, labels, unit)
            if reference:
                draw_reference(ax, reference/unit, ref_label, fontsize=8.5)
                # room for the reference label under the lowest line
                low, high = ax.get_ylim()
                ax.set_ylim(min(low, reference/unit-0.12*(high-low)), high)
            set_node_ticks(ax, all_nodes)
            ax.set_xlabel('number of nodes')
            ax.set_ylabel(ylabel)

        draw_ideal(axes[2], next(values for config, values in memory.items() if is_mpi_only(config)))
        axes[2].set_yscale('log')
        # room for the legend above the lines of the first panel
        low, high = axes[0].get_ylim()
        axes[0].set_ylim(low, high+0.6*(high-low))
        # two legends: the configurations in the first panel, and the ideal scaling
        # in the empty lower left corner of the memory panel
        handles, leg_labels = axes[2].get_legend_handles_labels()
        entries = dict(zip(leg_labels, handles))
        configs = [label for label in leg_labels if label!='ideal']
        axes[0].legend([entries[label] for label in configs], configs, frameon=False,
                       fontsize=8.5, title='MPI×OMP per node', title_fontsize=8.5,
                       loc='upper left', ncol=2, handlelength=1.8, columnspacing=1.)
        axes[2].legend([entries['ideal']], ['ideal (MPI-only)'],
                       frameon=False, fontsize=8.5, loc='lower left', handlelength=1.8)
        save(fig, fig_name, ROW_DPI)
    return fig_name


''' Two panels (kind 'memory' or 'fill', see make_panels), side by side with
    the setup and cluster in the title, or stacked with column=True (the caption names them).
    Returns the file name. '''
def plot_pair(results, cluster, setup, reso, kind, column, factor, fig_name):
    with plt.rc_context(MEMORY_STYLE):
        fig, axes, legend = make_panels(results, reso, setup, kind, column, factor)
        if not column:
            fig.suptitle(f'{setup} {reso} on {cluster_label(cluster)}',
                         fontsize=10)
        save(fig, fig_name, DPI)
    return fig_name


''' Save and close a figure; the bounding box includes all its artists (title included) '''
def save(fig, fig_name, dpi):
    os.makedirs(os.path.dirname(fig_name) or '.', exist_ok=True)
    fig.savefig(fig_name, dpi=dpi, bbox_inches='tight')
    plt.close(fig)
    print(f'Figure written to {fig_name}')


''' Make the figure chosen by the options, written to outdir. Returns the file name,
    None if there is no data. '''
def plot(archive=ARCHIVE, cluster='lumi', setup='cosmo', reso='1024', row=False, fill=False,
         factor=False, column=False, outdir='.'):
    results = load_figure_data(archive, cluster, setup, reso)
    if results is None:
        return None
    name = f'{setup}_{reso}_{cluster}.png'
    if row:
        return plot_row(results, setup, reso, os.path.join(outdir, f'memory_row_paper_{name}'))
    if fill:
        suffix = '_column' if column else ''
        return plot_pair(results, cluster, setup, reso, 'fill', column, factor,
                         os.path.join(outdir, f'memory_fill_paper{suffix}_{name}'))
    suffix = ('_factor' if factor else '')+('_column' if column else '')
    return plot_pair(results, cluster, setup, reso, 'memory', column, factor,
                     os.path.join(outdir, f'memory_paper{suffix}_{name}'))


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--cluster', default='lumi', help='cluster (default lumi)')
    parser.add_argument('-b', '--benchmark', default='cosmo', help='setup (default cosmo)')
    parser.add_argument('-r', '--reso', default='1024', help='resolution (default 1024)')
    parser.add_argument('--row', action='store_true',
                        help='one row: grids in use, particles in use and memory per node (paper figure)')
    parser.add_argument('--fill', action='store_true', help='grids and particles in use instead of the memory')
    parser.add_argument('--factor', action='store_true',
                        help='reduction factor M_MPI/M_hybrid instead of the relative memory')
    parser.add_argument('--column', action='store_true', help='panels stacked, to fit in one column of the paper')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    args = parser.parse_args()
    fig_name = plot(args.archive, args.cluster, args.benchmark, args.reso, args.row, args.fill,
                    args.factor, args.column, args.outdir)
    sys.exit(0 if fig_name else 1)
