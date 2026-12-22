## Galaxy benchmark

Benchmark type: Galaxy, AGORA

### Description of the setup
This benchmark models the evolution of an isolated Milky Way-mass galaxy embedded in a dark matter halo. As part of the [AGORA code comparison project](https://sites.google.com/site/santacruzcomparisonproject/), this setup was studied in their [paper II](https://ui.adsabs.harvard.edu/abs/2016ApJ...833..202K/abstract). 

Isolated galaxy setups are widely used to study galaxy-scale physics in a controlled environment, without the complications of cosmological accretion or mergers.

### This variation: AMR without star formation or feedback (SPACE)
For this benchmark, the simulation is evolved for a limited number of coarse timesteps with simplified thermochemistry and no star formation or feedback, to ensure reproducibility and to focus on numerical performance rather than detailed galaxy evolution physics. Adaptive mesh refinement is driven by a quasi-Lagrangian mass criterion (and a Jeans-length condition), resulting in strong refinement in the dense galactic disk while the low-density halo remains coarse. As a consequence, most of the computational work is concentrated in a small fraction of the domain, making this setup particularly demanding for **load balancing, domain decomposition, and AMR communication**. 

Modules benchmarked:
* hydrodynamics
* self-gravity
* particles
* AMR
* load balancing
* communication

### Other versions

Currently none.

### Benchmark results

This setup has been benchmarked on the following clusters:
* [MeluXina](../../results/results_galaxy_meluxina.md)

### OpenMP configuration guidelines

Using OpenMP generally leads to an improvement for the time-to-solution. The optimal number of threads depends on the number of MPI-ranks used (and thus the number of nodes). This is due to the balance between reduced time for the gravity solver versus OpenMP overhead for the particle linked-list book-keeping.

To find the optimimal MPI-OpenMP configuration, the reader is advised to consult the benchmark results on individual clusters.

### How to generate the initial conditions

The initial conditions used for the benchmarks can be downloaded from [Zenodo](https://zenodo.org/records/25394744).
The rest of this section explains how they were generated.

The code to generate the initial conditions is included in the source code of RAMSES (ramses/utils/ic/galaxy ic/Galic). It is written in C and the default Makefile uses `gcc` to compile the code. The only thing you may need to change is the number of particles, which is hardcoded in `main.c`:
```
  N_HALO= 125000;  /* desired number of particles in dark halo */
  N_DISK= 125000;  /* desired number of collisionless particles in disk */
  N_GAS=  125000;  /* number of gas particles in disk */
  N_BULGE= 12500;  /* number of bulge particles */
```
To generate the ICs:
```
cd ramses/utils/ic/galaxy ic/Galic
make clean
make
mkdir ICs_mediumres
./galic_MakeDiskGalaxy ICs_mediumres/ > ic.log
```
This will generate the following files in the directory `ICs_mediumres`:
```
ic_part
info.txt
params.txt
Vcirc.dat
```
(remark that the `/` in the folder name is important, otherwise the files will be outputted in the current directory with names such as `ICs_mediumresVcirc.dat`).

For this benchmark, we provide namelists for three different resolutions:


 The resolution and computational cost is defined by a combination of the number of particles for each component (dark matter -- DM, stellar disk -- SD, stellar bulge -- SB) and the resolution of the grid as set by the minimum and maximum refinement level (ℓ_min and ℓ_max). We specify three setups:

| Parameter | low | medium  | high |
|----------|----------------|-------------------|-----------------|
| N_HALO      | 1.25 × 10⁵     | 10⁶               | 8 × 10⁶         |
| N_DISK      | 1.25 × 10⁵     | 10⁶               | 8 × 10⁶         |
| N_BULGE     | 1.25 × 10⁴     | 10⁵               | 8 × 10⁵         |

TODO: does it matter what to take for N_GAS?

### Detailed description of the initial conditions

The initial conditions are generated with MAKEDISK, originally written by Volker Springel and adapted to make ICs readable for RAMSES (see [Rosdahl et al. 2015](https://ui.adsabs.harvard.edu/abs/2015MNRAS.451...34R/abstract)). The IC generation code is written in C and is part of the public version of the RAMSES code (under ramses/utils/ic/galaxy ic/Galic). 
  
The setup consists of a dark matter halo with an NFW density profile (Navarro et al. 1997) in which the galaxy is embedded and the galaxy itself which is composed of an exponential disk of stars and gas, and a stellar bulge with a Hernquist (1990) profile. The total mass of the system is divided amongst its components as follows (set in the IC generator):
* bulge mass fraction = 0.004
* disk mass fraction = 0.04
* gas fraction in the disk $f_\mathrm{gas}=0.2$

Further properties that either need to be set, or are calculated by the IC code, are
* Dark matter halo
   * rotational velocity $v_{c,200} = 150$ km/s
   * virial mass $M_{200} = v_{c,200}^{3} / (10 G H_0) = 1.074 \times 10^{12}$ Msun (calculated)
   * virial radius $R_{200} = 205.5$ kpc (calculated)
   * concentration $c = 10$
   * spin $\lambda = 0.04$
* Stellar disk
   * disk stellar mass $M_{d,*} = 3.438 \times 10^{10}$ Msun (calculated)
   * scale radius $r_d = 3.43$ kpc (calculated)
   * scale height $z_d = 0.1 r_d$
* gass disk
   * disk gas mass $M_{d,g} = 8.593 \times 10^{9}$ Msun (calculated)
* Stellar bulge
   * mass $M_{b,*} = 4.297 \times 10^{9}$ Msun (calculated)
   * scale length $r_b = 0.1 r_d$




The box size of the compational domain is set to 400 kpc. The resolution and computational cost is defined by a combination of the number of particles for each component (dark matter -- DM, stellar disk -- SD, stellar bulge -- SB) and the resolution of the grid as set by the minimum and maximum refinement level (ℓ_min and ℓ_max). We specify three setups:

| Parameter | Low resolution | Medium resolution | High resolution |
|----------|----------------|-------------------|-----------------|
| N_DM      | 1.25 × 10⁵     | 10⁶               | 8 × 10⁶         |
| N_SD      | 1.25 × 10⁵     | 10⁶               | 8 × 10⁶         |
| N_SB      | 1.25 × 10⁴     | 10⁵               | 8 × 10⁵         |
| ℓ_min     | 7              | 8                 | 9               |
| ℓ_max     | 12             | 13                | 14              |
| Δx_max   | 3125 pc        | 1562 pc           | 781 pc          |
| Δx_min   | 98 pc          | 49 pc             | 24.5 pc         |

