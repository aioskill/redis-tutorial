#!/usr/bin/env bash
set -euo pipefail

host_user="${SUDO_USER:-$USER}"

confirm() {
  read -r -p "This will clear local Vagrant state and remove the VirtualBox defaults from this host. Continue? [y/N] " answer
  case "${answer:-}" in
    y|Y|yes|YES) ;;
    *) echo "Aborted."; exit 1 ;;
  esac
}

remove_vagrant_plugin() {
  if command -v vagrant >/dev/null 2>&1; then
    if sudo -u "$host_user" -H vagrant plugin list | grep -q '^vagrant-libvirt '; then
      sudo -u "$host_user" -H vagrant plugin uninstall vagrant-libvirt || true
    fi
  fi
}

remove_vagrant_project_state() {
  sudo rm -rf /app/vagrant_centos/.vagrant /app/vagrant_ubuntu/.vagrant
}

remove_vagrant_cache() {
  sudo rm -rf "/home/$host_user/.vagrant.d" || true
}

remove_files() {
  sudo rm -f /etc/systemd/system/vagrant-static-ip.service
  sudo rm -f /usr/local/sbin/vagrant-static-ip
  sudo systemctl daemon-reload || true
}

remove_defaults() {
  sudo python3 - <<'PY'
from pathlib import Path

profile = Path("/etc/profile")
start = "# BEGIN redisdocs vagrant defaults"
end = "# END redisdocs vagrant defaults"
if profile.exists():
    text = profile.read_text().splitlines()
    filtered = []
    skip = False
    for line in text:
        if line == start:
            skip = True
            continue
        if line == end:
            skip = False
            continue
        if skip:
            continue
        if line.startswith("export VAGRANT_DEFAULT_PROVIDER="):
            continue
        if line.startswith("export VAGRANT_EXPERIMENTAL="):
            continue
        filtered.append(line)
    profile.write_text("\n".join(filtered).rstrip("\n") + "\n")

env_file = Path("/etc/environment")
if env_file.exists():
    lines = []
    for line in env_file.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            if key.strip() in {"VAGRANT_DEFAULT_PROVIDER", "VAGRANT_EXPERIMENTAL"}:
                continue
            lines.append(f"{key.strip()}={value.strip()}")
        else:
            lines.append(line)
    env_file.write_text("\n".join(lines).rstrip("\n") + "\n")
PY
}

confirm
remove_vagrant_plugin
remove_files
remove_defaults
remove_vagrant_project_state
remove_vagrant_cache

echo "VirtualBox Vagrant cleanup complete"
