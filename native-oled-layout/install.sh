#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh";exit 1; }
cd "$(dirname "$(realpath "$0")")"
root=/opt/frankenfox-native
lib=/usr/local/lib/frankenfox
[[ $(dpkg --print-architecture) == arm64 && -f "$root/display_settings.py" && -x "$lib/MMDVM-Display" && -f /etc/frankenfox/MMDVM-Display.ini && -x driver/MMDVM-Display ]] || { echo "Requires installed native ARM64 Test 4.3";exit 1; }
[[ ! -e /etc/frankenfox/radio-enabled ]] && ! systemctl is-active --quiet frankenfox-mmdvm.service frankenfox-display.service frankenfox-display-info.service || { echo "Stop radio first";exit 1; }
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cp "$root/web/config.html" "$tmp/"
python3 patch-layout-web.py "$tmp/config.html"
python3 -m py_compile display_settings.py display-info.py
backup=$(mktemp -d /root/frankenfox-oled-idle-backup.XXXXXX)
cp -a "$root/display_settings.py" "$root/display-info.py" "$root/web/config.html" "$lib/MMDVM-Display" /etc/frankenfox/MMDVM-Display.ini "$backup/"
# The previous version's source archives remain available; preserve new build sources and patches.
install -d -m 755 "$lib/display-source/test4.4"
install -m 644 driver/*source.tar.gz driver/UPSTREAM_DISPLAY_COMMITS patch-oled.py patch-idle.py IdlePower.h patch-layout.py IdleLayout.h build.sh "$lib/display-source/test4.4/"
install -m 644 display_settings.py display-info.py "$root/"
install -m 644 "$tmp/config.html" "$root/web/"
install -m 755 driver/MMDVM-Display "$lib/MMDVM-Display"
systemctl restart frankenfox-config.service
echo "Test 4.4 configurable OLED idle installed. RF remains stopped. Backup: $backup"
