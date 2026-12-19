#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -x /usr/local/sbin/frankenfoxctl && -f /opt/frankenfox-native/web/admin.html && -f /etc/nginx/sites-available/frankenfox-native && -f /etc/frankenfox/admin.htpasswd ]] || { echo "Requires FrankenFox-Pi V1.0 Test 1 native";exit 1; }
if [[ -e /etc/frankenfox/radio-enabled ]] || systemctl is-active --quiet frankenfox-mmdvm.service; then echo "Stop radio with sudo frankenfoxctl disarm before upgrading";exit 1;fi
backup=$(mktemp -d /root/frankenfox-config-backup.XXXXXX)
cp -a /etc/nginx/sites-available/frankenfox-native "$backup/nginx.conf"
cp -a /opt/frankenfox-native/web/{admin,dashboard}.html "$backup/"
install -m 644 config_api.py /opt/frankenfox-native/
install -m 644 config.html config.js config.css /opt/frankenfox-native/web/
install -m 644 frankenfox-config.service /etc/systemd/system/
# Roll back navbar and nginx config on failure.
rollback(){ cp -a "$backup/nginx.conf" /etc/nginx/sites-available/frankenfox-native;cp -a "$backup/"{admin,dashboard}.html /opt/frankenfox-native/web/;systemctl reload nginx || true; }
trap rollback ERR
python3 patch_web.py /etc/nginx/sites-available/frankenfox-native /opt/frankenfox-native/web
nginx -t
systemctl daemon-reload
systemctl enable --now frankenfox-config.service
systemctl restart frankenfox-config.service
systemctl reload nginx
trap - ERR
echo "Test 2 configuration add-on installed. Existing radio settings and password preserved."
echo "Open https://$(hostname -I | awk '{print $1}')/admin/config/ . Backup: $backup"
