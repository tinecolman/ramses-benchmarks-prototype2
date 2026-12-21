'''
Plot helpers shared by the figures of the benchmark results: markers of the MPI×OMP
configurations, their legend, and the axes (number of nodes, speedup).

Moved from visu/openmp_best_speedup.py and visu/openmp_nthreads_execution_time.py (pad_limits).
'''

import itertools
import os

import numpy as np
from matplotlib import pyplot as plt
import matplotlib.lines as mlines
import matplotlib.ticker as mticker

# marker shapes for the MPI×OMP configurations
MARKERS = ['8', 'h', 's', '^', 'P',
           '*', 'o', 'H', 'D', 'v', '.', '.']
# scaling of the marker sizes, so that all shapes look equally large
MARKER_SCALE = {'s': 0.8, 'D': 0.85, '*': 1.35}
MARKER_SIZE = 7


''' Assign a marker shape to every MPI×OMP configuration of the given lists.
    The configurations are grouped by number of cores per node, then ordered by
    number of threads. Returns the markers and the grouped configurations, or
    None if there are not enough marker shapes. '''
def assign_config_markers(arr_configs):
    core_configs = {}
    for config in set(config for configs in arr_configs for config in configs):
        core_configs.setdefault(config[0]*config[1], []).append(config)
    for cores in core_configs:
        core_configs[cores].sort(key=lambda config: (config[1], config[0]))
    all_configs = [config for cores in sorted(core_configs) for config in core_configs[cores]]
    if len(all_configs)>len(MARKERS):
        print('Not enough marker shapes for all configurations')
        return None, None
    return dict(zip(all_configs, MARKERS)), core_configs


# MPI-only: color and marker (the hybrid configurations get theirs from
# config_colors and assign_config_markers)
MPI_COLOR = 'black'
# (not in MARKERS, so that it never coincides with a hybrid configuration)
MPI_MARKER = 'x'
# color of the curve of the best configuration, lighter than MPI-only
BEST_COLOR = '#1652c9'
# colormap of the number of OpenMP threads, and the part of it used (the darkest
# colors are left out, too close to the black of MPI-only, and the lightest, too pale on white)
THREADS_CMAP = 'viridis'
THREADS_CMAP_RANGE = (0.1, 0.78)
# markers drawn with lines only, which need a line width (the others are drawn filled)
LINE_MARKERS = ['x', '+', '1', '2', '3', '4', '|', '_']


''' Color of every hybrid configuration of the given lists, from the number of
    threads (THREADS_CMAP, evenly spaced in the order of the numbers of threads):
    {config: color}. cmap and cmap_range: another colormap and the part of it used (e.g. the
    memory figures, in other colors than the times). '''
def config_colors(arr_configs, cmap=THREADS_CMAP, cmap_range=THREADS_CMAP_RANGE):
    cmap = plt.get_cmap(cmap)
    configs = {config for configs in arr_configs for config in configs if config[1]>0}
    # evenly spaced colors in the order of the number of threads, so that close numbers
    # of threads (e.g. 7 and 8) still get distinct colors
    threads = sorted({config[1] for config in configs})
    low, high = cmap_range
    position = {nthr: low + (high-low)*i/max(len(threads)-1, 1) for i, nthr in enumerate(threads)}
    return {config: cmap(position[config[1]]) for config in configs}


''' Markers and colors of the hybrid configurations of the benchmark results, so that a configuration
    looks the same in all its figures. arr_configs: lists of configurations (e.g. one per
    resolution), MPI-only (omp_threads=0) included. Returns the markers, the configurations
    grouped by number of cores per node (see assign_config_markers) and the colors. '''
def results_styles(arr_configs):
    hybrid = [[config for config in configs if config[1]>0] for configs in arr_configs]
    markers, core_configs = assign_config_markers(hybrid)
    if markers is None:
        return None, None, None
    # MPI-only (it can be the fastest configuration): its own marker, first of its
    # number of cores per node in the legend
    for config in sorted({config for configs in arr_configs for config in configs if config[1]==0}):
        markers[config] = MPI_MARKER
        core_configs.setdefault(config[0], []).insert(0, config)
    return markers, core_configs, config_colors(hybrid)


''' Label of a configuration, e.g. "16×8", or "MPI-only" '''
def config_label(config):
    return 'MPI-only' if config[1]==0 else f'{config[0]}×{config[1]}'


''' Size of a marker shape, so that all shapes look equally large '''
def marker_size(marker, scale=1.):
    return scale*MARKER_SIZE*MARKER_SCALE.get(marker, 1.)


''' Keyword arguments of plot (or Line2D) for a marker: shape, size and line width,
    the markers of LINE_MARKERS drawn with lines, the others filled without edge '''
def marker_style(marker, scale=1.):
    if marker in LINE_MARKERS:
        return {'marker': marker, 'markersize': 0.8*marker_size(marker, scale), 'markeredgewidth': 1.5}
    return {'marker': marker, 'markersize': marker_size(marker, scale), 'markeredgewidth': 0}


''' Plot the points with the marker shape of their configuration (scale: size relative to
    the default) '''
def plot_config_markers(ax, nodes, values, configs, markers, color, scale=1.):
    for nnodes, value, config in zip(nodes, values, configs):
        ax.plot(nnodes, value, alpha=0.8, color=color, **marker_style(markers[config], scale))


''' Invisible legend entry, to fill up or head a column '''
def blank_handle(label=''):
    return mlines.Line2D([], [], ls='', label=label)


''' Legend of the configurations inside the given axes (or figure), with one column
    per number of cores per node. Other keyword arguments are passed to legend. '''
# **kwargs collects the other keyword arguments into a dict, passed on to ax.legend
def add_config_legend(ax, core_configs, markers, loc='lower center', bbox_to_anchor=None, **kwargs):
    # one column per number of cores per node, headed by an invisible handle
    nrows = max(len(configs) for configs in core_configs.values())
    config_handles = []
    for cores in sorted(core_configs):
        config_handles.append(blank_handle(f'{cores} cores/node'))
        for config in core_configs[cores]:
            config_handles.append(mlines.Line2D([], [], color='grey', ls='', label=config_label(config),
                                                **marker_style(markers[config], 0.85)))
        config_handles += [blank_handle('')]*(nrows-len(core_configs[cores]))

    legend = ax.legend(handles=config_handles, title='MPI×OMP', loc=loc, bbox_to_anchor=bbox_to_anchor,
                       ncol=len(core_configs), fontsize=8, title_fontsize=8,
                       handletextpad=0.2, columnspacing=1., labelspacing=0.3, **kwargs)
    # left align the column headers, which have no marker
    for handle, text in zip(legend.legend_handles, legend.get_texts()):
        if handle.get_marker() in ['None', None, '']:
            text.set_position((-15, 0))

    return legend


''' Log2 x-axis labelled with the numbers of nodes '''
def set_nodes_axis(ax, plotted_nodes):
    ax.set_xlabel('number of nodes')
    ax.set_xscale('log', base=2)
    if len(plotted_nodes)>0:
        ax.set_xticks(sorted(plotted_nodes))
        ax.set_xlim(min(plotted_nodes)/1.4, max(plotted_nodes)*1.4)
    ax.xaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.xaxis.set_minor_locator(mticker.NullLocator())


''' Ticks of a logarithmic speedup axis. The labelled ticks are those matplotlib
    chooses automatically for the range of the axis, written as plain numbers
    and with a grid line. Finer unlabelled ticks are added in between, every 0.1
    between 1 and 2 and every 0.5 above (times powers of ten). '''
def set_log_speedup_ticks(ax):
    low, high = ax.get_ylim()
    auto = np.concatenate([mticker.LogLocator(base=10).tick_values(low, high),
                           mticker.LogLocator(base=10, subs='auto').tick_values(low, high)])
    auto = sorted({tick for tick in auto if low<=tick<=high})
    # let matplotlib decide which of these ticks get a label
    formatter = mticker.LogFormatter(labelOnlyBase=False, minor_thresholds=(2, 0.5))
    formatter.set_axis(ax.yaxis)
    formatter.set_locs(auto)
    labelled = [tick for tick in auto if formatter(tick)!='']

    decades = 10.**np.arange(np.floor(np.log10(low)), np.ceil(np.log10(high))+1)
    coefficients = np.concatenate([np.arange(1., 2., 0.1), np.arange(2., 10., 0.5)])
    candidates = sorted({round(decade*c, 10) for decade in decades for c in coefficients if low<=decade*c<=high})
    # an empty band at the top or bottom, wider than the largest step between the labels
    # (e.g. from 1 to 1.3 above 0.5, 0.6, ..., 1): labelled with the fine ticks in it
    if len(labelled)>=2:
        step = max(b/a for a, b in zip(labelled, labelled[1:]))
        if high/labelled[-1]>step:
            labelled += [tick for tick in candidates if tick>labelled[-1]*1.0001 and tick<=high/1.02]
        if labelled[0]/low>step:
            labelled = [tick for tick in candidates if tick<labelled[0]/1.0001 and tick>=low*1.02] + labelled
    fine = sorted(set(candidates) - {round(tick, 10) for tick in labelled})

    ax.yaxis.set_major_locator(mticker.FixedLocator(labelled))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, pos: f'{value:g}'))
    ax.yaxis.set_minor_locator(mticker.FixedLocator(fine))
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())


''' Add some room around the data range, taking into account the (possibly
    logarithmic) scale of the axis. Returns the new limits. '''
def pad_limits(axis, vmin, vmax, margin=0.06):
    transform = axis.get_transform()
    low, high = transform.transform([vmin, vmax])
    pad = margin*(high-low)
    if pad==0:
        pad = margin*max(abs(low), 1.)
    return transform.inverted().transform([low-pad, high+pad])


''' Legend entries (line and marker) of the given configurations, MPI-only included.
    with_markers=False: lines only. '''
def config_handles(configs, markers, colors, with_markers=True):
    handles = []
    for config in configs:
        color = MPI_COLOR if config[1]==0 else colors[config]
        style = marker_style(markers.get(config, MPI_MARKER), 0.85) if with_markers else {}
        handles.append(mlines.Line2D([], [], color=color, label=config_label(config), **style))
    return handles


''' Legend right of the axes, with the given handles '''
def side_legend(ax, handles, title=None):
    return ax.legend(handles=handles, title=title, loc='upper left', bbox_to_anchor=(1.02, 1.),
                     fontsize=8, title_fontsize=8, labelspacing=0.4)


# where the legends go: inside the axes (place_legends_inside), right of them, or nowhere
LEGEND_PLACES = ['inside', 'outside', 'none']
LEGEND_HELP = ('inside: the legends inside the axes, in the corner where they cover the least data '
               '(default); outside: right of the axes; none: no legend')
# distance of the legends to the edges of the axes and between them, in pixels
LEGEND_PAD = 6
# spacing of the points sampled on the lines and bars to find the free corner, in pixels
LEGEND_SAMPLING = 3


''' Points (display coordinates) covered by the data of ax: lines and their markers sampled every
    LEGEND_SAMPLING pixels, bars and other patches filled with a grid of that spacing '''
def data_points(ax):
    points = []
    for line in ax.lines:
        if not line.get_visible():
            continue
        xy = line.get_transform().transform(line.get_xydata())
        xy = xy[np.all(np.isfinite(xy), axis=1)]
        if line.get_linestyle() not in ('None', '', ' ', 'none') and len(xy)>1:
            for a, b in zip(xy[:-1], xy[1:]):
                n = max(int(np.hypot(*(b-a))/LEGEND_SAMPLING), 1)
                points.append(a + np.outer(np.linspace(0., 1., n+1), b-a))
        else:
            points.append(xy)
    for patch in ax.patches:
        if not patch.get_visible():
            continue
        box = patch.get_window_extent()
        xs = np.arange(box.x0, box.x1+LEGEND_SAMPLING, LEGEND_SAMPLING)
        ys = np.arange(box.y0, box.y1+LEGEND_SAMPLING, LEGEND_SAMPLING)
        points.append(np.array(np.meshgrid(xs, ys)).reshape(2, -1).T)
    return np.concatenate(points) if points else np.zeros((0, 2))


''' Set the location (e.g. 'lower left') of an existing legend. Legend.set_loc exists only since
    matplotlib 3.8, older versions have the same in a private method, with the code of the location '''
def set_legend_loc(legend, loc):
    if hasattr(legend, 'set_loc'):
        legend.set_loc(loc)
    else:
        legend._set_loc(legend.codes[loc])


''' Put the legends (made with ax.legend, in order) inside ax where they cover the fewest data points
    (data_points): all in one corner, stacked in a column or side by side in a row, or each in its
    own corner. The axes limits must be final. '''
def place_legends_inside(ax, legends):
    legends = [legend for legend in legends if legend is not None]
    if not legends:
        return
    # all legends but the last (ax.legend_) as artists, so that they all stay
    for legend in legends[:-1]:
        if legend not in ax.artists:
            ax.add_artist(legend)
    fig = ax.figure
    fig.canvas.draw()
    sizes = [(legend.get_window_extent().width, legend.get_window_extent().height) for legend in legends]
    box = ax.get_window_extent()
    points = data_points(ax)

    # lower left corner of every legend in display coordinates, all in one corner (arrangement
    # 'column' or 'row')
    def stacked(corner, arrangement):
        top, right = corner.startswith('upper'), corner.endswith('right')
        x, y, result = (box.x1 if right else box.x0), (box.y1 if top else box.y0), []
        step = (1 if arrangement=='row' and not right or arrangement=='column' and not top else -1)
        # the first legend at the corner, the next ones away from it
        x, y = x + (-LEGEND_PAD if right else LEGEND_PAD), y + (-LEGEND_PAD if top else LEGEND_PAD)
        for w, h in sizes:
            x0 = x - w if right else x
            y0 = y - h if top else y
            result.append((x0, y0))
            if arrangement=='column':
                y += step*(h + LEGEND_PAD)
            else:
                x += step*(w + LEGEND_PAD)
        return result

    # every legend in its own corner (corners: one per legend)
    def spread(corners):
        result = []
        for corner, (w, h) in zip(corners, sizes):
            top, right = corner.startswith('upper'), corner.endswith('right')
            result.append((box.x1-LEGEND_PAD-w if right else box.x0+LEGEND_PAD,
                           box.y1-LEGEND_PAD-h if top else box.y0+LEGEND_PAD))
        return result

    def covered(places):
        count = 0
        boxes = [(x0, y0, x0+w, y0+h) for (x0, y0), (w, h) in zip(places, sizes)]
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            count += np.sum((points[:, 0]>=x0) & (points[:, 0]<=x1) & (points[:, 1]>=y0) & (points[:, 1]<=y1))
            # a legend sticking out of the axes, or overlapping another legend, counts as covering everything
            if x0<box.x0 or y0<box.y0 or x1>box.x1 or y1>box.y1:
                count += len(points)+1
            for a0, b0, a1, b1 in boxes[:i]:
                if x0<a1 and a0<x1 and y0<b1 and b0<y1:
                    count += len(points)+1
        return count

    corners = ['upper left', 'upper right', 'lower left', 'lower right']
    choices = [stacked(corner, arrangement) for arrangement in ('column', 'row') for corner in corners]
    if 1<len(legends)<=len(corners):
        choices += [spread(chosen) for chosen in itertools.permutations(corners, len(legends))]
    best = min(choices, key=covered)
    to_axes = ax.transAxes.inverted()
    for legend, (x0, y0) in zip(legends, best):
        set_legend_loc(legend, 'lower left')
        legend.borderaxespad = 0.
        legend.set_bbox_to_anchor(to_axes.transform((x0, y0)), transform=ax.transAxes)
        legend.get_frame().set_alpha(0.9)


''' Legends (made with ax.legend, in order) right of ax, one under the other from the top '''
def place_legends_outside(ax, legends):
    legends = [legend for legend in legends if legend is not None]
    top = 1.
    for i, legend in enumerate(legends):
        if i<len(legends)-1 and legend not in ax.artists:
            ax.add_artist(legend)
        set_legend_loc(legend, 'upper left')
        legend.set_bbox_to_anchor((1.02, top), transform=ax.transAxes)
        ax.figure.canvas.draw()
        top = ax.transAxes.inverted().transform(legend.get_window_extent().get_points())[0][1] - 0.02


''' Remove the legends (a list, emptied, so that the legends are not passed to save_figure either) '''
def hide_legends(legends):
    for legend in legends:
        if legend is not None:
            legend.remove()
    legends.clear()


''' Legends of ax at their place: 'inside' (place_legends_inside), 'outside' (place_legends_outside)
    or 'none' (hide_legends: the list is emptied). The axes limits must be final. '''
def arrange_legends(ax, legends, place='inside'):
    if place=='none':
        hide_legends(legends)
    elif place=='outside':
        place_legends_outside(ax, legends)
    else:
        place_legends_inside(ax, legends)


''' Save and close a figure, the legends outside of the axes included '''
def save_figure(fig, fig_name, extra_artists=(), dpi=200):
    os.makedirs(os.path.dirname(fig_name) or '.', exist_ok=True)
    fig.savefig(fig_name, bbox_inches='tight', bbox_extra_artists=list(extra_artists), dpi=dpi)
    plt.close(fig)
    print(f'Figure written to {fig_name}')


#--------- Curves of a value per configuration as a function of the number of nodes -----------
# curves: {config: {nodes: value}}, MPI-only included (omp_threads=0)
# best:   {nodes: (value, config)} of the best configuration (MPI-only included)

''' MPI-only curve (thin black line, with crosses unless with_marker=False).
    Returns the plotted nodes and values. '''
# **kwargs collects the other keyword arguments into a dict, passed on to ax.plot (e.g. zorder)
def draw_mpi_curve(ax, curve, with_marker=True, **kwargs):
    nodes = sorted(curve)
    values = [curve[n] for n in nodes]
    style = marker_style(MPI_MARKER, 0.8) if with_marker else {}
    ax.plot(nodes, values, color=MPI_COLOR, lw=1, **style, **kwargs)
    return nodes, values


''' Curve of the best configuration, the marker showing which configuration it is.
    Returns the plotted nodes and values. '''
def draw_best_curve(ax, best, markers, color=BEST_COLOR):
    nodes = sorted(best)
    values = [best[n][0] for n in nodes]
    ax.plot(nodes, values, color=color)
    plot_config_markers(ax, nodes, values, [best[n][1] for n in nodes], markers, color)
    return nodes, values


''' One curve per configuration (MPI-only in black), with the colors and markers of
    the benchmark results (with_markers=False: lines only, more readable with many
    configurations). Returns the plotted nodes and values, and the legend handles. '''
def draw_all_curves(ax, curves, markers, colors, with_markers=True):
    configs = sorted(curves, key=lambda config: (config[1], config[0]))
    all_nodes, all_values = [], []
    # MPI-only drawn last, on top of the other curves (first in the legend)
    for config in configs[1:]+configs[:1] if configs and configs[0][1]==0 else configs:
        if config[1]==0:
            nodes, values = draw_mpi_curve(ax, curves[config], with_marker=with_markers, zorder=3)
        else:
            nodes = sorted(curves[config])
            values = [curves[config][n] for n in nodes]
            ax.plot(nodes, values, color=colors[config], lw=1.2, alpha=0.9)
            if with_markers:
                plot_config_markers(ax, nodes, values, [config]*len(nodes), markers, colors[config])
        all_nodes += nodes
        all_values += values
    return all_nodes, all_values, config_handles(configs, markers, colors, with_markers)


''' Legend entries of the MPI-only and best configuration curves (mpi_marker=False:
    MPI-only without crosses; with_mpi=False: without MPI-only; mpi_ls: line style of MPI-only) '''
def mpi_best_handles(with_best=True, with_mpi=True, mpi_marker=True, mpi_ls='-'):
    handles = []
    if with_mpi:
        style = marker_style(MPI_MARKER, 0.8) if mpi_marker else {}
        handles.append(mlines.Line2D([], [], color=MPI_COLOR, lw=1, ls=mpi_ls, label='MPI-only', **style))
    if with_best:
        handles.append(mlines.Line2D([], [], color=BEST_COLOR, label='best configuration'))
    return handles


''' Write a value (e.g. an efficiency in %) next to the point (x, y), above it if
    offset>0 and below it otherwise '''
def annotate_point(ax, x, y, text, color, offset=4):
    ax.annotate(text, (x, y), textcoords='offset points', xytext=(0, offset), ha='center',
                va='bottom' if offset>0 else 'top', fontsize=9, color=color)


''' Raise the top of a logarithmic y-axis so that the data stay below a legend at the
    top of the axes, with a margin (in axes fraction) between the highest point and
    the bottom of the legend '''
def make_room_for_legend(ax, legend, margin=0.03):
    ax.figure.canvas.draw()
    legend_bottom = ax.transAxes.inverted().transform(legend.get_window_extent().corners()[0])[1] - margin
    low, high = ax.get_ylim()
    if legend_bottom>0:
        ax.set_ylim(low, low*(high/low)**(1/legend_bottom))
