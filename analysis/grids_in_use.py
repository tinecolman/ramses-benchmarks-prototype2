'''
Number of grids in use in the MPI×OMP configurations, for one set of benchmark results (code version
× cluster × setup), one figure per resolution, with the number of grids of the mesh as a reference
(the mesh at the end of the run, for a setup with refinement).
The difference with the mesh is the overhead of the domain decomposition: the ghost grids and the
imbalance between processes. It shows how fast the ghost zones grow with the number of processes,
and helps to choose ngridmax. The particles in use are the same figure, made by particles_in_use.py
with the functions of this file.

--configs chooses the curves, as in the other figures (strong_scaling.py): best (default: MPI-only
and the fastest configuration on every number of nodes, the marker showing which one), all (one
line per configuration), mpi, or one or more configurations, e.g. 16x7, or 4x28 28x4. The markers and colors are those of
the memory figure (memory.py). --legend outside puts the legend right of the axes.

The numbers come from the fill level of the preallocated arrays on the 'Fine step' lines
('mem= 75.0% 77.0%', see gather/logs.py). These are the percentages of the fullest process, so
ngridmax × % × number of processes is an upper bound of the total. ngridmax (npartmax) is read from
the namelist of the run, or is ngridtot (nparttot) divided by the number of processes if the
namelist only sets the total (gather/namelist.py). Peak over the run, mean over the repeats. Only
the runs filling the whole node are shown.

Examples (from any folder):
    python analysis/grids_in_use.py $ARCHIVE/benchmark_openmp_2026-10-14_f5b7b39b_lumi_cosmo
    python analysis/grids_in_use.py <results folder> -r all --configs all -o figures
'''

import os
import sys

import numpy as np
from matplotlib import pyplot as plt

# the general data reading is in ../gather
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gather'))
from results import (load_results, resolutions, choose_resolutions, results_title,  # noqa: E402
                     figure_name, add_results_arguments)
from timings import select_full_node_runs, config_times  # noqa: E402
from namelist import read_namelist, allocation_per_process  # noqa: E402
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


# file name prefix of the figures per kind
FILL_KINDS = {'grids': 'grids_in_use', 'particles': 'particles_in_use'}


''' Unit of the y axis for values up to largest: the power of ten 10^3, 10^6, 10^9... just below it '''
def power_unit(largest):
    return 10**max(0, 3*int(np.floor(np.log10(largest)/3))) if largest>0 else 1


''' Grids or particles in use (kind) in ax, the curves chosen by config (memory.value_curves), in a
    power of ten (power_unit) that fits the values, with the reference (the grids of the mesh, or None)
    as a dotted line labelled reference_label. Returns the legend handles of the curves, their title
    and the configurations on the curves, or None without curves (e.g. no particles in sedov). '''
def draw_panel(ax, results, kind, reference, reference_label, config, colors, markers):
    curves = value_curves(fill_curves(results['fill'], kind), results['times'], config)
    if not curves:
        return None
    unit = power_unit(max([v for k, values, c in curves for v in values.values()] + [reference or 0]))
    nodes, values, handles, title, shown = draw(ax, curves, colors, markers, unit=unit)
    if reference:
        draw_reference(ax, reference/unit, reference_label)
        values = values+[reference/unit]
    set_nodes_axis(ax, set(nodes))
    low, high = min(values), max(values)
    ax.set_ylim(low-0.06*(high-low)-0.05*low, high+0.06*(high-low))
    ax.set_ylabel(f'{kind} in use' + (f' [$10^{{{int(round(np.log10(unit)))}}}$]' if unit>1 else ''))
    ax.grid(axis='y', which='major', alpha=0.3)
    return handles, title, shown


''' Figures of the grids or particles in use (kind) of the benchmark results, one per resolution
    (resos: list, ['all'] for all of the benchmark results, None for the default one), written to
    outdir. configs: the curves, see the module doc. legend: 'inside', 'outside' or 'none'. Returns
    the file names. runs: the runs of the benchmark results (results.load_results) if already
    loaded, otherwise the logs are read. '''
def plot_fill(kind, results_dir, configs='best', resos=None, outdir='.', timer='total', runs=None, legend='inside'):
    config = parse_configs(configs)
    results = load(results_dir, timer, runs)
    if len(results)==0:
        print(f'[{kind} in use] no data in', results_dir)
        return []
    markers, core_configs, colors = memory_styles([list(r['fill']) for r in results.values()])
    prefix = FILL_KINDS[kind]

    fig_names = []
    for reso in choose_resolutions(list(results), resos):
        if reso not in results:
            print(f'[{kind} in use] no data for resolution {reso}, available: {" ".join(results)}')
            continue
        # reference: the grids of the mesh; none for the particles (their number is in the
        # description of the setup)
        reference = results[reso]['mesh'] if kind=='grids' else None
        fig, ax = plt.subplots(figsize=(4.5, 4.5))
        drawn = draw_panel(ax, results[reso], kind, reference, 'grids of the mesh', config, colors, markers)
        if drawn is None:
            plt.close(fig)
            print(f'[{kind} in use] no {kind} at resolution {reso} ({config_name(config)})')
            continue
        handles, title, shown = drawn
        # the legend of the markers only with a fastest-configuration curve (title None), not for
        # benchmark results with MPI-only runs only
        legends = add_legends(ax, handles, title, shown, markers, core_configs,
                              configs_legend=config_kind(config)=='best' and title is None, place=legend)
        # the configurations are in the legend
        ax.set_title(results_title(results_dir, reso))
        fig_name = figure_name(results_dir, figure_kind(config, False, True, 'own', prefix=prefix),
                               reso, outdir=outdir)
        save_figure(fig, fig_name, legends)
        fig_names.append(fig_name)
    return fig_names


''' Figures of the grids in use, see plot_fill '''
def plot(results_dir, configs='best', resos=None, outdir='.', timer='total', runs=None, legend='inside'):
    return plot_fill('grids', results_dir, configs, resos, outdir, timer, runs, legend)


''' Command line of grids_in_use.py and particles_in_use.py (kind 'grids' or 'particles'),
    description: the docstring of the script '''
def main(kind, description):
    import argparse
    # the docstring is the description in --help, keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    # results_dir, -r/--resolutions and -o/--outdir (no -t/--timer)
    add_results_arguments(parser, timers=False)
    parser.add_argument('--configs', nargs='+', default='best',
                        help='curves: best (default, the fastest configuration and MPI-only), all, mpi, or one or more '
                             'configurations MPIxOMP, e.g. 16x7, or 4x28 28x4')
    parser.add_argument('--legend', choices=LEGEND_PLACES, default='inside', help=LEGEND_HELP)
    args = parser.parse_args()
    try:
        fig_names = plot_fill(kind, args.results_dir, args.configs, args.resolutions, args.outdir,
                              legend=args.legend)
    except ValueError as error:
        parser.error(str(error))
    sys.exit(0 if fig_names else 1)


if __name__ == '__main__':
    main('grids', __doc__)
