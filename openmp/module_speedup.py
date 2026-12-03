'''
Heatmaps of the speedup t_MPI/t_hybrid of every module of the code, for every hybrid
MPI×OMP configuration (rows) and number of nodes (columns), for one set of benchmark results (code version ×
cluster × setup), one figure per resolution: one panel per module, plus 'other' and
the total time. It shows how each module on its own responds to OpenMP.

The modules, their timer groups and labels are those of timer_breakdown.py. The color
scale is the continuous one of speedup_heatmap.py: teal faster, orange slower, white
within 2%. Missing runs are hatched. A timer missing in the hybrid run (too small to be
written in the log) counts as an infinite speedup, shown in the darkest teal.

Only the runs filling the whole node are used. Repeats more than 15% slower than the
fastest one are left out (gather/timings.py, remove_outliers), see timer_breakdown.py.

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: module_speedup.plot(results_dir, ...).

Examples (from any folder):
    python openmp/module_speedup.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/module_speedup.py <results folder> -r all --exclude-threads 1 64 128 -o figures

Ported from visu/omp_module_gain_heatmap.py (with the continuous color scale of
visu/omp_module_gain_paper.py instead of the discrete one).
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.patches as mpatches

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (parse_results_dir, choose_resolutions, results_title, figure_name,  # noqa: E402
                  add_results_arguments)
from style import config_label, save_figure  # noqa: E402
from speedup_heatmap import speedup_scale  # noqa: E402
import timer_breakdown  # noqa: E402
from timer_breakdown import setup_modules, module_names, STYLE  # noqa: E402

# speed ratio used for a timer that is missing (too small to be written) in one of the
# two runs: finite, since infinite values are masked like missing runs
INFINITE_RATIO = 1e6
# stars: the fastest configuration and those whose time is within these factors of it,
# as (factor, marker size in units of the cell width), the fastest one largest
STAR_LEVELS = [(1., 0.37), (1.02, 0.25), (1.05, 0.14)]
# size of a cell of the grid in inches (width, height), in the figure of the benchmark results
CELL_SIZE = (0.32, 0.28)


''' Speed ratio t_MPI/t_hybrid of every module, of 'other' and of the total time, from
    timer_breakdown.config_module_times, as {name: 2D array [configuration, nodes]}:
    NaN where a run is missing, INFINITE_RATIO (or its inverse) where a timer is
    missing in one of the two runs. Only the configurations with at least min_threads
    threads and a number of threads not in excluded_threads are kept, on the numbers
    of nodes with an MPI-only run. Returns the numbers of nodes, the configurations
    (ordered by number of threads) and the ratios. '''
def speed_ratios(times, excluded_threads=(), min_threads=1):
    mpi = next((values for config, values in times.items() if config[1]==0), {})
    nodes = sorted(mpi)
    configs = sorted((config for config in times if config[1]>=max(min_threads, 1)
                      and config[1] not in excluded_threads), key=lambda config: (config[1], config[0]))
    names = module_names(times)+['total']
    ratios = {name: np.full((len(configs), len(nodes)), np.nan) for name in names}
    for inode, nnodes in enumerate(nodes):
        ref = mpi[nnodes]
        for iconf, config in enumerate(configs):
            if nnodes not in times[config]:
                continue
            hybrid = times[config][nnodes]
            for name in names:
                if ref[name]>0 and hybrid[name]>0:
                    ratios[name][iconf, inode] = ref[name]/hybrid[name]
                # a timer too small to be written in the log of one of the two runs
                elif ref[name]>0:
                    ratios[name][iconf, inode] = INFINITE_RATIO
                elif hybrid[name]>0:
                    ratios[name][iconf, inode] = 1./INFINITE_RATIO
                else:
                    ratios[name][iconf, inode] = 1.
    return nodes, configs, ratios


''' Speed ratios of all resolutions of the benchmark results: {reso: (nodes, configs, ratios)}, see
    speed_ratios (resolutions without MPI-only or hybrid runs are left out).
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def load(results_dir, runs=None, excluded_threads=(), min_threads=1):
    results = {}
    for reso, times in timer_breakdown.load(results_dir, runs).items():
        nodes, configs, ratios = speed_ratios(times, excluded_threads, min_threads)
        if len(nodes)>0 and len(configs)>0:
            results[reso] = (nodes, configs, ratios)
        else:
            print(f'[module speedup] no MPI-only and hybrid runs to compare at resolution {reso}')
    return results


''' Draw the heatmap of one module in ax: speed ratios [configuration, nodes] on the
    continuous scale of speedup_heatmap.py, missing runs hatched, black frame. The
    tick labels are the numbers of nodes and the configurations. aspect: height of a
    cell relative to its width ('auto' to fill the axes). Returns the image. '''
def draw(ax, ratios, nodes, configs, aspect='auto', tick_size=7):
    cmap, norm, ticks, labels = speedup_scale()
    # configurations with more threads higher up
    image = ax.imshow(ratios, cmap=cmap, norm=norm, aspect=aspect, origin='lower', zorder=1)
    # hatching under the transparent cells of the missing runs
    ax.add_patch(mpatches.Rectangle((-0.5, -0.5), len(nodes), len(configs), zorder=0, facecolor='white',
                                    edgecolor='#b0b0b0', hatch='////', linewidth=0))
    ax.set_xticks(range(len(nodes)), labels=[str(n) for n in nodes], fontsize=tick_size)
    ax.set_yticks(range(len(configs)), labels=[config_label(config) for config in configs], fontsize=tick_size)
    ax.grid(False)
    ax.tick_params(length=0)
    # black frame around every heatmap, above the image
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color('black')
        spine.set_linewidth(0.8)
        spine.set_zorder(2)
    return image


''' Stars on a heatmap of speed ratios [configuration, nodes]: the fastest configuration
    on every number of nodes (largest) and those within the factors of STAR_LEVELS of
    its time (smaller further from it). cell_width: width of a cell in inches. '''
def draw_stars(ax, ratios, cell_width):
    norm = speedup_scale()[1]
    for inode in range(ratios.shape[1]):
        if np.all(np.isnan(ratios[:, inode])):
            continue
        best = np.nanargmax(ratios[:, inode])
        for iconf in range(ratios.shape[0]):
            slowdown = ratios[best, inode]/ratios[iconf, inode]
            if iconf==best:
                size = STAR_LEVELS[0][1]
            else:
                sizes = [size for factor, size in STAR_LEVELS[1:] if slowdown<=factor]
                if len(sizes)==0:
                    continue
                size = sizes[0]
            # white stars on the darkest colors, at both ends of the scale
            color = 'white' if abs(float(norm(ratios[iconf, inode]))-0.5)>0.3 else 'black'
            ax.plot(inode, iconf, marker='*', ms=size*cell_width*72., color=color, mew=0, zorder=4)


''' Colorbar of the speedup scale, with its ticks and label. Other keyword arguments
    are passed to fig.colorbar. '''
def add_colorbar(fig, image, **kwargs):
    ticks, labels = speedup_scale()[2:]
    cbar = fig.colorbar(image, **kwargs)
    cbar.set_ticks(ticks, labels=labels)
    cbar.ax.minorticks_off()
    cbar.set_label('slower ($t_\\mathrm{hybrid}/t_\\mathrm{MPI}$)   |   '
                   'faster ($t_\\mathrm{MPI}/t_\\mathrm{hybrid}$)')
    return cbar


''' Heatmaps of the modules of the benchmark results, one figure per resolution (resos: list, ['all']
    for all of the benchmark results, None for the default one, see results.choose_resolutions), written
    to outdir. The configurations with a number of threads in excluded_threads are left
    out. Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, resos=None, outdir='.', runs=None, excluded_threads=()):
    results = load(results_dir, runs, excluded_threads)
    if len(results)==0:
        print('[module speedup] no data in', results_dir)
        return []
    labels, colors = timer_breakdown.module_labels_colors(setup_modules(parse_results_dir(results_dir)['setup']))
    labels['total'] = 'total time'

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[module speedup] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        nodes, configs, ratios = results[reso]
        # grid of panels as square as possible
        ncols = int(np.ceil(np.sqrt(len(ratios))))
        nrows = int(np.ceil(len(ratios)/ncols))
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(nrows=nrows, ncols=ncols, squeeze=False, sharex=True, sharey=True,
                                     figsize=(CELL_SIZE[0]*len(nodes)*ncols+1.5,
                                              max(CELL_SIZE[1]*len(configs), 1.8)*nrows+1.))
            for ax in axes.flatten()[len(ratios):]:
                ax.set_visible(False)
            for ax, name in zip(axes.flatten(), ratios):
                image = draw(ax, ratios[name], nodes, configs)
                ax.set_title(labels[name], fontsize=9, fontweight='bold' if name=='total' else 'normal')
            # label the x-axis of the lowest visible panel of every column
            for icol in range(ncols):
                visible = [ax for ax in axes[:, icol] if ax.get_visible()]
                visible[-1].set_xlabel('number of nodes')
                visible[-1].xaxis.set_tick_params(labelbottom=True)
            for ax in axes[:, 0]:
                ax.set_ylabel('MPI × OMP')
            add_colorbar(fig, image, ax=axes, shrink=0.8, pad=0.02)
            fig.suptitle(results_title(results_dir, reso), fontsize=10)
            fig_name = figure_name(results_dir, 'module_speedup', reso, outdir=outdir)
            save_figure(fig, fig_name)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir, shared by the figures of the benchmark results
    # (-t/--timer is also added, but has no meaning here: all modules are shown)
    add_results_arguments(parser)
    parser.add_argument('--exclude-threads', nargs='+', type=int, default=[],
                        help='numbers of OpenMP threads to leave out, e.g. 1 64 128')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.resolutions, args.outdir, excluded_threads=args.exclude_threads)
    sys.exit(0 if fig_names else 1)
