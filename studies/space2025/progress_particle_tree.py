from io_timings import add_data
from visualisation import *

# reference commits for the dev branch
def load_data_make_tree(test, cluster='marenostrum', timer='particles - make tree'):

    bench_home = '/home/tcolman/Dropbox/SPACE/DATA_ARCHIVE'

    data = []
    mapping_commits = {}

    # DEV Reference of public ramses version, SNO meeting 2025
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_456b33e2', test, which=timer)
    mapping_commits['456b33e2'] = 'dev\n Nov 2025'

    # apply move particle afterwards
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_make_tree_fix_2_a95f53a9/', test, which=timer)
    mapping_commits['a95f53a9'] = 'MPI\n fix2'

    # apply move particle afterwards
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_make_tree_fix_2_a95f53a9/', test, which=timer)
    mapping_commits['a95f53a9'] = 'MPI\n fix2'


    return data, mapping_commits

if __name__ == '__main__':

    data, mapping_commits = load_data_make_tree('cosmo','marenostrum')
    plot_execution_time_cpu_speedup_multicluster(['marenostrum'],
                    [data], [mapping_commits], 
                    reso='1024', nodes=16, 
                    outname='progress_make_tree.png',
                    timer='particles - make tree')
    