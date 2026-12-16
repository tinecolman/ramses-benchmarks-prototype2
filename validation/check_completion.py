'''
List the runs of one benchmark results folder that did not complete, i.e. without 'Run completed'
at the end of their log, with why they stopped: the last line of the log (often a RAMSES
message such as 'Increase ngridmax' or a missing initial conditions file) and the first error
line of the slurm error file (e.g. a job cancelled at its time limit, an MPI abort).

Usage:
    python3 check_completion.py <benchmark results folder>
'''

import argparse
import re
import sys

from runs import find_runs, config_order, is_completed


# lines of a slurm error file that tell why a run stopped
ERROR_LINE = re.compile(r'error|CANCELLED|killed|Abort|Terminated|TIME LIMIT', re.IGNORECASE)


''' Why a run did not complete, in one line: the last line of its log (often a RAMSES message
    such as 'Increase ngridmax') and the first error line of its slurm error file '''
def failure_reason(run):
    log_lines = [line.strip() for line in run['text'].splitlines() if line.strip()]
    reason = f"log ends with '{log_lines[-1][:80] if log_lines else ''}'"
    if run['err'] is not None:
        with open(run['err']) as f:
            # the spank plugin warnings of some clusters (Leonardo) are not about the run
            errors = [line.strip() for line in f if ERROR_LINE.search(line) and 'spank' not in line]
        if errors:
            # without the time stamp of some Slurm messages, '[2026-11-19T11:58:38.062] '
            error = re.sub(r'^\[[^]]*\]\s*', '', errors[0])
            reason += f", slurm: '{error[:120]}'"
    return reason


''' Print the number of completed runs and why the others stopped '''
def print_completion(runs):
    failed = [run for run in runs if not is_completed(run)]
    print(f'{len(runs)} runs, {len(runs)-len(failed)} completed')
    for run in failed:
        print(f"  NOT COMPLETED {run['run_dir']} job {run['job']}: {failure_reason(run)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    args = parser.parse_args()

    runs = sorted(find_runs(args.results_dir), key=config_order)
    if not runs:
        sys.exit(f'No run logs in {args.results_dir}')
    print_completion(runs)


if __name__=='__main__':
    main()
