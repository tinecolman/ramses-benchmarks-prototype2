'''
Shared definitions of the SPACE report D2.9 (runtime_tables.py, module_tables.py,
version_speedup_multiplot.py, version_strong_scaling.py, version_weak_scaling.py): the benchmark
results compared, the starting commit of SPACE (dev2024-10, 7308417b) against the final SPACE release
(SPACE-v1.0), and the modules of the module tables.

The comparisons (COMPARISONS):
  MareNostrum 5: sedov 1024, cosmo 1024 (SPACE-v1.0: f5b7b39b)
  MeluXina     : sedov 1024, cosmo 1024 (SPACE-v1.0: e9846974), galaxy highres (f5b7b39b)
  LUMI         : sedov 1024, cosmo 1024, galaxy highres (f5b7b39b; dev2024-10 run in December 2026,
                 galaxy with a larger ngridtot or ngridmax from 8 nodes)
Left out: Leonardo (no dev2024-10 runs), Discoverer (no SPACE-v1.0 runs), MareNostrum 5 galaxy (the
only dev2024-10 run, marenostrum-intelx, was built with another compiler, mpiifx: the figures show
SPACE-v1.0 only, from FINAL), and the MeluXina runs of dev2024-10 rebuilt with the toolchain of
November 2025.

The modules are sums of timers valid for both versions (see SETUP_TIMERS): dev2024-10 (7308417b)
has fewer timers than SPACE-v1.0, which split them up (amr/amr_step.f90 of both commits):
  poisson   -> poisson - phi multigrid, phi cg, force, save phi, hydro, boundaries
  rho       -> poisson - rho
  particles -> particles - make tree, kill tree, merge tree, synchro, move
The hydro timers, refine, load balance and coarse levels have the same names in both versions.
'other' is the time of all timers outside the modules. The particles cannot be split into update
and book keeping as in the module figures: dev2024-10 has a single particles timer.
'''

import os
import sys

# the figure scripts are in ../../openmp, the data reading in ../../gather
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(REPO, 'analysis'), os.path.join(REPO, 'gather')]
from timings import Other, module_of  # noqa: E402

ARCHIVE = os.path.join(os.path.expanduser('~'), 'Dropbox', 'SPACE', 'BENCHMARK_ARCHIVE')
# dev2024-10 folder without cluster and setup
REFERENCE = 'RAMSES_bench_dev2024-10/benchmark_dev_2024-10-17_7308417b'
# SPACE-v1.0 folder without cluster and setup, where there is no comparison (MareNostrum 5 galaxy)
FINAL = 'RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-10-14_f5b7b39b'
# (setup, resolution, cluster, SPACE-v1.0 folder without cluster and setup)
COMPARISONS = [
    ('sedov', '1024', 'marenostrum', FINAL),
    ('cosmo', '1024', 'marenostrum', FINAL),
    ('sedov', '1024', 'meluxina', 'RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-05-20_e9846974'),
    ('cosmo', '1024', 'meluxina', 'RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-05-20_e9846974'),
    ('galaxy', 'highres', 'meluxina', FINAL),
    ('sedov', '1024', 'lumi', FINAL),
    ('cosmo', '1024', 'lumi', FINAL),
    ('galaxy', 'highres', 'lumi', FINAL),
]
CLUSTER_LABELS = {'marenostrum': 'MareNostrum 5', 'meluxina': 'MeluXina', 'lumi': 'LUMI'}

# timers of both versions summed into one module: the dev2024-10 name first
GRAVITY = ['poisson', 'poisson - phi multigrid', 'poisson - phi cg', 'poisson - force', 'poisson - save phi',
           'poisson - hydro', 'poisson - boundaries']
RHO = ['rho', 'poisson - rho']
PARTICLES = ['particles', 'particles - make tree', 'particles - kill tree', 'particles - merge tree',
             'particles - synchro', 'particles - move']

# the modules of every setup, {label: timer or list of timers} (see timings.timer_specs);
# hydro - communication and hydro - state copy are modules of gather/timer_modules.md
SETUP_TIMERS = {
    'sedov': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'hydro - state copy': 'hydro - state copy',
        'amr - coarse levels': 'coarse levels',
    },
    'cosmo': {
        'gravity': GRAVITY,
        'gravity - rho (CIC)': RHO,
        'particles': PARTICLES,
        'amr - coarse levels': 'coarse levels',
    },
    'galaxy': {
        'hydro - godunov': 'hydro - godunov',
        'hydro - communication': 'hydro - communication',
        'gravity': GRAVITY,
        'gravity - rho (CIC)': RHO,
        'particles': PARTICLES,
        'amr - refine': 'refine',
        'load balance': 'load balance',
        'amr - coarse levels': 'coarse levels',
    },
}


''' The timers of a setup for version_speedup: the total time, the modules of SETUP_TIMERS, and
    'other', all timers outside the modules (timings.Other, compared after grouping into the modules
    of gather/timer_modules.md) '''
def setup_timers(setup):
    modules = SETUP_TIMERS[setup]
    names = [n for timer in modules.values() for n in ([timer] if isinstance(timer, str) else timer)]
    timers = {'total': 'total'}
    timers.update(modules)
    timers['other'] = Other(sorted({module_of(n) for n in names}))
    return timers
