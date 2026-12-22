'''
Evolution pages of the results: the performance of a setup across the code versions (releases and
versions in development, default toolchain), evolution/<setup>.md, with one section per cluster with
several versions and the figures in images/.

The figures and tables are made by the scripts of analysis/ (plot and table functions), see
doc/analysis/. Settings and archive: see page_utils.py.

Examples (from any folder; run generate_overview_tables.py afterwards to link new pages):
    python publish/generate_evolution_page.py $ARCHIVE -o ../ramses-benchmarks-results
    python publish/generate_evolution_page.py $ARCHIVE -o ../ramses-benchmarks-results --setups sedov
A page always has all its clusters and versions. An existing page is only replaced if all the results
it shows are still in the archive (missing_data); --force replaces it anyway, e.g. after the results
of a version were replaced by those of another commit.
'''

import os
import re

from matplotlib import pyplot as plt

# page_utils first: it gives access to the scripts of analysis/, gather/ and validation/
from page_utils import (SETUPS, WIDTH_REPEATS, scan_archive, chronological, cluster_order, repo_link, reso_text,
                          image, md_table, version_columns, fastest, contents_and_sections, parse_arguments)
from results import parse_results_dir, choose_resolutions, cluster_label
import version_speedup
import version_evolution


''' Resolutions of the run directories of a folder (without reading the logs) '''
def folder_resolutions(path):
    return {item.split('_')[0][len('reso'):] for item in os.listdir(path) if item.startswith('reso')}


''' Results shown on an existing evolution page that are not in the archive, as a list of texts. The
    results of the page are read from the names of its figures,
    evolution_best_<setup>_<resolution>_<cluster>_<commit>-<commit>-....png.
    found: the versions of every cluster in the archive, {cluster: [version]} '''
def missing_data(page, setup, versions, found):
    with open(page) as infile:
        text = infile.read()
    missing = []
    for reso, cluster, commits in re.findall(rf'images/evolution_best_{setup}_([^_"]+)_([^_"]+)_([^_"]+)\.png', text):
        infos = [versions[v]['entries'][(cluster, setup)] for v in found.get(cluster, [])]
        available = {e['info']['commit'] for e in infos if reso in folder_resolutions(e['path'])}
        missing += [f'{setup} {reso} on {cluster_label(cluster)}, commit {commit}'
                    for commit in commits.split('-') if commit not in available]
    return missing


''' Page of the performance of a setup across versions, one section per cluster with several
    versions (default toolchain only). Returns the page name, None if no cluster has several
    versions or if the archive misses results of the existing page (unless force is set). '''
def evolution_page(outdir, setup, versions, force=False):
    page_dir = os.path.join(outdir, 'evolution')
    images = os.path.join(page_dir, 'images')
    page = os.path.join(page_dir, f'{setup}.md')
    order = chronological(versions)
    found = {}
    for version in order:
        for (cluster, s), entry in versions[version]['entries'].items():
            if s==setup and not entry['other_toolchain']:
                found.setdefault(cluster, []).append(version)
    if os.path.exists(page) and not force:
        missing = missing_data(page, setup, versions, found)
        if missing:
            print(f'ERROR: {page} is not updated, the archive misses results that it shows:')
            print('\n'.join(f'       {m}' for m in missing))
            print('       Add them to the archive, or use --force to make the page without them.')
            return None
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
    lines = ['[Results](../README.md) › Evolution › ' + setup, '', f'# {setup} across code versions', '',
             f'How the performance of the [{setup}]({repo_link(f"setups/{setup}/description.md")}) '
             f'setup (resolution {reso_text(page_reso)}) changed from one code version to the next, on every '
             'cluster with more than one version benchmarked.', '']
    lines += contents_and_sections(sections)
    with open(page, 'w') as out:
        out.write('\n'.join(lines))
    print('Page written to', page)
    return page


''' Make the evolution pages of the versions (scan_archive) in outdir. setups: only these (None
    for all). force: see evolution_page. Returns the page names. '''
def make_evolution_pages(versions, outdir, setups=None, force=False):
    pages = [evolution_page(outdir, setup, versions, force) for setup in SETUPS if not setups or setup in setups]
    return [page for page in pages if page]


if __name__ == '__main__':
    args = parse_arguments(__doc__, ['setups', 'force'])
    written = make_evolution_pages(scan_archive(args.archive), args.outdir, args.setups, args.force)
    print(f'{len(written)} pages written to {args.outdir}')
