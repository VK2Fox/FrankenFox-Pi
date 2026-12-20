#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
[[ $(dpkg --print-architecture) == arm64 && -f "$root/settings_tools.py" && -f "$root/config_api.py" && -x driver/MMDVM-Display ]] || { echo "Requires the ARM64 native Test 4 release and compiled display add-on";exit 1; }
[[ ! -e /etc/frankenfox/radio-enabled ]] && ! systemctl is-active --quiet frankenfox-mmdvm.service frankenfox-display.service || { echo "Stop radio first";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/web"
cp "$root/config_api.py" "$tmp/"
cp "$root/web/"{config.html,config.js} "$tmp/web/"
python3 patch.py "$tmp"
python3 -m py_compile "$tmp/config_api.py" display_settings.py display-info.py
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3-paho-mqtt libmosquitto1 libi2c0
getent group i2c >/dev/null || groupadd --system i2c
backup=$(mktemp -d /root/frankenfox-display-backup.XXXXXX)
cp -a "$root/config_api.py" "$root/web/"{config.html,config.js} "$backup/"
if [[ -f /etc/frankenfox/MMDVM-Display.ini ]];then cp -a /etc/frankenfox/MMDVM-Display.ini "$backup/";fi
install -m 644 "$tmp/config_api.py" display_settings.py display-info.py "$root/"
install -m 644 "$tmp/web/"{config.html,config.js} "$root/web/"
install -m 755 driver/MMDVM-Display /usr/local/lib/frankenfox/
# Corresponding open-source archives and local compatibility/build scripts.
install -d -m 755 /usr/local/lib/frankenfox/display-source
install -m 644 driver/*source.tar.gz driver/UPSTREAM_DISPLAY_COMMITS patch-oled.py build.sh /usr/local/lib/frankenfox/display-source/
if [[ ! -f /etc/frankenfox/MMDVM-Display.ini ]];then
  PYTHONPATH="$root" python3 - <<'PY'
import display_settings as s, io
c=s.config();b=io.StringIO();c.write(b,space_around_delimiters=False)
s.data.atomic(s.ROOT/s.FILE,b.getvalue().encode(),0o640)
PY
fi
install -m 644 frankenfox-display.service frankenfox-display-info.service /etc/systemd/system/
install -d -m 755 /etc/systemd/system/frankenfox-mmdvm.service.d
printf '[Unit]\nWants=frankenfox-display.service\n' >/etc/systemd/system/frankenfox-mmdvm.service.d/display.conf
systemctl daemon-reload
systemctl restart frankenfox-config.service
echo "Display add-on installed; RF remains stopped. Open Configuration > Display. Backup: $backup"
