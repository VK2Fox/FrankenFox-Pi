#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
[[ -f "$root/config_api.py" && -f "$root/web/config.js" && -x /usr/local/sbin/frankenfoxctl ]] || { echo "Requires native Test 2 configuration add-on";exit 1; }
[[ ! -e /etc/frankenfox/radio-enabled ]] && ! systemctl is-active --quiet frankenfox-mmdvm.service frankenfox-gateway@P25Gateway.service || { echo "Stop radio first using the web interface or sudo frankenfoxctl disarm";exit 1; }
backup=$(mktemp -d /root/frankenfox-test3-backup.XXXXXX)
cp -a "$root/config_api.py" "$root/activity.py" "$root/web" "$backup/"
cp -a /etc/systemd/system/frankenfox-activity.timer "$backup/"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -a "$root/config_api.py" "$root/web" "$tmp/"
python3 patch.py "$tmp"
python3 -m py_compile "$tmp/config_api.py" p25_tools.py activity.py
install -m 644 "$tmp/config_api.py" p25_tools.py activity.py "$root/"
install -m 644 "$tmp/web/"{config.html,config.js,dashboard.html,app.js} "$root/web/"
install -m 644 frankenfox-activity.timer /etc/systemd/system/
# Temporary narrow compatibility for the upstream fstream reader.
dir=/etc/systemd/system/frankenfox-gateway@P25Gateway.service.d
install -d -m 755 "$dir"
printf '[Service]\nReadWritePaths=-/var/lib/frankenfox-radio/P25Gateway/P25Hosts.json\n' > "$dir/hosts.conf"
if [[ -f /var/lib/frankenfox-radio/P25Gateway/P25Hosts.json ]]; then
    chown root:mmdvm /var/lib/frankenfox-radio/P25Gateway/P25Hosts.json
    chmod 664 /var/lib/frankenfox-radio/P25Gateway/P25Hosts.json
fi
systemctl daemon-reload
systemctl restart frankenfox-config.service frankenfox-web.service frankenfox-activity.timer
systemctl start frankenfox-activity.service
echo "Test 3 installed: P25 directory and last heard. Existing settings preserved; RF stopped. Backup: $backup"
