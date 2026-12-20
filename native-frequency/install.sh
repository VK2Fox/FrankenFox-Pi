#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native/web
[[ -f "$root/config.html" && -f "$root/config.js" ]] || { echo "Native configuration page not found";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cp "$root/"{config.html,config.js} "$tmp/"
python3 patch.py "$tmp"
backup=$(mktemp -d /root/frankenfox-mhz-backup.XXXXXX)
cp -a "$root/"{config.html,config.js} "$backup/"
install -m 644 "$tmp/"{config.html,config.js} "$root/"
echo "MHz fields installed. Refresh browser (Ctrl+F5). RF services and saved settings unchanged. Backup: $backup"
