'''
Execution time of every repeat as a function of the number of nodes, for one set of benchmark results
(code version x cluster x setup), one figure per resolution, with one panel per MPI x OMP
configuration (sharing the axes). Meant to look at the raw data: the spread between
repeats, and the repeats rejected as outliers.

Every panel has two parts: the execution time on top, and below it the difference
t/t_mean - 1 (in %) with respect to the mean of the kept repeats, which shows the
spread at every number of nodes on the same scale. The difference is on a symlog
scale: linear within REL_LINEAR, logarithmic beyond, so that the far outliers fit.

  dots         : repeats kept
  crosses      : repeats rejected, more than 15% slower than the fastest repeat of
                 the same configuration in total time, also with -t (gather/timings.py,
                 remove_outliers)
  full line    : mean of the kept repeats (the value used in the other figures)
  red dashes   : rejection threshold, 15% above the fastest repeat (difference part,
                 total time only)
  dotted lines : +-REL_REFERENCE around the mean (difference part)
  numbers      : repeats kept / repeats run at every number of nodes, at the top of the
                 time part, in red if fewer than MIN_VALID_RUNS are kept

This is the first figure to look at when inspecting the time data of the benchmark results. It shows
every configuration of the benchmark results, colored by number of threads (MPI-only in black):
benchmark results with only MPI-only runs give a single panel. By default, one figure is made for
every resolution of the benchmark results. Only the runs filling the whole node are used.

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: inspect_runs.plot(results_dir, ...).

Examples (from any folder):
    python validation/inspect_runs.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov
    python validation/inspect_runs.py <results folder> -r 512 1024 -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.lines as mlines

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
# the figure style is shared with the figures of analysis/
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'analysis'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                  add_results_arguments)
from timings import config_repeats, remove_outliers, is_mpi_only, OUTLIER_FACTOR, MIN_VALID_RUNS, single_timer  # noqa: E402
from style import config_colors, config_label, save_figure, set_nodes_axis, MPI_COLOR  # noqa: E402

MARKER_SIZE = 3.5
# size of a panel (both parts) in inches, and the heights of the time and difference parts
PANEL_SIZE = (2.2, 3.0)
HEIGHT_RATIOS = [1, 1]
# height of the space between two rows of panels, in the same units as HEIGHT_RATIOS
SPACER = 0.75
# horizontal space between the panels, as a fraction of the panel width
WSPACE = 0.06
# difference with respect to the mean, in %: linear range of the symlog scale, and ticks
REL_LINEAR = 10
REL_TICKS = [-100, -10, 0, 10, 100, 1000]
# reference lines around the mean, in %
REL_REFERENCE = 5
THRESHOLD_COLOR = '#d62728'
# numbers of repeats kept: font size, color, and color when fewer than MIN_VALID_RUNS are kept
COUNT_SIZE = 6.5
COUNT_COLOR = '#808080'
FEW_COLOR = THRESHOLD_COLOR
# room at the top of the time part for the numbers of repeats, as a factor on the time
TIME_HEADROOM = 3.


''' Minor ticks of the symlog difference axis between low and high: every REL_LINEAR/5
    in the linear part, and 2, 3, ..., 9 times the powers of ten beyond it '''
def symlog_minor_ticks(low, high):
    linear = [i*REL_LINEAR/5 for i in range(-4, 5) if i!=0]
    powers = 10.**np.arange(np.log10(REL_LINEAR), np.log10(max(abs(low), abs(high), REL_LINEAR))+1)
    beyond = [factor*power for power in powers for factor in range(2, 10)]
    ticks = linear + beyond + [-tick for tick in beyond]
    return sorted(tick for tick in ticks if low<=tick<=high)


''' Repeats of every configuration per resolution of the benchmark results: {reso: config_repeats} '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    repeats = {reso: config_repeats(data, reso, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in repeats.items() if len(values)>0}


''' Kept repeats (boolean array) of one point, from the total times of its repeats: the
    outliers are always found on the total time, also when a timer is shown '''
def kept(totals):
    keep = np.zeros(len(totals), dtype=bool)
    keep[remove_outliers(totals, check_count=False)] = True
    return keep


''' Draw the repeats and the mean of one configuration, from its repeats {nodes: (times,
    total times)} (timings.config_repeats), in the given color: the times in ax_time, the
    difference with respect to the mean of the kept repeats in ax_rel. The repeats kept are
    those of the total time. threshold: draw the rejection threshold (only meaningful for
    the total time). Returns the plotted numbers of nodes. '''
def draw(ax_time, ax_rel, repeats, color, threshold=True):
    nodes = sorted(repeats)
    means, thresholds = [], []
    for n in nodes:
        times, totals = repeats[n]
        keep = kept(totals)
        mean = np.mean(times[keep])
        means.append(mean)
        rel = 100.*(times/mean-1.)
        x = np.full(len(times), n)
        for ax, y in [(ax_time, times), (ax_rel, rel)]:
            ax.plot(x[keep], y[keep], ls='', marker='o', ms=MARKER_SIZE, color=color, mew=0, alpha=0.8)
            ax.plot(x[~keep], y[~keep], ls='', marker='x', ms=MARKER_SIZE+1, color=color, mew=1.2)
        thresholds.append(100.*(OUTLIER_FACTOR*np.min(totals)/mean-1.))
        # repeats kept / run, at the top of the time part
        nkept = int(keep.sum())
        ax_time.text(n, 0.96, f'{nkept}/{len(times)}', transform=ax_time.get_xaxis_transform(),
                     ha='center', va='top', fontsize=COUNT_SIZE,
                     color=FEW_COLOR if nkept<MIN_VALID_RUNS else COUNT_COLOR)
    ax_time.plot(nodes, means, color=color, lw=1.2)
    ax_rel.axhline(0., color=color, lw=1.2)
    for value in [-REL_REFERENCE, REL_REFERENCE]:
        ax_rel.axhline(value, color='grey', lw=0.8, ls=':')
    # rejection threshold: 15% above the fastest repeat, relative to the mean of the kept ones
    if threshold:
        ax_rel.plot(nodes, thresholds, color=THRESHOLD_COLOR, lw=0.9, ls='--')
    return set(nodes)


''' Legend entries of the point and line styles; threshold: with the rejection threshold '''
def style_handles(threshold=True):
    handles = [mlines.Line2D([], [], ls='', marker='o', ms=MARKER_SIZE, color='grey', mew=0, label='kept repeat'),
            mlines.Line2D([], [], ls='', marker='x', ms=MARKER_SIZE+1, color='grey', mew=1.2,
                          label=f'rejected repeat'),
            mlines.Line2D([], [], color='grey', lw=1.2, label='mean of kept\n(diff. = t/mean - 1)'),
            mlines.Line2D([], [], color=THRESHOLD_COLOR, lw=0.9, ls='--',
                          label=f'rejection threshold\n({100*(OUTLIER_FACTOR-1):.0f}% above fastest)'),
            mlines.Line2D([], [], color='grey', lw=0.8, ls=':', label=f'±{REL_REFERENCE}% around mean')]
    if not threshold:
        handles = [handle for handle in handles if not handle.get_label().startswith('rejection')]
    return handles


''' Execution time figures of the benchmark results, one per resolution, written to outdir.
    results_dir: name of the benchmark directory <path>/benchmark_<...>/
    resos: 'all' for all resolutions of the benchmark results, or a list, e.g. ['512', '1024'].
    runs: the runs of the benchmark results (results.load_results) if already loaded, otherwise the logs are read.
    Returns the file names. '''
def plot(results_dir, resos='all', outdir='.', timer='total', runs=None):
    # the label of the timer in the title and the file name, the timer (or sum of timers) itself
    label, timer = single_timer(timer)
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[inspect runs] no data in', results_dir)
        return []
    # the same color for a configuration in all figures of the benchmark results
    colors = config_colors([list(repeats) for repeats in results.values()])

    fig_names = []
    for reso in choose_resolutions(list(results), ['all'] if resos=='all' else resos):
        if reso not in results:
            print(f'[inspect runs] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        repeats = results[reso]
        # one panel per configuration, ordered by number of threads (MPI-only first)
        config_list = sorted(repeats, key=lambda config: (config[1], config[0]))
        # about as many columns as rows
        ncols = int(np.ceil(np.sqrt(len(config_list))))
        nrows = -(-len(config_list)//ncols)
        # every row of panels takes three rows of the grid: time, difference (no space
        # between them) and a spacer for the tick labels and the titles of the next row
        fig = plt.figure(figsize=(PANEL_SIZE[0]*ncols, PANEL_SIZE[1]*nrows))
        # a small space between the columns: all panels share the axes, labelled in the first column
        grid = fig.add_gridspec(3*nrows, ncols, height_ratios=(HEIGHT_RATIOS+[SPACER])*nrows, hspace=0,
                                wspace=WSPACE)
        nodes = set()
        panels = []
        first_time = first_rel = None
        for i, config in enumerate(config_list):
            row, col = divmod(i, ncols)
            ax_time = fig.add_subplot(grid[3*row, col], sharey=first_time)
            ax_rel = fig.add_subplot(grid[3*row+1, col], sharex=ax_time, sharey=first_rel)
            # the same axes for all configurations
            if first_time is None:
                first_time, first_rel = ax_time, ax_rel
            color = MPI_COLOR if is_mpi_only(config) else colors[config]
            nodes |= draw(ax_time, ax_rel, repeats[config], color, threshold=timer=='total')
            ax_time.set_title(config_label(config), fontsize=10, color=color)
            # labels on the first column, and the number of nodes on the lowest panel of every column
            if col==0:
                ax_time.set_ylabel('time [s]')
                ax_rel.set_ylabel('diff. [%]')
            else:
                for ax in (ax_time, ax_rel):
                    ax.tick_params(axis='y', which='both', labelleft=False)
            panels.append((ax_time, ax_rel, i+ncols>=len(config_list)))
            for ax in (ax_time, ax_rel):
                ax.grid(axis='y', which='both', alpha=0.3)
            ax_rel.tick_params(axis='x', labelsize=7)
            ax_time.set_yscale('log')
        for ax_time, ax_rel, lowest in panels:
            for ax in (ax_time, ax_rel):
                set_nodes_axis(ax, nodes)
            ax_time.set_xlabel('')
            ax_time.tick_params(axis='x', labelbottom=False)
            # the number of nodes on the lowest panel of every column
            ax_rel.set_xlabel('number of nodes' if lowest else '')
        # room at the top of the time part for the numbers of repeats
        low_time, high_time = first_time.get_ylim()
        first_time.set_ylim(low_time, high_time*TIME_HEADROOM)
        # symlog difference axis, labelled at REL_TICKS within the range of the data
        first_rel.set_yscale('symlog', linthresh=REL_LINEAR)
        low, high = first_rel.get_ylim()
        # room above the highest point (the logarithmic part of the scale)
        low, high = min(low, -1.5*REL_LINEAR), max(2*high, 1.5*REL_LINEAR)
        first_rel.set_ylim(low, high)
        first_rel.set_yticks([tick for tick in REL_TICKS if low<=tick<=high])
        first_rel.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, pos: f'{value:g}'))
        first_rel.yaxis.set_minor_locator(plt.FixedLocator(symlog_minor_ticks(low, high)))
        # title above the first row, legend below the last one
        top = max(ax.get_position().y1 for ax, _, _ in panels)
        bottom = min(ax.get_position().y0 for _, ax, _ in panels)
        height = fig.get_figheight()
        labels = [fig.suptitle(results_title(results_dir, reso, label), y=top+0.45/height, va='bottom')]
        fig.align_ylabels()
        if len(config_list)==1:
            # a single panel (MPI-only): legend on its right
            legend = fig.legend(handles=style_handles(timer=='total'), loc='center left', frameon=False, fontsize=8,
                                bbox_to_anchor=(panels[0][0].get_position().x1+0.03, 0.5))
        elif len(config_list)<nrows*ncols:
            # legend in the first empty slot of the grid
            row, col = divmod(len(config_list), ncols)
            ax_legend = fig.add_subplot(grid[3*row:3*row+2, col])
            ax_legend.axis('off')
            legend = ax_legend.legend(handles=style_handles(timer=='total'), loc='center', frameon=False, fontsize=8)
        else:
            legend = fig.legend(handles=style_handles(timer=='total'), loc='upper center', ncol=3, frameon=False, fontsize=8,
                                bbox_to_anchor=(0.5, bottom-0.55/height))
        fig_name = figure_name(results_dir, 'inspect_runs', reso, label, outdir)
        save_figure(fig, fig_name, [legend]+labels)
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions, -o/--outdir and -t/--timer, shared by the figures of the benchmark results
    add_results_arguments(parser, default_resolutions='all')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.resolutions or 'all', args.outdir, args.timer)
    sys.exit(0 if fig_names else 1)
