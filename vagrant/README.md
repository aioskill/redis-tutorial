Current setup:
- Vagrant + VirtualBox
- CentOS 8 guest box: `generic/centos8`
- default user: `aio`
- predictable hostnames from `name_prefix`
- predictable IPs from `subnet_prefix` + `host_ip_start`

Common commands:
```bash
vagrant up --provider=virtualbox
vagrant ssh-config
vagrant destroy -f
```

Clean teardown:
```bash
./destroy-vms.sh
```
The cleanup script destroys the local VirtualBox-backed Vagrant VMs and then prunes Vagrant's global state.

Networking refresh:
```bash
./update-networking.sh
```
Use this when the guests are up but the host cannot resolve or reach the `ca01` through `ca04` names. The script refreshes the host `/etc/hosts` entries for `192.168.123.11-14`.

If you previously created the environment with another provider, remove the old Vagrant state first:
```bash
rm -rf .vagrant
```
Then use `vagrant up --provider=virtualbox` explicitly. Do not rely on a bare `vagrant up` for this stack.

The CentOS stack uses a host-only/private network on `192.168.123.0/24`.
Each guest keeps its Vagrant-managed address, but also gets a persistent static alias matching the manifest IPs, so `192.168.123.11` through `192.168.123.14` answer from the host.

The manifests define the VM naming and addressing:
- [manifest.yml](/app/vagrant_centos/manifest.yml)

Host setup:
- run [install-virtualbox.sh](/app/vagrant_centos/install-virtualbox.sh) first to set `VAGRANT_DEFAULT_PROVIDER=virtualbox` and remove stale libvirt defaults from the shell environment
- install VirtualBox itself before running the stack if it is not already present on the host
- the Vagrantfile uses the private network `192.168.123.0/24`, which is the subnet used by the guests
- run [install-host-tools.sh](/app/vagrant_centos/install-host-tools.sh) on CentOS/RHEL-style hosts, or [install-host-tools-ubuntu.sh](/app/vagrant_centos/install-host-tools-ubuntu.sh) on Ubuntu hosts, to install Vagrant, Docker, Node.js, Ansible, SSH, a C/C++ build toolchain, and supporting tools
- the host tooling script pins `ansible-core` to `2.14.16`, which is compatible with the EL9 Python 3.9 host bootstrap
- set `VAGRANT_HOST_UPGRADE=1` before running the scripts if you want them to refresh host packages during setup
- the host tooling script validates SSH config with `sshd -t` and reloads `sshd` instead of restarting it
- after the script adds your user to `wheel`, log out and back in so the new group membership takes effect
- after `install-virtualbox.sh`, log out and back in so the Vagrant defaults load into your shell

Guest bootstrap:
- [bootstrap-centos.sh](/app/vagrant_centos/bootstrap-centos.sh) rewrites CentOS 8 repos to the vault, creates `aio`, and enables SSH
- the CentOS bootstrap reloads `sshd` instead of restarting it so Vagrant provisioning keeps its SSH session stable
- [bootstrap-ubuntu.sh](/app/vagrant_centos/bootstrap-ubuntu.sh) installs the Ubuntu guest packages, creates `aio`, and enables password SSH

Cleanup:
- run [remove-virtualbox.sh](/app/vagrant_centos/remove-virtualbox.sh) if you want to clear the Vagrant defaults and prune stale libvirt plugin state



# Start the VMS
# After running install-virtualbox.sh, start a fresh login shell or new SSH session so your shell picks up the Vagrant defaults.
vagrant up --provider=virtualbox
