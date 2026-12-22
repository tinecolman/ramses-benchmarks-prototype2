'''
Result page of one benchmark results folder of the archive, version_<version>/<setup>_<cluster>.md
in the output folder, with the figures in images/. The version is the name of the
RAMSES_bench_<version> folder it is in. With --compare, the page compares it with another
benchmark results folder of the same setup (the reference), e.g. a version in development with
the latest release.

generate_all_pages.py makes the pages of the whole archive: the latest release, and the versions
in development compared with the latest release on the same cluster (make_result_pages).

The figures and tables are made by the scripts of analysis/ (plot and table functions), see
doc/analysis/. Settings and archive: see page_utils.py.

Examples (from any folder; run generate_overview_tables.py afterwards to link new pages):
    python publish/generate_result_page.py $ARCHIVE/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_lumi_sedov \
        -o ../ramses-benchmarks-results
    python publish/generate_result_page.py $ARCHIVE/RAMSES_bench_SPACE-v1.0/benchmark_openmp_2026-10-14_f5b7b39b_lumi_sedov \
        --compare $ARCHIVE/RAMSES_bench_2026.05/benchmark_dev_2026-05-20_7050a55b_lumi_sedov -o ../ramses-benchmarks-results
'''

import argparse
import os
import sys

from matplotlib import pyplot as plt

# page_utils first: it gives access to the scripts of analysis/, gather/ and validation/
from page_utils import (DEVELOPMENT, DATA_LINE, WIDTH_PAIR, WIDTH_ONE, WIDTH_GRID, WIDTH_REPEATS,
                          releases, repo_link, folder_entry, version_text, image, reso_blocks, md_table, by_reso,
                          version_columns, fastest, contents_and_sections)
from results import load_results, resolutions, cluster_label
import execution_time
import strong_scaling
import weak_scaling
import version_speedup
import openmp_configs
import memory
import grids_in_use
import particles_in_use
import inspect_runs

# names of the colors of the reference (the folder compared with) and the compared version in the comparison
# figures (execution_time, strong_scaling and weak_scaling with two folders)
REF_COLOR, COMPARED_COLOR = 'dark blue', 'orange'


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


''' The configuration shown for a folder in the comparison figures: the fastest one, MPI-only if
    it has no OpenMP runs '''
def shown_config(openmp):
    return 'the fastest MPI×OpenMP configuration on every number of nodes' if openmp else 'MPI-only'


''' Section 1, execution time and speedup, of a folder compared with the reference folder:
    (title, text). openmp, ref_openmp: whether they have OpenMP runs '''
def section_time_compare(d, ref, labels, setup, resos, images, page_dir, openmp, ref_openmp):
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
            if openmp:
                columns = [c.replace(f'{v} [s]', f'{v} [s] (MPI×OMP)') for c in columns]
            speedup = {row[0]: row[1] for row in speedups.get(reso, ([], []))[1]}
            rows = [row + [f'×{speedup[row[0]]}' if row[0] in speedup else '-'] for row in rows]
            text += '\n' + md_table(columns + ['speedup'], rows)
        return text
    intro = (f'Left: time of a run of {setup} as a function of the number of nodes, for '
             f'{version_text(vref)} ({REF_COLOR}, {shown_config(ref_openmp)}) and {version_text(v)} '
             f'({COMPARED_COLOR}, {shown_config(openmp)}). The marker of every point shows its configuration (MPI processes per node × OpenMP '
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
    # grids and particles in use (no particle figure for a setup without particles)
    figs_grids = by_reso(grids_in_use.plot(d, configs='all', resos=['all'], outdir=images, runs=runs), setup, resos)
    figs_particles = by_reso(particles_in_use.plot(d, configs='all', resos=['all'], outdir=images, runs=runs),
                             setup, resos)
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
        # the grids and particles in use, next to the memory
        for fill_figs, name in [(figs_grids, 'Grids'), (figs_particles, 'Particles')]:
            if reso in fill_figs:
                text += image(fill_figs[reso], page_dir, WIDTH_PAIR, f'{name} in use, {setup} {reso}') + '\n'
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
                 'number of nodes; the dotted line is the ideal decrease from the lowest memory on the fewest nodes. '
                 'Right: reduction of the memory with respect to MPI-only on the same number of nodes; ×2 means '
                 'half the memory. With fewer MPI processes, fewer ghost cells are needed at the borders of the '
                 'MPI domains.')
    else:
        intro = ('Memory per node used by the simulation as a function of the number of nodes; the dotted line '
                 'is the ideal decrease from the fewest nodes.')
    intro += (' RAMSES prints the memory of the MPI process that uses the most; the memory per node is that '
              'value times the number of MPI processes per node, so it is an upper estimate. It is the largest '
              'value over the run and over its repeats. See '
              f'[Memory footprint]({repo_link("doc/analysis/memory.md")}).')
    intro += ('\n\nAfter the memory: the number of grids' + (' and particles' if figs_particles else '') + ' in use, '
              'summed over the MPI processes, as a function of the number of nodes. The difference with the '
              'grids of the mesh (dotted line)' + (' or with the number of particles given in the '
              f'[description of the setup]({repo_link(f"setups/{setup}/description.md")})' if figs_particles else '')
              + ' is the overhead of the domain decomposition: the ghost zones and the imbalance between '
              'processes. It shows how fast the ghost zones grow with the number of MPI processes, and helps to '
              'choose ngridmax' + (' and npartmax' if figs_particles else '') + '. It is the fill level of the '
              'fullest process times the size of the arrays and the number of processes, so an upper estimate. '
              f'See [Grids in use]({repo_link("doc/analysis/grids_in_use.md")})'
              + (f' and [Particles in use]({repo_link("doc/analysis/particles_in_use.md")})' if figs_particles else '')
              + '.')
    return 'Memory', intro + '\n\n' + reso_blocks(resos, block)


''' Last section, about these numbers, with the repeats of every run: (title, text) '''
def section_about(d, ref, labels, runs, ref_runs, setup, resos, images, page_dir):
    v = labels[d]
    figs = by_reso(inspect_runs.plot(d, resos='all', outdir=images, runs=runs), setup, resos)
    # about the scripts and the data
    folders = ', '.join(f'`{os.path.basename(p)}`' for p in ([ref] if ref else []) + [d])
    paragraphs = [f'The figures are made by the scripts of `analysis/` '
                  f'(see [Analysing benchmark results]({repo_link("doc/analysis/README.md")})), '
                  f'from the benchmark results folders {folders}.']
    # about the repeats
    paragraphs.append(
        f'Every point is the mean of the repeats of a run. They are shown below in the '
        f'[inspect runs figure]({repo_link("doc/analysis/inspect_runs.md")}), '
        'with one split panel per MPI×OMP configuration. Each top half shows the execution time, with the line '
        'indicating the mean of the kept repeats (the value used on this page). '
        'The bottom half shows the difference of every repeat with the mean, with ±5% as dotted lines and '
        'the rejection threshold as a red dashed line. '
        'The numbers listed at the top, e.g. 3/3, give the number of kept versus total repeats per number of nodes. '
        'If displayed in red, the data point rests on only one repeat.')
    # about the cores used
    cores = f'All runs use all {cores_text(runs)} cores of the node.'
    if ref is not None:
        cores += (f' For {v}, the fastest MPI×OMP configuration is taken on every number of nodes, MPI-only '
                  'included; ' + (f'{labels[ref]} has MPI-only runs only.' if not has_openmp(ref_runs) else
                                  f'the same for {labels[ref]}.'))
    paragraphs.append(cores)
    def block(reso):
        if reso not in figs:
            return None
        return image(figs[reso], page_dir, WIDTH_REPEATS, f'Repeats of every run, {setup} {reso}')
    return 'About these numbers', '\n\n'.join(paragraphs) + '\n\n' + reso_blocks(resos, block, closed=True)


''' Page of one benchmark results folder (entry of scan_archive or folder_entry) of a version,
    compared with the reference entry of ref_version if given. Returns the page name. '''
def result_page(outdir, version, entry, ref_version=None, ref_entry=None):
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
        sections.append(section_time_compare(d, ref, labels, setup, resos, images, page_dir, openmp,
                                             has_openmp(ref_runs)))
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
    lines = [f'[Results]({os.path.relpath(os.path.join(outdir, "README.md"), page_dir)}) › {version} › '
             f'{setup} on {name}', '', f'# Version {version}: {setup} on {name}', '',
             f'* Benchmark description: [{setup}]({repo_link(f"setups/{setup}/description.md")})',
             f'* Cluster info: [{name}]({repo_link(f"clusters/{cluster}/description.md")})',
             f'* Code version: {version_text(version)} (commit `{info["commit"]}`, branch {info["branch"]}, {info["date"]})']
    if ref is not None:
        ref_cluster = ref_entry['info']['cluster'].split('-')[0]
        ref_page = os.path.join(outdir, f'version_{ref_version}', f'{setup}_{ref_cluster}.md')
        ref_text = version_text(ref_version)
        if os.path.exists(ref_page):
            ref_text = f'[{ref_text}]({os.path.relpath(ref_page, page_dir)})'
        where = '' if ref_cluster==cluster else f' on {cluster_label(ref_cluster)}'
        lines.append(f'* Compared with: {ref_text}{where} (commit `{ref_entry["info"]["commit"]}`)')
    if entry['other_toolchain']:
        lines.append(f'* Toolchain: another one than the default of the cluster ({info["cluster"]})')
    lines += [f'* {DATA_LINE}', '']
    lines += contents_and_sections(sections)
    page = os.path.join(page_dir, f'{setup}_{cluster}.md')
    with open(page, 'w') as out:
        out.write('\n'.join(lines))
    print('Page written to', page)
    return page


''' Make the result pages of the versions (scan_archive) in outdir. setups, clusters: only these
    (None for all). Returns the page names. '''
def make_result_pages(versions, outdir, setups=None, clusters=None):
    all_releases = releases(versions)
    latest = all_releases[0] if all_releases else None
    written = []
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
            written.append(result_page(outdir, version, entry, ref_version, ref_entry))
    return written


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder', help='the benchmark results folder of the page, in a RAMSES_bench_<version> folder')
    parser.add_argument('--compare', metavar='FOLDER',
                        help='benchmark results folder (same setup) to compare with, e.g. of the latest release')
    parser.add_argument('-o', '--outdir', required=True, help='folder of the pages')
    args = parser.parse_args()
    version, entry = folder_entry(args.folder)
    ref_version, ref_entry = folder_entry(args.compare) if args.compare else (None, None)
    if ref_entry and ref_entry['info']['setup']!=entry['info']['setup']:
        sys.exit(f'ERROR: cannot compare {entry["info"]["setup"]} with {ref_entry["info"]["setup"]}')
    result_page(args.outdir, version, entry, ref_version, ref_entry)
