# Discoverer

### Info

Hosted in Bulgaria.

| [Docs](https://docs.discoverer.bg/index.html)
|

Support email: helpdesk@discoverer.bg

### Contents

- [Characteristics](#characteristics)
- [Access](#access)
  - [Applying for time](#applying-for-time)
  - [Account creation](#account-creation)
  - [Login procedure](#login-procedure)
- [Usage](#usage)
  - [Getting and compiling the code](#getting-and-compiling-the-code)
  - [Running jobs](#running-jobs)
  - [Accounting](#accounting)
  - [OpenMP](#openmp)


## Characteristics

CPU partition (`cn`):

| | |
|---|---|
| Nodes | 1128 (1110 regular, 18 fat) |
| Processors per node | 2 x AMD EPYC 7H12 (Zen 2 "Rome"), 64 cores, 2.6 GHz |
| Cores per node | 128 |
| Cache | L1 32 KB data + 32 KB instructions and L2 512 KB per core, L3 16 MB per 4 cores |
| Memory per node | 256 GB (regular), 1 TB (fat) |
| Network | InfiniBand HDR, 200 Gb/s per node, Dragonfly+ (192 nodes per island) |

Source: [Discoverer resource overview](https://docs.discoverer.bg/resource_overview.html), [EuroHPC systems report (2021)](https://eurohpc-ju.europa.eu/system/files/2023-07/EuroHPC%20Systems%20Report-Sep2021.pdf)

## Access

### Applying for time
Time on the Discoverer cluster can be obtained through [EuroHPC](https://access.eurohpc-ju.europa.eu/).

### Account creation

#### Activate account

https://docs.discoverer.bg/ssh_key_generation.html

Generate an ssh key

```
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_discoverer
```
To show the public part:
```
cat .ssh/id_ed25519_discoverer.pub
```

Send the public ssh key in reply to the welcome email from support, together with your name and institutional email address.

#### Install VPN client

https://docs.discoverer.bg/vpn_linux_command_line.html

You need to connect to the local network via VPN before you can access the machine. Follow the instructions to install the VPN client.

```
sudo add-apt-repository ppa:yuezk/globalprotect-openconnect
sudo apt-get update
sudo apt-get install globalprotect-openconnect
```

If you are on a new ubuntu OS, you can run into the problem that some of the required out-dated packages are missing. 
Issue
https://github.com/yuezk/GlobalProtect-openconnect/issues/351
You will need to install them manually before installing GlobalProtect-openconnect:
```
wget http://launchpadlibrarian.net/704701349/libwebkit2gtk-4.0-37_2.43.3-1_amd64.deb
wget http://launchpadlibrarian.net/704701345/libjavascriptcoregtk-4.0-18_2.43.3-1_amd64.deb
sudo dpkg --install libwebkit2gtk-4.0-37_2.43.3-1_amd64.deb
sudo dpkg --install libjavascriptcoregtk-4.0-18_2.43.3-1_amd64.deb
```

Once the client installed, you run it as root:
```
sudo openconnect --protocol=gp --interface=discoverer0 --user=myusername start.discoverer.bg
```
Where myusername should be replaced by the username provided by support. 
Remark that the first password asked is your sudo password of your PC, and the second is that for the VPN that was provided by support.

To check the VPN is working, ping the login node:
```
ping login.discoverer.bg
```

#### Update SSH config
```
Host discoverer
        User myusername
        Hostname login.discoverer.bg
```

### Login procedure

Launch the VPN client (see previous section).
Add the ssh key you generated previously to your ssh agent
```
ssh-add .ssh/id_ed25519_discoverer
```
You can now login
```
ssh myusername@login.discoverer.bg
```

## Usage

### Getting and compiling the code
You can get the code through the usual way with git clone on the login node.

To compile, there are several option available. However, do not use intel compilers on discoverer, as they do not work properly with MPI on this machine.

For MPI, you can choose either openmpi or mpich. However, mpich does not work for 35 or more nodes due to a bug in mpi_alltoall:
https://github.com/pmodels/mpich/issues/6708

For more info, see
https://docs.discoverer.bg/compilers.html


### Running jobs

The system uses the SLURM job schedular. For more info see:

https://docs.discoverer.bg/writing_slurm_batch.html

Instead of choosing the general CPU partition cn, you can also directly choose the rack or nodes. See:
https://docs.discoverer.bg/resource_overview.html
Note that when choosing 24 nodes or less, the schedular seems to automatically put the job on nodes in the same IB group, if available. 

Be careful: slurmids are recycled quickly.

### Accounting

Info probably somewhere in here:
https://docs.discoverer.bg/computational_resources_allocation.html


### OpenMP

Currently cannot be run automatically with openmp. Setting the nuber of threads is not straightforwards. It is hard configured to be 128. Other numbers do not get properly pinned.
You need to manually set the binding to something like this.

srun --cpu-bind=verbose,map_cpu:0-7,8-15,16-23,24-31,32-39,40-47,48-55,56-63,64-71,72-79,80-87,88-95,96-103,104-111,112-119,120-127 ./benchmark_exe_hyb3d sedov_512.nml >> run_${DATE}_${SLURM_JOBID}.log

If needed, support offered to write a script to automate it.
