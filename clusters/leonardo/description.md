# Leonardo

### Info

Hosted by CINECA in Italy

| [Docs](https://docs.hpc.cineca.it/)
|

Support email: superc@cineca.it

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


## Characteristics

CPU partition (Data Centric General Purpose, DCGP, `dcgp_usr_prod`):

| | |
|---|---|
| Nodes | 1536 |
| Processors per node | 2 x Intel Xeon Platinum 8480+ (Sapphire Rapids), 56 cores, 2.0 GHz |
| Cores per node | 112 |
| Cache | L1 48 KB data + 32 KB instructions and L2 2 MB per core, L3 105 MB per processor |
| Memory per node | 512 GB |
| Network | InfiniBand HDR, 200 Gb/s, Dragonfly+ |

Source: [Leonardo hardware details](https://docs.hpc.cineca.it/hpc/leonardo.html), [Intel](https://www.intel.com/content/www/us/en/products/sku/231746/specifications.html)

The Booster partition has 3456 GPU nodes (4 NVIDIA A100 each).

## Access

### Applying for time
Time on the Leonardo cluster can be obtained through [EuroHPC](https://access.eurohpc-ju.europa.eu/).

### Account creation

Follow the guides here:
* https://docs.hpc.cineca.it/general/users_account.html
* https://docs.hpc.cineca.it/general/access.html

#### Register as a user

Register on the [user database](https://userdb.hpc.cineca.it), by clicking on the button "Create a New User". Fill in the form and upload your ID. You will receive an email with your username and a link to configure two-factor authentication which will expire in 12 hours.

Follow the link in the email to setup the OTP. In case the link expirated, write to superc@cineca.it to request a new one.

Once you've setup your account, ask the PI of the project to add you by providing your username.


#### Setup smallstep client

Install the smallstep client:
https://smallstep.com/docs/step-cli/installation/index.html


Configure:
https://docs.hpc.cineca.it/general/access.html#how-to-configure-smallstep-client

https://smallstep.com/docs/step-cli/installation/index.html

(Tristan notes, not sure these are up-to-date)
- download temporary certificate
- execute these commands
```
$ step ca bootstrap --ca-url=https://sshproxy.hpc.cineca.it --fingerprint 2ae1543202304d3f434bdc1a2c92eff2cd2b02110206ef06317e70c1c1735ecd
$ eval $(ssh-agent)
```

#### Update SSH config
```
Host leonardo
        User myusername
        Hostname login.leonardo.cineca.it
```

### Login procedure

First, a certificate needs to be generated, which will be valid for 12 hours:
```
step ssh login '<user_email>' --provisioner cineca-hpc
step ssh list --raw  '<user_email>'  | step ssh inspect
```
This will send you to the CINECA HPC portal where you configured the OTP. Login and enter the OTP code.

After that you can login with ssh:
```
ssh leonardo
```

If this is not the first time you try to connect, ssh will complain that the remote host identification has changed. Execute
```
ssh-keygen -f '/<user_path>/.ssh/known_hosts' -R 'login.leonardo.cineca.it'
```
and try again.

The above problem is likely to persist, since the different login nodes have different finger prints. To get rid of this, run the following command:
```
mkdir -p ~/.ssh; ssh-keygen -f ~/.ssh/known_hosts -R login.leonardo.cineca.it; for address in login01-ext.leonardo.cineca.it login02-ext.leonardo.cineca.it login05-ext.leonardo.cineca.it login07-ext.leonardo.cineca.it; do ssh-keygen -f ~/.ssh/known_hosts -R $address; done; for keyal in rsa ecdsa ed25519 dsa; do for address in login01-ext.leonardo.cineca.it login02-ext.leonardo.cineca.it login05-ext.leonardo.cineca.it login07-ext.leonardo.cineca.it; do ssh-keyscan -t ${keyal} ${address} | sed "s/${address}/login*.leonardo.cineca.it/g" >> ~/.ssh/known_hosts; done; done
```

## Usage

### Getting and compiling the code
You can get the code through the usual way with git clone on the login node.

Since the system is made up of intel processors, it is adviced to use intel compilers:
```
module load intel-oneapi-compilers/
module load intel-oneapi-mpi/
```
The fortran compiler wrapper is called `mpiifort`.

GNU alterative:
```
$ module --force purge
$ module load gcc/11.3.0
$ module load openmpi/4.1.4--gcc--11.3.0-cuda-11.8
$ (module list)
```

### Running jobs

The system uses the SLURM job schedular.

The scratch directory can be accessed with `cd $SCRATCH`.

The CPU partition is called `dcgp_usr_prod`. There are different QOS, with different limits. Upto 16 nodes you can use the `normal` queue. For larger jobs, use `dcgp_qos_bprod`. The node limit is 128.

### Accounting

Command: `saldo -b`
