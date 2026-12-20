#!/bin/bash
# Compose the tested releases without executing target services on the build host.
set -euo pipefail
repo=$(realpath "$(dirname "$0")/..")
staging=$(realpath "$1")
cd "$repo"
cp native-config/config_api.py "$staging/"
cp native-config/config.{html,js,css} "$staging/web/"
python3 native-config/patch_web.py "$staging/nginx.conf" "$staging/web"
python3 native-activity/patch.py "$staging"
cp native-activity/{activity.py,p25_tools.py,frankenfox-activity.timer} "$staging/"
python3 native-settings/patch.py "$staging"
cp native-settings/settings_tools.py "$staging/"
python3 native-lastheard/patch.py "$staging"
python3 native-display/patch.py "$staging"
cp native-display/{frankenfox-display.service,frankenfox-display-info.service} "$staging/"
cp native-oled-layout/{display_settings.py,display-info.py} "$staging/"
python3 native-oled-idle/patch-web.py "$staging/web/config.html"
python3 native-oled-layout/patch-layout-web.py "$staging/web/config.html"
python3 native-frequency/patch.py "$staging/web"
python3 native-wifi-boot/patch.py "$staging"
python3 native-image/patch-boot.py "$staging" "$staging/radioctl.py"
cp native-config/frankenfox-config.service "$staging/"
cp native-image/{firstboot.py,frankenfox-firstboot.service,frankenfox-radio-boot.service,provision.sh} "$staging/"
python3 -m py_compile "$staging/"*.py
node --check "$staging/web/config.js"
