'''
Number of grids (left) and particles (right) in use in the MPI×OMP configurations, for one set of
benchmark results (code version × cluster × setup), one figure per resolution, with the number of
grids of the mesh and (for a setup that sets PARTICLES_PER_COARSE_CELL in its scaling_config.sh, e.g. cosmo)
of particles as a reference. The difference with the reference is the
overhead of the domain decomposition: ghost grids and the imbalance between processes.

--configs chooses the curves, as in the other figures (strong_scaling.py): all (default), best
(MPI-only and the fastest configuration on every number of nodes, the marker showing which one),
mpi, or one or more configurations, e.g. 16x7, or 4x28 28x4. The markers and colors are those of
the memory figure (memory.py). --legend outside puts the legend right of the axes.

The numbers come from the fill level of the preallocated arrays on the 'Fine step' lines
('mem= 75.0% 77.0%', see gather/logs.py). These are the percentages of the fullest process, so
ngridmax × % × number of processes is an upper bound of the total. ngridmax (npartmax) is read from
the namelist of the run, or is ngridtot (nparttot) divided by the number of processes if the
namelist only sets the total (gather/namelist.py). Peak over the run, mean over the repeats. Only
the runs filling the whole node are shown. Not meaningful for galaxy, whose npartmax is set per
process.

Examples (from any folder):
    python analysis/grids_in_use.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
    python analysis/grids_in_use.py <results folder> -r all --configs best -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, parse_results_dir, resolutions, choose_resolutions, results_title,  # noqa: E402
                     figure_name, add_results_arguments)
from timings import select_full_node_runs, config_times  # noqa: E402
from namelist import read_namelist, allocation_per_process  # noqa: E402
from definitions import particles_of  # noqa: E402
from style import save_figure, set_nodes_axis, LEGEND_PLACES, LEGEND_HELP  # noqa: E402
from strong_scaling import parse_configs, config_kind, config_name, figure_kind  # noqa: E402
from openmp_speedup import add_legends  # noqa: E402
from memory import memory_styles, value_curves, draw  # noqa: E402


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


''' Grids and particles in use of every resolution of the benchmark results:
    {reso: {'fill': fill of allocation_fill, 'mesh': grids of the mesh, 'times': config_times}}
    (the times choose the fastest configuration). timer is not used, kept for the common interface. '''
def load(results_dir, timer='total', runs=None):
    data = runs if runs is not None else load_results(results_dir)
    results = {}
    for reso in resolutions(data):
        fill, mesh = allocation_fill(data, reso, results_dir)
        if len(fill)>0:
            results[reso] = {'fill': fill, 'mesh': mesh, 'times': config_times(data, reso)}
        else:
            print(f'[grids in use] no full-node runs with fill levels at resolution {reso}')
    return results


''' Horizontal reference line (grey, dotted), its label written on the line at the right end of
    the axes '''
def draw_reference(ax, value, label, fontsize=7.5):
    ax.axhline(value, color='grey', ls=':', lw=1.2, zorder=1)
    ax.annotate(label, (1., value), xycoords=('axes fraction', 'data'), xytext=(-2, -3),
                textcoords='offset points', ha='right', va='top', fontsize=fontsize, color='grey')


''' Grids and particles in use, in millions, in two panels axes, the curves chosen by config
    (memory.value_curves), with the grids of the mesh and the number of particles (None for none)
    as references. Returns the legend handles of the curves (and their title) and the
    configurations on the curves of the first panel. '''
def draw_panels(axes, results, particles, reso, config, colors, markers):
    first = None
    for ax, kind, reference, name in zip(axes, ['grids', 'particles'], [results['mesh'], particles],
                                         ['grids of the mesh', f'{reso}$^3$ particles']):
        curves = value_curves(fill_curves(results['fill'], kind), results['times'], config)
        if not curves:
            # e.g. sedov, without particles
            ax.text(0.5, 0.5, f'no {kind}', transform=ax.transAxes, ha='center', va='center', color='grey')
            nodes, values = [], []
        else:
            nodes, values, handles, title, shown = draw(ax, curves, colors, markers, unit=1e6)
            first = first or (handles, title, shown)
        if reference:
            draw_reference(ax, reference/1e6, name)
            values = values+[reference/1e6]
        set_nodes_axis(ax, set(nodes) or {n for v in results['fill'].values() for n in v})
        if values:
            low, high = min(values), max(values)
            ax.set_ylim(low-0.06*(high-low)-0.05*low, high+0.06*(high-low))
        ax.set_ylabel(f'{kind} in use [millions]')
        ax.grid(axis='y', which='major', alpha=0.3)
        ax.set_box_aspect(1)
    return first


''' Figures of the grids and particles in use of the benchmark results, one per resolution (resos:
    list, ['all'] for all of the benchmark results, None for the default one), written to outdir.
    configs: the curves, see the module doc. legend: 'inside', 'outside' or 'none'. Returns the
    file names. runs: the runs of the benchmark results (results.load_results) if already loaded,
    otherwise the logs are read. '''
def plot(results_dir, configs='all', resos=None, outdir='.', timer='total', runs=None, legend='inside'):
    config = parse_configs(configs)
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print('[grids in use] no data in', results_dir)
        return []
    setup = parse_results_dir(results_dir)['setup']
    markers, core_configs, colors = memory_styles([list(r['fill']) for r in results.values()])

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[grids in use] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        # square panels, the title close above them
        fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(9., 4.), layout='constrained')
        # number of particles of the setup as a reference (PARTICLES_PER_COARSE_CELL of setups/<setup>/scaling_config.sh)
        particles = particles_of(setup, reso)
        first = draw_panels(axes, results[reso], particles, reso, config, colors, markers)
        if first is None:
            plt.close(fig)
            print(f'[grids in use] no {config_name(config)} runs at resolution {reso}')
            continue
        handles, title, shown = first
        legends = add_legends(axes[0], handles, title, shown, markers, core_configs,
                              configs_legend=config_kind(config)=='best', place=legend)
        extra = None if config_kind(config) in ('best', 'all') else config_name(config)
        suptitle = fig.suptitle(results_title(results_dir, reso, extra=extra), fontsize=10)
        fig_name = figure_name(results_dir, figure_kind(config, False, True, 'own', prefix='grids_in_use'),
                               reso, outdir=outdir)
        save_figure(fig, fig_name, legends+[suptitle])
        fig_names.append(fig_name)
    return fig_names


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir (no -t/--timer)
    add_results_arguments(parser, timers=False)
    parser.add_argument('--configs', nargs='+', default='all',
                        help='curves: all (default), best (the fastest configuration), mpi, or one or more '
                             'configurations MPIxOMP, e.g. 16x7, or 4x28 28x4')
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    args = parser.parse_args()
    try:
        fig_names = plot(args.results_dir, args.configs, args.resolutions, args.outdir, legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)
