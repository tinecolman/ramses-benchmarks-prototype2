'''
Overview tables of the results: update the tables (clusters × setups, one per code version) in the
main page (README.md) and the page of the previous releases (previous_releases.md) of the results.
These pages are written by hand: only the text between the two markers of a table is replaced,

    <!-- table 2026.05 -->
    <!-- end table 2026.05 -->

with the version as in the archive (RAMSES_bench_<version>). To add a table, put the two markers in
the page and run this script. ✓ is linked to the result page if it exists in the output folder, so
run it after generate_result_page.py; ✓* is another toolchain than the default one of the cluster.

The archive may be incomplete: the results of a table that are not in the archive are kept (remove
them by hand if needed), and the table of a version that is not in the archive is not changed.
Settings and archive: see page_utils.py.

Example (from any folder):
    python publish/generate_overview_tables.py $ARCHIVE -o ../ramses-benchmarks-results
'''

import os
import re

# page_utils first: it gives access to the scripts of gather/
from page_utils import SETUPS, OTHER_TOOLCHAIN, scan_archive, parse_arguments
from results import cluster_label

# pages with tables, in the output folder
PAGES = ['README.md', 'previous_releases.md']
# a table with its markers: groups start marker, version, table, end marker
TABLE = re.compile(r'(<!-- table (\S+) -->\n)(.*?)(<!-- end table \2 -->)', re.DOTALL)


''' Cells of an existing markdown table: {(cluster name, setup): cell}, without the empty ones '''
def read_table(text):
    rows = [[cell.strip() for cell in line.strip().strip('|').split('|')]
            for line in text.splitlines() if line.startswith('|')]
    if len(rows)<2:
        return {}
    return {(row[0], setup): cell for row in rows[2:] for setup, cell in zip(rows[0][1:], row[1:]) if cell}


''' Cells of a version of the archive (scan_archive), as read_table: ✓ per benchmark results folder,
    linked to its page if it exists in outdir; ✓* for another toolchain '''
def archive_cells(outdir, version, version_info):
    cells = {}
    for (cluster, setup), entry in version_info['entries'].items():
        mark = '✓*' if entry['other_toolchain'] else '✓'
        page = f'version_{version}/{setup}_{cluster}.md'
        cells[(cluster_label(cluster), setup)] = (f'[{mark}]({page})' if os.path.exists(os.path.join(outdir, page))
                                                  else mark)
    return cells


''' Markdown table of the cells, clusters in alphabetical order, with a note if there is a ✓* '''
def write_table(cells):
    found = {setup for cluster, setup in cells}
    setups = [s for s in SETUPS if s in found] + sorted(found - set(SETUPS))
    lines = ['| Cluster | ' + ' | '.join(setups) + ' |', '|---|' + ':---:|'*len(setups)]
    for cluster in sorted({cluster for cluster, setup in cells}, key=str.lower):
        lines.append(f'| {cluster} | ' + ' | '.join(cells.get((cluster, s), '') for s in setups) + ' |')
    if any('✓*' in cell for cell in cells.values()):
        lines += ['', OTHER_TOOLCHAIN]
    return '\n'.join(lines) + '\n'


''' Update the tables of the pages PAGES in outdir from the versions (scan_archive).
    Returns the names of the pages with tables. '''
def update_overview_tables(versions, outdir):
    updated = []
    for name in PAGES:
        page = os.path.join(outdir, name)
        if not os.path.exists(page):
            print(f'WARNING: no {page}, its tables are not made')
            continue
        with open(page) as infile:
            text = infile.read()
        done = []

        def new_table(match):
            start, version, old, end = match.groups()
            if version not in versions:
                print(f'WARNING: version {version} is not in the archive, its table in {name} is not changed')
                return match.group(0)
            cells = read_table(old)
            new = archive_cells(outdir, version, versions[version])
            kept = sorted(set(cells) - set(new))
            if kept:
                print(f'{name}, {version}: kept, not in the archive: ' + ', '.join(f'{s} on {c}' for c, s in kept))
            cells.update(new)
            done.append(version)
            return start + '\n' + write_table(cells) + '\n' + end

        new_text, count = TABLE.subn(new_table, text)
        if count==0:
            print(f'WARNING: no tables in {page}, add the markers <!-- table <version> --> and '
                  '<!-- end table <version> -->')
            continue
        if new_text!=text:
            with open(page, 'w') as out:
                out.write(new_text)
        print(f'{len(done)} of {count} tables updated in {page}')
        updated.append(page)
    return updated


if __name__ == '__main__':
    args = parse_arguments(__doc__)
    update_overview_tables(scan_archive(args.archive), args.outdir)
