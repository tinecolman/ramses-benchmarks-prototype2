'''
What the analysis knows about the clusters, read from their folders in this repository, so that
adding a cluster needs no change to the Python code:

  clusters/<cluster>/info.sh              CLUSTER_LABEL, the name of the cluster in the figures

The benchmark results are matched by the setup and cluster fields of their folder name (see
results.parse_results_dir). A cluster without this setting (e.g. one that has been
removed from the repository, or a cluster folder name with a toolchain suffix) gets its folder name
as label.

The timers and the modules of RAMSES are in timer_modules.md (see timings.py).
'''

import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLUSTERS_DIR = os.path.join(REPO, 'clusters')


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


''' Label of a cluster: CLUSTER_LABEL in clusters/<cluster>/info.sh, None if not set '''
def read_cluster_label(cluster):
    return read_shell_variable(os.path.join(CLUSTERS_DIR, cluster, 'info.sh'), 'CLUSTER_LABEL')


''' Names of the subfolders of folder that contain the file name '''
def _folders_with(folder, name):
    if not os.path.isdir(folder):
        return []
    return sorted(d for d in os.listdir(folder) if os.path.isfile(os.path.join(folder, d, name)))


# Names of the clusters in the figures, as {cluster: label} (the folder name is used for the others)
CLUSTER_LABELS = {cluster: label for cluster in _folders_with(CLUSTERS_DIR, 'info.sh')
                  for label in [read_cluster_label(cluster)] if label}


''' Name of a cluster in the figures: its label, or its folder name if it has none '''
def cluster_label(cluster):
    return CLUSTER_LABELS.get(cluster, cluster)

