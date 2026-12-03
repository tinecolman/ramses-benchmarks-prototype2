'''
Reading parameters from the RAMSES namelist of a run directory (the *.nml file
copied there by the launcher).

Example:
    from namelist import read_namelist, namelist_value, allocation_per_process
    text = read_namelist(run_dir)
    ngridmax, npartmax = allocation_per_process(text, nprocs=128)
'''

import os
import re
import glob


''' Text of the namelist of a run directory (the first *.nml file), None if there is none '''
def read_namelist(run_dir):
    files = sorted(glob.glob(os.path.join(run_dir, '*.nml')))
    if len(files)==0:
        return None
    with open(files[0]) as f:
        return f.read()


''' Value of a numerical parameter in a namelist text (e.g. ngridmax=2000000,
    also with a Fortran exponent such as 1.5d9), None if it is not set '''
def namelist_value(text, name):
    match = re.search(rf'^\s*{name}\s*=\s*([0-9.eEdD+]+)', text, re.M | re.I)
    return float(match.group(1).lower().replace('d', 'e')) if match else None


''' Number of grid and particle slots allocated per MPI process, (ngridmax, npartmax).
    The namelist sets either the number per process (ngridmax, npartmax) or the
    total (ngridtot, nparttot), which RAMSES divides by the number of processes
    (integer part). A value is None if neither is set. '''
def allocation_per_process(text, nprocs):
    values = []
    for per_process, total in [('ngridmax', 'ngridtot'), ('npartmax', 'nparttot')]:
        value = namelist_value(text, per_process)
        if value is None and namelist_value(text, total) is not None:
            value = namelist_value(text, total)/nprocs
        values.append(None if value is None else int(value))
    return tuple(values)
