# Migrating old benchmark data to the new layout

Guide for sorting the old benchmark archives and copying the data worth keeping into the new
layout. Written 2026-12-04, from a survey of the archives in `~/Dropbox/SPACE/`.

**Rules**
- The old archives are read only: never move, rename or delete anything in them.
- Copy into a new destination folder, e.g. `~/Dropbox/SPACE/BENCHMARK_ARCHIVE/` (ask Tine which
  one), one **benchmark results** folder per code version × cluster × benchmark setup.
- What is worth keeping is Tine's decision: first inspect and report, then copy what was agreed.
- Terminology: a **benchmark results** folder is one code version × cluster × setup; a
  **benchmark setup** (or setup) is sedov, cosmo, galaxy, ... "Cell" only means an AMR cell.

## 1. The new layout (the target)

```
benchmark_<branch>_<commit date>_<commit>_<cluster>_<setup>/
├── builds/
│   ├── benchmark_exe_<variant>3d           executable, variant = ser, mpi, omp or hyb
│   ├── benchmark_exe_<variant>3d.txt       build info
│   ├── benchmark_exe_<variant>3d.env       modules and compiler versions   (new runs only)
│   └── benchmark_exe_<variant>3d.make.log  build log                        (new runs only)
├── launches.txt                            launcher commands                (new runs only)
└── reso<R>_nodes<N>_cores<C>_mpi<P>_omp<M>/
    ├── job.sh                              job script
    ├── <setup>_<R>.nml                     namelist
    ├── run_<date>_<job id>.log             RAMSES log, one per repeat
    ├── slurm_<job id>.out                  Slurm output
    └── slurm_<job id>.err                  Slurm errors
```

Full description: `doc/benchmarking/result_data_layout.md`.

**Folder name** (read by `parse_results_dir` in `gather/results.py`; no `_` in cluster or setup):
- `<branch>`: RAMSES branch, e.g. `dev`, `openmp` (it may contain `_`).
- `<commit date>`: committer date of the RAMSES commit, `YYYY-MM-DD`:
  `git -C ~/Codes/ramses_clean log -1 --format=%cd --date=format:%Y-%m-%d <commit>`.
- `<commit>`: first 8 characters of the commit hash.
- `<cluster>`: lower case, as in `clusters/`: `marenostrum`, `lumi`, `leonardo`, `meluxina`,
  `discoverer`, ...
- `<setup>`: as in `setups/`: `sedov`, `cosmo`, `galaxy`, `sedov-amr`, `cosmo-amr`, ...

**Run directory name** (read by `parse_run_dir`): exactly 5 fields.
- R: resolution label, e.g. `1024`, `highres`, `lvl8-12`.
- N: number of nodes.
- C: cores used per node, P × max(M, 1).
- P: MPI processes per node, 0 for OpenMP-only.
- M: OpenMP threads per process: 0 for MPI-only, 1 for the hybrid executable with 1 thread.

**Builds**
- There is one executable per build. The run directories hold no executables.
- Name of a migrated build: `<exe>_<YYYY-MM-DD_HHMMSS>`, from the compile date in the binary.
- The `.txt` of a migrated build gives:
  - where it came from;
  - which logs used it (by compile date);
  - the compile dates of identical rebuilds;
  - the RAMSES log header lines.

**Not available in old data, and that's fine:** `launches.txt`, the `.env` and `.make.log` build
files, and the uncommitted-changes flag.

## 2. The old archives

| Archive | Size | Layout | Notes |
|---|---|---|---|
| `DATA_ARCHIVE_RELEASE/<cluster>/benchmark_<branch>_<date>_<commit>/<setup>/` | 1.9 GB | new run dir names | release campaigns (dev branch); some already in the new style |
| `DATA_ARCHIVE_OPENMP_DEV/<cluster>/benchmark_<branch>_<date>_<commit>/<setup>/` | 7.6 GB | new run dir names | OpenMP development. `f5b7b39b` (all clusters) and MeluXina `e9846974` are already migrated (see §5). `discoverer_to_check/` and a top-level `benchmark_openmp_particle_list_improvements2_2026-08-17_cd68e57b/` are special cases |
| `DATA_ARCHIVE_DEV/meluxina/` | small | new run dir names | |
| `DATA_ARCHIVE_v1/<cluster>/benchmark_<...>/<setup>/` | 34 GB | mostly **old run dir names** | about 100 experiments, folder names often without date (`benchmark_dev_04c1009b`) or with a feature name (`benchmark_combo_trace_uslope_<commit>`). Contains MAQAO profiling results and simulation outputs |
| `benchmarks/` | 626 MB | **ad hoc** | first tests (2024–2025): `<cluster>/strong_scaling_sedov2048/nodes128/`, run dirs `nodesN`, `nodesN_resoN`, `nodesN_threadsN`, no launcher header |

The run dir name patterns found:

| Pattern | Where | Missing information |
|---|---|---|
| `reso<R>_nodes<N>_cores<C>_mpi<P>_omp<M>` | RELEASE, OPENMP_DEV, DEV, part of v1 | none |
| `nodes<N>_reso<R>_omp<M>` (also `resohighres`, `resomediumres`) | most of v1, part of benchmarks | C and P: get from the log |
| `nodes<N>_reso<R>`, `nodes<N>`, `nodes<N>_threads<T>` | benchmarks | resolution and/or threads: from the parent folder name, the namelist and the log |

Executable names: `benchmark_exe_{ser,mpi,omp,hyb}3d` in the newer data. The older data has
`benchmark_exe_3d` for every variant: get the variant from the compile command (`OPENMP=`,
`MPI=`) or from the configuration of the run.

## 3. Inspecting an old benchmark folder

For each folder, find out: setup, cluster, RAMSES commit and branch, configurations, number of
repeats, finished or crashed, which files are there besides the logs.

**Structure**
```bash
F=~/Dropbox/SPACE/DATA_ARCHIVE_v1/meluxina/benchmark_dev_04c1009b
find $F -maxdepth 3 -type d | sort                     # setups and run dirs
ls $F/sedov | sed -E 's/[0-9]+/N/g' | sort | uniq -c   # run dir name patterns
du -sh $F; find $F -type f | sed 's|.*/||; s/[0-9]\+/N/g' | sort | uniq -c | sort -rn | head -20
```
Anything other than `run_*.log`, `slurm_*`, `job.sh`, `*.nml` and `benchmark_exe_*` is not part
of the new layout and is not copied. This includes outputs (`output_*`, `amr_*.out*`,
`hydro_*`, `grav_*`), MAQAO reports (`*.html`, `*.csv`, `*.json`, `*.lprof`, `env_*.txt`) and
`done` files. Report them, since some may be worth keeping elsewhere.

**The log header.** Each `run_*.log` starts with up to two blocks:
1. The launcher block, between two lines of `#`. Newer data only:
   ```
   Benchmark: sedov / Resolution: 1024 / Cluster: meluxina / Partition: cpu / Nodes: 16 /
   MPI per node: 128 / OMP threads: 0 / Job ID: 4609953   (one key: value per line)
   ```
   Older logs start directly with the RAMSES banner.
2. The RAMSES header, always present:
   ```
   Working with nproc =  2048 for ndim = 3       → total MPI processes
   compile date    = 12/11/25-16:47:27            → identifies the build
   compile command = make -- ... OPENMP=0 MPI=1 COMPILER=GNU EXEC=...   (newer RAMSES only)
   local branch    = HEAD
   last commit     = 04c1009b8cb9...               → the code version
   ```
```bash
head -12 $RUN/run_*.log | head -12                     # launcher block, if any
grep -h -m1 "last commit" $F/*/*/run_*.log | sort | uniq -c       # one commit per folder?
grep -h -m1 "compile command" $F/*/*/run_*.log | sort | uniq -c   # one build setup? (ifx vs ifort...)
grep -h -m1 "compile date" $F/*/*/run_*.log | sort | uniq -c      # how many builds
grep -h -m1 "nproc" $RUN/run_*.log                                # total MPI processes
```
- **One folder must be one code version.** If the logs of one old folder name several
  `last commit`, the data has to be split into one benchmark results folder per commit.
- **Mixed compilers or compile options** (several `compile command`) must be split as well.
  See `doc/future_developments.md` for the proposed `<cluster>-<toolchain>` naming. Ask Tine
  before using it.

**Finished runs and repeats.** A finished run has exactly one `TOTAL` line in its timer table, at
the end of the log.
```bash
for d in $F/sedov/*/; do n=$(ls $d/run_*.log 2>/dev/null | wc -l); ok=$(grep -l TOTAL $d/run_*.log 2>/dev/null | wc -l); echo "$(basename $d) $ok/$n finished"; done
```
Crashed logs are kept when copying. The analysis skips them.

**Reading with the new code.** This works only for folders with the new run dir names.
```bash
cd ~/Codes/ramses-benchmarks-prototype2
python -c "
import sys; sys.path.insert(0, 'gather')
from logs import read_log
r = read_log('$RUN/run_xxx.log'); print(r['meta'], r['total'], len(r['timers']), r['memory'])"
```
After copying, `python validation/inspect_runs.py <results folder> -o <scratch dir>` shows every
repeat, the outliers (more than 15% slower than the fastest repeat) and the number of repeats
kept. This is the quickest way to judge whether the data is usable (see
`doc/benchmarking/inspect_runs.md`).

**Report per old folder.** Collect this in a table for Tine:
- old path;
- setup;
- cluster;
- commit (and date);
- branch;
- run dir pattern;
- resolutions;
- nodes;
- configurations (MPI × OMP);
- repeats;
- finished / crashed;
- number of builds;
- mixed commits or compilers;
- extra files and size;
- proposed new folder name;
- remarks, e.g. "superseded by release X" or "test of feature Y".

## 4. Copying to the new layout

### Folders with new run dir names: `tools/migrate_results.sh`

```bash
cd ~/Codes/ramses-benchmarks-prototype2
bash tools/migrate_results.sh [-f] <old setup folder> <new benchmark results folder>
# e.g.
bash tools/migrate_results.sh \
    ~/Dropbox/SPACE/DATA_ARCHIVE_RELEASE/meluxina/benchmark_dev_2024-04-29_d2c4c9e3/sedov \
    $DEST/benchmark_dev_2024-04-29_d2c4c9e3_meluxina_sedov
```
- **Reads** only the source. It refuses to write into an existing destination.
- **Run dirs:** copies all `reso*_nodes*_cores*_mpi*_omp*` dirs with rsync, without the
  executables. Other files in the run dirs (outputs, MAQAO files) are copied too, so check the
  source first, and add `--exclude` patterns to the rsync line if needed.
- **`-f`:** keeps only the full-node run dirs (the largest `cores<C>`), for folders that also
  have partial-node runs.
- **Builds:**
  - executables of the same variant that are identical apart from the compile date stored in the
    binary are kept once, as `builds/<exe>_<compile date>`, with a `.txt`;
  - it warns about compile dates named in logs for which no executable is left.
- **Does not check** that all logs have the same commit: do that first (§3).

### Folders with old run dir names (`nodesN_resoN_ompN`, `nodesN`, ...)

The script does not handle these. A script for them has to be written (ask Tine before
starting). For each run dir it must:
1. **Find the configuration.**
   - N and M come from the old name; R from the name, the parent folder or the namelist.
   - P = nproc / N, with nproc from `Working with nproc =` in the log, or from
     `#SBATCH --ntasks-per-node` in `job.sh`.
   - C = P × max(M, 1). Check it against the cores per node of the cluster (full node or not).
2. **Copy.** Copy the logs, `job.sh`, the namelist and the `slurm_*` files into
   `reso<R>_nodes<N>_cores<C>_mpi<P>_omp<M>/` under the new folder. When two old dirs map to the
   same new name, merge them (the log names are unique by job id).
3. **Handle the executable** (`benchmark_exe_3d`): find the variant from the compile command or
   the configuration (P=0 → omp, M=0 → mpi, else hyb). Deduplicate as `migrate_results.sh` does,
   and write a `.txt` with the same content.
4. **Log the mapping**, old dir → new dir, so that the migration can be checked.

### Checks after copying

- Count the logs and run dirs, source against destination (with `-f`: only the full-node ones).
- Logs, namelists and job scripts are byte-identical to the source:
  `diff -r --exclude='benchmark_exe_*' <old run dir> <new run dir>`.
- The source is unchanged: compare a fingerprint, e.g. `find <old> -type f -printf '%p %s %T@\n' | md5sum`
  before and after.
- `python validation/inspect_runs.py <new folder>` runs and shows the expected configurations.
- If an old figure exists for this data (old `visu/` scripts), it can be compared pixel by pixel
  with the old scripts pointed at the new folder through a symlink tree in the old layout. See
  how the paper data was verified in `~/Codes/ramses-benchmarking/MIGRATION.md` and `PLAN.md`.

## 5. Already migrated (don't redo)

All in `~/Dropbox/SPACE/BENCHMARK_ARCHIVE/RAMSES_bench_SPACE-v1.0/` (the paper data):
- `benchmark_openmp_2026-10-14_f5b7b39b_<cluster>_<setup>` for MareNostrum, LUMI and Leonardo
  (sedov, cosmo, galaxy) and MeluXina galaxy;
- `benchmark_openmp_2026-05-20_e9846974_meluxina_{sedov,cosmo}`, full nodes only. `sedov-amr`
  and `cosmo-amr` were left out.
