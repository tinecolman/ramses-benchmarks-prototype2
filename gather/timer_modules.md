# RAMSES timers and modules

The analysis scripts read this file to sum the timers of the RAMSES log into modules, e.g.
`particles - move` and `particles - synchro` into `particles - update`. The figures with modules
(time per module, `--modules`, gain decomposition, ...) show every module that takes at least 5% of
the total time in some run of the figure; the other timers are summed into `other`.
See [Timers](../doc/analysis/timers.md).

RAMSES versions name their timers differently: list every name here, old and new, with the module it
belongs to. A timer that is not listed goes to the module named by the part of its name before ` - `
(e.g. `rt - chemistry` to `rt`), or to a module of its own name, with a warning.

To group the timers differently, copy this file, change it, and give it to the scripts with
`--timer-table my_table.md` (in Python: `timings.use_timer_table('my_table.md')`).

## Modules

The modules in the order in which they are stacked in the figures (bottom first) and listed in the
legends, with their color. One hue per part of the code: blue for hydro, green for gravity, orange
for particles, yellow for the AMR. A module without a color here gets one of the extra colors.

| module | color |
|---|---|
| hydro - godunov | #1f4e9c |
| hydro - communication | #6fa8dc |
| hydro - state copy | #0b8a8a |
| hydro - upload | #9fc5e8 |
| gravity | #1b5e20 |
| gravity - multigrid | #2e7d32 |
| gravity - cg | #43a047 |
| gravity - rho (CIC) | #8bc34a |
| gravity - force | #66bb6a |
| gravity - save phi | #a5d6a7 |
| gravity - hydro | #c5e1a5 |
| gravity - boundaries | #dcedc8 |
| particles | #bf360c |
| particles - update | #e65100 |
| particles - book keeping | #f5a35c |
| amr - refine | #b8860b |
| amr - coarse levels | #e6c35c |
| amr - flag | #c49c94 |
| load balance | #8c564b |
| courant | #e87ba4 |
| cooling | #e34948 |
| feedback | #6250d6 |
| io | #7f7f7f |

## Timers

The timer as written in the RAMSES log, its module, and its kind:
- `compute`: pure computation, without communication between the MPI processes. A slow node
  shows in these timers as one slow process (used by `validation/check_slow_runs.py`).
- `communication`: exchange of data between the MPI processes.
- `mixed`: both, or not known.

| timer | module | kind |
|---|---|---|
| hydro - godunov | hydro - godunov | compute |
| hydro - ghostzones | hydro - communication | communication |
| hydro - rev ghostzones | hydro - communication | communication |
| hydro - set uold | hydro - state copy | compute |
| hydro - set unew | hydro - state copy | compute |
| hydro upload fine | hydro - upload | mixed |
| poisson | gravity | mixed |
| poisson - phi multigrid | gravity - multigrid | mixed |
| poisson - phi cg | gravity - cg | mixed |
| rho | gravity - rho (CIC) | mixed |
| poisson - rho | gravity - rho (CIC) | mixed |
| poisson - force | gravity - force | mixed |
| poisson - save phi | gravity - save phi | mixed |
| poisson - hydro | gravity - hydro | mixed |
| poisson - boundaries | gravity - boundaries | mixed |
| particles | particles | mixed |
| particles - move | particles - update | compute |
| particles - synchro | particles - update | compute |
| particles - make tree | particles - book keeping | mixed |
| particles - merge tree | particles - book keeping | mixed |
| particles - kill tree | particles - book keeping | mixed |
| refine | amr - refine | mixed |
| coarse levels | amr - coarse levels | mixed |
| flag | amr - flag | mixed |
| load balance | load balance | mixed |
| courant | courant | mixed |
| cooling | cooling | compute |
| feedback | feedback | mixed |
| io | io | mixed |
