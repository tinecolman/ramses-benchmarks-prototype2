# TODO

## Design

- **One loader of the runs.** `validation/runs.py` (`find_runs`, `is_completed`) and
  `gather/results.py` + `gather/logs.py` (`load_results`, `read_log`) both read the run directories,
  with different tests for a finished run ('Run completed' and the TOTAL line, or any line with
  TOTAL). Merge them into `gather/`.
- **Other job schedulers** than Slurm, e.g. PBS (`qsub`). Slurm commands are in
  `launch_tools/slurm_tools.sh` (`sacctmgr`, `sacct`, `squeue`), in the launcher and
  `build_tools.sh` (`sbatch`), and in the job scripts (`srun`, `sacct`, `#SBATCH` in
  `HPCclusters/<cluster>/job_script_params.sh`).

## Cleanup before publishing

- `visu/`: old scripts, they import modules that no longer exist. Remove.
- `tools/`: `migrate_f5b7b39b.sh`, `migrate_results.sh` and `convert_old_rundirs.py` were for the
  migration of our own old data. Remove or move out of the package.
- `studies/`: scripts with hard-coded paths to our archive (`/home/tcolman/Dropbox/...`). Move to a
  separate repository, or make the paths arguments and mark them as examples.
- `results/` (old pages, tracked) and `new_results/` (new pages, untracked, linked from the
  README): keep one, commit it.
- `.gitignore`: `*.txt`, `*.png` and `result*.md` are ignored everywhere, and some tracked folders
  are ignored (`setups/galaxy-agora-cg`, `setups-mini-ramses`). New files of contributors (e.g.
  `HPCclusters/leonardo/topology_dcgp.txt`, images of a setup description) are then ignored
  without notice. Restrict the patterns to the folders where the files are generated.
- Incomplete clusters: `HPCclusters/deucalion` (only `cluster_description.md`) and
  `HPCclusters/psmn-cascade` (no `cluster_description.md`, no `openmp.sh`). Complete, remove or
  mark as untested in `doc/benchmarking/clusters.md`.
- `gather/timings.py`: remove the `TC:` review notes (or act on them: rename
  `get_cores_per_node`, cores per node from the cluster rather than from the runs).
- `tools/setup_sandbox.sh`: personal account and folder names (`ehpc414`, `ramses_tine_github`);
  commit it if it stays.
- `doc/benchmarking/adding_a_cluster.md` and `adding_a_setup.md`: "add a link in the README of this
  repository", the lists are in `doc/benchmarking/clusters.md` and `setups.md`.
- Docstrings: the descriptions are strings placed before the `def`, so `help()` and editors do not
  show them. Move them inside the functions.
- Initial conditions: upload to Zenodo and replace "link to come" in
  `doc/benchmarking/running_benchmarks.md`, `setups/cosmo/description.md` and
  `setups/galaxy/description.md`.
