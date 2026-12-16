'''
Tables of the SPACE report D2.9: total run time of the starting commit of SPACE (dev2024-10,
7308417b) and of the final SPACE release (SPACE-v1.0), and the speedup (time of dev2024-10 divided
by that of SPACE-v1.0), one row per number of nodes. One table per machine (MareNostrum 5,
MeluXina, LUMI), the setups next to each other (sedov 1024, cosmo 1024, galaxy highres), the speedup
in bold. An entry without data is '-'.

The folders are those of comparisons.py (COMPARISONS), and SPACE-v1.0 only (FINAL) for MareNostrum
5 galaxy. SPACE-v1.0 is f5b7b39b, except MeluXina sedov and cosmo (e9846974).

By default, the time of SPACE-v1.0 is that of its best configuration on every number of nodes
(MPI-only included), dev2024-10 being MPI-only (it has no OpenMP runs). --mpi takes MPI-only for
SPACE-v1.0 too.

Writes, in outdir, one LaTeX table per machine (runtime_<cluster>.tex, a
table environment with caption and label, the columns named after the commits), and all tables in one markdown file to check them (runtime_tables.md).

Examples:
    python studies/space-report-D2-9/runtime_tables.py -o studies/space-report-D2-9
    python studies/space-report-D2-9/runtime_tables.py -o studies/space-report-D2-9 --mpi
'''

import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'analysis'), os.path.join(HERE, '..', '..', 'gather'), HERE]
from timings import best_time, is_mpi_only  # noqa: E402
import strong_scaling  # noqa: E402
from execution_time import time_text  # noqa: E402
from comparisons import ARCHIVE, REFERENCE, FINAL, COMPARISONS, CLUSTER_LABELS  # noqa: E402

SETUPS = [('sedov', '1024'), ('cosmo', '1024'), ('galaxy', 'highres')]
CLUSTERS = ['marenostrum', 'meluxina', 'lumi']
# SPACE-v1.0 folder of every (cluster, setup): f5b7b39b, unless COMPARISONS says otherwise
FINAL_FOLDERS = {(cluster, setup): FINAL for cluster in CLUSTERS for setup, reso in SETUPS}
FINAL_FOLDERS.update({(cluster, setup): folder for setup, reso, cluster, folder in COMPARISONS})
# (cluster, setup) with a dev2024-10 folder to compare with
WITH_REFERENCE = {(cluster, setup) for setup, reso, cluster, folder in COMPARISONS}
OLD_COMMIT = REFERENCE.split('_')[-1]
SETUPS_DIR = os.path.join(HERE, '..', '..', 'setups')


''' Number of steps of a setup at a resolution (nstepmax of its namelist), None if not found '''
def number_of_steps(setup, reso):
    try:
        text = open(os.path.join(SETUPS_DIR, setup, f'{setup}_{reso}.nml')).read()
    except OSError:
        return None
    match = re.search(r'^\s*nstepmax\s*=\s*(\d+)', text, re.M | re.I)
    return int(match.group(1)) if match else None


''' Total time {nodes: time} of a folder at a resolution: the best configuration on every number of
    nodes, or MPI-only with mpi; {} without the folder or the resolution '''
def folder_times(results_dir, reso, mpi):
    if not os.path.isdir(results_dir):
        print('[D2.9] no benchmark results', results_dir)
        return {}
    times = strong_scaling.load(results_dir).get(reso, {})
    if mpi:
        times = {c: t for c, t in times.items() if is_mpi_only(c)}
    return {n: t for n, (t, c) in best_time(times).items() if np.isfinite(t)}


''' Times of both versions on every machine for a setup: {cluster: (old {nodes: time}, new {nodes: time})} '''
def setup_times(archive, setup, reso, mpi):
    data = {}
    for cluster in CLUSTERS:
        old = (folder_times(os.path.join(archive, f'{REFERENCE}_{cluster}_{setup}'), reso, True)
               if (cluster, setup) in WITH_REFERENCE else {})
        new = folder_times(os.path.join(archive, f'{FINAL_FOLDERS[(cluster, setup)]}_{cluster}_{setup}'), reso, mpi)
        data[cluster] = (old, new)
    return data


''' The rows of the table of a machine: [nodes, then per setup: old time, new time, speedup], '-'
    where no data; data: [(old {nodes: time}, new {nodes: time})] in the order of the setups '''
def table_rows(data):
    rows = []
    for n in sorted({n for old, new in data for n in list(old)+list(new)}):
        row = [str(n)]
        for old, new in data:
            row += [time_text(old[n]) if n in old else '-', time_text(new[n]) if n in new else '-',
                    f'{old[n]/new[n]:.2f}' if n in old and n in new else '-']
        rows.append(row)
    return rows


''' A row in LaTeX, the speedups in bold '''
def latex_row(row):
    cells = [rf'{{\bf {c}}}' if i>0 and i%3==0 and c!='-' else c for i, c in enumerate(row)]
    return '         ' + ' & '.join(cells) + r' \\ \hline'


''' LaTeX table of a machine, the setups next to each other, in the format of the report;
    commits: [(old, new)] per setup '''
def latex_table(rows, cluster, commits, mpi):
    titles = []
    for setup, reso in SETUPS:
        titles.append(rf'\textbf{{{setup.upper()}}} time [s]')
    final = 'MPI-only' if mpi else r'the best MPI$\times$OpenMP configuration'
    news = ', '.join(dict.fromkeys(c[1] for c in commits))
    caption = (f'Runtime on {CLUSTER_LABELS[cluster]} before SPACE (commit {commits[0][0]}, MPI-only) and with '
               f'the final SPACE version (commit {news}, {final}), and speedup.')
    lines = [r'\begin{table}[H]', r'    \centering', r'    \begin{tabular}{|c|' + 'c|c|c|'*len(SETUPS) + r'} \hline',
             rf'      {{\bf {CLUSTER_LABELS[cluster]}}} & '
             + ' & '.join(rf'\multicolumn{{3}}{{|c|}}{{{t}}}' for t in titles) + r'\\ \hline',
             r'      nodes & ' + ' & '.join(f'{old} & {new} & speedup' for old, new in commits) + r' \\ \hline']
    lines += [latex_row(row) for row in rows]
    lines += [r'    \end{tabular}', f'    \\caption{{{caption}}}',
              f'    \\label{{tab:runtime_{cluster}{"_mpi" if mpi else ""}}}', r'\end{table}', '']
    return '\n'.join(lines)


def markdown_table(rows, commits):
    header = ['nodes'] + [f'{setup} {what}' for (setup, reso), (old, new) in zip(SETUPS, commits)
                          for what in (f'{old} [s]', f'{new} [s]', 'speedup')]
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|'*len(header)]
    lines += ['| ' + ' | '.join(row) + ' |' for row in rows]
    return '\n'.join(lines) + '\n'


''' The tables of all machines, written to outdir. Returns the file names. '''
def make_tables(archive=ARCHIVE, outdir='.', mpi=False):
    os.makedirs(outdir, exist_ok=True)
    suffix = '_mpi' if mpi else ''
    what = 'MPI-only for both versions' if mpi else 'best configuration of SPACE-v1.0, dev2024-10 MPI-only'
    overview = [f'# Total run time of dev2024-10 (before) and SPACE-v1.0 (final), and speedup\n\n{what}.\n']
    names = []
    data = {(setup, reso): setup_times(archive, setup, reso, mpi) for setup, reso in SETUPS}
    for cluster in CLUSTERS:
        commits = [(OLD_COMMIT, FINAL_FOLDERS[(cluster, setup)].split('_')[-1]) for setup, reso in SETUPS]
        rows = table_rows([data[s][cluster] for s in SETUPS])
        name = os.path.join(outdir, f'runtime_{cluster}{suffix}.tex')
        with open(name, 'w') as out:
            out.write(latex_table(rows, cluster, commits, mpi))
        print('Table written to', name)
        names.append(name)
        overview.append(f'## {CLUSTER_LABELS[cluster]}\n\n' + markdown_table(rows, commits))
    name = os.path.join(outdir, f'runtime_tables{suffix}.md')
    with open(name, 'w') as out:
        out.write('\n'.join(overview))
    print('Overview written to', name)
    return names + [name]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('-o', '--outdir', default=HERE, help='folder for the tables (default: this study folder)')
    parser.add_argument('--mpi', action='store_true', help='MPI-only for SPACE-v1.0 too (default: best configuration)')
    args = parser.parse_args()
    make_tables(args.archive, args.outdir, args.mpi)
