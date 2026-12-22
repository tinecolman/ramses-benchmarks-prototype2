'''
Results pages: markdown pages with the figures and tables of the benchmark results of the archive,
for the users (scaling numbers of a version on a cluster) and the developers (performance across
code versions). They are published in https://github.com/ramses-organisation/ramses-benchmarks-results.

This script makes all of them, with the following scripts, which can also be run on their own:
  generate_result_page.py       version_<version>/<setup>_<cluster>.md: one page per benchmark
                                results folder
  generate_evolution_page.py    evolution/<setup>.md: performance across code versions
  generate_overview_tables.py   the tables in README.md and previous_releases.md
The result and evolution pages are entirely generated: do not edit them by hand, change the scripts.
README.md and previous_releases.md are written by hand, only their tables are replaced.
The settings (setups shown, versions in development) and the shared functions are in page_utils.py.

Examples (from any folder), all pages, and those to update after adding results of cosmo on Leonardo:
    python publish/generate_all_pages.py ~/Dropbox/SPACE/BENCHMARK_ARCHIVE -o ../ramses-benchmarks-results
    python publish/generate_all_pages.py $ARCHIVE -o ../ramses-benchmarks-results --setups cosmo --clusters leonardo
'''

from page_utils import scan_archive, parse_arguments
from generate_result_page import make_result_pages
from generate_evolution_page import make_evolution_pages
from generate_overview_tables import update_overview_tables


if __name__ == '__main__':
    args = parse_arguments(__doc__, ['setups', 'clusters', 'force'])
    versions = scan_archive(args.archive)
    written = make_result_pages(versions, args.outdir, args.setups, args.clusters)
    written += make_evolution_pages(versions, args.outdir, args.setups, args.force)
    print(f'{len(written)} pages written to {args.outdir}')
    # last: the tables link to the pages that exist
    update_overview_tables(versions, args.outdir)
