[Home](../../README.md) › [Analysing benchmark results](README.md) › Making multi-panel figures

# Making multi-panel figures

Each figure script makes one figure from one benchmark results folder (or a few). To combine
several of them in one figure, for example one panel per cluster or per setup, write a short
Python script that uses the functions of the figure scripts:
- a **load** function reads the logs of one benchmark results folder and returns the times per
  resolution;
- a **draw** function draws one panel in an axes you give it.

You only take care of the layout: the axes, the titles, the shared legends and colorbars. The
times, outlier filter and styles are then the same as in the single figures. The paper figures in
`studies/openmp-paper-2026/` are made this way and are larger examples.


## Contents

- [Setting up the script](#setting-up-the-script)
- [Examples per figure](#examples-per-figure)
- [Loading and drawing functions](#loading-and-drawing-functions)
- [Tips](#tips)


## Setting up the script

The figure scripts are in `analysis/`, and the shared functions they use in `gather/`. Add both
folders to the Python path at the top of your script, wherever it is:

```python
import os, sys
REPO = os.path.expanduser('~/Codes/ramses-benchmarks')   # your copy of the repository
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
```

The load functions return dicts keyed by resolution. The resolutions are strings, e.g. `'1024'`.


## Examples per figure

Every figure page has a section "In a multi-panel figure" with an example script and its figure:

| Figure | Example |
|---|---|
| [Time per module](timer_breakdown.md#in-a-multi-panel-figure) | one panel per setup with one legend, as in the paper; MPI-only and the best configuration side by side |
| [Strong scaling](strong_scaling.md#in-a-multi-panel-figure) | one panel per setup, the clusters as colors, best and MPI-only, as in the paper |
| [Weak scaling](weak_scaling.md#in-a-multi-panel-figure) | the same for weak scaling |
| [Combined scaling](scaling_combo.md#in-a-multi-panel-figure) | one panel per cluster, colors and markers shared |
| [OpenMP speedup](openmp_speedup.md#in-a-multi-panel-figure) | the best configuration of three clusters in one panel, one panel per setup |
| [OpenMP configurations](openmp_configs.md#in-a-multi-panel-figure) | one heatmap per cluster, one colorbar |
| [Gain decomposition](gain_decomposition.md#in-a-multi-panel-figure) | one panel per cluster, shared range and legends, as in the paper |
| [Version speedup](version_speedup.md#in-a-multi-panel-figure) | one panel per setup, the clusters as colors |
| [Version evolution](version_evolution.md#in-a-multi-panel-figure) | a grid of setups × clusters, like the old EuroHPC dashboard |


## Loading and drawing functions

The main functions of every figure script. Their docstrings in the scripts give the details;
`config_times` is `{(MPI per node, OMP threads): {nodes: time}}`, with OMP 0 for MPI-only.

| Script | Load | Draw |
|---|---|---|
| `inspect_runs` | `load(results_dir, timer, runs)`: `{reso: config_repeats}` | `draw(ax_time, ax_rel, repeats, color, threshold)`: the repeats of one configuration, `{nodes: (times, total times)}` |
| `openmp_speedup` | `load(results_dir, timer, runs)`: `{reso: config_speedups}` | `draw_best(ax, speedups, markers, color, ls)`: the best configuration; `best_config(speedups)`: its nodes, speedups and configurations |
| `openmp_configs` | `load(results_dir, timer, runs)`: `{reso: config_times}`; `load_modules(results_dir, runs)`: `{reso: {module: config_times}}` | `draw(ax, times)`: one heatmap with stars, returns the image and the colorbar ticks and labels; for panels sharing rows and columns, `speedup_grids({name: config_times})`, then `draw_grid(ax, grids[name], nodes, configs)` and `draw_stars` |
| `strong_scaling` | `load(results_dir, timer, runs)`: `{reso: config_times}` | `draw(ax, times, config, ax_eff, color=...)`: the curves of one folder at one resolution (several folders in one panel possible), then `finish_panel(ax, curves, ax_eff)`: ideal line and axes |
| `execution_time` | `strong_scaling.load(results_dir, timer, runs)`: `{reso: config_times}` | `draw(ax, times, config, color=...)`: the times of one folder at one resolution, then `finish_panel(ax, curves)`: axes |
| `weak_scaling` | `load(results_dir, timer, runs)`: `({reso: config_times}, weak scaling series)` | `draw(ax, loaded, config, color=...)`: the efficiencies of one folder along its series, then `finish_panel(ax, curves)`: 100% line and axes |
| `scaling_combo` | `load(results_dir, timer, runs)`: `{reso: config_times}` | `curves(times, config)` on the whole load result, then `draw(ax, reso_curves, markers, colors)` |
| `version_speedup` | `strong_scaling.load` per version | `draw(ax, ref_times, times, config, color=..., markers=...)`: one folder compared with the reference, then `finish_panel(ax, curves, ylabel)`: line at 1 and axes |
| `version_evolution` | `strong_scaling.load` per version | `evolution_lines(data, select, reso, config, show_mpi=False)`, then `draw(ax, ax_s, lines, config, colors, markers)` and `finish_axes(ax, ax_s, labels, times, speedups, ylabel)` |
| `timer_breakdown` | `load(results_dir, runs)`: `{reso: config_module_times}` | `mpi_shares(times)` or `best_shares(times)`, then `draw(ax, nodes, shares, colors, configs, all_nodes)` |
| `gain_decomposition` | `load(results_dir, runs, excluded_threads, timers)`: `{reso: (nodes, configs, net, gains)}` | `draw(ax, nodes, configs, net, gains, colors, markers, all_nodes)`, then `set_gain_axes` with the range of all panels |
| `memory` | `load(results_dir, timer, runs)`: `{reso: {'memory', 'times'}}` | `draw(ax, value_curves(memory, times, config), colors, markers)`, with `memory_styles` for the colors and markers |
| `grids_in_use`, `particles_in_use` | `grids_in_use.load(results_dir, timer, runs)`: `{reso: {'fill', 'mesh', 'times'}}` | `grids_in_use.draw_panel(ax, results, kind, reference, reference_label, config, colors, markers)`, kind `'grids'` or `'particles'` |

Shared helpers in `analysis/style.py`: `results_styles` (markers of the configurations),
`add_config_legend`, `plot_config_markers`, `set_nodes_axis` (log₂ axis of the number of nodes),
`set_log_speedup_ticks`, `save_figure`. In `gather/results.py`: `load_results` (read the logs once),
`CLUSTER_LABELS`. In `gather/timings.py`: `config_times`, `run_time` and the [timers](timers.md).


## Tips

- **Read the logs once:** `runs = results.load_results(results_dir)`, then pass `runs=runs` to
  several load functions of the same folder.
- **Timers:** the load functions with a `timer` argument take a timer, a module or a sum, as `-t`
  (see [working with timers](timers.md)).
- **Same x-axis in all panels:** the draw functions with `all_nodes` take the numbers of nodes of
  all panels, so that the panels line up; otherwise use `set_nodes_axis` on the union of the
  plotted nodes, or `sharex=True`.
- **Same markers in all panels:** choose them once from all data (`results_styles`), as in the
  [OpenMP speedup example](openmp_speedup.md#in-a-multi-panel-figure); there are not enough marker shapes for all configurations of several clusters, so
  choose them from the configurations that are drawn.
- **Same y-axis:** `sharey=True` only if the panels have the same quantity and, for heatmaps, the
  same rows.
