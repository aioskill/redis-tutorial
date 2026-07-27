#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install_ca_nodes_packages.sh [--user SSH_USER] [--hosts "ca01 ca02 ca03 ca04"]

Installs common Redis node packages on the classroom nodes over SSH:
  - Docker Engine
  - htop
  - wget

Expected usage:
  - run from the base/admin machine
  - the SSH user must have passwordless sudo on each target node
  - SSH key or password access must already work for the target nodes

EOF
}

SSH_USER="${SSH_USER:-${SUDO_USER:-$(id -un)}}"
HOSTS=(ca01 ca02 ca03 ca04)

while [[ $# -gt 0 ]]; do
  case "$1" in
    --user)
      SSH_USER="${2:-}"
      shift 2
      ;;
    --hosts)
      # shellcheck disable=SC2206
      HOSTS=(${2:-})
      shift 2
      ;;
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

if [[ -z "${SSH_USER}" ]]; then
  echo "SSH user is empty." >&2
  exit 1
fi

SSH_OPTS=(
  -o BatchMode=yes
  -o StrictHostKeyChecking=accept-new
  -o ConnectTimeout=10
)

install_node_packages() {
  local host="$1"
  local target="${SSH_USER}@${host}"

  echo "=== ${host} ==="
  ssh "${SSH_OPTS[@]}" "${target}" 'sudo bash -s' <<'EOF'
set -euo pipefail

echo "Installing EPEL release and base utilities..."
yum -y install epel-release
yum -y install wget htop

if [[ ! -f /etc/yum.repos.d/docker-ce.repo ]]; then
  echo "Adding Docker CE repository..."
  curl -fsSL https://download.docker.com/linux/centos/docker-ce.repo | tee /etc/yum.repos.d/docker-ce.repo >/dev/null
fi

echo "Installing Docker Engine packages..."
yum -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

echo "Enabling and starting Docker..."
systemctl enable --now docker

echo "Verifying installed versions..."
docker --version
htop --version | head -n 1 || true
wget --version | head -n 1
EOF
}

for host in "${HOSTS[@]}"; do
  install_node_packages "${host}"
done

echo "Package installation complete for: ${HOSTS[*]}"
