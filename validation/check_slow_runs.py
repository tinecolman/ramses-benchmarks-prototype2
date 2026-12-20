'''
Classify the slow runs of one benchmark results folder and look for bad nodes.

Every completed run is compared with the fastest repeat of its configuration. A run more than
5% slower (SLOW_FACTOR) is classified as:
  stall      most of the extra time comes from one or a few steps much longer than the
             others: all processes waited (a hiccup of the file system or the network)
  imbalance  the slowest process in the compute timer (the timer of kind compute in
             gather/timer_modules.md, i.e. without communication, with the most time) is more than 10% (IMBALANCE_FACTOR) further above the average than in the fastest
             repeat: one slow node. Its host is found from the MPI binding in
             slurm_<jobid>.err, when the cluster prints it (see check_binding.py).
  uniform    all steps slower, without a slow process (e.g. network contention)
For every slow run, the timers with the most extra time (average over the processes, compared
with the fastest repeat) tell which part of the code slowed down: communication-heavy timers
(e.g. ghostzones, poisson - phi multigrid) point at the network, compute timers at the nodes.
The slow runs are listed per kind, the stalls by start time (stalls of runs that started close
together point at a problem of the cluster at that time).

Then the suspect nodes, which are in no run without problem or hardly any:
  - the nodes holding the slowest process of at least two imbalanced runs, or of one if
    the node is in no run without problem;
  - when the binding is not printed: the nodes in at least two slow runs that are not
    explained otherwise (not a stall, not an imbalance with a known slowest node) and in no
    run without problem. Large jobs share many nodes, so the other nodes of the runs slowed
    down by a known bad node are not counted. When many large runs are slow together (e.g.
    network contention), all their nodes qualify: only the first MAX_SUSPECTS are printed.

Usage:
    python3 check_slow_runs.py <benchmark results folder>
'''

import argparse
import re
import statistics
from collections import Counter, defaultdict

from colors import red, green, yellow, cyan, bold
from runs import load_runs, is_completed, read_mpi_masks, results_setup, TOTAL
from timings import timer_kind, add_timer_table_argument  # noqa: E402 (gather/, on the path after runs)


# slower than the fastest repeat of the configuration by more than this factor: a slow run
SLOW_FACTOR = 1.05
# imbalance (max/average of the compute timer) larger than in the fastest repeat by this factor
IMBALANCE_FACTOR = 1.10
# color of each kind of slow run: one slow node is the most actionable
KIND_COLOR = {'stall': yellow, 'imbalance': red, 'uniform': cyan}
# the kinds of slow runs, in the order of the report, with what they mean
KINDS = {'stall': 'a few steps much longer than the others, all processes waited '
                  '(file system or network hiccup); by start time',
         'imbalance': 'one process slower than the others in a compute timer: one slow node',
         'uniform': 'all steps slower, no slow process (e.g. network contention)'}
# at most this many suspect nodes are printed, the strongest first
MAX_SUSPECTS = 10

STEP_TIME = re.compile(r'Time elapsed since last coarse step:\s*(\S+)')
NODE_LIST = re.compile(r'Node list: (\S+)')
START = re.compile(r'run_(\S+?)_\d+\.log$')


''' Host names of a Slurm node list, e.g. 'gs17r1b[01-03,07],lrdn4780' ->
    ['gs17r1b01', 'gs17r1b02', 'gs17r1b03', 'gs17r1b07', 'lrdn4780'] '''
def expand_node_list(node_list):
    hosts = []
    for prefix, ranges, single in re.findall(r'([^,\[]+)\[([^\]]*)\]|([^,\[\]]+)', node_list):
        if single:
            hosts.append(single)
            continue
        for part in ranges.split(','):
            first, _, last = part.partition('-')
            hosts += [f'{prefix}{i:0{len(first)}d}' for i in range(int(first), int(last or first)+1)]
    return hosts


''' The last timer table of the log: for every timer, the minimum, average and maximum time
    over the processes and the rank of the process with the maximum; empty if there is no table
    with several processes. The table has fixed columns (format 5(f12.3,2x),f6.1,2x,2i4): the
    rank columns run together above rank 999, so they are read by position. '''
def read_timers(text):
    lines = text.splitlines()
    headers = [i for i, line in enumerate(lines) if line.rstrip().endswith('TIMER')]
    timers = {}
    if not headers:
        return timers
    for line in lines[headers[-1]+1:]:
        if 'TOTAL' in line:
            break
        if len(line)<=86 or not line[86:].strip():
            continue
        try:
            minimum, average, maximum = (float(x) for x in line[:76].split()[:3])
        except ValueError:
            continue
        rank = line[82:86].strip()
        timers[line[86:].strip()] = {'min': minimum, 'avg': average, 'max': maximum,
                                     'rank_max': int(rank) if rank.isdigit() else None}
    return timers


''' The timers with the most extra time in the run compared with the fastest repeat, as text,
    e.g. 'multigrid +2.10 s (×1.35), hydro - godunov +0.40 s (×1.05)' '''
def extra_time_text(run, fastest, n=2):
    extra = [(timer['avg']-fastest['timers'][name]['avg'], name)
             for name, timer in run['timers'].items() if name in fastest['timers']]
    parts = []
    for seconds, name in sorted(extra, reverse=True)[:n]:
        if seconds<=0:
            break
        reference = fastest['timers'][name]['avg']
        ratio = f' (×{(reference+seconds)/reference:.2f})' if reference>0 else ''
        parts.append(f'{name} +{seconds:.2f} s{ratio}')
    return 'extra time in ' + ', '.join(parts) if parts else ''


''' The compute timer of the runs: of kind compute in the table of timers (gather/timer_modules.md),
    without communication, so that a slow node shows as one slow process; the one with the most
    time (average over the processes) summed over the runs, if it takes at least 5% of their total
    time; None otherwise '''
def choose_compute_timer(runs):
    times = defaultdict(float)
    for run in runs:
        for name, timer in read_timers(run['text']).items():
            if timer_kind(name)=='compute':
                times[name] += timer['avg']
    total = sum(float(TOTAL.search(run['text']).group(1)) for run in runs)
    name = max(sorted(times), key=times.get, default=None)
    return name if name is not None and times[name]>=0.05*total else None


''' What the classification needs from a completed run, added to the run dict '''
def read_times(run, compute_timer):
    text = run['text']
    run['total'] = float(TOTAL.search(text).group(1))
    run['steps'] = [float(x) for x in STEP_TIME.findall(text)]
    run['timers'] = read_timers(text)
    run['compute'] = run['timers'].get(compute_timer)
    match = NODE_LIST.search(text)
    run['hosts'] = expand_node_list(match.group(1)) if match else []
    run['start'] = START.search(run['log']).group(1)


''' Host of the slowest process of the compute timer, None if the binding was not printed '''
def slowest_host(run):
    if not (run['compute'] and run['compute']['rank_max']):
        return None
    host_of_task = {mask['task']: mask['host'] for mask in read_mpi_masks(run)}
    return host_of_task.get(run['compute']['rank_max']-1)


''' Kind of a run compared with the fastest repeat of its configuration: ok, stall, imbalance
    or uniform (see the module doc), with a detail text '''
def classify(run, fastest):
    run['ratio'] = run['total']/fastest['total']
    if run['ratio']<=SLOW_FACTOR:
        return 'ok', ''
    median = statistics.median(run['steps'])
    fastest_median = statistics.median(fastest['steps'])
    # a stall: a step well above the median of the run, both relatively and in seconds
    stalls = [(i+1, t) for i, t in enumerate(run['steps'])
              if t>median+3*max(0.1*fastest_median, 0.05) and t>1.5*median]
    run['stall_time'] = sum(t-median for _, t in stalls)
    if run['stall_time']>0.5*(run['total']-fastest['total']):
        longest = sorted(stalls, key=lambda stall: -stall[1])[:3]
        return 'stall', (f'{len(stalls)} long steps, longest: '
                         + ', '.join(f'step {i} {t:.2f} s' for i, t in sorted(longest))
                         + f' (median step {median:.2f} s)')
    if run['compute'] and fastest['compute']:
        imbalance = ((run['compute']['max']/run['compute']['avg'])
                     / (fastest['compute']['max']/fastest['compute']['avg']))
        if imbalance>IMBALANCE_FACTOR:
            run['slowest host'] = slowest_host(run)
            return 'imbalance', (f"slowest rank {run['compute']['rank_max']}"
                                 f" on {run['slowest host'] or '? (binding not printed)'}, "
                                 f"imbalance (max/avg) ×{imbalance:.2f} compared with the fastest repeat")
    detail = extra_time_text(run, fastest)
    if len(run['hosts'])==1:
        detail += f"; single node {run['hosts'][0]}"
    return 'uniform', detail


''' Print the slow runs per kind and the suspect nodes '''
def report(runs, setup):
    completed = [run for run in runs if is_completed(run)]
    # timer without communication, in which a slow node shows as one slow process
    compute = choose_compute_timer(completed)
    by_config = defaultdict(list)
    for run in completed:
        read_times(run, compute)
        run['slowest host'] = None
        by_config[run['run_dir']].append(run)
    for repeats in by_config.values():
        fastest = min(repeats, key=lambda run: run['total'])
        for run in repeats:
            run['kind'], run['detail'] = classify(run, fastest)

    slow = sorted((run for run in completed if run['kind']!='ok'), key=lambda run: -run['ratio'])
    counts = Counter(run['kind'] for run in completed)
    print(f'A run is slow if it is more than {100*(SLOW_FACTOR-1):.0f}% slower than the fastest repeat of its configuration.')
    print(f"{len(completed)} completed runs: {green(str(counts['ok']) + ' ok')}, "
          f"{KIND_COLOR['stall'](str(counts['stall']) + ' stall')}, "
          f"{KIND_COLOR['imbalance'](str(counts['imbalance']) + ' imbalance')}, "
          f"{KIND_COLOR['uniform'](str(counts['uniform']) + ' uniform')}"
          + (f' (imbalance in {compute})' if compute else ' (no compute timer with 5% of the time: no imbalance check)'))
    for kind, explanation in KINDS.items():
        kind_runs = [run for run in slow if run['kind']==kind]
        if not kind_runs:
            continue
        if kind=='stall':
            kind_runs.sort(key=lambda run: run['start'])
        print('\n' + bold(f'== {KIND_COLOR[kind](kind)}') + f': {explanation}')
        print(f"  {'run directory':40s} {'job':9s} {'start':16s}  {'slower':6s}  details")
        for run in kind_runs:
            print(f"  {run['run_dir']:40s} {run['job']:9s} {run['start']:16s}  ×{run['ratio']:<5.2f}  {run['detail']}")

    ok_hosts = Counter(host for run in completed if run['kind']=='ok' for host in set(run['hosts']))
    held = Counter(run['slowest host'] for run in slow if run['slowest host'])
    unexplained = [run for run in slow if run['kind']!='stall' and not run['slowest host']]
    # hosts in sorted order, so that the nodes with the same count are listed in that order
    in_unexplained = Counter(host for run in unexplained for host in sorted(set(run['hosts'])))
    suspects = [host for host, n in held.most_common() if n>=2 or ok_hosts[host]==0]
    suspects += [host for host, n in in_unexplained.most_common()
                 if n>=2 and ok_hosts[host]==0 and host not in held]
    if suspects:
        print(bold('\n== suspect nodes'))
        for host in suspects[:MAX_SUSPECTS]:
            text = f'  {red(host)}: {ok_hosts[host]} runs without problem'
            if in_unexplained[host]:
                text += f', in {in_unexplained[host]} slow runs not explained otherwise'
            if held[host]:
                jobs = sorted(run['job'] for run in slow if run['slowest host']==host)
                text += f'; slowest process of {held[host]} imbalanced runs (jobs {", ".join(jobs)})'
            print(text)
        if len(suspects)>MAX_SUSPECTS:
            print(f'  ... and {len(suspects)-MAX_SUSPECTS} more nodes: many slow runs share their nodes, '
                  'look for a node in many more slow runs than the others')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('results_dir', help='benchmark results folder')
    add_timer_table_argument(parser)
    args = parser.parse_args()
    report(load_runs(args.results_dir), results_setup(args.results_dir))


if __name__=='__main__':
    main()
