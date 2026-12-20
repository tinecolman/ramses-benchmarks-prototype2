'''
Gain decomposition of several hybrid MPI×OMP configurations of one benchmark results folder, side
by side (one panel per configuration, e.g. 4×28 and 28×4), with the same y-axis so that the
contributions of the modules can be compared directly. Every panel decomposes the gain of its
configuration with respect to MPI-only on the numbers of nodes where it has runs (as
gain_decomposition.py --configs 4x28).

Built from analysis/gain_decomposition.py (load, draw, set_gain_axes).

Examples:
    python studies/gain-decomposition-configs/gain_configs_multiplot.py
    python studies/gain-decomposition-configs/gain_configs_multiplot.py --cluster lumi --setup cosmo -r 1024 \\
        --configs 4x32 32x4 -o figures
'''

import os
import sys

from matplotlib import pyplot as plt
import matplotlib.patches as mpatches

# the figure scripts are in ../../openmp, the data reading in ../../gather
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'analysis'), os.path.join(HERE, '..', '..', 'gather')]
from results import load_results, resolutions, results_title  # noqa: E402
from timings import config_times  # noqa: E402
from style import results_styles, config_label, save_figure  # noqa: E402
from strong_scaling import parse_config  # noqa: E402
from openmp_speedup import config_speedups  # noqa: E402
import gain_decomposition  # noqa: E402
import timer_breakdown  # noqa: E402

ARCHIVE = os.path.join(os.environ.get('BENCH_ARCHIVE', os.path.expanduser('~/Dropbox/SPACE/BENCHMARK_ARCHIVE')),
                       'RAMSES_bench_SPACE-v1.0')
FOLDER = 'benchmark_openmp_2026-10-14_f5b7b39b'
# the modules of the figure (gather/timer_modules.md), fixed rather than selected from the runs
MODULES = ['hydro - godunov', 'hydro - communication', 'gravity - multigrid', 'gravity - rho (CIC)',
               'particles - book keeping', 'amr - refine', 'amr - coarse levels', 'load balance']


''' The figure, written to outdir. Returns the file name. '''
def plot(archive=ARCHIVE, cluster='marenostrum', setup='galaxy', reso='highres', configs=('4x28', '28x4'),
         outdir='.', legend='outside'):
    results_dir = os.path.join(archive, f'{FOLDER}_{cluster}_{setup}')
    runs = load_results(results_dir)
    configs = [parse_config(c) if isinstance(c, str) else tuple(c) for c in configs]
    labels, colors = timer_breakdown.module_labels_colors(MODULES)
    # the marker of every configuration as in the single figures (gain_decomposition.plot)
    markers = results_styles([list(config_speedups(config_times(runs, r))) for r in resolutions(runs)])[0]

    # load first: the x- and y-axes are the same in all panels
    data = {}
    for config in configs:
        result = gain_decomposition.load(results_dir, runs, config=config, modules=MODULES).get(reso)
        if result is None:
            print(f'[gain configs] no MPI-only and {config_label(config)} runs at resolution {reso}, left out')
        else:
            data[config] = result
    if not data:
        return None
    all_nodes = sorted({n for nodes, *rest in data.values() for n in nodes})

    with plt.rc_context(timer_breakdown.STYLE):
        fig, axes = plt.subplots(1, len(data), figsize=(4.2*len(data), 3.5), sharey=True, squeeze=False)
        axes = axes[0]
        low, high = 0., 0.
        for ax, (config, result) in zip(axes, data.items()):
            down, up = gain_decomposition.draw(ax, *result, colors, markers, all_nodes)
            low, high = min(low, down), max(high, up)
            ax.set_title(f'MPI×OMP {config_label(config)}')
            ax.set_xlabel('number of nodes')
        # the same range in all panels, the speedup axis right of the last panel
        right = gain_decomposition.set_gain_axes(axes[0], low, high, axes[-1])
        right.set_ylabel('total speedup', color='#555555')
        axes[0].set_ylabel('gain w.r.t. MPI-only\n[% of MPI-only time]')
        suptitle = fig.suptitle(results_title(results_dir, reso))
        fig.tight_layout()

        # the modules, top of the stack first (the configurations are in the panel titles)
        names = [name for name in colors if any(name in result[3] for result in data.values())][::-1]
        handles = [mpatches.Patch(color=colors[name], label=labels[name]) for name in names]
        if legend=='none':
            legends = []
        elif legend=='inside':
            legends = [axes[0].legend(handles=handles, fontsize=8)]
        else:
            # under the panels, where it covers nothing
            legends = [fig.legend(handles=handles, ncol=min(len(handles), 4), frameon=False, fontsize=8,
                                  loc='upper center', bbox_to_anchor=(0.5, 0.02))]

        os.makedirs(outdir, exist_ok=True)
        names = '-'.join(f'{c[0]}x{c[1]}' for c in data)
        fig_name = os.path.join(outdir, f'gain_decomposition_{names}_{setup}_{reso}_{cluster}_{FOLDER.split("_")[-1]}.png')
        # (the extra artists replace the default ones in the bounding box: the title too)
        save_figure(fig, fig_name, legends+[suptitle])
    return fig_name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('--cluster', default='marenostrum', help='cluster (default: marenostrum)')
    parser.add_argument('--setup', default='galaxy', help='setup (default: galaxy)')
    parser.add_argument('-r', '--resolution', default='highres', help='resolution (default: highres)')
    parser.add_argument('--configs', nargs='+', default=['4x28', '28x4'],
                        help='hybrid configurations MPIxOMP, one panel each (default: 4x28 28x4)')
    parser.add_argument('-o', '--outdir', default='.', help='folder for the figure (default: current folder)')
    parser.add_argument('--legend', choices=['inside', 'outside', 'none'], default='outside',
                        help='outside: under the panels (default); inside: in the first panel; none: no legend')
    args = parser.parse_args()
    fig_name = plot(args.archive, args.cluster, args.setup, args.resolution, args.configs, args.outdir, args.legend)
    sys.exit(0 if fig_name else 1)
