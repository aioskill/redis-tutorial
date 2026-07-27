#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install-host-tools-ubuntu.sh

Prepares an Ubuntu host for the Redis Vagrant and classroom lab tooling:
  - Vagrant
  - Docker Engine + Docker Compose plugin
  - Java 11 development tools
  - Node.js from NodeSource when needed
  - ansible-core 2.14.16
  - passwordless sudo for the sudo group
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

if [[ -r /etc/os-release ]]; then
  # shellcheck disable=SC1091
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" && "${ID_LIKE:-}" != *"debian"* ]]; then
    echo "This script is intended for Ubuntu hosts." >&2
    exit 1
  fi
fi

export DEBIAN_FRONTEND=noninteractive

sudo apt-get update
if [[ "${VAGRANT_HOST_UPGRADE:-0}" == "1" ]]; then
  sudo apt-get -y upgrade
fi

sudo apt-get install -y \
  apt-transport-https \
  ca-certificates \
  curl \
  gnupg \
  lsb-release \
  software-properties-common

sudo install -d -m 0755 /etc/apt/keyrings

if [[ ! -f /etc/apt/keyrings/hashicorp-archive-keyring.gpg ]]; then
  curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/hashicorp-archive-keyring.gpg
fi

sudo tee /etc/apt/sources.list.d/hashicorp.list >/dev/null <<EOF
deb [signed-by=/etc/apt/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main
EOF

if [[ ! -f /etc/apt/keyrings/docker.gpg ]]; then
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
fi

sudo tee /etc/apt/sources.list.d/docker.list >/dev/null <<EOF
deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable
EOF

sudo apt-get update

sudo apt-get install -y \
  build-essential \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin \
  git \
  htop \
  iputils-ping \
  jq \
  net-tools \
  openjdk-11-jdk \
  python3-pip \
  python3-venv \
  ruby \
  sshfs \
  sshpass \
  tar \
  vim \
  vagrant \
  wget \
  apache2-utils

if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_current.x | sudo -E bash -
  sudo apt-get update
  sudo apt-get install -y nodejs
else
  echo "Node.js is already installed: $(node --version)"
fi

sudo python3 -m pip install --upgrade --force-reinstall "ansible-core==2.14.16"
ansible --version | head -n 1 | grep -q 'core 2.14.16'

if ! sudo -u "$host_user" -H python3 -m virtualenv --version >/dev/null 2>&1; then
  sudo -u "$host_user" -H python3 -m pip install --user --upgrade virtualenv
fi

if id "${host_user}" >/dev/null 2>&1; then
  ensure_group_member "${host_user}" sudo
else
  echo "Warning: user ${host_user} does not exist yet; skipping sudo-group addition." >&2
fi

sudo install -d -m 0755 /etc/sudoers.d
write_if_changed /etc/sudoers.d/99-sudo-nopasswd "%sudo ALL=(ALL) NOPASSWD: ALL"
sudo chmod 0440 /etc/sudoers.d/99-sudo-nopasswd
sudo visudo -cf /etc/sudoers.d/99-sudo-nopasswd

sudo install -d -m 0755 /etc/ssh/sshd_config.d
write_if_changed /etc/ssh/sshd_config.d/99-redis-training.conf $'PasswordAuthentication yes\nPubkeyAuthentication yes\nKbdInteractiveAuthentication yes\nUsePAM yes'
sudo sshd -t

sudo systemctl enable --now ssh
sudo systemctl reload ssh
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

sudo apt-get clean

echo
echo "Ubuntu host tooling setup complete."
echo "Log out and back in so the new sudo-group membership takes effect."
