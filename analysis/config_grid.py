'''
Execution time of every MPI×OMP configuration on a given number of nodes, as a grid: number of
MPI processes per node (rows) × number of OpenMP threads per process (columns), for one set of
benchmark results (code version × cluster × setup), one figure per resolution.

Unlike the other OpenMP figures, all runs are used, also those that do not fill the whole node,
so that a campaign on one node exploring the configuration space (e.g. 1 to 128 cores, every split
between MPI and OpenMP) is shown in one grid: the runs on the same number of cores lie on an
anti-diagonal. Useful for setups whose interesting runs fit on a few nodes (collapse-MHD); for the
scaling setups, openmp_configs.py compares the configurations on every number of nodes.

The color is the time on a logarithmic scale (teal fast, orange slow) and the time is written in
every cell. Stars mark the fastest configuration (largest) and those within the factors of
STAR_LEVELS of it. Missing runs are hatched. 0 MPI processes is a run without MPI (OpenMP only),
0 threads a run without OpenMP (MPI only). The runs with 1 MPI process or 1 thread, made to measure
the overhead of MPI or OpenMP, are left out unless --overhead is given. Repeats more than 15% slower
than the fastest one are left out (gather/timings.py, remove_outliers).

The benchmark results are given by their folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>),
wherever it is. From a report script: config_grid.plot(results_dir, ...).

Examples (from any folder):
    python analysis/config_grid.py <results folder>
    python analysis/config_grid.py <results folder> -n 2 --overhead -o figures
    python analysis/config_grid.py <results folder> -t 'hydro - godunov'

Ported from visu/openmp_config_grid.py.
'''

import os
import sys
from collections import defaultdict

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title, figure_name,  # noqa: E402
                     add_results_arguments, parse_results_dir, select_runs)
from timings import process_times, run_label, run_time, single_timer, resolve_labels  # noqa: E402
from style import save_figure  # noqa: E402
from openmp_configs import CMAP, STAR_LEVELS  # noqa: E402

# size of a cell of the grid in inches (width, height)
CELL_SIZE = (0.62, 0.42)


''' Average time of every configuration on nnodes nodes at one resolution, all runs (also those
    not filling the node): {(mpi_procs_per_node, omp_threads): time}. The repeats more than
    OUTLIER_FACTOR slower than the fastest one are left out (process_times). timer as for
    timings.run_time; runs without this timer are left out. '''
def config_times(runs, reso, nnodes=1, timer='total'):
    repeats = defaultdict(list)
    for run in select_runs(runs, resolution=reso, nodes=nnodes):
        time = run_time(run, timer)
        if time is not None:
            repeats[(run['mpi_procs_per_node'], run['omp_threads'])].append(time)
    setup = runs[0]['setup'] if runs else ''
    # one repeat is common in such explorations: no warning about the number of repeats
    return {config: process_times(times, run_label(setup, reso, nnodes, *config), check_count=False)[0]
            for config, times in sorted(repeats.items())}


''' Times per resolution of the benchmark results on nnodes nodes: {reso: config_times} '''
def load(results_dir, nnodes=1, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    timer = resolve_labels(timer, parse_results_dir(results_dir)['setup'])
    times = {reso: config_times(data, reso, nnodes, timer) for reso in resolutions(data)}
    return {reso: values for reso, values in times.items() if len(values)>0}


''' Grid of the times: (MPI processes per node (rows), threads (columns), 2D array [mpi, omp] with
    NaN for the missing runs). Without overhead, the runs with 1 MPI process or 1 thread are left out. '''
def time_grid(times, overhead=False):
    keep = {config: time for config, time in times.items() if overhead or 1 not in config}
    mpis = sorted({config[0] for config in keep})
    omps = sorted({config[1] for config in keep})
    grid = np.array([[keep.get((mpi, omp), np.nan) for omp in omps] for mpi in mpis], dtype=float)
    return mpis, omps, grid


''' Tick label of a number of MPI processes or threads: 'none' for 0 '''
def count_label(count):
    return 'none' if count==0 else str(count)


''' Ticks of the time colorbar between vmin and vmax: 1, 2 and 5 times the powers of ten '''
def time_ticks(vmin, vmax):
    powers = range(int(np.floor(np.log10(vmin))), int(np.ceil(np.log10(vmax)))+1)
    return [tick for power in powers for tick in (10.**power, 2*10.**power, 5*10.**power) if vmin<=tick<=vmax]


''' Time written in a cell, with three significant digits '''
def time_text(time):
    return f'{time:.0f}' if time>=100 else f'{time:.3g}'


''' Draw the grid of one resolution in ax, from its config_times: colors, times written in the
    cells, stars (unless stars=False), missing runs hatched, axis labels. Returns the image. '''
def draw(ax, times, overhead=False, stars=True):
    mpis, omps, grid = time_grid(times, overhead)
    cmap = CMAP.reversed()
    cmap.set_bad((0., 0., 0., 0.))
    norm = mcolors.LogNorm(vmin=np.nanmin(grid), vmax=np.nanmax(grid))
    # more MPI processes higher up
    image = ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, norm=norm, aspect='auto', origin='lower', zorder=1)
    # hatching under the transparent cells of the missing runs
    ax.add_patch(mpatches.Rectangle((-0.5, -0.5), len(omps), len(mpis), zorder=0, facecolor='white',
                                    edgecolor='#b0b0b0', hatch='////', linewidth=0))
    best = np.nanmin(grid)
    for i in range(len(mpis)):
        for j in range(len(omps)):
            time = grid[i, j]
            if np.isnan(time):
                continue
            # white text on the darkest colors, at both ends of the scale
            color = 'white' if abs(float(norm(time))-0.5)>0.35 else 'black'
            sizes = [size for factor, size in STAR_LEVELS if time/best<=factor] if stars else []
            if sizes:
                # star in the upper part of the cell, the time below it
                ax.plot(j, i+0.18, marker='*', ms=sizes[0]*CELL_SIZE[1]*72., color=color, mew=0, zorder=4)
                ax.text(j, i-0.2, time_text(time), ha='center', va='center', fontsize=7, color=color, zorder=3)
            else:
                ax.text(j, i, time_text(time), ha='center', va='center', fontsize=7, color=color, zorder=3)
    ax.set_xticks(range(len(omps)), labels=[count_label(omp) for omp in omps])
    ax.set_yticks(range(len(mpis)), labels=[count_label(mpi) for mpi in mpis])
    ax.tick_params(length=0)
    ax.set_xlabel('OpenMP threads per MPI process')
    ax.set_ylabel('MPI processes per node')
    return image


''' Grids of the benchmark results on nnodes nodes, one figure per resolution (resos: list,
    ['all'] for all of the benchmark results, None for the default one, see
    results.choose_resolutions), written to outdir. timer: one timer, see timings.timer_specs.
    overhead: keep the runs with 1 MPI process or 1 thread. stars: mark the fastest configurations.
    Returns the file names. runs: the runs of the benchmark results (results.load_results) if
    already loaded, otherwise the logs are read. '''
def plot(results_dir, resos=None, outdir='.', timer='total', runs=None, nnodes=1, overhead=False, stars=True):
    label, spec = single_timer(timer)
    results = load(results_dir, nnodes, spec, runs)
    if len(results)==0:
        print(f'[config grid] no runs on {nnodes} node(s) in', results_dir)
        return []
    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[config grid] no data for resolution {reso} on {nnodes} node(s), available: {" ".join(results)}')
            continue
        mpis, omps, grid = time_grid(results[reso], overhead)
        if np.all(np.isnan(grid)):
            print(f'[config grid] only runs with 1 MPI process or 1 thread at resolution {reso} (see --overhead)')
            continue
        # the figure size follows the size of the grid, so that all cells have the same size
        fig, ax = plt.subplots(figsize=(CELL_SIZE[0]*len(omps)+1.8, CELL_SIZE[1]*len(mpis)+1.2))
        image = draw(ax, results[reso], overhead, stars)
        cbar = fig.colorbar(image, ax=ax, pad=0.03, fraction=0.06)
        cbar.set_label('time (s)' if label=='total' else f'{label} (s)')
        # ticks at 1, 2, 5 times the powers of ten, written in full
        cbar.set_ticks(time_ticks(np.nanmin(grid), np.nanmax(grid)))
        cbar.ax.minorticks_off()
        cbar.ax.yaxis.set_major_formatter(lambda value, pos: f'{value:g}')
        nodes_text = f'{nnodes} node' if nnodes==1 else f'{nnodes} nodes'
        ax.set_title(results_title(results_dir, reso, label, extra=nodes_text))
        kind = f'config_grid_nodes{nnodes}'+('_overhead' if overhead else '')
        fig_name = figure_name(results_dir, kind, reso, label, outdir)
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
    parser.add_argument('-n', '--nodes', type=int, default=1, help='number of nodes (default: 1)')
    parser.add_argument('--overhead', action='store_true',
                        help='keep the runs with 1 MPI process or 1 OpenMP thread (overhead tests)')
    parser.add_argument('--stars', action=argparse.BooleanOptionalAction, default=True,
                        help='mark the fastest configurations (default: on; --no-stars to leave out)')
    args = parser.parse_args()
    fig_names = plot(args.results_dir, args.resolutions, args.outdir, args.timer, nnodes=args.nodes,
                     overhead=args.overhead, stars=args.stars)
    sys.exit(0 if fig_names else 1)
