# Vega

### Info

Hosted at IZUM, Maribor, Slovenia

| [Docs](https://doc.vega.izum.si/)
|

Support email: support@sling.si

### Contents

- [Characteristics](#characteristics)
- [Access](#access)
  - [Applying for time](#applying-for-time)
  - [Account creation](#account-creation)
  - [Login procedure](#login-procedure)
- [Usage](#usage)
  - [Getting and compiling the code](#getting-and-compiling-the-code)
  - [Running jobs](#running-jobs)


## Characteristics

CPU partition (`cpu`):

| | |
|---|---|
| Nodes | 960 (768 standard, 192 high memory) |
| Processors per node | 2 x AMD EPYC 7H12 (Zen 2 "Rome"), 64 cores, 2.6 GHz |
| Cores per node | 128 |
| Cache | L1 32 KB data + 32 KB instructions, L2 512 KB per core, L3 16 MB per 4 cores |
| Memory per node | 256 GB (standard), 1 TB (high memory) |
| Network | InfiniBand HDR100, 100 Gb/s per node, Dragonfly+ |

Source: [Vega architecture](https://doc.vega.izum.si/architecture/), [EuroHPC systems report (2021)](https://eurohpc-ju.europa.eu/system/files/2023-07/EuroHPC%20Systems%20Report-Sep2021.pdf)

The nodes are divided into 10 racks: 8 with standard nodes and 2 with high memory nodes. Each rack has 96 nodes, in 32 blades of 3 nodes.

There are also 60 GPU nodes (4 NVIDIA A100 each).

## Access

### Applying for time
Time on the Vega cluster can be obtained through [EuroHPC](https://access.eurohpc-ju.europa.eu/).

### Account creation

To obtain an account, you need to send an email to support with attached the filled and signed PDA form and a public ssh key.

The form can be found here:
https://doc.vega.izum.si/dpa/
Fill in your contact details and your HPC project.
In the case of ramses simulations, the user data will usually consist of the ramses source code, which does not contain personal data.

Instruction for the ssh key can be found here:
https://en-vegadocs.vega.izum.si/ssh/

Generate the key:
```
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_vega
```
Show the the public part to add to your email:
```
cat .ssh/id_ed25519_vega.pub
```
To add your key to the ssh agent:
```
ssh-add .ssh/id_ed25519_vega
```

#### Setup two-factor authentication

Follow the instructions in the email send by support.
Install the authenticator app mentioned in the email on your phone.
To get the QR code that is needes as input, on your computer, ssh to 
```
ssh <username>@otp.vega.izum.si
```
Scan the QR code in the authenticator app on your phone. Confirm the link by inputting the code now displayed on your phone. 
Write down the secret key outputted in the OTP ssh terminal. You can use the key later to configure the OTP generator on other devices.

### Login procedure

Add your key to the ssh agent:
```
ssh-add .ssh/id_ed25519_vega
```
You can now connect
```
ssh <username>@login.vega.izum.si
```
It will ask for the 6 digit code displayed on the authenticator app on your phone.

SSH config:
```
# Vega at IZUM, Slovenia
Host vega
        User <username>
        Hostname login.vega.izum.si            
```

## Usage

### Getting and compiling the code

To get the code, you can simply use `git clone`.

There are several compilers and mpi versions available as loadable modules, see:
- https://doc.vega.izum.si/compilers/
- https://doc.vega.izum.si/mpi/


### Running jobs

The system uses SLURM.
