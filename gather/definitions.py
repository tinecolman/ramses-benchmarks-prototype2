'''
What the analysis knows about the setups and the clusters, read from their folders in this
repository, so that adding a setup or a cluster needs no change to the Python code:

  setups/<setup>/analysis.ini        settings of the analysis of the setup (see read_setup), e.g.
                                     the modules shown in the figures
  HPCclusters/<cluster>/cluster_info.sh   CLUSTER_LABEL, the name of the cluster in the figures

The benchmark results are matched by the setup and cluster fields of their folder name (see
results.parse_results_dir). A setup or cluster without these files (e.g. one that has been
removed from the repository, or a cluster folder name with a toolchain suffix) gets the defaults:
no modules, and its folder name as label.
'''

import configparser
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUPS_DIR = os.path.join(REPO, 'setups')
CLUSTERS_DIR = os.path.join(REPO, 'HPCclusters')


''' Settings of the analysis of a setup, from setups/<setup>/analysis.ini, as a dict with
     - modules: {timer: label}, the modules shown separately in the figures (section [modules]),
       in the order of the file; empty without the file or section
     - compute timer: a timer without communication (section [validation]), None if not set
     - particles per coarse cell: number of particles per cell of the coarse grid (section
       [grids in use]), so that the number of particles is that times resolution³; None if not set
    The file is read with configparser: 'key = value' lines, '#' comments on their own line. '''
def read_setup(setup):
    parser = configparser.ConfigParser(delimiters=('=',), interpolation=None)
    # keep the case of the timer names (configparser lowercases the keys by default)
    parser.optionxform = str
    parser.read(os.path.join(SETUPS_DIR, setup, 'analysis.ini'))
    modules = dict(parser['modules']) if parser.has_section('modules') else {}
    compute_timer = parser.get('validation', 'compute timer', fallback=None)
    per_cell = parser.get('grids in use', 'particles per coarse cell', fallback=None)
    return {'modules': modules, 'compute timer': compute_timer,
            'particles per coarse cell': None if per_cell is None else float(per_cell)}


''' Label of a cluster: CLUSTER_LABEL in HPCclusters/<cluster>/cluster_info.sh, None if not set '''
def read_cluster_label(cluster):
    try:
        with open(os.path.join(CLUSTERS_DIR, cluster, 'cluster_info.sh')) as f:
            text = f.read()
    except OSError:
        return None
    # CLUSTER_LABEL="MareNostrum 5", also with single quotes or none
    match = re.search(r'''^\s*CLUSTER_LABEL=(["']?)(.*?)\1\s*(#.*)?$''', text, re.M)
    return match.group(2) if match else None


''' Names of the subfolders of folder that contain the file name '''
def _folders_with(folder, name):
    if not os.path.isdir(folder):
        return []
    return sorted(d for d in os.listdir(folder) if os.path.isfile(os.path.join(folder, d, name)))


# {setup: settings (see read_setup)} of the setups of this repository with an analysis.ini
SETUPS = {setup: read_setup(setup) for setup in _folders_with(SETUPS_DIR, 'analysis.ini')}

# Modules shown separately per setup, as {setup: {module: label}}, module a timer of the logs or a
# group of timings.TIMER_GROUPS; used by the module figures and by --modules. For a setup not
# listed, all timers are in 'other'.
SETUP_MODULES = {setup: settings['modules'] for setup, settings in SETUPS.items() if settings['modules']}

# Names of the clusters in the figures, as {cluster: label} (the folder name is used for the others)
CLUSTER_LABELS = {cluster: label for cluster in _folders_with(CLUSTERS_DIR, 'cluster_info.sh')
                  for label in [read_cluster_label(cluster)] if label}


''' Name of a cluster in the figures: its label, or its folder name if it has none '''
def cluster_label(cluster):
    return CLUSTER_LABELS.get(cluster, cluster)


''' The timer without communication of a setup, in which a slow node shows as one slow process
    (validation/check_slow_runs.py); None if the setup has none '''
def compute_timer(setup):
    return SETUPS.get(setup, {}).get('compute timer')


''' Number of particles of a setup at a resolution: particles per coarse cell × resolution³, for a
    setup that sets it and a numerical resolution; None otherwise '''
def particles_of(setup, reso):
    per_cell = SETUPS.get(setup, {}).get('particles per coarse cell')
    if per_cell is None or not str(reso).isdigit():
        return None
    return int(per_cell*int(reso)**3)
