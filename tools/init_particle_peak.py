"""
Particles of the busiest MPI rank at the initial placement of the particles of
RAMSES, for every number of ranks up to --nmax: to set the npartmax table
NPARTMAX_BY_RANKS_<reso> of a setup (see set_npartmax_by_ranks in
launch_tools/ngridmax_tools.sh).

RAMSES places the particles of the initial conditions on the rank that owns
their position before the first load balancing. The initial domains are equal
Hilbert key ranges over the box (init_amr.f90), i.e. equal volumes. The keys
are computed with the state diagram of hilbert3d (amr/hilbert.f90), on a grid
of 2^bits cells per dimension. Assumes one coarse cell (nx=ny=nz=1).

Input: an ASCII particle file as read by the merger patch (x y z vx vy vz m per
line, positions in user length units, centred on the galaxy). The galaxy is
shifted by --center + boxlen/2 and the particles outside the box are dropped,
as in patch/hydro/merger/init_part.f90.

Prints, for a list of rank counts, the busiest rank and the maximum of it over
all the rank counts from that one up to --nmax (the value to use for a table
entry, before the margin).

Usage:
    python tools/init_particle_peak.py <ICs>/ic_part --boxlen 400 --nmax 8192
"""
import argparse
import numpy as np

# state_diagram of hilbert3d, [state, 0: next state / 1: Hilbert digit, digit]
STATE_DIAGRAM = np.array([
    1, 2, 3, 2, 4, 5, 3, 5,     0, 1, 3, 2, 7, 6, 4, 5,
    2, 6, 0, 7, 8, 8, 0, 7,     0, 7, 1, 6, 3, 4, 2, 5,
    0, 9, 10, 9, 1, 1, 11, 11,  0, 3, 7, 4, 1, 2, 6, 5,
    6, 0, 6, 11, 9, 0, 9, 8,    2, 3, 1, 0, 5, 4, 6, 7,
    11, 11, 0, 7, 5, 9, 0, 7,   4, 3, 5, 2, 7, 0, 6, 1,
    4, 4, 8, 8, 0, 6, 10, 6,    6, 5, 1, 2, 7, 4, 0, 3,
    5, 7, 5, 3, 1, 1, 11, 11,   4, 7, 3, 0, 5, 6, 2, 1,
    6, 1, 6, 10, 9, 4, 9, 10,   6, 7, 5, 4, 1, 0, 2, 3,
    10, 3, 1, 1, 10, 3, 5, 9,   2, 5, 3, 4, 1, 6, 0, 7,
    4, 4, 8, 8, 2, 7, 2, 3,     2, 1, 5, 6, 3, 0, 4, 7,
    7, 2, 11, 2, 7, 5, 8, 5,    4, 5, 7, 6, 3, 2, 0, 1,
    10, 3, 2, 6, 10, 3, 4, 4,   6, 1, 7, 0, 5, 2, 4, 3]).reshape(12, 2, 8)

REPORTED = [1, 2, 3, 4, 8, 16, 24, 32, 64, 112, 128, 224, 256, 448, 512, 896, 1024,
            2048, 4096, 8192]


''' Hilbert keys of the integer coordinates ix, iy, iz (bits bits each). '''
def hilbert3d(ix, iy, iz, bits):
    key = np.zeros(ix.shape, np.int64)
    state = np.zeros(ix.shape, np.int64)
    for i in range(bits-1, -1, -1):
        digit = ((ix >> i) & 1)*4 + ((iy >> i) & 1)*2 + ((iz >> i) & 1)
        key = key*8 + STATE_DIAGRAM[state, 1, digit]
        state = STATE_DIAGRAM[state, 0, digit]
    return key


''' Particles of the busiest rank for 0..nmax ranks (index: number of ranks). '''
def busiest_rank(positions, boxlen, nmax, bits):
    cells = np.clip((positions/boxlen*2**bits).astype(np.int64), 0, 2**bits-1)
    keys = np.sort(hilbert3d(cells[:, 0], cells[:, 1], cells[:, 2], bits))
    peak = np.zeros(nmax+1, np.int64)
    for n in range(1, nmax+1):
        bounds = np.searchsorted(keys, (np.arange(n+1)*8**bits)//n)
        peak[n] = np.diff(bounds).max()
    return peak


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('ic_file', help='ASCII particle file (x y z vx vy vz m per line)')
    parser.add_argument('--boxlen', type=float, required=True, help='boxlen of the namelist')
    parser.add_argument('--center', type=float, nargs=3, default=[0., 0., 0.],
                        help='gal_center of the namelist (default 0 0 0)')
    parser.add_argument('--nmax', type=int, default=8192, help='largest number of ranks (default 8192)')
    parser.add_argument('--bits', type=int, default=12, help='Hilbert key bits per dimension (default 12)')
    args = parser.parse_args()

    data = np.fromfile(args.ic_file, sep=' ').reshape(-1, 7)
    positions = data[:, :3] + np.array(args.center) + args.boxlen/2
    inside = np.all(np.abs(positions - args.boxlen/2) < args.boxlen/2, axis=1)
    positions = positions[inside]
    print(f'{len(positions)} of {len(data)} particles in the box')

    peak = busiest_rank(positions, args.boxlen, args.nmax, args.bits)
    from_here = np.maximum.accumulate(peak[::-1])[::-1]
    print(f'{"ranks":>6} {"busiest rank":>13} {"max for >= ranks":>17}')
    for n in [n for n in REPORTED if n <= args.nmax]:
        print(f'{n:6d} {peak[n]:13d} {from_here[n]:17d}')


if __name__ == '__main__':
    main()
