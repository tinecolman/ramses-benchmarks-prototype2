'''
Tables of the SPACE report D2.9: speedup of every module of the final SPACE release (SPACE-v1.0)
with respect to the starting commit of SPACE (dev2024-10, 7308417b), without the total time (see
runtime_tables.py for it). One table per machine: sedov 1024 and cosmo 1024 next to each other,
galaxy highres under them, the same modules in the same columns (MeluXina and LUMI; MareNostrum 5 has no galaxy comparison). One row per
number of nodes, '-' where there is no data.

The comparisons, modules and speedups are those of comparisons.py (COMPARISONS,
SETUP_TIMERS, 'other' = all timers outside the modules), with short column names (SHORT_NAMES), some columns left
out (DROPPED).
By default the best configuration of SPACE-v1.0 on every number of nodes is compared with
dev2024-10 (MPI-only); --mpi compares MPI-only with MPI-only.

Writes, in outdir, module_speedup_<cluster>.tex (a table environment with caption and label) and
all tables in one markdown file to check them (module_speedup_tables.md).

Examples:
    python studies/space-report-D2-9/module_tables.py
    python studies/space-report-D2-9/module_tables.py --mpi
'''

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'analysis'), os.path.join(HERE, '..', '..', 'gather'), HERE]
import version_speedup  # noqa: E402
from comparisons import ARCHIVE, REFERENCE, COMPARISONS, CLUSTER_LABELS, setup_timers  # noqa: E402

# machines and their setups: [row of setups next to each other, ...]
TABLES = {
    'meluxina': [[('sedov', '1024'), ('cosmo', '1024')], [('galaxy', 'highres')]],
    'marenostrum': [[('sedov', '1024'), ('cosmo', '1024')]],
    'lumi': [[('sedov', '1024'), ('cosmo', '1024')], [('galaxy', 'highres')]],
}
# column names in the tables (the names of comparisons.SETUP_TIMERS otherwise)
SHORT_NAMES = {'hydro - godunov': 'godunov', 'hydro - communication': 'comm', 'hydro - state copy': 'state copy',
               'gravity - rho (CIC)': 'rho', 'amr - coarse levels': 'coarse levels', 'amr - refine': 'refine'}

# columns left out of the tables, per setup (names of comparisons.SETUP_TIMERS)
DROPPED = {'sedov': ['hydro - state copy', 'amr - coarse levels', 'other'],
           'cosmo': ['amr - coarse levels', 'other'],
           'galaxy': ['other']}


''' Speedup of the modules of a setup on a machine: (module names, {nodes: [speedup texts]}), the
    total time left out; None without a comparison or data '''
def module_speedups(archive, cluster, setup, reso, config):
    folder = next((f for s, r, c, f in COMPARISONS if (s, r, c)==(setup, reso, cluster)), None)
    if folder is None:
        print(f'[D2.9] no comparison for {setup} {reso} on {cluster}')
        return None
    dirs = [os.path.join(archive, f'{REFERENCE}_{cluster}_{setup}'), os.path.join(archive, f'{folder}_{cluster}_{setup}')]
    missing = [d for d in dirs if not os.path.isdir(d)]
    if missing:
        print('[D2.9] missing, left out:', ' '.join(missing))
        return None
    tables = version_speedup.table(dirs, config, [reso], setup_timers(setup), show_mpi=False, with_configs=False)
    if reso not in tables:
        print(f'[D2.9] no runs to compare: {setup} {reso} on {cluster}')
        return None
    columns, rows = tables[reso]
    keep = [i for i, c in enumerate(columns) if i>0 and c!='total time' and c not in DROPPED.get(setup, [])]
    return [SHORT_NAMES.get(columns[i], columns[i]) for i in keep], {int(row[0]): [row[i] for i in keep] for row in rows}


''' A block of setups next to each other: (header cells, rows), the rows [nodes, cells...] for every
    number of nodes of any setup; blocks: [(setup, (names, {nodes: cells}))] '''
def block_rows(blocks):
    nodes = sorted({n for setup, (names, values) in blocks for n in values})
    rows = []
    for n in nodes:
        row = [str(n)]
        for setup, (names, values) in blocks:
            row += values.get(n, ['-']*len(names))
        rows.append(row)
    return rows


''' LaTeX table of a machine; layout: [[(setup, (names, values)), ...] per row of setups] '''
def latex_table(cluster, layout, mpi):
    # one tabular, the rows of setups one under the other, padded with empty cells to the widest, so
    # that the same modules are in the same column (e.g. galaxy under sedov and cosmo); no line between
    # the numbers of nodes
    width = max(sum(len(names) for setup, (names, values) in blocks) for blocks in layout)
    lines = [r'\begin{table}[H]', r'    \centering',
             r'    \begin{tabular}{|c|' + 'c|'*width + r'} \hline']
    for i, blocks in enumerate(layout):
        # the empty columns as one cell, without inner borders
        empty = width - sum(len(names) for setup, (names, values) in blocks)
        pad = [rf'\multicolumn{{{empty}}}{{c|}}{{}}'] if empty else []
        first = rf'{{\bf {CLUSTER_LABELS[cluster]}}}' if i==0 else ''
        lines.append('      ' + ' & '.join([first] + [rf'\multicolumn{{{len(names)}}}{{|c|}}{{\textbf{{{setup.upper()}}} speedup}}'
                                                     for setup, (names, values) in blocks] + pad) + r' \\ \hline')
        lines.append('      ' + ' & '.join(['nodes'] + [n for setup, (names, values) in blocks for n in names] + pad)
                     + r' \\ \hline')
        lines += ['         ' + ' & '.join(row + pad) + r' \\' for row in block_rows(blocks)]
        lines[-1] += r' \hline'
    lines.append(r'    \end{tabular}')
    final = 'MPI-only' if mpi else r'the best MPI$\times$OpenMP configuration'
    caption = (f'Speedup of every module on {CLUSTER_LABELS[cluster]} of the final SPACE version ({final}) with '
               f'respect to the version before SPACE (commit 7308417b, MPI-only).')
    lines += [f'    \\caption{{{caption}}}',
              f'    \\label{{tab:module_speedup_{cluster}{"_mpi" if mpi else ""}}}', r'\end{table}', '']
    return '\n'.join(lines)


def markdown_table(blocks):
    header = ['nodes'] + [f'{setup} {n}' for setup, (names, values) in blocks for n in names]
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|'*len(header)]
    lines += ['| ' + ' | '.join(row) + ' |' for row in block_rows(blocks)]
    return '\n'.join(lines) + '\n'


''' The tables of all machines, written to outdir. Returns the file names. '''
def make_tables(archive=ARCHIVE, outdir=HERE, mpi=False):
    os.makedirs(outdir, exist_ok=True)
    config = 'mpi' if mpi else 'best'
    suffix = '_mpi' if mpi else ''
    what = 'MPI-only compared with MPI-only' if mpi else 'best configuration of SPACE-v1.0 compared with dev2024-10'
    overview = [f'# Speedup per module of SPACE-v1.0 with respect to dev2024-10\n\n{what}.\n']
    names = []
    for cluster, setup_rows in TABLES.items():
        layout = []
        for setups in setup_rows:
            blocks = [(setup, s) for setup, reso in setups
                      if (s := module_speedups(archive, cluster, setup, reso, config)) is not None]
            if blocks:
                layout.append(blocks)
        if not layout:
            continue
        name = os.path.join(outdir, f'module_speedup_{cluster}{suffix}.tex')
        with open(name, 'w') as out:
            out.write(latex_table(cluster, layout, mpi))
        print('Table written to', name)
        names.append(name)
        overview += [f'## {CLUSTER_LABELS[cluster]}\n'] + [markdown_table(blocks) for blocks in layout]
    name = os.path.join(outdir, f'module_speedup_tables{suffix}.md')
    with open(name, 'w') as out:
        out.write('\n'.join(overview))
    print('Overview written to', name)
    return names + [name]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--archive', default=ARCHIVE, help=f'folder with the benchmark results (default: {ARCHIVE})')
    parser.add_argument('-o', '--outdir', default=HERE, help='folder for the tables (default: this study folder)')
    parser.add_argument('--mpi', action='store_true', help='compare MPI-only with MPI-only (default: best configuration)')
    args = parser.parse_args()
    make_tables(args.archive, args.outdir, args.mpi)
