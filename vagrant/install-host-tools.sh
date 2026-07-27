#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install-host-tools.sh

Prepares a CentOS host for the Redis Vagrant and classroom lab tooling:
  - Vagrant
  - Docker Engine + Docker Compose plugin
  - Java 11 development tools
  - Node.js from NodeSource when needed
  - ansible-core 2.14.16
  - passwordless sudo for the wheel group
  - SSH password + key authentication

Run with sudo or as root.
EOF
}

host_user="${SUDO_USER:-$USER}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

write_if_changed() {
  local target_file="$1"
  local content="$2"
  local tmp_file
  tmp_file="$(mktemp)"
  printf '%s\n' "$content" >"${tmp_file}"
  if [[ ! -f "${target_file}" ]] || ! cmp -s "${tmp_file}" "${target_file}"; then
    sudo install -D -m 0644 "${tmp_file}" "${target_file}"
  fi
  rm -f "${tmp_file}"
}

ensure_group_member() {
  local user_name="$1"
  local group_name="$2"
  if id -nG "${user_name}" | tr ' ' '\n' | grep -qx "${group_name}"; then
    echo "${user_name} is already in the ${group_name} group."
  else
    sudo usermod -aG "${group_name}" "${user_name}"
    echo "Added ${user_name} to the ${group_name} group."
  fi
}

if command -v dnf >/dev/null 2>&1; then
  pkg_mgr=dnf
else
  pkg_mgr=yum
fi

if [[ "${VAGRANT_HOST_UPGRADE:-0}" == "1" ]]; then
  sudo "${pkg_mgr}" -y upgrade
fi
sudo "${pkg_mgr}" -y install epel-release dnf-plugins-core

if [[ ! -f /etc/yum.repos.d/hashicorp.repo ]]; then
  sudo "${pkg_mgr}" config-manager --add-repo https://rpm.releases.hashicorp.com/RHEL/hashicorp.repo
fi

sudo "${pkg_mgr}" -y install \
  curl \
  wget \
  net-tools \
  htop \
  git \
  java-11-openjdk-devel \
  gcc \
  gcc-c++ \
  make \
  python3-pip \
  httpd-tools \
  jq \
  vim \
  sshpass \
  sshfs \
  tar \
  ca-certificates \
  gnupg2 \
  iputils \
  cyrus-sasl-devel \
  ruby \
  vagrant

if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://rpm.nodesource.com/setup_current.x | sudo bash -
  sudo "${pkg_mgr}" -y install nodejs
else
  echo "Node.js is already installed: $(node --version)"
fi

sudo python3 -m pip install --upgrade --force-reinstall "ansible-core==2.14.16"
ansible --version | head -n 1 | grep -q 'core 2.14.16'

if ! sudo -u "$host_user" -H python3 -m virtualenv --version >/dev/null 2>&1; then
  sudo -u "$host_user" -H python3 -m pip install --user --upgrade virtualenv
fi

if [[ ! -f /etc/yum.repos.d/docker-ce.repo ]]; then
  sudo "${pkg_mgr}" config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
fi

sudo "${pkg_mgr}" -y install \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin

if id "${host_user}" >/dev/null 2>&1; then
  ensure_group_member "${host_user}" wheel
else
  echo "Warning: user ${host_user} does not exist yet; skipping wheel-group addition." >&2
fi

sudo install -d -m 0755 /etc/sudoers.d
write_if_changed /etc/sudoers.d/99-wheel-nopasswd "%wheel ALL=(ALL) NOPASSWD: ALL"
sudo chmod 0440 /etc/sudoers.d/99-wheel-nopasswd
sudo visudo -cf /etc/sudoers.d/99-wheel-nopasswd

sudo install -d -m 0755 /etc/ssh/sshd_config.d
write_if_changed /etc/ssh/sshd_config.d/99-redis-training.conf $'PasswordAuthentication yes\nPubkeyAuthentication yes\nKbdInteractiveAuthentication yes\nUsePAM yes'
sudo sshd -t

if systemctl is-enabled firewalld >/dev/null 2>&1 || systemctl is-active firewalld >/dev/null 2>&1; then
  echo "Opening SSH in firewalld..."
  sudo firewall-cmd --permanent --add-service=ssh
  sudo firewall-cmd --reload
fi

sudo systemctl enable --now sshd
sudo systemctl reload sshd

sudo systemctl enable --now docker

if [[ ! -f ~/.ssh/id_ed25519 ]]; then
  ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519
fi

docker --version
docker compose version
java -version
ansible --version | head -n 1
git --version
node --version
npm --version
jq --version
wget --version | head -n 1
curl --version | head -n 1
sudo -u "$host_user" -H python3 -m virtualenv --version || true

sudo "${pkg_mgr}" clean all

echo
echo "CentOS host tooling setup complete."
echo "Log out and back in so the new wheel-group membership takes effect."
