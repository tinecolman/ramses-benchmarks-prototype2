'''
Heatmap of the speedup of every hybrid MPI×OMP configuration (rows) and number of
nodes (columns), for one set of benchmark results (code version × cluster × setup), one figure per resolution.
The same information as openmp_speedup.py --configs all, shown as a grid, as in the paper.

The color is the speedup t_MPI/t_hybrid with respect to MPI-only on the same number
of nodes, on a diverging scale: teal faster, orange slower, white within 2%.
Stars mark the fastest hybrid configuration on every number of nodes (largest) and
those whose time is within the factors of STAR_LEVELS of it (smaller further from it).
Missing runs are hatched.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: openmp_configs.plot(results_dir, ...).

Examples (from any folder):
    python openmp/openmp_configs.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/openmp_configs.py <results folder> -r all -o figures

Ported from visu/omp_total_ratio_grid.py --plain (color scale from visu/omp_module_gain_heatmap.py).
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                  add_results_arguments)
from timings import config_times, is_mpi_only, single_timer  # noqa: E402
from style import config_label, save_figure  # noqa: E402

# orange for slower and teal for faster, distinguishable with red-green colour blindness
CMAP = mcolors.LinearSegmentedColormap.from_list('OrTl', [
    '#7f3b08', '#b35806', '#e08214', '#fdb863', '#fee0b6', '#f7f7f7',
    '#c7eae5', '#80cdc1', '#35978f', '#01665e', '#003c30'])
# speed ratio used for a timer that is missing (too small to be written) in one of the two
# runs: finite, since infinite values are masked like missing runs
INFINITE_RATIO = 1e6
# Continuous speedup scale: white within NEUTRAL_RATIO of MPI-only, saturated beyond
# GAIN_LIMIT (faster) and LOSS_LIMIT (slower, t_hybrid/t_MPI). The color follows
# |ln S| - ln NEUTRAL_RATIO to the power SCALE_GAMMA, which stretches the range near
# one, so that losses of 10% are still visible.
NEUTRAL_RATIO = 1.02
GAIN_LIMIT = 10.
LOSS_LIMIT = 10.
SCALE_GAMMA = 0.5
# labelled factors of the colorbar, for a gain and the same for a loss
SCALE_TICKS = [1.2, 2., 5., 10.]
# stars: the fastest hybrid configuration and those whose time is within these factors
# of it, as (factor, marker size in units of the cell width), the fastest one largest
STAR_LEVELS = [(1., 0.37), (1.02, 0.25), (1.05, 0.14)]
# size of a cell of the grid in inches (width, height)
CELL_SIZE = (0.55, 0.32)


''' Continuous color scale of the speedup: colormap, norm, ticks and labels of the
    colorbar. Missing values are transparent, to show the hatching underneath. '''
def speedup_scale():
    cmap = CMAP.copy()
    cmap.set_bad((0., 0., 0., 0.))
    neutral = np.log(NEUTRAL_RATIO)
    # distance from white of a factor, and of the limits on both sides
    stretch = lambda log_factor: np.maximum(log_factor-neutral, 0.)**SCALE_GAMMA
    gain_end, loss_end = stretch(np.log(GAIN_LIMIT)), stretch(np.log(LOSS_LIMIT))
    def forward(ratio):
        # keep the missing runs masked, so that they stay transparent
        mask = np.ma.getmaskarray(ratio)
        with np.errstate(divide='ignore', invalid='ignore'):
            log = np.log(np.ma.getdata(ratio))
            value = np.where(log>=0., stretch(log)/gain_end, -stretch(-log)/loss_end)
        return np.ma.masked_array(value, mask=mask|~np.isfinite(value))
    def inverse(value):
        value = np.asarray(value, dtype=float)
        log_gain = (np.abs(value)*gain_end)**(1./SCALE_GAMMA)+neutral
        log_loss = (np.abs(value)*loss_end)**(1./SCALE_GAMMA)+neutral
        return np.where(value>=0., np.exp(log_gain), np.exp(-log_loss))
    norm = mcolors.FuncNorm((forward, inverse), vmin=1./LOSS_LIMIT, vmax=GAIN_LIMIT)
    gains = [tick for tick in SCALE_TICKS if tick<=GAIN_LIMIT]
    losses = [tick for tick in SCALE_TICKS if tick<=LOSS_LIMIT]
    ticks = [1./tick for tick in losses[::-1]]+[1.]+gains
    labels = [f'÷{tick:g}' for tick in losses[::-1]]+['1']+[f'×{tick:g}' for tick in gains]
    return cmap, norm, ticks, labels


''' Speed ratios t_MPI/t_hybrid of arrays of times (NaN kept for missing runs). A timer missing
    in a log counts as 0 s (timings.config_repeats): missing in the hybrid run only, it gives
    INFINITE_RATIO (darkest teal), in the MPI-only run only its inverse, in both 1. '''
def speed_ratios(mpi, hybrid):
    mpi, hybrid = np.broadcast_arrays(np.asarray(mpi, dtype=float), np.asarray(hybrid, dtype=float))
    with np.errstate(divide='ignore', invalid='ignore'):
        ratios = mpi/hybrid
    ratios[(mpi==0) & (hybrid==0)] = 1.
    # np.clip keeps the NaN of the missing runs
    return np.clip(ratios, 1./INFINITE_RATIO, INFINITE_RATIO)


''' Grid of the times of one resolution, from config_times: the numbers of nodes
    (columns), the configurations (rows, ordered by number of threads, MPI-only
    first) and the times [configuration, node] (NaN where a run is missing) '''
def time_grid(times):
    nodes = sorted({n for values in times.values() for n in values})
    configs = sorted(times, key=lambda config: (config[1], config[0]))
    grid = np.full((len(configs), len(nodes)), np.nan)
    for iconf, config in enumerate(configs):
        for inode, n in enumerate(nodes):
            grid[iconf, inode] = times[config].get(n, np.nan)
    return nodes, configs, grid


''' Times of every configuration per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Times of every configuration per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Draw the heatmap of one resolution in ax, from the times of its configurations
    (MPI-only needed, as the reference). Returns the image, and the ticks and labels
    of the colorbar. '''
def draw(ax, times):
    nodes, configs, grid = time_grid(times)
    mpi_rows = [i for i, config in enumerate(configs) if is_mpi_only(config)]
    mpi = grid[mpi_rows[0]]
    # MPI-only is the reference: not shown as a row
    rows = [i for i in range(len(configs)) if i not in mpi_rows]
    configs = [configs[i] for i in rows]
    speedups = speed_ratios(mpi[np.newaxis, :], grid[rows])

    cmap, norm, ticks, labels = speedup_scale()
    image = ax.imshow(speedups, cmap=cmap, norm=norm, aspect='auto', origin='lower', zorder=1)
    # hatching under the transparent cells of the missing runs
    ax.add_patch(mpatches.Rectangle((-0.5, -0.5), len(nodes), len(configs), zorder=0, facecolor='white',
                                    edgecolor='#b0b0b0', hatch='////', linewidth=0))

    # stars: the fastest hybrid configuration on every number of nodes, and those
    # within the factors of STAR_LEVELS of its time, smaller further from it
    for inode in range(len(nodes)):
        if np.all(np.isnan(speedups[:, inode])):
            continue
        best = np.nanmax(speedups[:, inode])
        for iconf in range(len(configs)):
            slowdown = best/speedups[iconf, inode]
            sizes = [size for factor, size in STAR_LEVELS if slowdown<=factor]
            if len(sizes)==0:
                continue
            # white stars on the darkest colors, at both ends of the scale
            color = 'white' if abs(float(norm(speedups[iconf, inode]))-0.5)>0.3 else 'black'
            ax.plot(inode, iconf, marker='*', ms=sizes[0]*CELL_SIZE[0]*72., color=color, mew=0, zorder=4)

    ax.set_xticks(range(len(nodes)), labels=[str(n) for n in nodes])
    ax.set_yticks(range(len(configs)), labels=[config_label(config) for config in configs])
    ax.set_xlabel('number of nodes')
    ax.set_ylabel('MPI × OMP')
    ax.tick_params(length=0)
    return image, ticks, labels


''' Heatmaps of the benchmark results, one per resolution (resos: list, ['all'] for all of the benchmark results,
    None for the default one, see results.choose_resolutions), written to outdir.
    Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, resos=None, outdir='.', timer='total', runs=None):
    # the label of the timer in the title and the file name, the timer (or sum of timers) itself
    label, timer = single_timer(timer)
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[openmp configs] no data in', results_dir)
        return []

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[openmp configs] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        times = results[reso]
        if not any(is_mpi_only(config) for config in times):
            print(f'[openmp configs] no MPI-only runs at resolution {reso}')
            continue
        # the figure size follows the size of the grid, so that all cells have the same size
        nodes, configs, grid = time_grid(times)
        fig, ax = plt.subplots(figsize=(CELL_SIZE[0]*len(nodes)+1.8, CELL_SIZE[1]*(len(configs)-1)+1.2))
        image, ticks, labels = draw(ax, times)
        cbar = fig.colorbar(image, ax=ax, pad=0.03, fraction=0.06)
        cbar.set_ticks(ticks, labels=labels)
        cbar.ax.minorticks_off()
        cbar.set_label('slower  |  faster than MPI-only')
        ax.set_title(results_title(results_dir, reso, label))
        fig_name = figure_name(results_dir, 'openmp_configs', reso, label, outdir)
        save_figure(fig, fig_name)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser)
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.resolutions, args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
