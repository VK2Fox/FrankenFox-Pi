#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
ng=/etc/nginx/sites-available/frankenfox-native
[[ -f "$root/settings_tools.py" && -f "$root/web/config.html" && -f "$ng" ]] || { echo "Requires native Test 4.6 or Test 5";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/web"
cp "$root/"{settings_tools.py,config_api.py} "$tmp/"
cp "$root/web/"{config.html,config.js,config.css} "$tmp/web/"
cp setup_tools.py "$tmp/"
cp "$ng" "$tmp/nginx.conf"
python3 patch.py "$tmp"
python3 -m py_compile "$tmp/"*.py
python3 - "$tmp/nginx.conf" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
if s.count("client_max_body_size 8k;")==1:s=s.replace("client_max_body_size 8k;","client_max_body_size 3m;",1)
elif s.count("client_max_body_size 3m;")!=1:raise SystemExit("Unexpected nginx config")
p.write_text(s)
PY
# Only change software/UI, not current RF, configuration or passwords.
backup=$(mktemp -d /root/frankenfox-setup51-backup.XXXXXX)
mkdir "$backup/web"
cp -a "$root/"{settings_tools.py,config_api.py} "$backup/"
cp -a "$root/web/"{config.html,config.js,config.css} "$backup/web/"
cp -a "$ng" "$backup/nginx.conf"
if [[ -f "$root/setup_tools.py" ]];then cp -a "$root/setup_tools.py" "$backup/";fi
rollback(){
  cp -a "$backup/"{settings_tools.py,config_api.py} "$root/"
  cp -a "$backup/web/"{config.html,config.js,config.css} "$root/web/"
  cp -a "$backup/nginx.conf" "$ng"
  if [[ -f "$backup/setup_tools.py" ]];then cp -a "$backup/setup_tools.py" "$root/";else rm -f "$root/setup_tools.py";fi
  systemctl restart frankenfox-config.service || true
  systemctl reload nginx || true
}
trap 'rollback; rm -rf "$tmp"' ERR
install -m 644 "$tmp/"{settings_tools.py,config_api.py,setup_tools.py} "$root/"
install -m 644 "$tmp/web/"{config.html,config.js,config.css} "$root/web/"
install -m 644 "$tmp/nginx.conf" "$ng"
nginx -t
systemctl restart frankenfox-config.service
systemctl reload nginx
sleep 1
systemctl is-active --quiet frankenfox-config.service
trap - ERR
echo "Test 5.1 setup installed. Existing RF settings unchanged. Refresh configuration with Ctrl+F5. Backup: $backup"
