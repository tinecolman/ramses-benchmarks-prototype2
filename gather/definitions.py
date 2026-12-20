'''
What the analysis knows about the setups and the clusters, read from their folders in this
repository, so that adding a setup or a cluster needs no change to the Python code:

  HPCclusters/<cluster>/cluster_info.sh   CLUSTER_LABEL, the name of the cluster in the figures
  setups/<setup>/scaling_config.sh        PARTICLES_PER_COARSE_CELL, for the number of particles
                                          shown as a reference in the grids in use figures

The benchmark results are matched by the setup and cluster fields of their folder name (see
results.parse_results_dir). A setup or cluster without these settings (e.g. one that has been
removed from the repository, or a cluster folder name with a toolchain suffix) gets the defaults:
its folder name as label, no number of particles.

The timers and the modules of RAMSES are in timer_modules.md (see timings.py).
'''

import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUPS_DIR = os.path.join(REPO, 'setups')
CLUSTERS_DIR = os.path.join(REPO, 'HPCclusters')


''' Value of the bash variable name set in the file path, e.g. CLUSTER_LABEL="MareNostrum 5" (also
    with single quotes or none), None if the file or the variable is absent '''
def read_shell_variable(path, name):
    try:
        with open(path) as f:
            text = f.read()
    except OSError:
        return None
    match = re.search(rf'''^\s*{name}=(["']?)(.*?)\1\s*(#.*)?$''', text, re.M)
    return match.group(2) if match else None


''' Label of a cluster: CLUSTER_LABEL in HPCclusters/<cluster>/cluster_info.sh, None if not set '''
def read_cluster_label(cluster):
    return read_shell_variable(os.path.join(CLUSTERS_DIR, cluster, 'cluster_info.sh'), 'CLUSTER_LABEL')


''' Names of the subfolders of folder that contain the file name '''
def _folders_with(folder, name):
    if not os.path.isdir(folder):
        return []
    return sorted(d for d in os.listdir(folder) if os.path.isfile(os.path.join(folder, d, name)))


# Names of the clusters in the figures, as {cluster: label} (the folder name is used for the others)
CLUSTER_LABELS = {cluster: label for cluster in _folders_with(CLUSTERS_DIR, 'cluster_info.sh')
                  for label in [read_cluster_label(cluster)] if label}


''' Name of a cluster in the figures: its label, or its folder name if it has none '''
def cluster_label(cluster):
    return CLUSTER_LABELS.get(cluster, cluster)


''' Number of particles of a setup at a resolution: PARTICLES_PER_COARSE_CELL of
    setups/<setup>/scaling_config.sh × resolution³, for a numerical resolution; None otherwise '''
def particles_of(setup, reso):
    per_cell = read_shell_variable(os.path.join(SETUPS_DIR, setup, 'scaling_config.sh'), 'PARTICLES_PER_COARSE_CELL')
    if per_cell is None or not str(reso).isdigit():
        return None
    return int(float(per_cell)*int(reso)**3)
