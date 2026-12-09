'''
Reading the RAMSES log files of a run directory.

A run directory is holds one run_*.log per repeat. Every log starts with the header written by
the launcher (key: value lines between two lines of #), followed by the header of
RAMSES (compile command, last commit, ...), and ends with the timers.
'''

''' Whether a text is a number (a column of the timer table) '''
def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


''' Value of a "Used memory" line in MB, from its unit. '''
def memory_in_mb(value, unit):
    value = float(value)
    if unit=='kB':
        value = value/1e3
    elif unit=='GB':
        value = value*1e3
    elif unit=='TB':
        value = value*1e6
    return value


''' Read a log in a single pass. Returns a dict with
      meta:   the key: value lines of the header written by the launcher (between
              the first two lines of #), and the compile command from the header
              written by RAMSES (read until "last commit", at most 100 lines after
              the launcher header)
      total:  the total time (first column of the TOTAL line), None if the run
              did not finish
      timers: {name: time} of the timer table at the end of the log. With several MPI
              processes, the lines between TIMER and TOTAL: average time over the
              processes in the second column, name from column 91 (e.g. 'poisson - phi
              multigrid'). The name has a fixed position because the columns before it
              can run together (rank numbers of 4 digits or more). With a single MPI
              process (serial or OpenMP-only on one node), the lines between
              'STEP (rank=' and TOTAL: time in the first column, then %, then the name.
      memory: the largest "Used memory" in the log, in MB (the largest value over
              the ranks at every step), None if not found
      fill:   (grids %, particles %): the highest fill levels of the preallocated
              grid and particle arrays over the run, from the 'mem= 75.0% 77.0%' of the
              'Fine step' lines (each the fullest process), None if not found;
              particles % is None for a run without particles (only one value)
      mesh_grids: number of grids of the mesh, summed over the levels of the last
              'Mesh structure' block, None if not found '''
def read_log(logfile):
    meta = {}
    totals = []
    timers = {}
    memory = None
    fill_grids = None
    fill_particles = None
    # lines of the last 'Mesh structure' block, None before the first one
    mesh_lines = None

    # header: before / inside the launcher block, then the RAMSES header
    start_meta = False
    end_meta = False
    header_done = False
    nlines_header = 0
    in_timers = False
    # timer table of a single MPI process: seconds, %, name
    single_rank = False

    with open(logfile, 'r') as f:
        for line in f:
            if not header_done:
                if (not start_meta) and line.startswith("##################"):
                    start_meta = True
                elif start_meta and (not end_meta):
                    if line.startswith("##################"):
                        end_meta = True
                    else:
                        try:
                            [key, value] = line.strip().split(': ')
                            meta[key] = value
                        except ValueError:
                            pass
                else:
                    stripped = line.strip()
                    if stripped.startswith('compile command'):
                        meta['compile command'] = stripped.split('=', 1)[1].strip()
                    elif stripped.startswith('last commit'):
                        header_done = True
                    if not header_done:
                        nlines_header += 1
                        if nlines_header > 100:
                            header_done = True

            if 'Used memory' in line:
                value, unit = line.split()[2:4]
                mem = memory_in_mb(value, unit)
                memory = mem if memory is None else max(memory, mem)

            # 'Fine step=... mem=75.0% 77.0%': grids and particles (the latter absent
            # without particles, e.g. sedov)
            # (plain comparisons rather than a regex: there are many such lines in a long run)
            if 'mem=' in line:
                levels = line.split('mem=')[1].split('%')
                grids = float(levels[0])
                if fill_grids is None or grids>fill_grids:
                    fill_grids = grids
                if len(levels)>2:
                    particles = float(levels[1])
                    if fill_particles is None or particles>fill_particles:
                        fill_particles = particles
            # a new block starts the list again, so that the last block is kept; the
            # lines are only parsed at the end, there are many blocks in a long run
            if 'Mesh structure' in line:
                mesh_lines = []
            elif ' grids (' in line and mesh_lines is not None:
                mesh_lines.append(line)

            # every line containing TOTAL (as grep TOTAL)
            if 'TOTAL' in line:
                totals.append(float(line.split()[0]))
            # lines between TIMER and TOTAL (as awk '/TIMER/{flag=1; next}/TOTAL/{flag=0} flag')
            if 'TIMER' in line:
                in_timers, single_rank = True, False
                continue
            # header of the timer table of a single MPI process: 'seconds  %  STEP (rank= 1)'
            if 'STEP (rank=' in line:
                in_timers, single_rank = True, True
                continue
            if 'TOTAL' in line:
                in_timers = False
            # other ranks can print in the middle of the table (e.g. 'npart= ... for PE= ...'):
            # only the lines starting with a number and with a timer name are read
            if in_timers and single_rank:
                columns = line.split(None, 2)
                if len(columns)==3 and is_number(columns[0]):
                    timers[columns[2].strip()] = float(columns[0])
            elif in_timers:
                columns = line.split()
                if len(columns)>1 and is_number(columns[0]) and line[90:].strip():
                    timers[line[90:].strip()] = float(columns[1])

    # 'Level 10 has  134217728 grids (...)'
    mesh_grids = None if mesh_lines is None else sum(int(line.split()[3]) for line in mesh_lines)

    # a finished run prints a single TOTAL line
    if len(totals)>1:
        print(f'WARNING: {len(totals)} TOTAL lines in {logfile}, the last one is used')
    return {'meta': meta, 'total': totals[-1] if totals else None, 'timers': timers, 'memory': memory,
            'fill': None if fill_grids is None else (fill_grids, fill_particles), 'mesh_grids': mesh_grids}
