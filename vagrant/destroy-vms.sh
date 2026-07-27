#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: destroy-vms.sh

Stops and removes the classroom Vagrant VMs, then prunes local Vagrant state.

Options:
  -h, --help        Show this help.
EOF
}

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

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$script_dir"

if command -v vagrant >/dev/null 2>&1; then
  vagrant destroy -f || true
  vagrant global-status --prune || true
fi

rm -rf .vagrant

echo "Vagrant VM cleanup complete."
echo "Local .vagrant state was removed."
