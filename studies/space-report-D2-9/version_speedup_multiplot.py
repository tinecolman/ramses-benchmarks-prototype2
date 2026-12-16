'''
Figure of the SPACE report D2.9: speedup of the final SPACE release (SPACE-v1.0) with respect to
the starting commit of SPACE (dev2024-10), total time, one panel per setup (sedov 1024, cosmo 1024,
galaxy highres), the machines in the same panel, one color each (the colors of the paper): the best
configuration of SPACE-v1.0 on every number of nodes compared with dev2024-10 (solid; dev2024-10 has
only MPI-only runs), and MPI-only compared with MPI-only (dashed: the gain from the code alone). The
comparisons are those of comparisons.py (COMPARISONS). Every panel has its own speedup range; the
legend is inside the cosmo panel.

Built from analysis/version_speedup.py (draw, finish_panel).

Examples:
    python studies/space-report-D2-9/version_speedup_multiplot.py
    python studies/space-report-D2-9/version_speedup_multiplot.py -o <folder> --archive <folder with the benchmark results>
'''

import os
import sys

from matplotlib import pyplot as plt

# the figure scripts are in ../../openmp, the data reading in ../../gather
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'analysis'), os.path.join(HERE, '..', '..', 'gather'), HERE]
import matplotlib.lines as mlines  # noqa: E402
from style import save_figure  # noqa: E402
import strong_scaling  # noqa: E402
import version_speedup  # noqa: E402
from comparisons import ARCHIVE, REFERENCE, COMPARISONS, CLUSTER_LABELS  # noqa: E402

# machines, in the order of the legend
CLUSTERS = ['meluxina', 'marenostrum', 'lumi']
SETUPS = [('sedov', '1024'), ('cosmo', '1024'), ('galaxy', 'highres')]
PANEL_SIZE = 3.2
# colors of the machines: those of the paper (openmp-paper-2026/best_speedup.py)
CLUSTER_COLORS = {'marenostrum': '#1F3A68', 'lumi': '#B5462F', 'meluxina': '#CC9124'}


''' The times of all comparisons, {(cluster, setup): (ref_times, times)} (config_times) '''
def load_all(archive):
    times = {}
    for setup, reso, cluster, folder in COMPARISONS:
        dirs = [os.path.join(archive, f'{REFERENCE}_{cluster}_{setup}'),
                os.path.join(archive, f'{folder}_{cluster}_{setup}')]
        if all(os.path.isdir(d) for d in dirs):
            ref_times, new_times = (strong_scaling.load(d).get(reso) for d in dirs)
            if ref_times and new_times:
                times[(cluster, setup)] = (ref_times, new_times)
        else:
            print('[D2.9] missing, left out:', ' '.join(d for d in dirs if not os.path.isdir(d)))
    return times


''' The figure, one panel per setup with all machines in it (one color each), written to outdir.
    Returns the file name. '''
def plot(archive=ARCHIVE, outdir=HERE):
    times = load_all(archive)
    fig, axes = plt.subplots(1, len(SETUPS), figsize=(PANEL_SIZE*len(SETUPS), PANEL_SIZE+0.4), squeeze=False)
    axes = axes[0]
    for ax, (setup, reso) in zip(axes, SETUPS):
        ax.set_title(f'{setup} {reso}')
        curves = []
        for cluster in CLUSTERS:
            if (cluster, setup) not in times:
                continue
            ref_times, new_times = times[(cluster, setup)]
            # best compared with best (solid), MPI-only with MPI-only (dashed), in the color of the machine
            curves += version_speedup.draw(ax, ref_times, new_times, 'best', color=CLUSTER_COLORS[cluster])
        if not curves:
            continue
        version_speedup.finish_panel(ax, curves, ylabel='speedup w.r.t. dev2024-10')
    fig.tight_layout()

    # the legend inside the cosmo panel (room at the top left): the machines and the line styles
    handles = [mlines.Line2D([], [], color=CLUSTER_COLORS[c], label=CLUSTER_LABELS.get(c, c)) for c in CLUSTERS]
    handles += [mlines.Line2D([], [], color='grey', label='best configuration'),
                mlines.Line2D([], [], color='grey', lw=1.2, ls='--', label='MPI-only')]
    legend = axes[1].legend(handles=handles, loc='upper left', fontsize=8)
    os.makedirs(outdir, exist_ok=True)
    fig_name = os.path.join(outdir, 'version_speedup_multiplot_clusters_dev2024-10_SPACE-v1.0.png')
    save_figure(fig, fig_name, [legend])
    return fig_name


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('-o', '--outdir', default=HERE, help='folder for the figure (default: this study folder)')
    args = parser.parse_args()
    plot(args.archive, args.outdir)
