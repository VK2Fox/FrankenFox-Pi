#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
[[ -f "$root/p25_tools.py" && -f "$root/config_api.py" && -x /usr/local/sbin/frankenfoxctl ]] || { echo "Requires native Test 3 activity add-on";exit 1; }
[[ ! -e /etc/frankenfox/radio-enabled ]] && ! systemctl is-active --quiet frankenfox-mmdvm.service frankenfox-gateway@P25Gateway.service frankenfox-gateway@DMRGateway.service frankenfox-gateway@YSFGateway.service frankenfox-gateway@NXDNGateway.service || { echo "Stop radio first";exit 1; }
backup=$(mktemp -d /root/frankenfox-test4-backup.XXXXXX)
cp -a "$root/app.py" "$root/config_api.py" "$root/web" "$backup/"
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cp -a "$root/app.py" "$root/config_api.py" "$root/web" "$tmp/"
python3 patch.py "$tmp"
python3 -m py_compile "$tmp/config_api.py" "$tmp/app.py" settings_tools.py
install -m 644 "$tmp/config_api.py" "$tmp/app.py" settings_tools.py "$root/"
install -m 644 "$tmp/web/"{config.html,config.js,config.css,dashboard.html,admin.html} "$root/web/"
for mode in P25 YSF NXDN; do
    dir="/etc/systemd/system/frankenfox-gateway@${mode}Gateway.service.d"
    install -d -m 755 "$dir"
    file="/var/lib/frankenfox-radio/${mode}Gateway/${mode}Hosts.json"
    printf '[Service]\nReadWritePaths=-%s\n' "$file" > "$dir/hosts.conf"
    if [[ -f "$file" ]]; then chown root:mmdvm "$file";chmod 664 "$file";fi
done
install -d -m 755 /etc/systemd/system/frankenfox-config.service.d
printf '[Service]\nReadWritePaths=-/etc/NetworkManager/system-connections\n' >/etc/systemd/system/frankenfox-config.service.d/wifi.conf
systemctl daemon-reload
systemctl restart frankenfox-config.service frankenfox-web.service
echo "Test 4 installed. Existing radio configuration preserved; RF remains stopped. Backup: $backup"
