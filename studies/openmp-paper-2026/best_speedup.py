'''
Paper figure: speedup of the best MPI-OpenMP configuration with respect to MPI-only
on the same number of nodes, as a function of the number of nodes. One column per
setup (sedov 1024, cosmo 1024, galaxy highres) and one color per cluster; the marker
shape shows which configuration is the fastest.

Built from the figure analysis/openmp_speedup.py (openmp_speedup.load and openmp_speedup.draw_best on
every panel). The benchmark results of the figure are listed in RESULTS_DIRS; those of another commit
than MAIN_COMMIT (MeluXina sedov and cosmo) is drawn dashed.

Output: omp_best_speedup_total_<clusters>.png (the name of the former visu/openmp_best_speedup.py).

Example (from any folder):
    python studies/openmp-paper-2026/best_speedup.py
    python studies/openmp-paper-2026/best_speedup.py --archive <folder with the benchmark results> -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.lines as mlines

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from openmp_speedup import load, best_config, draw_best  # noqa: E402
from style import (assign_config_markers, add_config_legend, set_nodes_axis,  # noqa: E402
                   set_log_speedup_ticks, pad_limits, make_room_for_legend, save_figure)
from results import parse_results_dir, CLUSTER_LABELS  # noqa: E402

# folder holding the benchmark results of the paper
ARCHIVE = os.path.expanduser('~/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0')
# setups of the figure, one column each, at the given resolution
SETUPS = [('sedov', '1024'), ('cosmo', '1024'), ('galaxy', 'highres')]
# clusters of the figure, in the order of the legend
CLUSTERS = ['marenostrum', 'lumi', 'meluxina']
# benchmark results folder of every (cluster, setup)
MAIN_COMMIT = 'f5b7b39b'
MAIN_RESULTS = 'benchmark_openmp_2026-10-14_' + MAIN_COMMIT + '_{cluster}_{setup}'
RESULTS_DIRS = {(cluster, setup): MAIN_RESULTS.format(cluster=cluster, setup=setup)
                for cluster in CLUSTERS for setup, reso in SETUPS}
# the modules of the module figures of every setup (gather/timer_modules.md), fixed for the paper
# rather than selected from the runs (timings.select_modules)
PAPER_MODULES = {
    'sedov': ['hydro - godunov', 'hydro - communication', 'hydro - state copy', 'amr - coarse levels'],
    'cosmo': ['gravity - multigrid', 'gravity - rho (CIC)', 'particles - update', 'particles - book keeping',
              'amr - coarse levels'],
    'galaxy': ['hydro - godunov', 'hydro - communication', 'gravity - multigrid', 'gravity - rho (CIC)',
               'particles - book keeping', 'amr - refine', 'amr - coarse levels', 'load balance'],
}
# MeluXina sedov and cosmo were not run with the latest version: older OpenMP version
RESULTS_DIRS[('meluxina', 'sedov')] = 'benchmark_openmp_2026-05-20_e9846974_meluxina_sedov'
RESULTS_DIRS[('meluxina', 'cosmo')] = 'benchmark_openmp_2026-05-20_e9846974_meluxina_cosmo'

# colors of the clusters: marenostrum the darkest, the other two respectively darker
# and lighter than the grey of the legend markers
CLUSTER_COLORS = {'marenostrum': '#1F3A68', 'lumi': '#B5462F', 'meluxina': '#CC9124'}
# names of the clusters in this figure (MareNostrum without its number, as in the paper)
PAPER_LABELS = {'marenostrum': 'MareNostrum'}
# height of the figure in inches, width per column
FIG_HEIGHT = 3
COLUMN_WIDTH = 3.6
# resolution of the saved figure, high enough to stay sharp in the paper
DPI = 400


''' Name of a setup in the figure; galaxy only has its high resolution, left out '''
def setup_label(setup, reso):
    return setup if reso=='highres' else f'{setup} {reso}'


''' Benchmark results folder of any cluster and setup: that of RESULTS_DIRS, else of MAIN_COMMIT '''
def results_name(cluster, setup):
    return RESULTS_DIRS.get((cluster, setup), MAIN_RESULTS.format(cluster=cluster, setup=setup))


''' Name of a cluster in the paper figures '''
def cluster_label(cluster):
    return PAPER_LABELS.get(cluster, CLUSTER_LABELS.get(cluster, cluster))


''' Whether benchmark results come from an older OpenMP version (drawn dashed) '''
def is_older(results_name):
    return parse_results_dir(results_name)['commit']!=MAIN_COMMIT


''' Speedups of the best configuration of every (setup, reso, cluster) present in
    the archive: {(setup, reso, cluster): speedups per configuration (openmp_speedup.load)} '''
def load_panels(archive, clusters, timer='total'):
    results = {}
    for setup, reso in SETUPS:
        for cluster in clusters:
            results_dir = os.path.join(archive, RESULTS_DIRS[(cluster, setup)])
            if not os.path.isdir(results_dir):
                print(f'[paper best speedup] no benchmark results {RESULTS_DIRS[(cluster, setup)]} in {archive}')
                continue
            speedups = load(results_dir, timer).get(reso, {})
            if len(speedups)==0:
                print(f'[paper best speedup] no data to compare for {cluster} {setup} {reso}')
                continue
            results[(setup, reso, cluster)] = speedups
    return results


''' Legend of the clusters (and of the older version, if any) above the panels '''
def add_cluster_legend(fig, clusters, older):
    handles = [mlines.Line2D([], [], color=CLUSTER_COLORS[cluster], lw=2,
                             label=cluster_label(cluster))
               for cluster in clusters]
    if older:
        handles.append(mlines.Line2D([], [], color='black', lw=2, ls='--', label='older hybrid version'))
    return fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.5, 1.), ncol=len(handles),
                      frameon=False)


''' Make the figure, written to outdir. Returns the file name, None if there is no data. '''
def plot(archive=ARCHIVE, clusters=CLUSTERS, outdir='.', timer='total'):
    results = load_panels(archive, clusters, timer)
    if len(results)==0:
        print('[paper best speedup] no data')
        return None

    # the same marker for a configuration in all panels: assigned over the fastest
    # configurations of all panels
    markers, core_configs = assign_config_markers([best_config(speedups)[2] for speedups in results.values()])
    if markers is None:
        return None

    fig, axes = plt.subplots(ncols=len(SETUPS), figsize=(COLUMN_WIDTH*len(SETUPS), FIG_HEIGHT), squeeze=False)
    axes = axes[0]
    fig.subplots_adjust(wspace=0.15)
    older = False
    for ax, (setup, reso) in zip(axes, SETUPS):
        ax.axhline(1., color='black', linestyle='--', linewidth=1, zorder=0)
        panel_nodes, panel_speedups = set(), []
        for cluster in clusters:
            if (setup, reso, cluster) not in results:
                continue
            dashed = is_older(RESULTS_DIRS[(cluster, setup)])
            older |= dashed
            nodes, values = draw_best(ax, results[(setup, reso, cluster)], markers,
                                      color=CLUSTER_COLORS[cluster], ls='--' if dashed else '-')
            panel_nodes.update(nodes)
            panel_speedups += values
        ax.set_title(setup_label(setup, reso))
        set_nodes_axis(ax, panel_nodes)
        ax.grid(axis='y', which='major', alpha=0.3)
        # every panel gets the range of its own speedups
        ax.set_yscale('log')
        ax.set_ylim(pad_limits(ax.yaxis, min(min(panel_speedups), 0.95), max(panel_speedups)))
        set_log_speedup_ticks(ax)
    axes[0].set_ylabel('speedup')

    # legends: clusters above the panels, configurations in the first panel, whose
    # range is raised so that its data stay below the legend
    legend_clusters = add_cluster_legend(fig, clusters, older)
    legend_configs = add_config_legend(axes[0], core_configs, markers, loc='upper left')
    make_room_for_legend(axes[0], legend_configs)
    set_log_speedup_ticks(axes[0])

    fig_name = os.path.join(outdir, f'omp_best_speedup_{timer.replace(" ", "")}_{"_".join(clusters)}.png')
    save_figure(fig, fig_name, [legend_clusters, legend_configs], dpi=DPI)
    return fig_name


if __name__ == '__main__':
    import argparse
    # the docstring at the top of this file is the description in --help,
    # keeping its line breaks (RawDescriptionHelpFormatter)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder holding the benchmark results (default {ARCHIVE})')
    parser.add_argument('-c', '--clusters', nargs='+', default=CLUSTERS, help='clusters, in the order of the legend')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    parser.add_argument('-t', '--timer', default='total',
                        help="timer to analyse, e.g. 'poisson - phi multigrid' (default: total time)")
    args = parser.parse_args()
    sys.exit(0 if plot(args.archive, args.clusters, args.outdir, args.timer) else 1)
