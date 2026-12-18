#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -f /etc/pistar-release && -f /var/www/dashboard/index.php ]] || exit 1
grep -Eq '4\.3\.7' /etc/pistar-release || { echo "Classic Pi-Star 4.3.7 required"; exit 1; }
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
install -d -m 0700 /var/lib/frankenfox-rc72
python3 overlay.py install
bash web-restart.sh
echo "RC7.2 Wi-Fi styling installed. Refresh the configuration page (Ctrl+F5). Wi-Fi and RF settings unchanged."
