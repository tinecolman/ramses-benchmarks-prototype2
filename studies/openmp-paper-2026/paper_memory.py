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

Built from the figure analysis/memory.py (memory.load and its draw functions),
see there how the memory and the fill levels are computed. The configurations with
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

from matplotlib import pyplot as plt

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from memory import (load, exclude_threads, fill_curves, config_styles, draw_curves, draw_ideal,  # noqa: E402
                    draw_reference, set_node_ticks, make_panels, MEMORY_STYLE)
from timings import is_mpi_only  # noqa: E402
from best_speedup import ARCHIVE, results_name, cluster_label  # noqa: E402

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


''' Benchmark results folder of a cluster and setup in the archive (best_speedup.results_name) '''
def results_path(archive, cluster, setup):
    return os.path.join(archive, results_name(cluster, setup))


''' Memory and fill of the benchmark results at one resolution (see memory.load), without the
    excluded numbers of threads. None if there is no data. '''
def load_figure_data(archive, cluster, setup, reso):
    results_dir = results_path(archive, cluster, setup)
    if not os.path.isdir(results_dir):
        print(f'[paper memory] no benchmark results {os.path.basename(results_dir)} in {archive}')
        return None
    results = load(results_dir).get(reso)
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


''' Two panels (kind 'memory' or 'fill', see memory.make_panels), side by side with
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
