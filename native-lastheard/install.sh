#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
[[ -f "$root/web/dashboard.html" && -f "$root/web/app.js" ]] || { echo "Native dashboard not found";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/web"
cp "$root/web/"{dashboard.html,app.js} "$tmp/web/"
python3 patch.py "$tmp"
backup=$(mktemp -d /root/frankenfox-lastheard-backup.XXXXXX)
cp -a "$root/web/"{dashboard.html,app.js} "$backup/"
install -m 644 "$tmp/web/"{dashboard.html,app.js} "$root/web/"
echo "Last Heard update installed. Refresh browser (Ctrl+F5). Radio services and settings unchanged. Backup: $backup"
