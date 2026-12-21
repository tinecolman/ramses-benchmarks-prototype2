'''
Results pages: markdown pages with the figures and tables of the benchmark results of the archive,
for the users (scaling numbers of a version on a cluster) and the developers (performance across
code versions). Everything is generated: do not edit the pages by hand, change this script.
The pages are published in https://github.com/ramses-organisation/ramses-benchmarks-results.

The archive holds one folder per code version, RAMSES_bench_<version>/, with the benchmark results
folders benchmark_<branch>_<date>_<commit>_<cluster>_<setup>/. A cluster folder name with a suffix
(e.g. marenostrum-intelx, meluxina-toolchain-nov2025) is the cluster with another toolchain or
compiler than its default one; it is used (marked *) only when the version has no results with
the default toolchain.

The versions in DEVELOPMENT are the versions in development; all others are releases: the official
ones (<year>.<month>, e.g. 2026.05) and the snapshots of the development branch (e.g. dev2024-10).
The latest release is the official one with the most recent commit. Pages (in outdir):
  README.md                        overview: latest release, versions in development, links
  previous_releases.md             the setups and clusters of the other releases
  version_<version>/<setup>_<cluster>.md   one page per benchmark results folder of the latest
                                   release and of the versions in development (figures in images/);
                                   a version in development is compared with the latest release
                                   on the same cluster if there is one
  evolution/<setup>.md             performance across versions (releases and versions in development,
                                   default toolchain), one section per cluster with several versions

The figures and tables are made by the scripts of analysis/ (plot and table functions), see
doc/analysis/. Only the setups of SETUPS are shown.

Examples (from any folder):
    python publish/results_pages.py ~/Dropbox/SPACE/BENCHMARK_ARCHIVE -o ../ramses-benchmarks-results
    python publish/results_pages.py $ARCHIVE -o ../ramses-benchmarks-results --setups sedov --clusters marenostrum
    python publish/results_pages.py $ARCHIVE -o ../ramses-benchmarks-results --pages overview
'''

import os
import re
import sys

from matplotlib import pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for folder in ('analysis', 'gather', 'validation'):
    sys.path.insert(0, os.path.join(REPO, folder))
from results import (parse_results_dir, load_results, resolutions, choose_resolutions,  # noqa: E402
                     cluster_label)
from tables import format_table  # noqa: E402
import execution_time  # noqa: E402
import strong_scaling  # noqa: E402
import weak_scaling  # noqa: E402
import version_speedup  # noqa: E402
import version_evolution  # noqa: E402
import openmp_configs  # noqa: E402
import memory  # noqa: E402
import inspect_runs  # noqa: E402

ARCHIVE_PREFIX = 'RAMSES_bench_'
# setups shown on the pages, in this order
SETUPS = ['sedov', 'cosmo', 'galaxy']
# versions in development: {version: description}
DEVELOPMENT = {
    'SPACE-v1.0': 'The hybrid MPI×OpenMP version of the SPACE CoE project, on the openmp branch.',
}
# width of the images on the pages, in pixels
WIDTH_PAIR, WIDTH_ONE, WIDTH_GRID, WIDTH_REPEATS = 380, 420, 560, 640
OTHER_TOOLCHAIN = '\\* with another toolchain or compiler than the default one of the cluster'
DATA_LINE = 'Data: Zenodo (link to come)'
# web address of the files of this repository, for the links of the pages to it
REPO_URL = 'https://github.com/ramses-organisation/ramses-benchmarks/blob/main'
# names of the colors of the reference (latest release) and the compared version in the comparison
# figures (execution_time, strong_scaling and weak_scaling with two folders)
REF_COLOR, COMPARED_COLOR = 'dark blue', 'orange'
OUTLIER_RULE = 'A repeat more than 15% slower than the fastest repeat is left out as an outlier.'


#--------- Archive ---------------------------------------------------------------------------

''' Clusters in the order of the pages: alphabetical order of their names in the pages (cluster_label) '''
def cluster_order(clusters):
    return sorted(clusters, key=lambda c: (cluster_label(c).lower(), c))


''' The versions of the archive: {version: {'commits': [(commit, date, branch)], most frequent first,
    'date': date of the most frequent commit, 'entries': {(cluster, setup): entry}}}, entry a dict
    with path, info (parse_results_dir) and other_toolchain (True for a cluster folder with a
    suffix, used only without the default one). Only the setups of SETUPS. '''
def scan_archive(archive):
    versions = {}
    for version_dir in sorted(os.listdir(archive)):
        if not version_dir.startswith(ARCHIVE_PREFIX) or not os.path.isdir(os.path.join(archive, version_dir)):
            continue
        folders = {}
        for name in sorted(os.listdir(os.path.join(archive, version_dir))):
            path = os.path.join(archive, version_dir, name)
            try:
                info = parse_results_dir(name)
            except ValueError:
                continue
            if info['setup'] not in SETUPS or not os.path.isdir(path):
                continue
            base = info['cluster'].split('-')[0]
            folders.setdefault((base, info['setup']), []).append(
                {'path': path, 'info': info, 'other_toolchain': info['cluster']!=base})
        if not folders:
            continue
        # the default toolchain if there is one, otherwise the first other one
        entries = {key: sorted(found, key=lambda e: (e['other_toolchain'], e['info']['cluster']))[0]
                   for key, found in folders.items()}
        counts = {}
        for entry in entries.values():
            info = entry['info']
            key = (info['commit'], info['date'], info['branch'])
            counts[key] = counts.get(key, 0) + 1
        commits = sorted(counts, key=lambda k: (-counts[k], k[1]))
        versions[version_dir[len(ARCHIVE_PREFIX):]] = {'commits': commits, 'date': commits[0][1],
                                                       'entries': entries}
    return versions


''' Is the version an official release (<year>.<month>, e.g. 2026.05), not a snapshot of the
    development branch (e.g. dev2024-10) '''
def is_official(version):
    return re.fullmatch(r'\d{4}\.\d{2}', version) is not None


''' The releases (all versions not in DEVELOPMENT): the official ones (is_official), then the
    snapshots of the development branch, the most recent first in each '''
def releases(versions):
    return sorted([v for v in versions if v not in DEVELOPMENT],
                  key=lambda v: (is_official(v), versions[v]['date']), reverse=True)


''' Versions of the pages from the oldest to the newest: the releases, then the versions in
    development '''
def chronological(versions):
    return sorted(releases(versions), key=lambda v: versions[v]['date']) + [v for v in DEVELOPMENT if v in versions]


#--------- Markdown ----------------------------------------------------------------------------

''' Web address of a file of this repository (path relative to its root), for the links of the
    pages, which are published in another repository '''
def repo_link(path):
    return f'{REPO_URL}/{path}'


''' Resolution as written on the pages, e.g. 1024³ '''
def reso_text(reso):
    return f'{reso}³' if reso.isdigit() else reso


''' Image of a page: <img> with the path relative to the page '''
def image(fig_name, page_dir, width, alt):
    return f'<img src="{os.path.relpath(fig_name, page_dir)}" width="{width}" alt="{alt}">'


''' A collapsible block '''
def details(summary, body, is_open):
    return f'<details{" open" if is_open else ""}>\n<summary><b>{summary}</b></summary>\n\n{body.strip()}\n\n</details>\n'


''' Blocks of the resolutions, the largest first (open unless closed is set): block(reso) gives the
    text of a resolution, or None to leave it out '''
def reso_blocks(resos, block, closed=False):
    texts = [(reso, block(reso)) for reso in resos[::-1]]
    texts = [(reso, text) for reso, text in texts if text]
    return '\n'.join(details(reso_text(reso), text, i==0 and not closed) for i, (reso, text) in enumerate(texts))


''' Markdown table of (columns, rows), the numbers aligned to the right '''
def md_table(columns, rows):
    lines = format_table(columns, rows, 'markdown').splitlines()
    lines[1] = '|' + '---:|'*len(columns)
    return '\n'.join(lines) + '\n'


''' The figures by resolution: {reso: file name}, from the file names of a plot function
    (<kind>_<setup>_<reso>_<cluster>_<commit>.png) '''
def by_reso(fig_names, setup, resos):
    found = {}
    for name in fig_names:
        for reso in resos:
            if f'_{setup}_{reso}_' in os.path.basename(name):
                found[reso] = name
    return found


''' Columns of a comparison table named after the versions: a column starting with the label of a
    folder (strong_scaling.entry_names) starts with its version instead '''
def version_columns(columns, results_dirs, labels):
    names = strong_scaling.entry_names(results_dirs, None, True)
    renamed = []
    for column in columns:
        for d, name in names.items():
            if column.startswith(name):
                column = labels[d] + column[len(name):]
                break
        renamed.append(column)
    return renamed


''' Column names for the readers: best is the fastest configuration '''
def fastest(columns):
    return [c.replace('best', 'fastest') for c in columns]


#--------- Leaf pages ---------------------------------------------------------------------------

''' Has the runs OpenMP runs (hybrid build) '''
def has_openmp(runs):
    return any(run['omp_threads']>0 for run in runs)


''' Number of cores per node used by the runs, as text (several if they differ) '''
def cores_text(runs):
    return ' or '.join(str(c) for c in sorted({run['cores'] for run in runs}))


''' Section 1, execution time, of one folder: (title, text) '''
def section_time(d, runs, setup, resos, images, page_dir, openmp):
    configs = 'best' if openmp else 'mpi'
    figs = by_reso(execution_time.plot(d, configs=configs, resos=['all'], outdir=images, runs=runs), setup, resos)
    tables = execution_time.table(d, configs=configs, resos=['all'], runs=runs)
    def block(reso):
        if reso not in figs:
            return None
        text = image(figs[reso], page_dir, WIDTH_ONE, f'Execution time, {setup} {reso}') + '\n\n'
        if reso in tables:
            columns, rows = tables[reso]
            columns = ['nodes', 'time [s]'] if len(columns)==2 else fastest(columns)
            text += md_table(columns, rows)
        return text
    if openmp:
        intro = ('Execution time as a function of the number of nodes, for the fastest MPI×OpenMP configuration '
                 'on every number of nodes (solid) and MPI-only (dashed). The marker of every point shows its '
                 'configuration (MPI processes per node × OpenMP threads per process; a cross is MPI-only). '
                 'Ideal scaling is shown in light grey as a reference.')
    else:
        intro = ('Execution time as a function of the number of nodes, for the best configuration. '
                 'Ideal scaling is shown in light grey as a reference.')
    return 'Execution time', intro + '\n\n' + reso_blocks(resos, block)


''' Section 1, execution time and speedup, of a folder compared with the reference folder (the
    latest release): (title, text) '''
def section_time_compare(d, ref, labels, setup, resos, images, page_dir):
    v, vref = labels[d], labels[ref]
    args = dict(configs='best', show_mpi=False, resos=['all'])
    figs = by_reso(execution_time.plot([ref, d], outdir=images, **args), setup, resos)
    figs_speedup = by_reso(version_speedup.plot([ref, d], outdir=images, **args), setup, resos)
    tables = execution_time.table([ref, d], **args)
    speedups = version_speedup.table([ref, d], with_configs=False, **args)
    def block(reso):
        if reso not in figs:
            return None
        text = image(figs[reso], page_dir, WIDTH_PAIR, f'Execution time, {setup} {reso}') + '\n'
        if reso in figs_speedup:
            text += image(figs_speedup[reso], page_dir, WIDTH_PAIR,
                          f'Speedup of {v} w.r.t. {vref}, {setup} {reso}') + '\n'
        if reso in tables:
            columns, rows = tables[reso]
            columns = version_columns(columns, [ref, d], labels)
            columns = [c.replace(f'{v} [s]', f'{v} [s] (MPI×OMP)') for c in columns]
            speedup = {row[0]: row[1] for row in speedups.get(reso, ([], []))[1]}
            rows = [row + [f'×{speedup[row[0]]}' if row[0] in speedup else '-'] for row in rows]
            text += '\n' + md_table(columns + ['speedup'], rows)
        return text
    intro = (f'Left: time of a run of {setup} as a function of the number of nodes, for the latest release '
             f'{vref} ({REF_COLOR}, MPI-only) and {v} ({COMPARED_COLOR}, the fastest MPI×OpenMP configuration on every number '
             'of nodes). The marker of every point shows its configuration (MPI processes per node × OpenMP '
             'threads per process; a cross is MPI-only). The light line is ideal scaling from 1 node. '
             f'Right: speedup of {v} with respect to {vref} on the same number of nodes (time of {vref} / '
             f'time of {v}); above 1, {v} is faster.')
    return 'Execution time and speedup', intro + '\n\n' + reso_blocks(resos, block)


''' Section 2, strong scaling: (title, text). ref: the reference folder of a comparison, or None. '''
def section_strong(d, ref, labels, runs, setup, resos, images, page_dir, openmp):
    if ref is not None:
        args = dict(configs='best', show_mpi=False, resos=['all'])
        figs = by_reso(strong_scaling.plot([ref, d], outdir=images, **args), setup, resos)
        tables = strong_scaling.table([ref, d], **args)
    else:
        args = dict(configs='best' if openmp else 'mpi', resos=['all'], runs=runs)
        figs = by_reso(strong_scaling.plot(d, outdir=images, **args), setup, resos)
        tables = strong_scaling.table(d, **args)
    def block(reso):
        if reso not in figs:
            return None
        text = image(figs[reso], page_dir, WIDTH_ONE, f'Strong scaling, {setup} {reso}') + '\n\n'
        if reso in tables:
            columns, rows = tables[reso]
            if ref is not None:
                columns = ['nodes'] + [f'efficiency {c}' + (' (MPI×OMP)' if c==labels[d] else '')
                                       for c in version_columns(columns, [ref, d], labels)[1:]]
            elif len(columns)==2:
                columns = ['nodes', 'efficiency']
            else:
                columns = ['nodes'] + [f'efficiency {c}' for c in fastest(columns)[1:]]
            text += md_table(columns, rows)
        return text
    if ref is not None:
        intro = ('Top: speedup of a fixed problem with the number of nodes, relative to its own time on the '
                 f'smallest number of nodes, for {labels[ref]} ({REF_COLOR}) and {labels[d]} ({COMPARED_COLOR}); markers as above. '
                 'The light line is ideal scaling. Bottom: parallel efficiency, the speedup divided by the '
                 'number of nodes.')
    else:
        intro = ('Top: speedup of a fixed problem size with the number of nodes, relative to the time on the '
                 'smallest number of nodes. The light line shows ideal scaling for reference. Bottom: '
                 'corresponding parallel efficiency, the speedup divided by the number of nodes.')
    return 'Strong scaling', intro + '\n\n' + reso_blocks(resos, block)


''' Section 3, weak scaling (standard series): (title, text), None without a series '''
def section_weak(d, ref, labels, runs, setup, images, page_dir, openmp):
    if ref is not None:
        args = dict(configs='best', show_mpi=False)
        table = weak_scaling.table([ref, d], **args)
        figs = weak_scaling.plot([ref, d], outdir=images, **args) if table else []
    else:
        args = dict(configs='best' if openmp else 'mpi', runs=runs)
        table = weak_scaling.table(d, **args)
        figs = weak_scaling.plot(d, outdir=images, **args) if table else []
    if not table or not figs:
        return None
    columns, rows = table
    if ref is not None:
        columns = [columns[0]] + [c + (' (MPI×OMP)' if c==labels[d] else '')
                                  for c in version_columns(columns, [ref, d], labels)[1:]]
        intro = ('Efficiency when the resolution doubles and the number of nodes grows 8× (the work per node '
                 f'stays the same): time on 1 node at {rows[0][0].split("(")[1].rstrip(")")} divided by the '
                 f'time of the larger runs. 100% is ideal. {labels[ref]} in {REF_COLOR}, {labels[d]} in {COMPARED_COLOR}.')
    else:
        columns = [columns[0], 'efficiency'] if len(columns)==2 else fastest(columns)
        intro = ('Efficiency when the amount of work per node stays constant when increasing the number of '
                 'nodes. 100% is ideal.')
    text = intro + '\n\n' + image(figs[0], page_dir, WIDTH_ONE, f'Weak scaling, {setup}') + '\n\n'
    return 'Weak scaling', text + md_table(columns, rows)


''' Section 4, the speedup of every MPI×OMP configuration: (title, text) '''
def section_openmp(d, runs, setup, resos, images, page_dir, version):
    figs = by_reso(openmp_configs.plot(d, resos=['all'], outdir=images, runs=runs), setup, resos)
    def block(reso):
        if reso not in figs:
            return None
        return image(figs[reso], page_dir, WIDTH_GRID, f'Speedup of all MPI×OMP configurations, {setup} {reso}')
    intro = (f'Speedup of every hybrid configuration of {version} with respect to MPI-only on the same number '
             'of nodes. Columns: numbers of nodes. Rows: MPI processes per node × OpenMP threads per process, '
             f'all using the {cores_text(runs)} cores of the node. Color: the speedup t(MPI-only) / t(hybrid); '
             'teal is faster than MPI-only, orange slower, white within 2%. Stars: in every column, the large '
             'star is the fastest hybrid configuration, the medium and small stars are the configurations '
             'within 2% and 5% of it; several stars in a column mean the choice between them matters little. '
             'A row of stars across all columns is a configuration that is a good choice on any number of '
             'nodes. Hatched cells: configurations without valid runs.')
    return 'OpenMP configuration', intro + '\n\n' + reso_blocks(resos, block)


''' Section 5, memory: (title, text) '''
def section_memory(d, runs, setup, resos, images, page_dir, openmp, version):
    figs = by_reso(memory.plot(d, kind='memory', configs='all', resos=['all'], outdir=images, runs=runs),
                   setup, resos)
    tables = memory.table(d, kind='memory', configs='all', resos=['all'], runs=runs)
    figs_reduction, reductions = {}, {}
    if openmp:
        figs_reduction = by_reso(memory.plot(d, kind='reduction', configs='all', resos=['all'], outdir=images,
                                             runs=runs), setup, resos)
        reductions = memory.table(d, kind='reduction', configs='all', resos=['all'], runs=runs)
    def block(reso):
        if reso not in figs:
            return None
        text = image(figs[reso], page_dir, WIDTH_PAIR, f'Memory per node, {setup} {reso}') + '\n'
        if reso in figs_reduction:
            text += image(figs_reduction[reso], page_dir, WIDTH_PAIR,
                          f'Memory reduction w.r.t. MPI-only, {setup} {reso}') + '\n'
        if reso in tables:
            columns, rows = tables[reso]
            text += '\nMemory per node [GB]:\n\n' + md_table([c.replace(' [GB]', '') for c in columns], rows)
        if reso in reductions:
            # MPI-only is the reference (×1)
            columns, rows = reductions[reso]
            keep = [i for i, c in enumerate(columns) if c!='MPI-only']
            text += ('\nReduction with respect to MPI-only:\n\n'
                     + md_table([columns[i] for i in keep], [[row[i] for i in keep] for row in rows]))
        return text
    if openmp:
        intro = (f'Left: memory per node used by the simulation of {version}, for MPI-only (black, crosses) and '
                 'every hybrid configuration (dark to light with the number of threads), as a function of the '
                 'number of nodes; the dotted line is the ideal decrease of the MPI-only memory from 1 node. '
                 'Right: reduction of the memory with respect to MPI-only on the same number of nodes; ×2 means '
                 'half the memory. With fewer MPI processes, fewer ghost cells are needed at the borders of the '
                 'MPI domains.')
    else:
        intro = ('Memory per node used by the simulation as a function of the number of nodes; the dotted line '
                 'is the ideal decrease from 1 node.')
    return 'Memory', intro + '\n\n' + reso_blocks(resos, block)


''' Last section, about these numbers, with the repeats of every run: (title, text) '''
def section_about(d, ref, labels, runs, ref_runs, setup, resos, images, page_dir):
    v = labels[d]
    figs = by_reso(inspect_runs.plot(d, resos='all', outdir=images, runs=runs), setup, resos)
    bullets = [f'Every point is the mean of the repeats of a run. {OUTLIER_RULE}']
    cores = f'All runs use all {cores_text(runs)} cores of the node.'
    if ref is not None:
        cores += (f' For {v}, the fastest MPI×OMP configuration is taken on every number of nodes, MPI-only '
                  'included; ' + (f'{labels[ref]} has MPI-only runs only.' if not has_openmp(ref_runs) else
                                  f'the same for {labels[ref]}.'))
    bullets.append(cores)
    bullets.append(
        f'The repeats of every run of {v} are shown below, one block per resolution. One panel per MPI×OMP '
        'configuration. Top: the time of every repeat; dots are kept, crosses rejected as outliers; the line '
        'is the mean of the kept repeats, the value used on this page; the numbers at the top give the kept '
        'and total repeats per number of nodes, in red when fewer than 2 are kept. Bottom: the difference of '
        'every repeat with the mean, with ±5% as dotted lines and the rejection threshold as a red dashed '
        f'line. See [Inspect runs]({repo_link("doc/analysis/inspect_runs.md")}).')
    folders = ', '.join(f'`{os.path.basename(p)}`' for p in ([ref] if ref else []) + [d])
    bullets.append(f'The figures are made by the scripts of `analysis/` from the benchmark results folders '
                   f'{folders}; see [Analysing benchmark results]'
                   f'({repo_link("doc/analysis/README.md")}).')
    def block(reso):
        if reso not in figs:
            return None
        return image(figs[reso], page_dir, WIDTH_REPEATS, f'Repeats of every run, {setup} {reso}')
    return 'About these numbers', '\n'.join(f'- {b}' for b in bullets) + '\n\n' + reso_blocks(resos, block, closed=True)


''' Anchor of a heading on GitHub, e.g. "1. Execution time" -> 1-execution-time '''
def anchor(heading):
    return re.sub(r'[^a-z0-9 -]', '', heading.lower()).replace(' ', '-')


''' Page of one benchmark results folder (entry of scan_archive) of a version, compared with the
    reference entry (the latest release on the same cluster) if given. Returns the page name. '''
def leaf_page(outdir, version, versions, entry, ref_version=None, ref_entry=None):
    info = entry['info']
    setup, cluster = info['setup'], entry['info']['cluster'].split('-')[0]
    page_dir = os.path.join(outdir, f'version_{version}')
    images = os.path.join(page_dir, 'images')
    os.makedirs(images, exist_ok=True)
    d = entry['path']
    runs = load_results(d)
    openmp = has_openmp(runs)
    resos = resolutions(runs)
    ref = ref_entry['path'] if ref_entry else None
    ref_runs = load_results(ref) if ref else None
    labels = {d: version, ref: ref_version}

    sections = []
    if ref is not None:
        sections.append(section_time_compare(d, ref, labels, setup, resos, images, page_dir))
    else:
        sections.append(section_time(d, runs, setup, resos, images, page_dir, openmp))
    sections.append(section_strong(d, ref, labels, runs, setup, resos, images, page_dir, openmp))
    sections.append(section_weak(d, ref, labels, runs, setup, images, page_dir, openmp))
    if openmp:
        sections.append(section_openmp(d, runs, setup, resos, images, page_dir, version))
    sections.append(section_memory(d, runs, setup, resos, images, page_dir, openmp, version))
    sections.append(section_about(d, ref, labels, runs, ref_runs, setup, resos, images, page_dir))
    sections = [s for s in sections if s]
    plt.close('all')

    name = cluster_label(cluster)
    kind = 'release ' if version not in DEVELOPMENT else ''
    lines = [f'[Results]({os.path.relpath(os.path.join(outdir, "README.md"), page_dir)}) › {version} › '
             f'{setup} on {name}', '', f'# Benchmark: {setup} on {name}', '',
             f'* Benchmark description: [{setup}]({repo_link(f"setups/{setup}/description.md")})',
             f'* Cluster info: [{name}]({repo_link(f"clusters/{cluster}/description.md")})',
             f'* Code version: {kind}{version} (commit `{info["commit"]}`, branch {info["branch"]}, {info["date"]})']
    if entry['other_toolchain']:
        lines.append(f'* Toolchain: another one than the default of the cluster ({info["cluster"]})')
    lines += [f'* {DATA_LINE}', '', '**Contents**']
    headings = [f'{i+1}. {title}' for i, (title, text) in enumerate(sections)]
    lines += [f'{h.split(". ")[0]}. [{h.split(". ", 1)[1]}](#{anchor(h)})' for h in headings]
    lines.append('')
    for heading, (title, text) in zip(headings, sections):
        lines += [f'## {heading}', '', text.strip(), '']
    page = os.path.join(page_dir, f'{setup}_{cluster}.md')
    with open(page, 'w') as out:
        out.write('\n'.join(lines))
    print('Page written to', page)
    return page


#--------- Evolution pages ----------------------------------------------------------------------

''' Resolutions of the run directories of a folder (without reading the logs) '''
def folder_resolutions(path):
    return {item.split('_')[0][len('reso'):] for item in os.listdir(path) if item.startswith('reso')}


''' Page of the performance of a setup across versions, one section per cluster with several
    versions (default toolchain only). Returns the page name, None if no cluster has several
    versions. '''
def evolution_page(outdir, setup, versions, clusters=None):
    page_dir = os.path.join(outdir, 'evolution')
    images = os.path.join(page_dir, 'images')
    order = chronological(versions)
    found = {}
    for version in order:
        for (cluster, s), entry in versions[version]['entries'].items():
            if s==setup and not entry['other_toolchain'] and (clusters is None or cluster in clusters):
                found.setdefault(cluster, []).append(version)
    found = {c: vs for c, vs in found.items() if len(vs)>1}
    if not found:
        return None
    os.makedirs(images, exist_ok=True)

    sections, page_reso = [], None
    for cluster in cluster_order(found):
        vs = found[cluster]
        dirs = [versions[v]['entries'][(cluster, setup)]['path'] for v in vs]
        common = set.intersection(*[folder_resolutions(d) for d in dirs])
        resos = choose_resolutions(sorted(common, key=lambda r: (not r.isdigit(), int(r) if r.isdigit() else r)))
        if not resos:
            continue
        reso = resos[0]
        page_reso = page_reso or reso
        figs = version_evolution.plot(dirs, configs='best', resos=[reso], outdir=images, labels=vs)
        tables = version_speedup.table(dirs, configs='best', resos=[reso])
        plt.close('all')
        labels = dict(zip(dirs, vs))
        text = ''
        if not sections:
            text += ('Top: time of a run for every number of nodes, MPI-only (dashed) and the fastest MPI×OMP '
                     'configuration (solid). Bottom: speedup with respect to the first version.\n\n')
        if figs:
            text += image(figs[0], page_dir, WIDTH_REPEATS,
                          f'Time and speedup of {setup} {reso} on {cluster_label(cluster)} over code versions') + '\n\n'
        if reso in tables:
            columns, rows = tables[reso]
            if len(dirs)==2:
                # one compared version: the columns are named after the curves only
                columns = [columns[0]] + ([vs[1]] if len(columns)==2 else [f'{vs[1]} {c}' for c in columns[1:]])
            else:
                columns = version_columns(columns, dirs, labels)
            columns = [c.replace(', ', ' ') for c in fastest(columns)]
            first = versions[vs[0]]['entries'][(cluster, setup)]['info']
            text += (f'Speedup with respect to {vs[0]} (`{first["commit"]}`), MPI-only unless a configuration '
                     f'is given{"" if reso==page_reso else f" (resolution {reso_text(reso)})"}:\n\n')
            text += md_table(columns, rows)
        for v, d in zip(vs, dirs):
            commit, date, branch = versions[v]['commits'][0]
            info = parse_results_dir(d)
            if info['commit']!=commit:
                text += (f'\n{v} on {cluster_label(cluster)} is commit `{info["commit"]}` ({info["date"]}), '
                         f'not `{commit}`.\n')
        sections.append((cluster_label(cluster), text))

    about = ('- Every point is the mean of the repeats of a run, without the outliers (more than 15% slower than '
             'the fastest repeat). All runs use all cores of the node.\n'
             '- Only the releases and the versions in development are shown, benchmarked with the default '
             'toolchain of the cluster.\n'
             f'- The figures are made by [`version_evolution.py`]'
             f'({repo_link("doc/analysis/version_evolution.md")}) and the tables by '
             f'[`version_speedup.py`]({repo_link("doc/analysis/version_speedup.md")}).')
    sections.append(('About these numbers', about))
    headings = [f'{i+1}. {title}' for i, (title, text) in enumerate(sections)]
    lines = ['[Results](../README.md) › Evolution › ' + setup, '', f'# {setup} across code versions', '',
             f'How the performance of the [{setup}]({repo_link(f"setups/{setup}/description.md")}) '
             f'setup (resolution {reso_text(page_reso)}) changed from one code version to the next, on every '
             'cluster with more than one version benchmarked.', '', '**Contents**']
    lines += [f'{h.split(". ")[0]}. [{h.split(". ", 1)[1]}](#{anchor(h)})' for h in headings]
    lines.append('')
    for heading, (title, text) in zip(headings, sections):
        lines += [f'## {heading}', '', text.strip(), '']
    page = os.path.join(page_dir, f'{setup}.md')
    with open(page, 'w') as out:
        out.write('\n'.join(lines))
    print('Page written to', page)
    return page


#--------- Overview -----------------------------------------------------------------------------

''' Commits of a version, e.g. "Commit `f5b7b39b` (2026-10-14), `e9846974` (2026-05-20)" '''
def commits_text(version_info):
    commits = ', '.join(f'`{c}` ({date})' for c, date, branch in version_info['commits'])
    return f'Commit{"s" if len(version_info["commits"])>1 else ""} {commits}'


''' Table setup × cluster of a version: ✓ per benchmark results folder, linked to its page if it
    exists in outdir (relative to page_dir); * for another toolchain. Returns (table, has_star). '''
def version_table(outdir, page_dir, version, version_info):
    entries = version_info['entries']
    setups = [s for s in SETUPS if any(k[1]==s for k in entries)]
    clusters = cluster_order({k[0] for k in entries})
    lines = ['| Cluster | ' + ' | '.join(setups) + ' |', '|---|' + ':---:|'*len(setups)]
    star = False
    for cluster in clusters:
        cells = []
        for setup in setups:
            entry = entries.get((cluster, setup))
            if entry is None:
                cells.append('')
                continue
            mark = '✓*' if entry['other_toolchain'] else '✓'
            star = star or entry['other_toolchain']
            page = os.path.join(outdir, f'version_{version}', f'{setup}_{cluster}.md')
            cells.append(f'[{mark}]({os.path.relpath(page, page_dir)})' if os.path.exists(page) else mark)
        lines.append(f'| {cluster_label(cluster)} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines) + '\n', star


''' README.md of the results (latest release, versions in development, links) and
    previous_releases.md. Returns the page names. '''
def overview_pages(outdir, versions):
    all_releases = releases(versions)
    lines = [f'[Home]({repo_link("README.md")}) › Results', '', '# Benchmark results', '',
             'Performance of RAMSES on European supercomputers, for every benchmark setup.', '']
    if all_releases:
        latest = all_releases[0]
        table, star = version_table(outdir, outdir, latest, versions[latest])
        lines += [f'## Latest release: {latest}', '', commits_text(versions[latest]), '', table]
        if star:
            lines += [OTHER_TOOLCHAIN, '']
    for version, description in DEVELOPMENT.items():
        if version not in versions:
            continue
        table, star = version_table(outdir, outdir, version, versions[version])
        branch = versions[version]['commits'][0][2]
        lines += [f'## In development: {branch} version ({version})', '',
                  f'{description} {commits_text(versions[version])}', '', table]
        if star:
            lines += [OTHER_TOOLCHAIN, '']
    lines += ['## More', '', '* [Previous releases](previous_releases.md)', '* Performance across code versions:']
    for setup in SETUPS:
        page = os.path.join(outdir, 'evolution', f'{setup}.md')
        lines.append(f'   * [{setup}](evolution/{setup}.md)' if os.path.exists(page) else f'   * {setup}')
    lines.append(f'* [How to add your own benchmarks to the database]'
                 f'({repo_link("doc/benchmarking/results_pages.md")})')
    readme = os.path.join(outdir, 'README.md')
    with open(readme, 'w') as out:
        out.write('\n'.join(lines) + '\n')
    print('Page written to', readme)

    lines = ['[Results](README.md) › Previous releases', '', '# Previous releases', '']
    for version in all_releases[1:]:
        table, star = version_table(outdir, outdir, version, versions[version])
        lines += [f'## {version}', '', commits_text(versions[version]), '', table]
        if star:
            lines += [OTHER_TOOLCHAIN, '']
    previous = os.path.join(outdir, 'previous_releases.md')
    with open(previous, 'w') as out:
        out.write('\n'.join(lines))
    print('Page written to', previous)
    return [readme, previous]


#--------- All pages ----------------------------------------------------------------------------

''' Make the pages of the archive in outdir. pages: the kinds of pages, among 'leaf', 'evolution'
    and 'overview' (always made last, it links to the pages that exist). setups, clusters: only
    these (None for all) for the leaf and evolution pages. Returns the page names. '''
def make_pages(archive, outdir, pages=('leaf', 'evolution', 'overview'), setups=None, clusters=None):
    versions = scan_archive(archive)
    os.makedirs(outdir, exist_ok=True)
    written = []
    all_releases = releases(versions)
    latest = all_releases[0] if all_releases else None
    if 'leaf' in pages:
        for version in [latest] + [v for v in DEVELOPMENT if v in versions]:
            if version is None:
                continue
            for (cluster, setup), entry in sorted(versions[version]['entries'].items()):
                if (setups and setup not in setups) or (clusters and cluster not in clusters):
                    continue
                ref_version, ref_entry = None, None
                if version in DEVELOPMENT and latest is not None:
                    candidate = versions[latest]['entries'].get((cluster, setup))
                    if candidate and candidate['info']['cluster']==entry['info']['cluster']:
                        ref_version, ref_entry = latest, candidate
                written.append(leaf_page(outdir, version, versions, entry, ref_version, ref_entry))
    if 'evolution' in pages:
        for setup in SETUPS:
            if setups and setup not in setups:
                continue
            page = evolution_page(outdir, setup, versions, clusters)
            if page:
                written.append(page)
    if 'overview' in pages:
        written += overview_pages(outdir, versions)
    return written


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('archive', help='the archive: folder with the RAMSES_bench_<version> folders')
    parser.add_argument('-o', '--outdir', required=True, help='folder of the pages')
    parser.add_argument('--pages', nargs='+', choices=['leaf', 'evolution', 'overview'],
                        default=['leaf', 'evolution', 'overview'], help='kinds of pages to make (default: all)')
    parser.add_argument('--setups', nargs='+', default=None, help='only these setups (leaf and evolution pages)')
    parser.add_argument('--clusters', nargs='+', default=None,
                        help='only these clusters (leaf and evolution pages), e.g. marenostrum')
    args = parser.parse_args()
    written = make_pages(args.archive, args.outdir, args.pages, args.setups, args.clusters)
    print(f'{len(written)} pages written to {args.outdir}')
