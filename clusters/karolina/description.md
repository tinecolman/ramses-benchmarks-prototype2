# Karolina

### Info

Hosted by IT4Innovations in Czech Republic

| [Docs](https://docs.it4i.cz/)
| [IT4I profile settings](https://docs.it4i.cz/en/docs/general/profile-management/it4i-profile)
|

Support email: support@it4i.cz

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

CPU partition (`qcpu`):

| | |
|---|---|
| Nodes | 720 |
| Processors per node | 2 x AMD EPYC 7H12 (Zen 2 "Rome"), 64 cores, 2.6 GHz |
| Cores per node | 128 |
| Cache | L1 32 KB data + 32 KB instructions and L2 512 KB per core, L3 16 MB per 4 cores |
| Memory per node | 256 GB |
| Network | InfiniBand HDR100, 100 Gb/s per node, non-blocking fat tree |

Source: [Karolina compute nodes](https://docs.it4i.cz/en/docs/clusters/karolina/compute-nodes), [Karolina network](https://docs.it4i.cz/en/docs/clusters/karolina/network)

## Access

### Applying for time
Time on the Karolina cluster can be obtained through [EuroHPC](https://access.eurohpc-ju.europa.eu/).

### Account creation

#### Generate an SSH key

If not already done so, generate an ssh key:
```
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_karolina
```

#### Obtain a certificate to be able to send a digitally signed email

https://docs.it4i.cz/en/docs/general/get-access/account/obtaining-login-credentials

You will need to request your account by sending a digitally signed email.
There are multiple options to obtain a certificate to be able to send such a signed email.

You can request a free Actalis S/MIME certificate:
https://www.actalis.com/request-s-mime-certificate
In this case, you will need to add a copy of an identification document such as a passport or drivers license to the email.

#### Setup certificate into mail client

Once you have obtained the certificate, import it into your mail client (it will not work with webmail).
https://services.renater.fr/tcs/faq/tcs_personnes/utiliser#securiser_les_courriers_electroniques_a_l_aide_d_une_signature_numerique
On Linux, you can use Thunderbird:
- Settings -> Account settings (at the bottom) -> End-to-end encryption
- Scroll to the S/MIME section and click "manage certificates"
- Under "your certificates", press import and select the certificate you obtained in the previous step. Click ok.
- You can now set the certificate for digital signing.
- When writing an email, you will now have a menu S/MIME were you can mark that the email should be digitally signed.

#### Request your IT4I account

You will need to request your account by sending a digitally signed email containing the information listed here:
https://docs.it4i.cz/en/docs/general/get-access/account/obtaining-login-credentials
Once approved, you will receive an email with your username and a password for updating your profile settings.
You can now set your ssh key through the portal, and also change the password of the portal:
https://docs.it4i.cz/en/docs/general/profile-management/it4i-profile

You will need to wait for a second email to confirm access to the different clusters, once your participation to the project has been approved by the project PI.

### Login procedure

Add your ssh key to the key manager
```
$ ssh-add .ssh/id_ed25519_karolina
```

You can now connect to the cluster through ssh:
```
$ ssh myusername@karolina.it4i.cz
```

For convenience, you can add this information to your ssh config file:
```
Host karolina
        User it4i-myusername
        Hostname karolina.it4i.cz
```
and simply use
```
ssh karolina
```

## Usage

### Getting and compiling the code

You can simply get the code with `git clone` on the login node.

A list of available compiler and mpi modules can be found here:
- https://docs.it4i.cz/en/docs/software/compilers/compilers
- https://docs.it4i.cz/en/docs/software/mpi/mpi


GNU:
Load the latest GCC compiler module and matching OpenMPI module
```
module load GCC/13.2.0
module load OpenMPI/4.1.6-GCC-13.2.0
```
To check what are versions are available, use 
```
module avail OpenMPI
```

### Running jobs

The cluster uses SLURM. For examples see:

https://docs.it4i.cz/en/docs/general/run-jobs/job-sub-exec/job-submission-and-execution

System always allocates full nodes on cpu partition

### Accounting

To see how much time is left on your allocation, use the command `it4ifree`.
