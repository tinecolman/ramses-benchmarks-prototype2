'''
Settings and helpers shared by the scripts of the results pages (generate_all_pages.py and the scripts it
calls): what is shown, reading the archive, and writing markdown.

The archive holds one folder per code version, RAMSES_bench_<version>/, with the benchmark results
folders benchmark_<branch>_<date>_<commit>_<cluster>_<setup>/. A cluster folder name with a suffix
(e.g. marenostrum-intelx, meluxina-toolchain-nov2025) is the cluster with another toolchain or
compiler than its default one; it is used (marked *) only when the version has no results with
the default toolchain.

The versions in DEVELOPMENT are the versions in development; all others are releases: the official
ones (<year>.<month>, e.g. 2026.05) and the snapshots of the development branch (e.g. dev2024-10).
The latest release is the official one with the most recent commit.
'''

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for folder in ('analysis', 'gather', 'validation'):
    sys.path.insert(0, os.path.join(REPO, folder))
from results import parse_results_dir, cluster_label  # noqa: E402
from tables import format_table  # noqa: E402
import strong_scaling  # noqa: E402

ARCHIVE_PREFIX = 'RAMSES_bench_'
# setups shown on the pages, in this order
SETUPS = ['sedov', 'cosmo', 'galaxy']
# versions in development
DEVELOPMENT = ['SPACE-v1.0']
# width of the images on the pages, in pixels
WIDTH_PAIR, WIDTH_ONE, WIDTH_GRID, WIDTH_REPEATS = 380, 420, 560, 640
OTHER_TOOLCHAIN = '\\* with another toolchain or compiler than the default one of the cluster'
DATA_LINE = 'Data: Zenodo (link to come)'
# web address of the files of this repository, for the links of the pages to it
REPO_URL = 'https://github.com/ramses-organisation/ramses-benchmarks/blob/main'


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
            folders.setdefault((info['cluster'].split('-')[0], info['setup']), []).append(make_entry(path, info))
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


''' Entry of a benchmark results folder (path), with its info (parse_results_dir) '''
def make_entry(path, info):
    return {'path': path, 'info': info, 'other_toolchain': info['cluster']!=info['cluster'].split('-')[0]}


''' (version, entry) of one benchmark results folder of the archive, e.g.
    $ARCHIVE/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_lumi_sedov: the version is the
    name of the folder it is in, without RAMSES_bench_ '''
def folder_entry(path):
    path = os.path.abspath(path.rstrip('/'))
    version_dir = os.path.basename(os.path.dirname(path))
    if not os.path.isdir(path):
        sys.exit(f'ERROR: {path} is not a folder')
    if not version_dir.startswith(ARCHIVE_PREFIX):
        sys.exit(f'ERROR: {path} is not in a {ARCHIVE_PREFIX}<version> folder, so its version is unknown')
    try:
        info = parse_results_dir(os.path.basename(path))
    except ValueError:
        sys.exit(f'ERROR: {path} is not a benchmark results folder (benchmark_<branch>_<date>_<commit>_<cluster>_<setup>)')
    return version_dir[len(ARCHIVE_PREFIX):], make_entry(path, info)


''' The version as written on the pages: "release 2026.05" for a release, "SPACE-v1.0" for a
    version in development '''
def version_text(version):
    return version if version in DEVELOPMENT else f'release {version}'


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


''' Anchor of a heading on GitHub, e.g. "1. Execution time" -> 1-execution-time '''
def anchor(heading):
    return re.sub(r'[^a-z0-9 -]', '', heading.lower()).replace(' ', '-')


''' Lines of the table of contents and the numbered sections of a page, from their (title, text) '''
def contents_and_sections(sections):
    headings = [f'{i+1}. {title}' for i, (title, text) in enumerate(sections)]
    lines = ['**Contents**']
    lines += [f'{h.split(". ")[0]}. [{h.split(". ", 1)[1]}](#{anchor(h)})' for h in headings]
    lines.append('')
    for heading, (title, text) in zip(headings, sections):
        lines += [f'## {heading}', '', text.strip(), '']
    return lines


#--------- Command line ------------------------------------------------------------------------

''' Arguments of a script of the results pages: archive, outdir and the given options, among setups,
    clusters and force '''
def parse_arguments(description, options=()):
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('archive', help='the archive: folder with the RAMSES_bench_<version> folders')
    parser.add_argument('-o', '--outdir', required=True, help='folder of the pages')
    if 'setups' in options:
        parser.add_argument('--setups', nargs='+', default=None, help='only the pages of these setups')
    if 'clusters' in options:
        parser.add_argument('--clusters', nargs='+', default=None,
                            help='only the result pages of these clusters, e.g. marenostrum')
    if 'force' in options:
        parser.add_argument('--force', action='store_true',
                            help='replace an evolution page even if the archive misses results that it shows')
    return parser.parse_args()
