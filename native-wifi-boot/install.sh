#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
[[ -f "$root/settings_tools.py" && -f "$root/web/config.html" && -f "$root/web/config.js" ]] || { echo "Requires installed native configuration";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/web"
cp "$root/settings_tools.py" "$tmp/"
cp "$root/web/"{config.html,config.js} "$tmp/web/"
python3 patch.py "$tmp"
python3 -m py_compile "$tmp/settings_tools.py"
backup=$(mktemp -d /root/frankenfox-wifi-boot-backup.XXXXXX)
cp -a "$root/settings_tools.py" "$root/web/"{config.html,config.js} "$backup/"
install -m 644 "$tmp/settings_tools.py" "$root/"
install -m 644 "$tmp/web/"{config.html,config.js} "$root/web/"
systemctl restart frankenfox-config.service
echo "Wi-Fi boot option installed. Existing network profiles unchanged. Refresh with Ctrl+F5. Backup: $backup"
