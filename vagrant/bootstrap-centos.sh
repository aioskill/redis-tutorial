#!/usr/bin/env bash
set -euo pipefail

username=$1
subnet_prefix=$2
host_ip_start=$3
name_prefix=$4
domain=$5
instance_count=$6

static_ip_service="/usr/local/sbin/vagrant-static-ip"
static_ip_unit="/etc/systemd/system/vagrant-static-ip.service"

if command -v dnf >/dev/null 2>&1; then
  pkg_mgr=dnf
else
  pkg_mgr=yum
fi

echo "Setting up user $username"
if ! getent group wheel >/dev/null; then
  sudo groupadd wheel
fi

if id "$username" >/dev/null 2>&1; then
  sudo usermod -aG wheel "$username"
else
  sudo useradd -mG wheel -s /bin/bash "$username"
fi

echo "$username:p@ssword123" | sudo chpasswd

if compgen -G "/etc/yum.repos.d/CentOS-*.repo" >/dev/null; then
  sudo sed -i \
    -e 's|^mirrorlist=|#mirrorlist=|g' \
    -e 's|^#baseurl=http://mirror.centos.org/\$contentdir/\$releasever|baseurl=https://vault.centos.org/8.5.2111|g' \
    -e 's|^baseurl=http://mirror.centos.org/\$contentdir/\$releasever|baseurl=https://vault.centos.org/8.5.2111|g' \
    /etc/yum.repos.d/CentOS-*.repo
fi

sudo "${pkg_mgr}" clean all
sudo rm -rf /var/cache/dnf /var/cache/yum
sudo "${pkg_mgr}" -y update
sudo "${pkg_mgr}" -y install openssh-server

sudo sed -i \
  -e 's/^[#[:space:]]*PasswordAuthentication .*/PasswordAuthentication yes/' \
  -e 's/^[#[:space:]]*UsePAM .*/UsePAM yes/' \
  -e 's/^[#[:space:]]*PermitRootLogin .*/PermitRootLogin no/' \
  /etc/ssh/sshd_config

for setting in \
  'PasswordAuthentication yes' \
  'UsePAM yes' \
  'PermitRootLogin no'
do
  key="${setting%% *}"
  if ! grep -qE "^[#[:space:]]*${key}[[:space:]]" /etc/ssh/sshd_config; then
    echo "$setting" | sudo tee -a /etc/ssh/sshd_config >/dev/null
  fi
done

sudo sshd -t
sudo systemctl enable --now sshd
sudo systemctl reload sshd

if systemctl is-enabled firewalld >/dev/null 2>&1 || systemctl is-active firewalld >/dev/null 2>&1; then
  # Trust the Vagrant host-only subnet so the guests can talk to each other.
  sudo firewall-cmd --permanent --zone=trusted --add-source="${subnet_prefix}0/24"
  sudo firewall-cmd --reload
fi

sudo tee "$static_ip_service" >/dev/null <<EOF
#!/usr/bin/env bash
set -euo pipefail

name_prefix="${name_prefix}"
subnet_prefix="${subnet_prefix}"
host_ip_start="${host_ip_start}"

short_hostname="\$(hostname -s)"
suffix="\${short_hostname#\${name_prefix}}"
if [[ "\$suffix" =~ ^[0-9]+$ ]]; then
  node_index=\$((10#\$suffix))
else
  exit 0
fi

static_ip="\${subnet_prefix}\$((host_ip_start + node_index - 1))"
# Prefer the interface that already has a 192.168.123.x address; under VirtualBox
# that is the host-only adapter, not the NAT default route.
iface="\$(ip -o -4 addr show | awk -v prefix="\${subnet_prefix}" '\$4 ~ "^" prefix {print \$2; exit}')"
if [[ -z "\${iface:-}" ]]; then
  iface="\$(ip -o -4 route show to default | awk '{print \$5; exit}')"
fi

if ip -o -4 addr show dev "\$iface" | grep -q " \${static_ip}/"; then
  exit 0
fi

ip addr add "\${static_ip}/24" dev "\$iface"
EOF
sudo chmod 0755 "$static_ip_service"

sudo tee "$static_ip_unit" >/dev/null <<EOF
[Unit]
Description=Assign the static Vagrant alias IP
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=${static_ip_service}
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now vagrant-static-ip.service
sudo "$static_ip_service"

if [[ ! -f "/etc/sudoers.d/${username}" ]]; then
  echo "${username} ALL=(ALL) NOPASSWD: ALL" | sudo tee "/etc/sudoers.d/${username}" >/dev/null
  sudo chmod 0440 "/etc/sudoers.d/${username}"
fi

HOME_DIR="/home/${username}"
sudo install -d -m 0700 -o "$username" -g "$username" "${HOME_DIR}/.ssh"

if [[ -f /home/vagrant/.ssh/authorized_keys ]]; then
  sudo cp /home/vagrant/.ssh/authorized_keys "${HOME_DIR}/.ssh/authorized_keys"
  sudo chown "$username:$username" "${HOME_DIR}/.ssh/authorized_keys"
  sudo chmod 0600 "${HOME_DIR}/.ssh/authorized_keys"
fi

# Exclude node* from host checking for convenience.
sudo tee "${HOME_DIR}/.ssh/config" >/dev/null <<EOF
Host "${name_prefix}"*
   StrictHostKeyChecking no
   UserKnownHostsFile=/dev/null
   User ${username}
EOF

sudo chmod 0600 "${HOME_DIR}/.ssh/config"

sudo chown -R "${username}:${username}" "$HOME_DIR"

if ! grep -qE '^[[:space:]]*umask[[:space:]]+022[[:space:]]*$' /etc/profile; then
  echo 'umask 022' | sudo tee -a /etc/profile >/dev/null
fi

echo "Updating /etc/hosts"
cat > /tmp/hosts <<EOF
127.0.0.1	localhost
EOF

for ((i=0; i<instance_count; i++)); do
  idx=$((i + 1))
  hostname="${name_prefix}${idx}"
  ip_address="${subnet_prefix}$((host_ip_start + i))"
  echo "${ip_address}" "${hostname} ${hostname}.${domain}" >> /tmp/hosts
done

sudo mv -f /tmp/hosts /etc/hosts

echo "Bootstrap script is complete"
