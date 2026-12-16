import numpy as np
from matplotlib import pyplot as plt
import matplotlib.colors as colorsx
from collections import OrderedDict
from io_timings import update_timings, load_data, add_data

# marker styles for omp threads
markers = {}
markers[ 0] = ('o',4)
markers[ 1] = ('x',3)
markers[ 2] = ('^',4)
markers[ 4] = ('s',4)
markers[ 8] = ('*',4)
markers[16] = ('4',4)


def load_data_test_refactoring(test, cluster='meluxina'):
    #bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_progress_SPACE'
    bench_home = '/home/tcolman/Dropbox/SPACE/DATA_ARCHIVE'

    data = []
    mapping_commits = {}

    #bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_openmp_progress'
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_amr_constants_2025-03-24_7fe49fc1/'+test)
    #mapping_commits['7fe49fc1'] = 'reference'
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_amr_constants_2025-03-29_bf4fe4a5/'+test)
    #mapping_commits['bf4fe4a5'] = 'cleanup rho_fine'

    if cluster=='meluxina':
        # DEV after doing cleanup etc
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_b1a3ac41/'+test)
        #mapping_commits['b1a3ac41'] = 'dev\n 31 Mar 2025'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_5d5973df/'+test)
        #mapping_commits['5d5973df'] = 'dev\n 14 Apr 2025'

        # move getindices to amr_constants
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optimize_getindices3cube_bed6b7ec/'+test)
        #mapping_commits['bed6b7ec'] = 'getindices3cube\n to constants'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optimize_getindices3cube_bb9dc8db/'+test)
        #mapping_commits['bb9dc8db'] = 'fetch\n lll/mmm(:,ind)'

        # compiler flags
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_compiler_flags_fe887b00/'+test)
        #mapping_commits['fe887b00'] = 'dev\n -march=native'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_compiler_flags_9513235e/'+test)
        #mapping_commits['9513235e'] = 'dev\n -funroll-loops'


        # optimize multigrid subroutines
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optimize_multigrid_2093aecb/'+test)
        #mapping_commits['2093aecb'] = 'interpol\n correct'

        # optimize hydro solver
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_9c518f8a/'+test)
        #mapping_commits['9c518f8a'] = 'dev'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_refactor_dxdydz_322425a6/'+test)
        #mapping_commits['322425a6'] = 'dx=dy=dz\n precalc dtdx'


    if cluster=='marenostrum':
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_b1a3ac41/'+test)
        #mapping_commits['b1a3ac41'] = 'dev\n March 2025'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_prep_omp_cosmo_787d197d/'+test)
        #mapping_commits['787d197d'] = 'refactor\n getcubefather v1'

        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_9c518f8a/'+test)
        #mapping_commits['9c518f8a'] = 'dev\n Apr 2025'
        #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_refactor_3cube_nbor_utils_921c030e/'+test)
        #mapping_commits['921c030e'] = 'refactor\n getcubefather v2'

        # optimize cic_amr
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_9c518f8a/'+test)
        mapping_commits['9c518f8a'] = 'dev\n reference'
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_5b7499a3/'+test)
        mapping_commits['5b7499a3'] = 'merge\n mmm'
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_31b25486/'+test)
        mapping_commits['31b25486'] = 'skip\n check'
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_c0aebc44/'+test)
        mapping_commits['c0aebc44'] = 'intent(in)'
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_083c1bb6/'+test)
        mapping_commits['083c1bb6'] = 'division\n to *'  
        data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optimize_cic_amr_440af3ef/'+test)
        mapping_commits['440af3ef'] = 'merge\n phi'
        # the last two make no positive difference, so revert them
        # for cosmo we have -0.82%, for cosmo_amr -3.25%

    return data, mapping_commits


def load_data_sedov_meluxina(test):

    ''' ----- BENCHMARK SETTINGS ----- '''

    bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_progress_SPACE'
    cluster = 'meluxina'

    data = []
    mapping_commits = {}

    ''' --- Reference --- '''

    # DEV Reference of public ramses version, before space (Nov 8, 2024)
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_2025-04-01_8c72f569/'+test)
    mapping_commits['8c72f569'] = 'dev\n Nov 2025' #'starting\n reference'

    ''' --- Evolution of dev --- '''

    # DEV after doing cleanup etc (Mar 31, 2025)
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_2025-04-01_b1a3ac41/'+test)
    mapping_commits['b1a3ac41'] = 'dev\n Apr 2025'

    # explicit nvector in set_uold and set_unew
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-03_888365b2/'+test)
    #mapping_commits['888365b2'] = 'nvector\n set_uold/unew'

    # explicit nvector in init_amr and init_hydro
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-03_e5ef5ad4/'+test)
    #mapping_commits['e5ef5ad4'] = 'nvector\n init_amr/hydro'

    # explicit nvector in init_flag
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-04_abc96c39/'+test)
    #mapping_commits['abc96c39'] = 'nvector\n init_flag'

    # try merging loops in init_flag
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-04_24b4a927/'+test)
    #mapping_commits['24b4a927'] = 'refactor\n init_flag'

    #./launch_benchmark_suite.sh -c meluxina -l "1 2 4" -h vectorize_setuoldnew -a p200525 -t 3

    ''' --- Optimisations Sedov --- '''

    # change to godunov (only)
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optim_hydro_space_2025-04-01_09eaa5ac/'+test)
    #mapping_commits['09eaa5ac'] = 'mem access\n godunov'

    # + merge for smallr in umuscle
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optim_hydro_space_2025-04-01_72c9a9ca/'+test)
    #mapping_commits['72c9a9ca'] = 'if->merge smallr\n umuscl'

    # both combined
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optim_hydro_space_2025-04-01_354830c6/'+test)
    #mapping_commits['354830c6'] = 'optims 1'

    # merge for smallr+complex merge in umuscle (only)
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optim_hydro_space_2025-04-01_9f25de8a/'+test)
    #mapping_commits['9f25de8a'] = 'if->merge\n umuscl'

    # DEV after adding both Eviden hydro optimisation
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_2025-04-01_56e22e90/'+test)
    #mapping_commits['56e22e90'] = 'optims 1'

    ''' --- OpenMP sedov Sedov --- '''

    # first openmp implementation, without refactoring loops
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_hydro_unigrid_2025-04-03_607443ca/'+test)
    mapping_commits['607443ca'] = 'openmp\n v1'

    # 2nd openmp implementation, refactoring loops in set_uold and set_unew
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_hydro_unigrid_2025-04-03_d12f95cd/'+test)
    #mapping_commits['d12f95cd'] = 'openmp\n v1.1'

    # refactoring init_hydro for first touch unew and uold
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_hydro_unigrid_2025-04-03_72b100e0/'+test)
    #mapping_commits['72b100e0'] = 'openmp\n v1.2'

    # 2nd openmp implementation, refactoring loops in set_uold and set_unew + first touch in init amr, hydro, flag
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_hydro_unigrid_2025-04-04_0d24317b/'+test)
    mapping_commits['0d24317b'] = 'openmp\n v2'

    # 2nd openmp implementation, refactoring loops in set_uold and set_unew + first touch in init amr, hydro, flag
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_openmp_hydro_unigrid_2025-04-04_90246526/'+test)
    mapping_commits['90246526'] = 'openmp\n v3'

    return data, mapping_commits


def load_data_sedov_marenostrum(test):

    ''' ----- BENCHMARK SETTINGS ----- '''

    bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_progress_SPACE'
    cluster = 'marenostrum'

    data = []
    mapping_commits = {}

    ''' --- Reference --- '''

    # DEV Reference of public ramses version, before space (Nov 8, 2024)
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_2025-04-02_8c72f569/'+test)
    mapping_commits['8c72f569'] = 'starting\n reference'

    ''' --- Evolution of dev --- '''

    # DEV after doing cleanup etc (Mar 31, 2025)
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_dev_2025-04-02_b1a3ac41/'+test)
    mapping_commits['b1a3ac41'] = 'dev\n April 2025'

    # explicit nvector in set_uold/unew, init_amr/hydro, init_flag
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-04_abc96c39/'+test)
    mapping_commits['abc96c39'] = 'nvector\n uold/unew\n init'

    # try merging loops in init_flag
    data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_vectorize_setuoldnew_2025-04-04_24b4a927/'+test)
    mapping_commits['24b4a927'] = 'refactor\n init_flag'

    ''' --- Optimisations Sedov --- '''

    # change to godunov (only)
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_HEAD_2025-04-02_09eaa5ac/'+test)
    #mapping_commits['09eaa5ac'] = 'mem access\n godunov'

    # both combined
    #data = add_data(data, bench_home+'/'+cluster+'/'+'benchmark_optim_hydro_space_2025-04-02_354830c6/'+test)
    #mapping_commits['354830c6'] = 'optims 1'

    return data, mapping_commits

''' Get median time and error bars from the gathered total times printed in the log files '''
def process_times(times):
    if len(times)>0:
        #time = np.median(times)
        time = np.average(times)
        error_min = time-np.min(times)
        error_max = np.max(times)-time
    else:
        time = np.nan
        error_min=0
        error_max=0
    return time, error_min, error_max

def plot_progress_SPACE_sedov():

    ''' ----- BENCHMARK SETTINGS ----- '''

    bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_progress_SPACE'
    cluster = 'meluxina'
    arr_nodes = [1,2,4,8,16,32]
    omp_threads=[0,1,2,4,8,16]
    test='sedov'
    reso='1024'

    data, mapping_commits = load_data_sedov_meluxina(test)
    #data, mapping_commits = load_data_sedov_marenostrum()

    ''' ----- PLOT SETTING ----- '''

    # create colors
    cmap = plt.get_cmap('managua')
    cNorm  = colorsx.LogNorm(vmin=1, vmax=max(arr_nodes))
    colorVals = {}
    for val in arr_nodes:
        colorVals[val] = cmap(cNorm(val))


    fig, axes = plt.subplots(nrows=1, ncols=1, figsize=(5,4))

    ''' ----- MAKE FIGURE ----- '''

    for nodes in arr_nodes:
        ref_labels = []
        ref_times = []
        for omp in omp_threads:
            print(nodes, 'nodes', omp, 'threads')
            times = []
            labels = []
            err_min,err_max = [], []
            for entry in data:
                if entry['resolution']!=reso:
                    continue
                if entry['nodes']!=nodes:
                    continue
                if entry['omp_threads']!=omp:
                    continue
                commit = entry['commit']
                time, error_min, error_max = process_times(entry['timings'])

                times.append(time)
                labels.append(mapping_commits[commit])
                err_min.append(error_min)
                err_max.append(error_max)

            if omp==0:
                ref_times = times
                ref_labels = labels

            if(len(times)>0):
                print((np.array(times) - ref_times[0])/ref_times[0] * 100, '%')

            axes.errorbar(labels, times, yerr=[err_min,err_max], fmt=markers[omp][0], markersize=markers[omp][1], color=colorVals[nodes])

        # plot a line from the first point to make comparison easier
        axes.plot([ref_labels[0],ref_labels[-1]], [ref_times[-1],ref_times[-1]], ls='-', lw=0.5, color=colorVals[nodes])

    axes.set_ylabel('execution time [s]')
    axes.set_yscale('log')
    axes.tick_params(axis='x', labelrotation=90)
    axes.set_title(f'{test} {reso} on {cluster}')
    plt.savefig(f'progress_space_{test}_{cluster}.png', bbox_inches='tight', dpi=200)
    plt.close()


def plot_diff_exec_time_sedov():

    ''' ----- BENCHMARK SETTINGS ----- '''

    bench_home = '/home/tcolman/Dropbox/SPACE/benchmarks_progress_SPACE'
    cluster = 'meluxina'
    #cluster = 'marenostrum'
    arr_nodes = [1,2,4,8,16,32]
    omp_threads=[0,2,4,8,16]
    test='sedov'
    reso='1024'
    #test='sedov_amr'
    #reso='lvl9-12'

    if cluster=='meluxina':
        data, mapping_commits = load_data_sedov_meluxina(test)
    elif cluster=='marenostrum':
        data, mapping_commits = load_data_sedov_marenostrum(test)

    ''' ----- PLOT SETTING ----- '''

    # create colors
    cmap = plt.get_cmap('managua')
    cNorm  = colorsx.LogNorm(vmin=2, vmax=max(omp_threads))
    colorVals = {}
    colorVals[0] = 'black'
    for val in omp_threads:
        if val==0:
            continue
        colorVals[val] = cmap(cNorm(val))

    # marker styles for nodes
    markers = {}
    markers[ 1] = ('o',4)
    markers[ 2] = ('^',4)
    markers[ 4] = ('s',4)
    markers[ 8] = ('*',4)
    markers[16] = ('+',4)
    markers[32] = ('x',4)

    fig, axes = plt.subplots(nrows=1, ncols=1, figsize=(5,4),sharex=True, sharey=True)

    ''' ----- MAKE FIGURE ----- '''

    for nodes in arr_nodes:
        ref_labels = []
        ref_times = []
        for omp in omp_threads:
            print(nodes, 'nodes', omp, 'threads')
            times = []
            labels = []
            err_min,err_max = [], []
            for entry in data:
                if entry['resolution']!=reso:
                    continue
                if entry['nodes']!=nodes:
                    continue
                if entry['omp_threads']!=omp:
                    continue
                commit = entry['commit']
                # reduce time data
                time, error_min, error_max = process_times(entry['timings'])
                print(mapping_commits[commit], nodes, time,error_min, error_max)
                times.append(time)
                labels.append(mapping_commits[commit])
                err_min.append(error_min)
                err_max.append(error_max)

                if omp==0:
                    # reference MPI solution for this number of nodes
                    ref_times = times
                    ref_labels = labels

                time_diffs = (np.array(entry['timings']) - ref_times[0])/ref_times[0] * 100

                axes.scatter(np.full(len(time_diffs),mapping_commits[commit]),
                            time_diffs, marker=markers[nodes][0], s=markers[nodes][1],
                            color=colorVals[omp],facecolor='none',alpha=0.5)

            print((np.array(times) - ref_times[0])/ref_times[0] * 100, '%')

            axes.errorbar(labels, (np.array(times) - ref_times[0])/ref_times[0] * 100,
                          fmt=markers[nodes][0], markersize=markers[nodes][1]*1.25, color=colorVals[omp])#, markerfacecolor='none')
            
    # for legend 
    for omp in omp_threads:
        axes.scatter([],[],color=colorVals[omp], label=f'thr={omp}')
    for nodes in arr_nodes:
        axes.scatter([],[],color='black', marker=markers[nodes][0], s=markers[nodes][1]*4, label=f'N={nodes}')

    axes.grid(axis='y', color='black',lw=0.5,ls=':')
    axes.tick_params(axis='x', labelrotation=90)
    axes.set_ylabel('% diff with ref')
    axes.set_ylabel('% diff with ref')
    axes.set_title(f'{test} {reso} on {cluster}')
    axes.legend(ncol=2)
    #fig.subplots_adjust(wspace=0.1,hspace=0.1)
    plt.savefig(f'progress_space_{test}_{cluster}.png', bbox_inches='tight', dpi=200)
    plt.close()

if __name__ == '__main__':

    #plot_progress_SPACE_sedov()
    #plot_diff_exec_time_sedov()

    test_refactoring()
