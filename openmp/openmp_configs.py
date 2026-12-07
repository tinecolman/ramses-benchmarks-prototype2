'''
Heatmap of the speedup of every hybrid MPI×OMP configuration (rows) and number of
nodes (columns), for one set of benchmark results (code version × cluster × setup), one figure per resolution.
The same information as openmp_speedup.py --configs all, shown as a grid, as in the paper.

The color is the speedup t_MPI/t_hybrid with respect to MPI-only on the same number
of nodes, on a diverging scale: teal faster, orange slower, white within 2%.
Stars mark the fastest hybrid configuration on every number of nodes (largest) and
those whose time is within the factors of STAR_LEVELS of it (smaller further from it);
with several panels, the fastest for that timer or module on its own (--no-stars to leave
them out). Missing runs are hatched.

With several timers (-t a b ...), one panel per timer; with --modules, one panel per module
of the time per module figure (timer_breakdown.py), plus 'other' and the total time. A timer
missing in the log of a run (too small to be written) counts as 0 s: missing in the hybrid run
only, it is shown as an infinite speedup, in the darkest teal.

Only the runs filling the whole node are used. Repeats more than 15% slower than
the fastest one in total time are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: openmp_configs.plot(results_dir, ...).

Examples (from any folder):
    python openmp/openmp_configs.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python openmp/openmp_configs.py <results folder> -r all -o figures
    python openmp/openmp_configs.py <results folder> --modules --exclude-threads 1 64 128
    python openmp/openmp_configs.py <results folder> -t 'poisson - rho' 'poisson - phi multigrid'

Ported from visu/omp_total_ratio_grid.py --plain and visu/omp_module_gain_heatmap.py (with the
continuous color scale of visu/omp_module_gain_paper.py); merged with module_speedup.py.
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
                  add_results_arguments, parse_results_dir)
from timings import config_times, is_mpi_only, timer_specs  # noqa: E402
from style import config_label, save_figure  # noqa: E402
import timer_breakdown  # noqa: E402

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
# size of a cell of the grid in inches (width, height): one panel, and several panels
CELL_SIZE = (0.55, 0.32)
PANELS_CELL_SIZE = (0.32, 0.28)
# label of the colorbar
CBAR_LABEL = 'slower  |  faster than MPI-only'
PANELS_CBAR_LABEL = ('slower ($t_\\mathrm{hybrid}/t_\\mathrm{MPI}$)   |   '
                     'faster ($t_\\mathrm{MPI}/t_\\mathrm{hybrid}$)')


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
def speed_ratio(mpi, hybrid):
    mpi, hybrid = np.broadcast_arrays(np.asarray(mpi, dtype=float), np.asarray(hybrid, dtype=float))
    with np.errstate(divide='ignore', invalid='ignore'):
        ratios = mpi/hybrid
    ratios[(mpi==0) & (hybrid==0)] = 1.
    # np.clip keeps the NaN of the missing runs
    return np.clip(ratios, 1./INFINITE_RATIO, INFINITE_RATIO)


''' Speedup grids of several panels sharing their rows and columns, from {name: config_times}
    (one per timer or module): the numbers of nodes with an MPI-only run (columns), the hybrid
    configurations (rows, ordered by number of threads) and {name: 2D array [configuration,
    nodes]} of speed ratios (NaN where a run is missing). Only the configurations with at least
    min_threads threads and a number of threads not in excluded_threads are kept. '''
def speedup_grids(panels, excluded_threads=(), min_threads=1):
    def mpi_times(times):
        return next((values for config, values in times.items() if is_mpi_only(config)), {})
    nodes = sorted({n for times in panels.values() for n in mpi_times(times)})
    configs = sorted({config for times in panels.values() for config in times
                      if config[1]>=max(min_threads, 1) and config[1] not in excluded_threads},
                     key=lambda config: (config[1], config[0]))
    grids = {}
    for name, times in panels.items():
        mpi = mpi_times(times)
        reference = np.array([mpi.get(n, np.nan) for n in nodes])
        hybrid = np.array([[times.get(config, {}).get(n, np.nan) for n in nodes] for config in configs])
        grids[name] = speed_ratio(reference[np.newaxis, :], hybrid.reshape(len(configs), len(nodes)))
    return nodes, configs, grids


''' Speedup grid of one timer, from its config_times: (nodes, configs, 2D array), see speedup_grids '''
def speedup_grid(times, excluded_threads=(), min_threads=1):
    nodes, configs, grids = speedup_grids({'': times}, excluded_threads, min_threads)
    return nodes, configs, grids['']


''' Module times of timer_breakdown.config_module_times as {name: config_times}: the modules,
    'other', then 'total' '''
def module_config_times(times):
    names = timer_breakdown.module_names(times)+['total']
    result = {name: {} for name in names}
    for config, values in times.items():
        for nnodes, modules in values.items():
            for name in names:
                result[name].setdefault(config, {})[nnodes] = modules[name]
    return result


''' Times of every configuration per resolution of the benchmark results: {reso: config_times} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    times = {reso: config_times(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Module times per resolution of the benchmark results: {reso: {name: config_times}}, the
    modules of its setup (timer_breakdown.py), 'other' and 'total' '''
def load_modules(results_dir, runs=None):
    return {reso: module_config_times(times) for reso, times in timer_breakdown.load(results_dir, runs).items()}


''' Draw a grid of speed ratios [configuration, nodes] in ax on the continuous scale, missing
    runs hatched. The tick labels are the numbers of nodes and the configurations. aspect: height
    of a cell relative to its width ('auto' to fill the axes); frame: black frame around the
    grid (several panels). Returns the image. '''
def draw_grid(ax, ratios, nodes, configs, aspect='auto', tick_size=None, frame=False):
    cmap, norm = speedup_scale()[:2]
    # configurations with more threads higher up
    image = ax.imshow(ratios, cmap=cmap, norm=norm, aspect=aspect, origin='lower', zorder=1)
    # hatching under the transparent cells of the missing runs
    ax.add_patch(mpatches.Rectangle((-0.5, -0.5), len(nodes), len(configs), zorder=0, facecolor='white',
                                    edgecolor='#b0b0b0', hatch='////', linewidth=0))
    ax.set_xticks(range(len(nodes)), labels=[str(n) for n in nodes], fontsize=tick_size)
    ax.set_yticks(range(len(configs)), labels=[config_label(config) for config in configs], fontsize=tick_size)
    ax.tick_params(length=0)
    if frame:
        ax.grid(False)
        # black frame around the heatmap, above the image
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color('black')
            spine.set_linewidth(0.8)
            spine.set_zorder(2)
    return image


''' Stars on a grid of speed ratios [configuration, nodes]: the fastest configuration on every
    number of nodes (largest) and those within the factors of STAR_LEVELS of its time (smaller
    further from it). cell_width: width of a cell in inches. '''
def draw_stars(ax, ratios, cell_width):
    norm = speedup_scale()[1]
    for inode in range(ratios.shape[1]):
        if np.all(np.isnan(ratios[:, inode])):
            continue
        best = np.nanmax(ratios[:, inode])
        for iconf in range(ratios.shape[0]):
            slowdown = best/ratios[iconf, inode]
            sizes = [size for factor, size in STAR_LEVELS if slowdown<=factor]
            if len(sizes)==0:
                continue
            # white stars on the darkest colors, at both ends of the scale
            color = 'white' if abs(float(norm(ratios[iconf, inode]))-0.5)>0.3 else 'black'
            ax.plot(inode, iconf, marker='*', ms=sizes[0]*cell_width*72., color=color, mew=0, zorder=4)


''' Colorbar of the speedup scale, with its ticks and label. Other keyword arguments are
    passed to fig.colorbar. '''
def add_colorbar(fig, image, label=PANELS_CBAR_LABEL, **kwargs):
    ticks, labels = speedup_scale()[2:]
    cbar = fig.colorbar(image, **kwargs)
    cbar.set_ticks(ticks, labels=labels)
    cbar.ax.minorticks_off()
    cbar.set_label(label)
    return cbar


''' Draw the heatmap of one resolution in ax, from the times of its configurations
    (MPI-only needed, as the reference), with the stars (unless stars=False) and the axis
    labels. Returns the image, and the ticks and labels of the colorbar. '''
def draw(ax, times, excluded_threads=(), min_threads=1, stars=True):
    nodes, configs, ratios = speedup_grid(times, excluded_threads, min_threads)
    image = draw_grid(ax, ratios, nodes, configs)
    if stars:
        draw_stars(ax, ratios, CELL_SIZE[0])
    ax.set_xlabel('number of nodes')
    ax.set_ylabel('MPI × OMP')
    return (image,)+tuple(speedup_scale()[2:])


''' Figure with one panel per timer or module of one resolution, from {name: config_times},
    with the titles of labels ({name: title}, the total time in bold), and the stars of every
    panel unless stars=False (the fastest configurations for that timer or module on its own).
    Returns the figure. '''
def panels_figure(panels, labels, excluded_threads=(), stars=True):
    nodes, configs, grids = speedup_grids(panels, excluded_threads)
    # grid of panels as square as possible
    ncols = int(np.ceil(np.sqrt(len(grids))))
    nrows = int(np.ceil(len(grids)/ncols))
    with plt.rc_context(timer_breakdown.STYLE):
        fig, axes = plt.subplots(nrows=nrows, ncols=ncols, squeeze=False, sharex=True, sharey=True,
                                 figsize=(PANELS_CELL_SIZE[0]*len(nodes)*ncols+1.5,
                                          max(PANELS_CELL_SIZE[1]*len(configs), 1.8)*nrows+1.))
        for ax in axes.flatten()[len(grids):]:
            ax.set_visible(False)
        for ax, name in zip(axes.flatten(), grids):
            image = draw_grid(ax, grids[name], nodes, configs, tick_size=7, frame=True)
            if stars:
                draw_stars(ax, grids[name], PANELS_CELL_SIZE[0])
            ax.set_title(labels.get(name, name), fontsize=9, fontweight='bold' if name=='total' else 'normal')
        # label the x-axis of the lowest visible panel of every column
        for icol in range(ncols):
            visible = [ax for ax in axes[:, icol] if ax.get_visible()]
            visible[-1].set_xlabel('number of nodes')
            visible[-1].xaxis.set_tick_params(labelbottom=True)
        for ax in axes[:, 0]:
            ax.set_ylabel('MPI × OMP')
        add_colorbar(fig, image, ax=axes, shrink=0.8, pad=0.02)
    return fig


''' Heatmaps of the benchmark results, one figure per resolution (resos: list, ['all'] for all of
    the benchmark results, None for the default one, see results.choose_resolutions), written to
    outdir. timer: one timer (one heatmap) or several (one panel each), see timings.timer_specs;
    modules: one panel per module of the setup, 'other' and the total time (timer is then
    ignored). The configurations with a number of threads in excluded_threads are left out.
    stars: mark the fastest configurations of every panel. Returns the file names.
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read. '''
def plot(results_dir, resos=None, outdir='.', timer='total', runs=None, modules=False, excluded_threads=(),
         stars=True):
    runs = runs if runs is not None else load_results(results_dir)
    if modules:
        results = load_modules(results_dir, runs)
        labels = timer_breakdown.module_labels_colors(
            timer_breakdown.setup_modules(parse_results_dir(results_dir)['setup']))[0]
        labels['total'] = 'total time'
        kind, name_timer, title_timer = 'openmp_configs_modules', 'total', 'total'
    else:
        timers = timer_specs(timer)
        loaded = {label: load(results_dir, spec, runs) for label, spec in timers.items()}
        results = {}
        for label, values in loaded.items():
            for reso, times in values.items():
                results.setdefault(reso, {})[label] = times
        labels = {label: 'total time' if spec=='total' else label for label, spec in timers.items()}
        kind = 'openmp_configs'
        only_total = list(timers.values())==['total']
        name_timer = 'total' if only_total else '+'.join(timers)
        title_timer = next(iter(timers)) if len(timers)==1 and not only_total else 'total'
    if len(results)==0:
        print('[openmp configs] no data in', results_dir)
        return []

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[openmp configs] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        panels = results[reso]
        if not any(is_mpi_only(config) for times in panels.values() for config in times):
            print(f'[openmp configs] no MPI-only runs at resolution {reso}')
            continue
        # artists outside the axes, kept in the saved figure (the title above the panels)
        extra = []
        if len(panels)==1:
            times = next(iter(panels.values()))
            # the figure size follows the size of the grid, so that all cells have the same size
            nodes, configs, ratios = speedup_grid(times, excluded_threads)
            fig, ax = plt.subplots(figsize=(CELL_SIZE[0]*len(nodes)+1.8, CELL_SIZE[1]*len(configs)+1.2))
            image = draw(ax, times, excluded_threads, stars=stars)[0]
            add_colorbar(fig, image, label=CBAR_LABEL, ax=ax, pad=0.03, fraction=0.06)
            ax.set_title(results_title(results_dir, reso, title_timer))
        else:
            fig = panels_figure(panels, labels, excluded_threads, stars)
            extra.append(fig.suptitle(results_title(results_dir, reso, title_timer), fontsize=10))
        fig_name = figure_name(results_dir, kind, reso, name_timer, outdir)
        save_figure(fig, fig_name, extra)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser, several_timers=True)
    parser.add_argument('--modules', action='store_true',
                        help="one panel per module of the setup, 'other' and the total time (-t is then ignored)")
    parser.add_argument('--exclude-threads', nargs='+', type=int, default=[],
                        help='numbers of OpenMP threads to leave out, e.g. 1 64 128')
    parser.add_argument('--stars', action=argparse.BooleanOptionalAction, default=True,
                        help='mark the fastest configurations of every panel (default: on; --no-stars to leave out)')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.resolutions, args.outdir, args.timer, modules=args.modules,
                     excluded_threads=args.exclude_threads, stars=args.stars)
    sys.exit(0 if fig_names else 1)
